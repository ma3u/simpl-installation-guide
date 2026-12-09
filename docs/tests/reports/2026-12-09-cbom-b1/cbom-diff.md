# CBOM diff

Old: `tests/reports/2026-12-09-cbom/cbom.cdx.json` (2026-12-09T20:23:51Z, 475 components)  
New: `tests/reports/2026-12-09-cbom-b1/cbom.cdx.json` (2026-12-09T21:04:07Z, 474 components)

## Readiness measures

| Measure | Old | New |
|---|---|---|
| TLS endpoints offering hybrid ML-KEM | 23 of 25 | 23 of 25 |
| tier-2 mTLS endpoints offering hybrid ML-KEM | 3 of 3 | 3 of 3 |
| algorithms in use | 27 | 27 |
| of them quantum-vulnerable | 18 | 18 |
| certificates | 76 | 76 |
| certificates with a quantum-vulnerable key | 76 | 76 |
| CAs valid after 2035 | 10 | 10 |
| Java runtimes below 25.0.5 (no hybrid TLS by default) | 11 of 14 | **5 of 14** |
| Kafka client references to a plaintext listener | 27 | 27 |
| Redis without TLS | 4 | 4 |
| OpenBao listener without TLS | True | True |
| Keycloak realms advertising RSA1_5 / PKCE plain | 7 / 7 | 7 / 7 |

## Components: 6 added, 7 removed, 4 changed

### Added

- **container** (6)
  - docker.io/simpl-local/consent-management-be:3.0.2-arm64-jdk25 `app-consent-management-be-3.0.2-arm64-jdk25-194f5b`
  - docker.io/simpl-local/identity-provider-be:3.0.5-arm64-jdk25 `app-identity-provider-be-3.0.5-arm64-jdk25-d29afd`
  - docker.io/simpl-local/onboarding-be:3.0.4-arm64-jdk25 `app-onboarding-be-3.0.4-arm64-jdk25-ea7744`
  - docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64-jdk25 `app-security-attributes-provider-be-3.0.5-arm64-jdk25-d81d33`
  - docker.io/simpl-local/tier-1-gateway:3.0.5-arm64-jdk25 `app-tier-1-gateway-3.0.5-arm64-jdk25-481e61`
  - docker.io/simpl-local/users-roles-be:3.0.4-arm64-jdk25 `app-users-roles-be-3.0.4-arm64-jdk25-40c4ae`

### Removed

- **container** (6)
  - docker.io/simpl-local/consent-management-be:3.0.2-arm64 `app-consent-management-be-3.0.2-arm64-abb46b`
  - docker.io/simpl-local/identity-provider-be:3.0.5-arm64 `app-identity-provider-be-3.0.5-arm64-f9793a`
  - docker.io/simpl-local/onboarding-be:3.0.4-arm64 `app-onboarding-be-3.0.4-arm64-7963ea`
  - docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64 `app-security-attributes-provider-be-3.0.5-arm64-535324`
  - docker.io/simpl-local/tier-1-gateway:3.0.5-arm64 `app-tier-1-gateway-3.0.5-arm64-36cd08`
  - docker.io/simpl-local/users-roles-be:3.0.4-arm64 `app-users-roles-be-3.0.4-arm64-100795`
- **library** (1)
  - OpenJDK (Temurin) 21.0.13.1 `lib-openjdk-temurin-21.0.13.1`

### Changed

- **library** (3)
  - OpenJDK (Temurin) 21.0.13: used-by: docker.io/simpl-local/authentication-provider-be:3.0.7-arm64, docker.io/simpl-local/consent-management-be:3.0.2-arm64, docker.io/simpl-local/identity-provider-be:3.0.5-arm64, docker.io/simpl-local/onboarding-be:3.0.4-arm64, docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64, docker.io/simpl-local/users-roles-be:3.0.4-arm64 → docker.io/simpl-local/authentication-provider-be:
  - OpenJDK (Temurin) 25.0.5: used-by: docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25, docker.io/simpl-local/tier-2-gateway:3.0.7-arm64-jdk25, docker.io/simpl-local/tier-2-proxy:1.7.2-arm64-jdk25 → docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25, docker.io/simpl-local/consent-management-be:3.0.2-arm64-jdk25, docker.io/simpl-local/identity-provider-be:3.0.5-arm64-jdk25, docker.io/simpl-loc
  - OpenSSL 3.5.9: used-by: docker.io/simpl-local/authentication-provider-be:3.0.7-arm64, docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25, docker.io/simpl-local/consent-management-be:3.0.2-arm64, docker.io/simpl-local/identity-provider-be:3.0.5-arm64, docker.io/simpl-local/onboarding-be:3.0.4-arm64, docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64, docker.io/simpl-local/tier-1-gat
- **protocol** (1)
  - PostgreSQL TLS (common/pg-cluster-0): remote-sessions: 117x TLSv1.3 TLS_AES_256_GCM_SHA384 → 116x TLSv1.3 TLS_AES_256_GCM_SHA384

