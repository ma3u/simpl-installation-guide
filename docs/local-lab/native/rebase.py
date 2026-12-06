#!/usr/bin/env python3
"""LAB: rebuild one amd64-only Simpl image on the arm64 Temurin base, keeping its own layers.

For Java images whose layout build.sh's fixed Dockerfiles don't cover (jar under /home/simpluser, named jars,
OpenTelemetry agents in /otel, /__cacert_entrypoint.sh, JDK 25, Ubuntu bases):

  1. `docker save` the official image and read its build history.
  2. The image's own steps start after the Temurin base ends (the last `CMD ["jshell"]` or
     `ENTRYPOINT ["/__cacert_entrypoint.sh"]` in the history).
  3. On eclipse-temurin:<same JDK>-jdk-<alpine|ubuntu codename> for arm64:
       COPY/ADD steps  -> the official layer is added unchanged (paths, owners and modes kept)
       RUN steps       -> run again on arm64 (mkdir, adduser, chown; a package install installs arm64 packages)
       WORKDIR         -> repeated in order
  4. USER, WORKDIR, ENTRYPOINT, CMD and the environment variables the image adds are set as in the original.

Stops (exit 2) instead of guessing when a step can't be repeated safely: a RUN with build arguments,
a RUN after USER, a layer with whiteout files, an unknown base or JDK.

  native/rebase.py <official image:tag> [target tag]     # default target docker.io/simpl-local/<name>:<tag>-arm64
Prints the target tag on success. The image must be pulled (linux/amd64) first.
"""
import json, os, re, subprocess, sys, tarfile, tempfile

def sh(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout

def die(msg):
    print(f"skip {SRC}: {msg}", file=sys.stderr)
    sys.exit(2)

SRC = sys.argv[1]
name = SRC.rsplit("/", 1)[-1]
DST = sys.argv[2] if len(sys.argv) > 2 else f"docker.io/simpl-local/{name}-arm64"

with tempfile.TemporaryDirectory(prefix="simpl-rebase-") as tmp:
    sh("docker", "save", "-o", f"{tmp}/img.tar", SRC)
    with tarfile.open(f"{tmp}/img.tar") as t:
        manifest = json.load(t.extractfile("manifest.json"))[0]
        config = json.load(t.extractfile(manifest["Config"]))
        layers = manifest["Layers"]
        hist = config["history"]
        cfg = config["config"]

        # history entry -> layer file (empty_layer entries have none)
        layer_of, n = {}, 0
        for i, h in enumerate(hist):
            if not h.get("empty_layer"):
                layer_of[i] = layers[n]; n += 1
        if n != len(layers):
            die(f"history has {n} layers, image {len(layers)}")

        steps = [h.get("created_by", "").replace("/bin/sh -c #(nop) ", "").replace(" # buildkit", "").strip() for h in hist]
        ends = [i for i, s in enumerate(steps) if 'CMD ["jshell"]' in s or s.startswith('ENTRYPOINT ["/__cacert_entrypoint.sh"]')]
        if not ends:
            die("no Temurin base found in the history")
        start = ends[-1] + 1

        env = dict(e.split("=", 1) for e in cfg.get("Env") or [])
        jv = env.get("JAVA_VERSION", "")
        m = re.fullmatch(r"jdk-(\d[\d.]*)\+(\d+)", jv)
        if not m:
            die(f"JAVA_VERSION={jv!r} is not a Temurin JDK")
        version = f"{m.group(1)}_{m.group(2)}"

        # OS of the official image: os-release from the last layer that has one
        osrel = ""
        for lp in layers:
            with tarfile.open(fileobj=t.extractfile(lp)) as lt:
                for cand in ("etc/os-release", "usr/lib/os-release"):
                    try:
                        mem = lt.getmember(cand)
                    except KeyError:
                        continue
                    if mem.isfile():
                        osrel = lt.extractfile(mem).read().decode()
        osid = dict(re.findall(r"^(\w+)=\"?([^\"\n]*)\"?", osrel, re.M))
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
            if s.startswith(("COPY ", "ADD ")):
                if i not in layer_of:
                    continue
                lf = f"layer{i}.tar"
                with open(f"{tmp}/{lf}", "wb") as out:
                    out.write(t.extractfile(layer_of[i]).read())
                with tarfile.open(f"{tmp}/{lf}") as lt:
                    if any(os.path.basename(mm.name).startswith(".wh.") for mm in lt.getmembers()):
                        die(f"layer of step {s[:60]!r} deletes files (whiteouts)")
                lines.append(f"# {s[:150]}")
                lines.append(f"ADD {lf} /")
            elif s.startswith("RUN ") or s.startswith("/bin/sh -c "):
                cmd = s[4:] if s.startswith("RUN ") else s
                if cmd.startswith("|"):
                    die(f"RUN with build arguments: {cmd[:60]!r}")
                cmd = cmd.removeprefix("/bin/sh -c ").strip()
                if user_set:
                    die(f"RUN after USER: {cmd[:60]!r}")
                lines.append(f"RUN {cmd}")
            elif s.startswith("WORKDIR "):
                lines.append(s)
            elif s.startswith("USER "):
                user_set = True
            # ENV, LABEL, ARG, EXPOSE, ENTRYPOINT, CMD: taken from the final config below

        base_env = {}
        sh("docker", "pull", "-q", "--platform", "linux/arm64", base)
        for e in json.loads(sh("docker", "image", "inspect", base))[0]["Config"].get("Env") or []:
            k, v = e.split("=", 1); base_env[k] = v
        for k, v in env.items():
            if base_env.get(k) != v and k != "JAVA_VERSION":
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
