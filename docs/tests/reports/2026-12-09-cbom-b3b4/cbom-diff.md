# CBOM diff

Old: `tests/reports/2026-12-09-cbom-b1/cbom.cdx.json` (2026-12-09T21:04:07Z, 474 components)  
New: `tests/reports/2026-12-09-cbom-b3b4/cbom.cdx.json` (2026-12-09T21:21:50Z, 471 components)

## Readiness measures

| Measure | Old | New |
|---|---|---|
| TLS endpoints offering hybrid ML-KEM | 23 of 25 | 23 of 25 |
| tier-2 mTLS endpoints offering hybrid ML-KEM | 3 of 3 | 3 of 3 |
| algorithms in use | 27 | **25** |
| of them quantum-vulnerable | 18 | **16** |
| certificates | 76 | 76 |
| certificates with a quantum-vulnerable key | 76 | 76 |
| CAs valid after 2035 | 10 | 10 |
| Java runtimes below 25.0.5 (no hybrid TLS by default) | 5 of 14 | 5 of 14 |
| Kafka client references to a plaintext listener | 27 | 27 |
| Redis without TLS | 4 | 4 |
| OpenBao listener without TLS | True | True |
| Keycloak realms advertising RSA1_5 / PKCE plain | 7 / 7 | **0 / 7** |

## Components: 1 added, 4 removed, 8 changed

### Added

- **algorithm** (1)
  - AES-256 `alg-aes-256`

### Removed

- **algorithm** (3)
  - 3DES `alg-3des`
  - AES-128 `alg-aes-128`
  - RSA1_5 (RSAES-PKCS1-v1_5) `alg-rsa1_5`
- **protocol** (1)
  - Keycloak advertises RSA1_5 token encryption `proto-keycloak-rsa1_5`

### Changed

- **key or secret** (7)
  - Keycloak authority realm authority: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak authority realm master: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak authority realm onboarding: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak consumer realm master: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak consumer realm participant: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak provider realm master: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
  - Keycloak provider realm participant: aes-generated: algorithmRef: "alg-aes-128" → "alg-aes-256"; size: 128 → 256
- **protocol** (1)
  - PostgreSQL TLS (common/pg-cluster-0): remote-sessions: 116x TLSv1.3 TLS_AES_256_GCM_SHA384 → 117x TLSv1.3 TLS_AES_256_GCM_SHA384; ssl_ciphers: HIGH:MEDIUM:+3DES:!aNULL → HIGH:!aNULL:!MEDIUM:!3DES; cryptoRefArray: ["alg-3des", "alg-aes-256-gcm", "alg-kex-secp256r1"] → ["alg-aes-256-gcm", "alg-kex-secp256r1"]

