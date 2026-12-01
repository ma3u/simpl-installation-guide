#!/usr/bin/env bash
# Vulnerability scan of all container images of a Simpl-Open release.
#
# Reads an image list (one reference per line), scans each image with Trivy straight from
# its registry as linux/amd64 (OS packages + Java/Node/Python/Go libraries), and writes
#   <out>/json/<image>.json     Trivy results, HIGH and CRITICAL
#   <out>/sbom/<image>.cdx.json CycloneDX SBOM (with --sbom)
#   <out>/summary.tsv           image, critical, high, fixable
# Exit code 2 when --fail-on-critical is set and at least one CRITICAL finding has a fix.
#
# Usage: security/scan-images.sh [-i security/images-4.1.txt] [-o scan-results] [-p 3]
#                                [--sbom] [--fail-on-critical]
# Needs: trivy >= 0.60, jq. Trivy DBs are downloaded once (or use --skip-db-update offline).
set -uo pipefail
LIST=security/images-4.1.txt; OUT=scan-results; P=3; SBOM=false; FAIL=false
while [ $# -gt 0 ]; do
  case $1 in
    -i) LIST=$2; shift ;; -o) OUT=$2; shift ;; -p) P=$2; shift ;;
    --sbom) SBOM=true ;; --fail-on-critical) FAIL=true ;;
    *) echo "unknown option $1" >&2; exit 1 ;;
  esac; shift
done
mkdir -p "$OUT/json" "$OUT/sbom"
trivy image --download-db-only --quiet && trivy image --download-java-db-only --quiet
export OUT SBOM
scan_one() {
  img=$1; safe=$(echo "$img" | tr '/:@' '___')
  # in-memory layer cache: parallel Trivy runs must not share the file cache (lock errors)
  common=(--image-src remote --platform linux/amd64 --cache-backend memory --skip-db-update
          --skip-java-db-update --quiet --timeout 20m)
  if trivy image "${common[@]}" --scanners vuln --severity HIGH,CRITICAL --format json \
       -o "$OUT/json/$safe.json" "$img" 2>>"$OUT/errors.log"; then
    $SBOM && trivy image "${common[@]}" --format cyclonedx -o "$OUT/sbom/$safe.cdx.json" "$img" 2>>"$OUT/errors.log"
    echo "ok   $img"
  else
    echo "FAIL $img"; rm -f "$OUT/json/$safe.json"
  fi
}
export -f scan_one
grep -vE '^\s*(#|$)' "$LIST" | xargs -P "$P" -I{} bash -c 'scan_one "$@"' _ {}

for f in "$OUT"/json/*.json; do
  jq -r '[.ArtifactName,
          ([.Results[]?.Vulnerabilities[]? | select(.Severity=="CRITICAL")] | length),
          ([.Results[]?.Vulnerabilities[]? | select(.Severity=="HIGH")] | length),
          ([.Results[]?.Vulnerabilities[]? | select((.FixedVersion // "") != "")] | length)] | @tsv' "$f"
done | sort -t$'\t' -k2,2nr -k3,3nr > "$OUT/summary.tsv"
awk -F'\t' '{c+=$2; h+=$3; f+=$4} END{printf "images=%d critical=%d high=%d fixable=%d\n", NR, c, h, f}' "$OUT/summary.tsv"

if $FAIL; then
  n=$(jq -s '[.[].Results[]?.Vulnerabilities[]? | select(.Severity=="CRITICAL" and (.FixedVersion // "") != "")] | length' "$OUT"/json/*.json)
  [ "$n" -gt 0 ] && { echo "FAIL: $n CRITICAL findings with an available fix"; exit 2; }
fi
exit 0
