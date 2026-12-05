# Browser check of every STACKIT endpoint (5 Dec 2026, 16:20–16:35 UTC)

Every public URL of the STACKIT install (`simplhack.runs.onstackit.cloud`) opened in Chrome, with a screenshot, plus a scan of all pod logs of the last hour. Endpoint list: [ACCESS.md](ACCESS.md). Automated checks: [test report](../tests/reports/2026-12-05/REPORT.md).

## Result

| | |
|---|---|
| **Endpoints** | 30 browser URLs opened, all with a valid Let's Encrypt certificate. All 30 behave as expected since the P1 fix (17:05 UTC). |
| **Problem found and fixed** | SD wizard and both catalogue UIs sent the login back to `https://localhost/` (P1 below). Fixed: they now return to their own host. |
| **Argo CD** | Signed in (your session). 3 IAA apps show *Degraded*, 2 contract-billing apps *Progressing*, 8 parent apps *OutOfSync*: all explained below, no broken workload. |
| **Logs** | No crash loops. Restarts happened only during the deployment (start order). Real defects: P1, P4. Noise: P5, P6. |
| **Logins** | Not done by Claude: the STACKIT host isn't a local or `staging`/`test` host, so passwords may only be filled by 1Password, and the vault has only the `simpl.test` items. Your own Argo CD login worked (16:14 UTC). See [Logging in](#logging-in). |

## Every URL

The screenshots show the page only (Chrome runs in a full-screen Space, where window captures with the address bar come back blank); the URL is in the first column.

| # | URL | You see | Expected? | Screenshot |
|---|---|---|---|---|
| 1 | https://argocd.simplhack.runs.onstackit.cloud/ | Argo CD applications (signed in) | ✅ | [01](img/browser/01-argocd.jpg) |
| 2 | https://authority.be.authority.simplhack.runs.onstackit.cloud/ | JSON 401 "The user is not authenticated" | ✅ API gateway | [02](img/browser/02-authority-be.jpg) |
| 3 | https://authority.fe.authority.simplhack.runs.onstackit.cloud/ | "Welcome to Simpl Open" splash | ✅ | [03](img/browser/03-authority-fe.jpg) |
| 4 | …/identity-provider | Keycloak sign-in, realm `authority` | ✅ | [04](img/browser/04-authority-identity-provider.jpg) |
| 5 | …/onboarding | "Welcome to Simpl" + *Access the onboarding portal* | ✅ public page | [05](img/browser/05-authority-onboarding.jpg) |
| 6 | …/participant-utility | Keycloak sign-in, realm `authority` | ✅ | [06](img/browser/06-authority-participant-utility.jpg) |
| 7 | …/sap | Keycloak sign-in, realm `authority` | ✅ | [07](img/browser/07-authority-sap.jpg) |
| 8 | …/users-roles | Keycloak sign-in, realm `authority` | ✅ | [08](img/browser/08-authority-users-roles.jpg) |
| 9 | https://quality-scoring-service.authority.simplhack.runs.onstackit.cloud/v1 | nginx 404 | ✅ bare API path (L28) | [09](img/browser/09-quality-scoring.jpg) |
| 10 | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud/ | Keycloak sign-in, realm `authority`, redirect back to the Schema Manager | ✅ | [10](img/browser/10-schema-manager-fe.jpg) |
| 11 | https://vocabulary-manager.authority.simplhack.runs.onstackit.cloud/v1 | JSON 500 | ✅ bare API path (L28); `/v1/vocabularies` answers 200 | [11](img/browser/11-vocabulary-manager.jpg) |
| 12 | https://secrets.common.simplhack.runs.onstackit.cloud/ | OpenBao 2.7.3 sign-in, method Token | ✅ | [12](img/browser/12-openbao.jpg) |
| 13 | https://mailpit.common.simplhack.runs.onstackit.cloud/ | browser's basic-auth dialog | ✅ (no screenshot possible) | – |
| 14 | https://redpanda.common.simplhack.runs.onstackit.cloud/ | browser's basic-auth dialog | ✅ (no screenshot possible) | – |
| 15 | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud/ | Keycloak sign-in, realm `participant` (Consumer) | ✅ since the P1 fix (was `redirect_uri=https://localhost/`) | [13](img/browser/13-consumer-catalogue-ui.jpg) |
| 16 | https://participant.be.consumer.simplhack.runs.onstackit.cloud/ | JSON 401 | ✅ API gateway | [14](img/browser/14-consumer-be.jpg) |
| 17 | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/ | "Welcome to Simpl Open" splash | ✅ | [15](img/browser/15-consumer-fe.jpg) |
| 18 | …consumer…/participant-utility | Keycloak sign-in, realm `participant` | ✅ | [16](img/browser/16-consumer-participant-utility.jpg) |
| 19 | …consumer…/users-roles | Keycloak sign-in, realm `participant` (URL checked; screenshot blocked by the password-manager pop-up) | ✅ | – |
| 20 | https://files.provider.simplhack.runs.onstackit.cloud/ | nginx 403 (no directory listing) | ✅ file server, files by path only | [17](img/browser/17-provider-files.jpg) |
| 21 | https://gitea.provider.simplhack.runs.onstackit.cloud/ | Gitea home page | ✅ | [18](img/browser/18-provider-gitea.jpg) |
| 22 | https://participant.be.provider.simplhack.runs.onstackit.cloud/ | JSON 401 | ✅ API gateway | [19](img/browser/19-provider-be.jpg) |
| 23 | https://participant.fe.provider.simplhack.runs.onstackit.cloud/ | "Welcome to Simpl Open" splash | ✅ | [20](img/browser/20-provider-fe.jpg) |
| 24 | …provider…/participant-utility | Keycloak sign-in, realm `participant` | ✅ | [21](img/browser/21-provider-participant-utility.jpg) |
| 25 | …provider…/consent-management | Keycloak sign-in, realm `participant` | ✅ | [22](img/browser/22-provider-consent-management.jpg) |
| 26 | …provider…/users-roles | Keycloak sign-in, realm `participant` | ✅ | [23](img/browser/23-provider-users-roles.jpg) |
| 27 | https://sd-ui.provider.simplhack.runs.onstackit.cloud/ | Keycloak sign-in, realm `participant` | ✅ since the P1 fix (was `redirect_uri=https://localhost/`) | [24](img/browser/24-provider-sd-ui.jpg) |
| 28 | https://catalogue-ui.provider.simplhack.runs.onstackit.cloud/ | Keycloak sign-in, realm `participant` | ✅ since the P1 fix (was `redirect_uri=https://localhost/`) | [25](img/browser/25-provider-catalogue-ui.jpg) |
| 29 | https://superset.provider.simplhack.runs.onstackit.cloud/ | Superset "Sign in with keycloak" | ✅ | [26](img/browser/26-provider-superset.jpg) |
| 30 | https://participant-oauth-client.provider.simplhack.runs.onstackit.cloud/ | Keycloak sign-in, correct redirect back to the client | ✅ | [27](img/browser/27-provider-oauth-client.jpg) |

Kafka (`kafka-bootstrap`/`kafka0.common…:443`) is TLS passthrough for Kafka clients, not a web page; the [endpoint check](../tests/reports/2026-12-05/REPORT.md#endpoints) confirms the handshake.

## Problems and explanations

| # | What | Cause | Fix / impact |
|---|---|---|---|
| **P1** ✅ fixed | `sd-ui` (SD wizard) and `catalogue-ui` (Provider and Consumer) started the Keycloak login with `redirect_uri=https://localhost/`; after signing in the browser went to localhost | The Astro front-ends take the public host from `X-Forwarded-Host` only if it matches `PUBLIC_ALLOWED_DOMAINS` (catalogue chart and sd-ui image default: `**.simpl-europe.eu`), otherwise they use their internal URL. The parent charts hard-code the UI env, so our values couldn't set it. | **Fixed 5 Dec, 17:05 UTC** with `local-lab/34-ui-allowed-domains.sh` (`PUBLIC_ALLOWED_DOMAINS=**.simplhack.runs.onstackit.cloud`; the deploy scripts call it). All three now send `redirect_uri=https://<ui host>/`, Keycloak shows the sign-in form. Argo CD shows the `*-gaia-x-edc` apps *OutOfSync* because of it. Finding L47. |
| P2 | Argo CD: `*-iaa` apps *Degraded* | HPAs (min = max = 1) report "failed to get cpu utilization": the lab removes CPU requests (`resources.requests.cpu: "0"`), and an HPA needs a request to compute utilisation | Cosmetic, nothing scales anyway. Finding L48. |
| P3 | Argo CD: parent apps *OutOfSync* | The parent apps compare their child `Application` objects, which Argo itself mutates; `common` differs only in generated secrets (gitea, superset, redis, redpanda), `common-openbao` in the webhook's CA bundle; in the orchestration platform the `dagster-webserver` Deployment differs from Git (not investigated further, both pods ready) | Expected; no action. |
| P4 | `tier1-gateway` (33×), `users-roles-be`, `security-attributes-provider-be`, `consent-management-be`: `NoClassDefFoundError: javax/xml/bind/annotation/XmlRootElement` in `io.swagger…ModelResolver` | Generating the OpenAPI document (`/v3/api-docs`) needs JAXB, which isn't on the classpath of these images. Triggered when the API specs were fetched for Bruno (15:48–15:51 UTC). | API calls are unaffected; the live OpenAPI/Swagger of these services is broken (that's why the specs came from the repos). Finding L49. |
| P5 | ~260 `Failed to export spans/metrics` per hour in every Java service | OpenTelemetry agent exports to `collector.common.<domain>`, which doesn't exist because monitoring is disabled | Noise and some CPU; set `OTEL_SDK_DISABLED=true` (or `OTEL_TRACES_EXPORTER/METRICS_EXPORTER=none`) when monitoring is off. Finding L50. |
| P6 | Authority `authentication-provider-be`: ~116 `Credential not found` per hour on `/credentials/active` | The Authority polls its own tier-2 credential, which an Authority doesn't install through onboarding | Noise; tier-2 between all agents works (Bruno 04-Trust green). |
| – | Data-exchange errors (`sd-creation-wizard-api`, `xsfc-service` "Domain validation error … slaAgreements", `edc-connector-adapter`, `contract-consumption-be`, `xfsc-advsearch-be`) | The Bruno data-exchange runs (publication blocked, follow-up steps without an offering) | Known, being fixed in a separate session (S9). |
| – | Restarts: `xsfc-service` 7, `users-roles-be` 2–4, `authentication-provider-be` 2–3 | Start order during the deployment (Keycloak/Schema Manager not up yet, 15:25–15:31 UTC) | Stable since; finding L43. |
| – | Dagster "code location unreachable", Superset `relation "logs" does not exist` | Only before 15:45 / 15:30 UTC: before the Gitea token was stored and before Superset's DB init finished | Resolved. |
| – | Argo CD: one failed `admin` login at 16:14:24, successful at 16:14:44 | Your own login | – |

## Logging in

Each portal page needs a Keycloak role; a user without it sees **Role Restricted Access** (that is not an error). The password for all demo users: [ACCESS.md → Get a password from the CLI](ACCESS.md#get-a-password-from-the-cli).

| Portal function | URL | Role | Demo user |
|---|---|---|---|
| Onboarding requests (review, approve) | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider/onboarding-requests | `NOTARY` | `m.t` |
| Participants | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider/participants | `IATTR_M` | `m.m` |
| Onboarding templates | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider/onboarding-templates | `T2IAA_M` | `e.j` |
| Federation | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider/federation | `FED_M` | `f.a` |
| Echo / Ping of an agent | `https://<agent fe>/participant-utility` | any signed-in user | `m.t` (Authority), `a.w` (Provider, Consumer) |
| Schema Manager | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud | `GA_SCHEMA_ADMIN` / `GA_SCHEMA_VIEWER` | `ga.manager`, `s.m`, `s.v` |
| SD wizard | https://sd-ui.provider.simplhack.runs.onstackit.cloud | `SD_PUBLISHER` | `provider.user`, `j.r` |
| Catalogue search | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud | `SD_CONSUMER` | `m.b` |

The opening page `/identity-provider` jumps to *Participants*, so `m.t` lands on *Role Restricted Access* there; open `/identity-provider/onboarding-requests` instead. The role per page comes from the portal's route guards (`identity-provider` 4.1 front-end).

### Portal pages, signed in as `m.t` (Authority, 5 Dec, 17:25 UTC)

| Page | What you see | Expected? | Screenshot |
|---|---|---|---|
| …/identity-provider/onboarding-requests | Request list: Local Data Provider and Local Consumer, both **APPROVED** | ✅ | [p01](img/browser/p01-authority-onboarding-requests.jpg) |
| …/participant-utility | Participant utilities: *Echo*, *Ping* | ✅ | [p02](img/browser/p02-authority-participant-utility.jpg) |
| …/participant-utility/echo | User `m.t`, connection **CONNECTED**, mTLS **SECURED**, organisation Authority | ✅ | [p03](img/browser/p03-authority-echo.jpg) |
| …/users-roles, …/sap, …/identity-provider (participants) | *Role Restricted Access* | ✅ for `m.t` (needs another role, table above) | [p04](img/browser/p04-authority-role-restricted.jpg) |

Provider and Consumer portal pages (as `a.w`): still to capture, after signing in there.
