#!/usr/bin/env bash
# Prints every container image (containers and init containers) running in the given
# namespaces of a Simpl-Open installation, one per line, sorted. Use it to refresh
# security/images-<version>.txt after a release has been deployed.
# Usage: security/list-images.sh [namespace ...]   (default: common common-vswh authority provider consumer)
set -euo pipefail
ns=("$@"); [ ${#ns[@]} -eq 0 ] && ns=(common common-vswh authority provider consumer)
for n in "${ns[@]}"; do
  kubectl -n "$n" get pods -o json 2>/dev/null |
    jq -r '.items[] | (.spec.containers[], (.spec.initContainers // [])[]) | .image'
done | sort -u
