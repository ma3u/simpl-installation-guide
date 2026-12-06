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
#   ./22-pause-data-services.sh dataexchange   # resume only what the Bruno folder 06-Data-exchange needs
#                                              # (~6.7 GiB instead of ~12.8 GiB); 'pause' pauses them again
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

# Workloads the data-exchange flow (publish, search, contract, transfer) needs; Superset, Dagster, Gitea,
# vocabulary/quality services, UIs and the Consumer's SD tooling stay paused.
DX='^(authority (adapter-deployment|simpl-schema-manager-.*|xsfc-service|xsfc-neo4j)|provider (sd-creation-wizard-api|sd-validation|simpl-signing-service|simpl-vc-issuer-service|simpl-wallet-service|edc-connector-adapter|simpl-edc-deployment|schema-sync-adapter|contract-dataprovider|simpl-stubs)|consumer (xfsc-advsearch-be|contract-consumption-be|contract-consumer|edc-connector-adapter|simpl-edc-deployment|simpl-stubs|sd-validation|schema-sync-adapter))$'
MAXMI=${MAXMI:-24000}   # stop resuming above this node memory (working set, MiB); the VM has 26 GiB

case "$ACTION" in
  dataexchange)
    for ns in authority provider consumer; do
      targets | awk -v ns="$ns" '$1==ns' | while read -r ns obj replicas saved; do
        [ -z "$saved" ] && continue
        echo "$ns ${obj#*/}" | grep -Eq "$DX" || continue
        k -n "$ns" scale "$obj" --replicas="$saved" >/dev/null
        k -n "$ns" annotate "$obj" "$ANN-" >/dev/null
        echo "resumed $ns/$obj ($saved)"
      done
      sleep 120
      used=""   # the API server can time out while the JVMs start: retry instead of aborting
      for _ in 1 2 3 4 5 6; do
        used=$(k top node --no-headers 2>/dev/null | awk '{sub("Mi","",$4); print $4}' || true)
        [ -n "$used" ] && break; sleep 20
      done
      echo "node memory after $ns: ${used} Mi (limit $MAXMI)"
      if [ "${used:-0}" -gt "$MAXMI" ]; then echo "too much memory, pausing again" >&2; "$0" pause; exit 1; fi
    done ;;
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
    done
    # Dagster's code location crash-loops until Gitea has issued GITEA_ADMIN_TOKEN (L42); Gitea is one of the
    # paused services, so do it here (returns at once if the token is already stored)
    KCTX=${KCTX:-kind-simpl} "$(dirname "$0")/31-provider-post-deploy.sh" || echo "Gitea token for Dagster not set: rerun ./31-provider-post-deploy.sh" >&2 ;;
  status) targets | column -t ;;
  *) echo "usage: $0 pause|resume|dataexchange|status" >&2; exit 1 ;;
esac
