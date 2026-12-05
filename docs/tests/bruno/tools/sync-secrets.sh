#!/usr/bin/env bash
# Writes the demo-user passwords of the local lab and the STACKIT install into .env (git-ignored).
# The passwords are set by simpl-open/local-install/50-onboard.sh (local) and the STACKIT run (PWFILE).
set -euo pipefail
cd "$(dirname "$0")/.."
SIMPL=${SIMPL:-$HOME/projects/simpl-open}
umask 077
{
  [ -f "$SIMPL/local-install/.demo-user-password" ] && echo "SIMPL_LOCAL_PASSWORD=$(cat "$SIMPL/local-install/.demo-user-password")"
  [ -f "$SIMPL/stackit/.demo-user-password" ] && echo "SIMPL_STACKIT_PASSWORD=$(cat "$SIMPL/stackit/.demo-user-password")"
} > .env
echo "wrote $(grep -c = .env) password(s) to $(pwd)/.env"
