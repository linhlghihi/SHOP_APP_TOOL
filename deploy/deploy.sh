#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$HOME/apps/shop-app-tool"
if [ ! -f .env ]; then
  if [ -n "${ENV_FILE_B64:-}" ]; then printf '%s' "$ENV_FILE_B64" | base64 -d > .env; else : > .env; fi
  chmod 600 .env
  sudo chown 10001:10001 .env
fi
if [ ! -f dashboard.key ]; then
  python3 -c 'import base64,os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())' > dashboard.key
  chmod 600 dashboard.key
  sudo chown 10001:10001 dashboard.key
fi
export DOCKER_CONFIG
DOCKER_CONFIG=$(mktemp -d)
trap 'rm -rf "$DOCKER_CONFIG"' EXIT
printf '%s' "$GHCR_TOKEN" | docker login ghcr.io -u "$GHCR_USER" --password-stdin >/dev/null
export DASHBOARD_IMAGE
docker compose --env-file /dev/null -f compose.prod.yaml pull
docker compose --env-file /dev/null -f compose.prod.yaml up -d --remove-orphans
for attempt in $(seq 1 24); do
  state=$(docker inspect --format '{{.State.Health.Status}}' "$(docker compose --env-file /dev/null -f compose.prod.yaml ps -q dashboard)")
  if [ "$state" = healthy ]; then docker compose --env-file /dev/null -f compose.prod.yaml ps; exit 0; fi
  sleep 5
done
docker compose --env-file /dev/null -f compose.prod.yaml logs --tail=30
exit 1
