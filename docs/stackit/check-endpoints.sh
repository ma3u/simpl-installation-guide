#!/usr/bin/env bash
# Checks every public Ingress host of the STACKIT install from outside: DNS, a publicly trusted
# certificate (curl verifies it against the system CAs) and an HTTP answer. Passthrough ingresses
# (Kafka) are checked for a TLS handshake only.
#   ./check-endpoints.sh                  # STACKIT (public DNS 1.1.1.1, Let's Encrypt)
#   TARGET=local ./check-endpoints.sh     # local lab (simpl.test via the lab resolver, local CA in the keychain)
set -uo pipefail
cd "$(dirname "$0")"
if [ "${TARGET:-stackit}" = local ]; then KCTX=kind-simpl; DNS=; else . ./env.sh; DNS=@1.1.1.1; fi
kubectl --context "$KCTX" get ingress -A -o json | jq -r '.items[] | .metadata.namespace as $n |
  (.metadata.annotations["nginx.ingress.kubernetes.io/ssl-passthrough"] // "false") as $pt |
  .spec.rules[] | .host as $h | (.http.paths // [{path:"/"}])[] | "\($n)\t\($h)\t\(.path // "/")\t\($pt)"' | sort -u |
while IFS=$'\t' read -r ns host path pt; do
  if [ -n "$DNS" ]; then ip=$(dig +short "$host" $DNS | tail -1)
  else ip=$(dscacheutil -q host -a name "$host" | awk '/^ip_address/{print $2; exit}'); fi  # macOS resolver (/etc/resolver)
  if [ "$pt" = true ]; then
    tls=$(echo | openssl s_client -connect "$host:443" -servername "$host" 2>/dev/null | grep -c 'BEGIN CERTIFICATE')
    printf '%s\t%s\t%s\t%s\t%s\n' "$ns" "$host" "${ip:-NO-DNS}" "passthrough" "$([ "$tls" -gt 0 ] && echo tls-ok || echo tls-FAIL)"
    continue
  fi
  p=${path%%(*}; p=${p%/}; url="https://$host${p:-/}"
  r=$(curl -s -o /dev/null -w '%{http_code} %{ssl_verify_result}' --max-time 20 "$url")
  printf '%s\t%s\t%s\t%s\t%s\n' "$ns" "$url" "${ip:-NO-DNS}" "${r% *}" "$([ "${r#* }" = 0 ] && echo cert-ok || echo cert-FAIL)"
done
