#!/usr/bin/env bash
# Rebuild amd64-only Simpl images natively for arm64 and load them into kind (local lab only).
# Published copies for colleagues: native/push-ghcr.sh → ghcr.io/ma3u/simpl-local/ (native/README.md).
#   local-lab/native/build.sh [image:tag...]   (default: every image listed in native-images.yaml)
# Result: docker.io/simpl-local/<name>:<tag>-arm64, on the same Temurin build for arm64.
#   eclipse-temurin:<JAVA_VERSION>-jdk-alpine + user 1001 + /app.jar  -> Dockerfile
#   the federated catalogue's layout                                    -> catalogue.Dockerfile
#   any other Temurin-based layout (the data services)                   -> rebase.py (copies the image's own layers)
set -euo pipefail
cd "$(dirname "$0")"
[ $# -gt 0 ] || set -- $(sed -n "s/^ *'\(code\.europa\.eu[^']*\)',\{0,1\}$/\1/p" native-images.yaml)
for src in "$@"; do
  docker pull -q --platform linux/amd64 "$src" >/dev/null
  java=$(docker image inspect "$src" -f '{{range .Config.Env}}{{println .}}{{end}}' | sed -n 's/^JAVA_VERSION=//p')
  ep=$(docker image inspect "$src" -f '{{json .Config.Entrypoint}}')
  alpine=$(docker history --no-trunc --format '{{.CreatedBy}}' "$src" | grep -c 'alpine-minirootfs' || true)
  case $ep in   # which Dockerfile rebuilds this layout
    '["java","-jar","/app.jar"]') df=Dockerfile ;;
    '["java","-jar","/fc-service-server.jar"]') df=catalogue.Dockerfile ;;
    *) df= ;;
  esac
  name=${src##*/}; dst="docker.io/simpl-local/${name%%:*}:${name##*:}-arm64"
  if ! { [[ $java == jdk-21.* ]] && [ "$alpine" = 1 ] && [ -n "$df" ]; }; then
    # other layouts (data services): rebuild from the image's own history on the matching arm64 Temurin base
    ./rebase.py "$src" "$dst" >/dev/null || { echo "skip $src (rebase.py could not rebuild it)" >&2; continue; }
    kind load docker-image "$dst" --name simpl >/dev/null
    echo "$src -> $dst (rebase.py)"
    continue
  fi
  base="eclipse-temurin:$(echo "${java#jdk-}" | tr + _)-jdk-alpine"
  docker build -q --platform linux/arm64 --build-arg SRC="$src" --build-arg BASE="$base" -f "$df" -t "$dst" . >/dev/null
  kind load docker-image "$dst" --name simpl >/dev/null
  echo "$src -> $dst"
done
