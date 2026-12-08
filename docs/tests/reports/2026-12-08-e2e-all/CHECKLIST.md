# Local lab: frontends and endpoints, 8 Dec 2026

Lab: kind on OrbStack (MacBook), all images native arm64. Frontends: `node tests/e2e/frontends.mjs` (headless Chrome, Keycloak login as the demo users, every API call of the page checked for 5xx), 09:12 UTC, with the data services' back ends resumed for the check. Endpoints: the endpoint check of the two-phase run with the web UIs up (`PHASES=1 tests/run-all.sh`, [report](../2026-12-08-paused/REPORT.md)): DNS, certificate and HTTP status.

**Frontends: 17/17 pass · Endpoints: 32/32 reachable with a valid certificate · Bruno: 335/335 tests**

## Frontends

| | Page | User | Load | Shows |
|---|---|---|---|---|
| ✅ | [authority-onboarding](https://authority.fe.authority.simpl.test/onboarding) | `m.t` | 3.7 s | Onboarding |
| ✅ | [authority-participant-utility](https://authority.fe.authority.simpl.test/participant-utility) | `m.t` | 5.7 s | Authentication Provider |
| ✅ | [authority-home](https://authority.fe.authority.simpl.test/) | `e.j` | 3.7 s | Welcome to Simpl Open |
| ✅ | [authority-users-roles](https://authority.fe.authority.simpl.test/users-roles) | `m.f` | 5.7 s | Users and Roles |
| ✅ | [authority-sap](https://authority.fe.authority.simpl.test/sap) | `m.m` | 5.1 s | Security Attributes Provider |
| ✅ | [authority-identity-provider](https://authority.fe.authority.simpl.test/identity-provider) | `m.m` | 4.3 s | Identity Provider |
| ✅ | [schema-manager](https://schema-manager-fe.authority.simpl.test/) | `ga.manager` | 5.7 s | SIMPL Schema Manager |
| ✅ | [provider-home](https://participant.fe.provider.simpl.test/) | `t.w` | 3.2 s | Welcome to Simpl Open |
| ✅ | [provider-participant-utility](https://participant.fe.provider.simpl.test/participant-utility) | `t.w` | 6.2 s | Authentication Provider |
| ✅ | [provider-users-roles](https://participant.fe.provider.simpl.test/users-roles) | `t.w` | 4.3 s | Users and Roles |
| ✅ | [provider-consent-management](https://participant.fe.provider.simpl.test/consent-management) | `d.c` | 6.3 s | Consent Management |
| ✅ | [provider-sd-ui](https://sd-ui.provider.simpl.test/) | `provider.user` | 6.7 s | Create Resource Description |
| ✅ | [provider-catalogue-ui](https://catalogue-ui.provider.simpl.test/) | `provider.user` | 4.7 s | Search federated catalogue |
| ✅ | [consumer-home](https://participant.fe.consumer.simpl.test/) | `t.w` | 3.4 s | Welcome to Simpl Open |
| ✅ | [consumer-participant-utility](https://participant.fe.consumer.simpl.test/participant-utility) | `t.w` | 5.6 s | Authentication Provider |
| ✅ | [consumer-users-roles](https://participant.fe.consumer.simpl.test/users-roles) | `t.w` | 3.7 s | Users and Roles |
| ✅ | [consumer-catalogue-ui](https://catalogue-ui.consumer.simpl.test/) | `m.b` | 5.7 s | Search federated catalogue |

## Endpoints

| | Agent | Endpoint | Status | Meaning |
|---|---|---|---|---|
| ✅ | argocd | `https://argocd.simpl.test/` | 200 | OK |
| ✅ | authority | `https://authority.be.authority.simpl.test/` | 401 | login required (expected) |
| ✅ | authority | `https://authority.fe.authority.simpl.test/` | 200 | OK |
| ✅ | authority | `https://authority.fe.authority.simpl.test/identity-provider` | 200 | OK |
| ✅ | authority | `https://authority.fe.authority.simpl.test/onboarding` | 200 | OK |
| ✅ | authority | `https://authority.fe.authority.simpl.test/participant-utility` | 200 | OK |
| ✅ | authority | `https://authority.fe.authority.simpl.test/sap` | 200 | OK |
| ✅ | authority | `https://authority.fe.authority.simpl.test/users-roles` | 200 | OK |
| ✅ | authority | `https://quality-scoring-service.authority.simpl.test/v1` | 404 | no route on the prefix (L28, expected) |
| ✅ | authority | `https://schema-manager-fe.authority.simpl.test/` | 200 | OK |
| ✅ | authority | `https://vocabulary-manager.authority.simpl.test/v1` | 500 | 500 on the bare prefix (L28, expected) |
| ✅ | common | `kafka-bootstrap.common.simpl.test` | passthrough | TLS passthrough to Kafka (expected) |
| ✅ | common | `kafka0.common.simpl.test` | passthrough | TLS passthrough to Kafka (expected) |
| ✅ | common | `https://mailpit.common.simpl.test/` | 401 | login required (expected) |
| ✅ | common | `https://redpanda.common.simpl.test/` | 401 | login required (expected) |
| ✅ | common | `https://secrets.common.simpl.test/` | 307 | redirect to the OpenBao UI (expected) |
| ✅ | consumer | `https://catalogue-ui.consumer.simpl.test/` | 302 | redirect to Keycloak login (expected) |
| ✅ | consumer | `https://participant.be.consumer.simpl.test/` | 401 | login required (expected) |
| ✅ | consumer | `https://participant.fe.consumer.simpl.test/` | 200 | OK |
| ✅ | consumer | `https://participant.fe.consumer.simpl.test/participant-utility` | 200 | OK |
| ✅ | consumer | `https://participant.fe.consumer.simpl.test/users-roles` | 200 | OK |
| ✅ | provider | `https://catalogue-ui.provider.simpl.test/` | 302 | redirect to Keycloak login (expected) |
| ✅ | provider | `https://files.provider.simpl.test/` | 403 | no anonymous listing (expected) |
| ✅ | provider | `https://gitea.provider.simpl.test/` | 200 | OK |
| ✅ | provider | `https://participant-oauth-client.provider.simpl.test/` | 302 | redirect to Keycloak login (expected) |
| ✅ | provider | `https://participant.be.provider.simpl.test/` | 401 | login required (expected) |
| ✅ | provider | `https://participant.fe.provider.simpl.test/` | 200 | OK |
| ✅ | provider | `https://participant.fe.provider.simpl.test/consent-management` | 200 | OK |
| ✅ | provider | `https://participant.fe.provider.simpl.test/participant-utility` | 200 | OK |
| ✅ | provider | `https://participant.fe.provider.simpl.test/users-roles` | 200 | OK |
| ✅ | provider | `https://sd-ui.provider.simpl.test/` | 302 | redirect to Keycloak login (expected) |
| ✅ | provider | `https://superset.provider.simpl.test/` | 302 | redirect to Keycloak login (expected) |

## Screenshots

### authority-onboarding (Authority notary)

![authority-onboarding](authority-onboarding.png)

### authority-participant-utility (Authority notary)

![authority-participant-utility](authority-participant-utility.png)

### authority-home (Authority tier-2 manager)

![authority-home](authority-home.png)

### authority-users-roles (Authority user admin (T1UAR_M))

![authority-users-roles](authority-users-roles.png)

### authority-sap (Authority attribute manager (IATTR_M))

![authority-sap](authority-sap.png)

### authority-identity-provider (Authority attribute manager (IATTR_M))

![authority-identity-provider](authority-identity-provider.png)

### schema-manager (Authority schema admin)

![schema-manager](schema-manager.png)

### provider-home (Provider user admin)

![provider-home](provider-home.png)

### provider-participant-utility (Provider user admin)

![provider-participant-utility](provider-participant-utility.png)

### provider-users-roles (Provider user admin)

![provider-users-roles](provider-users-roles.png)

### provider-consent-management (Provider consent manager)

![provider-consent-management](provider-consent-management.png)

### provider-sd-ui (Provider publisher)

![provider-sd-ui](provider-sd-ui.png)

### provider-catalogue-ui (Provider publisher)

![provider-catalogue-ui](provider-catalogue-ui.png)

### consumer-home (Consumer user admin)

![consumer-home](consumer-home.png)

### consumer-participant-utility (Consumer user admin)

![consumer-participant-utility](consumer-participant-utility.png)

### consumer-users-roles (Consumer user admin)

![consumer-users-roles](consumer-users-roles.png)

### consumer-catalogue-ui (Consumer catalogue user)

![consumer-catalogue-ui](consumer-catalogue-ui.png)

