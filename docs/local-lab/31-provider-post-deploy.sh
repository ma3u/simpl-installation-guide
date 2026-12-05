#!/usr/bin/env bash
# Data Provider post-deploy step from the Provider README ("Secret for orchestration-platform"),
# automated: create a Gitea API token for the Gitea admin, store it as GITEA_ADMIN_TOKEN in OpenBao
# and restart Dagster's code location, which crash-loops until the key exists
# ("failed to inject secrets from vault: key 'GITEA_ADMIN_TOKEN' not found").
# Can only run after the Provider is deployed (Gitea must be up), which is why the README's
# "Preliminary Tasks" order is circular (review finding D68).
#   KCTX=<context> DOMAIN=<domainSuffix> ./31-provider-post-deploy.sh
set -euo pipefail
cd "$(dirname "$0")"
DOMAIN=${DOMAIN:-simpl.test}
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
b() { k -n common exec -i openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@"; }
S=simpl/provider-orchestration-platform
if [ -n "$(b kv get -field=GITEA_ADMIN_TOKEN "$S" 2>/dev/null)" ]; then echo "GITEA_ADMIN_TOKEN already set"; exit 0; fi
U=$(b kv get -field=GITEA_ADMIN_USERNAME "$S"); P=$(b kv get -field=GITEA_ADMIN_PASSWORD "$S")
G="https://gitea.provider.$DOMAIN"
k -n provider rollout status deploy/orchestration-platform-gitea --timeout=15m >/dev/null
TOKEN=$(curl -sS --fail-with-body -X POST "$G/api/v1/users/$U/tokens" -u "$U:$P" -H 'Content-Type: application/json' \
  -d "{\"name\":\"dagster-$(date +%Y%m%d%H%M%S)\",\"scopes\":[\"write:repository\",\"write:user\",\"write:organization\",\"write:admin\"]}" | jq -r .sha1)
[ -n "$TOKEN" ] && [ "$TOKEN" != null ] || { echo "no token from $G" >&2; exit 1; }
b kv patch "$S" GITEA_ADMIN_TOKEN="$TOKEN" >/dev/null
k -n provider rollout restart deploy/dagster-application-template-code-location >/dev/null
echo "GITEA_ADMIN_TOKEN stored in $S; dagster code location restarted"
