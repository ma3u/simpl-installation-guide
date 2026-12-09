#!/usr/bin/env bash
# Roadmap A6: scan lab images with CBOMkit-theia (https://github.com/cbomkit/cbomkit-theia) and summarise what it finds
# next to our live-lab CBOM (cbom-theia-summary.py). See CBOM-A6-THEIA.md for the results.
#
#   local-lab/security/cbom-theia.sh <out-dir> [image ...]     # default: the image set below
#
# Needs: the cbomkit-theia binary (CBOMKIT_THEIA, default: cbomkit-theia on PATH; build: go build in a clone of
# the v1.2.0 tag) and docker with the images present (docker pull, or `docker save` out of the kind node).
# Writes <out-dir>/<name>.cdx.json and <name>.log per image. Theia's "secrets" plugin reports where it found
# something; cbom-theia-summary.py prints only locations and types, never values.
set -uo pipefail
OUT=${1:?usage: cbom-theia.sh <out-dir> [image ...]}; shift
THEIA=${CBOMKIT_THEIA:-cbomkit-theia}
IMAGES=("$@")
[ ${#IMAGES[@]} -gt 0 ] || IMAGES=(
  simpl-local/tier-2-gateway:3.0.7-arm64           # tier-2 mTLS gateway, JDK 21
  simpl-local/tier-2-gateway:3.0.7-arm64-jdk25     # the same on JDK 25.0.5 (PQC-TIER2-JDK25.md)
  simpl-local/authentication-provider-be:3.0.7-arm64
  simpl-local/users-roles-be:3.0.4-arm64
  simpl-local/signer-service-be:1.6.0-arm64
  simpl-local/wallet-service-be:1.3.0-arm64
  simpl-local/edc-connector-adapter-be:1.19.2-arm64
  simpl-local/ejbca-ce:8.2.0.1-arm64
  simpl-local/keycloak:26.4-optimized
  simpl-local/onboarding-fe:3.0.5-arm64            # Angular front end on nginx
  registry.k8s.io/ingress-nginx/controller:v1.15.1
  quay.io/openbao/openbao:2.7.3
  quay.io/strimzi/kafka:1.3.1-kafka-4.2.1
  ghcr.io/zalando/spilo-18:4.1-p2                  # PostgreSQL
  redis:7.2
)
mkdir -p "$OUT"
# theia writes its config to $HOME/.cbomkit-theia; keep it out of the real home directory
export HOME="$OUT/.home"; mkdir -p "$HOME"
for img in "${IMAGES[@]}"; do
  name=$(basename "${img%%@*}" | tr ':' '_')
  if ! docker image inspect "$img" >/dev/null 2>&1; then echo "skip $img (not in docker; docker pull it first)"; continue; fi
  start=$(date +%s)
  "$THEIA" image "$img" > "$OUT/$name.cdx.json" 2> "$OUT/$name.log"; rc=$?
  echo "$name: exit $rc, $(( $(date +%s) - start )) s"
done
