#!/usr/bin/env bash
# Two-phase Bruno run against the local lab (kind-simpl), for PHASES=1 tests/run-all.sh.
# The laptop VM (26 GiB, 28 GiB since 5 Dec 2026) cannot run the IAA core and the data services at the same time (OOM kills of
# authentication-provider-be, EJBCA, Postgres backends), so the collection is split:
#
#   Phase A (core):  data services paused, everything else up       → folders 00–05, 07–09
#   Phase B (data):  onboarding-be and Apprise held at 0 (06/10/11 don't use them, ~1.3 GiB). EJBCA stays up:
#                    the tier-1/tier-2 gateways and proxies refresh their trust every 3 min and check certificates
#                    against /ca/OnBoardingCA, so without it every Provider <-> Consumer call (EDC catalogue,
#                    contract, transfer) fails with 502 "PKIX path building failed".
#                    data-exchange set + quality scoring resumed per namespace, each group only if
#                    MemAvailable in the node is ≥ MINKB (else Argo CD and the Redpanda console are held too);
#                    33-data-exchange-prereqs.sh                       → folders 01 (tokens), 06, 10, 11
#   Restore:         data services paused, held workloads back, all pods ready, CA endpoint 200
#   UI check:        only the data services' web UIs resumed (schema manager UI, vocabulary manager, catalogue
#                    UIs, SD UI, files, OAuth client, Gitea, Superset; not part of the data-exchange set, so
#                    paused in phase B too), endpoint check, paused again. Skipped if MemAvailable < MINKB.
#
# Writes <R>/local-A.*, local-B.* (json, xml, html, log), local-ui-endpoints.tsv (endpoint check with the web
# UIs up) and the merged <R>/local.json + local.meta + local.log
# (B's copy of 01-Tokens dropped). Restores the lab also when interrupted.
#
#   tests/local-phases.sh <report dir> <Bruno collection>
set -uo pipefail
R=$1; BRUNO=$2
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PAUSE=$ROOT/local-lab/22-pause-data-services.sh
MINKB=${MINKB:-1572864}                 # 1.5 GiB MemAvailable before each group
HOLD=simpl-lab/phase-replicas            # annotation for workloads held at 0 during phase B
PAUSED=simpl-lab/paused-replicas         # annotation of 22-pause-data-services.sh
DX=$(sed -n "s/^DX='\(.*\)'$/\1/p" "$PAUSE")
# the data services' web UIs behind the ingresses check-endpoints.sh tests (with their backend and stores)
UI='^(authority (schema-manager-ui|simpl-vocabulary-manager-(deployment|statefulset))|provider (catalogue-ui|sd-ui|simpl-files|gateway-oauth2-client|orchestration-platform-gitea|superset|superset-redis-master)|consumer catalogue-ui)$'
k() { kubectl --context kind-simpl "$@"; }
log() { echo "[phases $(date -u +%T)] $*"; }
memkb() { docker --context orbstack exec simpl-control-plane awk '/MemAvailable/{print $2}' /proc/meminfo 2>/dev/null || echo 0; }

hold() { # ns obj: scale to 0, remember replicas
  local r; r=$(k -n "$1" get "$2" -o jsonpath='{.spec.replicas}' 2>/dev/null) || return 0
  [ -z "$r" ] || [ "$r" = 0 ] && return 0
  k -n "$1" annotate "$2" "$HOLD=$r" --overwrite >/dev/null && k -n "$1" scale "$2" --replicas=0 >/dev/null && log "held $1/$2 ($r)"
}
release() { # every workload held by this script
  for ns in common authority argocd; do
    k -n "$ns" get deploy,sts -o json | jq -r --arg a "$HOLD" '.items[] | select(.metadata.annotations[$a]) |
      "\(.kind|ascii_downcase)/\(.metadata.name) \(.metadata.annotations[$a])"' | while read -r obj r; do
      k -n "$ns" scale "$obj" --replicas="$r" >/dev/null; k -n "$ns" annotate "$obj" "$HOLD-" >/dev/null; log "released $ns/$obj ($r)"
    done
  done
}
ready() { # wait until every pod of the agents and common is ready (max $1 s)
  local end=$(( $(date +%s) + $1 )) nr=""
  while [ "$(date +%s)" -lt "$end" ]; do
    nr=$(for ns in common authority provider consumer; do k -n "$ns" get pods --no-headers 2>/dev/null |
      awk -v ns="$ns" '$3!="Completed"{split($2,a,"/"); if (a[1]!=a[2] || $3!="Running") print ns"/"$1}'; done)
    [ -z "$nr" ] && return 0; sleep 10
  done
  log "not ready after $1 s: $(echo $nr)"; return 1
}
memok() { # enough MemAvailable? if not, hold Argo CD and the Redpanda console once and check again
  local m; m=$(memkb)
  [ "$m" -ge "$MINKB" ] && { log "MemAvailable $((m/1024)) MiB"; return 0; }
  log "MemAvailable $((m/1024)) MiB < $((MINKB/1024)) MiB: holding Argo CD and the Redpanda console"
  for o in $(k -n argocd get deploy,sts -o name); do hold argocd "$o"; done
  hold common deployment/redpanda
  sleep 30; m=$(memkb); log "MemAvailable $((m/1024)) MiB"
  [ "$m" -ge "$MINKB" ]
}
resume() { # ns [extra regex] [set]: resume paused workloads of ns in the set (default: data exchange) or matching extra
  local set=${3:-$DX}
  k -n "$1" get deploy,sts -o json | jq -r --arg a "$PAUSED" '.items[] | select(.metadata.annotations[$a]) |
    "\(.kind|ascii_downcase)/\(.metadata.name) \(.metadata.annotations[$a])"' | while read -r obj r; do
    echo "$1 ${obj#*/}" | grep -Eq "$set" || { [ -n "${2:-}" ] && echo "${obj#*/}" | grep -Eq "$2"; } || continue
    k -n "$1" scale "$obj" --replicas="$r" >/dev/null; k -n "$1" annotate "$obj" "$PAUSED-" >/dev/null; log "resumed $1/$obj ($r)"
  done
}
bru_phase() { # name folders…
  local n=$1; shift
  ( cd "$BRUNO" && bru run "$@" --env simpl-local --reporter-json "$R/local-$n.json" \
      --reporter-junit "$R/local-$n.xml" --reporter-html "$R/local-$n.html" > "$R/local-$n.log" 2>&1 )
}
restore() {
  trap - EXIT INT TERM
  log "restore: pausing data services, releasing held workloads"
  "$PAUSE" pause >/dev/null 2>&1
  release
  ready 900
  local end=$(( $(date +%s) + 600 ))   # EJBCA needs minutes; tier-2 checks fail until the CA answers
  until [ "$(curl -s -o /dev/null -w '%{http_code}' https://authority.be.authority.simpl.test/ca/OnBoardingCA)" = 200 ] \
        || [ "$(date +%s)" -ge "$end" ]; do sleep 10; done
  log "restore done (CA $(curl -s -o /dev/null -w '%{http_code}' https://authority.be.authority.simpl.test/ca/OnBoardingCA))"
}

rm -f "$R"/local.{json,xml,html,log,meta,skipped} "$R"/local-[AB].* "$R"/local-{B,ui}-endpoints.tsv
started=$(date -u +%FT%TZ); s=$(date +%s)

# Phase A -----------------------------------------------------------------------------------------------
log "phase A: data services paused, core up"
"$PAUSE" pause >/dev/null 2>&1
ready 600
bru_phase A 00-Preflight 01-Tokens 02-Governance-Authority 03-Applicant 04-Trust 05-Refusals \
            07-Users-and-roles 08-Identity-attributes 09-Credentials
log "phase A done"

# Phase B -----------------------------------------------------------------------------------------------
trap restore EXIT INT TERM
log "phase B: holding onboarding-be, Apprise (EJBCA stays up for tier-2 trust)"
hold authority deployment/onboarding-be
hold common deployment/apprise-notification-apprise
sleep 20
B=ok
for g in authority provider consumer extra; do
  memok || { log "not enough memory for group $g: phase B skipped"; B=skipped; break; }
  case $g in
    extra) resume authority '^quality-scoring-service-deployment$'
           [ "$(k -n provider get deploy consent-management-be -o jsonpath='{.spec.replicas}')" = 0 ] &&
             k -n provider scale deploy/consent-management-be --replicas=1 >/dev/null ;;
    *) resume "$g" ;;
  esac
  ready 600 || { log "group $g did not become ready: phase B skipped"; B=skipped; break; }
done
if [ "$B" = ok ]; then
  log "data-exchange prerequisites"
  "$ROOT/local-lab/33-data-exchange-prereqs.sh" > "$R/local-B-prereqs.log" 2>&1 || log "prereqs failed, see local-B-prereqs.log"
  bru_phase B 01-Tokens 06-Data-exchange 10-Catalogue-and-contract-negative 11-Consent-and-quality
  log "phase B done"
else
  echo "phase B skipped: not enough memory or pods not ready" > "$R/local-B.skipped"
  printf '%s\n' 06-Data-exchange 10-Catalogue-and-contract-negative 11-Consent-and-quality > "$R/local.skipped"
fi
restore

# UI check ----------------------------------------------------------------------------------------------
if memok; then
  trap '"$PAUSE" pause >/dev/null 2>&1; release' EXIT INT TERM
  log "UI check: resuming only the data services' web UIs"
  for ns in authority provider consumer; do resume "$ns" "" "$UI"; done
  ready 600 || log "web UIs not all ready, checking anyway"
  TARGET=local "$ROOT/stackit/check-endpoints.sh" > "$R/local-ui-endpoints.tsv" 2>/dev/null
  log "endpoint check with the web UIs up: $(awk -F'\t' '$4!~/^(50[234]|000)$/' "$R/local-ui-endpoints.tsv" | wc -l | tr -d ' ')/$(wc -l < "$R/local-ui-endpoints.tsv" | tr -d ' ') reachable"
  "$PAUSE" pause >/dev/null 2>&1; release   # release: memok may have held Argo CD
  trap - EXIT INT TERM
  log "UI check done, web UIs paused again"
else
  log "UI check skipped: not enough memory"
fi

# Merge -------------------------------------------------------------------------------------------------
python3 -I - "$R" <<'EOF'
import json, sys
from pathlib import Path
R = Path(sys.argv[1])
res = json.loads((R / "local-A.json").read_text())[0]["results"] if (R / "local-A.json").exists() else []
if (R / "local-B.json").exists():
    res += [r for r in json.loads((R / "local-B.json").read_text())[0]["results"]
            if not r["test"]["filename"].startswith("01-")]
def n(key, st):
    return sum(sum(x.get("status") == st for x in r.get(key) or []) for r in res)
s = {"totalRequests": len(res)}
for st, k in (("pass", "passed"), ("fail", "failed"), ("error", "error"), ("skipped", "skipped")):
    s[f"{k}Requests"] = sum(r.get("status") == st for r in res)
for key, name in (("assertionResults", "Assertions"), ("testResults", "Tests"),
                  ("preRequestTestResults", "PreRequestTests"), ("postResponseTestResults", "PostResponseTests")):
    tot = sum(len(r.get(key) or []) for r in res)
    s[f"total{name}"], s[f"passed{name}"] = tot, n(key, "pass")
    s[f"failed{name}"] = tot - s[f"passed{name}"]
(R / "local.json").write_text(json.dumps([{"iterationIndex": 0, "results": res, "summary": s}], indent=2))
print(f"merged {len(res)} requests, {s['passedTests']}/{s['totalTests']} tests passed")
EOF
cat "$R"/local-A.log "$R"/local-B.log > "$R/local.log" 2>/dev/null
printf '%s\t%s\t%s\n' local "$started" "$(( $(date +%s) - s ))" > "$R/local.meta"
