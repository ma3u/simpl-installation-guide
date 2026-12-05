#!/usr/bin/env bash
# openbao-init creates "init-bao-<ns>-pvc" as ReadWriteMany WITHOUT a storageClassName.
# When the cluster's default class can't do RWX, the claim never binds and OpenBao
# never initialises. This waits for the claim and recreates it on the "nfs" class.
# Usage: ./11-fix-openbao-init-pvc.sh <namespace>   (e.g. common)
set -euo pipefail
NS=${1:?namespace}; PVC="init-bao-${NS}-pvc"
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
until k -n "$NS" get pvc "$PVC" >/dev/null 2>&1; do sleep 5; done
if [ "$(k -n "$NS" get pvc "$PVC" -o jsonpath='{.status.phase}')" = Bound ]; then echo "$PVC already bound"; exit 0; fi
k -n "$NS" delete pvc "$PVC" --wait=false
k -n "$NS" patch pvc "$PVC" -p '{"metadata":{"finalizers":null}}' >/dev/null 2>&1 || true
sleep 3
cat <<EOF | k apply -f -
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: ${PVC}
  namespace: ${NS}
  annotations:
    argocd.argoproj.io/tracking-id: "${NS}-openbao:/PersistentVolumeClaim:${NS}/${PVC}"
spec:
  accessModes: [ReadWriteMany]
  storageClassName: nfs
  resources: { requests: { storage: 1Gi } }
EOF
k -n "$NS" wait pvc "$PVC" --for=jsonpath='{.status.phase}'=Bound --timeout=120s
