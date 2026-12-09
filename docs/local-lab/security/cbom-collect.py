#!/usr/bin/env python3
"""Collects the cryptography facts of the running lab into facts.json (CBOM roadmap A1); cbom.py turns them into
the CycloneDX CBOM. Reads only public material and metadata:
  - certificates: every tls.crt / ca.crt in Secrets, the EJBCA database (public certificates only), the Kubernetes PKI
  - TLS endpoints: every Ingress host and the tier-2 load balancers, probed per key-exchange group with openssl s_client
  - Keycloak: key providers and password-hash algorithms per realm (read-only SQL), public JWKS (key sizes)
  - PostgreSQL, Kafka, OpenBao, Redis: TLS and seal settings
  - runtimes: java -version and openssl version in one running pod per image
  - libraries: crypto libraries from the CycloneDX SBOMs of cbom-sboms.sh (optional, --sbom-dir)
  - cbom-manual.json: the few facts that can't be measured from outside, each with its evidence
No private keys, passwords or tokens are read or written.

  local-lab/security/cbom-collect.py [-o facts.json] [--sbom-dir ~/.cache/simpl-cbom/sbom] [--context kind-simpl]
Needs: kubectl, docker (kind node), OpenSSL >= 3.5 for the ML-KEM probes (OPENSSL=/opt/homebrew/bin/openssl).
"""
import argparse, base64, concurrent.futures as cf, datetime as dt, glob, json, os, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("-o", "--out", default="facts.json")
ap.add_argument("--context", default=os.environ.get("CONTEXT", "kind-simpl"))
ap.add_argument("--node", default=os.environ.get("NODE", "simpl-control-plane"))
ap.add_argument("--sbom-dir", default=os.environ.get("SBOM_DIR", str(Path.home() / ".cache/simpl-cbom/sbom")))
ap.add_argument("--manual", default=str(HERE / "cbom-manual.json"))
ap.add_argument("--skip-runtimes", action="store_true")
args = ap.parse_args()
OPENSSL = os.environ.get("OPENSSL", "/opt/homebrew/bin/openssl")
GROUPS = ["X25519MLKEM768", "SecP256r1MLKEM768", "SecP384r1MLKEM1024", "X25519", "secp256r1", "secp384r1"]
warnings = []

def run(cmd, timeout=60, input=None, stderr=False):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, input=input)
        return p.stdout + (p.stderr if stderr else "")
    except subprocess.TimeoutExpired:
        return ""

def k(*a, timeout=60):
    return run(["kubectl", "--context", args.context, *a], timeout=timeout)

def kj(*a, timeout=60):
    out = k(*a, "-o", "json", timeout=timeout)
    return json.loads(out) if out.strip() else {"items": []}

def log(msg):
    print(msg, file=sys.stderr, flush=True)

# ---------------------------------------------------------------- certificates
def cert_info(pem):
    """Key type, size/curve, signature algorithm, subject, issuer, validity of one PEM certificate (public)."""
    t = run([OPENSSL, "x509", "-noout", "-text", "-fingerprint", "-sha256", "-subject", "-issuer", "-enddate",
             "-nameopt", "RFC2253"], input=pem)
    if not t:
        return None
    g = lambda r: (re.search(r, t, re.M).group(1).strip() if re.search(r, t, re.M) else None)
    pk = g(r"Public Key Algorithm: (.+)")
    key = {"rsaEncryption": "RSA", "id-ecPublicKey": "EC", "ED25519": "Ed25519", "ED448": "Ed448"}.get(pk, pk)
    bits = g(r"Public-Key: \((\d+) bit\)")
    curve = g(r"(?:NIST CURVE|ASN1 OID): (\S+)")
    return {"fingerprint": (g(r"(?:sha256 |SHA256 )?Fingerprint=(.+)") or "").replace(":", "").lower(),
            "subject": g(r"^subject=(.*)$"), "issuer": g(r"^issuer=(.*)$"),
            "key": {"type": key, "bits": int(bits) if bits else None, "curve": curve},
            "signature": g(r"Signature Algorithm: (.+)"), "not_after": g(r"^notAfter=(.*)$"),
            "ca": "CA:TRUE" in t}

def pems(blob):
    return re.findall(r"-----BEGIN CERTIFICATE-----.+?-----END CERTIFICATE-----\n?", blob, re.S)

def collect_secret_certs():
    out = k("get", "secrets", "-A", "-o",
            r'jsonpath={range .items[*]}{.metadata.namespace}{"\t"}{.metadata.name}{"\t"}{.data.tls\.crt}{"\t"}{.data.ca\.crt}{"\n"}{end}')
    jobs = []
    for line in out.splitlines():
        ns, name, crt, ca = (line.split("\t") + ["", "", "", ""])[:4]
        for field, b64 in (("tls.crt", crt), ("ca.crt", ca)):
            if b64:
                for p in pems(base64.b64decode(b64).decode(errors="ignore")):
                    jobs.append((f"{ns}/{name}/{field}", p))
    res = []
    with cf.ThreadPoolExecutor(8) as ex:
        for (loc, _), info in zip(jobs, ex.map(lambda j: cert_info(j[1]), jobs)):
            if info:
                info["location"] = f"secret {loc}"; info["source"] = "kubernetes-secret"; res.append(info)
    return res

def spilo():
    for p in kj("get", "pods", "-A", "-l", "application=spilo")["items"]:
        if p["status"].get("phase") == "Running":
            return p["metadata"]["namespace"], p["metadata"]["name"]
    return None, None

PG_NS, PG_POD = None, None
def sql(db, q):
    out = k("-n", PG_NS, "exec", PG_POD, "-c", "postgres", "--", "psql", "-U", "postgres", "-d", db, "-tA", "-F", "\t", "-c", q)
    return [l.split("\t") for l in out.splitlines() if l.strip()]

def collect_ejbca_certs():
    """Public certificates issued by EJBCA (CAs and end entities) from its database."""
    dbs = [r[0] for r in sql("postgres", "select datname from pg_database where datname like '%ejbca%'")]
    res = []
    for db in dbs:
        rows = sql(db, "select c.type, regexp_replace(b.base64cert, '\\s', '', 'g') from certificatedata c join base64certdata b on b.fingerprint=c.fingerprint")
        for typ, b64 in rows:
            pem = "-----BEGIN CERTIFICATE-----\n" + "\n".join(b64[i:i + 64] for i in range(0, len(b64), 64)) + "\n-----END CERTIFICATE-----\n"
            info = cert_info(pem)
            if info:
                info["location"] = f"EJBCA database {db} (" + {"1": "end entity", "2": "sub CA", "8": "root CA"}.get(typ, "type " + typ) + ")"
                info["source"] = "ejbca"; res.append(info)
    return res

def collect_k8s_pki():
    res = []
    files = run(["docker", "exec", args.node, "sh", "-c", "ls /etc/kubernetes/pki/*.crt /etc/kubernetes/pki/etcd/*.crt"]).split()
    for f in files:
        info = cert_info(run(["docker", "exec", args.node, "cat", f]))
        if info:
            info["location"] = f"kubernetes node {f}"; info["source"] = "kubernetes-pki"; res.append(info)
    sa = run(["docker", "exec", args.node, "cat", "/etc/kubernetes/pki/sa.pub"])
    sa_t = run([OPENSSL, "pkey", "-pubin", "-noout", "-text"], input=sa)
    m = re.search(r"Public-Key: \((\d+) bit\)", sa_t)
    enc = run(["docker", "exec", args.node, "sh", "-c", "grep -c encryption-provider-config /etc/kubernetes/manifests/kube-apiserver.yaml"]).strip()
    return res, {"service_account_key": {"type": "RSA" if "RSA" in sa_t or "Modulus" in sa_t else "EC", "bits": int(m.group(1)) if m else None},
                 "secrets_encrypted_at_rest": enc not in ("", "0")}

# ---------------------------------------------------------------- TLS endpoints
def probe(host, port, sni, group=None, tls12=False):
    cmd = [OPENSSL, "s_client", "-connect", f"{host}:{port}", "-brief" if not tls12 else "-tls1_2"]
    if sni: cmd += ["-servername", sni]
    if group: cmd += ["-groups", group]
    out = run(cmd, timeout=10, input="", stderr=True)
    m = re.search(r"Negotiated TLS1.3 group: (\S+)", out)
    if m and m.group(1) not in ("<NULL>",):
        return m.group(1)
    m = re.search(r"Peer Temp Key: (\S+?),", out) or re.search(r"Server Temp Key: (\S+?),", out)
    if tls12:
        c = re.search(r"Cipher\s*:\s*(\S+)", out)
        return c.group(1) if c and c.group(1) != "0000" else None
    if m: return m.group(1)
    p = re.search(r"Protocol version: (\S+)", out)
    return "ok" if p else None

def probe_endpoint(e):
    host, port, sni = e["address"], e["port"], e.get("sni")
    e["default_group"] = probe(host, port, sni)
    e["accepted_groups"] = [g for g in GROUPS if probe(host, port, sni, g)]
    e["tls12_cipher"] = probe(host, port, sni, tls12=True)
    e["hybrid"] = any("MLKEM" in g for g in e["accepted_groups"])
    chain_out = run([OPENSSL, "s_client", "-connect", f"{host}:{port}", "-showcerts"] + (["-servername", sni] if sni else []), timeout=10, input="")
    e["chain"] = [c for c in (cert_info(p) for p in pems(chain_out)) if c]
    for c in e["chain"]:
        c["location"] = f"endpoint {e['name']}"; c["source"] = "tls-endpoint"
    return e

def collect_endpoints():
    eps, seen = [], set()
    for i in kj("get", "ingress", "-A")["items"]:
        for r in i["spec"].get("rules", []):
            h = r.get("host")
            if h and h not in seen:
                seen.add(h)
                ann = i["metadata"].get("annotations", {})
                eps.append({"name": h, "kind": "ingress-passthrough" if ann.get("nginx.ingress.kubernetes.io/ssl-passthrough") == "true" else "ingress",
                            "namespace": i["metadata"]["namespace"], "address": h, "port": 443, "sni": h})
    for s in kj("get", "svc", "-A")["items"]:
        if s["spec"].get("type") == "LoadBalancer" and "ingress-nginx" not in s["metadata"]["name"]:
            ip = (s["status"].get("loadBalancer", {}).get("ingress") or [{}])[0].get("ip")
            for p in s["spec"].get("ports", []):
                if ip and p["port"] in (443, 8443, 7473):
                    eps.append({"name": f"{s['metadata']['namespace']}/{s['metadata']['name']}:{p['port']}",
                                "kind": "tier2-mtls" if "tier2" in s["metadata"]["name"] else "loadbalancer",
                                "namespace": s["metadata"]["namespace"], "address": ip, "port": p["port"], "sni": None})
    with cf.ThreadPoolExecutor(6) as ex:
        return list(ex.map(probe_endpoint, eps))

# ---------------------------------------------------------------- Keycloak
def collect_keycloak():
    res = []
    for (db,) in sql("postgres", "select datname from pg_database where datname like '%keycloak%' order by 1"):
        ns = db.replace("_keycloak", "")
        realms = sql(db, "select r.name, coalesce(ra.value,'RS256') from realm r left join realm_attribute ra on ra.realm_id=r.id and ra.name='defaultSignatureAlgorithm' order by 1")
        provs = sql(db, "select r.name, c.name, c.provider_id, coalesce(max(case when cc.name='algorithm' then cc.value end),''), "
                        "coalesce(max(case when cc.name in ('keySize','secretSize') then cc.value end),''), "
                        "coalesce(max(case when cc.name='ecdsaEllipticCurveKey' then cc.value end),'') "
                        "from component c join realm r on r.id=c.realm_id left join component_config cc on cc.component_id=c.id "
                        "where c.provider_type='org.keycloak.keys.KeyProvider' group by 1,2,3 order by 1,2")
        hashes = sql(db, "select coalesce(credential_data::json->>'algorithm','?'), count(*) from credential where type='password' group by 1")
        for realm, default_sig in realms:
            jwks = k("get", "--raw", f"/api/v1/namespaces/{ns}/services/keycloak:80/proxy/realms/{realm}/protocol/openid-connect/certs")
            keys = []
            try:
                for kk in json.loads(jwks).get("keys", []):
                    n = kk.get("n")
                    keys.append({"kty": kk.get("kty"), "alg": kk.get("alg"), "use": kk.get("use"), "crv": kk.get("crv"),
                                 "bits": (len(base64.urlsafe_b64decode(n + "==")) * 8) if n else None})
            except Exception:
                warnings.append(f"keycloak {ns}/{realm}: JWKS not readable")
            adv = {}
            try:
                wk = json.loads(k("get", "--raw", f"/api/v1/namespaces/{ns}/services/keycloak:80/proxy/realms/{realm}/.well-known/openid-configuration"))
                adv = {x: wk.get(x, []) for x in ("id_token_signing_alg_values_supported", "id_token_encryption_alg_values_supported",
                                                  "code_challenge_methods_supported", "token_endpoint_auth_signing_alg_values_supported")}
            except Exception:
                warnings.append(f"keycloak {ns}/{realm}: openid-configuration not readable")
            res.append({"instance": ns, "realm": realm, "default_signature": default_sig, "jwks": keys, "advertised": adv,
                        "providers": [{"name": p[1], "provider": p[2], "algorithm": p[3], "size": p[4], "curve": p[5]} for p in provs if p[0] == realm]})
        for r in res:
            if r["instance"] == ns:
                r["password_hashes"] = {h: int(c) for h, c in hashes}
    return res

# ---------------------------------------------------------------- PostgreSQL, Kafka, OpenBao, Redis
def collect_postgres():
    names = "'ssl','ssl_ciphers','ssl_ecdh_curve','ssl_min_protocol_version','password_encryption','ssl_groups','server_version'"
    settings = {n: v for n, v in sql("postgres", f"select name, setting from pg_settings where name in ({names})")}
    sessions = sql("postgres", "select coalesce(version,'none'), coalesce(cipher,'none'), count(*) from pg_stat_ssl s join pg_stat_activity a using (pid) "
                               "where a.client_addr is not null group by 1,2 order by 3 desc")
    roles = {h: int(c) for h, c in sql("postgres", "select case when rolpassword like 'SCRAM%' then 'scram-sha-256' when rolpassword like 'md5%' then 'md5' else 'none' end, count(*) from pg_authid group by 1")}
    ossl = k("-n", PG_NS, "exec", PG_POD, "-c", "postgres", "--", "openssl", "version").strip()
    # what the ssl_ciphers string expands to in this OpenSSL build (TLS 1.2 suites; the string alone over-reports,
    # e.g. "+3DES" in a build that has no 3DES suites)
    suites = k("-n", PG_NS, "exec", PG_POD, "-c", "postgres", "--", "openssl", "ciphers", settings.get("ssl_ciphers") or "DEFAULT").strip().split(":")
    certfile = settings.get("ssl_cert_file") or (sql("postgres", "show ssl_cert_file") or [[""]])[0][0]
    pem = k("-n", PG_NS, "exec", PG_POD, "-c", "postgres", "--", "cat", certfile)
    cert = cert_info(pem)
    if cert:
        cert["location"] = f"postgres {PG_NS}/{PG_POD} {certfile}"; cert["source"] = "postgres"
    return {"pod": f"{PG_NS}/{PG_POD}", "settings": settings, "openssl": ossl, "remote_sessions": [{"version": v, "cipher": c, "count": int(n)} for v, c, n in sessions],
            "role_password_hashes": roles, "certificate": cert,
            "ssl_cipher_suites": [x for x in suites if x]}

def collect_kafka():
    res = {"clusters": [], "client_bootstrap_ports": {}}
    for kc in kj("get", "kafka", "-A")["items"]:
        res["clusters"].append({"name": f"{kc['metadata']['namespace']}/{kc['metadata']['name']}", "version": kc["spec"]["kafka"].get("version"),
                                "listeners": [{"name": l["name"], "port": l["port"], "tls": l.get("tls", False), "auth": (l.get("authentication") or {}).get("type")}
                                              for l in kc["spec"]["kafka"].get("listeners", [])]})
    blob = k("get", "deploy,sts,cm", "-A", "-o", "json")
    for port in re.findall(r"kafka[a-z0-9.-]*:(909\d)", blob):
        res["client_bootstrap_ports"][port] = res["client_bootstrap_ports"].get(port, 0) + 1
    return res

def collect_openbao():
    res = {}
    for p in kj("get", "pods", "-A", "-l", "app.kubernetes.io/name=openbao")["items"]:
        if p["metadata"]["name"].endswith("-0") and p["status"].get("phase") == "Running":
            ns, name = p["metadata"]["namespace"], p["metadata"]["name"]
            cfg = k("-n", ns, "exec", name, "-c", "openbao", "--", "sh", "-c", "cat /openbao/config/*.hcl 2>/dev/null")
            status = k("get", "--raw", f"/api/v1/namespaces/{ns}/pods/{name}:8200/proxy/v1/sys/seal-status")
            try: st = json.loads(status)
            except Exception: st = {}
            secrets = k("-n", ns, "get", "secrets", "-o", "name").split()
            res = {"pod": f"{ns}/{name}", "version": st.get("version"), "seal_type": st.get("type"), "threshold": st.get("t"), "shares": st.get("n"),
                   "sealed": st.get("sealed"), "listener_tls_disabled": bool(re.search(r"^\s*tls_disable\s*=\s*(1|true)", cfg, re.M)),
                   "unseal_keys_in_k8s_secret": any("unseal" in s for s in secrets), "root_token_in_k8s_secret": any("root-token" in s for s in secrets)}
            break
    addrs = re.findall(r'vault.security.banzaicloud.io/vault-addr":\s*"([^"]+)"', k("get", "deploy,sts", "-A", "-o", "json"))
    res["client_addresses"] = {a: addrs.count(a) for a in set(addrs)}
    return res

def collect_redis():
    res = []
    for p in kj("get", "pods", "-A")["items"]:
        for c in p["spec"]["containers"]:
            if re.search(r"(^|/)redis:|valkey", c["image"]):
                spec = json.dumps(c)
                res.append({"pod": f"{p['metadata']['namespace']}/{p['metadata']['name']}", "image": c["image"],
                            "tls": bool(re.search(r"tls-port|TLS_ENABLED\",\s*\"value\":\s*\"(yes|true)", spec))})
    return res

# ---------------------------------------------------------------- runtimes and libraries
def collect_runtimes():
    pods, seen = [], set()
    for p in kj("get", "pods", "-A")["items"]:
        if p["status"].get("phase") != "Running": continue
        for c in p["spec"]["containers"]:
            if c["image"] not in seen:
                seen.add(c["image"]); pods.append((p["metadata"]["namespace"], p["metadata"]["name"], c["name"], c["image"]))
    script = "java -version 2>&1 | head -3 | tr '\\n' ' ' ; echo '|'; openssl version 2>/dev/null; echo '|'; nginx -V 2>&1 | grep -o 'built with OpenSSL [0-9.a-z]*'; echo '|'; grep -m1 PRETTY_NAME /etc/os-release 2>/dev/null"
    def one(t):
        ns, pod, cont, img = t
        out = k("-n", ns, "exec", pod, "-c", cont, "--", "sh", "-c", script, timeout=20)
        parts = [x.strip() for x in out.split("|")] if out else []
        java = re.search(r'version "([^"]+)"', parts[0]) if parts else None
        vendor = "Temurin" if parts and "Temurin" in out else ("Red Hat" if "Red Hat" in out or "Red_Hat" in out else None)
        return {"namespace": ns, "pod": pod, "container": cont, "image": img, "shell": bool(out),
                "java": java.group(1) if java else None, "java_vendor": vendor,
                "openssl": (re.search(r"OpenSSL (\S+)", parts[1]).group(1) if len(parts) > 1 and "OpenSSL" in parts[1] else None),
                "nginx_openssl": (re.search(r"OpenSSL (\S+)", parts[2]).group(1) if len(parts) > 2 and "OpenSSL" in parts[2] else None),
                "os": (re.search(r'PRETTY_NAME="?([^"\n]+)', parts[3]).group(1) if len(parts) > 3 and "PRETTY" in parts[3] else None)}
    with cf.ThreadPoolExecutor(8) as ex:
        return list(ex.map(one, pods))

CRYPTO_LIB = re.compile(r"^(org\.bouncycastle:|com\.nimbusds:nimbus-jose-jwt|org\.bitbucket\.b_c:jose4j|io\.jsonwebtoken:|com\.google\.crypto\.tink:|"
                        r"org\.conscrypt:|com\.apicatalog:titanium|info\.weboftrust:ld-signatures|com\.danubetech:|eu\.europa\.ec\.joinup\.sd-dss:dss-(crypto|token|xades|jades|cades|pades)|"
                        r"org\.eclipse\.edc:(decentralized-claims|jwt-verifiable|ldp-verifiable|identity-trust|crypto)|"
                        r"golang\.org/x/crypto|github\.com/cloudflare/circl|github\.com/go-jose|github\.com/golang-jwt|"
                        r"openssl$|libssl|libcrypto|openssl-libs|gnutls|nss$|libgcrypt|java-.*-openjdk|temurin|jdk|jre|stdlib$)")

def collect_sbom_libs(d):
    res = []
    if not d or not os.path.isdir(d):
        warnings.append(f"no SBOM directory {d}: run cbom-sboms.sh for the library section (A2)")
        return res
    for f in sorted(glob.glob(os.path.join(d, "*.cdx.json"))):
        try: sb = json.load(open(f))
        except Exception: continue
        img = (sb.get("metadata", {}).get("component", {}) or {}).get("name") or Path(f).name
        libs = {}
        def walk(cs):
            for c in cs or []:
                key = (c.get("group") + ":" if c.get("group") else "") + c.get("name", "")
                if CRYPTO_LIB.search(key) or CRYPTO_LIB.search(c.get("name", "")):
                    libs[(key, c.get("version"))] = c.get("purl")
                walk(c.get("components"))
        walk(sb.get("components"))
        res.append({"image": img, "libraries": [{"name": n, "version": v, "purl": p} for (n, v), p in sorted(libs.items())]})
    return res

# ---------------------------------------------------------------- redaction
# Certificates from these secrets are the laptop's corporate TLS-inspection CA (local-lab/README.md): their names
# say who the employer is, so the CBOM keeps only key type, size, validity and a salted fingerprint. CBOM_REDACT_SECRETS=
# (space separated namespace/name) changes the list; empty keeps everything.
REDACT = os.environ.get("CBOM_REDACT_SECRETS", "cert-manager/corporate-ca").split()


def redact(facts):
    import hashlib
    for c in facts.get("secret_certificates") or []:
        loc = c.get("location", "")
        if any(loc.startswith(f"secret {r}/") for r in REDACT):
            c["subject"] = c["issuer"] = "corporate TLS-inspection CA (name redacted)"
            c["fingerprint"] = hashlib.sha256(("redacted:" + c["fingerprint"]).encode()).hexdigest()
            c["redacted"] = True


# ---------------------------------------------------------------- main
def main():
    global PG_NS, PG_POD
    if "ML-KEM" not in run([OPENSSL, "list", "-kem-algorithms"]):
        warnings.append(f"{OPENSSL} has no ML-KEM: hybrid groups can't be probed (set OPENSSL to OpenSSL >= 3.5)")
    PG_NS, PG_POD = spilo()
    facts = {"collected": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "context": args.context,
             "probe_client": run([OPENSSL, "version"]).strip()}
    steps = [("endpoints", collect_endpoints), ("secret_certificates", collect_secret_certs)]
    if PG_POD:
        steps += [("ejbca_certificates", collect_ejbca_certs), ("keycloak", collect_keycloak), ("postgres", collect_postgres)]
    else:
        warnings.append("no running spilo pod: Keycloak, EJBCA and PostgreSQL facts skipped")
    steps += [("kafka", collect_kafka), ("openbao", collect_openbao), ("redis", collect_redis)]
    if not args.skip_runtimes:
        steps.append(("runtimes", collect_runtimes))
    for name, fn in steps:
        log(f"collect {name} ...")
        try: facts[name] = fn()
        except Exception as e:
            warnings.append(f"{name}: {e!r}"); facts[name] = None
    log("collect kubernetes PKI ...")
    facts["kubernetes_certificates"], facts["kubernetes"] = collect_k8s_pki()
    log("collect SBOM libraries ...")
    facts["sbom_libraries"] = collect_sbom_libs(args.sbom_dir)
    facts["manual"] = json.load(open(args.manual)) if os.path.exists(args.manual) else []
    redact(facts)
    facts["warnings"] = warnings
    Path(args.out).write_text(json.dumps(facts, indent=1, ensure_ascii=False) + "\n")
    n = lambda x: len(facts.get(x) or [])
    log(f"{args.out}: {n('endpoints')} endpoints, {n('secret_certificates')}+{n('ejbca_certificates')}+{n('kubernetes_certificates')} certificates, "
        f"{n('keycloak')} realms, {n('runtimes')} runtimes, {n('sbom_libraries')} SBOMs, {len(warnings)} warnings")
    for w in warnings: log("warning: " + w)

main()
