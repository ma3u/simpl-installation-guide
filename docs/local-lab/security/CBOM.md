# Cryptography in Simpl-Open 4.1: CBOM and post-quantum readiness

Local lab `kind-simpl`, measured on 8 Dec 2026. Machine-readable CBOM: [cbom.cdx.json](cbom.cdx.json) (CycloneDX 1.6, 474 components incl. 205 crypto libraries from the SBOMs of 94 of 96 lab images, validated against the schema), measured from the live lab by [`cbom-collect.py`](cbom-collect.py) ([how](#regenerate-it), [numbers](cbom-summary.md), raw [facts](cbom-facts.json)); every local test run now writes a fresh one. It was measured with the [JDK 25 experiment](PQC-TIER2-JDK25.md) active, so the tier-2 endpoints show as hybrid; the tables below describe stock Simpl. Per-component evidence: [cbom-app-inventory.md](cbom-app-inventory.md).

## At a glance

Interactive version with tooltips and tables: [CBOM dashboard](https://ma3u.github.io/simpl-installation-guide/cbom-dashboard.html). Regenerated with every test run ([`cbom-dashboard.py`](cbom-dashboard.py)).

![Stat tiles: crypto assets, quantum-vulnerable assets, hybrid key exchange, post-quantum certificates, hybrid handshakes, CBOM gate](cbom-kpi.svg)

**Quantum-vulnerable or unencrypted assets by category.** Every one needs a post-quantum or encrypted replacement.

![Quantum-vulnerable or unencrypted assets by category](cbom-vulnerable.svg)

**When the assets must be gone:** allowlisted assets by target date in [`cbom-allowlist.yaml`](cbom-allowlist.yaml); ⚠ = due within 90 days.

![Allowlisted assets by target date](cbom-deadlines.svg)

**CA certificates: how long they stay valid.** Red with ✗: still valid after NIST's 2035 cut-off.

![CA certificates: valid until, against NIST's 2030 and 2035 dates](cbom-ca-lifetimes.svg)

## Short answers

**Which cryptography do we use?** Classical public-key cryptography everywhere: RSA-2048 (Keycloak tokens, ingress certificates, Kubernetes), ECDSA P-256 (the whole data-space trust chain from SimplCA to each participant, DID keys, proof JWTs) and Ed25519 (OpenBao transit key, VC issuer). Key exchange is X25519 or P-256 ECDHE. Data is encrypted with AES-256-GCM or AES-128-GCM, passwords are hashed with argon2id, SCRAM-SHA-256 or bcrypt.

**Are we post-quantum ready?** No. One hop is: browsers and Go clients that reach the cluster through ingress-nginx already get the hybrid key exchange X25519MLKEM768. Every other public-key operation is quantum-vulnerable: 18 of the 27 algorithms in the CBOM are quantum-vulnerable: RSA, elliptic-curve (ECDSA, ECDHE, X25519) and Ed25519, plus 3DES, which is weak anyway. Most important: the mTLS channel between participants (the tier-2 gateway, where data-space traffic flows) uses X25519 only. The symmetric parts (AES-256, SHA-384/512, argon2id) are fine.

**Is it important now?** Yes, and since the first week of December 2026 it is urgent, not a 2030 project ([background](#background-why-it-became-urgent)):
- **What changed.** On 30 Nov 2026 Anthropic published lattice-cryptanalysis research; on 2 Dec the NSA issued "Immediate Actions to Push Toward Post-Quantum Cryptography", backed the same day by Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle; on 5 Dec OpenAI and Anthropic said their researchers had independently found a classical (non-quantum) cryptanalytic advance against "at least one widely deployed public-key system", without naming it. The NSA asks for an inventory of every elliptic curve other than P-384 and P-521, and of EdDSA. **That is exactly Simpl's crypto:** P-256 for the whole data-space trust chain, X25519 between participants, Ed25519 for VCs.
- **What it does not mean.** No algorithm has been named as broken. The US agencies say the advances are "not an immediate and widespread threat"; Rob Joyce, former NSA cyber director: "There is no break of RSA" and elliptic curves are "still solid". So: act now, but no emergency shutdown.
- **Key exchange first.** Data recorded today can be decrypted later ("harvest now, decrypt later"), and health data under EHDS must stay confidential for decades. Hybrid X25519MLKEM768 stays safe even if X25519 falls, because ML-KEM still protects the key. ENISA's EUCC mechanisms (3 Dec 2026) recommend exactly this group. In the lab it is one base-image change ([JDK 25](PQC-TIER2-JDK25.md)).
- **Signatures and PKI next, not by 2030.** Our CAs are P-256 and valid until 2041 and 2056. Re-issuing them on P-384 (the NSA's interim choice) is a 2027 task now (roadmap C2), not a 2030 one; post-quantum signatures follow.

Deadlines moved too: the US federal deadline went from 2035 to 2030, Cloudflare moved its fully post-quantum target from 2029 to 2027, and Chrome stops trusting P-256 CA keys in public TLS from 15 Mar 2027. Some non-quantum weaknesses below (Kafka without TLS, 3DES) are still the cheapest to fix.

## Background: why it became urgent

Two different threats meet in December 2026:

1. **Quantum computers** (Shor's algorithm) break RSA and every elliptic curve, including X25519 and Ed25519. Nobody has built one big enough yet, but the estimates keep shrinking, and traffic recorded today can be decrypted the day one exists ("harvest now, decrypt later").
2. **AI-assisted classical cryptanalysis** is new. It needs no quantum computer, so if it hits an algorithm, that algorithm is weak *now*, for signatures as well as for encryption.

| When | What happened | Why it matters here |
|---|---|---|
| 2019 | Estimate: RSA-2048 needs ~20 million noisy qubits (Gidney, Ekerå) | the old "decades away" picture |
| Aug 2024 | NIST publishes ML-KEM (FIPS 203) and ML-DSA (FIPS 204) | the replacements exist |
| May 2025 | New estimate: RSA-2048 in under a week with under 1 million noisy qubits (Gidney) | 20× fewer qubits than in 2019 |
| Jun 2025 | EU roadmap: start by end of 2026, high-risk systems (health data) by end of 2030 | EHDS data spaces are high-risk |
| Mar 2026 | Reported estimate: 256-bit elliptic curves with under half a million qubits | ECC (our P-256, X25519, Ed25519) is not safer than RSA |
| Oct 2026 | NIST IR 8547 final: RSA and ECC deprecated after 2030, disallowed after 2035. JDK 25.0.5 turns on hybrid TLS by default | the cut-off dates, and a cheap fix for Java |
| 30 Nov 2026 | Anthropic publishes four lattice-cryptanalysis papers; cryptographers rate the attack far from practical | ML-KEM and ML-DSA stay the recommended choice, used as hybrids |
| 2 Dec 2026 | NSA: "Immediate Actions to Push Toward Post-Quantum Cryptography". Same day: Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI, Oracle back it; the US agencies say "not an immediate and widespread threat" | inventory every curve other than P-384/P-521, and EdDSA: all of Simpl's public-key crypto |
| 3 Dec 2026 | ENISA, EUCC agreed mechanisms v3: ML-KEM only as hybrid, X25519MLKEM768 for TLS 1.3 | the EU names the same group our JDK 25 test uses |
| 4 Dec 2026 | Chrome: no public TLS chains with P-256 CA keys from 15 Mar 2027 | P-256 CAs are being phased out in the web PKI |
| 5 Dec 2026 | OpenAI and Anthropic: independently found a classical cryptanalytic advance against "at least one widely deployed public-key system"; not named | if it is 256-bit curves (speculation, not confirmed), our trust chain is weak today |

**Why a data space is exposed.** Mosca's rule: if data must stay secret for *X* years and the migration takes *Y* years, you are late when *X + Y* exceeds the time *Z* until the attack works. Health data under EHDS: *X* = decades. Migrating a data-space PKI with every participant, connector and credential: *Y* = 3 to 5 years. *Z* is unknown and shrinking, and the 5 Dec finding may make it zero for one algorithm. So the key exchange has to be fixed now, and the PKI migration has to start now.

**What breaks in Simpl if 256-bit curves fall:**

| Asset | Algorithm | Consequence | Protected today? | Roadmap |
|---|---|---|---|---|
| Data-space traffic between participants (tier-2 mTLS) | X25519 key exchange | recorded traffic decrypted | stock: no; lab with JDK 25: yes (hybrid) | B1 |
| Browser and API traffic into the cluster | X25519MLKEM768 | – | **yes** (ingress-nginx, OpenSSL 3.5) | B5 |
| SimplCA, OnBoardingCA, participant certificates | ECDSA P-256 | anyone can impersonate a participant or onboard a fake one | no | C2 (P-384, Q1 2027), D1 |
| DID keys and proof JWTs | ES256 (P-256) | forged identity proofs | no | C1, D3 |
| Verifiable credentials, OpenBao transit key | Ed25519 | forged credentials and signatures | no | D3, D4 |
| Keycloak tokens | RS256 (RSA-2048) | forged tokens (only if RSA is hit; not on the NSA list) | no | D2 |

What is *not* known: which system the 5 Dec finding concerns, and the exact text of the NSA advisory and of ENISA's document (both read through press reports). Sources are listed under [Deadlines that apply](#deadlines-that-apply).

## What uses which algorithm

| Layer | Where | Algorithm | Quantum-safe? |
|---|---|---|---|
| Browser → cluster | ingress-nginx v1.15.1, OpenSSL 3.5.5 | TLS 1.3 **X25519MLKEM768** (hybrid), AES-256-GCM; TLS 1.2 ECDHE-RSA | **Key exchange yes**, certificate no |
| Ingress certificates | 20 host certificates | RSA-2048 keys, signed by the lab root CA (ECDSA P-256) | No |
| Participant ↔ participant | tier-2 gateway, Temurin 21.0.13 | TLS 1.3 **X25519** only, AES-128-GCM, mTLS with ECDSA P-256 on both sides | **No** (open to harvest now, decrypt later) |
| Data-space PKI | EJBCA CE 8.2.0.1 | SimplCA (P-256, valid to 2056) → OnBoardingCA (P-256, to 2041) → participant (P-256); ManagementCA RSA-3072; keys in a software token, no HSM | No |
| Identity tokens | Keycloak 26.4.7, 3 instances | RS256 with RSA-2048, RSA-OAEP 2048, HS512, AES-128 realm key | No (RSA); symmetric ok |
| Participant identity | authentication provider | ECDSA P-256 key pair, stored AES-256-GCM encrypted; ES256 proofs bound to the mTLS certificate; did:web with P-256 JsonWebKey2020 | No |
| Secrets | OpenBao 2.7.3 | Shamir 3 of 5, AES-256-GCM barrier, transit key `gaia-x-key1` Ed25519 | Storage yes, transit key no |
| Database | PostgreSQL 17.9, OpenSSL 3.0.2 | TLS 1.3 with ECDHE P-256, self-signed RSA-2048 certificate, SCRAM-SHA-256 | No (OpenSSL 3.0 has no ML-KEM) |
| Messaging | Kafka 4.2.1 (Strimzi) | Simpl services use **SASL/PLAIN without TLS** on port 9092; TLS listeners (RSA-4096 CAs) only for Strimzi internals; the external passthrough hosts `kafka0` and `kafka-bootstrap` offer only classical groups (JDK 21 broker) | No encryption at all on 9092 |
| Cache, service calls | Redis 7.2, HTTP inside the cluster | none | No encryption |
| Kubernetes | kind 1.37 | RSA-2048 CA, apiserver, etcd; service-account tokens RS256 | No |
| Verifiable credentials (paused services) | VC issuer, wallet, catalogue, signer, EDC 0.10.1 | Ed25519 did:key, ld-signatures, EU DSS 6.2, SHA-256 | No |

Crypto runtimes: Temurin 21.0.13 and Red Hat JDK 21 (no ML-KEM in TLS), OpenSSL 3.5.x in the service images (ML-KEM capable but not used for outgoing Java calls), OpenSSL 3.0.2 in PostgreSQL, **OpenSSL 1.1.1k and JDK 11 in EJBCA** (both out of date), Go 1.26–1.27 in OpenBao, Argo CD and cert-manager (hybrid key exchange on by default), Bouncy Castle 1.75–1.86 (has the PQC classes, none in use). From the image SBOMs (94 of 96 images): OpenSSL from 1.1.1 (EJBCA, two Debian 11 images) to 3.5.9; Bouncy Castle 1.69 to 1.86 (1.84 in 12 images); nimbus-jose-jwt 9.21 to 10.9.1; Go standard library 1.16 to 1.27 (X25519MLKEM768 by default only from Go 1.24); Tink 1.15.0 and EU DSS 6.2 in one image each.

How it was measured: `openssl s_client` (OpenSSL 4.1.1) against every endpoint with each key-exchange group; certificates read from all 55 TLS Secrets, EJBCA's database and the Kubernetes PKI (75 distinct); Keycloak public JWKS; PostgreSQL `pg_settings` and `pg_stat_ssl`; jar and library versions read from the images. No secret values were read.

## Readiness scorecard

| Area | Status | Blocker |
|---|---|---|
| Browser → ingress key exchange | **Ready** (hybrid ML-KEM negotiated) | ingress-nginx is retired since March 2026; the successor must keep OpenSSL ≥ 3.5 |
| Java service TLS (tier-2 mTLS, Kafka, JDBC, outgoing calls) | Not ready (lab: tier-2 proven with JDK 25) | JDK 21. **JDK 25.0.5 (Oct 2026) enables X25519MLKEM768 by default** (JEP 527 backport); in the lab the tier-2 mTLS became hybrid with it ([experiment](PQC-TIER2-JDK25.md)); JDK 21 backport only expected in 2027 |
| PostgreSQL TLS | Not ready | OpenSSL 3.0.2; needs a base image with OpenSSL ≥ 3.5 (and PostgreSQL 18 `ssl_groups` to set the group) |
| Data-space PKI (EJBCA) | Not ready | CE 8.2 cannot issue ML-DSA. CE 9.6 (Sept 2026) supports composite (classical + ML-DSA) certificates; pure ML-DSA in CE is unverified; HSM tokens now need the Enterprise edition |
| Keycloak tokens | Not ready | No released Keycloak signs with ML-DSA (planned for Keycloak 27). The tier-1 gateway accepts only RSA keys, so it must change too |
| JOSE / DID / VC signatures | Not ready | RFC 9964 (ML-DSA for JOSE/COSE) exists since May 2026; the W3C quantum-resistant VC cryptosuites are only a first draft; nimbus-jose-jwt support not checked |
| OpenBao | Partly | 2.7 has hybrid TLS and ML-DSA in PKI and transit; our transit key is Ed25519 |
| Symmetric, hashes, passwords | **Ready** | AES-128 realm key and AES-128-GCM on tier-2 are acceptable (NIST category 1); AES-256 preferred |

## Fix first: weaknesses that do not need a quantum computer

1. **Kafka without encryption.** All Simpl services send SASL/PLAIN credentials and messages in clear text on port 9092. Switch them to TLS. In the lab since 9 Dec 2026, every running client uses SASL_SSL on a new listener 9095; the paused data-exchange clients still use 9092 ([B2](PQC-B2-KAFKA.md)).
2. **OpenBao unseal keys stored next to the vault.** All 5 Shamir key shares and the root token are Kubernetes Secrets in `common` (`secrets-unseal-keys`, `secrets-root-token`), which cancels the 3-of-5 split. Lab-acceptable, never in production: use auto-unseal with a KMS or HSM.
3. **EJBCA runtime out of date.** OpenSSL 1.1.1k (end of life since Sept 2023), JDK 11.0.21, Bouncy Castle 1.75. The CA keys sit in a software token without HSM.
4. **PostgreSQL's cipher setting names 3DES** (`ssl_ciphers=HIGH:MEDIUM:+3DES`) for TLS 1.2. Its OpenSSL 3.0.2 has no 3DES or MEDIUM suites, so nothing weak is offered; the CBOM counted the setting text until 9 Dec 2026 and now records what OpenSSL expands it to. Set to `HIGH:!aNULL:!MEDIUM:!3DES` in the lab anyway, so an older OpenSSL can't bring 3DES back ([B3](PQC-B3-B4.md)).
5. **Keycloak** advertised RSA1_5 encryption and accepted PKCE `plain`. Done in the lab on 9 Dec 2026: RSA1_5 is switched off in the Keycloak build, and browser clients require PKCE S256 ([B4](PQC-B3-B4.md)). The discovery document still lists `plain`; Keycloak has no switch for that list.
6. **Plain HTTP and Redis inside the cluster.** Acceptable on one node; on a shared cluster add a mesh or TLS.
7. **A hard-coded example EC private key** in `repos/authority-iaa-chart/charts/templates/walt.id/verifier-api2-config-map.yaml:89` (walt.id example, only used with `oid4vp.enabled`, not deployed here). Report it upstream.
8. **Not cryptography, but found on the way:** CVE-2026-126086 / GHSA-c428-7pwp-hf5x (19 Nov 2026, CVSS 4.0 8.8), credential-verification bypass in the EDC decentralized-claims, JWT and LDP verifiable-credential modules. **Simpl is not affected in this build:** connector-be 1.1.3 bundles EDC 0.10.1 and none of the named modules (checked in the image's `connector.jar` on 8 Dec 2026; Simpl authenticates participants with its own tier-2 mTLS instead of DCP). The advisory lists no version range, so repeat the check when Simpl moves to EDC 1.x with DCP.

## Deadlines that apply

| Source | What it says | Checked |
|---|---|---|
| EU, NIS Cooperation Group roadmap (June 2025) | Start the transition by end of 2026, high-risk use cases by end of 2030, the rest as far as feasible by 2035 | yes |
| EU Quantum Act, proposal (Nov 2026) | Public administrations under NIS2 must buy PQC and crypto-agile solutions; still a proposal | yes |
| BSI TR-02102-1 (Jan 2026) | Classical-only key agreement recommended only until end of 2031 (2030 for very high protection); hybrid recommended; ML-KEM-768/1024, ML-DSA-65/87 | yes |
| NIST IR 8547, final (Oct 2026) | RSA, ECDSA, EdDSA, (EC)DH deprecated after 2030, disallowed after 2035 | yes |
| NSA advisory "Immediate Actions to Push Toward Post-Quantum Cryptography" (2 Dec 2026) | Inventory public-key algorithms (every curve other than P-384/P-521, and EdDSA), modernize PKI, triage equipment that can't be updated, TLS 1.3 with approved profiles; P-384 or RSA-3072 as interim choice | reported (CyberScoop, The Register, i-scoop; NSA PDF not read) |
| Industry statement (2 Dec 2026) | Amazon, Anthropic, Apple, Cloudflare, Google, Microsoft, OpenAI, Oracle "strongly support the guidance"; move to NIST PQC "as soon as possible" | reported |
| ENISA, EUCC agreed cryptographic mechanisms v3 (3 Dec 2026) | ML-KEM only as hybrid; X25519MLKEM768 recommended for TLS 1.3; RSA from 3,000 bits | reported (i-scoop), document not read |
| OpenAI and Anthropic (5 Dec 2026) | Independently found a classical cryptanalytic advance against at least one widely deployed public-key system; not named. Speculation (not confirmed) points at 256-bit curves | reported; speculation marked as such |
| US federal deadline | Moved from 2035 to 2030 by executive order | reported (CyberScoop) |
| CNSA 2.0 (NSA, FAQ Dec 2024) | New national-security acquisitions compliant from 1 Jan 2027, mandatory by end of 2031; ML-KEM-1024, ML-DSA-87 | reported |
| US joint statement ONCD, NSA, CISA (2 Dec 2026) | AI companies disclosed discoveries affecting "some cryptography currently in use"; no immediate and widespread threat; accelerate the transition | yes |
| Chrome Root Program (4 Dec 2026) | From 15 Mar 2027, Chrome blocks public TLS chains with a P-256 **CA** key | yes; does not hit our private CAs, check the public CA used on STACKIT |

Sources: [EU PQC policy](https://digital-strategy.ec.europa.eu/en/policies/post-quantum-cryptography), [Quantum Act FAQ](https://digital-strategy.ec.europa.eu/en/faqs/quantum-act-explained), [BSI TR-02102-1](https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/Publications/TechGuidelines/TG02102/BSI-TR-02102-1.pdf), [NIST IR 8547](https://csrc.nist.gov/pubs/ir/8547/final), [joint statement](https://www.cisa.gov/news-events/news/joint-statement-recent-advances-cryptographic-and-cybersecurity-capabilities), [Chrome P-256 CAs](https://groups.google.com/a/ccadb.org/g/public/c/E4M_IG6VT_o), [NSA advisory (CyberScoop)](https://cyberscoop.com/nsa-post-quantum-cryptography-advisory/), [AI findings and ENISA (i-scoop)](https://www.i-scoop.eu/post-quantum-cryptography-ai-alarm/), [Rob Joyce (The Register)](https://www.theregister.com/security/2026/12/04/calm-the-fud-down-and-use-post-quantum-cryptography-says-former-nsa-cyber-boss/5314463), [RFC 10024 hybrid TLS](https://www.rfc-editor.org/rfc/rfc10024), [RFC 9964 ML-DSA in JOSE](https://datatracker.ietf.org/doc/html/rfc9964), [JDK 25.0.5 release notes](https://builds.shipilev.net/backports-monitor/release-notes-25.0.5.txt), [EJBCA CE 9.6](https://www.ejbca.org/resources/new-release-announcement-ejbca-community-edition-9-6/), [ingress-nginx retirement](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/), [EDC advisory](https://github.com/advisories/GHSA-c428-7pwp-hf5x).

## Roadmap and the JDK 25 experiment

- **[PQC-ROADMAP.md](PQC-ROADMAP.md)**: the plan, starting with CBOM automation and the low-hanging fruit, then crypto agility (2027), post-quantum signatures (by 2030) and removing classical algorithms (2035).
- **[PQC-TIER2-JDK25.md](PQC-TIER2-JDK25.md)**: the cheapest fix, tested on 8 Dec 2026. With the same Simpl jars on JDK 25.0.5, all 23 captured participant-to-participant handshakes used X25519MLKEM768 (before: X25519), and Phase A passed 111/111 requests and 225/225 tests. In a full test run, hybrid handshakes went from 79 % (tier-2: 0 of 34) on JDK 21 to 94 % (tier-2: 19 of 22) with the experiment.

## What Simpl upstream needs

Most of this cannot be fixed in one installation, because the algorithms are hard-wired in the components: ECDSA P-256 in the onboarding and authentication provider, RSA-only in the tier-1 gateway, Ed25519 in the VC services, JDK 21 in all images. Suggested contributions:
1. A CBOM per release (this file as a start) and an owner for crypto agility.
2. Base images on JDK 25.0.5+ (hybrid TLS by default).
3. Configurable signature algorithms in onboarding, authentication provider, tier-1 gateway and VC services.
4. Kafka over TLS by default in the charts, and no example private keys in the charts.

**EDC 1.0, the next connector, does not address post-quantum cryptography yet** (checked 8 Dec 2026 against `eclipse-edc/Connector` at v1.0.0-RC9, released 3 Dec 2026):
- **Signatures:** the token and credential code signs and verifies only EC (P-256 family), RSA and Ed25519 (`CryptoConverter`, `JwkParser`); no ML-DSA. No code, issue or pull request in the `eclipse-edc` organisation mentions ML-DSA, ML-KEM or post-quantum. The Decentralized Claims Protocol 1.0 has no post-quantum profile either.
- **Building blocks are there:** EDC depends on Bouncy Castle 1.87 (ML-DSA and ML-KEM classes), nimbus-jose-jwt 10.11 and Tink 1.24. Adding ML-DSA (RFC 9964) means changes in EDC's key handling, the DID documents and the DCP credential formats.
- **Key exchange comes from the JDK:** EDC's HTTP calls (Dataspace Protocol, DCP) use the JVM's TLS, so a JDK 25.0.5+ runtime makes them hybrid without code changes. The IdentityHub sample image is on `eclipse-temurin:24.0.2`, which has no hybrid TLS; operators should build on 25.0.5+.
- So when Simpl moves to EDC 1.0, the same two-speed plan applies: hybrid key exchange via the runtime now, post-quantum signatures only after upstream work in EDC and DCP. An upstream issue for EDC is worth raising.

## Which tools build the CBOM

No ready-made CBOM product. The CBOM is built by our own scripts in this folder, which measure the running lab, plus three standard open-source tools for the parts they do best:

| Tool | Role |
|---|---|
| **Our scripts** ([`cbom-collect.py`](cbom-collect.py), [`cbom.py`](cbom.py), [`cbom-tls-groups.sh`](cbom-tls-groups.sh), [`cbom-diff.py`](cbom-diff.py), [`cbom-gate.py`](cbom-gate.py), [`cbom-dashboard.py`](cbom-dashboard.py)) | Collect the facts, write the CycloneDX 1.6 CBOM, compare runs, gate CI, draw the charts. Python standard library (PyYAML only if installed); Kubernetes access through `kubectl`, read-only. |
| **[Trivy](https://github.com/aquasecurity/trivy)** (via [`cbom-sboms.sh`](cbom-sboms.sh)) | CycloneDX SBOMs of the lab images. The crypto libraries and their versions (OpenSSL, Bouncy Castle, Tink, nimbus-jose-jwt, …) come from these. |
| **OpenSSL ≥ 3.5** (`openssl s_client`) | Probes every TLS endpoint once per key-exchange group, to see whether it accepts hybrid X25519MLKEM768. |
| **tshark** (in the [netshoot](https://github.com/nicolaka/netshoot) container) | Records the key-exchange group of every real handshake during the test run, from the ServerHello. Handshake metadata only, no payload. |

**Why not a ready-made scanner:** scanners read source code or image contents. They can't see what a running system actually negotiates, and for Simpl that is what matters most: the key exchange between participants, the lifetimes of the issued CAs and the listeners without TLS. Measuring the live lab also shows the effect of a change, as the [JDK 21 vs JDK 25 run](PQC-TIER2-JDK25.md#full-test-run-before-and-after) did.

**Scanners to evaluate next** (roadmap A6, [PQC-ROADMAP.md](PQC-ROADMAP.md)), for what we can't see from outside:

- [CBOMkit-theia](https://github.com/cbomkit/cbomkit-theia) (CBOMkit project, formerly under the Post-Quantum Cryptography Alliance): certificates and keys inside the container images;
- [sonar-cryptography](https://github.com/cbomkit/sonar-cryptography) (same project): crypto API calls in Simpl's Java source.

Both write CycloneDX CBOMs too. **CBOMkit-theia is tested** ([CBOM-A6-THEIA.md](CBOM-A6-THEIA.md), 15 lab images): it adds private key files shipped in images (ingress-nginx test fixtures, Spilo's snake-oil key, both unused) and the public root CAs and package-signing keys of the base images, but none of the runtime assets, the negotiated key exchange or the Java keystores. Rerun with [`cbom-theia.sh`](cbom-theia.sh) and [`cbom-theia-summary.py`](cbom-theia-summary.py). **sonar-cryptography is tested** too ([CBOM-A6-SONAR.md](CBOM-A6-SONAR.md), 13 repos at the lab tags): it finds the symmetric crypto with literal algorithm names (AES-GCM, SHA-256/384, SecureRandom), but not the ECDSA key pairs and signatures, whose algorithms come from Helm values, and it reports the AES key size wrong (AES-128; the lab key is 256 bit). Rerun with [`cbom-sonar.sh`](cbom-sonar.sh) and [`cbom-sonar-summary.py`](cbom-sonar-summary.py).

## Regenerate it

The CBOM is measured from the running lab, not written by hand (roadmap A1 to A4). Every local `tests/run-all.sh` does this on its own and puts the results next to the test report; `CBOM=0` switches it off.

| Step | Script | Writes |
|---|---|---|
| 1. Crypto libraries of every lab image (once per image version, cached; ~1 h for all images the first time) | [`cbom-sboms.sh`](cbom-sboms.sh) (Trivy CycloneDX SBOMs) | `~/.cache/simpl-cbom/sbom/*.cdx.json` |
| 2. Handshakes during the Bruno run: key-exchange group per client → server | [`cbom-tls-groups.sh`](cbom-tls-groups.sh) `<out.tsv> <command>` (tshark in the kind node, handshake metadata only) | `tls-groups.tsv` |
| 3. Facts from the live lab: every ingress host and tier-2 load balancer probed with each group, certificates from Secrets, EJBCA and the Kubernetes PKI, Keycloak keys and advertised algorithms, PostgreSQL, Kafka, OpenBao, Redis, JDK/OpenSSL version per running image | [`cbom-collect.py`](cbom-collect.py) (read-only; needs OpenSSL ≥ 3.5 as probe client) | `cbom-facts.json` |
| 4. CycloneDX 1.6 CBOM and readiness numbers; keys that can't be seen from outside come from [`cbom-manual.json`](cbom-manual.json), each with its evidence | [`cbom.py`](cbom.py) `cbom-facts.json -o cbom.cdx.json --summary cbom-summary.md` | `cbom.cdx.json`, `cbom-summary.md` |
| 5. What changed since the last CBOM (readiness numbers, assets added, removed, changed) | [`cbom-diff.py`](cbom-diff.py) `old new -o cbom-diff.md` | `cbom-diff.md` |
| 6. Gate: every quantum-vulnerable or unencrypted asset needs an entry in [`cbom-allowlist.yaml`](cbom-allowlist.yaml) with owner, target date and roadmap step; unlisted assets and overdue entries fail | [`cbom-gate.py`](cbom-gate.py) `cbom.cdx.json -o cbom-gate.md` (exit 1 on fail); CI: [`cbom-gate.gitlab-ci.yml`](cbom-gate.gitlab-ci.yml) | `cbom-gate.md` |
| 7. Charts: stat tiles, vulnerable assets by category, deadlines, CA lifetimes, trend over runs, handshakes | [`cbom-dashboard.py`](cbom-dashboard.py) `cbom.cdx.json --gate cbom-gate.json --tls tls-groups.tsv --history '<earlier CBOMs>'`; `--tls-compare 'JDK 21=<a.tsv>' 'JDK 25=<b.tsv>'` compares handshake captures of two runs | `cbom-*.svg`, `cbom-dashboard.html` |

By hand, from the repository root:

```bash
local-lab/security/cbom-collect.py -o /tmp/cbom-facts.json --sbom-dir ~/.cache/simpl-cbom/sbom
local-lab/security/cbom.py /tmp/cbom-facts.json -o /tmp/cbom.cdx.json --summary /tmp/cbom-summary.md
local-lab/security/cbom-diff.py local-lab/security/cbom.cdx.json /tmp/cbom.cdx.json
local-lab/security/cbom-gate.py /tmp/cbom.cdx.json --json /tmp/cbom-gate.json
local-lab/security/cbom-dashboard.py /tmp/cbom.cdx.json --gate /tmp/cbom-gate.json
```

No secret values are read. The laptop's corporate TLS-inspection CA (Secret `cert-manager/corporate-ca`) is kept with key type, size and validity only; its name is redacted (`CBOM_REDACT_SECRETS`).

## Not covered or not verified

- STACKIT: endpoints did not answer on 8 Dec 2026, so its public certificates and TLS settings are not in the CBOM.
- Data-service keys stored in OpenBao KV (EDC, signer, wallet) were not read.
- Whether nimbus-jose-jwt 10.9 supports ML-DSA (RFC 9964).
- Whether EJBCA Community Edition can issue pure ML-DSA certificates.
- The exact text of the NSA advisory of 2 Dec 2026 and of ENISA's EUCC mechanisms v3; which public-key system the 5 Dec finding concerns.
