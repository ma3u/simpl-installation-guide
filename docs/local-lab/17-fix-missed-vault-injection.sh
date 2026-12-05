#!/usr/bin/env bash
# Recreate pods that reference "vault:" secrets but were created while the bank-vaults
# webhook was unavailable (failurePolicy: Ignore lets them through unmutated, so they
# start with literal "vault:..." strings as passwords).
# Usage: ./17-fix-missed-vault-injection.sh [--apply]
set -uo pipefail
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
for ns in common authority provider consumer; do
  k -n $ns get pods -o json | jq -c '.items[] | select(.status.phase!="Succeeded")' | while read -r pod; do
    name=$(echo "$pod" | jq -r .metadata.name)
    injected=$(echo "$pod" | jq '[.spec.initContainers[]?.name] | any(test("vault"))')
    [ "$injected" = true ] && continue
    refs=$(echo "$pod" | jq '[.spec.containers[].env[]?.value // "" | select(startswith("vault:"))] | length')
    for cm in $(echo "$pod" | jq -r '.spec.containers[].envFrom[]?.configMapRef.name // empty'); do
      refs=$((refs + $(k -n $ns get cm "$cm" -o json 2>/dev/null | jq '[.data // {} | .[] | select(startswith("vault:"))] | length')))
    done
    [ "$refs" -gt 0 ] || continue
    echo "$ns/$name: $refs vault refs, not injected"
    [ "${1:-}" = "--apply" ] && k -n $ns delete pod "$name" --wait=false >/dev/null
  done
done
