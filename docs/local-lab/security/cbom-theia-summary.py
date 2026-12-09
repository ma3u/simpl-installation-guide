#!/usr/bin/env python3
"""Summarises the CBOMkit-theia CBOMs of cbom-theia.sh per image (roadmap A6, CBOM-A6-THEIA.md).

  local-lab/security/cbom-theia-summary.py <scan-dir> [-o summary.md] [--json summary.json]

Groups what theia found by where it was found:
  trust     public root CAs of the OS bundles (/etc/ssl, /etc/pki, ca-certificates, certifi): counted once per certificate
  pkgkeys   package-manager signing keys (apk, apt, rpm, gnupg)
  appcerts  every other certificate: shipped with the application or its base image
  keys      key files (private or secret keys): location and type only, never the value
  patterns  matches that are not keys: PEM header strings inside libraries or scripts, gitleaks' generic-api-key rule
  openssl   openssl.cnf settings theia read (default digest, minimum protocol, cipher string)
Algorithm names are classified as quantum-vulnerable (RSA, EC, DSA, DH), post-quantum (ML-KEM, ML-DSA, SLH-DSA) or other.
"""
import argparse, collections, json, re, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("scan_dir")
ap.add_argument("-o", "--out", default=None)
ap.add_argument("--json", default=None)
a = ap.parse_args()

TRUST = ("/etc/ssl/cert", "/etc/ssl1.1/cert", "/lib/ssl/cert", "/etc/pki/tls", "/etc/pki/ca-trust", "/usr/share/ca-certificates", "/etc/ca-certificates",
         "/usr/local/share/ca-certificates", "/usr/share/pki/ca-trust-source", "/var/lib/ca-certificates")
TRUST_RE = re.compile(r"(certifi/cacert\.pem|/cacerts?\.pem$|ca-bundle|ca-certificates\.crt$|grpc/roots\.pem$)")
PKG = ("/etc/apk/keys", "/usr/share/apk/keys", "/usr/share/keyrings", "/etc/apt/trusted.gpg", "/usr/share/gnupg",
       "/etc/pki/rpm-gpg", "/usr/share/distribution-gpg-keys")
PQ = re.compile(r"ML-?KEM|ML-?DSA|SLH-?DSA|KYBER|DILITHIUM|SPHINCS|FALCON|FN-DSA", re.I)
QV = re.compile(r"^(RSA|EC|ECDSA|ECDH|DSA|DH|ED25519|ED448|X25519|X448|SECP|P-|BRAINPOOL)|RSA|ECDSA|-EC", re.I)


def where(c):
    occ = (c.get("evidence") or {}).get("occurrences") or []
    loc = occ[0].get("location", "") if occ else ""
    # merged /usr: /lib, /bin and /sbin are the same files as /usr/lib, /usr/bin and /usr/sbin
    return loc[4:] if loc.startswith(("/usr/lib/", "/usr/bin/", "/usr/sbin/")) else loc


def key_kind(loc, t, name):
    """'file' for a real key file, 'pattern' for a match on PEM markers in code or on gitleaks' generic rule."""
    if t not in ("private-key", "secret-key") or "generic" in name: return "pattern"
    if re.search(r"\.(so(\.[0-9]+)*|py|pyc|js|jar|class|go|rb)$", loc): return "pattern"
    return "file"


def kind(loc):
    if loc.startswith(TRUST) or TRUST_RE.search(loc): return "trust"
    if loc.startswith(PKG): return "pkgkeys"
    return "app"


def summarise(path):
    b = json.loads(path.read_text())
    s = {"image": path.stem.replace(".cdx", ""), "trust": set(), "trust_files": set(), "pkgkeys": set(), "appcerts": [],
         "keys": [], "patterns": [], "openssl": [], "alg": collections.Counter(), "pq": set(), "components": len(b.get("components") or [])}
    for c in b.get("components") or []:
        cp = c.get("cryptoProperties") or {}; at = cp.get("assetType"); loc = where(c); k = kind(loc)
        if c.get("type") == "file":
            props = {p["name"].split(":")[-1]: p.get("value", "").split("#")[0].strip() for p in c.get("properties", [])}
            s["openssl"].append((loc, props))
            continue
        if at == "algorithm":
            s["alg"][c["name"]] += 1
            if PQ.search(c["name"]): s["pq"].add(c["name"])
        elif at == "certificate":
            cert = cp.get("certificateProperties") or {}
            key = (c["name"], cert.get("notValidAfter", ""))
            if k == "trust": s["trust"].add(key); s["trust_files"].add(loc)
            elif k == "pkgkeys": s["pkgkeys"].add(loc)
            else: s["appcerts"].append((loc, c["name"], cert.get("notValidAfter", "")[:10]))
        elif at == "related-crypto-material":
            t = (cp.get("relatedCryptoMaterialProperties") or {}).get("type", "")
            if t == "public-key":
                if k == "pkgkeys": s["pkgkeys"].add(loc)
                continue          # public keys of certificates are counted with their certificate
            s["keys" if key_kind(loc, t, c["name"]) == "file" else "patterns"].append((loc, t, c["name"]))
        if PQ.search(c.get("name", "")): s["pq"].add(c["name"])
    return s


rows = [summarise(p) for p in sorted(Path(a.scan_dir).glob("*.cdx.json"))]
md = ["| Image | Root CAs in OS bundles | Package-signing keys | Other certificates | Key files | Pattern matches (no key) | Post-quantum algorithms | openssl.cnf |",
      "|---|---|---|---|---|---|---|---|"]
for s in rows:
    ossl = "; ".join(sorted({", ".join(f"{k}={v}" for k, v in p.items() if v and v != "default") or "defaults" for _, p in s["openssl"]})) or "–"
    md.append(f"| {s['image']} | {len(s['trust'])} ({len(s['trust_files'])} files) | {len(s['pkgkeys'])} | {len(s['appcerts'])} | "
              f"{len(set(s['keys']))} | {len(set(s['patterns']))} | {', '.join(sorted(s['pq'])) or 'none'} | {ossl} |")
md.append("")
for s in rows:
    if s["appcerts"] or s["keys"]:
        md.append(f"**{s['image']}**")
        for loc, name, exp in sorted(set(s["appcerts"])):
            md.append(f"- certificate `{loc}`: {name}" + (f", valid until {exp}" if exp else ""))
        for loc, t, name in sorted(set(s["keys"])):
            md.append(f"- {t or 'key'} `{loc}` ({name})")
        md.append("")
text = "\n".join(md)
if a.out: Path(a.out).write_text(text + "\n")
else: print(text)
if a.json:
    Path(a.json).write_text(json.dumps([{**{k: v for k, v in s.items() if k not in ("trust", "trust_files", "pkgkeys", "pq", "alg")},
                                         "trust": len(s["trust"]), "pkgkeys": sorted(s["pkgkeys"]), "patterns": sorted(set(map(tuple, s["patterns"]))), "pq": sorted(s["pq"]),
                                         "algorithms": dict(s["alg"].most_common())} for s in rows], indent=1))
print(f"{len(rows)} images summarised", file=sys.stderr)
