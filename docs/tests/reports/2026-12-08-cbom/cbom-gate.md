# CBOM gate: PASS

CBOM `cbom.cdx.json` (2026-12-08T11:33:13Z), allowlist `cbom-allowlist.yaml` (21 entries), checked against 2026-12-08.

- 64 assets need an entry: 18 algorithm, 15 ca, 21 key, 4 tls, 6 plaintext
- 0 not in the allowlist
- 0 entries past their target date
- 3 entries due within 90 days
- 1 stale entries (match nothing; remove them)

## Due within 90 days

| Entry | Owner | Target | Roadmap |
|---|---|---|---|
| 3des | Simpl upstream: PostgreSQL chart (lab first) | 2027-01-31 | B3 |
| keycloak-rsa1_5 | Simpl upstream: IAA realm imports (lab first) | 2027-01-31 | B4 |
| kafka-plaintext | Simpl upstream: chart values for all Kafka clients | 2027-01-31 | B2 |

## Stale entries

These match nothing in this CBOM: the asset is gone (or the lab runs an experiment that removes it, e.g. JDK 25 on tier-2). Remove the entry once that is the normal state.

- tier2-mtls-jdk21 (tls: proto-tls-*-tier2-gateway-*)

## Allowlist coverage

| Entry | Class | Owner | Target | Roadmap | Assets |
|---|---|---|---|---|---|
| 3des | algorithm | Simpl upstream: PostgreSQL chart (lab first) | 2027-01-31 | B3 | 1 |
| keycloak-rsa1_5 | algorithm | Simpl upstream: IAA realm imports (lab first) | 2027-01-31 | B4 | 1 |
| kafka-plaintext | plaintext | Simpl upstream: chart values for all Kafka clients | 2027-01-31 | B2 | 1 |
| postgres-tls | tls | Simpl upstream: PostgreSQL image (spilo with OpenSSL >= 3.5) | 2027-12-31 | C5 | 1 |
| kafka-tls | tls | third party: Strimzi Kafka on JDK 25 (or the JDK 21 backport of JEP 527) | 2027-12-31 | C6 | 3 |
| redis-plaintext | plaintext | Simpl upstream: chart values (Redis TLS); third party: Argo CD | 2027-12-31 | C (to add) | 4 |
| openbao-listener | plaintext | lab | 2027-12-31 | B7 | 1 |
| data-space-root-and-onboarding-ca | ca | Simpl upstream: data-space PKI (authority), operators | 2027-03-31 | C2 (pulled forward after the NSA advisory of 2 Dec 2026) | 2 |
| ejbca-management-ca | ca | Simpl upstream: EJBCA deployment | 2027-12-31 | C3 | 1 |
| classical-signatures-rsa | algorithm | Simpl upstream: IAA (Keycloak, tier-1 gateway), platform | 2030-12-31 | D2, D5 | 7 |
| classical-signatures-ecc | algorithm | Simpl upstream: IAA (authentication provider, onboarding), VC services | 2030-12-31 | D1, D3, D4 | 6 |
| participant-and-did-keys | key | Simpl upstream: IAA (authentication provider, tier-2 proxy) | 2030-12-31 | C1, D1, D3 | 4 |
| vc-and-transit-keys | key | Simpl upstream: VC issuer, signer (OpenBao transit) | 2030-12-31 | D3, D4 | 2 |
| keycloak-realm-keys | key | Simpl upstream: IAA (Keycloak) | 2030-12-31 | D2 | 14 |
| lab-root-ca | ca | lab | 2030-12-31 | D1 | 1 |
| component-cas | ca | third party: Strimzi, spilo, cert-manager, MetalLB | 2030-12-31 | D5 | 5 |
| classical-key-exchange | algorithm | Simpl upstream: platform (ingress, JDK, OpenSSL) | 2031-12-31 | Phase 3 | 3 |
| kubernetes-pki | ca | third party: Kubernetes, cloud providers | 2035-12-31 | D5 | 4 |
| kubernetes-service-account-key | key | third party: Kubernetes, cloud providers | 2035-12-31 | D5 | 1 |
| corporate-inspection-ca | ca | lab (laptop IT, not Simpl) | 2035-12-31 | - | 2 |
