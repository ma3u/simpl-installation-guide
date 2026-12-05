#!/usr/bin/env bash
# Governance Authority on STACKIT (automatic initialisation, 4.1 patches, see ../local-lab/20-authority.yaml)
set -euo pipefail
cd "$(dirname "$0")"; . ./env.sh
k() { kubectl --context "$KCTX" "$@"; }
k apply -f manifests/20-authority.yaml
k -n argocd patch application authority-deployer --type merge -p '{"operation":{"sync":{}}}' >/dev/null
echo "authority-deployer created and syncing"
