#!/usr/bin/env bash
# Runs the official Simpl IAA test suite (simpl-iaa-test-automation) against the STACKIT install.
# Default selection: the read-only part of the official smoke suite
#   @trustComponents and @lvl_smoke and @non_destructive  (the README's "smoke integrated" suite)
#   ... and @rbac and not @destructive                     (only the refusal checks, see README.md here)
# Override with TAGS='…' (" and not @destructive" is always appended).
# Passwords never go into a file: they are read from stackit/.demo-user-password into ENVIRONMENTS_PATCH.
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"                       # ~/projects/simpl-open
REPO="${REPO:-$ROOT/repos/simpl-iaa-test-automation}"
MVN="${MVN:-$(command -v mvn || echo "$HOME/.local/share/apache-maven-3.9.11/bin/mvn")}"
PWFILE="${PWFILE:-$ROOT/stackit/.demo-user-password}"
TAGS="${TAGS:-@trustComponents and @lvl_smoke and @non_destructive and @rbac} and not @destructive"
OUT="${OUT:-$HERE/reports/$(date +%F)}"

[ -d "$REPO" ] || { echo "Clone first: git clone https://code.europa.eu/simpl/simpl-open/testing/simpl-iaa-test-automation.git $REPO"; exit 1; }
[ -r "$PWFILE" ] || { echo "Missing $PWFILE"; exit 1; }

cp "$HERE/stackit.yaml" "$REPO/src/test/resources/environments/stackit.yaml"

# JSON Patch that sets password on every user of every agent (value from PWFILE, kept in memory only).
ENVIRONMENTS_PATCH="$(python3 -I - "$HERE/stackit.yaml" "$PWFILE" <<'PY'
import sys, json, re
yaml_path, pw_path = sys.argv[1], sys.argv[2]
pw = open(pw_path).read().strip()
ops, ds, ag, us = [], -1, -1, -1
section = None
for line in open(yaml_path):
    s = line.split('#')[0].rstrip()
    if re.match(r'^  - name:', s): ds += 1; ag = -1
    elif re.match(r'^    - name:', s): ag += 1; us = -1
    elif re.match(r'^      users:', s): section = 'users'
    elif re.match(r'^      \S', s): section = None
    elif section == 'users' and re.match(r'^        - ', s):
        us += 1
        ops.append({"op": "add", "path": f"/dataspaces/{ds}/agents/{ag}/users/{us}/password", "value": pw})
print(json.dumps(ops))
PY
)"
export ENVIRONMENTS_PATCH

# The suite would read KUBECONFIG as kubeconfig *content* and build a Kubernetes client: never give it one.
unset KUBECONFIG
# Log only URI and status, so neither the password (token form body) nor tokens reach logs or reports.
export REQUEST_LOG_DETAIL=URI RESPONSE_LOG_DETAIL=STATUS LOG_LEVEL="${LOG_LEVEL:-INFO}"

mkdir -p "$OUT"
umask 077   # log, report and summary readable by the owner only
LOG="$OUT/mvn-test.log.tmp"
echo "Tags: $TAGS"
echo "Repo: $REPO ($(git -C "$REPO" rev-parse --abbrev-ref HEAD) $(git -C "$REPO" rev-parse --short HEAD))"
set +e
( cd "$REPO" && "$MVN" -B test -Denv=stackit "-Dcucumber.filter.tags=$TAGS" ) > "$LOG" 2>&1
RC=$?
set -e

# Refuse to keep anything that contains the password.
PW="$(tr -d '\n' < "$PWFILE")"
for f in "$LOG" "$REPO/target/cucumber-report/cucumber.json"; do
  if [ -f "$f" ] && grep -qF -- "$PW" "$f"; then
    rm -f "$LOG"; echo "ABORT: password found in $f, deleted the log. Check the log settings."; exit 2
  fi
done
unset PW ENVIRONMENTS_PATCH
mv "$LOG" "$OUT/mvn-test.log"
cp "$REPO/target/cucumber-report/cucumber.json" "$OUT/cucumber.json" 2>/dev/null || true

python3 -I "$HERE/summarize.py" "$OUT/cucumber.json" "$TAGS" > "$OUT/SUMMARY.md" || true
cat "$OUT/SUMMARY.md"
echo "Maven exit code: $RC  (surefire has testFailureIgnore=true, so failures show only in the summary)"
echo "Log: $OUT/mvn-test.log"
