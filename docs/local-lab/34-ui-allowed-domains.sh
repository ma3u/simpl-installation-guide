#!/usr/bin/env bash
# Fixes the login redirect of the SD wizard (sd-ui) and the catalogue UI (catalogue-ui), finding L47.
#
# Both Astro front-ends build the Keycloak redirect_uri from X-Forwarded-Host only if that host matches
# PUBLIC_ALLOWED_DOMAINS. The catalogue-ui chart sets it to "**.simpl-europe.eu" and the sd-ui image defaults to
# the same; on any other domain the UI falls back to its internal URL and sends the browser to
# https://localhost/ after the login. The value can't be set through Git: the parent charts
# (provider-cc-chart / consumer-cc-chart) hard-code the UI env and the value files live upstream. So this sets it
# on the Deployments. Argo CD keeps it (automated sync without selfHeal) until a chart upgrade re-renders them:
# run this script again after an upgrade.
#
#   KCTX=<context> ./34-ui-allowed-domains.sh provider consumer
# The domain is taken from the UI's Ingress (catalogue-ui.<namespace>.<domain>). Waits up to 30 min per UI
# for the Deployment to appear (the deploy scripts call it right after creating the agent).
set -euo pipefail
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
[ $# -gt 0 ] || set -- provider consumer
for ns in "$@"; do
  for d in sd-ui catalogue-ui; do
    [ "$d" = sd-ui ] && [ "$ns" != provider ] && continue
    for _ in $(seq 120); do k -n "$ns" get deploy "$d" >/dev/null 2>&1 && k -n "$ns" get ingress "$d" >/dev/null 2>&1 && break; sleep 15; done
    host=$(k -n "$ns" get ingress "$d" -o jsonpath='{.spec.rules[0].host}' 2>/dev/null) || { echo "$ns/$d: not found, skipped" >&2; continue; }
    want="**.${host#*.*.}"
    have=$(k -n "$ns" get deploy "$d" -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="PUBLIC_ALLOWED_DOMAINS")].value}')
    if [ "$have" = "$want" ]; then echo "$ns/$d: PUBLIC_ALLOWED_DOMAINS already $want"; continue; fi
    k -n "$ns" set env "deploy/$d" "PUBLIC_ALLOWED_DOMAINS=$want" >/dev/null
    echo "$ns/$d: PUBLIC_ALLOWED_DOMAINS $have -> $want"
  done
done
