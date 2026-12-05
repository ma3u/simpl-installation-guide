#!/usr/bin/env bash
# Make OpenBao's <agent>-postgres-passwords match the passwords the Zalando operator
# actually enforces in Postgres (its *.pg-cluster.credentials secrets in "common").
# Needed after Common's openbao-config job re-runs (e.g. after re-syncing Common): it
# writes NEW random DB passwords to OpenBao, while Postgres keeps the operator's ones,
# so every service fails with "password authentication failed" on its next restart.
# Usage: ./16-sync-pg-passwords.sh [--apply]     (without --apply: report only)
set -uo pipefail
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
b() { k -n common exec -i openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@"; }
for agent in authority provider consumer; do
  data=$(b kv get -format=json simpl/$agent-postgres-passwords 2>/dev/null | jq -c '.data.data') || continue
  [ -z "$data" ] || [ "$data" = null ] && continue
  patch=(); diff=0; same=0
  for key in $(echo "$data" | jq -r 'keys[]'); do
    sec="$key.pg-cluster.credentials.postgresql.acid.zalan.do"
    pg=$(k -n common get secret "$sec" -o jsonpath='{.data.password}' 2>/dev/null | base64 -d) || continue
    [ -z "$pg" ] && continue
    ob=$(echo "$data" | jq -r --arg k "$key" '.[$k]')
    if [ "$pg" = "$ob" ]; then same=$((same+1)); else diff=$((diff+1)); patch+=("$key=$pg"); echo "  $agent: $key differs"; fi
  done
  echo "$agent: $same match, $diff differ"
  if [ "${1:-}" = "--apply" ] && [ $diff -gt 0 ]; then
    b kv patch simpl/$agent-postgres-passwords "${patch[@]}" >/dev/null && echo "$agent: OpenBao updated"
  fi
done
