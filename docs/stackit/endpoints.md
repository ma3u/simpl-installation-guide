> **Torn down on 5 Dec 2026**: these endpoints no longer answer, and `STACKIT-CREDENTIALS.md` was deleted with the teardown on 5 Dec 2026. See [ACCESS.md](ACCESS.md).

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
