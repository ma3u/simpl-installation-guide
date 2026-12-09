# CBOM summary (2026-12-09T21:21:50Z, kind-simpl)

CycloneDX CBOM: `cbom.cdx.json` (471 components). Probe client: OpenSSL 4.1.1 1 Dec 2026 (Library: OpenSSL 4.1.1 1 Dec 2026).

| Measure | Value |
|---|---|
| TLS endpoints offering hybrid ML-KEM | 23 of 25 |
| tier-2 mTLS endpoints offering hybrid ML-KEM | 3 of 3 |
| algorithms in use | 25 |
| of them quantum-vulnerable | 16 |
| certificates | 76 |
| certificates with a quantum-vulnerable key | 76 |
| CAs valid after 2035 | 10 |
| Java runtimes below 25.0.5 (no hybrid TLS by default) | 5 of 14 |
| Kafka client references to a plaintext listener | 27 |
| Redis without TLS | 4 |
| OpenBao listener without TLS | True |
| Keycloak realms advertising RSA1_5 / PKCE plain | 0 / 7 |

## TLS endpoints

| Endpoint | Kind | Default group | Accepted groups | TLS 1.2 cipher |
|---|---|---|---|---|
| argocd.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| quality-scoring-service.authority.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| schema-manager-fe.authority.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| authority.fe.authority.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| authority.be.authority.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| vocabulary-manager.authority.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| kafka0.common.simpl.test | ingress-passthrough | X25519 | X25519, secp256r1, secp384r1 | ECDHE-RSA-AES256-GCM-SHA384 |
| kafka-bootstrap.common.simpl.test | ingress-passthrough | X25519 | X25519, secp256r1, secp384r1 | ECDHE-RSA-AES256-GCM-SHA384 |
| mailpit.common.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| secrets.common.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| redpanda.common.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| catalogue-ui.consumer.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| participant.fe.consumer.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| participant.be.consumer.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| catalogue-ui.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| participant-oauth-client.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| gitea.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| sd-ui.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| participant.fe.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| files.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| participant.be.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| superset.provider.simpl.test | ingress | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-RSA-AES128-GCM-SHA256 |
| authority/tier2-gateway:443 | tier2-mtls | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-ECDSA-AES256-GCM-SHA384 |
| authority/xsfc-neo4j-db-lb-neo4j:7473 | loadbalancer | - | - | - |
| consumer/tier2-gateway:443 | tier2-mtls | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-ECDSA-AES256-GCM-SHA384 |
| provider/tier2-gateway:443 | tier2-mtls | X25519MLKEM768 | X25519MLKEM768, X25519, secp256r1, secp384r1 | ECDHE-ECDSA-AES256-GCM-SHA384 |

## Java runtimes

| Image | JDK | OpenSSL |
|---|---|---|
| authentication-provider-be:3.0.7-arm64 | 21.0.13 Temurin | 3.5.9 |
| authentication-provider-be:3.0.7-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| consent-management-be:3.0.2-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| ejbca-ce:8.2.0.1-arm64 | 11.0.21 Temurin | - |
| identity-provider-be:3.0.5-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| keycloak:26.4-optimized | 21.0.9 Red Hat | - |
| onboarding-be:3.0.4-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| security-attributes-provider-be:3.0.5-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| tier-1-gateway:3.0.5-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| tier-2-gateway:3.0.7-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| tier-2-proxy:1.7.2-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| users-roles-be:3.0.4-arm64-jdk25 | 25.0.5 Temurin | 3.5.9 |
| kafka:1.3.1-kafka-4.2.1 | 21.0.13.1 Red Hat | 3.5.9 |
| operator:1.3.1 | 21.0.13.1 Red Hat | 3.5.9 |

## CAs valid after 2035

- CN=OnBoardingCA (to 2041-11-26)
- CN=Simpl-Open Local Root CA (simpl.test only) (to 2036-11-27)
- CN=SimplCA (to 2056-11-22)
- CN=cert,O=metallb (to 2036-11-27)
- CN=etcd-ca (to 2036-11-27)
- CN=front-proxy-ca (to 2036-11-27)
- CN=kubernetes (to 2036-11-27)
- CN=svc-cat-ca (to 2036-11-27)
- O=EJBCA Container Quickstart,CN=ManagementCA,UID=c-0rufd18ojxnuf81f9 (to 2036-11-29)
- corporate TLS-inspection CA (name redacted) (to 2042-01-17)
