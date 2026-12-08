#!/usr/bin/env bash
# Runs every test against the local lab and the STACKIT install and writes a dated report:
#   tests/reports/<UTC date>/REPORT.md|html               summary, per-folder results, failures explained
#   tests/reports/<UTC date>/<target>.html|json|xml|log   Bruno results (secrets redacted)
#   tests/reports/<UTC date>/<target>-endpoints.tsv       every public endpoint: DNS, certificate, HTTP status
#   tests/reports/<UTC date>/<target>-cluster.txt         nodes and pod readiness at test time
#
#   tests/reports/<UTC date>/cbom.cdx.json|cbom-summary.md   local lab only: CycloneDX CBOM measured after the run
#   tests/reports/<UTC date>/cbom-diff.md                 what changed against the last report folder with a CBOM
#   tests/reports/<UTC date>/cbom-gate.md                 CBOM gate: assets not in local-lab/security/cbom-allowlist.yaml
#   tests/reports/<UTC date>/cbom-*.svg, cbom-dashboard.html   CBOM charts (stat tiles, deadlines, CA lifetimes, trend)
#   tests/reports/<UTC date>/tls-groups.tsv               key exchange of every TLS handshake during the Bruno run
#                                                         (local-lab/security/CBOM.md, "Regenerate it")
#
#   tests/reports/<UTC date>/official-stackit/            only with OFFICIAL=1: the Simpl test team's own IAA suite
#                                                         (read-only smoke selection, STACKIT only; tests/official/README.md)
#
#   tests/run-all.sh                    # local lab only (STACKIT was torn down on 5 Dec 2026)
#   TARGETS="local stackit" tests/run-all.sh   # both, once STACKIT is rebuilt (stackit/README.md)
#   CBOM=0 tests/run-all.sh             # without the CBOM, its diff and the handshake capture (~2 min less)
#   OFFICIAL=1 tests/run-all.sh         # plus the official simpl-iaa-test-automation smoke run (~1.5 min, Java 21 + Maven)
#   REPORT_DIR=tests/reports/2026-12-08-b tests/run-all.sh   # own folder instead of tests/reports/<UTC date>
#
# Local lab: folders 06, 10 and 11 are skipped by default (their data services stay paused: the laptop VM
# can't run them next to the IAA core; on 5 Dec 2026 even phase B below ran out of memory).
#   LOCAL_SKIP= tests/run-all.sh        # run them anyway (they fail with the services paused)
#   PHASES=1 tests/run-all.sh           # try two phases (tests/local-phases.sh, ~10 min): A = core with data services
#                                       # paused, B = data services up with IAA extras held; B skips itself if memory is short
#
# Needs: bru (Bruno CLI), the SIMPL Bruno collection (BRUNO=…), kubectl contexts kind-simpl and the
# STACKIT kubeconfig (stackit/env.sh), and the demo passwords (Bruno's tools/sync-secrets.sh).
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
BRUNO=${BRUNO:-$HOME/Documents/bruno/SIMPL}
TARGETS=${TARGETS:-local}   # STACKIT torn down on 5 Dec 2026; TARGETS="local stackit" after a rebuild
OFFICIAL=${OFFICIAL:-0}
PHASES=${PHASES:-0}
CBOM=${CBOM:-1}   # local lab: CBOM + diff + TLS handshake capture (local-lab/security/)
SEC=$ROOT/local-lab/security
LOCAL_SKIP=${LOCAL_SKIP-"06 10 11"}   # local lab: folders needing the paused data services; LOCAL_SKIP= runs all
export STACKIT_PROJECT_ID=${STACKIT_PROJECT_ID:-$(stackit config list -o json 2>/dev/null | jq -r '.project_id // empty')}
R=${REPORT_DIR:-$ROOT/tests/reports/$(date -u +%Y-%m-%d)}; mkdir -p "$R"; R=$(cd "$R" && pwd)   # REPORT_DIR: own folder, e.g. a second run on the same day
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
  if [ "$t" = local ] && [ "$PHASES" = 1 ]; then   # two phases: core, then data (tests/local-phases.sh)
    ./tests/local-phases.sh "$R" "$BRUNO" > "$R/local-phases.log" 2>&1 &
    continue
  fi
  rm -f "$R/$t"-[AB].* "$R/$t-B.skipped" "$R/$t-B-prereqs.log" "$R/$t-phases.log" "$R/$t.skipped"   # earlier runs
  # Local lab: skip the folders whose data services stay paused (memory), listed in <R>/local.skipped for the report.
  paths=()
  if [ "$t" = local ] && [ -n "$LOCAL_SKIP" ]; then
    skip_re="^($(echo $LOCAL_SKIP | tr ' ' '|'))-"
    while IFS= read -r f; do
      if [[ $f =~ $skip_re ]]; then echo "$f" >> "$R/$t.skipped"; else paths+=("$f"); fi
    done < <(cd "$BRUNO" && ls -d [0-9][0-9]-*/ | tr -d /)
  fi
  # Local lab: capture the key exchange of every TLS handshake on :443 while Bruno runs (tshark in the kind node).
  cap=(); if [ "$t" = local ] && [ "$CBOM" = 1 ] && docker image inspect nicolaka/netshoot >/dev/null 2>&1; then
    cap=("$SEC/cbom-tls-groups.sh" "$R/tls-groups.tsv"); fi
  ( cd "$BRUNO" || exit 1
    s=$(date +%s); started=$(date -u +%FT%TZ)
    ${cap[@]+"${cap[@]}"} bru run ${paths[@]+"${paths[@]}"} --env "simpl-$t" --reporter-json "$R/$t.json" --reporter-junit "$R/$t.xml" --reporter-html "$R/$t.html" > "$R/$t.log" 2>&1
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

# CBOM of the local lab as it is after the run, and what changed since the last report folder that has one.
if [ "$CBOM" = 1 ] && [[ " $TARGETS " == *" local "* ]]; then
  sb=(); [ -d "$HOME/.cache/simpl-cbom/sbom" ] && sb=(--sbom-dir "$HOME/.cache/simpl-cbom/sbom")   # from cbom-sboms.sh
  { "$SEC/cbom-collect.py" -o "$R/cbom-facts.json" ${sb[@]+"${sb[@]}"} &&
    "$SEC/cbom.py" "$R/cbom-facts.json" -o "$R/cbom.cdx.json" --summary "$R/cbom-summary.md"; } > "$R/cbom.log" 2>&1
  prev=$(ls -d "$ROOT"/tests/reports/*/cbom.cdx.json 2>/dev/null | grep -v "^$R/" | sort | tail -1)
  [ -z "$prev" ] && prev=$SEC/cbom.cdx.json   # the committed baseline
  [ -f "$R/cbom.cdx.json" ] && "$SEC/cbom-diff.py" "$prev" "$R/cbom.cdx.json" -o "$R/cbom-diff.md" >> "$R/cbom.log" 2>&1
  # CBOM gate (A5): quantum-vulnerable or unencrypted assets not in cbom-allowlist.yaml, or past their target date.
  # Reported (cbom-gate.md, REPORT.md), does not stop the run; CI uses the exit code.
  [ -f "$R/cbom.cdx.json" ] && "$SEC/cbom-gate.py" "$R/cbom.cdx.json" -o "$R/cbom-gate.md" --json "$R/cbom-gate.json" >> "$R/cbom.log" 2>&1
  # Charts (cbom-*.svg, cbom-dashboard.html): stat tiles, categories, deadlines, CA lifetimes, trend over all reports
  [ -f "$R/cbom.cdx.json" ] && "$SEC/cbom-dashboard.py" "$R/cbom.cdx.json" --gate "$R/cbom-gate.json" --tls "$R/tls-groups.tsv" \
    --history "$ROOT/tests/reports/*/cbom.cdx.json" >> "$R/cbom.log" 2>&1
  perl -pi -e "s#\Q$ROOT/\E##g" "$R/cbom.log" "$R/local.log"   # repository-relative paths only
fi

python3 tests/report.py "$R" "$BRUNO/.env"
