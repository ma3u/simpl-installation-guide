#!/usr/bin/env bash
# Locks down the Authority's quality scoring service (finding S10).
#
# The authority-gaia-x-edc chart (1.2.8) gives quality-scoring-service its own public Ingress
# (quality-scoring-service.authority.<domain>/v1) with no authentication: anyone on the internet can call
# POST /qualityscoring/validate. The same service is already routed through the Authority's tier-1 gateway
# (route id quality-scoring-service, path /qss/**), which checks the Keycloak token of realm `authority`.
# Nothing in the dataspace uses the public host (the gateway calls the ClusterIP service), so this script:
#   1. sets ingress.enabled=false in the generated Argo CD Application (a manual Sync of
#      authority-authority-gaia-x-edc then no longer renders the Ingress; the chart offers no switch for it),
#   2. deletes the Ingress and its certificate (Argo CD runs without prune/selfHeal, so it stays deleted).
# Idempotent. Run again after a Sync of the `authority` app (it regenerates the child Application).
# Access afterwards: https://authority.be.authority.<domain>/qss/... with an Authority token.
set -euo pipefail
cd "$(dirname "$0")"; . ./env.sh
k() { kubectl --context "$KCTX" "$@"; }
APP=authority-authority-gaia-x-edc NS=authority ING=quality-scoring-service-ingress

i=$(k -n argocd get application "$APP" -o json |
  jq '[.spec.sources[] | .chart] | index("quality-scoring-service-charts")')
if [ "$i" = null ]; then
  echo "no quality-scoring-service source in $APP: nothing to patch"
else
  vals=$(k -n argocd get application "$APP" -o json | jq -r ".spec.sources[$i].helm.values")
  if grep -q '^  enabled: false' <<<"$vals"; then
    echo "$APP: ingress already disabled in the values"
  else
    new=$(awk '{ print } /^ingress:$/ { print "  enabled: false" }' <<<"$vals")
    k -n argocd patch application "$APP" --type json \
      -p "$(jq -n --arg v "$new" --argjson i "$i" '[{op: "replace", path: "/spec/sources/\($i)/helm/values", value: $v}]')" >/dev/null
    echo "$APP: ingress.enabled=false set for quality-scoring-service"
  fi
fi

k -n "$NS" delete ingress "$ING" --ignore-not-found
k -n "$NS" delete certificate quality-scoring-service-tls --ignore-not-found 2>/dev/null || true
k -n "$NS" delete secret quality-scoring-service-tls --ignore-not-found
echo "quality scoring: public Ingress removed; use https://authority.be.authority.$DOMAIN/qss/ with an Authority token"
