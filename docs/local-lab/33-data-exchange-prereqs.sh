#!/usr/bin/env bash
# One-time preparation so that a data offering can be published, found, contracted and transferred on a fresh
# Simpl-Open 4.1 install (Bruno folder 06-Data-exchange). Idempotent; prints no secrets.
#
#   1. VC issuer test identity for actor_1 (32-vc-issuer-test-identity.sh, finding L51)
#   2. Federated catalogue ontology fix (finding L52): the official ontology (sdtooling-sd-schemas >= v1.15.0)
#      declares simpl:hash, hashAlgorithm, documentId, documentName, mediaType, slaInformationPoint and targetUsers
#      several times with different rdfs:domain values. The catalogue keeps only the last domain, so every offering
#      with a licence (always hashed) fails with 422 "Expected domain: ...#SlaAgreements". The fix removes rdfs:domain
#      from exactly these properties; the original is saved next to this script (.state-<domain>/) for a rollback.
#   3. A sample object (simpl-sample.csv) in the Provider bucket, read by the Provider EDC (MinIO S3 template 5).
#
#   KCTX=<context> DOMAIN=<domainSuffix> S3_ENDPOINT=… S3_ACCESS_KEY=… S3_SECRET_KEY=… \
#   PROVIDER_BUCKET=… CONSUMER_BUCKET=… ./33-data-exchange-prereqs.sh
# Local defaults: kind-simpl, simpl.test, the lab's SeaweedFS (port-forward) and buckets simpl-provider-edc /
# simpl-consumer-edc.
set -euo pipefail
cd "$(dirname "$0")"
KCTX=${KCTX:-kind-simpl}; DOMAIN=${DOMAIN:-simpl.test}
k() { kubectl --context "$KCTX" "$@"; }
STATE=".state-$DOMAIN"; mkdir -p "$STATE"
W=$(mktemp -d); PIDS=(); trap 'kill "${PIDS[@]}" 2>/dev/null; rm -rf "$W"' EXIT
# A free local port per port-forward: a fixed port can already be held by another port-forward (e.g. to the
# other cluster), and the script would then silently read or change the wrong catalogue / bucket.
freeport() { python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'; }
pf() { # namespace service remote-port -> sets PORT; fails if the port-forward dies
  # kubectl itself in the background, not the function k: $! would be a bash subshell, and killing it on exit
  # left kubectl running (orphaned port-forwards, one pair per run)
  PORT=$(freeport); kubectl --context "$KCTX" -n "$1" port-forward "svc/$2" "$PORT:$3" >/dev/null 2>&1 & PIDS+=($!); disown
  for _ in $(seq 30); do kill -0 "${PIDS[${#PIDS[@]}-1]}" 2>/dev/null || { echo "port-forward to $KCTX $1/$2 failed" >&2; exit 1; }
    nc -z 127.0.0.1 "$PORT" 2>/dev/null && return 0; sleep 1; done
  echo "port-forward to $KCTX $1/$2 not ready" >&2; exit 1
}

# 1 ---------------------------------------------------------------------------------------------------------
KCTX=$KCTX ./32-vc-issuer-test-identity.sh provider consumer

# 2 ---------------------------------------------------------------------------------------------------------
PW=$(cat "${PWFILE:-.demo-user-password}")
TOKEN=$(curl -sS --fail "https://authority.be.authority.$DOMAIN/auth/realms/authority/protocol/openid-connect/token" \
  -d grant_type=password -d client_id=frontend-cli -d username=ga.manager --data-urlencode "password=$PW" | jq -r .access_token)
pf authority xsfc-service 8081; FC=http://127.0.0.1:$PORT
until curl -s -o /dev/null "$FC/schemas" -H "Authorization: Bearer $TOKEN"; do sleep 1; done
ONTO="$FC/schemas/$(python3 -c 'import urllib.parse;print(urllib.parse.quote("http://w3id.org/gaia-x/simpl#",safe=""))')"
curl -sS --fail "$ONTO" -H "Authorization: Bearer $TOKEN" -o "$W/ontology.ttl"
python3 -m venv "$W/venv" && "$W/venv/bin/pip" install -q rdflib >/dev/null 2>&1
FIXED=$("$W/venv/bin/python" - "$W/ontology.ttl" "$W/fixed.ttl" <<'EOF'
import sys
from rdflib import Graph, RDFS
g = Graph().parse(sys.argv[1])
multi = [p for p in set(g.subjects(RDFS.domain, None)) if len(list(g.objects(p, RDFS.domain))) > 1]
for p in multi:
    g.remove((p, RDFS.domain, None))
g.serialize(sys.argv[2], format="turtle")
print(" ".join(sorted(g.namespace_manager.normalizeUri(p) for p in multi)))
EOF
)
if [ -n "$FIXED" ]; then
  [ -f "$STATE/fc-ontology-original.ttl" ] || cp "$W/ontology.ttl" "$STATE/fc-ontology-original.ttl"
  curl -sS --fail -X PUT "$ONTO" -H "Authorization: Bearer $TOKEN" -H 'Content-Type: text/turtle' --data-binary @"$W/fixed.ttl" >/dev/null
  echo "catalogue ontology: rdfs:domain removed from $FIXED (original in $STATE/fc-ontology-original.ttl)"
else
  echo "catalogue ontology: no property with several domains (already fixed)"
fi

# 3 ---------------------------------------------------------------------------------------------------------
PB=${PROVIDER_BUCKET:-simpl-provider-edc}; CB=${CONSUMER_BUCKET:-simpl-consumer-edc}
if [ -z "${S3_ENDPOINT:-}" ]; then        # local lab: SeaweedFS inside the cluster
  pf s3 s3 8333
  S3_ENDPOINT=http://127.0.0.1:$PORT; S3_ACCESS_KEY=${S3_ACCESS_KEY:-simpladmin}; S3_SECRET_KEY=${S3_SECRET_KEY:-simpl-local-s3-secret}
fi
s3() { AWS_ACCESS_KEY_ID=$S3_ACCESS_KEY AWS_SECRET_ACCESS_KEY=$S3_SECRET_KEY AWS_DEFAULT_REGION=${S3_REGION:-eu01} \
       aws --endpoint-url "$S3_ENDPOINT" "$@"; }
for b in "$PB" "$CB"; do s3 s3api head-bucket --bucket "$b" >/dev/null 2>&1 || s3 s3 mb "s3://$b" >/dev/null; done
printf 'country,capital,population_millions\nBelgium,Brussels,11.8\nGermany,Berlin,84.5\nFrance,Paris,68.4\nNetherlands,Amsterdam,17.9\n' > "$W/simpl-sample.csv"
s3 s3 cp "$W/simpl-sample.csv" "s3://$PB/simpl-sample.csv" >/dev/null
echo "sample object: s3://$PB/simpl-sample.csv"
