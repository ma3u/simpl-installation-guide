#!/usr/bin/env python3
"""Builds the CycloneDX 1.6 CBOM of the Simpl-Open 4.1 local lab from the facts measured on 8 Dec 2026.

    python3 cbom.py            # writes cbom.cdx.json next to this script

Evidence for every entry: CBOM.md (this folder) and cbom-app-inventory.md. No key material, only algorithms and sizes.
Quantum levels follow CycloneDX: nistQuantumSecurityLevel 0 = broken by a quantum computer (RSA, ECC, DH),
1..5 = NIST PQC categories (AES-128 = 1, ML-KEM-768 = 3, AES-256 = 5).
"""
import json, uuid
from pathlib import Path

OUT = Path(__file__).with_name("cbom.cdx.json")

# ---- algorithms: ref, name, primitive, parameter set / curve, functions, classical bits, quantum level, oid
ALGS = [
    ("alg-rsa-2048", "RSA-2048", "signature", "2048", None, ["sign", "verify", "encapsulate", "decapsulate"], 112, 0, "1.2.840.113549.1.1.1"),
    ("alg-rsa-3072", "RSA-3072", "signature", "3072", None, ["sign", "verify"], 128, 0, "1.2.840.113549.1.1.1"),
    ("alg-rsa-4096", "RSA-4096", "signature", "4096", None, ["sign", "verify"], 152, 0, "1.2.840.113549.1.1.1"),
    ("alg-rs256", "RS256 (RSASSA-PKCS1-v1_5 SHA-256, RSA-2048)", "signature", "2048", None, ["sign", "verify"], 112, 0, None),
    ("alg-rsa-oaep", "RSA-OAEP (RSA-2048)", "pke", "2048", None, ["encrypt", "decrypt"], 112, 0, "1.2.840.113549.1.1.7"),
    ("alg-rsa1_5", "RSA1_5 (RSAES-PKCS1-v1_5), advertised by Keycloak", "pke", "2048", None, ["encrypt", "decrypt"], 112, 0, None),
    ("alg-ecdsa-p256", "ECDSA P-256 with SHA-256", "signature", None, "secp256r1", ["sign", "verify"], 128, 0, "1.2.840.10045.4.3.2"),
    ("alg-ecdsa-p384", "ECDSA P-384 with SHA-384", "signature", None, "secp384r1", ["sign", "verify"], 192, 0, "1.2.840.10045.4.3.3"),
    ("alg-ecdsa-p521", "ECDSA P-521", "signature", None, "secp521r1", ["sign", "verify"], 256, 0, "1.2.840.10045.4.3.4"),
    ("alg-ed25519", "Ed25519", "signature", None, "Ed25519", ["sign", "verify"], 128, 0, "1.3.101.112"),
    ("alg-x25519", "X25519 (ECDHE)", "key-agree", None, "Curve25519", ["keygen", "keyderive"], 128, 0, "1.3.101.110"),
    ("alg-ecdhe-p256", "ECDHE P-256", "key-agree", None, "secp256r1", ["keygen", "keyderive"], 128, 0, None),
    ("alg-x25519mlkem768", "X25519MLKEM768 (hybrid, RFC 10024)", "kem", "768", "Curve25519", ["keygen", "encapsulate", "decapsulate"], 128, 3, None),
    ("alg-aes-256-gcm", "AES-256-GCM", "ae", "256", None, ["encrypt", "decrypt"], 256, 5, "2.16.840.1.101.3.4.1.46"),
    ("alg-aes-128-gcm", "AES-128-GCM", "ae", "128", None, ["encrypt", "decrypt"], 128, 1, "2.16.840.1.101.3.4.1.6"),
    ("alg-aes-128", "AES-128 (Keycloak realm key)", "block-cipher", "128", None, ["encrypt", "decrypt"], 128, 1, None),
    ("alg-chacha20-poly1305", "ChaCha20-Poly1305", "ae", "256", None, ["encrypt", "decrypt"], 256, 5, None),
    ("alg-3des", "3DES (allowed by PostgreSQL ssl_ciphers)", "block-cipher", "168", None, ["encrypt", "decrypt"], 112, 0, None),
    ("alg-sha256", "SHA-256", "hash", "256", None, ["digest"], 128, 2, "2.16.840.1.101.3.4.2.1"),
    ("alg-sha384", "SHA-384", "hash", "384", None, ["digest"], 192, 4, "2.16.840.1.101.3.4.2.2"),
    ("alg-sha512", "SHA-512", "hash", "512", None, ["digest"], 256, 5, "2.16.840.1.101.3.4.2.3"),
    ("alg-hs512", "HMAC-SHA-512 (HS512)", "mac", "512", None, ["tag", "verify"], 256, 5, None),
    ("alg-hs256", "HMAC-SHA-256 (HS256)", "mac", "256", None, ["tag", "verify"], 128, 2, None),
    ("alg-argon2id", "Argon2id (t=5, m=7 MiB, p=1)", "kdf", None, None, ["keyderive"], 128, 2, None),
    ("alg-bcrypt", "bcrypt", "kdf", None, None, ["keyderive"], 128, 1, None),
    ("alg-scram-sha256", "SCRAM-SHA-256 (PBKDF2-HMAC-SHA-256, 4096 it.)", "kdf", None, None, ["keyderive", "tag"], 128, 2, None),
    ("alg-shamir", "Shamir secret sharing 3 of 5 (OpenBao unseal)", "other", "3/5", None, ["other"], 256, 5, None),
]

# ---- certificates: ref, subject, issuer, key alg ref, signature alg ref, not after, where
CERTS = [
    ("crt-lab-root", "CN=Simpl-Open Local Root CA (simpl.test only)", "self", "alg-ecdsa-p256", "alg-ecdsa-p256", None, "cert-manager simpl-root-ca; issues all ingress certificates"),
    ("crt-ingress-leaf", "CN=*.simpl.test host certificates (20 Secrets)", "Simpl-Open Local Root CA", "alg-rsa-2048", "alg-ecdsa-p256", None, "ingress-nginx TLS Secrets in authority, provider, consumer, common, argocd"),
    ("crt-simplca", "CN=SimplCA", "self", "alg-ecdsa-p256", "alg-ecdsa-p256", "2056", "EJBCA root of the data-space trust chain"),
    ("crt-onboardingca", "CN=OnBoardingCA", "CN=SimplCA", "alg-ecdsa-p256", "alg-ecdsa-p256", "2041", "EJBCA sub-CA, issues participant credentials"),
    ("crt-participant", "CN=<participant>.simpl.test (participant credential)", "CN=OnBoardingCA", "alg-ecdsa-p256", "alg-ecdsa-p256", None, "tier-2 gateway server and client certificate (mTLS between participants)"),
    ("crt-managementca", "CN=ManagementCA", "self", "alg-rsa-3072", "alg-rsa-3072", "2036", "EJBCA administration CA"),
    ("crt-ejbca-server", "EJBCA server and SuperAdmin certificates", "CN=ManagementCA", "alg-rsa-2048", "alg-rsa-3072", None, "EJBCA admin access"),
    ("crt-kafka-ca", "CN=cluster-ca v0, CN=clients-ca v0", "self", "alg-rsa-4096", "alg-rsa-4096", None, "Strimzi cluster and clients CA (sha512WithRSAEncryption)"),
    ("crt-k8s", "Kubernetes CA, apiserver, etcd CA, service-account key", "kubeadm", "alg-rsa-2048", "alg-rs256", None, "kind control plane; service-account tokens are RS256"),
    ("crt-postgres", "PostgreSQL server certificate (self-signed)", "self", "alg-rsa-2048", "alg-rsa-2048", None, "pg-cluster in common"),
    ("crt-webhooks", "cert-manager, trust-manager, bank-vaults and MetalLB webhook certificates", "self", "alg-rsa-2048", "alg-rsa-2048", None, "cert-manager webhook CA is ECDSA P-384, the others RSA-2048"),
    ("crt-tier2proxy-ca", "tier2-proxy interception CA", "self", "alg-ecdsa-p521", "alg-ecdsa-p521", "3026", "outbound proxy of each participant"),
]

# ---- keys and secrets (no values): ref, name, type, alg ref, size, secured-by, note
KEYS = [
    ("key-keycloak-sig", "Keycloak realm signing keys (all realms)", "private-key", "alg-rs256", 2048, None, "tokens of every realm are RS256"),
    ("key-keycloak-enc", "Keycloak realm encryption keys", "private-key", "alg-rsa-oaep", 2048, None, ""),
    ("key-keycloak-hmac", "Keycloak HMAC key", "secret-key", "alg-hs512", 1024, None, ""),
    ("key-keycloak-aes", "Keycloak AES key", "secret-key", "alg-aes-128", 128, None, ""),
    ("key-participant", "Participant private key (authentication provider)", "private-key", "alg-ecdsa-p256", 256, "alg-aes-256-gcm", "stored AES-256-GCM encrypted in the authentication-provider database"),
    ("key-ejbca-ca", "EJBCA CA keys (SimplCA, OnBoardingCA, ManagementCA)", "private-key", "alg-ecdsa-p256", 256, None, "software crypto token in the database, no HSM"),
    ("key-did", "did:web verification key (JsonWebKey2020)", "public-key", "alg-ecdsa-p256", 256, None, "DID documents of the participants"),
    ("key-transit", "OpenBao transit key gaia-x-key1", "private-key", "alg-ed25519", 256, None, "transit/simpl"),
    ("key-vc-issuer", "VC issuer did:key (paused data services)", "private-key", "alg-ed25519", 256, None, "signs verifiable credentials"),
    ("key-openbao-unseal", "OpenBao unseal key shares and root token", "secret-key", "alg-shamir", 256, None, "all 5 shares and the root token are stored as Kubernetes Secrets in common"),
    ("key-openbao-barrier", "OpenBao barrier key", "secret-key", "alg-aes-256-gcm", 256, "alg-shamir", "encrypts the KV storage"),
    ("key-argocd", "Argo CD server.secretkey", "secret-key", "alg-hs256", 256, None, "session JWTs"),
]

# ---- protocols: ref, name, version, cipher suites, groups (alg refs), where, quantum note
PROTOCOLS = [
    ("proto-ingress", "TLS at ingress-nginx (all frontends, APIs, OpenBao, Keycloak)", "1.3, 1.2",
     ["TLS_AES_256_GCM_SHA384", "ECDHE-RSA-AES128-GCM-SHA256", "ECDHE-RSA-AES256-GCM-SHA384", "ECDHE-RSA-CHACHA20-POLY1305"],
     ["alg-x25519mlkem768", "alg-x25519", "alg-ecdhe-p256", "alg-rsa-2048", "alg-aes-256-gcm", "alg-aes-128-gcm", "alg-chacha20-poly1305"],
     "OpenSSL 3.5.5: X25519MLKEM768 negotiated when the client offers it (browsers, Go, OpenSSL 3.5+); Java 21 clients fall back to X25519"),
    ("proto-tier2", "mTLS between participants (tier-2 gateway)", "1.3, 1.2", ["TLS_AES_128_GCM_SHA256", "ECDHE-ECDSA-AES256-GCM-SHA384"],
     ["alg-x25519", "alg-ecdsa-p256", "alg-aes-128-gcm", "alg-aes-256-gcm"],
     "Temurin 21.0.13: X25519 only, a client offering only ML-KEM groups is rejected; data-space traffic is open to harvest now, decrypt later. With 27-jdk25-tier2.yaml (JDK 25.0.5, lab experiment): X25519MLKEM768 (PQC-TIER2-JDK25.md)"),
    ("proto-postgres", "PostgreSQL TLS", "1.3, 1.2", ["TLS_AES_256_GCM_SHA384", "HIGH:MEDIUM:+3DES"],
     ["alg-ecdhe-p256", "alg-rsa-2048", "alg-aes-256-gcm", "alg-3des"], "OpenSSL 3.0.2, ssl_ecdh_curve prime256v1, no ML-KEM possible"),
    ("proto-kafka-plain", "Kafka SASL_PLAINTEXT / PLAIN on port 9092 (all Simpl services)", "n/a", [], [],
     "no encryption: credentials and messages in clear text inside the cluster"),
    ("proto-kafka-tls", "Kafka TLS listeners 9093/9094 (Strimzi internals, console)", "1.3", [], ["alg-x25519", "alg-rsa-4096"], "JDK 21, no ML-KEM"),
    ("proto-internal-http", "Service to service, Redis, OpenBao listener", "n/a", [], [], "plain HTTP / RESP inside the cluster; OpenBao clients use the ingress (TLS)"),
    ("proto-jwt", "OIDC/JWT tokens and proofs", "RFC 7519", [], ["alg-rs256", "alg-ecdsa-p256", "alg-hs256"],
     "Keycloak RS256; ES256 proofs bound to the mTLS certificate (SHA-256); Argo CD HS256"),
]

# ---- crypto libraries / runtimes: ref, name, version, used by, note
LIBS = [
    ("lib-openssl-3.5.5", "OpenSSL", "3.5.5", "ingress-nginx v1.15.1", "ML-KEM capable; ingress-nginx is retired since March 2026"),
    ("lib-openssl-3.5.9", "OpenSSL", "3.5.9", "Simpl service images (Alpine 3.24), frontends", "ML-KEM capable"),
    ("lib-openssl-3.0.2", "OpenSSL", "3.0.2", "PostgreSQL (spilo, Ubuntu 22.04)", "no ML-KEM"),
    ("lib-openssl-1.1.1k", "OpenSSL", "1.1.1k", "EJBCA CE 8.2.0.1", "end of life since Sept 2023"),
    ("lib-temurin-21", "Eclipse Temurin JDK", "21.0.13", "all Simpl Java services, gateways", "no ML-KEM in JSSE; hybrid TLS by default from 25.0.5"),
    ("lib-redhat-jdk-21", "Red Hat OpenJDK", "21.0.9 / 21.0.13.1", "Keycloak 26.4.7, Kafka 4.2.1, Strimzi", "no ML-KEM in JSSE"),
    ("lib-temurin-11", "Eclipse Temurin JDK", "11.0.21", "EJBCA CE 8.2.0.1", "2023 build"),
    ("lib-bc-186", "Bouncy Castle", "1.86", "Simpl Java services, tier2-proxy", "has ML-KEM/ML-DSA classes, not used"),
    ("lib-bc-182", "Bouncy Castle", "1.82", "Keycloak", ""),
    ("lib-bc-175", "Bouncy Castle", "1.75", "EJBCA CE 8.2.0.1", ""),
    ("lib-bc-184", "Bouncy Castle", "1.84", "EDC connector 0.10.1", ""),
    ("lib-nimbus", "nimbus-jose-jwt", "10.9", "Simpl Java services", "JWS ES256/RS256"),
    ("lib-tink", "Google Tink", "1.15.0", "EDC connector", ""),
    ("lib-dss", "EU DSS", "6.2", "signer (paused)", "jose4j alongside"),
    ("lib-go-1.27", "Go crypto/tls", "1.27.4", "OpenBao 2.7.3, Argo CD 3.6.3, trust-manager", "X25519MLKEM768 in default curve preferences since Go 1.24"),
    ("lib-go-1.26", "Go crypto/tls", "1.26.10", "cert-manager 1.21.3", "X25519MLKEM768 by default"),
    ("lib-go-1.16", "Go crypto/tls", "1.16.2", "nfs-subdir-external-provisioner", "very old, no ML-KEM"),
]

# ---- application components: ref, name, version, uses (refs)
APPS = [
    ("app-ingress", "ingress-nginx controller", "v1.15.1", ["proto-ingress", "crt-ingress-leaf", "crt-lab-root", "lib-openssl-3.5.5"]),
    ("app-tier2", "tier-2 gateway (authority, provider, consumer)", "3.0.7", ["proto-tier2", "crt-participant", "crt-onboardingca", "crt-simplca", "lib-temurin-21", "lib-bc-186"]),
    ("app-tier1", "tier-1 gateway", "3.0.x", ["proto-jwt", "key-keycloak-sig", "lib-temurin-21"]),
    ("app-authprov", "authentication provider", "3.0.x", ["key-participant", "key-did", "proto-jwt", "lib-temurin-21", "lib-bc-186", "lib-nimbus"]),
    ("app-keycloak", "Keycloak (3 instances)", "26.4.7", ["key-keycloak-sig", "key-keycloak-enc", "key-keycloak-hmac", "key-keycloak-aes", "alg-argon2id", "lib-redhat-jdk-21", "lib-bc-182"]),
    ("app-ejbca", "EJBCA Community Edition", "8.2.0.1", ["crt-simplca", "crt-onboardingca", "crt-managementca", "crt-ejbca-server", "key-ejbca-ca", "lib-temurin-11", "lib-openssl-1.1.1k", "lib-bc-175"]),
    ("app-openbao", "OpenBao", "2.7.3", ["key-openbao-unseal", "key-openbao-barrier", "key-transit", "proto-internal-http", "lib-go-1.27"]),
    ("app-postgres", "PostgreSQL (Zalando spilo)", "17.9", ["proto-postgres", "crt-postgres", "alg-scram-sha256", "lib-openssl-3.0.2"]),
    ("app-kafka", "Apache Kafka (Strimzi)", "4.2.1", ["proto-kafka-plain", "proto-kafka-tls", "crt-kafka-ca", "lib-redhat-jdk-21"]),
    ("app-redis", "Redis", "7.2.17", ["proto-internal-http"]),
    ("app-argocd", "Argo CD", "3.6.3", ["key-argocd", "alg-bcrypt", "lib-go-1.27"]),
    ("app-k8s", "Kubernetes control plane (kind)", "1.37", ["crt-k8s"]),
    ("app-edc", "EDC connector (paused)", "0.10.1", ["lib-bc-184", "lib-tink"]),
    ("app-vc", "VC issuer, wallet, contract manager (paused)", "-", ["key-vc-issuer"]),
    ("app-signer", "SD signer (paused)", "-", ["lib-dss", "alg-sha256"]),
]

def crypto_alg(ref, name, prim, pset, curve, funcs, classical, qlevel, oid):
    ap = {"primitive": prim, "executionEnvironment": "software-plain-ram", "implementationPlatform": "generic",
          "certificationLevel": ["none"], "cryptoFunctions": funcs,
          "classicalSecurityLevel": classical, "nistQuantumSecurityLevel": qlevel}
    if pset: ap["parameterSetIdentifier"] = pset
    if curve: ap["curve"] = curve
    if "gcm" in ref: ap["mode"] = "gcm"
    cp = {"assetType": "algorithm", "algorithmProperties": ap}
    if oid: cp["oid"] = oid
    return {"type": "cryptographic-asset", "bom-ref": ref, "name": name, "cryptoProperties": cp,
            "properties": [{"name": "simpl:quantum-vulnerable", "value": "true" if qlevel == 0 else "false"}]}

comps = [crypto_alg(*a) for a in ALGS]
for ref, subj, iss, key, sig, until, where in CERTS:
    c = {"type": "cryptographic-asset", "bom-ref": ref, "name": subj,
         "cryptoProperties": {"assetType": "certificate", "certificateProperties": {
             "subjectName": subj, "issuerName": subj if iss == "self" else iss,
             "signatureAlgorithmRef": sig, "subjectPublicKeyRef": key, "certificateFormat": "X.509"}},
         "properties": [{"name": "simpl:location", "value": where}]}
    if until: c["cryptoProperties"]["certificateProperties"]["notValidAfter"] = f"{until}-01-01T00:00:00Z"
    comps.append(c)
for ref, name, typ, alg, size, secured, note in KEYS:
    rp = {"type": typ, "algorithmRef": alg, "size": size, "state": "active"}
    if secured: rp["securedBy"] = {"mechanism": "encryption" if secured != "alg-shamir" else "secret sharing", "algorithmRef": secured}
    comps.append({"type": "cryptographic-asset", "bom-ref": ref, "name": name,
                  "cryptoProperties": {"assetType": "related-crypto-material", "relatedCryptoMaterialProperties": rp},
                  "properties": [{"name": "simpl:note", "value": note}] if note else []})
for ref, name, ver, suites, algs, note in PROTOCOLS:
    pp = {"type": "tls" if "TLS" in name or "tls" in ref else "other", "version": ver,
          "cryptoRefArray": algs}
    if suites: pp["cipherSuites"] = [{"name": s} for s in suites]
    comps.append({"type": "cryptographic-asset", "bom-ref": ref, "name": name,
                  "cryptoProperties": {"assetType": "protocol", "protocolProperties": pp},
                  "properties": [{"name": "simpl:note", "value": note}]})
for ref, name, ver, used_by, note in LIBS:
    comps.append({"type": "library", "bom-ref": ref, "name": name, "version": ver,
                  "properties": [{"name": "simpl:used-by", "value": used_by}] + ([{"name": "simpl:note", "value": note}] if note else [])})
for ref, name, ver, uses in APPS:
    comps.append({"type": "application", "bom-ref": ref, "name": name, "version": ver})

refs = {c["bom-ref"] for c in comps}
deps = [{"ref": ref, "dependsOn": uses} for ref, _, _, uses in APPS]
for d in deps:
    missing = [u for u in d["dependsOn"] if u not in refs]
    assert not missing, (d["ref"], missing)

bom = {
    "bomFormat": "CycloneDX", "specVersion": "1.6", "serialNumber": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, 'simpl-open-lab-cbom-2026-12-08')}",
    "version": 1,
    "metadata": {"timestamp": "2026-12-08T12:00:00Z",
                 "component": {"type": "platform", "bom-ref": "simpl-open-4.1-local-lab", "name": "Simpl-Open 4.1 local lab (kind-simpl)", "version": "4.1"},
                 "properties": [{"name": "simpl:scope", "value": "running local lab, 8 Dec 2026; STACKIT not reachable, not covered"},
                                {"name": "simpl:evidence", "value": "CBOM.md, cbom-app-inventory.md"}]},
    "components": comps, "dependencies": deps,
}
OUT.write_text(json.dumps(bom, indent=2, ensure_ascii=False) + "\n")
v = sum(1 for a in ALGS if a[7] == 0)
print(f"{OUT.name}: {len(comps)} components ({len(ALGS)} algorithms, {v} quantum-vulnerable), {len(deps)} dependency sets")
