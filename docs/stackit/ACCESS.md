# Simpl-Open on STACKIT: endpoints and logins

> **Running again since 9 Dec 2026** (rebuilt 09:21–10:14 UTC, SKE 1.35.10, Flatcar 4757.2.3). Test report of the rebuild: [tests/reports/2026-12-09-stackit/REPORT.md](../tests/reports/2026-12-09-stackit/REPORT.md): Bruno 166/166 requests, 335/335 tests, official IAA smoke 50/50, 31/31 endpoints with valid certificates.
>
> Load balancer IPs of this build: ingress `192.214.189.216`; tier-2 gateways Authority `188.34.93.14`, Provider `188.34.105.189`, Consumer `188.34.96.19`. The local credential files are new: `STACKIT-CREDENTIALS.md`, `stackit/.demo-user-password`, `stackit/.s3-credentials.json` (all mode 600, never in git) and the kubeconfig `~/.kube/stackit-simplhack.yaml` (expires after 12 h).

Cluster `simplhack` (SKE, project ZScaler, EU01), domain `simplhack.runs.onstackit.cloud`. All certificates are publicly trusted (Let's Encrypt), so every endpoint opens in any browser without warnings.

**Passwords are not in this file.** They were in `STACKIT-CREDENTIALS.md` next to it (mode 600, never in git; deleted with the teardown on 5 Dec 2026; regenerate after a rebuild with `KCTX=stackit-simplhack DOMAIN=simplhack.runs.onstackit.cloud PWFILE=… OUT=… ../local-lab/show-credentials.sh`). All demo users of the three Keycloaks share one generated test password.

kubectl: `export KUBECONFIG=$HOME/.kube/config:$HOME/.kube/stackit-simplhack.yaml` and `--context stackit-simplhack` (the kubeconfig expires after 12 h: `stackit ske kubeconfig create simplhack --expiration 12h --filepath ~/.kube/stackit-simplhack.yaml`).

## Get a password from the CLI

Each command copies the value to the clipboard (`pbcopy`) without showing it; paste it into the login form. Run them from the repository root after `export KUBECONFIG=$HOME/.kube/stackit-simplhack.yaml`.

| Password for | Command |
|---|---|
| All demo users (`m.t`, `e.j`, `a.w`, `t.w`, `provider.user`, `m.b`, `ga.manager`, applicants, …) | `pbcopy < stackit/.demo-user-password` |
| Argo CD `admin` | `kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' \| base64 -d \| pbcopy` |
| OpenBao root token (UI method *Token*) | `kubectl -n common get secret secrets-root-token -o jsonpath='{.data.token}' \| base64 -d \| pbcopy` |
| Mailpit `admin` | `kubectl -n common get secret mailpit-secrets -o jsonpath='{.data.ui}' \| base64 -d \| pbcopy` |
| Redpanda Console `admin` | `kubectl -n common get secret redpanda-secret -o jsonpath='{.data.password}' \| base64 -d \| pbcopy` |
| Keycloak `admin` (master realm) of `authority`, `provider` or `consumer` | `ROOT=$(kubectl -n common get secret secrets-root-token -o jsonpath='{.data.token}' \| base64 -d); kubectl -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao kv get -field=admin simpl/authority-keycloak \| pbcopy` (replace `authority` with `provider` or `consumer`) |
| PostgreSQL superuser `postgres` | `kubectl -n common get secret postgres.pg-cluster.credentials.postgresql.acid.zalan.do -o jsonpath='{.data.password}' \| base64 -d \| pbcopy` |
| Everything at once (writes `STACKIT-CREDENTIALS.md`, mode 600) | `cd local-lab && KCTX=stackit-simplhack DOMAIN=simplhack.runs.onstackit.cloud PWFILE=../stackit/.demo-user-password OUT=../stackit/STACKIT-CREDENTIALS.md ./show-credentials.sh` |

Which user opens which function is decided by the Keycloak role: a user without it sees *Role Restricted Access* (see [Logging in](BROWSER-CHECK.md#logging-in)).

## Where to start

| I want to | Open | Log in as |
|---|---|---|
| See all apps | https://argocd.simplhack.runs.onstackit.cloud | `admin` |
| Onboard a new participant (as applicant) | https://authority.fe.authority.simplhack.runs.onstackit.cloud/onboarding | Register, or `applicant.provider@simplhack.runs.onstackit.cloud` |
| Review / approve onboarding requests | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider | `m.t` (NOTARY), `e.j` (T2IAA_M: templates) |
| Identity attributes | https://authority.fe.authority.simplhack.runs.onstackit.cloud/sap | `m.m` (IATTR_M) |
| Echo page / credentials of the Provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/participant-utility | `a.w` (ONBOARDER_M) |
| Echo page of the Consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/participant-utility | `a.w` |
| Publish a data offering (SD wizard) | https://sd-ui.provider.simplhack.runs.onstackit.cloud | `provider.user`, `j.r` (SD_PUBLISHER) |
| Search the catalogue | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud | `m.b` (SD_CONSUMER, CATALOG_R) |
| Schema Manager | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud | `ga.manager`, `s.m` (admin), `s.v` (viewer) |
| Secrets | https://secrets.common.simplhack.runs.onstackit.cloud | OpenBao root token |
| Test mails | https://mailpit.common.simplhack.runs.onstackit.cloud | Mailpit basic auth |
| Kafka UI | https://redpanda.common.simplhack.runs.onstackit.cloud | `admin` |
| Gitea | https://gitea.provider.simplhack.runs.onstackit.cloud | Gitea admin |
| Keycloak admin (per agent) | `https://authority.be.authority.simplhack.runs.onstackit.cloud/auth/admin/`, `https://participant.be.provider…/auth/admin/`, `https://participant.be.consumer…/auth/admin/` | `admin` |

## All public endpoints (checked from outside)

Screenshot of each endpoint and what to expect: [BROWSER-CHECK.md](BROWSER-CHECK.md). `sd-ui` and both `catalogue-ui` sent the login back to `https://localhost/` (finding L47); fixed by `local-lab/34-ui-allowed-domains.sh` (run again after an Argo CD Sync of the `*-gaia-x-edc` apps).

| Namespace | Endpoint | Login | Check (5 Dec 2026) |
|---|---|---|---|
| argocd | https://argocd.simplhack.runs.onstackit.cloud/ | `admin`, password in STACKIT-CREDENTIALS.md | 200, cert-ok |
| authority | https://authority.be.authority.simplhack.runs.onstackit.cloud/ | API (Keycloak token); Keycloak admin at `/auth/admin/` | 401, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/ | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/identity-provider | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/onboarding | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/participant-utility | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/sap | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.fe.authority.simplhack.runs.onstackit.cloud/users-roles | Authority demo users (`e.j`, `m.t`, `m.m`, `m.f`, …), realm `authority`; onboarding portal: applicants, realm `onboarding` | 200, cert-ok |
| authority | https://authority.be.authority.simplhack.runs.onstackit.cloud/qss/ | API via the tier-1 gateway (token of realm `authority`); the public Ingress `quality-scoring-service.authority…` was removed (finding S10, `05-lockdown-quality-scoring.sh`) | 401 without token |
| authority | https://schema-manager-fe.authority.simplhack.runs.onstackit.cloud/ | `ga.manager`, `s.m` (admin), `s.v` (viewer) | 200, cert-ok |
| authority | https://vocabulary-manager.authority.simplhack.runs.onstackit.cloud/v1 | API (token) | 500, cert-ok |
| common | `kafka-bootstrap.common.simplhack.runs.onstackit.cloud:443` | Kafka TLS passthrough (client certificates) | TLS passthrough ok |
| common | `kafka0.common.simplhack.runs.onstackit.cloud:443` | Kafka TLS passthrough (client certificates) | TLS passthrough ok |
| common | https://mailpit.common.simplhack.runs.onstackit.cloud/ | basic auth (STACKIT-CREDENTIALS.md) | 401, cert-ok |
| common | https://redpanda.common.simplhack.runs.onstackit.cloud/ | basic auth `admin` | 401, cert-ok |
| common | https://secrets.common.simplhack.runs.onstackit.cloud/ | OpenBao root token (STACKIT-CREDENTIALS.md) | 307, cert-ok |
| consumer | https://catalogue-ui.consumer.simplhack.runs.onstackit.cloud/ | participant demo users (`m.b`, `j.r`) | 302, cert-ok |
| consumer | https://participant.be.consumer.simplhack.runs.onstackit.cloud/ | API (Keycloak token); Keycloak admin at `/auth/admin/` | 401, cert-ok |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/ | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/participant-utility | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| consumer | https://participant.fe.consumer.simplhack.runs.onstackit.cloud/users-roles | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| provider | https://catalogue-ui.provider.simplhack.runs.onstackit.cloud/ | participant demo users (`m.b`, `j.r`) | 302, cert-ok |
| provider | https://files.provider.simplhack.runs.onstackit.cloud/ | API (token) | 403, cert-ok |
| provider | https://gitea.provider.simplhack.runs.onstackit.cloud/ | Gitea admin (OpenBao `simpl/provider-orchestration-platform`) | 200, cert-ok |
| provider | https://participant-oauth-client.provider.simplhack.runs.onstackit.cloud/ | OAuth client (redirect) | 302, cert-ok |
| provider | https://participant.be.provider.simplhack.runs.onstackit.cloud/ | API (Keycloak token); Keycloak admin at `/auth/admin/` | 401, cert-ok |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/ | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/consent-management | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/participant-utility | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| provider | https://participant.fe.provider.simplhack.runs.onstackit.cloud/users-roles | participant demo users (`a.w`, `t.w`, `m.b`, `provider.user`, …), realm `participant` | 200, cert-ok |
| provider | https://sd-ui.provider.simplhack.runs.onstackit.cloud/ | `provider.user` / `j.r` | 302, cert-ok |
| provider | https://superset.provider.simplhack.runs.onstackit.cloud/ | Keycloak SSO of the Provider | 302, cert-ok |

## Tier-2 gateways (mutual TLS, participants only)

| Agent | Host | IP |
|---|---|---|
| Governance Authority | `tls.authority.authority.simplhack.runs.onstackit.cloud` | 188.34.112.51 |
| Data Provider | `tls.participant.provider.simplhack.runs.onstackit.cloud` | 188.34.114.192 |
| Consumer | `tls.participant.consumer.simplhack.runs.onstackit.cloud` | 188.34.112.8 |

401 / 302 / 403 on the root path = the service asks for a login, as expected. `vocabulary-manager` (500) answers that way on its bare path (finding L28).
