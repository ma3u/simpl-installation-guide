#!/usr/bin/env bash
# Writes LOCAL-CREDENTIALS.md (mode 600) with the logins of the LOCAL Simpl-Open lab,
# read live from the kind cluster and OpenBao. Re-run any time; values change when
# you reinstall. Test environment only.
set -uo pipefail
cd "$(dirname "$0")"
DOMAIN=${DOMAIN:-simpl.test}
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
sec() { k -n "$1" get secret "$2" -o jsonpath="{.data.$3}" 2>/dev/null | base64 -d 2>/dev/null; }
ROOT=$(sec common secrets-root-token token)
bao() { k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@" 2>/dev/null; }
kv() { bao kv get -field="$2" "simpl/$1"; }
MAILPIT=$(sec common mailpit-secrets ui)
DEMO=$(cat "${PWFILE:-.demo-user-password}" 2>/dev/null)
EJBCA=$(k -n authority logs deploy/ejbca-community-helm 2>/dev/null | grep -m1 -oE 'Password: [^ *]+' | cut -d' ' -f2)
OUT=${OUT:-LOCAL-CREDENTIALS.md}
umask 077
cat > "$OUT" <<EOF
# Simpl-Open on $DOMAIN: logins (generated $(date '+%Y-%m-%d %H:%M'))

Test environment only. Regenerate with \`./show-credentials.sh\`.

| Endpoint | URL | User | Password / token |
|---|---|---|---|
| Argo CD | https://argocd.$DOMAIN | admin | \`$(sec argocd argocd-initial-admin-secret password)\` |
| OpenBao UI (method: Token) | https://secrets.common.$DOMAIN | – | \`$ROOT\` |
| Mailpit (test mailbox) | https://mailpit.common.$DOMAIN | ${MAILPIT%%:*} | \`${MAILPIT#*:}\` |
| Redpanda Console (Kafka UI) | https://redpanda.common.$DOMAIN | admin | \`$(sec common redpanda-secret password)\` |
| Keycloak admin console (Governance Authority) | https://authority.be.authority.$DOMAIN/auth/admin/ | admin | \`$(kv authority-keycloak admin)\` |
| EJBCA SuperAdmin enrolment (one-time, from pod log) | https://authority.be.authority.$DOMAIN (EJBCA via port-forward, see guide) | superadmin | \`${EJBCA:-not printed yet – EJBCA still initialising}\` |
| PostgreSQL superuser (port-forward \`svc/pg-cluster\` 5432 in \`common\`) | localhost:5432 | $(sec common postgres.pg-cluster.credentials.postgresql.acid.zalan.do username) | \`$(sec common postgres.pg-cluster.credentials.postgresql.acid.zalan.do password)\` |
| S3 | ${S3_ENDPOINT:-http://s3.s3.svc.cluster.local:8333} | ${S3_ACCESS_KEY:-simpladmin} | \`${S3_SECRET_KEY:-simpl-local-s3-secret}\` |

## Governance Authority demo users (Keycloak realm \`authority\`)

Front-ends: https://authority.fe.authority.$DOMAIN/onboarding · /identity-provider · /users-roles · /sap · /participant-utility

All 15 demo users below share one generated **test password: \`${DEMO:-not set – see guide}\`** (set via Keycloak's admin CLI on $(date '+%d %b'); the realm itself ships only undocumented argon2 hashes). Log in at the front-ends above with e.g. \`e.j\` / that password.

| User | Role(s) | Used for |
|---|---|---|
| e.j | T2IAA_M | Tier-2 manager: onboarding procedure templates |
| m.t | NOTARY | Review / approve onboarding requests |
| m.m | IATTR_M | Identity attributes |
| m.f | T1UAR_M | Tier-1 users & roles |
| f.a | FED_M | Federation management |
| ga.manager, s.m | GA_SCHEMA_ADMIN | Schema Manager |
| s.v | GA_SCHEMA_VIEWER | Schema Manager (read) |
| v.a / v.v | GA_VOCABULARY_ADMIN / VIEWER | Vocabulary Manager |
| k.a, k.b, k.s | KIBANA_* | Kibana (monitoring is disabled locally) |
| d.c, s.d | SIMPL_USER | Plain users |

All other component credentials (Keycloak per agent, databases, Kafka users) live in OpenBao under the \`simpl/\` engine.
EOF
chmod 600 "$OUT"
echo "wrote $(pwd)/$OUT (mode 600)"
