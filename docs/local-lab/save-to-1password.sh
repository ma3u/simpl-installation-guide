#!/usr/bin/env bash
# Saves the logins of the LOCAL Simpl-Open lab into 1Password (1Password CLI "op").
# Values are read live from the kind cluster and OpenBao, never passed on a command
# line (temp file with mode 600, removed on exit). Re-running archives the previous
# item with the same title and creates a fresh one, so 1Password keeps the history.
#
# Usage:  ./save-to-1password.sh [--dry-run] [--vault "Private"]
#   --dry-run   list what would be saved (titles, users, URLs) without values
#   --vault     1Password vault (default: Simpl-Open, or $OP_VAULT)
# Needs: op (signed in, e.g. via the 1Password app integration), kubectl, jq
set -euo pipefail
cd "$(dirname "$0")"
DRY=false; VAULT=${OP_VAULT:-Simpl-Open}
while [ $# -gt 0 ]; do
  case $1 in --dry-run) DRY=true ;; --vault) VAULT=$2; shift ;; *) echo "unknown option $1"; exit 1 ;; esac; shift
done
TAG=simpl-local-lab

k() { kubectl --context kind-simpl "$@"; }
sec() { k -n "$1" get secret "$2" -o jsonpath="{.data.$3}" 2>/dev/null | base64 -d 2>/dev/null || true; }
ROOT=$(sec common secrets-root-token token)
kv() { k -n common exec openbao-common-0 -- env BAO_ADDR=http://127.0.0.1:8200 BAO_TOKEN="$ROOT" \
         bao kv get -field="$2" "simpl/$1" 2>/dev/null || true; }

if ! $DRY; then
  # (op whoami doesn't work with the 1Password app integration, so check the vault directly)
  op vault get "$VAULT" >/dev/null 2>&1 || { echo "Can't open vault '$VAULT': sign in ('op signin' or the app integration) or use --vault (personal accounts: 'Personal')"; exit 1; }
fi
TMP=$(mktemp -t simpl-op); chmod 600 "$TMP"; trap 'rm -f "$TMP"' EXIT

# save TITLE URL USERNAME PASSWORD NOTES   (password via env var to keep it off argv)
save() {
  local title="Simpl Local – $1" url=$2 user=$3 notes=$5
  export OP_ITEM_PASSWORD=$4
  if [ -z "$OP_ITEM_PASSWORD" ]; then echo "skip  $title (no value available yet)"; return; fi
  if $DRY; then printf 'would save  %-48s user=%-22s %s\n' "$title" "$user" "$url"; return; fi
  jq -n --arg t "$title" --arg url "$url" --arg u "$user" --arg n "$notes" --arg tag "$TAG" '{
      title: $t, category: "LOGIN", tags: [$tag],
      urls: (if $url == "" then [] else [{href: $url, primary: true}] end),
      fields: [
        {id: "username", type: "STRING",    purpose: "USERNAME", label: "username", value: $u},
        {id: "password", type: "CONCEALED", purpose: "PASSWORD", label: "password", value: $ENV.OP_ITEM_PASSWORD},
        {id: "notesPlain", type: "STRING",  purpose: "NOTES",    label: "notesPlain", value: $n}
      ]}' > "$TMP"
  for id in $(op item list --vault "$VAULT" --tags "$TAG" --format json 2>/dev/null | jq -r --arg t "$title" '.[] | select(.title==$t) | .id'); do
    op item delete "$id" --vault "$VAULT" --archive >/dev/null && echo "archived old  $title"
  done
  op item create --vault "$VAULT" --template "$TMP" >/dev/null && echo "saved  $title"
  : > "$TMP"
}

NOTE="Local Simpl-Open lab on kind (private domain simpl.test). Test environment only; regenerate after a reinstall."
MAILPIT=$(sec common mailpit-secrets ui)
EJBCA=$(k -n authority logs deploy/ejbca-community-helm 2>/dev/null | grep -m1 -oE 'Password: [^ *]+' | cut -d' ' -f2 || true)
DEMO=$(cat .demo-user-password 2>/dev/null || true)

save "Argo CD"                 https://argocd.simpl.test                admin "$(sec argocd argocd-initial-admin-secret password)" "$NOTE"
save "OpenBao root token"      https://secrets.common.simpl.test        root  "$ROOT" "$NOTE Sign in with method 'Token'."
save "Mailpit"                 https://mailpit.common.simpl.test        "${MAILPIT%%:*}" "${MAILPIT#*:}" "$NOTE"
save "Redpanda Console"        https://redpanda.common.simpl.test       admin "$(sec common redpanda-secret password)" "$NOTE"
save "Keycloak admin (authority)" https://authority.be.authority.simpl.test/auth/admin/ admin "$(kv authority-keycloak admin)" "$NOTE"
save "Keycloak admin (provider)"  https://participant.be.provider.simpl.test/auth/admin/ admin "$(kv provider-keycloak admin)" "$NOTE"
save "Keycloak admin (consumer)"  https://participant.be.consumer.simpl.test/auth/admin/ admin "$(kv consumer-keycloak admin)" "$NOTE"
save "PostgreSQL superuser"    "" "$(sec common postgres.pg-cluster.credentials.postgresql.acid.zalan.do username)" \
     "$(sec common postgres.pg-cluster.credentials.postgresql.acid.zalan.do password)" \
     "$NOTE Connect via: kubectl --context kind-simpl -n common port-forward svc/pg-cluster 5432"
save "S3 (SeaweedFS)"          "" simpladmin simpl-local-s3-secret "$NOTE Endpoint (in cluster): http://s3.s3.svc.cluster.local:8333"
save "EJBCA SuperAdmin enrolment" "" superadmin "$EJBCA" "$NOTE One-time enrolment password for the SuperAdmin client certificate."
save "Demo users (authority realm)" https://authority.fe.authority.simpl.test/onboarding e.j "$DEMO" \
     "$NOTE Same test password for: e.j (T2IAA_M), m.t (NOTARY), m.m (IATTR_M), m.f (T1UAR_M), f.a (FED_M), ga.manager/s.m (GA_SCHEMA_ADMIN), s.v (GA_SCHEMA_VIEWER), v.a/v.v (GA_VOCABULARY_*), k.a/k.b/k.s (KIBANA_*), d.c, s.d."
