# A6: sonar-cryptography on the Simpl Java source

Roadmap step A6 ([PQC-ROADMAP.md](PQC-ROADMAP.md)), part 2. The question: does a static scan of Simpl's Java source find crypto assets that our live measurement ([CBOM.md](CBOM.md#which-tools-build-the-cbom)) misses? Part 1, the image scanner CBOMkit-theia, is in [CBOM-A6-THEIA.md](CBOM-A6-THEIA.md).

Tested on 9 Dec 2026 with [sonar-cryptography](https://github.com/cbomkit/sonar-cryptography) **1.8.0**. It ran through [CBOMkit-action](https://github.com/cbomkit/cbomkit-action) **v2.4.0**, which embeds the scanner as a library, so no SonarQube server is needed. Both were built from their release tags with Maven and Java 21.

The scan covered **13 repositories from code.europa.eu**, each at the tag the lab runs:
- 12 Java back ends;
- the shared IAA library `iaa-common`.

That is about 1,450 Java files without tests.

## Result

| Repo | Tag | Found |
|---|---|---|
| authentication-provider-be | v3.0.7 | AES-GCM (reported as AES-128), 2 secret keys, SHA-384, SecureRandom |
| iaa-common | v3.0.2 | SHA-256, SHA-384 (`ShaConverter`) |
| edc-connector-adapter-be | v1.19.2 | SHA-256 |
| tier-2-proxy | v1.7.2 | SecureRandom |
| tier-1-gateway, tier-2-gateway, identity-provider-be, onboarding-be, security-attributes-provider-be, users-roles-be, consent-management-be, signer-service-be, wallet-service-be | lab tags | nothing |

Where the findings are:
- **AES-GCM**:
  - `EncryptionSupport.java:89–99` (database encryption of the participant key pairs);
  - `CredentialKeyPairMigration.java:213–249` (a 2025 Liquibase migration).
- **SHA-384**: `CredentialKeyPairMigration.java:150, 162`.
- **SHA-256**:
  - iaa-common: `ShaConverter.java:23`;
  - edc-connector-adapter: `RegistrationServiceImpl.java:285`.

No finding is quantum-vulnerable. AES-256 and SHA-384 stay secure against quantum attacks; AES-128 and SHA-256 are weakened by Grover's algorithm but are not broken.

## What it misses

- **The quantum-vulnerable assets.** These are:
  - the participants' ECDSA P-256 key pairs: `KeyPairGenerator` in authentication-provider and tier-2-gateway, and `ECGenParameterSpec` in tier-2-proxy;
  - the CSR signatures (`SHA256withECDSA`);
  - certificate checks (`Signature.getInstance(cert.getSigAlgName())`).

  None of them is found, because the algorithm is not a literal in the code. It comes from Spring properties: `keypair.algorithm`, `signature-algorithm` and `curve`. The Helm values set these to `ECDSA` and `SHA256withECDSA`, as the lab's ConfigMaps show. A static scanner can't follow a value from a Helm chart into a Spring property.
- **The TLS stack.** tier-2 mTLS is set up with Netty's `SslContextBuilder` (tier-2-gateway `ServerSslContextFactory`, tier-2-proxy `TLS`, `ClientMtlsContextCache`). The JDK picks the key exchange (X25519MLKEM768 or X25519) at run time, and none of it is a crypto API call in Simpl's code.
- **Key sizes that come from the runtime.** It reports **AES-128**-GCM, but `EncryptionSupport` accepts 16-, 24- or 32-byte keys from the Kubernetes secret `authenticationprovider-db-cipher-secret`. In all three lab namespaces that key is **32 bytes, so AES-256**. Only the key's length was checked, not its value.
- **Libraries.** The repos were scanned source-only (`CBOMKIT_JAVA_REQUIRE_BUILD=false`); the scan skipped the BouncyCastle, Nimbus JOSE, Keycloak and Spring code inside the jars. Building them first needs Simpl's own Maven packages (`simpl-parent` and others) from the code.europa.eu registry. That would help the scanner resolve types, but it would still not resolve the configured algorithm names.

## theia's java.security check (`-b`)

This is the follow-up from [CBOM-A6-THEIA.md](CBOM-A6-THEIA.md). The sonar CBOM of authentication-provider-be has source evidence, so theia's java.security plugin accepts it. It was run against both images, `3.0.7-arm64` (JDK 21) and `-jdk25`:
- **No change to the 5 components.** SHA-384, AES-GCM and SecureRandom are not restricted by `jdk.tls.disabledAlgorithms` or `jdk.certpath.disabledAlgorithms`.
- **JDK 21 and JDK 25 give the same result.** The plugin has no rules for TLS groups, so it can't see ML-KEM.
- It warns that it ignores `System.setProperty` changes and does not support the `HandshakeSignature` constraints in the JDK's `java.security`.

## PQC check on the running lab, same evening

The lab was restarted, and the full suite ran with the handshake capture (`REPORT_DIR=tests/reports/2026-12-09-cbom tests/run-all.sh`). The JDK 25 policy ([PQC-TIER2-JDK25.md](PQC-TIER2-JDK25.md)) was still active.

- **Tests:** 111/111 requests and 225/225 tests passed. The CBOM gate passed.
- **All handshakes:** [292 of 321 hybrid X25519MLKEM768](../../tests/reports/2026-12-09-cbom/tls-groups.tsv) (91 %).
- **tier-2 mTLS:** 48 of 53 hybrid. The 5 classical ones all come from `authority/authentication-provider-be`, which stays on JDK 21.
- **CBOM:** 3 of 3 tier-2 endpoints offer hybrid.
  - The first CBOM pass right after the run saw only 2 of 3: the probe of the authority gateway failed once, and the default probe got no answer either.
  - A manual `openssl s_client -groups X25519MLKEM768` against all three gateways then negotiated X25519MLKEM768, and so did a second CBOM pass. The report folder holds the second pass.

## Recommendation

- **Don't add sonar-cryptography to the CBOM pipeline.**
  - It found 9 assets, none of them quantum-vulnerable.
  - It missed every asset the migration is about, because Simpl configures them, and it got one key size wrong.
  - The live measurement (A1–A3) sees all of them with their real values.
- **It is still useful for a one-off code review.** It points to the code that holds the symmetric crypto, which is where a key size must be pinned:
  - `EncryptionSupport` should refuse keys shorter than 32 bytes, so the database encryption can't fall back to AES-128;
  - `ShaConverter` (iaa-common).
- **For upstream Simpl:** a crypto inventory for the source needs the configuration too. A rule could check Helm `values.yaml` for `keypair.algorithm`, `signature-algorithm` and `curve`. That is where the change to ML-DSA would happen ([PQC-ROADMAP.md](PQC-ROADMAP.md), B-steps).

## Rerun

```bash
# scanner (once): sonar-cryptography lib into ~/.m2, then CBOMkit-action against it
git clone --depth 1 --branch 1.8.0 https://github.com/cbomkit/sonar-cryptography.git
(cd sonar-cryptography && mvn -B -P sonar-cryptography-lib -DskipTests install)
git clone --depth 1 --branch v2.4.0 https://github.com/cbomkit/cbomkit-action.git
(cd cbomkit-action && mvn -B -DskipTests package)

# sources: one checkout per repo at the lab tag, e.g.
git clone --depth 1 --branch v3.0.7 https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway.git src/tier-2-gateway

CBOMKIT_ACTION_JAR=$PWD/cbomkit-action/target/CBOMkit-action.jar \
CBOMKIT_JAVA_JAR_DIR=$PWD/cbomkit-action/src/main/resources/java/scan \
  local-lab/security/cbom-sonar.sh src /tmp/sonar
local-lab/security/cbom-sonar-summary.py /tmp/sonar
```

[`cbom-sonar.sh`](cbom-sonar.sh) writes one `cbom.json` per repo and takes 12–25 s per repo. [`cbom-sonar-summary.py`](cbom-sonar-summary.py) prints only names, types and `file:line`. The per-repo CBOMs are not committed.
