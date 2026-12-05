#!/usr/bin/env bash
# Checks every Ingress endpoint of the local Simpl-Open lab from this Mac, the way a browser
# reaches it: macOS DNS (/etc/resolver/simpl.test) -> simpl-ingress-443 -> ingress-nginx ->
# service. Verifies TLS against the local CA and reports HTTP status, time and whether the
# backing service has ready pods. Also checks the tier-2 gateway names inside the cluster.
# Usage: ./check-endpoints.sh
set -uo pipefail
cd "$(dirname "$0")"
k() { kubectl --context kind-simpl "$@"; }
CA=simpl-root-ca.crt
printf '%-6s %-5s %-6s %-5s %-62s %s\n' RESULT HTTP TIME TLS URL "BACKEND (ready pods)"
k get ingress -A -o json | jq -r '.items[] | .metadata.namespace as $ns | .spec.rules[] | .host as $h |
    .http.paths[] | [$ns, $h, .path, .backend.service.name] | @tsv' | sort -u |
while IFS=$'\t' read -r ns host path svc; do
  p=${path%%(*}; p=${p%%\$*}; [ -z "$p" ] && p=/          # regex paths: test their literal prefix
  url="https://$host$p"
  if [[ $host == kafka* ]]; then                     # Kafka listener behind TLS passthrough (not HTTP)
    iss=$(echo | openssl s_client -connect 127.0.0.1:443 -servername "$host" 2>/dev/null | openssl x509 -noout -issuer 2>/dev/null | sed 's/.*CN *= *//')
    [ -n "$iss" ] && r=OK || r=DOWN
    printf '%-6s %-5s %-6s %-5s %-62s %s\n' "$r" "TLS" "-" "kafka" "tls://$host:443 (cert: ${iss:-none})" "$ns/$svc"
    continue
  fi
  ip=$(dscacheutil -q host -a name "$host" | awk '/ip_address/{print $2; exit}')
  ready=$(k -n "$ns" get endpointslices -l kubernetes.io/service-name="$svc" -o json 2>/dev/null |
          jq '[.items[].endpoints[]? | select(.conditions.ready)] | length')
  out=$(curl -s -o /dev/null --max-time 20 --cacert "$CA" -w '%{http_code} %{time_total} %{ssl_verify_result}' "$url")
  read -r code t tls <<<"$out"
  if [ -z "$ip" ]; then r=NODNS
  elif [ "$code" = 000 ]; then r=DOWN
  elif [ "$code" -ge 500 ]; then r=ERROR
  elif [ "$code" = 404 ]; then r=404
  else r=OK; fi
  [ "$tls" = 0 ] && tls=ok || tls=FAIL
  printf '%-6s %-5s %-6.2f %-5s %-62s %s (%s)\n' "$r" "$code" "$t" "$tls" "$url" "$ns/$svc" "${ready:-?}"
done
echo
echo "Tier-2 gateways (resolved and connected from a pod inside the cluster):"
names=""; for ns in authority provider consumer; do
  n=$(k -n $ns get svc tier2-gateway -o jsonpath='{.metadata.annotations.external-dns\.alpha\.kubernetes\.io/hostname}' 2>/dev/null) || true
  ip=$(k -n $ns get svc tier2-gateway -o jsonpath='{.status.loadBalancer.ingress[0].ip}' 2>/dev/null) || true
  [ -n "$n" ] && names="$names $n:$ip"
done
k -n default delete pod t2-endpoint-check --ignore-not-found >/dev/null
k -n default run t2-endpoint-check --image=curlimages/curl:8.11.1 --restart=Never --command -- sh -c "
  for e in $names; do n=\${e%%:*}; want=\${e##*:}
    got=\$(nslookup \$n 2>/dev/null | awk '/^Address/ && !/#/ {print \$2}' | tail -1)
    tls=\$(curl -sk -o /dev/null -w '%{http_code}' --max-time 15 https://\$n/ ; echo \" exit \$?\")
    [ \"\$got\" = \"\$want\" ] && r=OK || r=WRONG-DNS
    echo \"  \$r  \$n -> \$got (LB \$want), https: \$tls\"
  done" >/dev/null
k -n default wait pod/t2-endpoint-check --for=jsonpath='{.status.phase}'=Succeeded --timeout=120s >/dev/null 2>&1
k -n default logs t2-endpoint-check; k -n default delete pod t2-endpoint-check --wait=false >/dev/null
