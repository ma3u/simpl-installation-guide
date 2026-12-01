#!/usr/bin/env bash
# Builds the optimized Keycloak image and loads it into the kind node.
set -euo pipefail
cd "$(dirname "$0")"
IMG=simpl-local/keycloak:26.4-optimized
docker build -t "$IMG" .
kind load docker-image "$IMG" --name simpl
echo "loaded $IMG into kind"
