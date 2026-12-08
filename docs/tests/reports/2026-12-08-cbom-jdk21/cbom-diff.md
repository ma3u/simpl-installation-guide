# CBOM diff

Old: `tests/reports/2026-12-08-cbom/cbom.cdx.json` (2026-12-08T11:33:13Z, 262 components)  
New: `tests/reports/2026-12-08-cbom-jdk21/cbom.cdx.json` (2026-12-08T17:40:53Z, 472 components)

## Readiness measures

| Measure | Old | New |
|---|---|---|
| TLS endpoints offering hybrid ML-KEM | 23 of 25 | **20 of 25** |
| tier-2 mTLS endpoints offering hybrid ML-KEM | 3 of 3 | **0 of 3** |
| algorithms in use | 27 | 27 |
| of them quantum-vulnerable | 18 | 18 |
| certificates | 75 | 75 |
| certificates with a quantum-vulnerable key | 75 | 75 |
| CAs valid after 2035 | 10 | 10 |
| Java runtimes below 25.0.5 (no hybrid TLS by default) | 11 of 14 | **13 of 13** |
| Kafka client references to a plaintext listener | 27 | 27 |
| Redis without TLS | 4 | 4 |
| OpenBao listener without TLS | True | True |
| Keycloak realms advertising RSA1_5 / PKCE plain | 7 / 7 | 7 / 7 |

## Components: 214 added, 4 removed, 31 changed

### Added

- **container** (69)
  - code.europa.eu:4567/simpl/simpl-open/security/access-control-and-trust/authentication-provider-federation/authentication-provider/authentication-provider-be:3.0.7 `app-authentication-provider-be-3.0.7-8bb42e`
  - code.europa.eu:4567/simpl/simpl-open/security/access-control-and-trust/authentication-provider-federation/authentication-provider/authentication-provider-fe:3.0.5 `app-authentication-provider-fe-3.0.5-c7e9a0`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-discovery/resource-catalogue/federated-catalogue/catalogue-be:1.1.2 `app-catalogue-be-1.1.2-335009`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-discovery/search-engine/catalogue-search/catalogue-client-be:1.27.0 `app-catalogue-client-be-1.27.0-8f32d0`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-discovery/search-engine/catalogue-search/catalogue-client-fe:2.10.1 `app-catalogue-client-fe-2.10.1-67595f`
  - quay.io/jetstack/cert-manager-cainjector:v1.21.3 `app-cert-manager-cainjector-v1.21.3-587ce9`
  - quay.io/jetstack/cert-manager-controller:v1.21.3 `app-cert-manager-controller-v1.21.3-60ed4d`
  - quay.io/jetstack/cert-manager-webhook:v1.21.3 `app-cert-manager-webhook-v1.21.3-151005`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/connector-be:1.1.3 `app-connector-be-1.1.3-4d20e5`
  - code.europa.eu:4567/simpl/simpl-open/governance/consent-management/consent-management/consent-management-service/consent-management-be:3.0.2 `app-consent-management-be-3.0.2-788088`
  - code.europa.eu:4567/simpl/simpl-open/governance/consent-management/consent-management/consent-management-service/consent-management-fe:1.0.2 `app-consent-management-fe-1.0.2-ad3c03`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/resource-consumption/contract-consumption-adapter-be:1.25.1 `app-contract-consumption-adapter-be-1.25.1-f10533`
  - code.europa.eu:4567/simpl/simpl-open/governance/contract-management/contract-lifecycle-management/contract-manager/contract-manager-be:3.7.1 `app-contract-manager-be-3.7.1-a6b2f1`
  - quay.io/metallb/controller:v0.16.2 `app-controller-v0.16.2-0dbe73`
  - registry.k8s.io/coredns/coredns:v1.14.6 `app-coredns-v1.14.6-223fe5`
  - curlimages/curl:8.22.0 `app-curl-8.22.0-669dcd`
  - curlimages/curl:8.6.0 `app-curl-8.6.0-849fc0`
  - docker.io/dagster/dagster-celery-k8s:1.12.8 `app-dagster-celery-k8s-1.12.8-05849e`
  - docker:29.9.3-dind `app-docker-29.9.3-dind-ab5024`
  - code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/edc-connector-adapter-be:1.19.2 `app-edc-connector-adapter-be-1.19.2-19ea2b`
  - keyfactor/ejbca-ce:8.2.0.1 `app-ejbca-ce-8.2.0.1-0cd759`
  - code.europa.eu:4567/simpl/simpl-open/development/iaa/ejbca-preconfig:1.0.3 `app-ejbca-preconfig-1.0.3-1e04ac`
  - secoresearch/fuseki:5.3.0 `app-fuseki-5.3.0-e74cd1`
  - docker.gitea.com/gitea:28.3.0-rootless `app-gitea-28.3.0-rootless-dc892c`
  - code.europa.eu:4567/simpl/simpl-open/security/access-control-and-trust/identity-provider-federation/identity-provider/identity-provider-be:3.0.5 `app-identity-provider-be-3.0.5-466742`
  - code.europa.eu:4567/simpl/simpl-open/security/access-control-and-trust/identity-provider-federation/identity-provider/identity-provider-fe:3.0.8 `app-identity-provider-fe-3.0.8-f2bb89`
  - code.europa.eu:4567/simpl/simpl-open/security/credential-management/vc-issuance-verification/issuer-service/issuer-service-be:1.4.0 `app-issuer-service-be-1.4.0-3aa584`
  - docker.io/keycloak/keycloak:26.4 `app-keycloak-26.4-90cc43`
  - docker.io/kindest/kindnetd:v20260820-69b56db7 `app-kindnetd-v20260820-69b56db7-ca6d3a`
  - registry.k8s.io/kube-proxy:v1.37.0 `app-kube-proxy-v1.37.0-5fbbbe`
  - registry.k8s.io/kube-state-metrics/kube-state-metrics:v2.20.0 `app-kube-state-metrics-v2.20.0-8a26a7`
  - docker.io/kindest/local-path-provisioner:v20260820-69b56db7 `app-local-path-provisioner-v20260820-69b56db7-6aa6b0`
  - ghcr.io/axllent/mailpit:v1.34.0 `app-mailpit-v1.34.0-01e7ba`
  - registry.k8s.io/metrics-server/metrics-server:v0.9.0 `app-metrics-server-v0.9.0-2edf09`
  - neo4j:5.14.0 `app-neo4j-5.14.0-6c8603`
  - registry.k8s.io/sig-storage/nfs-provisioner:v4.0.8 `app-nfs-provisioner-v4.0.8-e0004f`
  - nginx:1.31-alpine `app-nginx-1.31-alpine-0bce59`
  - code.europa.eu:4567/simpl/simpl-open/governance/participant-management/onboarding/onboarding/onboarding-be:3.0.4 `app-onboarding-be-3.0.4-19fbe6`
  - code.europa.eu:4567/simpl/simpl-open/governance/participant-management/onboarding/onboarding/onboarding-fe:3.0.5 `app-onboarding-fe-3.0.5-449f46`
  - quay.io/openbao/openbao:2.6.2 `app-openbao-2.6.2-6d43b2`
  - … and 29 more
- **library** (145)
  - com.apicatalog:titanium-jcs 1.1.1 `lib-com.apicatalog-titanium-jcs-1.1.1`
  - com.apicatalog:titanium-json-ld 1.3.3 `lib-com.apicatalog-titanium-json-ld-1.3.3`
  - com.apicatalog:titanium-json-ld 1.4.1 `lib-com.apicatalog-titanium-json-ld-1.4.1`
  - com.apicatalog:titanium-json-ld 1.7.0 `lib-com.apicatalog-titanium-json-ld-1.7.0`
  - com.apicatalog:titanium-rdf-n-quads 1.0.2 `lib-com.apicatalog-titanium-rdf-n-quads-1.0.2`
  - com.apicatalog:titanium-rdfc 2.0.0 `lib-com.apicatalog-titanium-rdfc-2.0.0`
  - com.danubetech:data-integrity-java 1.21.0 `lib-com.danubetech-data-integrity-java-1.21.0`
  - com.danubetech:data-integrity-java 1.24.0 `lib-com.danubetech-data-integrity-java-1.24.0`
  - com.danubetech:key-formats-java 1.15.0 `lib-com.danubetech-key-formats-java-1.15.0`
  - com.danubetech:key-formats-java 1.25.0 `lib-com.danubetech-key-formats-java-1.25.0`
  - com.danubetech:key-formats-java 1.32.0 `lib-com.danubetech-key-formats-java-1.32.0`
  - com.danubetech:verifiable-credentials-java 1.27.0 `lib-com.danubetech-verifiable-credentials-java-1.27.0`
  - com.danubetech:verifiable-credentials-java 1.29.0 `lib-com.danubetech-verifiable-credentials-java-1.29.0`
  - com.danubetech:verifiable-credentials-java 1.9.0 `lib-com.danubetech-verifiable-credentials-java-1.9.0`
  - com.google.crypto.tink:tink 1.15.0 `lib-com.google.crypto.tink-tink-1.15.0`
  - com.nimbusds:nimbus-jose-jwt 10.0.2 `lib-com.nimbusds-nimbus-jose-jwt-10.0.2`
  - com.nimbusds:nimbus-jose-jwt 10.6 `lib-com.nimbusds-nimbus-jose-jwt-10.6`
  - com.nimbusds:nimbus-jose-jwt 10.9 `lib-com.nimbusds-nimbus-jose-jwt-10.9`
  - com.nimbusds:nimbus-jose-jwt 10.9.1 `lib-com.nimbusds-nimbus-jose-jwt-10.9.1`
  - com.nimbusds:nimbus-jose-jwt 9.21 `lib-com.nimbusds-nimbus-jose-jwt-9.21`
  - eu.europa.ec.joinup.sd-dss:dss-cades 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-cades-6.2`
  - eu.europa.ec.joinup.sd-dss:dss-jades 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-jades-6.2`
  - eu.europa.ec.joinup.sd-dss:dss-pades 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-pades-6.2`
  - eu.europa.ec.joinup.sd-dss:dss-pades-pdfbox 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-pades-pdfbox-6.2`
  - eu.europa.ec.joinup.sd-dss:dss-token 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-token-6.2`
  - eu.europa.ec.joinup.sd-dss:dss-xades 6.2 `lib-eu.europa.ec.joinup.sd-dss-dss-xades-6.2`
  - github.com/cloudflare/circl v1.4.0 `lib-github.com-cloudflare-circl-v1.4.0`
  - github.com/cloudflare/circl v1.6.0 `lib-github.com-cloudflare-circl-v1.6.0`
  - github.com/cloudflare/circl v1.6.1 `lib-github.com-cloudflare-circl-v1.6.1`
  - github.com/cloudflare/circl v1.6.3 `lib-github.com-cloudflare-circl-v1.6.3`
  - github.com/go-jose/go-jose/v3 v3.0.5 `lib-github.com-go-jose-go-jose-v3-v3.0.5`
  - github.com/go-jose/go-jose/v4 v4.0.5 `lib-github.com-go-jose-go-jose-v4-v4.0.5`
  - github.com/go-jose/go-jose/v4 v4.1.2 `lib-github.com-go-jose-go-jose-v4-v4.1.2`
  - github.com/go-jose/go-jose/v4 v4.1.3 `lib-github.com-go-jose-go-jose-v4-v4.1.3`
  - github.com/go-jose/go-jose/v4 v4.1.4 `lib-github.com-go-jose-go-jose-v4-v4.1.4`
  - github.com/go-jose/go-jose/v4 v4.1.7 `lib-github.com-go-jose-go-jose-v4-v4.1.7`
  - github.com/golang-jwt/jwt/v4 v4.5.1 `lib-github.com-golang-jwt-jwt-v4-v4.5.1`
  - github.com/golang-jwt/jwt/v4 v4.5.2 `lib-github.com-golang-jwt-jwt-v4-v4.5.2`
  - github.com/golang-jwt/jwt/v5 v5.2.2 `lib-github.com-golang-jwt-jwt-v5-v5.2.2`
  - github.com/golang-jwt/jwt/v5 v5.3.0 `lib-github.com-golang-jwt-jwt-v5-v5.3.0`
  - … and 105 more

### Removed

- **container** (3)
  - docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25 `app-authentication-provider-be-3.0.7-arm64-jdk25-e08b3f`
  - docker.io/simpl-local/tier-2-gateway:3.0.7-arm64-jdk25 `app-tier-2-gateway-3.0.7-arm64-jdk25-01763b`
  - docker.io/simpl-local/tier-2-proxy:1.7.2-arm64-jdk25 `app-tier-2-proxy-1.7.2-arm64-jdk25-b1fd37`
- **library** (1)
  - OpenJDK (Temurin) 25.0.5 `lib-openjdk-temurin-25.0.5`

### Changed

- **library** (28)
  - com.apicatalog:titanium-json-ld 1.3.2: used-by: code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0 → code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0, code.europa.eu:4567/simpl/simpl-open/integration/resource-discovery/resource-catalogue/federated-catalogue/catalogue-be:1.1.2
  - com.apicatalog:titanium-rdf-api 1.0.0: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europ
  - github.com/golang-jwt/jwt/v5 v5.3.1: used-by: chrislusf/seaweedfs:latest → chrislusf/seaweedfs:latest, docker.gitea.com/gitea:28.3.0-rootless, docker:29.9.3-dind, ghcr.io/bank-vaults/vault-secrets-webhook:v1.23.1, quay.io/argoproj/argocd:v3.6.3, quay.io/jetstack/cert-manager-controller:v1.21.3, quay.io/openbao/openbao:2.6.2, quay.io/openbao/openbao:2.7.3, registry.k8s.io/coredns/coredns:v1.14.6, registry.k8s.io/kube-state-metrics/kub
  - gnutls 3.8.13-r0: used-by: code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/suppo
  - golang.org/x/crypto v0.58.0: used-by: chrislusf/seaweedfs:latest → chrislusf/seaweedfs:latest, docker.gitea.com/gitea:28.3.0-rootless, docker:29.9.3-dind, quay.io/argoproj/argocd:v3.6.3
  - libcrypto3 3.5.7-r0: used-by: code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0, code.europa.eu:4567/simpl/simpl-open/data/
  - libcrypto3 3.5.8-r0: used-by: code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0 → code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0, curlimages/curl:8.22.0
  - libcrypto3 3.5.9-r0: used-by: alpine:3.23, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2 → alpine:3.23, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/governance/consent-management/consent-management/consent-management-service/c
  - libgcrypt 1.12.2-r0: used-by: code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/suppo
  - libgcrypt20 1.10.1-3+deb12u1: used-by: code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.1.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/semaphoreui-deployer-service/semaphoreui-deployer-service-chart:0.2.3 → code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.
  - libgcrypt20 1.12.0-2ubuntu1.1: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/edc-connector-adapter-be:1.19
  - libssl3 3.0.20-1~deb12u2: used-by: code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.1.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/semaphoreui-deployer-service/semaphoreui-deployer-service-chart:0.2.3 → code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.
  - libssl3 3.5.7-r0: used-by: code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0, code.europa.eu:4567/simpl/simpl-open/data/
  - libssl3 3.5.8-r0: used-by: code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0 → code.europa.eu:4567/simpl/simpl-open/cross-cutting/samples/contract-billing-stubs:2.9.0, curlimages/curl:8.22.0
  - libssl3 3.5.9-r0: used-by: alpine:3.23, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2 → alpine:3.23, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/governance/consent-management/consent-management/consent-management-service/c
  - libssl3t64 3.5.5-1ubuntu3.7: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/edc-connector-adapter-be:1.19
  - OpenJDK (Temurin) 21.0.13: used-by: docker.io/simpl-local/authentication-provider-be:3.0.7-arm64, docker.io/simpl-local/consent-management-be:3.0.2-arm64, docker.io/simpl-local/identity-provider-be:3.0.5-arm64, docker.io/simpl-local/onboarding-be:3.0.4-arm64, docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64, docker.io/simpl-local/users-roles-be:3.0.4-arm64 → docker.io/simpl-local/authentication-provider-be:
  - OpenJDK (Temurin) 21.0.13.1: used-by: docker.io/simpl-local/tier-1-gateway:3.0.5-arm64 → docker.io/simpl-local/tier-1-gateway:3.0.5-arm64, docker.io/simpl-local/tier-2-gateway:3.0.7-arm64
  - openssl 3.0.20-1~deb12u2: used-by: code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.1.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/semaphoreui-deployer-service/semaphoreui-deployer-service-chart:0.2.3 → code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/dagster-workflow-template:0.
  - openssl 3.5.5-1ubuntu3.7: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/edc-connector-adapter-be:1.19
  - openssl 3.5.7-r0: used-by: code.europa.eu:4567/simpl/simpl-open/data/data-governance/data-quality-rules:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/vocabulary-hub/vocabulary-manager/vocabulary-manager-be:1.0.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0, code.europa.eu:4567/simpl/simpl-open/data/
  - OpenSSL 3.5.9: used-by: docker.io/simpl-local/authentication-provider-be:3.0.7-arm64, docker.io/simpl-local/authentication-provider-be:3.0.7-arm64-jdk25, docker.io/simpl-local/consent-management-be:3.0.2-arm64, docker.io/simpl-local/identity-provider-be:3.0.5-arm64, docker.io/simpl-local/onboarding-be:3.0.4-arm64, docker.io/simpl-local/security-attributes-provider-be:3.0.5-arm64, docker.io/simpl-local/tier-1-gat
  - openssl 3.5.9-r0: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-manager-be:1.0.2, code.europa.eu:4567/simpl/simpl-open/governance/consent-management/consent-management/consent-management-service/consent-management-be:3.0.2
  - org.bouncycastle:bcpkix-jdk18on 1.84: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.
  - org.bouncycastle:bcprov-jdk18on 1.84: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/gateway-oauth2-cl
  - org.bouncycastle:bcutil-jdk18on 1.84: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/data/supporting-data-services/data-orchestration/orchestration-platform/asset-orchestrator:0.7.0 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.
  - stdlib v1.26.7: used-by: code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1 → code.europa.eu:4567/simpl/simpl-open/data/semantics-and-vocabulary/schema-management/schema-manager/schema-sync-adapter-be:1.8.1, code.europa.eu:4567/simpl/simpl-open/integration/resource-sharing/resource-sharing-runtime/connector/edc-connector-adapter-be:1.19
  - stdlib v1.27.4: used-by: chrislusf/seaweedfs:latest → chrislusf/seaweedfs:latest, docker.gitea.com/runner:6.0.0, docker:29.9.3-dind, ghcr.io/axllent/mailpit:v1.34.0, quay.io/argoproj/argocd:v3.6.3, quay.io/openbao/openbao:2.7.3
- **protocol** (3)
  - mTLS between participants: authority/tier2-gateway:443: accepted-groups: X25519MLKEM768, X25519, secp256r1, secp384r1 → X25519, secp256r1, secp384r1; default-group: X25519MLKEM768 → X25519; hybrid-endpoints: 1 → 0; cryptoRefArray: ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519",  → ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519"]
  - mTLS between participants: consumer/tier2-gateway:443: accepted-groups: X25519MLKEM768, X25519, secp256r1, secp384r1 → X25519, secp256r1, secp384r1; default-group: X25519MLKEM768 → X25519; hybrid-endpoints: 1 → 0; cryptoRefArray: ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519",  → ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519"]
  - mTLS between participants: provider/tier2-gateway:443: accepted-groups: X25519MLKEM768, X25519, secp256r1, secp384r1 → X25519, secp256r1, secp384r1; default-group: X25519MLKEM768 → X25519; hybrid-endpoints: 1 → 0; cryptoRefArray: ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519",  → ["alg-aes-256-gcm", "alg-kex-secp256r1", "alg-kex-secp384r1", "alg-kex-x25519"]

