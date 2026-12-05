#!/usr/bin/env bash
# Vulnerability scan of every image running in the Simpl namespaces of the local kind cluster.
# Trivy reads each image straight from its registry as linux/amd64 (what production runs).
# (kind discards compressed layers after unpacking, so images can't be exported from the node.)
# Scans OS packages and Java/Node/Python/Go libraries; severities HIGH and CRITICAL.
# Usage: ./scan-images.sh <workdir> [parallel=3]      results: <workdir>/json/*.json
set -uo pipefail
W=${1:?workdir}; P=${2:-3}; mkdir -p "$W/json"
for ns in common common-vswh authority provider consumer; do
  kubectl --context kind-simpl -n $ns get pods -o json 2>/dev/null |
    jq -r '.items[] | (.spec.containers[], (.spec.initContainers // [])[]) | .image'
done | sort -u > "$W/images.txt"
export W
scan_one() {
  img=$1; safe=$(echo "$img" | tr '/:@' '___')
  [ -s "$W/json/$safe.json" ] && return 0
  if trivy image --image-src remote --platform linux/amd64 --scanners vuln --severity HIGH,CRITICAL \
       --skip-db-update --skip-java-db-update --cache-backend memory --quiet --timeout 20m --format json \
       -o "$W/json/$safe.json" "$img" 2>>"$W/errors.log"; then
    echo "ok   $img"
  else
    echo "FAIL $img"; rm -f "$W/json/$safe.json"
  fi
}
export -f scan_one
xargs -P "$P" -I{} bash -c 'scan_one "$@"' _ {} < "$W/images.txt"
echo "scan finished: $(ls "$W/json" | wc -l | tr -d ' ') of $(wc -l < "$W/images.txt" | tr -d ' ') images"
