#!/usr/bin/env bash
# Maintainer only: publishes the lab's native arm64 images (built by build.sh and ../keycloak-optimized/build.sh)
# to ghcr.io/ma3u/simpl-local/, so colleagues can pull them with pull-ghcr.sh. See README.md in this folder.
# Needs: docker login ghcr.io with a token that has write:packages, for example
#   gh auth token | docker login ghcr.io -u <your GitHub user> --password-stdin
# New packages start private: switch each to public once in its package settings on GitHub.
#   native/push-ghcr.sh                      # every local simpl-local/* image
#   native/push-ghcr.sh simpl-local/users-roles-be:3.0.4-arm64
set -euo pipefail
REGISTRY=${REGISTRY:-ghcr.io/ma3u}
SRC_URL=https://github.com/ma3u/simpl-installation-guide
[ $# -gt 0 ] || set -- $(docker images --format '{{.Repository}}:{{.Tag}}' | grep '^simpl-local/' | sort)
for img in "$@"; do
  arch=$(docker image inspect -f '{{.Architecture}}' "$img")
  [ "$arch" = arm64 ] || { echo "skip $img: architecture $arch, not arm64" >&2; continue; }
  case $img in
    simpl-local/keycloak:*) desc="Keycloak with the Simpl providers baked in (kc.sh build), for start --optimized. Local Simpl-Open lab, arm64." ;;
    simpl-local/ejbca-ce:*) desc="Official EJBCA CE ${img##*:} layers (Keyfactor) on an arm64 rebuild of its AlmaLinux 8.8 / Java 11 base. Local Simpl-Open lab on Apple Silicon only." ;;
    simpl-local/dagster-celery-k8s:*) desc="Dagster ${img##*:} (dagster/dagster-celery-k8s, webserver and daemon): the official image's exact package versions installed on the arm64 build of its Python base. Local Simpl-Open lab on Apple Silicon only." ;;
    simpl-local/template-code-location-utils:*|simpl-local/dagster-workflow-template:*|simpl-local/semaphoreui-deployer-service-chart:*)
      desc="Official Simpl-Open Dagster code location ${img#simpl-local/}: its own files and build steps, uv.lock installed again on the arm64 build of its Python base. Local lab on Apple Silicon only." ;;
    simpl-local/*-fe:*|simpl-local/simpl-files:*) desc="Official Simpl-Open front end ${img#simpl-local/} on the arm64 build of its nginx or Node base. Local lab on Apple Silicon only." ;;
    *) desc="Official Simpl-Open jar of ${img#simpl-local/} rebased onto the arm64 Temurin image. Local lab on Apple Silicon only." ;;
  esac
  dst="$REGISTRY/$img"
  # the source label links the package to the repository on GitHub
  printf 'FROM %s\n' "$img" | docker build -q --platform linux/arm64 \
    --label "org.opencontainers.image.source=$SRC_URL" \
    --label "org.opencontainers.image.description=$desc" -t "$dst" - >/dev/null
  docker push -q "$dst"
  echo "pushed $dst"
done
