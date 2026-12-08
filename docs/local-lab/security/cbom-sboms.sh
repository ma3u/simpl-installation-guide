#!/usr/bin/env bash
# CycloneDX SBOM for every image the lab's workloads reference (CBOM roadmap A2), as the source for the crypto
# libraries in the CBOM (Bouncy Castle, nimbus-jose-jwt, Tink, OpenSSL, JDK, ...). Includes the paused data services:
# the image list comes from the Deployment/StatefulSet/DaemonSet/CronJob specs (official amd64 references), not from
# running pods. Existing SBOMs are kept (cache), so a rerun only scans new image tags.
#
#   local-lab/security/cbom-sboms.sh [out-dir]     # default ~/.cache/simpl-cbom/sbom, needs trivy and kubectl
#   CONTEXT=kind-simpl  P=3  (parallel scans)
set -uo pipefail
OUT=${1:-$HOME/.cache/simpl-cbom/sbom}; CONTEXT=${CONTEXT:-kind-simpl}; P=${P:-3}
mkdir -p "$OUT"
kubectl --context "$CONTEXT" get deploy,sts,ds,cronjob -A -o jsonpath='{range .items[*]}{range .spec.template.spec.containers[*]}{.image}{"\n"}{end}{range .spec.template.spec.initContainers[*]}{.image}{"\n"}{end}{range .spec.jobTemplate.spec.template.spec.containers[*]}{.image}{"\n"}{end}{end}' \
  | grep -v '^$' | sort -u > "$OUT/images.txt"
echo "$(wc -l < "$OUT/images.txt" | tr -d ' ') images in $OUT/images.txt"
trivy image --download-java-db-only --quiet 2>/dev/null || true
export OUT
one() {
  img=$1; safe=$(echo "$img" | tr '/:@' '___')
  [ -s "$OUT/$safe.cdx.json" ] && { echo "cached $img"; return; }
  if trivy image --image-src remote,docker --platform linux/amd64 --cache-backend memory --skip-db-update --quiet \
       --timeout 20m --format cyclonedx -o "$OUT/$safe.cdx.json.tmp" "$img" 2>>"$OUT/errors.log"; then
    mv "$OUT/$safe.cdx.json.tmp" "$OUT/$safe.cdx.json"; echo "ok     $img"
  else
    rm -f "$OUT/$safe.cdx.json.tmp"; echo "FAIL   $img"
  fi
}
export -f one
xargs -P "$P" -I{} bash -c 'one "$@"' _ {} < "$OUT/images.txt"
