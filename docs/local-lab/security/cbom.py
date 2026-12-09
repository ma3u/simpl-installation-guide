#!/usr/bin/env python3
"""Builds the CycloneDX 1.6 CBOM and a short Markdown summary from the facts that cbom-collect.py measured in the lab.

    local-lab/security/cbom.py facts.json [-o cbom.cdx.json] [--summary cbom-summary.md]

bom-refs are stable (algorithm names, certificate fingerprints, endpoint names, library name and version), so two CBOMs
can be compared with cbom-diff.py. Quantum levels follow CycloneDX: nistQuantumSecurityLevel 0 = broken by a quantum
computer (RSA, ECC, finite-field DH), 1..5 = NIST PQC categories (AES-128 = 1, ML-KEM-768 = 3, AES-256 = 5).
"""
import argparse, datetime as dt, hashlib, json, re, uuid
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("facts")
ap.add_argument("-o", "--out", default="cbom.cdx.json")
ap.add_argument("--summary", default=None)
a = ap.parse_args()
F = json.load(open(a.facts))

# ------------------------------------------------------------------ algorithm catalogue (knowledge, not measurement)
# ref: (name, primitive, parameter set, curve, functions, classical bits, quantum level, oid)
CAT = {
    "rsa-2048": ("RSA-2048", "signature", "2048", None, ["sign", "verify"], 112, 0, "1.2.840.113549.1.1.1"),
    "rsa-3072": ("RSA-3072", "signature", "3072", None, ["sign", "verify"], 128, 0, "1.2.840.113549.1.1.1"),
    "rsa-4096": ("RSA-4096", "signature", "4096", None, ["sign", "verify"], 152, 0, "1.2.840.113549.1.1.1"),
    "ecdsa-p256": ("ECDSA P-256", "signature", None, "secp256r1", ["sign", "verify"], 128, 0, "1.2.840.10045.2.1"),
    "ecdsa-p384": ("ECDSA P-384", "signature", None, "secp384r1", ["sign", "verify"], 192, 0, "1.2.840.10045.2.1"),
    "ecdsa-p521": ("ECDSA P-521", "signature", None, "secp521r1", ["sign", "verify"], 256, 0, "1.2.840.10045.2.1"),
    "ed25519": ("Ed25519", "signature", None, "Ed25519", ["sign", "verify"], 128, 0, "1.3.101.112"),
    "sig-sha256withrsaencryption": ("sha256WithRSAEncryption", "signature", None, None, ["sign", "verify"], 112, 0, "1.2.840.113549.1.1.11"),
    "sig-sha384withrsaencryption": ("sha384WithRSAEncryption", "signature", None, None, ["sign", "verify"], 112, 0, "1.2.840.113549.1.1.12"),
    "sig-sha512withrsaencryption": ("sha512WithRSAEncryption", "signature", None, None, ["sign", "verify"], 112, 0, "1.2.840.113549.1.1.13"),
    "sig-ecdsa-with-sha256": ("ecdsa-with-SHA256", "signature", None, None, ["sign", "verify"], 128, 0, "1.2.840.10045.4.3.2"),
    "sig-ecdsa-with-sha384": ("ecdsa-with-SHA384", "signature", None, None, ["sign", "verify"], 192, 0, "1.2.840.10045.4.3.3"),
    "sig-ecdsa-with-sha512": ("ecdsa-with-SHA512", "signature", None, None, ["sign", "verify"], 256, 0, "1.2.840.10045.4.3.4"),
    "sig-ed25519": ("Ed25519 signature", "signature", None, "Ed25519", ["sign", "verify"], 128, 0, "1.3.101.112"),
    "rs256": ("RS256 (RSASSA-PKCS1-v1_5 with SHA-256)", "signature", None, None, ["sign", "verify"], 112, 0, None),
    "rsa-oaep": ("RSA-OAEP", "pke", None, None, ["encrypt", "decrypt"], 112, 0, "1.2.840.113549.1.1.7"),
    "rsa1_5": ("RSA1_5 (RSAES-PKCS1-v1_5)", "pke", None, None, ["encrypt", "decrypt"], 112, 0, "1.2.840.113549.1.1.1"),
    "es256": ("ES256 (ECDSA P-256 with SHA-256)", "signature", None, "secp256r1", ["sign", "verify"], 128, 0, None),
    "kex-x25519mlkem768": ("X25519MLKEM768 (hybrid, RFC 10024)", "kem", "768", "Curve25519", ["keygen", "encapsulate", "decapsulate"], 128, 3, None),
    "kex-secp256r1mlkem768": ("SecP256r1MLKEM768 (hybrid, RFC 10024)", "kem", "768", "secp256r1", ["keygen", "encapsulate", "decapsulate"], 128, 3, None),
    "kex-secp384r1mlkem1024": ("SecP384r1MLKEM1024 (hybrid, RFC 10024)", "kem", "1024", "secp384r1", ["keygen", "encapsulate", "decapsulate"], 192, 5, None),
    "kex-x25519": ("X25519 (ECDHE)", "key-agree", None, "Curve25519", ["keygen", "keyderive"], 128, 0, "1.3.101.110"),
    "kex-secp256r1": ("ECDHE P-256", "key-agree", None, "secp256r1", ["keygen", "keyderive"], 128, 0, None),
    "kex-secp384r1": ("ECDHE P-384", "key-agree", None, "secp384r1", ["keygen", "keyderive"], 192, 0, None),
    "aes-128-gcm": ("AES-128-GCM", "ae", "128", None, ["encrypt", "decrypt"], 128, 1, "2.16.840.1.101.3.4.1.6"),
    "aes-256-gcm": ("AES-256-GCM", "ae", "256", None, ["encrypt", "decrypt"], 256, 5, "2.16.840.1.101.3.4.1.46"),
    "chacha20-poly1305": ("ChaCha20-Poly1305", "ae", "256", None, ["encrypt", "decrypt"], 256, 5, None),
    "aes-128": ("AES-128", "block-cipher", "128", None, ["encrypt", "decrypt"], 128, 1, None),
    "aes-256": ("AES-256", "block-cipher", "256", None, ["encrypt", "decrypt"], 256, 5, None),
    "3des": ("3DES", "block-cipher", "168", None, ["encrypt", "decrypt"], 112, 0, None),
    "hs256": ("HMAC-SHA-256 (HS256)", "mac", "256", None, ["tag", "verify"], 128, 2, None),
    "hs512": ("HMAC-SHA-512 (HS512)", "mac", "512", None, ["tag", "verify"], 256, 5, None),
    "argon2": ("Argon2id", "kdf", None, None, ["keyderive"], 128, 2, None),
    "pbkdf2-sha512": ("PBKDF2-HMAC-SHA-512", "kdf", None, None, ["keyderive"], 128, 2, None),
    "scram-sha-256": ("SCRAM-SHA-256", "kdf", None, None, ["keyderive", "tag"], 128, 2, None),
    "md5-password": ("MD5 password hash", "hash", "128", None, ["digest"], 0, 0, None),
    "bcrypt": ("bcrypt", "kdf", None, None, ["keyderive"], 128, 1, None),
    "shamir": ("Shamir secret sharing", "other", None, None, ["other"], 256, 5, None),
}
used_algs = set()

def alg(ref):
    used_algs.add(ref)
    return "alg-" + ref

def key_alg(key):
    t, bits, curve = key.get("type"), key.get("bits"), (key.get("curve") or "")
    if t == "RSA": return alg(f"rsa-{bits}") if f"rsa-{bits}" in CAT else None
    if t == "EC": return alg({"prime256v1": "ecdsa-p256", "secp256r1": "ecdsa-p256", "secp384r1": "ecdsa-p384", "secp521r1": "ecdsa-p521"}.get(curve, "ecdsa-p256"))
    if t == "Ed25519": return alg("ed25519")
    return None

def sig_alg(s):
    r = "sig-" + (s or "").lower()
    return alg(r) if r in CAT else None

GROUP_REF = {"X25519MLKEM768": "kex-x25519mlkem768", "SecP256r1MLKEM768": "kex-secp256r1mlkem768", "SecP384r1MLKEM1024": "kex-secp384r1mlkem1024",
             "X25519": "kex-x25519", "secp256r1": "kex-secp256r1", "prime256v1": "kex-secp256r1", "secp384r1": "kex-secp384r1"}

def cipher_algs(c):
    c = (c or "").upper(); out = []
    if "AES128-GCM" in c or "AES_128_GCM" in c: out.append(alg("aes-128-gcm"))
    if "AES256-GCM" in c or "AES_256_GCM" in c: out.append(alg("aes-256-gcm"))
    if "CHACHA20" in c: out.append(alg("chacha20-poly1305"))
    return out

def date(s):
    try: return dt.datetime.strptime(re.sub(r"\s+", " ", s), "%b %d %H:%M:%S %Y GMT").strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception: return None

def slug(s):
    return re.sub(r"[^a-z0-9.]+", "-", s.lower()).strip("-")

def prop(name, value):
    return {"name": "simpl:" + name, "value": str(value)}

comps, deps = [], defaultdict(set)

# ------------------------------------------------------------------ certificates (deduplicated by fingerprint)
certs = {}
def add_cert(c):
    certs.setdefault(c["fingerprint"], {**c, "locations": []})["locations"].append(c["location"])
for src in ("secret_certificates", "ejbca_certificates", "kubernetes_certificates"):
    for c in F.get(src) or []: add_cert(c)
for e in F.get("endpoints") or []:
    for c in e.get("chain") or []: add_cert(c)
pg = F.get("postgres") or {}
if pg.get("certificate"): add_cert(pg["certificate"])
late_cas = []
for fp, c in sorted(certs.items(), key=lambda kv: (kv[1].get("subject") or "", kv[0])):
    cp = {"subjectName": c.get("subject") or "", "issuerName": c.get("issuer") or "", "certificateFormat": "X.509"}
    if key_alg(c["key"]): cp["subjectPublicKeyRef"] = key_alg(c["key"])
    if sig_alg(c.get("signature")): cp["signatureAlgorithmRef"] = sig_alg(c.get("signature"))
    if date(c.get("not_after") or ""): cp["notValidAfter"] = date(c["not_after"])
    if c.get("ca") and (cp.get("notValidAfter") or "") > "2035-12-31": late_cas.append(f"{c.get('subject')} (to {cp['notValidAfter'][:10]})")
    locs = sorted(set(c["locations"]))
    comps.append({"type": "cryptographic-asset", "bom-ref": "crt-" + fp[:16], "name": c.get("subject") or fp[:16],
                  "cryptoProperties": {"assetType": "certificate", "certificateProperties": cp},
                  "properties": [prop("ca", c.get("ca")), prop("key", f"{c['key'].get('type')} {c['key'].get('bits') or c['key'].get('curve') or ''}".strip()),
                                 prop("locations", "; ".join(locs[:6]) + (f"; +{len(locs) - 6} more" if len(locs) > 6 else ""))]})

# ------------------------------------------------------------------ protocols
def tls_protocol(ref, name, eps, note):
    order = list(GROUP_REF)
    groups = sorted({g for e in eps for g in e.get("accepted_groups") or []}, key=lambda g: order.index(g) if g in order else 99)
    defaults = sorted({e.get("default_group") for e in eps if e.get("default_group")})
    ciphers = sorted({e.get("tls12_cipher") for e in eps if e.get("tls12_cipher")})
    refs = [alg(GROUP_REF[g]) for g in groups if g in GROUP_REF] + [r for c in ciphers for r in cipher_algs(c)]
    comps.append({"type": "cryptographic-asset", "bom-ref": ref, "name": name,
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": {
                      "type": "tls", "version": "1.3" + (", 1.2" if ciphers else ""),
                      "cipherSuites": [{"name": c} for c in ciphers], "cryptoRefArray": sorted(set(refs))}},
                  "properties": [prop("endpoints", len(eps)), prop("hybrid-endpoints", sum(1 for e in eps if e.get("hybrid"))),
                                 prop("accepted-groups", ", ".join(groups) or "none"), prop("default-group", ", ".join(defaults) or "none"),
                                 prop("note", note), prop("hosts", ", ".join(e["name"] for e in eps)[:900])]})

by_kind = defaultdict(list)
for e in F.get("endpoints") or []:
    if e.get("accepted_groups") or e.get("tls12_cipher"): by_kind[e["kind"]].append(e)
if by_kind.get("ingress"):
    tls_protocol("proto-tls-ingress", "TLS at ingress-nginx (frontends, APIs, Keycloak, OpenBao)", by_kind["ingress"], "edge TLS for browsers and API clients")
if by_kind.get("ingress-passthrough"):
    tls_protocol("proto-tls-passthrough", "TLS passed through ingress-nginx to the backend (Kafka external listener)", by_kind["ingress-passthrough"], "terminated by the backend")
for e in by_kind.get("tier2-mtls", []):
    tls_protocol("proto-tls-" + slug(e["name"]), f"mTLS between participants: {e['name']}", [e], "tier-2 gateway; client certificates from OnBoardingCA")
for e in by_kind.get("loadbalancer", []):
    tls_protocol("proto-tls-" + slug(e["name"]), f"TLS {e['name']}", [e], "load balancer")

if pg:
    s = pg.get("settings", {})
    refs = [alg(GROUP_REF.get(s.get("ssl_ecdh_curve", ""), "kex-secp256r1"))] + [r for x in pg.get("remote_sessions", []) for r in cipher_algs(x["cipher"])]
    suites = pg.get("ssl_cipher_suites")
    if suites is not None:   # suites the server can offer (OpenSSL's expansion of ssl_ciphers)
        if any("DES-CBC3" in x or "3DES" in x for x in suites): refs.append(alg("3des"))
    elif re.search(r"(?<![!-])\b3DES\b", (s.get("ssl_ciphers") or "").upper()): refs.append(alg("3des"))   # older collector output
    comps.append({"type": "cryptographic-asset", "bom-ref": "proto-tls-postgres", "name": f"PostgreSQL TLS ({pg.get('pod')})",
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": {"type": "tls", "version": s.get("ssl_min_protocol_version", ""),
                      "cipherSuites": [{"name": x["cipher"]} for x in pg.get("remote_sessions", [])], "cryptoRefArray": sorted(set(refs))}},
                  "properties": [prop("ssl", s.get("ssl")), prop("ssl_ciphers", s.get("ssl_ciphers")), prop("ssl_ecdh_curve", s.get("ssl_ecdh_curve")),
                                 prop("ssl_groups", s.get("ssl_groups", "n/a")), prop("openssl", pg.get("openssl")), prop("server", s.get("server_version")),
                                 prop("remote-sessions", ", ".join(f"{x['count']}x {x['version']} {x['cipher']}" for x in pg.get("remote_sessions", [])))]})

kafka = F.get("kafka") or {}
for kc in kafka.get("clusters", []):
    for l in kc["listeners"]:
        comps.append({"type": "cryptographic-asset", "bom-ref": f"proto-kafka-{slug(kc['name'])}-{l['name']}",
                      "name": f"Kafka listener {l['name']}:{l['port']} ({kc['name']} {kc['version']})",
                      "cryptoProperties": {"assetType": "protocol", "protocolProperties": {"type": "tls" if l["tls"] else "other", "version": "TLS" if l["tls"] else "plaintext"}},
                      "properties": [prop("tls", l["tls"]), prop("authentication", l["auth"]), prop("client-references", kafka.get("client_bootstrap_ports", {}).get(str(l["port"]), 0))]})

ob = F.get("openbao") or {}
if ob.get("pod"):
    comps.append({"type": "cryptographic-asset", "bom-ref": "proto-openbao-listener", "name": f"OpenBao listener ({ob['pod']})",
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": {"type": "other" if ob.get("listener_tls_disabled") else "tls",
                                                                                       "version": "plaintext" if ob.get("listener_tls_disabled") else "TLS"}},
                  "properties": [prop("listener-tls-disabled", ob.get("listener_tls_disabled")),
                                 prop("client-addresses", ", ".join(f"{k} ({v})" for k, v in (ob.get("client_addresses") or {}).items()))]})
for r in F.get("redis") or []:
    comps.append({"type": "cryptographic-asset", "bom-ref": "proto-redis-" + slug(r["pod"].rsplit("-", 2)[0] if "argocd" in r["pod"] else r["pod"]), "name": f"Redis {r['pod']}",
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": {"type": "tls" if r["tls"] else "other", "version": "TLS" if r["tls"] else "plaintext"}},
                  "properties": [prop("tls", r["tls"]), prop("image", r["image"])]})

# ------------------------------------------------------------------ keys, secrets, password hashes
for r in F.get("keycloak") or []:
    for j in r.get("jwks", []):
        a_ref = {"RS256": "rs256", "RSA-OAEP": "rsa-oaep", "ES256": "es256"}.get(j.get("alg"))
        if not a_ref: continue
        comps.append({"type": "cryptographic-asset", "bom-ref": f"key-keycloak-{r['instance']}-{r['realm']}-{j['alg'].lower()}",
                      "name": f"Keycloak {r['instance']} realm {r['realm']}: {j['alg']} key", "cryptoProperties": {"assetType": "related-crypto-material",
                      "relatedCryptoMaterialProperties": {"type": "public-key", "algorithmRef": alg(a_ref), **({"size": j["bits"]} if j.get("bits") else {}), "state": "active"}},
                      "properties": [prop("default-signature", r["default_signature"])]})
    for p in r.get("providers", []):
        if p["provider"] == "hmac-generated":
            a_ref, size = ("hs512" if "512" in (p["algorithm"] or "") else "hs256"), None
        elif p["provider"] == "aes-generated":
            a_ref, size = ("aes-256", 256) if p["size"] == "32" else ("aes-128", 128)
        else:
            continue
        comps.append({"type": "cryptographic-asset", "bom-ref": f"key-keycloak-{r['instance']}-{r['realm']}-{p['name']}",
                      "name": f"Keycloak {r['instance']} realm {r['realm']}: {p['name']}", "cryptoProperties": {"assetType": "related-crypto-material",
                      "relatedCryptoMaterialProperties": {"type": "secret-key", "algorithmRef": alg(a_ref), **({"size": size} if size else {}), "state": "active"}}})
legacy = defaultdict(set)   # Keycloak options that should be switched off (CBOM.md, fix-first list)
for r in F.get("keycloak") or []:
    adv = r.get("advertised") or {}
    if "RSA1_5" in adv.get("id_token_encryption_alg_values_supported", []): legacy["RSA1_5 encryption"].add(f"{r['instance']}/{r['realm']}")
    if "plain" in adv.get("code_challenge_methods_supported", []): legacy["PKCE plain"].add(f"{r['instance']}/{r['realm']}")
if legacy.get("RSA1_5 encryption"):
    comps.append({"type": "cryptographic-asset", "bom-ref": "proto-keycloak-rsa1_5", "name": "Keycloak advertises RSA1_5 token encryption",
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": {"type": "other", "version": "OIDC", "cryptoRefArray": [alg("rsa1_5")]}},
                  "properties": [prop("realms", ", ".join(sorted(legacy["RSA1_5 encryption"])))]})
pw = {}
for r in F.get("keycloak") or []:
    for h, n in (r.get("password_hashes") or {}).items(): pw[(r["instance"], h)] = n
for (inst, h), n in sorted(pw.items()):
    comps.append({"type": "cryptographic-asset", "bom-ref": f"pwd-keycloak-{inst}-{slug(h)}", "name": f"Keycloak {inst}: {n} passwords hashed with {h}",
                  "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": {"type": "password",
                  "algorithmRef": alg("argon2" if h.startswith("argon2") else "pbkdf2-sha512")}}})
for h, n in (pg.get("role_password_hashes") or {}).items():
    if h in ("scram-sha-256", "md5"):
        comps.append({"type": "cryptographic-asset", "bom-ref": f"pwd-postgres-{h}", "name": f"PostgreSQL: {n} role passwords {h}",
                      "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": {"type": "password",
                      "algorithmRef": alg("scram-sha-256" if h == "scram-sha-256" else "md5-password")}}})
if ob.get("pod"):
    comps.append({"type": "cryptographic-asset", "bom-ref": "key-openbao-unseal", "name": f"OpenBao unseal key shares ({ob.get('threshold')} of {ob.get('shares')}, {ob.get('seal_type')})",
                  "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": {"type": "secret-key", "algorithmRef": alg("shamir")}},
                  "properties": [prop("unseal-keys-in-k8s-secret", ob.get("unseal_keys_in_k8s_secret")), prop("root-token-in-k8s-secret", ob.get("root_token_in_k8s_secret"))]})
    comps.append({"type": "cryptographic-asset", "bom-ref": "key-openbao-barrier", "name": "OpenBao barrier key (storage encryption, AES-256-GCM by design)",
                  "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": {"type": "secret-key", "algorithmRef": alg("aes-256-gcm"),
                  "size": 256, "securedBy": {"mechanism": "secret sharing", "algorithmRef": alg("shamir")}}}})
kub = F.get("kubernetes") or {}
if kub.get("service_account_key"):
    sk = kub["service_account_key"]
    comps.append({"type": "cryptographic-asset", "bom-ref": "key-kubernetes-sa", "name": "Kubernetes service-account token signing key",
                  "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": {"type": "public-key",
                  "algorithmRef": alg("rs256" if sk.get("type") == "RSA" else "es256"), **({"size": sk["bits"]} if sk.get("bits") else {})}},
                  "properties": [prop("secrets-encrypted-at-rest", kub.get("secrets_encrypted_at_rest"))]})
MANUAL_ALG = {"ECDSA-P256": "ecdsa-p256", "ECDSA-P521": "ecdsa-p521", "Ed25519": "ed25519", "HMAC-SHA256": "hs256", "AES-256-GCM": "aes-256-gcm"}
for m in F.get("manual") or []:
    rp = {"type": {"certificate-key": "private-key"}.get(m["kind"], m["kind"]), "algorithmRef": alg(MANUAL_ALG[m["algorithm"]]), "size": m["size"]}
    if m.get("secured_by"): rp["securedBy"] = {"mechanism": "encryption", "algorithmRef": alg(MANUAL_ALG[m["secured_by"]])}
    comps.append({"type": "cryptographic-asset", "bom-ref": m["ref"], "name": m["name"], "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": rp},
                  "properties": [prop("source", "manual"), prop("note", m.get("note", "")), prop("evidence", m.get("evidence", "")), prop("checked", m.get("checked", ""))]})

# ------------------------------------------------------------------ libraries (runtimes and SBOMs) and the images using them
libs = defaultdict(set)
for r in F.get("runtimes") or []:
    if r.get("java"): libs[(f"OpenJDK ({r.get('java_vendor') or 'unknown vendor'})", r["java"])].add(r["image"])
    if r.get("openssl"): libs[("OpenSSL", r["openssl"])].add(r["image"])
    if r.get("nginx_openssl") and r.get("nginx_openssl") != r.get("openssl"): libs[("OpenSSL (nginx)", r["nginx_openssl"])].add(r["image"])
for s in F.get("sbom_libraries") or []:
    for l in s["libraries"]:
        libs[(l["name"], l["version"] or "")].add(s["image"])
apps = defaultdict(set)
for (name, ver), imgs in sorted(libs.items()):
    ref = "lib-" + slug(f"{name}-{ver}")
    comps.append({"type": "library", "bom-ref": ref, "name": name, "version": ver or "unknown", "properties": [prop("used-by", ", ".join(sorted(imgs))[:1500])]})
    for i in imgs: apps[i].add(ref)
for img, refs in sorted(apps.items()):
    ref = "app-" + slug(img.split("/")[-1])[:60] + "-" + hashlib.sha1(img.encode()).hexdigest()[:6]
    comps.append({"type": "container", "bom-ref": ref, "name": img})
    deps[ref] |= refs

# ------------------------------------------------------------------ the algorithms actually referenced
alg_comps = []
for r in sorted(used_algs):
    name, prim, pset, curve, funcs, classical, q, oid = CAT[r]
    p_ = {"primitive": prim, "executionEnvironment": "software-plain-ram", "implementationPlatform": "generic", "certificationLevel": ["none"],
          "cryptoFunctions": funcs, "classicalSecurityLevel": classical, "nistQuantumSecurityLevel": q}
    if pset: p_["parameterSetIdentifier"] = pset
    if curve: p_["curve"] = curve
    if "gcm" in r: p_["mode"] = "gcm"
    cp = {"assetType": "algorithm", "algorithmProperties": p_}
    if oid: cp["oid"] = oid
    alg_comps.append({"type": "cryptographic-asset", "bom-ref": "alg-" + r, "name": name, "cryptoProperties": cp,
                      "properties": [prop("quantum-vulnerable", "true" if q == 0 else "false")]})
comps = alg_comps + comps

# ------------------------------------------------------------------ readiness numbers (roadmap A7) and output
tls_eps = [e for e in F.get("endpoints") or [] if e.get("accepted_groups")]
t2 = [e for e in tls_eps if e["kind"] == "tier2-mtls"]
java = [r for r in F.get("runtimes") or [] if r.get("java")]
ver = lambda v: tuple(int(x) for x in re.findall(r"\d+", v)[:3])
plain_ports = {l["port"] for c in kafka.get("clusters", []) for l in c["listeners"] if not l["tls"]}
summary = {
    "TLS endpoints offering hybrid ML-KEM": f"{sum(1 for e in tls_eps if e.get('hybrid'))} of {len(tls_eps)}",
    "tier-2 mTLS endpoints offering hybrid ML-KEM": f"{sum(1 for e in t2 if e.get('hybrid'))} of {len(t2)}",
    "algorithms in use": len(alg_comps),
    "of them quantum-vulnerable": sum(1 for r in used_algs if CAT[r][6] == 0),
    "certificates": len(certs),
    "certificates with a quantum-vulnerable key": sum(1 for c in certs.values() if c["key"].get("type") in ("RSA", "EC", "Ed25519")),
    "CAs valid after 2035": len(late_cas),
    "Java runtimes below 25.0.5 (no hybrid TLS by default)": f"{sum(1 for r in java if ver(r['java']) < (25, 0, 5))} of {len(java)}",
    "Kafka client references to a plaintext listener": sum(v for k, v in kafka.get("client_bootstrap_ports", {}).items() if int(k) in plain_ports),
    "Redis without TLS": sum(1 for r in F.get("redis") or [] if not r["tls"]),
    "OpenBao listener without TLS": ob.get("listener_tls_disabled"),
    "Keycloak realms advertising RSA1_5 / PKCE plain": f"{len(legacy.get('RSA1_5 encryption', ()))} / {len(legacy.get('PKCE plain', ()))}",
}
bom = {"bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, 'simpl-cbom-' + F['collected'])}", "version": 1,
       "metadata": {"timestamp": F["collected"], "tools": {"components": [{"type": "application", "name": "simpl cbom-collect.py + cbom.py"}]},
                    "component": {"type": "platform", "bom-ref": "simpl-lab", "name": f"Simpl-Open lab ({F['context']})"},
                    "properties": [prop(k, v) for k, v in summary.items()] + [prop("probe-client", F.get("probe_client", "")),
                                   prop("CAs valid after 2035 (list)", "; ".join(late_cas) or "none"), prop("warnings", "; ".join(F.get("warnings") or []) or "none")]},
       "components": comps, "dependencies": [{"ref": r, "dependsOn": sorted(d)} for r, d in sorted(deps.items())]}
dups = [r for r in {c["bom-ref"] for c in comps} if sum(1 for c in comps if c["bom-ref"] == r) > 1]
assert not dups, f"duplicate bom-refs: {dups}"
Path(a.out).write_text(json.dumps(bom, indent=1, ensure_ascii=False) + "\n")
print(f"{a.out}: {len(comps)} components ({len(alg_comps)} algorithms, {summary['of them quantum-vulnerable']} quantum-vulnerable, {len(certs)} certificates); "
      f"hybrid: {summary['TLS endpoints offering hybrid ML-KEM']} TLS endpoints, tier-2 {summary['tier-2 mTLS endpoints offering hybrid ML-KEM']}")

if a.summary:
    L = [f"# CBOM summary ({F['collected']}, {F['context']})", "", f"CycloneDX CBOM: `{Path(a.out).name}` ({len(comps)} components). Probe client: {F.get('probe_client', '')}.",
         "", "| Measure | Value |", "|---|---|"] + [f"| {k} | {v} |" for k, v in summary.items()]
    L += ["", "## TLS endpoints", "", "| Endpoint | Kind | Default group | Accepted groups | TLS 1.2 cipher |", "|---|---|---|---|---|"]
    L += [f"| {e['name']} | {e['kind']} | {e.get('default_group') or '-'} | {', '.join(e.get('accepted_groups') or []) or '-'} | {e.get('tls12_cipher') or '-'} |"
          for e in F.get("endpoints") or []]
    L += ["", "## Java runtimes", "", "| Image | JDK | OpenSSL |", "|---|---|---|"]
    L += [f"| {r['image'].split('/')[-1]} | {r['java']} {r.get('java_vendor') or ''} | {r.get('openssl') or '-'} |" for r in sorted(java, key=lambda r: r["image"])]
    if late_cas: L += ["", "## CAs valid after 2035", ""] + [f"- {c}" for c in late_cas]
    if F.get("warnings"): L += ["", "## Warnings", ""] + [f"- {w}" for w in F["warnings"]]
    Path(a.summary).write_text("\n".join(L) + "\n")
