# Post-quantum key exchange between participants with JDK 25 (lab experiment, 8 Dec 2026)

**Result:** with the same official Simpl jars on Temurin 25.0.5 instead of 21, the mTLS between participants (authentication provider → tier-2 gateway) negotiates the hybrid post-quantum key exchange **X25519MLKEM768** for every handshake. No code or configuration change was needed. All Phase A tests pass (111/111 requests, 225/225 tests) and memory stays the same or drops slightly.

Why it matters: the tier-2 mTLS carries the traffic between data-space participants. On JDK 21 it used X25519 only, so recorded traffic could be decrypted later by a quantum computer ("harvest now, decrypt later"), see [CBOM.md](CBOM.md). JDK 25.0.5 (20 Oct 2026) enables X25519MLKEM768 by default (JEP 527, backported from JDK 27, [release notes](https://builds.shipilev.net/backports-monitor/release-notes-25.0.5.txt)).

## What was changed

| Component | Namespaces | Image | JDK |
|---|---|---|---|
| tier-2 gateway 3.0.7 (mTLS server) | authority, provider, consumer | `simpl-local/tier-2-gateway:3.0.7-arm64-jdk25` | 21.0.13 → **25.0.5** |
| tier-2 proxy 1.7.2 | authority, provider, consumer | `simpl-local/tier-2-proxy:1.7.2-arm64-jdk25` | 21.0.13 → **25.0.5** |
| authentication provider 3.0.7 (mTLS client) | provider, consumer | `simpl-local/authentication-provider-be:3.0.7-arm64-jdk25` | 21.0.13 → **25.0.5** |
| authentication provider 3.0.7 | authority | unchanged, left on JDK 21 on purpose | 21.0.13 |

Built with the lab's [native/Dockerfile](../native/Dockerfile) (official jar on a new Java base), only the base differs:

```bash
docker build --platform linux/arm64 -f local-lab/native/Dockerfile \
  --build-arg SRC=code.europa.eu:4567/simpl/simpl-open/security/access-control-and-trust/supporting-security-services/gateway/tier-2-gateway:3.0.7 \
  --build-arg BASE=eclipse-temurin:25.0.5_8-jdk-alpine-3.24 \
  -t docker.io/simpl-local/tier-2-gateway:3.0.7-arm64-jdk25 local-lab/native
```

```bash
kind load docker-image docker.io/simpl-local/tier-2-gateway:3.0.7-arm64-jdk25 --name simpl
```

The admission policy [27-jdk25-tier2.yaml](../27-jdk25-tier2.yaml) swaps the images in the pods (Argo CD sees no drift). Switch off: `kubectl delete -f local-lab/27-jdk25-tier2.yaml`, then restart the tier2-gateway, tier2-proxy and authentication-provider-be pods. The policy is not part of `01-prerequisites.sh`: the `-jdk25` images exist only where they were built.

## How it was measured

1. **Gateway alone:** `openssl s_client` (OpenSSL 4.1.1) against the three tier-2 load balancers.
2. **Real traffic:** a packet capture in the node's network namespace (`tshark`, ServerHello key-share group) while Bruno ran `00-Preflight 01-Tokens 04-Trust` (echo and ping between Provider, Consumer and Authority over tier-2 mTLS). Group 29 = X25519, 4588 = X25519MLKEM768.

| Step | Gateway accepts hybrid? | Participant handshakes in the capture | Trust tests |
|---|---|---|---|
| Before (all JDK 21) | no: a client offering only ML-KEM is rejected (alert 10), a default client gets X25519 | all **X25519** | 38/38 |
| Gateways and proxies on JDK 25 | **yes** | still **X25519**: the client, the authentication provider, was on JDK 21 | 38/38 |
| Also provider and consumer authentication providers on JDK 25 | **yes** | **23 of 23 X25519MLKEM768** (Provider and Consumer to Authority, Provider ↔ Consumer) | 38/38 |

The second row shows that both sides must offer the hybrid group: upgrading the server alone protects nothing until the clients follow. Every Java client that calls a tier-2 gateway has to move to JDK 25.0.5+.

**Phase A**, all folders except the data services, on the final state: 111/111 requests, 225/225 tests, 26 s.

### Full test run, before and after

Later the same day, the whole local suite ran twice with the handshake capture of [`tests/run-all.sh`](../../tests/run-all.sh): once with the policy switched off (all JDK 21) and once with it on. Both runs passed 111/111 requests and 225/225 tests.

| Handshakes during the run | JDK 21 ([2026-12-08-cbom-jdk21](../../tests/reports/2026-12-08-cbom-jdk21/tls-groups.tsv)) | JDK 25 experiment ([2026-12-08-cbom](../../tests/reports/2026-12-08-cbom/tls-groups.tsv)) | JDK 25, after a lab restart ([2026-12-09-cbom](../../tests/reports/2026-12-09-cbom/tls-groups.tsv)) |
|---|---|---|---|
| All TLS handshakes, hybrid X25519MLKEM768 | 234 of 296 (79 %) | **261 of 278 (94 %)** | **292 of 321 (91 %)** |
| tier-2 mTLS (client → a tier-2 gateway) | **0 of 34** | **19 of 22** | **48 of 53** |
| Swapped clients (authentication providers, tier-2 gateways) → ingress | 0 of 6 | 6 of 6 | 6 of 6 |
| tier-2 endpoints offering hybrid (CBOM) | 0 of 3 | 3 of 3 | 3 of 3 |

- **Already hybrid before:** most handshakes go to ingress-nginx, which runs OpenSSL 3.5. JDK 25 adds the traffic between participants, the part that matters for "harvest now, decrypt later".
- **The classical tier-2 handshakes left** (3 on 8 Dec, 5 on 9 Dec): all `authority/authentication-provider-be` → authority tier-2 gateway. That client stays on JDK 21 in this experiment.
- **9 Dec:** after OrbStack and the lab were restarted, the policy still swapped the same pods, and the run passed 111/111 requests and 225/225 tests again. The first CBOM pass after that run missed the authority gateway once; a second pass and a manual `openssl s_client` both negotiated X25519MLKEM768 ([CBOM-A6-SONAR.md](CBOM-A6-SONAR.md#pqc-check-on-the-running-lab-same-evening)).
- **Classical in both runs, not affected by this change:** the remaining JDK 21 clients to the ingress (users-roles-be, tier1-gateway), Argo CD to external Git servers, Strimzi to the Kubernetes API, and the test tools on the host.
- The handshake counts differ between runs (connection reuse and restart timing), so compare shares, not absolute numbers.

### All Simpl back ends on JDK 25, and the ingress groups pinned (roadmap B1 and B5, 9 Dec 2026)

**What changed:**
- The same policy now also swaps the other six Simpl Java back ends of the IAA core to `-jdk25` images: tier-1 gateway, users-roles, identity provider, onboarding, security-attributes provider and consent management. They were built the same way, with the official jars on `eclipse-temurin:25.0.5_8-jdk-alpine-3.24`.
- `authority/authentication-provider-be` stays on JDK 21. It is not restarted in the lab, and it serves as the control.
- **B5:** the ingress pins its TLS groups with `ssl-ecdh-curve: X25519MLKEM768:X25519:prime256v1:secp384r1`, set in [`01-prerequisites.sh`](../01-prerequisites.sh) and applied with `helm upgrade --reuse-values`. That is today's order, written down so that a controller or OpenSSL update can't drop the hybrid group without anyone noticing.
  - Checked with `openssl s_client -groups`: X25519MLKEM768, X25519, P-256 and P-384 are accepted.
  - P-521 is now refused (handshake failure). With OpenSSL's default list, X448, P-521 and FFDHE were accepted before. None of the lab's clients uses them.

**Full run** ([2026-12-09-cbom-b1](../../tests/reports/2026-12-09-cbom-b1/REPORT.md)): 111/111 requests, 225/225 tests, CBOM gate PASS.

| Handshakes during the run | Before, tier-2 path on JDK 25 ([2026-12-09-cbom](../../tests/reports/2026-12-09-cbom/tls-groups.tsv)) | All Simpl back ends on JDK 25 ([2026-12-09-cbom-b1](../../tests/reports/2026-12-09-cbom-b1/tls-groups.tsv)) |
|---|---|---|
| From Simpl pods (authority, provider, consumer), hybrid | 54 of 65 | **42 of 43** |
| of them: tier-1 gateway and users-roles → ingress | 0 of 6 | **6 of 6** |
| tier-2 mTLS (client → a tier-2 gateway) | 48 of 53 | **30 of 31** |
| All TLS handshakes, hybrid | 292 of 321 (91 %) | **285 of 293 (97 %)** |
| Java runtimes below 25.0.5 (CBOM) | 11 of 14 | **5 of 14** |

**Still classical:**
- the control, `authority/authentication-provider-be` → authority tier-2 gateway (1 handshake);
- Argo CD → external Git servers;
- Strimzi → Kubernetes API.

**Java runtimes left below 25.0.5:**
- that same authentication provider;
- EJBCA (JDK 11, roadmap C3);
- Keycloak, Kafka and the Strimzi operator (Red Hat builds of JDK 21, roadmap C6).

**Not compared:** memory before and after for the six new images. After the swap the pods use 186–344 MiB each, with no restarts.

**Memory** (`kubectl top`, MiB):

| Component | JDK 21 (8 Dec, morning) | JDK 25 |
|---|---|---|
| tier-2 gateway | 282 | 259–268 |
| tier-2 proxy | 110 | 105–107 |
| authentication provider | 425 | 368–372 |

The pods had only just started, so this is not a strict comparison, but JDK 25 needs no more memory.

## What it does not cover

- **Certificates and signatures stay classical:** ECDSA P-256 participant certificates and RS256 tokens. Hybrid key exchange protects confidentiality now; post-quantum signatures are the next step ([PQC-ROADMAP.md](PQC-ROADMAP.md)).
- **Other Java TLS is not hybrid yet:** the remaining Java services (Kafka, JDBC to PostgreSQL, calls through the ingress) still run JDK 21. PostgreSQL needs OpenSSL ≥ 3.5 on its side too.
- **The authority's authentication provider** stayed on JDK 21, so its outgoing tier-2 calls still use X25519.
- **Upstream images are not changed:** on STACKIT and the official charts the images are amd64 JDK 21 images from code.europa.eu. The upstream fix is to build Simpl's images on JDK 25.0.5+. Spring Boot 4.1 runs on Java 25.
