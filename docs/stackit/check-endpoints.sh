#!/usr/bin/env bash
# Checks every public Ingress host of the STACKIT install from outside: DNS, a publicly trusted
# certificate (curl verifies it against the system CAs) and an HTTP answer. Passthrough ingresses
# (Kafka) are checked for a TLS handshake only.
set -uo pipefail
cd "$(dirname "$0")"; . ./env.sh
kubectl --context "$KCTX" get ingress -A -o json | jq -r '.items[] | .metadata.namespace as $n |
  (.metadata.annotations["nginx.ingress.kubernetes.io/ssl-passthrough"] // "false") as $pt |
  .spec.rules[] | .host as $h | (.http.paths // [{path:"/"}])[] | "\($n)\t\($h)\t\(.path // "/")\t\($pt)"' | sort -u |
while IFS=$'\t' read -r ns host path pt; do
  ip=$(dig +short "$host" @1.1.1.1 | tail -1)
  if [ "$pt" = true ]; then
    tls=$(echo | openssl s_client -connect "$host:443" -servername "$host" 2>/dev/null | grep -c 'BEGIN CERTIFICATE')
    printf '%s\t%s\t%s\t%s\t%s\n' "$ns" "$host" "${ip:-NO-DNS}" "passthrough" "$([ "$tls" -gt 0 ] && echo tls-ok || echo tls-FAIL)"
    continue
  fi
  p=${path%%(*}; p=${p%/}; url="https://$host${p:-/}"
  r=$(curl -s -o /dev/null -w '%{http_code} %{ssl_verify_result}' --max-time 20 "$url")
  printf '%s\t%s\t%s\t%s\t%s\n' "$ns" "$url" "${ip:-NO-DNS}" "${r% *}" "$([ "${r#* }" = 0 ] && echo cert-ok || echo cert-FAIL)"
done
