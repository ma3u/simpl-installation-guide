# Kafka clients over TLS (roadmap B2)

Simpl's services log in to Kafka with SASL/PLAIN on the listener `intplain` (port 9092), which has no TLS. Every Kafka user name, password and message crosses the cluster network in clear text ([finding L56](../../installation-findings.md), [CBOM finding 1](CBOM.md#fix-first-weaknesses-that-do-not-need-a-quantum-computer)).

Step B2 of [PQC-ROADMAP.md](PQC-ROADMAP.md) moves them to TLS. It was done in the local lab on 9 Dec 2026 for every running client and measured with a full test run.

## What was changed

All in [`36-kafka-tls.sh`](../36-kafka-tls.sh). The script is idempotent; `CHECK=1` only shows what would change.

**A new listener instead of 9093.** The roadmap first named the existing TLS listener 9093, but that one authenticates clients with certificates (mTLS). The Simpl clients have none, so they would each need a KafkaUser and a keystore. The new listener keeps their login and only adds TLS:

| Listener | Port | TLS | Login |
|---|---|---|---|
| `intplain` | 9092 | no | SASL/PLAIN (unchanged, still open) |
| **`intsasltls`** (new) | **9095** | **yes**, Strimzi cluster CA | SASL/PLAIN, the same JAAS users from OpenBao |

The Kafka CR gets the listener with `kubectl patch`; Strimzi rolls the broker once.

**The clients.** No keystore and no volume: the CA is inlined as PEM, and Kafka checks the broker's host name (`ssl.endpoint.identification.algorithm=https`).

| Client type | ConfigMap | Change |
|---|---|---|
| Spring Boot back ends: users-roles, onboarding, tier-2 gateway, authentication provider, consent management | `*-spring-configmap` (`kafka.yml`), `consent-management-be-configmap` (`application.yml`) | `:9092` → `:9095`; `security.protocol: SASL_SSL`; `spring.kafka.ssl.trust-store-type: PEM` and `trust-store-certificates: <CA>` |
| tier-2 proxy (StatefulSet) | `tier2-proxy-external-configmap` (`application.properties`) | `kafka.consumer.bootstrap.servers` → `:9095`; `kafka.consumer.security.protocol=SASL_SSL`; `kafka.consumer.ssl.truststore.type=PEM` and `.certificates=<CA>` (the proxy hands every `kafka.consumer.*` key to the Kafka consumer) |

12 client configurations in the authority, provider and consumer namespaces; the Deployments and StatefulSets that mount them were restarted.

**Not changed:**
- `authority/authentication-provider-be`: left alone in the lab, so it stays on 9092 as the control.
- The data-exchange clients are paused in the lab (replicas 0) and configured another way:

| Client | Settings today | For TLS (not tested) |
|---|---|---|
| contract consumer and data provider | env `KAFKA_BOOTSTRAP_SERVER`, `KAFKA_SECURITY_PROTOCOL=SASL_PLAINTEXT` | 9095, `SASL_SSL`, plus a truststore setting the app may not offer |
| EDC connector adapter | env `SPRING_KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_AUTH_TYPE=SASL_PLAINTEXT` | 9095, `SASL_SSL`, `SPRING_KAFKA_SSL_TRUST_STORE_TYPE=PEM` and `..._CERTIFICATES` |
| schema-sync adapters | env `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_AUTH_TYPE=SASL_PLAINTEXT` | as above |
| Dagster code locations and Semaphore UI (Python) | env `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_USERNAME`, `KAFKA_PASSWORD` | depends on the code; no protocol variable |
| asset orchestrator | ConfigMap `kafka.auth.type: SASL_PLAINTEXT`, `kafka.bootstrapServers` | 9095, `SASL_SSL`, truststore |

- **Listener 9092** stays open as long as a client uses it.

**Keeping it:** Argo CD keeps the changes (automated sync without selfHeal) until a chart change renders the ConfigMaps or the Kafka CR again. Run the script again after that, and after Strimzi renews its cluster CA (now valid until 30 Nov 2027), because the CA is inlined.

## Result

**Full run** ([2026-12-09-cbom-b2](../../tests/reports/2026-12-09-cbom-b2/REPORT.md)): 111/111 requests, 225/225 tests, endpoint check unchanged, CBOM gate PASS.

| | Before ([2026-12-09-cbom-b3b4](../../tests/reports/2026-12-09-cbom-b3b4/cbom-summary.md)) | After |
|---|---|---|
| Kafka client references to a plaintext listener (CBOM) | 27 | **14** |
| of them in running clients | 14 | **1** (the control) |
| Connections the broker holds on 9092 / 9095 | all on 9092 | **1 / 11** |
| Clients connected on 9095 | – | users-roles and tier-2 gateway in all three namespaces, the three tier-2 proxies, the provider and consumer authentication providers |

The 14 references left:
- 12 in the paused data-exchange clients (the Dagster pods name 9092 twice each) and the asset orchestrator;
- 1 for the control;
- 1 in the broker's own configuration.

**How the connections were measured:** the broker's TCP table (`/proc/net/tcp`), mapped to pod IPs, before and after the switch. Every client that connects on 9095 logs `security.protocol = SASL_SSL` and `ssl.truststore.type = PEM`. onboarding only produces when an onboarding event happens, so it had no open connection at the time.

**TLS on 9095:** TLS 1.3, `TLS_AES_256_GCM_SHA384`, and the broker certificate verifies against the cluster CA, host name included.
- The key exchange is classical X25519, because the broker runs on Red Hat JDK 21. That makes the traffic safe today, but not against "harvest now, decrypt later".
- Hybrid ML-KEM on Kafka needs the broker on JDK 25 (roadmap C6).
- The gate therefore lists the new listener under the existing entry `kafka-tls` (classical TLS, target with C6).

## Found on the way (not caused by TLS)

- **consent-management can't read its Kafka topics.** The broker authenticates `provider_consentmanagement` over TLS, then denies it: `GroupAuthorizationException: Not authorized to access group: consent-management`. The consumer container stops. The user is missing from the Kafka CR's `superUsers` and has no ACLs. With 9092 it is the same; it was not visible because nobody looked. [Finding L57](../../installation-findings.md).
- **The tier-2 proxy logs the Kafka password in clear text.** Its `PropertyLoader` writes `Overriding property 'kafka.password' with environment variable value '<the password>'` at DEBUG level on every start (tier-2-proxy 1.7.2). [Finding L58](../../installation-findings.md).

## Upstream

**Chart values:** the listener in the common Kafka chart, and `security.protocol: SASL_SSL` with the PEM truststore in the IAA and tier-2 proxy values.

**Truststore:** the cluster CA should come from a Secret or ConfigMap that the charts mount or reference, not inlined; then a CA renewal needs no new ConfigMaps.

**Paused clients:** for the clients configured through environment variables, find out first whether the apps take a truststore setting at all.
