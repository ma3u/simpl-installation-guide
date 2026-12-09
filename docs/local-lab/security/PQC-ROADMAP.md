# Post-quantum roadmap for Simpl-Open (8 Dec 2026, pulled forward after the December alerts)

Starting point: [CBOM.md](CBOM.md) (what we use, and the readiness scorecard) and the [JDK 25 experiment](PQC-TIER2-JDK25.md) (hybrid key exchange between participants proven in the lab). Deadlines behind the dates: EU roadmap (start by end of 2026, high-risk by end of 2030), BSI TR-02102-1 (classical-only key agreement until end of 2031), NIST IR 8547 (RSA and ECC deprecated after 2030, disallowed after 2035).

The order follows risk and cost:
1. Know what we have, and keep knowing it (CBOM automation).
2. Close "harvest now, decrypt later" where it is cheap (key exchange).
3. Make algorithms replaceable (crypto agility).
4. Switch signatures and certificates.

## Update 8 Dec 2026: the risk is high now

Since the NSA's call for "immediate actions" (2 Dec 2026) and the classical cryptanalytic finding that OpenAI and Anthropic reported on 5 Dec (one widely used public-key system, not named), the dates below are pulled forward. The NSA asks for an inventory of every curve other than P-384 and P-521, and of EdDSA: that is Simpl's P-256 trust chain, X25519 key exchange and Ed25519 VC keys ([CBOM.md](CBOM.md#short-answers)).

| What | Before | Now |
|---|---|---|
| Inventory and gate (A1 to A5) | end of Jan 2027 | **done** 8 Dec 2026 |
| Hybrid key exchange between participants (B1: JDK 25 for all Simpl Java images) | lab, end of Jan 2027 | lab **now**, upstream merge request in Dec 2026; recommend it for every production deployment |
| Re-issue SimplCA and OnBoardingCA on P-384 with lifetimes before 2035 (C2) | 2027 | **Q1 2027** |
| Configurable signature algorithms (C1) | 2027 | **start now**: it is the precondition for moving off P-256 quickly |
| Kafka over TLS (B2) | end of Jan 2027 | unchanged; unencrypted today, independent of quantum |

**Contingency if the 5 Dec finding is disclosed as 256-bit elliptic curves** (P-256, X25519, Ed25519; this is speculation today, not confirmed):
1. Key exchange: force hybrid only where JDK 25 runs (tier-2 `jdk.tls.namedGroups=X25519MLKEM768`), and pin the ingress groups (B5).
2. Trust chain: re-issue SimplCA, OnBoardingCA and all participant certificates on P-384 at once (C2 becomes an emergency change; it needs C1 in the authentication provider, whose key pair is fixed to P-256 today).
3. Tokens and proofs: ES256 proofs and P-256 DID keys move to ES384; Ed25519 VC and transit keys to ML-DSA (OpenBao 2.7) or P-384.
4. Re-run the CBOM and the gate (`tests/run-all.sh`); the allowlist entries for P-256, X25519 and Ed25519 get a target date in days, not years.

**Where** says who can do it: *lab* (this repository), or *upstream* (a merge request or issue for the Simpl team).

## Phase 0: now to end of January 2027

### A. CBOM automation

Goal: every lab test run and every Simpl release produces a fresh CBOM, a diff, and a gate. **A1 to A5 are done (8 Dec 2026):** every local `tests/run-all.sh` now writes a CBOM measured from the live lab, its diff, the handshake capture and the gate result; how it works is in [CBOM.md](CBOM.md#regenerate-it).

| # | Step | Where | Effort | Done when |
|---|---|---|---|---|
| A1 ✅ | **Live collector** [`cbom-collect.py`](cbom-collect.py): <ul><li>reads all TLS Secrets (key type and size, signature, expiry);</li><li>probes every ingress host and tier-2 load balancer with each key-exchange group (`openssl s_client -groups`);</li><li>reads the Keycloak JWKS, PostgreSQL `pg_settings`, Kafka listeners and the OpenBao listener;</li><li>reads the JDK, OpenSSL and Go versions per image.</li></ul> It writes `cbom-facts.json`; [`cbom.py`](cbom.py) builds the CBOM from it. Keys that can't be seen from outside come from [`cbom-manual.json`](cbom-manual.json), each with its evidence. | lab | M (2–3 days) | done: 262 components from the live lab (the hand-made CBOM had 90), new: Keycloak's advertised algorithms and the Kafka passthrough endpoints. With all SBOMs (A2): 474 components, including Tink, EU DSS and EJBCA's OpenSSL 1.1.1k |
| A2 ✅ | **Crypto libraries from the SBOMs** ([`cbom-sboms.sh`](cbom-sboms.sh), Trivy, cached per image; 94 of 96 lab images scanned on 8 Dec 2026, 205 crypto libraries in the CBOM). The Trivy scan ([security scanning](https://github.com/ma3u/simpl-installation-guide/blob/main/docs/security-scanning.md)) already writes a CycloneDX SBOM per image. Take bcprov, nimbus-jose-jwt, Tink, OpenSSL and JDK versions from there, for all 81 images, including STACKIT's amd64 images. | lab | S | library entries for all 81 images, not only the running ones |
| A3 ✅ | **Handshake evidence** ([`cbom-tls-groups.sh`](cbom-tls-groups.sh)). Turn the packet capture of the JDK 25 experiment into a script: `tshark` on the node while the Bruno trust folder runs, counting key-exchange groups per client → server. | lab | S | `tls-groups.tsv` in each test report |
| A4 ✅ | **Into the test run** (`CBOM=0` switches it off; diff by [`cbom-diff.py`](cbom-diff.py)). `tests/run-all.sh` writes `cbom.cdx.json`, `cbom-diff.md` and `tls-groups.tsv` to `tests/reports/<date>/`. | lab | S | CBOM next to every test report |
| A5 ✅ | **CI gate**, like the Trivy gate: [`cbom-gate.py`](cbom-gate.py) fails when a quantum-vulnerable or unencrypted asset (algorithm, CA, key, classical-only TLS endpoint, plaintext listener) is not in [`cbom-allowlist.yaml`](cbom-allowlist.yaml), or when an entry is past its target date. Each entry carries an owner, a target date and its roadmap step. Runs in every test report, as a GitHub Actions workflow on the mirror (baseline and newest report, weekly) and as a GitLab include for upstream ([`cbom-gate.gitlab-ci.yml`](cbom-gate.gitlab-ci.yml)). | lab, then upstream | S | done 8 Dec 2026: 64 assets in 21 entries, PASS; a new RSA key, CA or classical endpoint without an entry fails (tested) |
| A6 | **Evaluate scanners** for the parts we can't see from outside:<ul><li>[CBOMkit-theia](https://github.com/cbomkit/cbomkit-theia): certificates and keys inside images. ✅ Done 9 Dec 2026, [CBOM-A6-THEIA.md](CBOM-A6-THEIA.md): two shipped key files, no post-quantum algorithm, no replacement for the live measurement;</li><li>[sonar-cryptography](https://github.com/cbomkit/sonar-cryptography): crypto calls in Simpl's Java source. ✅ Done 9 Dec 2026, [CBOM-A6-SONAR.md](CBOM-A6-SONAR.md): 9 assets in 13 repos, none quantum-vulnerable; it misses the ECDSA keys and signatures because Simpl configures them;</li><li>result: neither adds findings that matter for the migration beyond A1–A3, so neither joins the pipeline. Today's tools: [CBOM.md](CBOM.md#which-tools-build-the-cbom).</li></ul> | lab | S | a short comparison note |
| A7 | **Readiness numbers** in the report header:<ul><li>share of handshakes that are hybrid;</li><li>number of quantum-vulnerable assets;</li><li>CAs valid beyond 2035;</li><li>images on JDK < 25.0.5.</li></ul> | lab | S | numbers tracked per release |

### B. Low-hanging fruit (each about one day, no protocol change)

| # | Step | Where | Effort | Effect |
|---|---|---|---|---|
| B1 | **All Simpl Java images on JDK 25.0.5+** ✅ lab, 9 Dec 2026: all Simpl back ends of the IAA core except the authority's authentication provider (kept on JDK 21 as control); 42 of 43 handshakes from Simpl pods hybrid ([results](PQC-TIER2-JDK25.md#all-simpl-back-ends-on-jdk-25-and-the-ingress-groups-pinned-roadmap-b1-and-b5-9-dec-2026)). (proven for tier-2: [experiment](PQC-TIER2-JDK25.md)). In the lab: `BASE=eclipse-temurin:25.0.5_8-jdk-alpine-3.24` in `native/build.sh` for all back ends, including the authority's authentication provider. Upstream: a merge request per base image; the first two (tier-2 gateway, authentication provider) are prepared in [pqc-upstream/](pqc-upstream/README.md), issue [#85](https://github.com/ma3u/simpl-installation-guide/issues/85), upstream [tier-2-gateway#2](https://code.europa.eu/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway/-/issues/2). | lab, upstream | S lab / M upstream | hybrid ML-KEM on every Java-to-Java and Java-to-ingress TLS connection, with no code change |
| B2 | **Kafka over TLS.** Simpl services move from SASL/PLAIN on 9092 (no encryption) to SASL_SSL. ✅ lab, 9 Dec 2026, for every running client: new listener `intsasltls` on 9095 (SASL/PLAIN plus TLS; 9093 needs client certificates), 12 client configurations switched by [`36-kafka-tls.sh`](../36-kafka-tls.sh); references to the plaintext listener 27 → 14, the rest are paused data-exchange clients and the control ([results](PQC-B2-KAFKA.md)). | lab, upstream (chart values) | M | credentials and messages encrypted at all; hybrid once B1 is done |
| B3 | **PostgreSQL ciphers:** `ssl_ciphers = 'HIGH:!aNULL:!MEDIUM:!3DES'`. ✅ lab, 9 Dec 2026 ([`35-crypto-hardening.sh`](../35-crypto-hardening.sh)). No effect on the wire: the image's OpenSSL 3.0.2 offered no 3DES suite before either ([results](PQC-B3-B4.md)). | lab, upstream | S | no 3DES |
| B4 | **Keycloak realms:** remove RSA1_5, allow PKCE `S256` only, AES-256 realm key. ✅ lab, 9 Dec 2026: RSA1_5 off in all 7 realms, PKCE S256 required for the public browser clients, realm AES keys 256 bit ([results](PQC-B3-B4.md)). | lab, upstream (realm import) | S | removes legacy options |
| B5 | **Pin the ingress groups:** `ssl-ecdh-curve: X25519MLKEM768:X25519:prime256v1:secp384r1` in the controller ConfigMap, so a later image or base change can't silently drop hybrid. ✅ lab, 9 Dec 2026 ([`01-prerequisites.sh`](../01-prerequisites.sh)); P-521, X448 and FFDHE are no longer accepted. | lab, upstream | S | hybrid stays guaranteed at the edge |
| B6 | **Example private key in a chart:** issue for the walt.id verifier ConfigMap (`authority-iaa-chart`, line 89). | upstream | S | no shared private key in the charts |
| B7 | **Document the OpenBao unseal setup:** in production, auto-unseal with KMS or HSM, never all key shares as Secrets. | lab doc, upstream doc | S | correct guidance |
| B8 | **EDC check stays green.** Simpl's connector-be 1.1.3 uses EDC 0.10.1 *without* the modules named in CVE-2026-126086 (checked 8 Dec 2026). Repeat the check when Simpl moves to EDC 1.x with DCP. | lab | S | part of A2 |

## Phase 1: 2027, crypto agility and the harder transport cases

| # | Step | Where | Notes |
|---|---|---|---|
| C1 | **Configurable signature algorithms** in onboarding, authentication provider (key pair today fixed to P-256), tier-1 gateway (accepts RSA keys only) and the VC services (Ed25519). | upstream | precondition for every later signature change |
| C2 | **Re-issue SimplCA (to 2056) and OnBoardingCA (to 2041)** with lifetimes ending before 2035, on P-384 as the NSA stopgap. Plan an HSM. | upstream, operators | today's CAs outlive NIST's 2035 cut-off |
| C3 | **EJBCA CE 8.2 → 9.6+.** Newer runtime (today OpenSSL 1.1.1k, JDK 11). Then test composite (classical + ML-DSA) participant certificates in the lab. | lab, then upstream | HSM tokens now need the Enterprise edition |
| C4 | **Replace ingress-nginx** (retired March 2026) with a Gateway API implementation that keeps hybrid ML-KEM, verified with A3. | lab, upstream | |
| C5 | **PostgreSQL with OpenSSL ≥ 3.5** (and PostgreSQL 18 `ssl_groups`). | lab, upstream | last classical-only TLS in the core |
| C6 | **Keycloak and Kafka on JDK 25** (Red Hat images today on JDK 21); otherwise wait for the JEP 527 backport to JDK 21, expected in 2027. | lab, upstream | |
| C7 | **ML-KEM-1024 profile** (SecP384r1MLKEM1024) for deployments with very high protection needs (BSI, CNSA 2.0). | upstream | configuration, after B1 and B5 |

## Phase 2: by end of 2030, post-quantum signatures (high-risk use cases first)

| # | Step | Notes |
|---|---|---|
| D1 | **Participant certificates and CAs:** composite ML-DSA first (BSI recommends hybrid), pure ML-DSA-65/87 later. | needs C1 to C3 |
| D2 | **Keycloak tokens with ML-DSA** (planned for Keycloak 27); the tier-1 gateway must accept them. | needs C1 |
| D3 | **JOSE proofs** (ES256 today) with ML-DSA per RFC 9964. **DID documents and verifiable credentials** with the W3C quantum-resistant cryptosuites once they are stable (first draft June 2026). | check nimbus-jose-jwt support |
| D4 | **OpenBao transit key** `gaia-x-key1` from Ed25519 to ML-DSA (OpenBao 2.7 supports it). | |
| D5 | **Kubernetes PKI and service-account tokens** follow the Kubernetes and cloud providers' roadmaps. | not Simpl-specific |

## Phase 3: 2031 to 2035, remove the classical algorithms

- Switch off classical-only key exchange (X25519 or P-256 without ML-KEM) by end of 2031, per BSI.
- No RSA or ECC signatures after 2035, per NIST IR 8547. The CBOM gate (A5) enforces this with an empty allowlist.

## Milestones

| When | Milestone | Proof |
|---|---|---|
| ✅ 8 Dec 2026 | CBOM generated from the live lab (A1 to A4) | `tests/reports/<date>/cbom.cdx.json` |
| end of Jan 2027 | Lab fully hybrid between Java services (B1); Kafka encrypted (B2); quick fixes B3 to B5 | `tls-groups.tsv`: 100 % hybrid inside the lab except PostgreSQL |
| Q1 2027 | Upstream merge requests for B1 to B6 and the CBOM CI gate (A5, ready in the lab) | merge requests on code.europa.eu |
| Q1 2027 | CA re-issue on P-384 (C2), crypto agility started (C1) | new SimplCA and OnBoardingCA in the CBOM, valid before 2035 |
| 2027 | Crypto agility done (C1), EJBCA 9.6 C3, ingress replacement C4 | lab test with composite certificates |
| 2030 | Post-quantum signatures D1 to D4 for high-risk use cases (health data under EHDS) | CBOM: no quantum-vulnerable signature in the data-space trust chain |
| 2035 | No classical public-key cryptography left | CBOM gate with an empty allowlist |
