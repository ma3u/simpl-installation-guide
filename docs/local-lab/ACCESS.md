# Local Simpl-Open lab: endpoints and logins

All 26 endpoints below were checked on **30 Nov 2026** with [`check-endpoints.sh`](check-endpoints.sh) (DNS → TLS with the local CA → HTTP → ready pods). Passwords are **not** in this file: [`show-credentials.sh`](show-credentials.sh) collects them from the cluster and OpenBao into a local file with mode 600 (`LOCAL-CREDENTIALS.md`, never commit it).

| | |
|---|---|
| Cluster | kind `simpl` (kubectl context `kind-simpl`), Kubernetes 1.37 |
| Domain | `*.simpl.test`: private, served by the `simpl-dns` container on your Mac |
| Entry point | `https://<name>.simpl.test` → `simpl-ingress-443` (127.0.0.1:443) → ingress-nginx 192.168.97.200 |
| TLS | Local CA "Simpl-Open Local Root CA (simpl.test only)", name-constrained to `*.simpl.test` |
| Status legend | ✅ reachable as expected · 🔒 reachable, login required (401/403/redirect) · ⏳ waits for onboarding · ⚠️ reachable, see note |

## One-time setup on the Mac (done)

```bash
sudo mkdir -p /etc/resolver && printf 'nameserver 127.0.0.1\nport 15353\n' | sudo tee /etc/resolver/simpl.test
```

```bash
security add-trusted-cert -r trustRoot -p ssl -k ~/Library/Keychains/login.keychain-db docs/local-lab/simpl-root-ca.crt
```

The CA is installed in the login keychain (SHA-256 `88A0FDC4…16922202`). All 14 HTTPS hosts verify with macOS system trust, and any new `*.simpl.test` certificate (Consumer, …) chains to the same CA, so it's trusted automatically.

**Browsers:** quit Chrome completely (Cmd-Q) and reopen it. That also clears any earlier "proceed anyway" exceptions, which keep showing "Not Secure" until a restart. Safari and Edge use the same keychain. Firefox: set `security.enterprise_roots.enabled` to `true` in `about:config`.

Check that everything is reachable:

```bash
cd docs/local-lab && ./check-endpoints.sh
```

## Platform

| Endpoint | What | Login | Password | Status |
|---|---|---|---|---|
| https://argocd.simpl.test | Argo CD: all Simpl apps, sync, logs | `admin` | `show-credentials.sh` | ✅ 200 |

## Common Components (`common`)

| Endpoint | What | Login | Password | Status |
|---|---|---|---|---|
| https://secrets.common.simpl.test | OpenBao UI: all component secrets (engine `simpl/`) | method *Token* | `show-credentials.sh` | 🔒 307 → UI |
| https://mailpit.common.simpl.test | Mailpit: test mailbox for all e-mails Simpl sends | basic auth (user in item) | `show-credentials.sh` | 🔒 401 |
| https://redpanda.common.simpl.test | Redpanda Console: Kafka topics, consumer groups | `admin` | `show-credentials.sh` | 🔒 401 |
| tls://kafka-bootstrap.common.simpl.test:443 | Kafka external bootstrap (TLS passthrough, Strimzi CA) | Kafka SCRAM users from OpenBao `simpl/common-kafka-credentials` | — | ✅ TLS |
| tls://kafka0.common.simpl.test:443 | Kafka broker 0, external (TLS passthrough) | as above | — | ✅ TLS |
| PostgreSQL `pg-cluster.common.svc:5432` | All Simpl databases (Zalando operator) | `postgres` | `show-credentials.sh` | port-forward: `kubectl --context kind-simpl -n common port-forward svc/pg-cluster 5432` |

## Governance Authority (`authority`)

| Endpoint | What | Login | Password | Status |
|---|---|---|---|---|
| https://authority.fe.authority.simpl.test | Landing page | — | — | ✅ 200 |
| https://authority.fe.authority.simpl.test/onboarding | Onboarding: participants register and submit requests | applicant account (self-registered) | — | ✅ 200 |
| https://authority.fe.authority.simpl.test/identity-provider | Identity provider: review and approve onboarding requests, templates | `e.j` (T2IAA_M), `m.t` (NOTARY) | `show-credentials.sh` | ✅ 200 |
| https://authority.fe.authority.simpl.test/users-roles | Users and roles of the authority | `m.f` (T1UAR_M) | `show-credentials.sh` | ✅ 200 |
| https://authority.fe.authority.simpl.test/sap | Security attribute provider | `m.m` (IATTR_M) | `show-credentials.sh` | ✅ 200 |
| https://authority.fe.authority.simpl.test/participant-utility | Authentication provider: keypairs, credentials, echo page | `e.j` | `show-credentials.sh` | ✅ 200 |
| https://authority.be.authority.simpl.test | Back-end API via tier-1 gateway (`/auth` = Keycloak) | OIDC token | — | 🔒 401 |
| https://authority.be.authority.simpl.test/auth/admin/ | Keycloak admin console (realms `master`, `authority`) | `admin` | `show-credentials.sh` | 🔒 |
| https://schema-manager-fe.authority.simpl.test | Schema Manager UI | `ga.manager`, `s.m` (admin), `s.v` (viewer) | `show-credentials.sh` | ✅ 200 |
| https://vocabulary-manager.authority.simpl.test/v1/… | Vocabulary Manager API | `v.a` (admin), `v.v` (viewer) | `show-credentials.sh` | ⚠️ the bare `/v1` returns 500 instead of 404 (finding L28); the API routes below it work |
| https://quality-scoring-service.authority.simpl.test/v1/… | Quality scoring API | OIDC token | — | ⚠️ same as above |
| `tls.authority.authority.simpl.test` (in cluster only, LB 192.168.97.202) | Tier-2 gateway (mTLS between agents) | client certificate | — | ✅ DNS and TLS OK |

All 15 demo users share one test password (`show-credentials.sh`): `e.j`, `m.t`, `m.m`, `m.f`, `f.a`, `ga.manager`, `s.m`, `s.v`, `v.a`, `v.v`, `k.a`, `k.b`, `k.s`, `d.c`, `s.d`.

## Data Provider (`provider`)

| Endpoint | What | Login | Password | Status |
|---|---|---|---|---|
| https://participant.fe.provider.simpl.test | Landing page | — | — | ✅ 200 |
| https://participant.fe.provider.simpl.test/participant-utility | Authentication provider: keypair, CSR, install credential, echo page | provider user | `show-credentials.sh` | ✅ 200 |
| https://participant.fe.provider.simpl.test/users-roles | Users and roles of the provider | provider user | as above | ✅ 200 |
| https://participant.fe.provider.simpl.test/consent-management | Consent management | provider user | as above | ✅ 200 |
| https://catalogue-ui.provider.simpl.test | Catalogue search UI | provider user | as above | 🔒 302 → login |
| https://sd-ui.provider.simpl.test | Self-description creation wizard | provider user | as above | 🔒 302 → login |
| https://files.provider.simpl.test | Simpl files service | OIDC token | — | 🔒 403 |
| https://participant.be.provider.simpl.test | Back-end API via tier-1 gateway (`/auth` = Keycloak) | OIDC token | — | 🔒 401 |
| https://participant.be.provider.simpl.test/auth/admin/ | Keycloak admin console (provider) | `admin` | `show-credentials.sh` | 🔒 |
| `tls.participant.provider.simpl.test` (in cluster only, LB 192.168.97.203) | Tier-2 gateway | client certificate | — | ✅ onboarded 1 Dec 2026, echo CONNECTED, ping to Consumer and Authority OK |
| S3 `http://s3.s3.svc.cluster.local:8333` | SeaweedFS buckets `provider-edc`, `consumer-edc`, `dagster-workflow-bucket` | `simpladmin` | `show-credentials.sh` | in cluster only |

## Consumer (`consumer`)

| Endpoint | What | Login | Password | Status |
|---|---|---|---|---|
| https://participant.fe.consumer.simpl.test | Landing page | — | — | ✅ |
| https://participant.fe.consumer.simpl.test/participant-utility | Authentication provider: keypair, CSR, install credential, echo page | `a.w` (ONBOARDER_M), realm `participant` | `show-credentials.sh` | ✅ |
| https://participant.fe.consumer.simpl.test/users-roles | Users and roles of the consumer | `a.w` | as above | ✅ |
| https://catalogue-ui.consumer.simpl.test | Catalogue search UI | consumer user | as above | ⏸ paused (see below) |
| https://participant.be.consumer.simpl.test | Back-end API via tier-1 gateway (`/auth` = Keycloak) | OIDC token | — | 🔒 401 |
| https://participant.be.consumer.simpl.test/auth/admin/ | Keycloak admin console (consumer) | `admin` | `show-credentials.sh` | 🔒 |
| `tls.participant.consumer.simpl.test` (in cluster only, LB 192.168.97.204) | Tier-2 gateway | client certificate | — | ✅ onboarded 1 Dec 2026, echo CONNECTED, ping to Provider OK |

## Onboarding (done 1 Dec 2026 with [50-onboard.sh](50-onboard.sh))

| Who | Realm / where | Login | Password |
|---|---|---|---|
| Template author (T2IAA_M) | Authority, realm `authority` | `e.j` | `show-credentials.sh` |
| Approver (NOTARY) | Authority, realm `authority` | `m.t` | `show-credentials.sh` |
| Provider applicant (APPLICANT) | Authority, realm `onboarding`, https://authority.fe.authority.simpl.test/onboarding | `applicant.provider@simpl.test` | `show-credentials.sh` |
| Consumer applicant (APPLICANT) | as above | `applicant.consumer@simpl.test` | `show-credentials.sh` |
| Participant onboarder (ONBOARDER_M) | Provider / Consumer, realm `participant` | `a.w` | `show-credentials.sh` |

Participants: Provider `01a22ec7-7c17-74f1-b30a-47654ee2f677` ("Local Data Provider"), Consumer `01a22ec9-5c0b-7368-a055-9aaaa4829f28` ("Local Consumer"); credentials valid until 29 Nov 2028.

**Paused to save memory:** the data-exchange services (EDC, contract, catalogue UI, SD wizard, Authority schema/vocabulary/catalogue) are scaled to 0 with [22-pause-data-services.sh](22-pause-data-services.sh). Bring them back with `./22-pause-data-services.sh resume` (needs ~8 GiB free; see FINDINGS L34).

## Not available

| What | Why |
|---|---|
| Kibana, Elasticsearch, Logstash, APM (`*.common.simpl.test`) | Monitoring (ELK) disabled to save memory (`monitoring.enabled: false`) |
| pgAdmin | Disabled (`pg_admin.enabled: false`); use the PostgreSQL port-forward |
| Gitea, Dagster, Superset, Argo Workflows (provider) | Orchestration and infrastructure stacks not part of this deployment |
| EJBCA admin UI | Needs the SuperAdmin client certificate; its one-time enrolment password was only printed at the first start and is lost (finding L27) |
