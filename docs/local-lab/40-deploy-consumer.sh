#!/usr/bin/env bash
# Deploys the Consumer agent and does its post-deploy step:
#  1. creates consumer-deployer (40-consumer.yaml) and starts the first sync
#  2. waits until Common's openbao-config has created simpl/consumer-simpl-edc,
#     then writes the S3 endpoint and keys for the EDC connector into it
#  3. maps the consumer's tier-2 gateway name in the in-cluster DNS (once it has an IP)
set -euo pipefail
cd "$(dirname "$0")"
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
k apply -f "${MANIFESTS:-.}/40-consumer.yaml"
k -n argocd patch application consumer-deployer --type merge -p '{"operation":{"sync":{}}}' >/dev/null
echo "consumer-deployer created and syncing"

ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
b() { k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@"; }
until b kv get simpl/consumer-simpl-edc >/dev/null 2>&1; do sleep 15; done
b kv patch simpl/consumer-simpl-edc \
  fr_gxfs_s3_endpoint="${S3_ENDPOINT:-http://s3.s3.svc.cluster.local:8333}" \
  fr_gxfs_s3_access_key="${S3_ACCESS_KEY:-simpladmin}" fr_gxfs_s3_secret_key="${S3_SECRET_KEY:-simpl-local-s3-secret}" >/dev/null
echo "S3 settings written to simpl/consumer-simpl-edc"

until [ -n "$(k -n consumer get svc tier2-gateway -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null)" ]; do sleep 15; done
[ -n "${SKIP_TIER2_DNS:-}" ] || ./14-tier2-dns.sh   # on STACKIT the SKE DNS extension does this

# Login redirect of catalogue-ui on domains other than simpl-europe.eu (finding L47)
./34-ui-allowed-domains.sh consumer
