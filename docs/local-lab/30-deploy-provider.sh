#!/usr/bin/env bash
# Creates the Data Provider deployer app with the secrets it needs filled in,
# then starts the first sync (like clicking SYNC in Argo CD).
set -euo pipefail
cd "$(dirname "$0")"
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
KAFKA=$(k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" \
          bao kv get -field=provider_infrabe simpl/common-kafka-credentials)
umask 077
[ -f .gitea-password ] || { LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 20 > .gitea-password || true; }
sed -e "s|__KAFKA_INFRABE_PASSWORD__|${KAFKA}|" -e "s|__GITEA_PASSWORD__|$(cat .gitea-password)|" "${MANIFESTS:-.}/30-provider.yaml" | k apply -f -
k -n argocd patch application provider-deployer --type merge -p '{"operation":{"sync":{}}}' >/dev/null
echo "provider-deployer created and syncing"

# S3 for the Provider's EDC connector and the orchestration platform (Dagster), once Common's
# openbao-config has created the secrets
b() { k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@"; }
until b kv get simpl/provider-simpl-edc >/dev/null 2>&1; do sleep 15; done
b kv patch simpl/provider-simpl-edc fr_gxfs_s3_endpoint="${S3_ENDPOINT:-http://s3.s3.svc.cluster.local:8333}" \
  fr_gxfs_s3_access_key="${S3_ACCESS_KEY:-simpladmin}" fr_gxfs_s3_secret_key="${S3_SECRET_KEY:-simpl-local-s3-secret}" >/dev/null
b kv get simpl/provider-orchestration-platform >/dev/null 2>&1 && b kv patch simpl/provider-orchestration-platform \
  S3_ACCESS_KEY="${S3_ACCESS_KEY:-simpladmin}" S3_SECRET_KEY="${S3_SECRET_KEY:-simpl-local-s3-secret}" >/dev/null
echo "S3 settings written to simpl/provider-simpl-edc and simpl/provider-orchestration-platform"

# Login redirect of sd-ui / catalogue-ui on domains other than simpl-europe.eu (finding L47)
./34-ui-allowed-domains.sh provider
