#!/usr/bin/env bash
# Scan Simpl Java source with sonar-cryptography (via CBOMkit-action) and write
# one CBOM per repo. No SonarQube server and no Docker needed.
#
# Usage: cbom-sonar.sh <src-dir> <out-dir> [repo ...]
#   <src-dir>  holds one checkout per repo (see CBOM-A6-SONAR.md for the tags)
#   CBOMKIT_ACTION_JAR  path to CBOMkit-action.jar built from source
#                       (cbomkit/cbomkit-action v2.4.0 on sonar-cryptography 1.8.0)
#   CBOMKIT_JAVA_JAR_DIR extra jars for symbol resolution (BouncyCastle etc.)
#
# The repos are scanned source-only (CBOMKIT_JAVA_REQUIRE_BUILD=false): they
# are not built first, so calls whose types live in unresolved dependencies
# can be missed. Test code is excluded (CBOMkit default).
set -euo pipefail
SRC=${1:?src dir}; OUT=${2:?out dir}; shift 2
JAR=${CBOMKIT_ACTION_JAR:?set CBOMKIT_ACTION_JAR}
mkdir -p "$OUT"
SRC=$(cd "$SRC" && pwd); OUT=$(cd "$OUT" && pwd)

REPOS=("$@")
[ ${#REPOS[@]} -gt 0 ] || REPOS=($(cd "$SRC" && ls -d */ | tr -d /))

for r in "${REPOS[@]}"; do
  [ -d "$SRC/$r" ] || { echo "skip $r: not in $SRC"; continue; }
  echo "== $r"
  rm -rf "$OUT/$r"; mkdir -p "$OUT/$r"
  start=$(date +%s)
  ( cd "$OUT/$r" &&
    GITHUB_WORKSPACE="$SRC/$r" \
    GITHUB_REF_NAME="$(git -C "$SRC/$r" describe --tags 2>/dev/null || echo unknown)" \
    GITHUB_SHA="$(git -C "$SRC/$r" rev-parse HEAD 2>/dev/null || echo unknown)" \
    CBOMKIT_OUTPUT_DIR="$OUT/$r" \
    CBOMKIT_LANGUAGES=java \
    CBOMKIT_JAVA_REQUIRE_BUILD=false \
    CBOMKIT_GENERATE_MODULE_CBOMS=false \
    java -Xmx6g -jar "$JAR" ) > "$OUT/$r.log" 2>&1 || echo "   failed, see $OUT/$r.log"
  echo "   $(( $(date +%s) - start )) s, $(grep -o 'Scanned [0-9]* files.*' "$OUT/$r.log" | tail -1)"
done
