# CBOM diff

Old: `local-lab/security/cbom.cdx.json` (2026-12-08T12:00:00Z, 90 components)  
New: `tests/reports/2026-12-08-cbom/cbom.cdx.json` (2026-12-08T11:33:13Z, 262 components)

## Readiness measures

| Measure | Old | New |
|---|---|---|
| TLS endpoints offering hybrid ML-KEM | – | **23 of 25** |
| tier-2 mTLS endpoints offering hybrid ML-KEM | – | **3 of 3** |
| algorithms in use | – | **27** |
| of them quantum-vulnerable | – | **18** |
| certificates | – | **75** |
| certificates with a quantum-vulnerable key | – | **75** |
| CAs valid after 2035 | – | **10** |
| Java runtimes below 25.0.5 (no hybrid TLS by default) | – | **11 of 14** |
| Kafka client references to a plaintext listener | – | **27** |
| Redis without TLS | – | **4** |
| OpenBao listener without TLS | – | **True** |
| Keycloak realms advertising RSA1_5 / PKCE plain | – | **7 / 7** |
| scope | running local lab, 8 Dec 2026; STACKIT not reachable, not covered | **–** |
| evidence | CBOM.md, cbom-app-inventory.md | **–** |

## Components: 235 added, 63 removed, 18 changed

### Added

- **algorithm** (10)
  - Argon2id `alg-argon2`
  - ECDHE P-256 `alg-kex-secp256r1`
  - ECDHE P-384 `alg-kex-secp384r1`
  - X25519 (ECDHE) `alg-kex-x25519`
  - X25519MLKEM768 (hybrid, RFC 10024) `alg-kex-x25519mlkem768`
  - SCRAM-SHA-256 `alg-scram-sha-256`
  - ecdsa-with-SHA256 `alg-sig-ecdsa-with-sha256`
  - ecdsa-with-SHA384 `alg-sig-ecdsa-with-sha384`
  - sha256WithRSAEncryption `alg-sig-sha256withrsaencryption`
  - sha512WithRSAEncryption `alg-sig-sha512withrsaencryption`
- **certificate** (75)
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-11-29) `crt-044155eb2239bd7d`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-11-29) `crt-05aea436d31e914d`
  - CN=etcd-ca (to 2036-11-27) `crt-0822de86e114e30d`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-07) `crt-08b0324f3386fa2c`
  - 136cc5b91beb9f6e (to 2027-02-28) `crt-136cc5b91beb9f6e`
  - 150b21ee4f64133f (to 2027-02-28) `crt-150b21ee4f64133f`
  - CN=cert,O=metallb (to 2036-11-27) `crt-1af69ead458abb53`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-05) `crt-1ce8638fc3a16785`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-04) `crt-1d0779019754b4fc`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-11-29) `crt-1dcf71bd3cdd001a`
  - CN=cert-manager-webhook-ca (to 2027-11-30) `crt-20e62dc0d587f8ae`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-11-29) `crt-220aa5e3514f56f1`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-04) `crt-22a30d88a53c4c41`
  - 22b0a497e8211594 (to 2027-02-28) `crt-22b0a497e8211594`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-04) `crt-2adcf51be6d7d485`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-04) `crt-2c7959269489bf59`
  - CN=cluster-ca v0,O=io.strimzi (to 2027-11-30) `crt-353fe3ac2a352e03`
  - CN=trust-manager.cert-manager.svc (to 2027-02-28) `crt-35ae47d6fd38feb6`
  - CN=kube-etcd-healthcheck-client (to 2027-11-30) `crt-36a6e9067332b40b`
  - CN=kube-apiserver-etcd-client (to 2027-11-30) `crt-3792605c2ac0e394`
  - CN=metallb-webhook-service.metallb-system.svc (to 2027-11-30) `crt-3c12cd336fb876c4`
  - CN=SimplCA (to 2056-11-22) `crt-3c928f813bd0cf0c`
  - 49d1e334f79f6521 (to 2027-02-28) `crt-49d1e334f79f6521`
  - 4a5d5bd4583ca135 (to 2027-03-01) `crt-4a5d5bd4583ca135`
  - O=EJBCA Container Quickstart,CN=ManagementCA,UID=c-0rufd18ojxnuf81f9 (to 2036-11-29) `crt-4f27bdc06431d011`
  - 5368fa5c99741bef (to 2027-02-28) `crt-5368fa5c99741bef`
  - CN=SuperAdmin (to 2028-11-29) `crt-5630d5cacd21cef7`
  - 575324093279db7c (to 2027-02-28) `crt-575324093279db7c`
  - CN=vault-webhook-common.common-vswh.svc (to 2027-11-30) `crt-58847b92ffb42a9b`
  - 5885c514b4cbcabd (to 2027-03-01) `crt-5885c514b4cbcabd`
  - CN=simpl-control-plane (to 2027-11-30) `crt-58ea518dcd22b198`
  - O=EJBCA Container Quickstart,CN=ejbca-community-helm.authority.svc.cluster.local,UID=c-0rufd18ojxnuf81f9 (to 2028-12-04) `crt-5ed5f4163dab1e93`
  - CN=front-proxy-ca (to 2036-11-27) `crt-5f5f973d62b10a36`
  - 615bdd1c2fc6efd4 (to 2027-02-28) `crt-615bdd1c2fc6efd4`
  - 695703974806f3a9 (to 2027-02-28) `crt-695703974806f3a9`
  - 6e8caaa317d7b5af (to 2027-03-01) `crt-6e8caaa317d7b5af`
  - 6f4cb46484a5bf59 (to 2027-02-28) `crt-6f4cb46484a5bf59`
  - 71e9e45faac4297b (to 2027-02-28) `crt-71e9e45faac4297b`
  - 74aaa47813df71ae (to 2027-02-28) `crt-74aaa47813df71ae`
  - CN=provider.simpl.test,OU=Local lab,O=Local Data Provider,C=BE (to 2028-11-29) `crt-761212d27ce41d81`
  - … and 35 more
- **container** (43)
  - alpine:3.18 `app-alpine-3.18-5ad0a6`
  - alpine:3.23 `app-alpine-3.23-a1338b`
  - docker.io/caronc/apprise:1.5.0 `app-apprise-1.5.0-22b269`
  - quay.io/argoproj/argocd:v3.6.3 `app-argocd-v3.6.3-6e5b93`
  - code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0 `app-asset-orchestrator-0.7.0-83551c`
  - docker.io/simpl-local/authentication-provider-be:3.0.7-arm64 `app-authentication-provider-be-3.0.7-arm64-5cda0e`
  - docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25 `app-authentication-provider-be-3.0.7-arm64-jdk25-e08b3f`
  - docker.io/simpl-local/authentication-provider-fe:3.0.5-arm64 `app-authentication-provider-fe-3.0.5-arm64-bf6358`
  - docker.io/simpl-local/consent-management-be:3.0.2-arm64 `app-consent-management-be-3.0.2-arm64-abb46b`
  - docker.io/simpl-local/consent-management-fe:1.0.2-arm64 `app-consent-management-fe-1.0.2-arm64-274dd0`
  - code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0 `app-contract-billing-stubs-2.9.0-08f178`
  - registry.k8s.io/ingress-nginx/controller:v1.15.1@sha256:594ceea76b01c592858f803f9ff4d2cb40542cae2060410b2c95f75907d659e1 `app-controller-v1.15.1-sha256-594ceea76b01c592858f803f9ff4d2cb40-9434e3`
  - code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.1.0 `app-dagster-workflow-template-0.1.0-1abca2`
  - code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0 `app-data-quality-rules-1.0.0-c8c5b7`
  - docker.io/simpl-local/ejbca-ce:8.2.0.1-arm64 `app-ejbca-ce-8.2.0.1-arm64-8c33bd`
  - code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/gateway-oauth2-client-be:0.1.2 `app-gateway-oauth2-client-be-0.1.2-18c3d7`
  - docker.io/simpl-local/identity-provider-be:3.0.5-arm64 `app-identity-provider-be-3.0.5-arm64-f9793a`
  - docker.io/simpl-local/identity-provider-fe:3.0.8-arm64 `app-identity-provider-fe-3.0.8-arm64-69bb6b`
  - quay.io/strimzi/kafka:1.3.1-kafka-4.2.1 `app-kafka-1.3.1-kafka-4.2.1-725475`
  - docker.io/simpl-local/keycloak:26.4-optimized `app-keycloak-26.4-optimized-4c4286`
  - alpine/kubectl `app-kubectl-df5c5d`
  - docker.io/simpl-local/onboarding-be:3.0.4-arm64 `app-onboarding-be-3.0.4-arm64-7963ea`
  - docker.io/simpl-local/onboarding-fe:3.0.5-arm64 `app-onboarding-fe-3.0.5-arm64-e618eb`
  - quay.io/strimzi/operator:1.3.1 `app-operator-1.3.1-b5d1a0`
  - python:3.14.4 `app-python-3.14.4-bb2edb`
  - code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2 `app-schema-manager-be-1.0.2-c85e50`
  - code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-fe:1.8.0 `app-schema-manager-fe-1.8.0-be0f07`
  - code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1 `app-schema-sync-adapter-be-1.8.1-4c4407`
  - chrislusf/seaweedfs:latest `app-seaweedfs-latest-05a5b7`
  - docker.io/simpl-local/security-attribute-provider-fe:3.0.2-arm64 `app-security-attribute-provider-fe-3.0.2-arm64-b1565e`
  - docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64 `app-security-attributes-provider-be-3.0.5-arm64-535324`
  - code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/semaphoreui-deployer-service/semaphoreui-deployer-service-chart:0.2.3 `app-semaphoreui-deployer-service-chart-0.2.3-3dd40a`
  - code.europa.eu:4567/simpl/simpl-open/development/data1/simpl-files:1.4.0 `app-simpl-files-1.4.0-e64c47`
  - ghcr.io/zalando/spilo-18:4.1-p2 `app-spilo-18-4.1-p2-555ced`
  - apachesuperset.docker.scarf.sh/apache/superset:5.0.0 `app-superset-5.0.0-bfe7cf`
  - apache/superset:dockerize `app-superset-dockerize-9390fb`
  - docker.io/simpl-local/tier-1-gateway:3.0.5-arm64 `app-tier-1-gateway-3.0.5-arm64-36cd08`
  - docker.io/simpl-local/tier-2-gateway:3.0.7-arm64-jdk25 `app-tier-2-gateway-3.0.7-arm64-jdk25-01763b`
  - docker.io/simpl-local/tier-2-proxy:1.7.2-arm64-jdk25 `app-tier-2-proxy-1.7.2-arm64-jdk25-b1fd37`
  - docker.io/simpl-local/users-roles-be:3.0.4-arm64 `app-users-roles-be-3.0.4-arm64-100795`
  - … and 3 more
- **key or secret** (35)
  - Keycloak authority realm authority: aes-generated `key-keycloak-authority-authority-aes-generated`
  - Keycloak authority realm authority: hmac-generated-hs512 `key-keycloak-authority-authority-hmac-generated-hs512`
  - Keycloak authority realm authority: RS256 key `key-keycloak-authority-authority-rs256`
  - Keycloak authority realm authority: RSA-OAEP key `key-keycloak-authority-authority-rsa-oaep`
  - Keycloak authority realm master: aes-generated `key-keycloak-authority-master-aes-generated`
  - Keycloak authority realm master: hmac-generated-hs512 `key-keycloak-authority-master-hmac-generated-hs512`
  - Keycloak authority realm master: RS256 key `key-keycloak-authority-master-rs256`
  - Keycloak authority realm master: RSA-OAEP key `key-keycloak-authority-master-rsa-oaep`
  - Keycloak authority realm onboarding: aes-generated `key-keycloak-authority-onboarding-aes-generated`
  - Keycloak authority realm onboarding: hmac-generated-hs512 `key-keycloak-authority-onboarding-hmac-generated-hs512`
  - Keycloak authority realm onboarding: RS256 key `key-keycloak-authority-onboarding-rs256`
  - Keycloak authority realm onboarding: RSA-OAEP key `key-keycloak-authority-onboarding-rsa-oaep`
  - Keycloak consumer realm master: aes-generated `key-keycloak-consumer-master-aes-generated`
  - Keycloak consumer realm master: hmac-generated-hs512 `key-keycloak-consumer-master-hmac-generated-hs512`
  - Keycloak consumer realm master: RS256 key `key-keycloak-consumer-master-rs256`
  - Keycloak consumer realm master: RSA-OAEP key `key-keycloak-consumer-master-rsa-oaep`
  - Keycloak consumer realm participant: aes-generated `key-keycloak-consumer-participant-aes-generated`
  - Keycloak consumer realm participant: hmac-generated-hs512 `key-keycloak-consumer-participant-hmac-generated-hs512`
  - Keycloak consumer realm participant: RS256 key `key-keycloak-consumer-participant-rs256`
  - Keycloak consumer realm participant: RSA-OAEP key `key-keycloak-consumer-participant-rsa-oaep`
  - Keycloak provider realm master: aes-generated `key-keycloak-provider-master-aes-generated`
  - Keycloak provider realm master: hmac-generated-hs512 `key-keycloak-provider-master-hmac-generated-hs512`
  - Keycloak provider realm master: RS256 key `key-keycloak-provider-master-rs256`
  - Keycloak provider realm master: RSA-OAEP key `key-keycloak-provider-master-rsa-oaep`
  - Keycloak provider realm participant: aes-generated `key-keycloak-provider-participant-aes-generated`
  - Keycloak provider realm participant: hmac-generated-hs512 `key-keycloak-provider-participant-hmac-generated-hs512`
  - Keycloak provider realm participant: RS256 key `key-keycloak-provider-participant-rs256`
  - Keycloak provider realm participant: RSA-OAEP key `key-keycloak-provider-participant-rsa-oaep`
  - Kubernetes service-account token signing key `key-kubernetes-sa`
  - Ephemeral proof JWTs bound to the mTLS certificate `key-proof-jwt`
  - tier2-proxy interception CA `key-tier2proxy-ca`
  - Keycloak authority: 18 passwords hashed with argon2 `pwd-keycloak-authority-argon2`
  - Keycloak consumer: 14 passwords hashed with argon2 `pwd-keycloak-consumer-argon2`
  - Keycloak provider: 13 passwords hashed with argon2 `pwd-keycloak-provider-argon2`
  - PostgreSQL: 31 role passwords scram-sha-256 `pwd-postgres-scram-sha-256`
- **library** (57)
  - com.apicatalog:titanium-jcs 1.0.0 `lib-com.apicatalog-titanium-jcs-1.0.0`
  - com.apicatalog:titanium-json-ld 1.3.2 `lib-com.apicatalog-titanium-json-ld-1.3.2`
  - com.apicatalog:titanium-json-ld 1.6.0 `lib-com.apicatalog-titanium-json-ld-1.6.0`
  - com.apicatalog:titanium-rdf-api 1.0.0 `lib-com.apicatalog-titanium-rdf-api-1.0.0`
  - com.apicatalog:titanium-rdf-n-quads 1.0.0 `lib-com.apicatalog-titanium-rdf-n-quads-1.0.0`
  - com.nimbusds:nimbus-jose-jwt 10.4 `lib-com.nimbusds-nimbus-jose-jwt-10.4`
  - github.com/go-jose/go-jose/v4 v4.1.6 `lib-github.com-go-jose-go-jose-v4-v4.1.6`
  - github.com/golang-jwt/jwt/v5 v5.3.1 `lib-github.com-golang-jwt-jwt-v5-v5.3.1`
  - gnutls 3.8.13-r0 `lib-gnutls-3.8.13-r0`
  - golang.org/x/crypto v0.58.0 `lib-golang.org-x-crypto-v0.58.0`
  - golang.org/x/crypto v0.9.0 `lib-golang.org-x-crypto-v0.9.0`
  - libcrypto3 3.1.4-r6 `lib-libcrypto3-3.1.4-r6`
  - libcrypto3 3.1.8-r0 `lib-libcrypto3-3.1.8-r0`
  - libcrypto3 3.5.10-r0 `lib-libcrypto3-3.5.10-r0`
  - libcrypto3 3.5.7-r0 `lib-libcrypto3-3.5.7-r0`
  - libcrypto3 3.5.8-r0 `lib-libcrypto3-3.5.8-r0`
  - libcrypto3 3.5.9-r0 `lib-libcrypto3-3.5.9-r0`
  - libgcrypt 1.12.2-r0 `lib-libgcrypt-1.12.2-r0`
  - libgcrypt20 1.10.1-3 `lib-libgcrypt20-1.10.1-3`
  - libgcrypt20 1.10.1-3+deb12u1 `lib-libgcrypt20-1.10.1-3-deb12u1`
  - libgcrypt20 1.11.0-7+deb13u1 `lib-libgcrypt20-1.11.0-7-deb13u1`
  - libgcrypt20 1.12.0-2ubuntu1.1 `lib-libgcrypt20-1.12.0-2ubuntu1.1`
  - libssl-dev 3.0.17-1~deb12u2 `lib-libssl-dev-3.0.17-1-deb12u2`
  - libssl3 3.0.17-1~deb12u2 `lib-libssl3-3.0.17-1-deb12u2`
  - libssl3 3.0.20-1~deb12u2 `lib-libssl3-3.0.20-1-deb12u2`
  - libssl3 3.1.4-r6 `lib-libssl3-3.1.4-r6`
  - libssl3 3.1.8-r0 `lib-libssl3-3.1.8-r0`
  - libssl3 3.5.10-r0 `lib-libssl3-3.5.10-r0`
  - libssl3 3.5.7-r0 `lib-libssl3-3.5.7-r0`
  - libssl3 3.5.8-r0 `lib-libssl3-3.5.8-r0`
  - libssl3 3.5.9-r0 `lib-libssl3-3.5.9-r0`
  - libssl3t64 3.5.5-1ubuntu3.7 `lib-libssl3t64-3.5.5-1ubuntu3.7`
  - libssl3t64 3.5.7-1~deb13u2 `lib-libssl3t64-3.5.7-1-deb13u2`
  - OpenJDK (Red Hat) 21.0.13.1 `lib-openjdk-red-hat-21.0.13.1`
  - OpenJDK (Red Hat) 21.0.9 `lib-openjdk-red-hat-21.0.9`
  - OpenJDK (Temurin) 11.0.21 `lib-openjdk-temurin-11.0.21`
  - OpenJDK (Temurin) 21.0.13 `lib-openjdk-temurin-21.0.13`
  - OpenJDK (Temurin) 21.0.13.1 `lib-openjdk-temurin-21.0.13.1`
  - OpenJDK (Temurin) 25.0.5 `lib-openjdk-temurin-25.0.5`
  - openssl 3.0.17-1~deb12u2 `lib-openssl-3.0.17-1-deb12u2`
  - … and 17 more
- **protocol** (15)
  - Kafka listener intplain:9092 (common/kafka 4.2.1) `proto-kafka-common-kafka-intplain`
  - Kafka listener inttls:9093 (common/kafka 4.2.1) `proto-kafka-common-kafka-inttls`
  - Kafka listener outside:9094 (common/kafka 4.2.1) `proto-kafka-common-kafka-outside`
  - Keycloak advertises RSA1_5 token encryption `proto-keycloak-rsa1_5`
  - OpenBao listener (common/openbao-common-0) `proto-openbao-listener`
  - Redis argocd/argocd-redis-76bd4b48cd-pvh5p `proto-redis-argocd-argocd-redis`
  - Redis authority/redis-master-0 `proto-redis-authority-redis-master-0`
  - Redis consumer/redis-master-0 `proto-redis-consumer-redis-master-0`
  - Redis provider/redis-master-0 `proto-redis-provider-redis-master-0`
  - mTLS between participants: authority/tier2-gateway:443 `proto-tls-authority-tier2-gateway-443`
  - mTLS between participants: consumer/tier2-gateway:443 `proto-tls-consumer-tier2-gateway-443`
  - TLS at ingress-nginx (frontends, APIs, Keycloak, OpenBao) `proto-tls-ingress`
  - TLS passed through ingress-nginx to the backend (Kafka external listener) `proto-tls-passthrough`
  - PostgreSQL TLS (common/pg-cluster-0) `proto-tls-postgres`
  - mTLS between participants: provider/tier2-gateway:443 `proto-tls-provider-tier2-gateway-443`

### Removed

- **algorithm** (10)
  - Argon2id (t=5, m=7 MiB, p=1) `alg-argon2id`
  - bcrypt `alg-bcrypt`
  - ChaCha20-Poly1305 `alg-chacha20-poly1305`
  - ECDHE P-256 `alg-ecdhe-p256`
  - SCRAM-SHA-256 (PBKDF2-HMAC-SHA-256, 4096 it.) `alg-scram-sha256`
  - SHA-256 `alg-sha256`
  - SHA-384 `alg-sha384`
  - SHA-512 `alg-sha512`
  - X25519 (ECDHE) `alg-x25519`
  - X25519MLKEM768 (hybrid, RFC 10024) `alg-x25519mlkem768`
- **application** (15)
  - Argo CD 3.6.3 `app-argocd`
  - authentication provider 3.0.x `app-authprov`
  - EDC connector (paused) 0.10.1 `app-edc`
  - EJBCA Community Edition 8.2.0.1 `app-ejbca`
  - ingress-nginx controller v1.15.1 `app-ingress`
  - Kubernetes control plane (kind) 1.37 `app-k8s`
  - Apache Kafka (Strimzi) 4.2.1 `app-kafka`
  - Keycloak (3 instances) 26.4.7 `app-keycloak`
  - OpenBao 2.7.3 `app-openbao`
  - PostgreSQL (Zalando spilo) 17.9 `app-postgres`
  - Redis 7.2.17 `app-redis`
  - SD signer (paused) - `app-signer`
  - tier-1 gateway 3.0.x `app-tier1`
  - tier-2 gateway (authority, provider, consumer) 3.0.7 `app-tier2`
  - VC issuer, wallet, contract manager (paused) - `app-vc`
- **certificate** (12)
  - EJBCA server and SuperAdmin certificates `crt-ejbca-server`
  - CN=*.simpl.test host certificates (20 Secrets) `crt-ingress-leaf`
  - Kubernetes CA, apiserver, etcd CA, service-account key `crt-k8s`
  - CN=cluster-ca v0, CN=clients-ca v0 `crt-kafka-ca`
  - CN=Simpl-Open Local Root CA (simpl.test only) `crt-lab-root`
  - CN=ManagementCA (to 2036-01-01) `crt-managementca`
  - CN=OnBoardingCA (to 2041-01-01) `crt-onboardingca`
  - CN=<participant>.simpl.test (participant credential) `crt-participant`
  - PostgreSQL server certificate (self-signed) `crt-postgres`
  - CN=SimplCA (to 2056-01-01) `crt-simplca`
  - tier2-proxy interception CA (to 3026-01-01) `crt-tier2proxy-ca`
  - cert-manager, trust-manager, bank-vaults and MetalLB webhook certificates `crt-webhooks`
- **key or secret** (5)
  - EJBCA CA keys (SimplCA, OnBoardingCA, ManagementCA) `key-ejbca-ca`
  - Keycloak AES key `key-keycloak-aes`
  - Keycloak realm encryption keys `key-keycloak-enc`
  - Keycloak HMAC key `key-keycloak-hmac`
  - Keycloak realm signing keys (all realms) `key-keycloak-sig`
- **library** (14)
  - Bouncy Castle 1.75 `lib-bc-175`
  - Bouncy Castle 1.82 `lib-bc-182`
  - Bouncy Castle 1.84 `lib-bc-184`
  - Bouncy Castle 1.86 `lib-bc-186`
  - EU DSS 6.2 `lib-dss`
  - Go crypto/tls 1.16.2 `lib-go-1.16`
  - Go crypto/tls 1.26.10 `lib-go-1.26`
  - Go crypto/tls 1.27.4 `lib-go-1.27`
  - nimbus-jose-jwt 10.9 `lib-nimbus`
  - OpenSSL 1.1.1k `lib-openssl-1.1.1k`
  - Red Hat OpenJDK 21.0.9 / 21.0.13.1 `lib-redhat-jdk-21`
  - Eclipse Temurin JDK 11.0.21 `lib-temurin-11`
  - Eclipse Temurin JDK 21.0.13 `lib-temurin-21`
  - Google Tink 1.15.0 `lib-tink`
- **protocol** (7)
  - TLS at ingress-nginx (all frontends, APIs, OpenBao, Keycloak) `proto-ingress`
  - Service to service, Redis, OpenBao listener `proto-internal-http`
  - OIDC/JWT tokens and proofs `proto-jwt`
  - Kafka SASL_PLAINTEXT / PLAIN on port 9092 (all Simpl services) `proto-kafka-plain`
  - Kafka TLS listeners 9093/9094 (Strimzi internals, console) `proto-kafka-tls`
  - PostgreSQL TLS `proto-postgres`
  - mTLS between participants (tier-2 gateway) `proto-tier2`

### Changed

- **algorithm** (8)
  - ECDSA P-256: oid changed
  - ECDSA P-384: oid changed
  - ECDSA P-521: oid changed
  - RS256 (RSASSA-PKCS1-v1_5 with SHA-256): parameterSetIdentifier: "2048" → null
  - RSA-2048: cryptoFunctions: ["sign", "verify", "encapsulate", "decapsulate"] → ["sign", "verify"]
  - RSA-OAEP: parameterSetIdentifier: "2048" → null
  - RSA1_5 (RSAES-PKCS1-v1_5): parameterSetIdentifier: "2048" → null; oid changed
  - Shamir secret sharing: parameterSetIdentifier: "3/5" → null
- **key or secret** (7)
  - Argo CD server.secretkey and admin password: evidence: – → cbom-app-inventory.md section 5; note: session JWTs → session JWTs HS256; admin password bcrypt; source: – → manual; state: "active" → null
  - did:web verification key (JsonWebKey2020): evidence: – → cbom-app-inventory.md section 2; source: – → manual; state: "active" → null
  - OpenBao barrier key (storage encryption, AES-256-GCM by design): note: encrypts the KV storage → –; state: "active" → null
  - OpenBao unseal key shares (3 of 5, shamir): note: all 5 shares and the root token are stored as Kubernetes Secrets in common → –; root-token-in-k8s-secret: – → True; unseal-keys-in-k8s-secret: – → True; size: 256 → null; state: "active" → null
  - Participant private key (authentication provider): evidence: – → cbom-app-inventory.md section 2: application config and key length; note: stored AES-256-GCM encrypted in the authentication-provider database → stored AES-256-GCM encrypted in the authentication-provider database (32-byte key in Secret authenticationprovider-db-cipher-secret); source: – → manual; state: "active" → null
  - OpenBao transit key gaia-x-key1: evidence: – → cbom-app-inventory.md section 3.3; note: transit/simpl → transit/simpl; reading key types needs an OpenBao token, so not collected; source: – → manual; state: "active" → null
  - VC issuer did:key (paused data services): evidence: – → local-lab/32-vc-issuer-test-identity.sh; note: signs verifiable credentials → signs verifiable credentials; created by 32-vc-issuer-test-identity.sh; source: – → manual; state: "active" → null
- **library** (3)
  - OpenSSL 3.0.2: note: no ML-KEM → –; used-by: PostgreSQL (spilo, Ubuntu 22.04) → ghcr.io/zalando/spilo-18:4.1-p2
  - OpenSSL 3.5.5: note: ML-KEM capable; ingress-nginx is retired since March 2026 → –; used-by: ingress-nginx v1.15.1 → python:3.14.4, quay.io/argoproj/argocd:v3.6.3, registry.k8s.io/ingress-nginx/controller:v1.15.1@sha256:594ceea76b01c592858f803f9ff4d2cb40542cae2060410b2c95f75907d659e1
  - OpenSSL 3.5.9: note: ML-KEM capable → –; used-by: Simpl service images (Alpine 3.24), frontends → docker.io/simpl-local/authentication-provider-be:3.0.7-arm64, docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25, docker.io/simpl-local/consent-management-be:3.0.2-arm64, docker.io/simpl-local/identity-provider-be:3.0.5-arm64, docker.io/simpl-local/onboarding-be:3.0.4-arm64, docker.io/simpl-local/sec

