#!/usr/bin/env bash
# Crypto hardening of the local lab, roadmap steps B3 and B4 (security/PQC-ROADMAP.md). Idempotent.
#   B3  PostgreSQL: ssl_ciphers without 3DES and MEDIUM ciphers (ALTER SYSTEM + reload; the Zalando CR and
#       Argo CD stay untouched). Affects TLS 1.2 only; all lab sessions use TLS 1.3.
#   B4  Keycloak, every realm of the authority, provider and consumer instance:
#       - PKCE S256 required for public browser clients (standard flow): `pkce.code.challenge.method=S256`.
#         Simpl's front ends use keycloak-js, which sends S256 by default; Bruno's password grant has no PKCE.
#       - realm AES key 256 bit (aes-generated secretSize 32; Keycloak's default is 16 = AES-128). The key is
#         regenerated, so open sessions may have to log in again.
#       RSA1_5 is removed at build time instead (keycloak-optimized/Dockerfile, KC_SPI_CEKMANAGEMENT__RSA1_5__ENABLED).
#       Keycloak advertises PKCE "plain" in its discovery document in any case; it is refused per client.
#
#   local-lab/35-crypto-hardening.sh            # apply
#   CHECK=1 local-lab/35-crypto-hardening.sh    # only show the current state
set -euo pipefail
CTX=${CTX:-kind-simpl}
k() { kubectl --context "$CTX" "$@"; }
CHECK=${CHECK:-0}
CIPHERS='HIGH:!aNULL:!MEDIUM:!3DES'

echo "== B3 PostgreSQL (common/pg-cluster-0)"
psql() { k -n common exec pg-cluster-0 -c postgres -- psql -U postgres -Atc "$1"; }
cur=$(psql "show ssl_ciphers")
echo "   ssl_ciphers: $cur"
if [ "$CHECK" = 0 ] && [ "$cur" != "$CIPHERS" ]; then
  psql "alter system set ssl_ciphers = '$CIPHERS'" >/dev/null
  psql "select pg_reload_conf()" >/dev/null
  echo "   -> $(psql "show ssl_ciphers")"
fi

echo "== B4 Keycloak realms"
port=18090
for ns in authority provider consumer; do
  port=$((port + 1))
  kubectl --context "$CTX" -n "$ns" port-forward svc/keycloak "$port:80" >/dev/null 2>&1 & pf=$!   # kubectl itself, so kill $pf ends it
  until curl -s -o /dev/null "localhost:$port/realms/master"; do sleep 1; done
  pw=$(k -n "$ns" get secret keycloak -o jsonpath='{.data.admin-password}' | base64 -d)
  t=$(curl -s "localhost:$port/realms/master/protocol/openid-connect/token" -d grant_type=password -d client_id=admin-cli \
        -d username=admin --data-urlencode "password=$pw" | jq -r .access_token)
  [ -n "$t" ] && [ "$t" != null ] || { echo "   $ns: no admin token"; kill $pf; wait $pf 2>/dev/null || true; continue; }
  api() { curl -sf -H "Authorization: Bearer $t" -H 'Content-Type: application/json' "$@"; }
  base="localhost:$port/admin/realms"
  for r in $(api "$base" | jq -r '.[].realm'); do
    # PKCE S256 for public browser clients
    api "$base/$r/clients" | jq -c '.[] | select(.publicClient and .standardFlowEnabled and (.bearerOnly|not))' |
    while read -r c; do
      id=$(jq -r .id <<<"$c"); cid=$(jq -r .clientId <<<"$c"); m=$(jq -r '.attributes["pkce.code.challenge.method"] // "-"' <<<"$c")
      if [ "$m" != S256 ] && [ "$CHECK" = 0 ]; then
        api -X PUT "$base/$r/clients/$id" -d "$(jq -c '.attributes["pkce.code.challenge.method"]="S256"' <<<"$c")" >/dev/null
        m="S256 (set)"
      fi
      echo "   $ns/$r client $cid: PKCE $m"
    done
    # AES realm key 256 bit
    api "$base/$r/components?type=org.keycloak.keys.KeyProvider" | jq -c '.[] | select(.providerId=="aes-generated")' |
    while read -r c; do
      size=$(jq -r '.config.secretSize[0] // "16"' <<<"$c")
      if [ "$size" != 32 ] && [ "$CHECK" = 0 ]; then
        api -X PUT "$base/$r/components/$(jq -r .id <<<"$c")" -d "$(jq -c '.config.secretSize=["32"]' <<<"$c")" >/dev/null
        size="32 (set)"
      fi
      echo "   $ns/$r aes-generated: $size bytes"
    done
  done
  kill $pf; wait $pf 2>/dev/null || true
done
