#!/usr/bin/env bash
# Writes the dev01 secrets for this collection into .env (git-ignored), straight from the cluster via jump01.
# Nothing is printed. Non-secret settings (buckets, organisation names, applicant e-mails): export the SIMPL_DEV01_* variables before running,
# or edit .env afterwards.
set -euo pipefail
cd "$(dirname "$0")/.."
JUMP=${JUMP:-jump01}
umask 077
# keep the non-secret values already in .env unless they are exported now
if [ -f .env ]; then
  while IFS='=' read -r k v; do
    case $k in SIMPL_DEV01_*_PASSWORD|SIMPL_DEV01_PASSWORD|'') ;; SIMPL_DEV01_*) [ -z "${!k:-}" ] && export "$k=$v" ;; esac
  done < .env
fi
pw=$(ssh -o BatchMode=yes "$JUMP" 'kubectl -n authority01 get secret group1-demo-users -o jsonpath="{.data.password}" | base64 -d')
[ -n "$pw" ] || { echo "no password in authority01/group1-demo-users" >&2; exit 1; }
apw=$(ssh -o BatchMode=yes "$JUMP" 'kubectl -n authority01 get secret group1-demo-users -o jsonpath="{.data.applicant-password}" | base64 -d' || true)
{
  echo "SIMPL_DEV01_PASSWORD=$pw"
  echo "SIMPL_DEV01_APPLICANT_PASSWORD=$apw"
  echo "SIMPL_DEV01_PROVIDER_BUCKET=${SIMPL_DEV01_PROVIDER_BUCKET:-}"
  echo "SIMPL_DEV01_CONSUMER_BUCKET=${SIMPL_DEV01_CONSUMER_BUCKET:-}"
  echo "SIMPL_DEV01_APPLICANT_PROVIDER=${SIMPL_DEV01_APPLICANT_PROVIDER:-}"
  echo "SIMPL_DEV01_APPLICANT_CONSUMER=${SIMPL_DEV01_APPLICANT_CONSUMER:-}"
  echo "SIMPL_DEV01_PROVIDER_ORG=${SIMPL_DEV01_PROVIDER_ORG:-}"
  echo "SIMPL_DEV01_CONSUMER_ORG=${SIMPL_DEV01_CONSUMER_ORG:-}"
} > .env
echo "wrote $(pwd)/.env (password set; empty values: $(grep -c '=$' .env))"
