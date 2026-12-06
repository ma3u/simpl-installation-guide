#!/usr/bin/env bash
# Rebuild amd64-only Simpl images natively for arm64 and load them into kind (local lab only, never pushed).
#   local-lab/native/build.sh [image:tag...]   (default: every image listed in native-images.yaml)
# Result: docker.io/simpl-local/<name>:<tag>-arm64. Only for images built as eclipse-temurin:<JAVA_VERSION>-jdk-alpine
# + user 1001 + /app.jar (checked below); the arm64 copy uses the same Temurin build.
set -euo pipefail
cd "$(dirname "$0")"
[ $# -gt 0 ] || set -- $(sed -n "s/^ *'\(code\.europa\.eu[^']*\)',\{0,1\}$/\1/p" native-images.yaml)
for src in "$@"; do
  docker pull -q --platform linux/amd64 "$src" >/dev/null
  java=$(docker image inspect "$src" -f '{{range .Config.Env}}{{println .}}{{end}}' | sed -n 's/^JAVA_VERSION=//p')
  ep=$(docker image inspect "$src" -f '{{json .Config.Entrypoint}}')
  alpine=$(docker history --no-trunc --format '{{.CreatedBy}}' "$src" | grep -c 'alpine-minirootfs' || true)
  [[ $java == jdk-21.* ]] && [ "$alpine" = 1 ] && [ "$ep" = '["java","-jar","/app.jar"]' ] \
    || { echo "skip $src: JAVA_VERSION=$java alpine=$alpine entrypoint=$ep (not the expected layout)" >&2; continue; }
  base="eclipse-temurin:$(echo "${java#jdk-}" | tr + _)-jdk-alpine"
  name=${src##*/}; dst="docker.io/simpl-local/${name%%:*}:${name##*:}-arm64"
  docker build -q --platform linux/arm64 --build-arg SRC="$src" --build-arg BASE="$base" -t "$dst" . >/dev/null
  kind load docker-image "$dst" --name simpl >/dev/null
  echo "$src -> $dst"
done
