#!/usr/bin/env bash
# Gives the VC issuer of a participant namespace on dev01 a working TEST signing identity.
# Adapted from local-install/32-vc-issuer-test-identity.sh (finding L51 of the 4.1 lab).
#
# Symptom (R4.0, vc-issuer-service 1.1.0): POST /sdtooling-api/v1/selfDescriptions/finalized -> 500,
# VC issuer log: "IllegalArgumentException: Last unit does not have enough valid bits" in
# VCIssuerService.getCertificateForActor. The SD tooling signs as actor "actor_1"; the charts store
# only placeholders for it in OpenBao.
#
# The script stores, for actor_1, a self-signed Ed25519 certificate (PKCS#12, Base64), its password
# and the matching did:key in  <mount>/<namespace>-vc-issuer-service/{certificates,passwords,dids}
# and then restarts the VC issuer of that namespace. Test identity only; nothing secret is printed.
#
# Run on the jump host (kubectl context of dev01):
#   ./vc-issuer-test-identity-dev01.sh --check  dataprovider01 consumer01   # read-only: shows what is stored
#   ./vc-issuer-test-identity-dev01.sh          dataprovider01 consumer01   # writes and restarts
set -euo pipefail
CHECK=0; [ "${1:-}" = "--check" ] && { CHECK=1; shift; }
MOUNT=${MOUNT:-dev01}; COMMON=${COMMON:-common01}; BAO_POD=${BAO_POD:-openbao-common01-0}; ACTOR=${ACTOR:-actor_1}
[ $# -gt 0 ] || set -- dataprovider01 consumer01
ROOT=$(kubectl -n "$COMMON" get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
b() { kubectl -n "$COMMON" exec -i "$BAO_POD" -- env BAO_ADDR="${BAO_ADDR:-http://127.0.0.1:8200}" BAO_TOKEN="$ROOT" bao "$@"; }
CHANGED=(); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; umask 077

for ns in "$@"; do
  S=$MOUNT/$ns-vc-issuer-service
  for s in certificates passwords dids; do
    if ! b kv get -format=json "$S/$s" >"$W/cur.json" 2>/dev/null; then echo "$ns: $S/$s does not exist: stop, the layout differs from 4.1"; exit 1; fi
    jq -r --arg a "$ACTOR" --arg p "$ns $s" '.data.data[$a] // "" | "\($p): \($a) length=\(length) did:key=\(startswith("did:key:"))"' "$W/cur.json"
  done
  [ $CHECK = 1 ] && continue
  if b kv get -field="$ACTOR" "$S/dids" 2>/dev/null | grep -q '^did:key:'; then echo "$ns: $ACTOR already has a did:key, nothing changed"; continue; fi
  openssl genpkey -algorithm ED25519 -out "$W/key.pem" 2>/dev/null
  openssl req -new -x509 -key "$W/key.pem" -out "$W/cert.pem" -days 365 -subj "/CN=Simpl $ns VC issuer (hackathon test)" 2>/dev/null
  PW=$(openssl rand -hex 16)
  openssl pkcs12 -export -inkey "$W/key.pem" -in "$W/cert.pem" -out "$W/cert.p12" -password "pass:$PW"
  openssl pkey -in "$W/key.pem" -pubout -outform DER -out "$W/pub.der" 2>/dev/null
  DID=$(python3 -c '
import sys
raw = open(sys.argv[1], "rb").read()[-32:]                 # Ed25519 public key
data = bytes([0xed, 0x01]) + raw                            # multicodec ed25519-pub
A = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
n = int.from_bytes(data, "big"); s = ""
while n: n, r = divmod(n, 58); s = A[r] + s
print("did:key:z" + s)' "$W/pub.der")
  base64 < "$W/cert.p12" | tr -d '\n' | b kv patch "$S/certificates" "$ACTOR=-" >/dev/null
  printf '%s' "$PW" | b kv patch "$S/passwords" "$ACTOR=-" >/dev/null
  printf '%s' "$DID" | b kv patch "$S/dids" "$ACTOR=-" >/dev/null
  echo "$ns: $ACTOR got a test Ed25519 certificate and $DID"; CHANGED+=("$ns")
done
for ns in ${CHANGED[@]+"${CHANGED[@]}"}; do kubectl -n "$ns" rollout restart deploy/simpl-vc-issuer-service >/dev/null; echo "$ns: VC issuer restarted"; done
