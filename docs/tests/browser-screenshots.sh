#!/usr/bin/env bash
# Opens every browser URL of an install in headless Chrome (no login, page only) and saves a screenshot per URL,
# with the same numbering as stackit/BROWSER-CHECK.md, so local and STACKIT can be compared side by side.
#
#   TARGET=local   tests/browser-screenshots.sh   # -> local-lab/img/browser/NN-name.jpg
#   TARGET=stackit tests/browser-screenshots.sh   # -> stackit/img/browser-headless/NN-name.jpg
#
# Uses a throw-away Chrome profile (no cookies, no passwords). Certificates are checked against the macOS
# trust store, so the local lab CA must be in the keychain (local-lab/README.md).
set -euo pipefail
cd "$(dirname "$0")/.."
TARGET=${TARGET:-local}
case $TARGET in
  local)   D=simpl.test; OUT=${OUT:-local-lab/img/browser} ;;
  stackit) D=simplhack.runs.onstackit.cloud; OUT=${OUT:-stackit/img/browser-headless} ;;
  *) echo "TARGET is local or stackit" >&2; exit 1 ;;
esac
CHROME=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$OUT"

while read -r name url; do
  [ -z "$name" ] && continue
  u=${url//\{D\}/$D}
  # Single-page apps with a Keycloak check iframe never go idle under --virtual-time-budget: plain wait + watchdog.
  "$CHROME" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$W/profile" --window-size=1280,800 \
    --timeout=12000 --screenshot="$W/shot.png" "$u" </dev/null >/dev/null 2>&1 & pid=$!
  for _ in $(seq 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
  kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
  if [ -s "$W/shot.png" ]; then
    sips -s format jpeg -s formatOptions 75 "$W/shot.png" --out "$OUT/$name.jpg" >/dev/null && rm -f "$W/shot.png"
    printf '%s\t%s\n' "$name" "$u"
  else
    printf '%s\t%s\tno screenshot\n' "$name" "$u"
  fi
done <<'EOF'
01-argocd https://argocd.{D}/
02-authority-be https://authority.be.authority.{D}/
03-authority-fe https://authority.fe.authority.{D}/
04-authority-identity-provider https://authority.fe.authority.{D}/identity-provider
05-authority-onboarding https://authority.fe.authority.{D}/onboarding
06-authority-participant-utility https://authority.fe.authority.{D}/participant-utility
07-authority-sap https://authority.fe.authority.{D}/sap
08-authority-users-roles https://authority.fe.authority.{D}/users-roles
09-quality-scoring https://quality-scoring-service.authority.{D}/v1
10-schema-manager-fe https://schema-manager-fe.authority.{D}/
11-vocabulary-manager https://vocabulary-manager.authority.{D}/v1
12-openbao https://secrets.common.{D}/
13-consumer-catalogue-ui https://catalogue-ui.consumer.{D}/
14-consumer-be https://participant.be.consumer.{D}/
15-consumer-fe https://participant.fe.consumer.{D}/
16-consumer-participant-utility https://participant.fe.consumer.{D}/participant-utility
17-provider-files https://files.provider.{D}/
18-provider-gitea https://gitea.provider.{D}/
19-provider-be https://participant.be.provider.{D}/
20-provider-fe https://participant.fe.provider.{D}/
21-provider-participant-utility https://participant.fe.provider.{D}/participant-utility
22-provider-consent-management https://participant.fe.provider.{D}/consent-management
23-provider-users-roles https://participant.fe.provider.{D}/users-roles
24-provider-sd-ui https://sd-ui.provider.{D}/
25-provider-catalogue-ui https://catalogue-ui.provider.{D}/
26-provider-superset https://superset.provider.{D}/
27-provider-oauth-client https://participant-oauth-client.provider.{D}/
28-consumer-users-roles https://participant.fe.consumer.{D}/users-roles
EOF
