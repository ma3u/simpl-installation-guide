#!/usr/bin/env bash
# Common Components on STACKIT: apply the rendered manifest, start the first sync and move
# OpenBao's ReadWriteMany init volume to the "nfs" class (SKE's default class is ReadWriteOnce).
set -euo pipefail
cd "$(dirname "$0")"; . ./env.sh
k() { kubectl --context "$KCTX" "$@"; }
k apply -f manifests/10-common.yaml
k -n argocd patch application common-deployer --type merge -p '{"operation":{"sync":{}}}' >/dev/null
echo "common-deployer created and syncing"
KCTX="$KCTX" ../local-lab/11-fix-openbao-init-pvc.sh common
