#!/usr/bin/env bash
# Onboards the local Data Provider and Consumer with the Governance Authority, through the
# same tier-1 APIs the web UIs use (so every step can also be done by hand in the browser).
#
#   ./50-onboard.sh templates            # 0. e.j (T2IAA_M) creates one template per participant type
#   ./50-onboard.sh request  provider    # 1. applicant registers + submits an onboarding request
#   ./50-onboard.sh approve  provider    # 2. m.t (NOTARY) approves it
#   ./50-onboard.sh credential provider  # 3. participant: keypair + CSR -> Authority -> credential installed
#   ./50-onboard.sh all                  # everything for provider and consumer
#   ./50-onboard.sh demousers            # demo password for every user of the Authority realm and the
#                                        # participant realms (needed by the Bruno data-exchange flow)
#
# Passwords: the Authority demo users use .demo-user-password; applicants get the same one
# (local lab only). Nothing is printed.
set -euo pipefail
cd "$(dirname "$0")"
DOMAIN=${DOMAIN:-simpl.test}                      # e.g. simplhack.runs.onstackit.cloud
PW=$(cat "${PWFILE:-.demo-user-password}")
STATE=".state-$DOMAIN"; mkdir -p "$STATE"                   # request ids per environment
AUTH=https://authority.be.authority.$DOMAIN
curl() { command curl -sS --fail-with-body --max-time 120 "$@"; }

token() { # realm user [base]
  curl "${3:-$AUTH}/auth/realms/$1/protocol/openid-connect/token" \
    -d grant_type=password -d client_id=frontend-cli -d "username=$2" --data-urlencode "password=$PW" | jq -r .access_token
}
api() { # token method path [json] [base]
  local t=$1 m=$2 p=$3 body=${4:-} base=${5:-$AUTH}
  if [ -n "$body" ]; then
    curl -X "$m" -H "Authorization: Bearer $t" -H 'Content-Type: application/json' "$base$p" -d "$body"
  else
    curl -X "$m" -H "Authorization: Bearer $t" "$base$p"
  fi
}

# participant -> participant type, identity attributes, organisation, applicant
ptype()  { case $1 in provider) echo DATA_PROVIDER ;; consumer) echo CONSUMER ;; esac; }
attrs()  { case $1 in provider) echo '["DATA_PROVIDER","DATA_PROVIDER_PUBLISHER","CATALOGUE_SEARCHER"]' ;;
                      consumer) echo '["CONSUMER","DATA_SEARCHER","CATALOGUE_SEARCHER"]' ;; esac; }
org()    { case $1 in provider) echo 'Local Data Provider' ;; consumer) echo 'Local Consumer' ;; esac; }
applicant_email() { echo "applicant.$1@$DOMAIN"; }

templates() {
  for u in e.j m.t; do kcadm authority set-password -r authority --username "$u" --new-password "$PW" >/dev/null; done
  local t; t=$(token authority e.j)
  local types mime existing
  types=$(api "$t" GET /onboardingManagementApi/v1/participantTypes)
  mime=$(api "$t" GET /onboardingManagementApi/v1/mimeTypes | jq -c '(.content // .) | map(select(.value=="application/pdf"))[0]')
  existing=$(api "$t" GET /onboardingManagementApi/v1/onboardingProcedureTemplates)
  for p in provider consumer; do
    local pt; pt=$(ptype $p)
    if echo "$existing" | jq -e --arg v "$pt" 'any(.[]; .participantType.value==$v)' >/dev/null; then
      echo "template $pt: exists"; continue
    fi
    local body
    body=$(jq -n --argjson types "$types" --argjson mime "$mime" --arg v "$pt" --argjson attrs "$(attrs $p)" '{
      participantType: ($types | map(select(.value==$v))[0] | {id, value, label}),
      description: "Local lab onboarding of a \($v)",
      applicationInstructions: "Upload any PDF that describes your organisation (local lab).",
      expirationTimeframe: 30, expirationTimeframeTimeUnit: "DAY",
      identityAttributes: ($attrs | map({code: .})),
      documentTemplates: [{name: "Organisation description", description: "Any PDF describing the organisation",
                           mandatory: true, type: "UPLOAD", mimeType: $mime}]}')
    local id; id=$(api "$t" POST /onboardingManagementApi/v1/onboardingProcedureTemplates "$body" | jq -r .id)
    # identity attributes are stored by their own endpoint as well
    api "$t" PUT "/onboardingManagementApi/v1/onboardingProcedureTemplates/$id/identityAttributes" \
      "$(attrs $p | jq -c 'map({code: .})')" >/dev/null || true
    echo "template $pt: created ($id)"
  done
}

k() { kubectl --context "${KCTX:-kind-simpl}" "$@"; }
kcadm() { # namespace args... (admin of the master realm, password from the chart's secret)
  local ns=$1; shift
  local apw; apw=$(k -n "$ns" get secret -o json | jq -r '.items[] | select(.metadata.name|test("keycloak")) | .data |
    to_entries[] | select(.key|test("admin-password|KEYCLOAK_ADMIN_PASSWORD|KC_BOOTSTRAP_ADMIN_PASSWORD|password";"i")) | .value' | head -1 | base64 -d)
  k -n "$ns" exec keycloak-0 -c keycloak -- /opt/keycloak/bin/kcadm.sh "$@" --no-config \
    --server http://localhost:8080 --realm master --user admin --password "$apw" 2>/dev/null
}

minimal_pdf() { # a one-page PDF with a line of text, base64
  local txt="$1" s o1 o2 o3 o4 o5 x
  s="%PDF-1.4"$'\n'
  o1=${#s}; s+="1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj"$'\n'
  o2=${#s}; s+="2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj"$'\n'
  o3=${#s}; s+="3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj"$'\n'
  local stream="BT /F1 18 Tf 72 760 Td ($txt) Tj ET"
  o4=${#s}; s+="4 0 obj << /Length ${#stream} >> stream"$'\n'"$stream"$'\n'"endstream endobj"$'\n'
  o5=${#s}; s+="5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj"$'\n'
  x=${#s}
  s+="xref"$'\n'"0 6"$'\n'"0000000000 65535 f "$'\n'
  for o in $o1 $o2 $o3 $o4 $o5; do s+=$(printf '%010d 00000 n ' "$o")$'\n'; done
  s+="trailer << /Size 6 /Root 1 0 R >>"$'\n'"startxref"$'\n'"$x"$'\n'"%%EOF"$'\n'
  printf '%s' "$s" | base64
}

request() { # participant
  local p=$1 email; email=$(applicant_email "$p")
  # 1. applicant account in the "onboarding" realm (what Keycloak self-registration does;
  #    new users get the APPLICANT role by default)
  if [ "$(kcadm authority get users -r onboarding -q "email=$email" --fields id | jq length)" = 0 ]; then
    kcadm authority create users -r onboarding -s "username=$email" -s "email=$email" -s enabled=true \
      -s emailVerified=true -s "firstName=$(org "$p" | cut -d' ' -f2)" -s "lastName=Applicant" >/dev/null
    echo "applicant $email: created in realm onboarding"
  fi
  kcadm authority set-password -r onboarding --username "$email" --new-password "$PW" >/dev/null
  local t; t=$(token onboarding "$email")

  # 2. onboarding request (one per applicant)
  local req=""
  [ -f "$STATE/request-$p" ] && req=$(cat "$STATE/request-$p")
  [ -z "$req" ] && req=$(api "$t" GET "/onboardingApplicantApi/v1/onboardingRequests?page=0&size=1" 2>/dev/null | jq -r '(.content // .items // .)[0].id // empty' || true)
  if [ -z "$req" ]; then
    local ptid; ptid=$(api "$t" GET /onboardingApplicantApi/v1/participantTypes | jq -r --arg v "$(ptype "$p")" 'map(select(.value==$v))[0].id')
    req=$(api "$t" POST /onboardingApplicantApi/tier1/v2/onboardingRequests "$(jq -n --arg o "$(org "$p")" --arg id "$ptid" \
      --arg e "$email" '{organization: $o, participantType: {id: $id}, applicant: {firstName: "Lab", lastName: "Applicant", email: $e}}')" | jq -r .id)
    echo "request $p: created ($req)"
  fi
  local r; r=$(api "$t" GET "/onboardingApplicantApi/v1/onboardingRequests/$req")
  echo "request $p: status $(echo "$r" | jq -r '.status.value')"

  # 3. upload a PDF for every document that has no content yet, then submit
  for d in $(echo "$r" | jq -r '.documents[]? | select(.hasContent != true) | .id'); do
    api "$t" PATCH "/onboardingApplicantApi/v1/onboardingRequests/$req/documents" \
      "$(jq -n --arg id "$d" --arg c "$(minimal_pdf "$(org "$p") - local lab")" '{id: $id, filename: "organisation.pdf", content: $c}')" >/dev/null
    echo "request $p: document $d uploaded"
  done
  if [ "$(echo "$r" | jq -r '.status.value')" = IN_PROGRESS ]; then
    api "$t" POST "/onboardingApplicantApi/v1/onboardingRequests/$req/submit" >/dev/null
    echo "request $p: submitted"
  fi
  echo "$req" > "$STATE/request-$p"
}

approve() { # participant
  local p=$1 req t; req=$(cat "$STATE/request-$p")
  t=$(token authority m.t)
  local st; st=$(api "$t" GET "/onboardingManagementApi/v1/onboardingRequests/$req" | jq -r .status.value)
  if [ "$st" = IN_REVIEW ]; then
    api "$t" POST "/onboardingManagementApi/v1/onboardingRequests/$req/approve" >/dev/null
    st=$(api "$t" GET "/onboardingManagementApi/v1/onboardingRequests/$req" | jq -r .status.value)
  fi
  echo "request $p: $st"
}

credential() { # participant
  local p=$1 req pid email; req=$(cat "$STATE/request-$p"); email=$(applicant_email "$p")
  local PB="https://participant.be.$p.$DOMAIN"
  local at; at=$(token onboarding "$email")
  pid=$(api "$at" GET "/onboardingApplicantApi/v1/onboardingRequests/$req" | jq -r .participantId)

  # participant side: a.w (ONBOARDER_M) in the participant's own Keycloak, realm "participant"
  kcadm "$p" set-password -r participant --username a.w --new-password "$PW" >/dev/null
  local ot; ot=$(token participant a.w "$PB")
  if api "$ot" GET /authApi/tier1/v2/credentials/active "" "$PB" >/dev/null 2>&1; then
    echo "credential $p: already installed"; return
  fi
  local kp; kp=$(api "$ot" GET /authApi/tier1/v2/keypairs/active "" "$PB" 2>/dev/null | jq -r '.id // empty' || true)
  if [ -z "$kp" ]; then
    kp=$(api "$ot" POST /authApi/tier1/v2/keypairs '{"name":"lab-keypair"}' "$PB" | jq -r .id)
    echo "credential $p: keypair $kp created"
  fi
  local subj; subj=$(jq -n --arg cn "$p.$DOMAIN" --arg o "$(org "$p")" '{commonName: $cn, organization: $o, organizationalUnit: "Simpl lab", country: "BE"}')
  local csr; csr=$(api "$ot" POST "/authApi/tier1/v2/keypairs/$kp/csr" "$subj" "$PB" | jq -r .csr)
  echo "credential $p: CSR generated ($(echo -n "$csr" | wc -c | tr -d ' ') bytes)"

  # Authority side: the applicant uploads the CSR and requests the credential
  api "$at" PUT "/identityApplicantApi/tier1/v2/participants/$pid/csr" "$(echo "$subj" | jq --arg c "$csr" '. + {csr: $c}')" >/dev/null
  local cred; cred=$(api "$at" POST "/identityApplicantApi/tier1/v2/participants/$pid/credentials" '{"reason":"Initial onboarding (local lab)"}')
  echo "credential $p: issued $(echo "$cred" | jq -r '.credentialId') valid until $(echo "$cred" | jq -r .expiryDate)"

  # participant side: install it
  api "$ot" POST /authApi/tier1/v2/credentials "$(echo "$cred" | jq '{content, reason: "Initial onboarding (local lab)"}')" "$PB" >/dev/null
  echo "credential $p: installed; participant $(api "$ot" GET /authApi/tier1/v2/participant "" "$PB" | jq -c '{id, organization, participantType}')"
}

demousers() { # every human demo user of the agents gets the demo password (service accounts are skipped)
  local ns realm n=0
  for ns in authority provider consumer; do
    realm=participant; [ "$ns" = authority ] && realm=authority
    for u in $(kcadm "$ns" get users -r "$realm" --fields username -q max=500 | jq -r '.[].username | select(startswith("service-account-") | not)'); do
      kcadm "$ns" set-password -r "$realm" --username "$u" --new-password "$PW" >/dev/null && n=$((n+1))
    done
  done
  echo "demo password set for $n users"
}

case "${1:-}" in
  templates) templates ;;
  demousers) demousers ;;
  credential) credential "${2:?provider|consumer}" ;;
  request) request "${2:?provider|consumer}" ;;
  approve) approve "${2:?provider|consumer}" ;;
  all) templates; for p in provider consumer; do request $p; approve $p; credential $p; done ;;
  *) sed -n '2,15p' "$0"; exit 1 ;;
esac
