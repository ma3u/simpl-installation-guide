#!/usr/bin/env bash
# LAB (one laptop node): with all four agents running, the node needs more memory than a
# 32 GiB Mac can give the VM, and the kernel OOM killer starts killing JVMs and Postgres
# backends (which then takes down every service using Postgres). Onboarding only needs the
# IAA components, so this script pauses the data-exchange workloads (Argo CD apps
# *-contract-billing, *-data1, *-gaia-x-edc, *-orchestration-platform and the Authority's schema/vocabulary/catalogue
# services) and brings them back later.
#
#   ./22-pause-data-services.sh pause    # scale to 0, remember the replica count
#   ./22-pause-data-services.sh resume   # scale back to the remembered replica count
#   ./22-pause-data-services.sh status
#
# Argo CD's automated sync has no selfHeal here, so it doesn't undo the scaling; a manual
# sync of those apps also brings them back.
set -euo pipefail
ACTION=${1:-status}
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
ANN=simpl-lab/paused-replicas

# Argo CD app names (instance label) whose workloads are paused.
APPS='-(contract-billing|data1|gaia-x-edc|orchestration-platform)$'
# Authority workloads outside IAA (catalogue, schema and vocabulary management).
AUTHORITY='^(adapter-deployment|xsfc-service|xsfc-neo4j|simpl-schema-manager-.*|simpl-vocabulary-manager-.*|quality-scoring-service-.*|schema-manager-ui|vocabulary-manager-ui)$'

targets() {
  for ns in provider consumer authority; do
    k -n "$ns" get deploy,sts -o json | jq -r --arg ns "$ns" --arg apps "$APPS" --arg auth "$AUTHORITY" '
      .items[] | (.metadata.labels["argocd.argoproj.io/instance"] // .metadata.annotations["argocd.argoproj.io/tracking-id"] // "" | split(":")[0]) as $app |
      select(($ns != "authority" and ($app | test($apps))) or ($ns == "authority" and (.metadata.name | test($auth)))) |
      "\($ns) \(.kind|ascii_downcase)/\(.metadata.name) \(.spec.replicas) \(.metadata.annotations["simpl-lab/paused-replicas"] // "")"'
  done
}

case "$ACTION" in
  pause)
    targets | while read -r ns obj replicas saved; do
      [ "$replicas" = 0 ] && continue
      k -n "$ns" annotate "$obj" "$ANN=$replicas" --overwrite >/dev/null
      k -n "$ns" scale "$obj" --replicas=0 >/dev/null
      echo "paused  $ns/$obj (was $replicas)"
    done ;;
  resume)
    targets | while read -r ns obj replicas saved; do
      [ -z "$saved" ] && continue
      k -n "$ns" scale "$obj" --replicas="$saved" >/dev/null
      k -n "$ns" annotate "$obj" "$ANN-" >/dev/null
      echo "resumed $ns/$obj ($saved)"
    done ;;
  status) targets | column -t ;;
  *) echo "usage: $0 pause|resume|status" >&2; exit 1 ;;
esac
