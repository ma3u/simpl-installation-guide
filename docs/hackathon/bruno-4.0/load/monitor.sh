#!/usr/bin/env bash
# Runs ON THE JUMP HOST during a load/stress test (started by load/stress-hour.sh).
# Every 20 s: CPU/memory of every pod in the SIMPL namespaces and the load generator (kubectl top).
# Every 20 s: watchdog. If a container in a SIMPL namespace restarts or is OOM-killed after the start,
# all load jobs in g1-loadtest are deleted at once (the cluster is shared).
#   monitor.sh OUTDIR MINUTES
set -u
OUT=$1; MIN=$2
NSS="authority01 dataprovider01 consumer01 common01 garage-s3 g1-loadtest"
SIMPL="authority01 dataprovider01 consumer01 common01"
mkdir -p "$OUT"
echo $$ > "$OUT/monitor.pid"
# one line per container: ns/pod/container restartCount lastTerminationReason
restarts() { for n in $SIMPL; do kubectl -n "$n" get pods -o json |
  jq -r --arg n "$n" '.items[] | .metadata.name as $p | .status.containerStatuses[]? | "\($n)/\($p)/\(.name) \(.restartCount) \(.lastState.terminated.reason // "-")"'; done; }
# pod resources (requests/limits) at the start, for the analysis
for n in $NSS; do kubectl -n "$n" get pods -o json; done > "$OUT/pods-start.json" 2>/dev/null
restarts > "$OUT/restarts-start.txt"
kubectl top nodes --no-headers > "$OUT/nodes-start.txt" 2>&1
echo "ts,namespace,pod,container,cpu_m,mem_mi" > "$OUT/top.csv"
echo "ts,node,cpu_m,cpu_pct,mem_mi,mem_pct" > "$OUT/nodes.csv"
end=$(( $(date +%s) + MIN * 60 ))
while [ "$(date +%s)" -lt "$end" ]; do
  ts=$(date +%s)
  for n in $NSS; do
    kubectl -n "$n" top pods --containers --no-headers 2>/dev/null |
      awk -v ts="$ts" -v ns="$n" '{c=$3; m=$4; if (c ~ /m$/) sub(/m$/,"",c); else c=c*1000;
        if (m ~ /Gi$/) {sub(/Gi$/,"",m); m=m*1024} else if (m ~ /Ki$/) {sub(/Ki$/,"",m); m=int(m/1024)} else sub(/Mi$/,"",m);
        print ts","ns","$1","$2","c","m}' >> "$OUT/top.csv"
  done
  kubectl top nodes --no-headers 2>/dev/null |
    awk -v ts="$ts" '{c=$2; sub(/m$/,"",c); m=$4; sub(/Mi$/,"",m); print ts","$1","c","$3","m","$5}' >> "$OUT/nodes.csv"
  # watchdog: compare restart counts with the start
  restarts > "$OUT/restarts-now.txt"
  # only containers that existed at the start and restarted since (new pods, e.g. from CronJobs, are ignored)
  changed=$(awk 'NR==FNR {start[$1]=$2; next} ($1 in start) && $2 > start[$1] {print}' "$OUT/restarts-start.txt" "$OUT/restarts-now.txt")
  if [ -n "$changed" ]; then
    echo "$(date -u +%FT%TZ) WATCHDOG restart detected, deleting load jobs:" >> "$OUT/watchdog.log"
    echo "$changed" >> "$OUT/watchdog.log"
    kubectl -n g1-loadtest delete jobs -l app=simpl-bruno-load --wait=false >> "$OUT/watchdog.log" 2>&1
    touch "$OUT/STOPPED"
    cp "$OUT/restarts-now.txt" "$OUT/restarts-start.txt"
  fi
  sleep 20
done
kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp 2>/dev/null |
  grep -E "authority01|dataprovider01|consumer01|common01" | tail -200 > "$OUT/warning-events.txt"
echo "$(date -u +%FT%TZ) monitor done" >> "$OUT/watchdog.log"
