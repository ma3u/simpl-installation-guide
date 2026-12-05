#!/usr/bin/env bash
# Simpl back ends run Liquibase migrations at start-up. A pod killed mid-migration (OOM,
# liveness/startup probe) leaves its lock row set, and every later pod then fails with
# "Could not acquire change log lock. Currently locked by <old pod>". This lists stale
# locks in all agent databases and releases them with --apply. Restart the affected pods afterwards.
set -uo pipefail
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
psql() { k -n common exec pg-cluster-0 -c postgres -- psql -U postgres "$@"; }
for db in $(psql -tAc "select datname from pg_database where datname ~ '^(authority|provider|consumer)_'"); do
  n=$(psql -d "$db" -tAc "select count(*) from databasechangeloglock where locked" 2>/dev/null) || continue
  [ "${n:-0}" = 0 ] && continue
  echo "$db: locked by $(psql -d "$db" -tAc 'select lockedby from databasechangeloglock where locked')"
  [ "${1:-}" = "--apply" ] && psql -d "$db" -tAc "update databasechangeloglock set locked=false, lockgranted=null, lockedby=null where locked" >/dev/null && echo "  released"
done
