#!/usr/bin/env bash
# One hour of load and stress inside dev01, in phases with a rising number of parallel virtual users (pods),
# while load/monitor.sh records CPU/memory of every SIMPL pod and stops the load if a SIMPL container restarts.
#   load/stress-hour.sh [FOLDERS]
# Default folders: identity, onboarding and tier-2 paths (00–05, 09). Results: load/reports/stress-<time>/.
set -uo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); JUMP=${JUMP:-jump01}
F=${1:-00-Preflight,01-Tokens,02-Governance-Authority,03-Applicant,04-Trust,05-Refusals,09-Credentials}
PHASES=${PHASES:-"baseline:2:600 load:8:900 stress:16:600 peak:40:600 recovery:2:600"}
RUN=stress-$(date +%Y%m%d-%H%M%S); OUT="$HERE/reports/$RUN"; RMON="g1-claude/bruno-load/$RUN"
mkdir -p "$OUT"
total=0; for p in $PHASES; do total=$(( total + ${p##*:} + 90 )); done
scp -q "$HERE/monitor.sh" "$JUMP:g1-claude/bruno-load/monitor.sh"
ssh -o BatchMode=yes "$JUMP" "cd g1-claude/bruno-load; nohup bash monitor.sh ~/$RMON $(( total / 60 + 5 )) </dev/null >/dev/null 2>&1 &" </dev/null
echo "phase,pods,seconds,start,end,report" > "$OUT/phases.csv"
echo "$(date '+%H:%M:%S') $RUN: folders $F; monitor on $JUMP:~/$RMON"
for p in $PHASES; do
  IFS=: read -r name pods secs <<<"$p"
  if ssh -o BatchMode=yes "$JUMP" "test -f ~/$RMON/STOPPED" </dev/null; then echo "watchdog stopped the test, skipping $name"; break; fi
  echo "$(date '+%H:%M:%S') phase $name: $pods pods for $secs s"
  t0=$(date +%s)
  "$HERE/run-load.sh" -f "$F" -p "$pods" -d "$secs" -t "$name" > "$OUT/$name.out" 2>&1
  rep=$(grep -o 'reports/load-[^/]*' "$OUT/$name.out" | tail -1)
  echo "$name,$pods,$secs,$t0,$(date +%s),${rep#reports/}" >> "$OUT/phases.csv"
  grep -E "runs reported|Run time" "$OUT/$name.out"
done
echo "$(date '+%H:%M:%S') phases done; collecting monitor data"
ssh -o BatchMode=yes "$JUMP" "kill \$(cat ~/$RMON/monitor.pid) 2>/dev/null; sleep 1; kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp | grep -E 'authority01|dataprovider01|consumer01|common01' | tail -200 > ~/$RMON/warning-events.txt; tar czf - -C ~/g1-claude/bruno-load $RUN" | tar xzf - -C "$OUT" --strip-components 1
echo "$(date '+%H:%M:%S') done: $OUT"
