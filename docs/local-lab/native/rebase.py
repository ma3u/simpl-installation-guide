#!/usr/bin/env python3
"""LAB: rebuild one amd64-only image for arm64 on the same base, keeping the image's own layers.

Temurin mode (default), for Java images whose layout build.sh's fixed Dockerfiles don't cover (jar under
/home/simpluser, named jars, OpenTelemetry agents in /otel, /__cacert_entrypoint.sh, JDK 25, Ubuntu bases):

  1. `docker save` the official image and read its build history.
  2. The image's own steps start after the Temurin base ends (the last `CMD ["jshell"]` or
     `ENTRYPOINT ["/__cacert_entrypoint.sh"]` in the history).
  3. On eclipse-temurin:<same JDK>-jdk-<alpine|ubuntu codename> for arm64:
       COPY/ADD steps  -> the official layer is added unchanged (paths, owners and modes kept)
       RUN steps       -> run again on arm64 (mkdir, adduser, chown; a package install installs arm64 packages)
       WORKDIR         -> repeated in order
  4. USER, WORKDIR, ENTRYPOINT, CMD and the environment variables the image adds are set as in the original.

  Stops (exit 2) instead of guessing when a step can't be repeated safely: a RUN with build arguments,
  a RUN after USER, an unknown base or JDK. Files a layer deletes (whiteouts) are deleted with rm before it.

Python mode (automatic when the base is python:<version>-slim-<Debian codename>, the Dagster code locations):
  the same replay on the arm64 build of that Python tag, from the step after its `CMD ["python3"]`, except that
  ENV, USER and EXPOSE are repeated in order (the RUN steps need them: uv settings, `dagster --version` as the
  app user), `COPY /uv /uvx /bin/` takes uv from ghcr.io/astral-sh/uv at the version that built the venv
  (pyvenv.cfg), and any other copied x86-64 binary stops the rebuild. `uv sync --locked`/`--frozen` installs
  exactly what the image's uv.lock pins, as arm64 wheels.

Other bases (front ends, EJBCA): every layer after the base is added unchanged, RUN layers included (check
first that they only copy, chmod or add users), then an optional script fixes what is CPU-specific:

  --base <multi-arch image>   the official image was built FROM it: its amd64 layers must be the image's
                              first layers or, if the tag was rebuilt since, its build steps the image's
                              first steps; the arm64 build of the same tag replaces them
  --skip <n> --onto <image>   drop the image's first n layers and put the rest on <image>, an arm64 base
                              built here (EJBCA: ejbca-base.Dockerfile)
  --post <file>               shell script run as root after the layers (native Node modules: node-arm64.sh)
  --allow-x86 <regex>         a reused layer may keep x86-64 binaries under these paths (unused fallbacks,
                              or replaced by --post); any other x86-64 binary stops the rebuild

  native/rebase.py <official image:tag> [target tag] [options]   # default target docker.io/simpl-local/<name>:<tag>-arm64
Prints the target tag on success. The image must be pulled (linux/amd64) first. REBASE_SHOW=1 prints the Dockerfile.
"""
import argparse, json, os, re, subprocess, sys, tarfile, tempfile

ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst", nargs="?")
ap.add_argument("--base"); ap.add_argument("--skip", type=int); ap.add_argument("--onto"); ap.add_argument("--post")
ap.add_argument("--allow-x86", default=None, help="regex of paths whose x86-64 binaries may stay (unused fallbacks)")
A = ap.parse_args()
if (A.skip is None) != (A.onto is None) or (A.base and A.onto):
    ap.error("use either --base, or --skip together with --onto")

SRC = A.src
name = SRC.rsplit("/", 1)[-1]
DST = A.dst or f"docker.io/simpl-local/{name}-arm64"

def sh(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout

def die(msg):
    print(f"skip {SRC}: {msg}", file=sys.stderr)
    sys.exit(2)

def step(h):
    return h.get("created_by", "").replace("/bin/sh -c #(nop) ", "").replace(" # buildkit", "").strip()

with tempfile.TemporaryDirectory(prefix="simpl-rebase-") as tmp:
    sh("docker", "save", "-o", f"{tmp}/img.tar", SRC)
    with tarfile.open(f"{tmp}/img.tar") as t:
        manifest = json.load(t.extractfile("manifest.json"))[0]
        config = json.load(t.extractfile(manifest["Config"]))
        layers = manifest["Layers"]
        hist = config["history"]
        cfg = config["config"]
        env = dict(e.split("=", 1) for e in cfg.get("Env") or [])
        steps = [step(h) for h in hist]

        # history entry -> layer file (empty_layer entries have none)
        layer_of, n = {}, 0
        for i, h in enumerate(hist):
            if not h.get("empty_layer"):
                layer_of[i] = layers[n]; n += 1
        if n != len(layers):
            die(f"history has {n} layers, image {len(layers)}")

        def add_layer(i, lines):
            """ADD the layer of history entry i unchanged. Whiteouts (deleted files, opaque directories) would be
            extracted by ADD as plain files, so they are done with rm before it and left out of the tar."""
            lf = f"layer{i}.tar"
            with tarfile.open(fileobj=t.extractfile(layer_of[i])) as lt, tarfile.open(f"{tmp}/{lf}", "w") as out:
                gone, emptied, x86 = [], [], []
                for mm in lt:
                    d, b = os.path.split(mm.name)
                    if b == ".wh..wh..opq":
                        emptied.append("/" + d); continue
                    if b.startswith(".wh."):
                        gone.append("/" + os.path.join(d, b[4:])); continue
                    if mm.isfile():
                        data = lt.extractfile(mm)
                        if check_elf and mm.size > 20:
                            head = data.read(20); data.seek(0)
                            if head[:4] == b"\x7fELF" and int.from_bytes(head[18:20], "little") == 62 \
                                    and not (A.allow_x86 and re.search(A.allow_x86, mm.name)):
                                x86.append(mm.name)
                        out.addfile(mm, data)
                    else:
                        out.addfile(mm)
            if x86:
                die(f"layer of step {steps[i][:60]!r} has {len(x86)} x86-64 binaries, e.g. {x86[:3]}")
            lines.append(f"# {steps[i][:150]}")
            if gone or emptied:
                rm = [f'"{d}"/* "{d}"/.[!.]* "{d}"/..?*' for d in emptied] + [f'"{g}"' for g in gone]
                lines.append("RUN rm -rf " + " ".join(rm))
            lines.append(f"ADD {lf} /")

        skip_env = set()
        check_elf = bool(A.base or A.onto)   # Temurin mode adds COPY layers only (jars, scripts)
        if A.base or A.onto:
            if A.base:
                # the amd64 build of the base, to compare (the arm64 pull below replaces the local tag)
                sh("docker", "pull", "-q", "--platform", "linux/amd64", A.base)
                bdiffs = json.loads(sh("docker", "image", "inspect", A.base))[0]["RootFS"]["Layers"]
                bsteps = [step({"created_by": json.loads(l)}) for l in
                          reversed(sh("docker", "history", "--no-trunc", "--format", "{{json .CreatedBy}}", A.base).splitlines())]
                if config["rootfs"]["diff_ids"][:len(bdiffs)] != bdiffs:
                    # docker history prints tabs as spaces; a rebuilt Debian base also differs in its rootfs
                    # snapshot date (debian.sh ... '@<epoch>')
                    snap = lambda xs: [re.sub(r"\s+", " ", re.sub(r"'@\d+'", "'@…'", x)) for x in xs]
                    if snap(steps[:len(bsteps)]) != snap(bsteps):
                        die(f"{A.base} is not its base (neither its layers nor its build steps match)")
                    print(f"note {SRC}: {A.base} was rebuilt since the image was built (same build steps, newer layers)",
                          file=sys.stderr)
                first, base = len(bsteps), A.base
            else:
                first, nl = 0, 0
                while nl < A.skip:
                    nl += 0 if hist[first].get("empty_layer") else 1
                    first += 1
                base = A.onto
            lines = [f"FROM --platform=linux/arm64 {base}", "USER 0"]
            for i in range(first, len(steps)):
                if i in layer_of:
                    add_layer(i, lines)
            if A.post:
                with open(f"{tmp}/post.sh", "w") as f:
                    f.write(open(A.post).read())
                lines += ["COPY post.sh /tmp/simpl-post.sh", "RUN sh /tmp/simpl-post.sh && rm /tmp/simpl-post.sh"]
        else:
            ends = [i for i, s in enumerate(steps) if 'CMD ["jshell"]' in s or s.startswith('ENTRYPOINT ["/__cacert_entrypoint.sh"]')]
            pyends = [i for i, s in enumerate(steps) if s == 'CMD ["python3"]']
            python = bool(pyends) and not ends
            if not ends and not python:
                die("no Temurin or Python base found in the history")
            start = (pyends if python else ends)[-1] + 1

            # OS of the official image: os-release from the last layer that has one; for Python images also
            # the uv version that built the virtual environment
            osrel, uv = "", ""
            for lp in layers:
                with tarfile.open(fileobj=t.extractfile(lp)) as lt:
                    for mem in lt:
                        if mem.name in ("etc/os-release", "usr/lib/os-release") and mem.isfile():
                            osrel = lt.extractfile(mem).read().decode()
                        elif python and mem.name.endswith("/pyvenv.cfg") and mem.isfile():
                            uv = (re.findall(r"^uv = (\S+)", lt.extractfile(mem).read().decode(), re.M) or [uv])[0]
            osid = dict(re.findall(r"^(\w+)=\"?([^\"\n]*)\"?", osrel, re.M))

            if python:
                pv = env.get("PYTHON_VERSION", "")
                if not re.fullmatch(r"\d+\.\d+\.\d+", pv):
                    die(f"PYTHON_VERSION={pv!r}")
                if osid.get("ID") != "debian" or not osid.get("VERSION_CODENAME"):
                    die(f"unknown OS {osid.get('ID')!r} under Python")
                if not any(re.search(r"install -y --no-install-recommends\s+ca-certificates\s+netbase\s+tzdata", x)
                           for x in steps[:start]):
                    die("Python base is not a slim image")
                base = f"public.ecr.aws/docker/library/python:{pv}-slim-{osid['VERSION_CODENAME']}"
                skip_env = {"PYTHON_VERSION", "PYTHON_SHA256", "GPG_KEY"}
                check_elf = True   # copied files must not carry x86-64 binaries (uv is replaced below)
            else:
                jv = env.get("JAVA_VERSION", "")
                m = re.fullmatch(r"jdk-(\d[\d.]*)\+(\d+)", jv)
                if not m:
                    die(f"JAVA_VERSION={jv!r} is not a Temurin JDK")
                version = f"{m.group(1)}_{m.group(2)}"
                skip_env = {"JAVA_VERSION"}
                if osid.get("ID") == "alpine":
                    flavour = "alpine"
                elif osid.get("ID") == "ubuntu" and osid.get("VERSION_CODENAME"):
                    flavour = osid["VERSION_CODENAME"]
                else:
                    die(f"unknown OS {osid.get('ID')!r}")
                base = f"eclipse-temurin:{version}-jdk-{flavour}"

            lines = [f"FROM --platform=linux/arm64 {base}"]
            user_set = False
            for i in range(start, len(steps)):
                s = steps[i]
                if python and re.fullmatch(r"COPY (--from=\S+ )?/uv /uvx /bin/", s):
                    if not uv:
                        die("uv copied in, but no pyvenv.cfg says which version")
                    lines += [f"# {s}", f"COPY --from=ghcr.io/astral-sh/uv:{uv} /uv /uvx /bin/"]
                elif python and s.startswith(("ENV ", "USER ")):
                    lines.append(s)
                elif python and s.startswith("EXPOSE "):   # history prints EXPOSE [4000/tcp] or map[4000/tcp:{}]
                    lines.append("EXPOSE " + " ".join(re.findall(r"\d+/\w+", s)))
                elif s.startswith(("COPY ", "ADD ")):
                    if i in layer_of:
                        add_layer(i, lines)
                elif s.startswith("RUN ") or s.startswith("/bin/sh -c "):
                    cmd = s[4:] if s.startswith("RUN ") else s
                    if cmd.startswith("|"):
                        die(f"RUN with build arguments: {cmd[:60]!r}")
                    cmd = cmd.removeprefix("/bin/sh -c ").strip()
                    if user_set and not python:
                        die(f"RUN after USER: {cmd[:60]!r}")
                    lines.append(f"RUN {cmd}")
                elif s.startswith("WORKDIR "):
                    lines.append(s)
                elif s.startswith("USER "):
                    user_set = True
                # ENV, LABEL, ARG, EXPOSE, ENTRYPOINT, CMD: taken from the final config below

    # environment, user, working directory and start command as in the original
    if not A.onto:
        sh("docker", "pull", "-q", "--platform", "linux/arm64", base)
    base_env = dict(e.split("=", 1) for e in json.loads(sh("docker", "image", "inspect", base))[0]["Config"].get("Env") or [])
    for k, v in env.items():
        if base_env.get(k) != v and k not in skip_env:
            lines.append(f"ENV {k}={json.dumps(v.replace('$', chr(92) + '$'))}")
    lines.append(f"LABEL simpl.native.source={json.dumps(SRC)}")
    if cfg.get("WorkingDir"):
        lines.append(f"WORKDIR {cfg['WorkingDir']}")
    if cfg.get("User"):
        lines.append(f"USER {cfg['User']}")
    lines.append(f"ENTRYPOINT {json.dumps(cfg.get('Entrypoint') or [])}")
    if cfg.get("Cmd"):
        lines.append(f"CMD {json.dumps(cfg['Cmd'])}")

    with open(f"{tmp}/Dockerfile", "w") as f:
        f.write("\n".join(lines) + "\n")
    os.remove(f"{tmp}/img.tar")
    if os.environ.get("REBASE_SHOW"):
        print(open(f"{tmp}/Dockerfile").read(), file=sys.stderr)
    subprocess.run(["docker", "build", "-q", "--platform", "linux/arm64", "-t", DST, tmp], check=True, stdout=subprocess.DEVNULL)
print(DST)
