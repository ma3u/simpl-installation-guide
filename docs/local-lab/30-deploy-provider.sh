#!/usr/bin/env bash
# Creates the Data Provider deployer app with the secrets it needs filled in,
# then starts the first sync (like clicking SYNC in Argo CD).
set -euo pipefail
cd "$(dirname "$0")"
k() { kubectl --context kind-simpl "$@"; }
ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
KAFKA=$(k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" \
          bao kv get -field=provider_infrabe simpl/common-kafka-credentials)
umask 077
[ -f .gitea-password ] || { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 20 > .gitea-password || true; }
sed -e "s|__KAFKA_INFRABE_PASSWORD__|${KAFKA}|" -e "s|__GITEA_PASSWORD__|$(cat .gitea-password)|" 30-provider.yaml | k apply -f -
k -n argocd patch application provider-deployer --type merge -p '{"operation":{"sync":{}}}' >/dev/null
echo "provider-deployer created and syncing"
