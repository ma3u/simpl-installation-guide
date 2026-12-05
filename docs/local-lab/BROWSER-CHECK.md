# Browser check of every local endpoint (5 Dec 2026, 17:20 UTC)

Every public URL of the local lab (kind on OrbStack, private domain `simpl.test`, lab CA trusted in the macOS keychain) opened in Chrome, with a screenshot. It is the same list and numbering as the [STACKIT browser check](../stackit/BROWSER-CHECK.md), so the two can be compared side by side. Automated checks: [test report](../tests/reports/2026-12-05/REPORT.md).

![Local screenshots without the Keycloak sign-in pages](img/browser-contact-sheet.jpg)

The overview leaves out the 9 URLs that only redirect to the Keycloak sign-in (4, 6–8, 16, 21–23, 28); their single screenshots are linked in the table below.

## Result

| | |
|---|---|
| **Endpoints** | 28 browser URLs opened, all with a valid certificate from the lab CA. **19 behave as on STACKIT**; 9 answer **503** because the data services are **paused on purpose** (`22-pause-data-services.sh`: all four agents don't fit in 26 GiB, finding L34). |
| **Difference to STACKIT** | Only the paused data services (schema manager and vocabulary manager front ends, catalogue UIs, SD wizard, Gitea, file server, Superset, OAuth client). Their STACKIT screenshots show what they look like when running. |
| **Logins** | Five demo users, one per portal: `e.j` (participant utilities, *Echo*), `m.t` (NOTARY: onboarding requests, both **APPROVED**), `m.m` (IATTR_M: SAP identity attributes), `a.w` (Provider, ONBOARDER_M: *Echo* CONNECTED, mTLS SECURED) and `t.w` (Provider users & roles: identity attributes). Each portal checks its own role, so other users get *Role Restricted Access* there ([logged in](#logged-in)). Logged-in checks (onboarding, echo, tier-2 ping) are also automated in the Bruno collection, folders 01–05, 64/64 green. |

## Every URL

Page only (the URL is in the second column). The 1Password field button on the Keycloak sign-in pages is from the browser, not from Simpl.

| # | URL | You see | Expected? | Screenshot |
|---|---|---|---|---|
| 1 | https://argocd.simpl.test/ | Argo CD sign-in | ✅ | [01](img/browser/01-argocd.jpg) |
| 2 | https://authority.be.authority.simpl.test/ | JSON 401 "The user is not authenticated" | ✅ API gateway | [02](img/browser/02-authority-be.jpg) |
| 3 | https://authority.fe.authority.simpl.test/ | "Welcome to Simpl Open" splash | ✅ | [03](img/browser/03-authority-fe.jpg) |
| 4 | …/identity-provider | Keycloak sign-in, realm `authority` | ✅ | [04](img/browser/04-authority-identity-provider.jpg) |
| 5 | …/onboarding | "Welcome to Simpl" + *Access the onboarding portal* | ✅ public page | [05](img/browser/05-authority-onboarding.jpg) |
| 6 | …/participant-utility | Keycloak sign-in, realm `authority` | ✅ | [06](img/browser/06-authority-participant-utility.jpg) |
| 7 | …/sap | Keycloak sign-in, realm `authority` | ✅ | [07](img/browser/07-authority-sap.jpg) |
| 8 | …/users-roles | Keycloak sign-in, realm `authority` | ✅ | [08](img/browser/08-authority-users-roles.jpg) |
| 9 | https://quality-scoring-service.authority.simpl.test/v1 | nginx 404 | ✅ bare API path (L28) | [09](img/browser/09-quality-scoring.jpg) |
| 10 | https://schema-manager-fe.authority.simpl.test/ | nginx 503 | ⏸ paused | [10](img/browser/10-schema-manager-fe.jpg) |
| 11 | https://vocabulary-manager.authority.simpl.test/v1 | nginx 503 | ⏸ paused | [11](img/browser/11-vocabulary-manager.jpg) |
| 12 | https://secrets.common.simpl.test/ | OpenBao 2.7.3 sign-in, method Token | ✅ | [12](img/browser/12-openbao.jpg) |
| – | https://mailpit.common.simpl.test/ · https://redpanda.common.simpl.test/ | browser's basic-auth dialog (HTTP 401) | ✅ (no page to capture) | – |
| 13 | https://catalogue-ui.consumer.simpl.test/ | nginx 503 | ⏸ paused | [13](img/browser/13-consumer-catalogue-ui.jpg) |
| 14 | https://participant.be.consumer.simpl.test/ | JSON 401 | ✅ API gateway | [14](img/browser/14-consumer-be.jpg) |
| 15 | https://participant.fe.consumer.simpl.test/ | "Welcome to Simpl Open" splash | ✅ | [15](img/browser/15-consumer-fe.jpg) |
| 16 | …consumer…/participant-utility | Keycloak sign-in, realm `participant` | ✅ | [16](img/browser/16-consumer-participant-utility.jpg) |
| 17 | https://files.provider.simpl.test/ | nginx 503 | ⏸ paused | [17](img/browser/17-provider-files.jpg) |
| 18 | https://gitea.provider.simpl.test/ | nginx 503 | ⏸ paused | [18](img/browser/18-provider-gitea.jpg) |
| 19 | https://participant.be.provider.simpl.test/ | JSON 401 | ✅ API gateway | [19](img/browser/19-provider-be.jpg) |
| 20 | https://participant.fe.provider.simpl.test/ | "Welcome to Simpl Open" splash | ✅ | [20](img/browser/20-provider-fe.jpg) |
| 21 | …provider…/participant-utility | Keycloak sign-in, realm `participant` | ✅ | [21](img/browser/21-provider-participant-utility.jpg) |
| 22 | …provider…/consent-management | Keycloak sign-in, realm `participant` | ✅ | [22](img/browser/22-provider-consent-management.jpg) |
| 23 | …provider…/users-roles | Keycloak sign-in, realm `participant` | ✅ | [23](img/browser/23-provider-users-roles.jpg) |
| 24 | https://sd-ui.provider.simpl.test/ | nginx 503 | ⏸ paused | [24](img/browser/24-provider-sd-ui.jpg) |
| 25 | https://catalogue-ui.provider.simpl.test/ | nginx 503 | ⏸ paused | [25](img/browser/25-provider-catalogue-ui.jpg) |
| 26 | https://superset.provider.simpl.test/ | nginx 503 | ⏸ paused | [26](img/browser/26-provider-superset.jpg) |
| 27 | https://participant-oauth-client.provider.simpl.test/ | nginx 503 | ⏸ paused | [27](img/browser/27-provider-oauth-client.jpg) |
| 28 | …consumer…/users-roles | Keycloak sign-in, realm `participant` | ✅ | [28](img/browser/28-consumer-users-roles.jpg) |

Kafka (`kafka-bootstrap`/`kafka0.common.simpl.test:443`) is TLS passthrough for Kafka clients, not a web page; the [endpoint check](../tests/reports/2026-12-05/REPORT.md#endpoints) confirms the handshake.

## Logged in

| User | URL | You see | Screenshot |
|---|---|---|---|
| `e.j` | …authority…/identity-provider | *Role Restricted Access* (needs NOTARY, e.g. `m.t`) | [p01](img/browser-logged-in/p01-authority-ej-identity-provider-role-restricted.jpg) |
| `e.j` | …authority…/participant-utility | Participant utilities: *Echo*, *Ping* | [p02](img/browser-logged-in/p02-authority-ej-participant-utilities.jpg) |
| `e.j` | …authority…/participant-utility/echo | User `e.j`, **CONNECTED**, mTLS **SECURED**, organisation Authority | [p03](img/browser-logged-in/p03-authority-ej-echo-connected.jpg) |
| `m.t` | …authority…/identity-provider/onboarding-requests | Request list: Local Data Provider and Local Consumer, both **APPROVED** (`/identity-provider` itself opens *Participants*, which NOTARY may not see) | [p05](img/browser-logged-in/p05-authority-mt-onboarding-requests-approved.jpg) |
| `m.m` | …authority…/sap | SAP *Attributes list*: the 9 identity attributes (built in, assignable to roles, in use) | [p04](img/browser-logged-in/p04-authority-mm-sap-identity-attributes.jpg) |
| `a.w` | …provider…/participant-utility/echo | User `a.w`, **CONNECTED**, mTLS **SECURED**, organisation Local Data Provider, attributes Data Provider, Data Provider Publisher, Catalogue Searcher | [p06](img/browser-logged-in/p06-provider-aw-echo-connected.jpg) |
| `t.w` | …provider…/users-roles | Users & roles *Attributes list* of the Provider, with *Synchronise Identity Attributes* | [p07](img/browser-logged-in/p07-provider-tw-users-roles-attributes.jpg) |

The same pages as on STACKIT: [STACKIT browser check](../stackit/BROWSER-CHECK.md).

If a portal stays on the SIMPL spinner or Keycloak times out: the node is out of memory, usually because the data services run again. Check with `./22-pause-data-services.sh status` and pause them (`pause`); the authentication provider then needs a restart once OpenBao answers again (5 Dec, 18:05 UTC: API server down twice, node at 24.5 of 26 GiB, load 145).

## How the screenshots were taken

Chrome (with the lab CA in the keychain), each URL opened in turn, 2–4 s for the Keycloak redirect, focus taken off the sign-in field so the password manager's inline menu doesn't cover the page. Signed in with the lab's shared test password from `.demo-user-password` (pasted from the clipboard, which was cleared afterwards), one realm logout between users. Headless Chrome and embedded browsers are no substitute here: the Simpl front ends wait on keycloak-js's third-party-cookie check iframe and stay on the SIMPL spinner.

To see the paused services locally: `./22-pause-data-services.sh resume` (they don't fit next to everything else in 26 GiB, L34; pause again afterwards).
