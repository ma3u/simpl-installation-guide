# A6: CBOMkit-theia against the lab images

Roadmap step A6 ([PQC-ROADMAP.md](PQC-ROADMAP.md)): does a ready-made image scanner find crypto assets that our live measurement ([CBOM.md](CBOM.md#which-tools-build-the-cbom)) misses? Tested on 9 Dec 2026 with [CBOMkit-theia](https://github.com/cbomkit/cbomkit-theia) **v1.2.0** (built from the tag), default plugins, against 15 images of the local lab. The second scanner of A6, [sonar-cryptography](https://github.com/cbomkit/sonar-cryptography) for the Java source, is in [CBOM-A6-SONAR.md](CBOM-A6-SONAR.md).

**Result in short:** theia adds two real findings, private key files shipped inside images (none of them used by the lab), and context we did not list: the public root CAs and package-signing keys baked into every image. It finds no post-quantum algorithm anywhere. It can't see what the lab actually runs: the CAs and keys issued at runtime, the negotiated key exchange, Java keystores. It does not replace the live measurement; it is worth a run per release on new images, for shipped key files only.

## What was scanned

| Image | Root CAs in OS bundles | Package-signing keys | Other certificates | Key files | Pattern matches (no key) | Post-quantum algorithms | openssl.cnf |
|---|---|---|---|---|---|---|---|
| tier-2-gateway 3.0.7 (JDK 21) | 117 | 41 | 0 | 0 | 1 | none | defaults |
| tier-2-gateway 3.0.7 (JDK 25) | 117 | 40 | 0 | 0 | 1 | none | defaults |
| authentication-provider-be 3.0.7 | 117 | 41 | 0 | 0 | 1 | none | defaults |
| users-roles-be 3.0.4 | 117 | 41 | 0 | 0 | 1 | none | defaults |
| signer-service-be 1.6.0 | 120 | 41 | 0 | 0 | 1 | none | defaults |
| wallet-service-be 1.3.0 | 120 | 0 | 0 | 0 | 5 | none | defaults |
| edc-connector-adapter-be 1.19.2 | 119 | 0 | 0 | 0 | 5 | none | defaults |
| EJBCA CE 8.2.0.1 | 351 | 1 | 0 | 0 | 9 | none | `default_md=sha256` |
| Keycloak 26.4 | 387 | 0 | 2 | 0 | 14 | none | – |
| onboarding-fe 3.0.5 (nginx) | 0 | 5 | 0 | 0 | 0 | none | defaults |
| ingress-nginx controller 1.15.1 | 147 | 40 | 2 | **2** | 0 | none | defaults |
| OpenBao 2.7.3 | 117 | 40 | 0 | 0 | 0 | none | defaults |
| Strimzi Kafka 4.2.1 | 396 | 1 | 2 | 0 | 16 | none | `default_md=sha256` |
| Spilo 18 (PostgreSQL) | 194 | 1 | 0 | **2** | 22 | none | `CipherString=DEFAULT:@SECLEVEL=2` |
| Redis 7.2 | 0 | 0 | 0 | 0 | 0 | none | – |

Counted once per certificate or file; the `/usr/lib` and `/lib` copies of merged-`/usr` images are the same file. "Pattern matches" are hits that are not keys (see below).

## What theia adds

1. **Private key files shipped in images.** Both RSA-2048, both quantum-vulnerable and, worse, the same key in every copy of the image:
   - ingress-nginx: `/etc/nginx/lua/test/fixtures/default-cert.pem` and `example-com-cert.pem`, test fixtures with certificate and key. The controller does not serve them; the lab's ingress certificates come from cert-manager.
   - Spilo: `/etc/ssl/private/ssl-cert-snakeoil.key`, the Debian snake-oil key of the `ssl-cert` package. PostgreSQL in the lab uses its own certificate (`/run/certs/server.crt`, `CN=spilo.example.org`), not this one.

   Neither is in our CBOM, because neither is used at runtime. They would matter the moment a configuration pointed at them.
2. **Public root CAs in the OS bundles:** 117 to 396 per image, RSA and ECDSA, valid up to 2048. They decide which servers an image trusts for outgoing TLS. Their move to post-quantum is up to the Web PKI and the base images, not to Simpl; we keep them out of our CBOM on purpose.
3. **Package-signing keys:** Alpine's RSA `apk` keys, the Red Hat code-signing CA, the `sks-keyservers` CA of GnuPG. Supply-chain signatures, all classical; distributions have to move first.
4. **OpenSSL defaults:** Spilo raises the security level (`@SECLEVEL=2`), EJBCA and Kafka set SHA-256 as default digest. Nothing quantum-relevant.

## What theia misses

- **Everything issued at runtime:** the data-space CAs in EJBCA, participant certificates, cert-manager and Kubernetes PKI, Keycloak realm keys, OpenBao keys. They are not in any image.
- **The key exchange that is negotiated:** theia sees files, not connections. The JDK 21 and JDK 25 tier-2 gateways look the same to it (row 1 and 2), although on the wire one is classical and the other hybrid ([PQC-TIER2-JDK25.md](PQC-TIER2-JDK25.md#full-test-run-before-and-after)).
- **Java keystores:** the JDK's `cacerts` (PKCS#12) is not read in any of the Java images, so for Java services the root CAs shown are the OS bundle, not what Java trusts.
- **Library versions, plaintext listeners, weak settings** (Kafka without TLS, Keycloak advertising RSA1_5, 3DES in PostgreSQL's cipher list): Trivy SBOMs and our collector cover these.
- **The java.security check (`-b`)** works only on a CBOM with source-code evidence, as sonar-cryptography writes it. Given our lab CBOM, it skipped all 474 components ("missing evidence/occurrences in BOM"). Given the sonar-cryptography CBOM of authentication-provider-be, it accepted the components but changed nothing ([CBOM-A6-SONAR.md](CBOM-A6-SONAR.md#theias-javasecurity-check--b)).
- **The "Problematic CA" plugin** checked nothing in any image (`checked=0`).

## Noise

The secrets plugin (gitleaks) reports more hits than real keys:

- `generic-api-key` in every JDK's `java.security`, and in AWS API descriptions inside botocore (Spilo);
- `private-key` inside `libssh`/`libssh2` libraries and Python's `rsa/pem.py`: the PEM header strings in the code, not keys;
- `curl-auth-user` in curl's manual (EJBCA).

[`cbom-theia-summary.py`](cbom-theia-summary.py) separates these as "pattern matches" and prints only file paths and types, never values.

## Recommendation

- Keep the live measurement as the CBOM. Theia does not add assets that change the post-quantum plan.
- Run theia per release on **new or changed images**, and look only at the "Key files" column: a private key shipped in an image is worth a ticket regardless of quantum. One image takes 1 to 4 minutes with the laptop awake.
- Report the ingress-nginx fixtures and the Spilo snake-oil key upstream as hygiene items (not urgent: unused in Simpl).
- Done since: sonar-cryptography on the Simpl Java source and its CBOM through theia's `-b` check, [CBOM-A6-SONAR.md](CBOM-A6-SONAR.md).

## Rerun

```bash
# once: build theia from the release tag (Go ≥ 1.26)
git clone --depth 1 --branch v1.2.0 https://github.com/cbomkit/cbomkit-theia.git && (cd cbomkit-theia && go build)
# images must be in the local docker (docker pull, or docker save from the kind node)
CBOMKIT_THEIA=$PWD/cbomkit-theia/cbomkit-theia local-lab/security/cbom-theia.sh /tmp/theia
local-lab/security/cbom-theia-summary.py /tmp/theia -o /tmp/theia/summary.md
```

The per-image CBOMs (4 to 9 MB each) are not kept in the repository.
