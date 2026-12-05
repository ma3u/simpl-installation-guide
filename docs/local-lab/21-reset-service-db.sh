#!/usr/bin/env bash
# Resets one Simpl service database whose Liquibase migration was left half-applied
# (symptom: the pod crash-loops with "column/relation ... already exists" in a changeset
# that is NOT listed in databasechangelog). Takes a pg_dump backup first, stops the
# deployment, recreates an empty "public" schema, and starts the deployment again so the
# service re-runs all migrations from scratch.
#
# Only for databases whose content the service can rebuild (e.g. before onboarding).
# Usage: ./21-reset-service-db.sh <namespace> <deployment> <database>
#   e.g. ./21-reset-service-db.sh provider users-roles-be provider_usersroles
set -euo pipefail
NS=${1:?namespace}; DEPLOY=${2:?deployment}; DB=${3:?database}
cd "$(dirname "$0")"
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
pg() { k -n common exec -i pg-cluster-0 -c postgres -- "$@"; }

mkdir -p backups; chmod 700 backups
F="backups/$DB-$(date +%Y%m%d-%H%M%S).dump"
pg pg_dump -U postgres -d "$DB" --format=custom > "$F"
echo "backup: $F ($(wc -c < "$F" | tr -d ' ') bytes); restore with: pg_restore -d $DB --clean"

REPLICAS=$(k -n "$NS" get deploy "$DEPLOY" -o jsonpath='{.spec.replicas}')
k -n "$NS" scale deploy "$DEPLOY" --replicas=0 >/dev/null
k -n "$NS" wait --for=delete pod -l "app.kubernetes.io/name=$DEPLOY" --timeout=180s >/dev/null 2>&1 || sleep 20

OWNER=$(pg psql -U postgres -tAc "select pg_get_userbyid(datdba) from pg_database where datname='$DB'")
pg psql -U postgres -d "$DB" -v ON_ERROR_STOP=1 \
  -c "DROP SCHEMA public CASCADE" \
  -c "CREATE SCHEMA public AUTHORIZATION pg_database_owner" \
  -c "GRANT ALL ON SCHEMA public TO \"$OWNER\"" >/dev/null
echo "schema public of $DB recreated (owner: $OWNER)"

k -n "$NS" scale deploy "$DEPLOY" --replicas="${REPLICAS:-1}" >/dev/null
echo "$NS/$DEPLOY scaled back to ${REPLICAS:-1}; migrations run on start"
