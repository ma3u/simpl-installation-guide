#!/usr/bin/env bash
# Runs every test against the local lab and the STACKIT install and writes a dated report:
#   tests/reports/<UTC date>/REPORT.md|html               summary, per-folder results, failures explained
#   tests/reports/<UTC date>/<target>.html|json|xml|log   Bruno results (secrets redacted)
#   tests/reports/<UTC date>/<target>-endpoints.tsv       every public endpoint: DNS, certificate, HTTP status
#   tests/reports/<UTC date>/<target>-cluster.txt         nodes and pod readiness at test time
#
#   tests/reports/<UTC date>/official-stackit/            only with OFFICIAL=1: the Simpl test team's own IAA suite
#                                                         (read-only smoke selection, STACKIT only; tests/official/README.md)
#
#   tests/run-all.sh                    # both targets
#   TARGETS=stackit tests/run-all.sh    # one target
#   OFFICIAL=1 tests/run-all.sh         # plus the official simpl-iaa-test-automation smoke run (~1.5 min, Java 21 + Maven)
#
# Needs: bru (Bruno CLI), the SIMPL Bruno collection (BRUNO=…), kubectl contexts kind-simpl and the
# STACKIT kubeconfig (stackit/env.sh), and the demo passwords (Bruno's tools/sync-secrets.sh).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
BRUNO=${BRUNO:-$HOME/Documents/bruno/SIMPL}
TARGETS=${TARGETS:-"local stackit"}
OFFICIAL=${OFFICIAL:-0}
export STACKIT_PROJECT_ID=${STACKIT_PROJECT_ID:-$(stackit config list -o json 2>/dev/null | jq -r '.project_id // empty')}
R=$ROOT/tests/reports/$(date -u +%Y-%m-%d); mkdir -p "$R"
"$BRUNO/tools/sync-secrets.sh" >/dev/null

kc() { # target args…
  local t=$1; shift
  if [ "$t" = local ]; then kubectl --context kind-simpl "$@"; else kubectl --kubeconfig "$HOME/.kube/stackit-simplhack.yaml" "$@"; fi
}

for t in $TARGETS; do
  {
    echo "# nodes"; kc "$t" get nodes -o wide
    echo; echo "# pods per namespace (ready / running / all)"
    kc "$t" get pods -A --no-headers | awk '{split($3,a,"/"); n[$1]++; if ($4=="Running") r[$1]++; if ($4=="Running" && a[1]==a[2]) ok[$1]++}
      END {for (k in n) printf "%-22s %3d / %3d / %3d\n", k, ok[k], r[k], n[k]}' | sort
    echo; echo "# pods not ready"
    kc "$t" get pods -A --no-headers | awk '($4=="Running"){split($3,a,"/"); if (a[1]!=a[2]) print} ($4!="Running" && $4!="Completed"){print}'
    if [ "$t" = local ]; then echo; echo "# paused data services (local-lab/22-pause-data-services.sh)"; ./local-lab/22-pause-data-services.sh status 2>/dev/null; fi
  } > "$R/$t-cluster.txt" 2>&1
done

for t in $TARGETS; do
  ( cd "$BRUNO" || exit 1
    s=$(date +%s); started=$(date -u +%FT%TZ)
    bru run --env "simpl-$t" --reporter-json "$R/$t.json" --reporter-junit "$R/$t.xml" --reporter-html "$R/$t.html" > "$R/$t.log" 2>&1
    printf '%s\t%s\t%s\n' "$t" "$started" "$(( $(date +%s) - s ))" > "$R/$t.meta" ) &
done
# Official IAA suite: only refusal checks, nothing is written, so it can run next to Bruno. Configured for STACKIT only.
if [ "$OFFICIAL" = 1 ]; then
  if [[ " $TARGETS " == *" stackit "* ]]; then
    ( O=$R/official-stackit; rm -rf "$O"; mkdir -p "$O"
      s=$(date +%s); started=$(date -u +%FT%TZ)
      OUT=$O ./tests/official/run-iaa-smoke.sh > "$O/run.log" 2>&1; rc=$?
      printf '%s\t%s\t%s\t%s\n' official-stackit "$started" "$(( $(date +%s) - s ))" "$rc" > "$O/meta" ) &
  else
    echo "OFFICIAL=1: skipped, the official suite is configured for STACKIT only (TARGETS=$TARGETS)" >&2
  fi
fi
wait

for t in $TARGETS; do TARGET=$t ./stackit/check-endpoints.sh > "$R/$t-endpoints.tsv" 2>/dev/null; done

python3 tests/report.py "$R" "$BRUNO/.env"
