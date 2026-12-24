#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

TAG="${1:-latest}"
echo "==> Deploying Concomitant Pascal (GHCR tag: ${TAG})..."
PASCAL_IMAGE_TAG="${TAG}" docker compose -f docker-compose.yml -f docker-compose.pilot.yml -f docker-compose.ghcr.yml pull
PASCAL_IMAGE_TAG="${TAG}" docker compose -f docker-compose.yml -f docker-compose.pilot.yml -f docker-compose.ghcr.yml up -d --no-build

echo "==> Validating and reloading Caddy (preserving drugsconcomitant.com + clinico + wgs)..."
docker compose -f docker-compose.yml -f docker-compose.pilot.yml exec -T caddy caddy validate --config /etc/caddy/Caddyfile
docker compose -f docker-compose.yml -f docker-compose.pilot.yml exec -T caddy caddy reload --config /etc/caddy/Caddyfile

docker image prune -f >/dev/null || true

echo "==> Waiting 6s for backend readiness..."
sleep 6
echo "==> drugsconcomitant.com/api/v1/health:"
curl -fsS https://drugsconcomitant.com/api/v1/health
echo ""
curl -fsS -o /dev/null -w "==> clinico.drugsconcomitant.com/healthz -> HTTP %{http_code}\n" https://clinico.drugsconcomitant.com/healthz
