#!/usr/bin/env bash
# scripts/deploy.sh: ship the committed tree to a VPS and (re)start it with Docker Compose.
# Outward-facing: it changes a live server. It shows the plan and asks you to type the domain
# before doing anything, unless you pass --yes. --dry-run prints the commands only.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: scripts/deploy.sh [--dry-run] [--yes]

Reads deploy settings from the environment or deploy.env (gitignored):
  VPS_HOST     server address, e.g. 203.0.113.10
  VPS_USER     SSH user, e.g. deploy
  APP_DIR      target folder on the server, e.g. /opt/fieldnote
  DOMAIN       public domain, e.g. app.fieldnote.example
  ENV_FILE     local production env file to upload as APP_DIR/.env (default .env.production)

Steps: check the tree is committed, stream `git archive HEAD` over SSH (only tracked files, so no
stray secrets or build output), upload ENV_FILE with mode 600, `docker compose up -d --build`,
wait for https://DOMAIN/api/health, print the last 50 log lines.
EOF
}

DRY=0; YES=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --yes) YES=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown option: $arg" >&2; usage >&2; exit 2 ;;
  esac
done

[ -f deploy.env ] && set -a && . ./deploy.env && set +a
: "${VPS_HOST:?set VPS_HOST}" "${VPS_USER:?set VPS_USER}" "${APP_DIR:?set APP_DIR}" "${DOMAIN:?set DOMAIN}"
ENV_FILE=${ENV_FILE:-.env.production}
TARGET="$VPS_USER@$VPS_HOST"

git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "error: run from the repo root" >&2; exit 2; }
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "error: uncommitted changes; commit first (only HEAD is deployed)" >&2; exit 2
fi
[ -f "$ENV_FILE" ] || { echo "error: $ENV_FILE not found (copy .env.production.example and fill it)" >&2; exit 2; }
if grep -q 'REPLACE_ME' "$ENV_FILE"; then
  echo "error: $ENV_FILE still contains REPLACE_ME values" >&2; exit 2
fi

COMMIT=$(git rev-parse --short HEAD)
run() { if [ "$DRY" -eq 1 ]; then echo "+ $*"; else eval "$@"; fi; }

echo "Deploy commit $COMMIT to $TARGET:$APP_DIR for https://$DOMAIN"
if [ "$DRY" -eq 0 ] && [ "$YES" -eq 0 ]; then
  read -r -p "Type the domain to confirm: " answer
  [ "$answer" = "$DOMAIN" ] || { echo "aborted"; exit 1; }
fi

run "ssh '$TARGET' 'mkdir -p \"$APP_DIR\"'"
run "git archive --format=tar HEAD | ssh '$TARGET' 'tar -x -C \"$APP_DIR\"'"
run "scp -q '$ENV_FILE' '$TARGET:$APP_DIR/.env'"
run "ssh '$TARGET' 'chmod 600 \"$APP_DIR/.env\" && cd \"$APP_DIR\" && docker compose up -d --build'"

if [ "$DRY" -eq 0 ]; then
  echo "waiting for https://$DOMAIN/api/health"
  ok=0
  for _ in $(seq 1 30); do
    if curl -fsS --max-time 5 "https://$DOMAIN/api/health" >/dev/null 2>&1; then ok=1; break; fi
    sleep 5
  done
  ssh "$TARGET" "cd '$APP_DIR' && docker compose ps && docker compose logs --tail 50"
  [ "$ok" -eq 1 ] || { echo "error: health check failed; see logs above" >&2; exit 1; }
  echo "deployed $COMMIT: https://$DOMAIN"
fi
