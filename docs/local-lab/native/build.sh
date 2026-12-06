#!/usr/bin/env bash
# Rebuild amd64-only Simpl images natively for arm64 and load them into kind (local lab only).
# Published copies for colleagues: native/push-ghcr.sh → ghcr.io/ma3u/simpl-local/ (native/README.md).
#   local-lab/native/build.sh [image:tag...]   (default: every image listed in native-images.yaml)
# Result: docker.io/simpl-local/<name>:<tag>-arm64, on the arm64 build of the same base.
#   eclipse-temurin:<JAVA_VERSION>-jdk-alpine + user 1001 + /app.jar  -> Dockerfile
#   the federated catalogue's layout                                    -> catalogue.Dockerfile
#   any other Temurin-based layout (the data services)                   -> rebase.py (copies the image's own layers)
#   EJBCA, nginx and Node front ends                                     -> rebase.py with the base named in rebase_args
set -euo pipefail
cd "$(dirname "$0")"
[ $# -gt 0 ] || set -- $(sed -n "s/^ *'\([^' ]*\/[^' ]*\)',\{0,1\}$/\1/p" native-images.yaml)

# images that are not built on Temurin: the base they were built FROM and what rebase.py needs on top
# (bases from public.ecr.aws, the Docker Hub mirror there, to spare Docker Hub's pull limit; rebase.py checks
# that the base matches the image). Update the base tag when Simpl bumps the image.
rebase_args() {
  case ${1##*/} in
    ejbca-ce:8.2.0.1)   # Keyfactor's own base, rebuilt for arm64 (ejbca-base.Dockerfile)
      docker build -q --platform linux/arm64 -t simpl-local/ejbca-base:8.2.0.1-arm64 -f ejbca-base.Dockerfile . >/dev/null
      echo "--skip 1 --onto simpl-local/ejbca-base:8.2.0.1-arm64 --allow-x86 /modules/system/layers/base/" ;;
    schema-manager-fe:1.8.0|vocabulary-manager-fe:1.4.0)
      echo "--base public.ecr.aws/nginx/nginx-unprivileged:1.31.5" ;;
    simpl-files:1.4.0)
      echo "--base public.ecr.aws/nginx/nginx-unprivileged:1.31.2-alpine-perl" ;;
    sd-tooling-fe:1.17.1|catalogue-client-fe:2.10.1)   # plus the arm64 builds of their native npm packages
      echo "--base public.ecr.aws/docker/library/node:22.23.3-bookworm --allow-x86 node_modules/ --post node-arm64.sh" ;;
    consent-management-fe:1.0.2|onboarding-fe:3.0.5|users-roles-fe:3.0.4|authentication-provider-fe:3.0.5|identity-provider-fe:3.0.8|security-attribute-provider-fe:3.0.2)
      # Docker Hardened Image nginx (needs `docker login dhi.io`). The tag was rebuilt with another layer layout
      # since, so --base can't match it: the 5 base layers are dropped and the app's own layers (web app, nginx
      # template) go on the arm64 build of the same tag (same nginx 1.31.10, Alpine 3.24, user 65532)
      docker pull -q --platform linux/arm64 dhi.io/nginx:1.31.10-alpine3.24 >/dev/null
      echo "--skip 5 --onto dhi.io/nginx:1.31.10-alpine3.24" ;;
  esac
}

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
  args=$(rebase_args "$src")
  if [ -n "$args" ]; then
    # shellcheck disable=SC2086   # args is a list of options
    ./rebase.py "$src" "$dst" $args >/dev/null || { echo "skip $src (rebase.py could not rebuild it)" >&2; continue; }
    kind load docker-image "$dst" --name simpl >/dev/null
    echo "$src -> $dst (rebase.py $args)"
    continue
  fi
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
