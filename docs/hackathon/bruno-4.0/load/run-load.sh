#!/usr/bin/env bash
# Runs a folder of the SIMPL 4.0 collection many times in parallel INSIDE the dev01 cluster (Bruno CLI in pods),
# so the load never crosses the slow venue internet. Only the collection (a few hundred kB) goes up and the
# summary comes back.
#
#   load/run-load.sh [-f FOLDER[,FOLDER...]] [-p PODS] [-n ITERATIONS | -d SECONDS] [-e ENV] [-t TAG] [--no-wait]
#   -d runs each pod for SECONDS instead of N iterations; -t adds a tag (e.g. the test phase) to the report name.
#   load/run-load.sh --status | --logs | --delete
#
# Defaults: folder 12-Load-data-exchange, 5 pods, 10 iterations each, environment dev01-incluster.
# Creates/uses namespace g1-loadtest on dev01 (through ssh jump01). The demo password is copied from
# authority01/group1-demo-users into a Secret in g1-loadtest on the jump host; it is never printed.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); COLL=$(dirname "$HERE")
JUMP=${JUMP:-jump01}; NS=${NS:-g1-loadtest}; BRU_VERSION=${BRU_VERSION:-3.2.2}
IMAGE=${IMAGE:-docker.io/library/node:22-alpine}
FOLDER=12-Load-data-exchange; PODS=5; ITER=10; ENVNAME=dev01-incluster; WAIT=1; ACTION=run; DURATION=0; TAG=
while [ $# -gt 0 ]; do
  case $1 in
    -f|--folder) FOLDER=$2; shift ;; -p|--parallel) PODS=$2; shift ;; -n|--iterations) ITER=$2; shift ;;
    -e|--env) ENVNAME=$2; shift ;; --no-wait) WAIT=0 ;; -d|--duration) DURATION=$2; shift ;; -t|--tag) TAG=-$2; shift ;;
    --status) ACTION=status ;; --logs) ACTION=logs ;; --delete) ACTION=delete ;;
    -h|--help) sed -n '2,12p' "$0"; exit 0 ;; *) echo "unknown option $1" >&2; exit 2 ;;
  esac; shift
done
for f in ${FOLDER//,/ }; do [ -d "$COLL/$f" ] || { echo "no folder $f in $COLL" >&2; exit 2; }; done
# non-secret settings (buckets, organisation names, applicants) from .env; the password comes from the cluster
ENVLINES=$(grep -s '^SIMPL_DEV01_[A-Z_]*=' "$COLL/.env" | grep -v '_PASSWORD=' |
  sed -E 's/^([A-Z0-9_]+)=(.*)$/        - {name: \1, value: "\2"}/' || true)
remote() { ssh -o BatchMode=yes "$JUMP" "$@"; }

case $ACTION in
  status) remote "kubectl -n $NS get jobs,pods -o wide"; exit ;;
  delete) remote "kubectl delete namespace $NS --ignore-not-found"; exit ;;
  logs)   job=$(remote "kubectl -n $NS get jobs --sort-by=.metadata.creationTimestamp -o name | tail -1")
          remote "kubectl -n $NS logs -l job-name=${job#job.batch/} --prefix --tail=-1 --max-log-requests=100"; exit ;;
esac

RUN=load-$(date +%Y%m%d-%H%M%S)$TAG; JOB=$(echo "$RUN-${FOLDER%%,*}" | tr 'A-Z_' 'a-z-' | cut -c1-52 | sed 's/-$//')
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
( cd "$COLL" && COPYFILE_DISABLE=1 tar czf "$TMP/collection.tgz" --exclude .env --exclude load --exclude specs \
    --exclude node_modules --exclude .git . )
echo "collection: $(du -h "$TMP/collection.tgz" | cut -f1) → $JUMP"
remote "mkdir -p ~/g1-claude/bruno-load" && scp -q "$TMP/collection.tgz" "$JUMP:g1-claude/bruno-load/collection.tgz"

cat > "$TMP/job.yaml" <<YAML
apiVersion: batch/v1
kind: Job
metadata:
  name: $JOB
  namespace: $NS
  labels: {app: simpl-bruno-load, group: group1}
spec:
  parallelism: $PODS
  completions: $PODS
  completionMode: Indexed
  backoffLimit: 0
  activeDeadlineSeconds: 10800
  ttlSecondsAfterFinished: 86400
  template:
    metadata:
      labels: {app: simpl-bruno-load, group: group1}
    spec:
      restartPolicy: Never
      # Spread the virtual users over all nodes: a Bruno pod uses ~0.4 CPU, and packing them onto one node
      # starved that node (stress test 9 Dec: node at 101 %, two controllers there lost leader election).
      # dev01 is full by CPU *requests* (85-99 % reserved, 3-11 % used), so the pods reserve almost nothing,
      # burst into the idle CPU, and the spread is a preference, not a hard rule.
      topologySpreadConstraints:
      - {maxSkew: 1, topologyKey: kubernetes.io/hostname, whenUnsatisfiable: ScheduleAnyway,
         labelSelector: {matchLabels: {app: simpl-bruno-load}}}
      containers:
      - name: bruno
        image: $IMAGE
        imagePullPolicy: IfNotPresent
        resources:
          requests: {cpu: 1m, memory: 128Mi}
          limits: {cpu: 1000m, memory: 1Gi}
        env:
        - {name: FOLDER, value: "$FOLDER"}
        - {name: ITER, value: "$ITER"}
        - {name: DURATION, value: "$DURATION"}
        - {name: BRU_ENV, value: "$ENVNAME"}
        - {name: BRU_VERSION, value: "$BRU_VERSION"}
$ENVLINES
        - name: SIMPL_DEV01_PASSWORD
          valueFrom: {secretKeyRef: {name: bruno-env, key: SIMPL_DEV01_PASSWORD}}
        - name: SIMPL_DEV01_APPLICANT_PASSWORD
          valueFrom: {secretKeyRef: {name: bruno-env, key: SIMPL_DEV01_APPLICANT_PASSWORD, optional: true}}
        volumeMounts:
        - {name: collection, mountPath: /collection}
        command: ["/bin/sh", "-c"]
        args:
        - |
          set -u
          for t in 1 2 3; do npm i -g --no-fund --no-audit --loglevel=error @usebruno/cli@\$BRU_VERSION >/tmp/npm.log 2>&1 && break; sleep 5; done
          command -v bru >/dev/null || { cat /tmp/npm.log; echo "DONE pod=\$HOSTNAME ok=0 fail=\$ITER error=npm"; exit 1; }
          mkdir -p /work && tar xzf /collection/collection.tgz -C /work && cd /work
          ok=0; fail=0; i=0; end=\$((\$(date +%s)+DURATION))
          while :; do
            i=\$((i+1))
            if [ "\$DURATION" -gt 0 ]; then [ \$(date +%s) -ge \$end ] && break; else [ \$i -gt \$ITER ] && break; fi
            t0=\$(node -e "console.log(Date.now())")
            if bru run \$(echo "\$FOLDER" | tr , " ") --env "\$BRU_ENV" --reporter-json /tmp/r.json >/tmp/run.log 2>&1; then st=PASS; ok=\$((ok+1)); else st=FAIL; fail=\$((fail+1)); fi
            ms=\$((\$(node -e "console.log(Date.now())")-t0))
            sum=\$(FIRST=\$i node /work/tools/load-acc.js run 2>/tmp/failed.txt || echo "report=unreadable")
            echo "RESULT pod=\$HOSTNAME iter=\$i ts=\$(date +%s) status=\$st wall_ms=\$ms \$sum"
            [ \$i = 1 ] && cat /tmp/failed.txt
            [ \$st = FAIL ] && [ \$fail -le 2 ] && [ -s /tmp/failed.txt ] || true
          done
          node /work/tools/load-acc.js final
          echo "DONE pod=\$HOSTNAME ok=\$ok fail=\$fail"
      volumes:
      - name: collection
        configMap: {name: simpl40-collection}
YAML
scp -q "$TMP/job.yaml" "$JUMP:g1-claude/bruno-load/$JOB.yaml"

remote bash -s <<EOF
set -euo pipefail
cd ~/g1-claude/bruno-load
kubectl get ns $NS >/dev/null 2>&1 || kubectl create namespace $NS
kubectl label ns $NS group=group1 purpose=bruno-load --overwrite >/dev/null
kubectl -n $NS delete configmap simpl40-collection --ignore-not-found >/dev/null
kubectl -n $NS create configmap simpl40-collection --from-file=collection.tgz >/dev/null
pw=\$(kubectl -n authority01 get secret group1-demo-users -o jsonpath='{.data.password}' | base64 -d)
kubectl -n $NS delete secret bruno-env --ignore-not-found >/dev/null
apw=\$(kubectl -n authority01 get secret group1-demo-users -o jsonpath='{.data.applicant-password}' | base64 -d)
kubectl -n $NS create secret generic bruno-env --from-literal=SIMPL_DEV01_PASSWORD="\$pw" --from-literal=SIMPL_DEV01_APPLICANT_PASSWORD="\$apw" >/dev/null
kubectl create -f $JOB.yaml
EOF
echo "job $JOB: $PODS pod(s) × $ITER run(s) of $FOLDER ($ENVNAME)"
[ $WAIT = 1 ] || { echo "follow: $0 --status / --logs"; exit 0; }

timeout=$(( DURATION > 0 ? DURATION + 900 : 600 + ITER * 240 ))
echo "waiting (up to $((timeout / 60)) min) ..."
remote "end=\$((\$(date +%s)+$timeout)); until kubectl -n $NS get job $JOB -o jsonpath='{.status.conditions[*].type}' | grep -qE 'Complete|Failed' || [ \$(date +%s) -gt \$end ]; do sleep 15; done" || true
OUTDIR="$HERE/reports/$RUN"; mkdir -p "$OUTDIR"
remote "kubectl -n $NS logs -l job-name=$JOB --prefix --tail=-1 --max-log-requests=100" > "$OUTDIR/pods.log" 2>&1 || true
python3 - "$OUTDIR/pods.log" "$FOLDER" "$PODS" "$([ $DURATION -gt 0 ] && echo "${DURATION}s" || echo "$ITER runs")" <<'PY' | tee "$OUTDIR/SUMMARY.md"
import re, statistics, sys
log, folder, pods, it = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
rows = [dict(re.findall(r"(\w+)=(\S+)", l)) | {"line": l} for l in open(log) if " RESULT " in l or l.startswith("RESULT")]
ok = [r for r in rows if r.get("status") == "PASS"]; bad = [r for r in rows if r.get("status") == "FAIL"]
wall = sorted(int(r["wall_ms"]) for r in rows if r.get("wall_ms", "").isdigit())
print(f"# Load run: {folder}\n\n{pods} pods × {it} = {len(rows)} runs reported, "
      f"**{len(ok)} passed, {len(bad)} failed**\n")
if wall:
    q = lambda p: wall[min(len(wall) - 1, int(p * len(wall)))]
    print(f"Run time per {folder} run: median {statistics.median(wall) / 1000:.1f} s, p95 {q(0.95) / 1000:.1f} s, max {wall[-1] / 1000:.1f} s\n")
for r in bad[:10]:
    print("- FAIL", r["line"].split("status=FAIL", 1)[1].strip()[:300])
PY
echo "full pod logs: $OUTDIR/pods.log"
