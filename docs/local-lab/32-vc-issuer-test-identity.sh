#!/usr/bin/env bash
# Gives the VC issuer of the Data Provider (and Consumer) a working signing identity.
#
# The SD tooling signs every self-description through simpl-vc-issuer-service as actor "actor_1"
# (VC_ISSUER_CLIENT_ID). The charts only store placeholders in OpenBao (certificate "actor1cert",
# DID "actor1did"), so publishing an offering fails with HTTP 500 "Last unit does not have enough
# valid bits" (finding L51). This script does what the issuer's user guide describes for tests
# (testCertificateAndDidGenerator.ps1): a self-signed Ed25519 certificate in PKCS#12, its base64
# form, a password and the did:key of the same public key, stored for actor_1 in
# simpl/<agent>-vc-issuer-service/{certificates,passwords,dids}. Test identity only.
#
#   KCTX=<context> ./32-vc-issuer-test-identity.sh [provider consumer]
# Nothing secret is printed; the generated files stay in a temporary folder that is removed.
set -euo pipefail
k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
ROOT=$(k -n common get secret secrets-root-token -o jsonpath='{.data.token}' | base64 -d)
b() { k -n common exec -i openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" bao "$@"; }
ACTOR=${ACTOR:-actor_1}
CHANGED=(); W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; umask 077

for agent in "${@:-provider consumer}"; do
  for a in $agent; do
    S=simpl/$a-vc-issuer-service
    if b kv get -field="$ACTOR" "$S/dids" 2>/dev/null | grep -q '^did:key:'; then echo "$a: $ACTOR already has a did:key"; continue; fi
    openssl genpkey -algorithm ED25519 -out "$W/key.pem" 2>/dev/null
    openssl req -new -x509 -key "$W/key.pem" -out "$W/cert.pem" -days 3650 -subj "/CN=Simpl $a VC issuer (test)" 2>/dev/null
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
s = "1" * (len(data) - len(data.lstrip(b"\0"))) + s
print("did:key:z" + s)' "$W/pub.der")
    base64 < "$W/cert.p12" | tr -d '\n' | b kv patch "$S/certificates" "$ACTOR=-" >/dev/null
    printf '%s' "$PW" | b kv patch "$S/passwords" "$ACTOR=-" >/dev/null
    printf '%s' "$DID" | b kv patch "$S/dids" "$ACTOR=-" >/dev/null
    echo "$a: $ACTOR got a test Ed25519 certificate and $DID"; CHANGED+=("$a")
  done
done
for a in ${CHANGED[@]+"${CHANGED[@]}"}; do k -n "$a" rollout restart deploy/simpl-vc-issuer-service >/dev/null; echo "$a: VC issuer restarted"; done
