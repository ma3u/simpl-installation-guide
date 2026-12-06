#!/usr/bin/env bash
# Pulls the native arm64 images of the local lab from ghcr.io and loads them into kind, instead of building them
# with build.sh. Apple Silicon only. The images are public: no login needed. See README.md in this folder.
#   native/pull-ghcr.sh                                     # every image in native-images.yaml + the optimised Keycloak
#   KIND_CLUSTER=simpl REGISTRY=ghcr.io/ma3u native/pull-ghcr.sh
set -euo pipefail
cd "$(dirname "$0")"
REGISTRY=${REGISTRY:-ghcr.io/ma3u}
KIND_CLUSTER=${KIND_CLUSTER:-simpl}
[ "$(uname -m)" = arm64 ] || { echo "not Apple Silicon (uname -m = $(uname -m)): the lab uses the official amd64 images" >&2; exit 1; }
images=()
for src in $(sed -n "s/^ *'\(code\.europa\.eu[^']*\)',\{0,1\}$/\1/p" native-images.yaml); do
  name=${src##*/}; images+=("simpl-local/${name%%:*}:${name##*:}-arm64")
done
images+=("simpl-local/keycloak:26.4-optimized")
for img in "${images[@]}"; do
  docker pull -q --platform linux/arm64 "$REGISTRY/$img" >/dev/null
  docker tag "$REGISTRY/$img" "$img"
  kind load docker-image "$img" --name "$KIND_CLUSTER" >/dev/null
  echo "loaded $img"
done
