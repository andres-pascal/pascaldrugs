#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

TAG="${1:-latest}"
COMPOSE="docker compose -f docker-compose.yml -f docker-compose.pilot.yml -f docker-compose.ghcr.yml"

echo "==> 1/5 Validating Caddyfile before touching containers (protects drugsconcomitant.com + clinico + wgs)..."
if docker compose -f docker-compose.yml -f docker-compose.pilot.yml ps --status running --services | grep -qx "caddy"; then
  docker compose -f docker-compose.yml -f docker-compose.pilot.yml exec -T caddy caddy validate --config /etc/caddy/Caddyfile
fi

echo "==> 2/5 Pulling ONLY backend & frontend images (GHCR tag: ${TAG}) — shared Caddy stays untouched..."
PASCAL_IMAGE_TAG="${TAG}" ${COMPOSE} pull backend frontend

echo "==> 3/5 Recreating ONLY backend & frontend (--no-deps preserves zero-downtime shared Caddy)..."
PASCAL_IMAGE_TAG="${TAG}" ${COMPOSE} up -d --no-build --no-deps backend frontend

echo "==> 4/5 Reloading Caddy config cleanly (zero-downtime for clinico + wgs)..."
if docker compose -f docker-compose.yml -f docker-compose.pilot.yml ps --status running --services | grep -qx "caddy"; then
  docker compose -f docker-compose.yml -f docker-compose.pilot.yml exec -T caddy caddy reload --config /etc/caddy/Caddyfile
else
  PASCAL_IMAGE_TAG="${TAG}" ${COMPOSE} up -d --no-build caddy
fi

echo "==> 5/5 Waiting for readiness & running full production smoke checks..."
READY=0
for i in $(seq 1 15); do
  if curl -fsS https://drugsconcomitant.com/api/v1/health >/tmp/pascal_health.json 2>/dev/null; then
    READY=1
    break
  fi
  sleep 2
done
if [ "${READY}" -ne 1 ]; then
  echo "ERROR: /api/v1/health did not become ready within 30s!"
  exit 1
fi
cat /tmp/pascal_health.json
echo ""

echo "==> Smoke check: GET /api/v1/drugs/search?q=losar (monotherapy + FDC combo check):"
SEARCH_OUT="$(curl -fsS "https://drugsconcomitant.com/api/v1/drugs/search?q=losar&limit=5&country_iso2=CL&category=all")"
echo "${SEARCH_OUT}" | grep -q '"losartan"' || { echo "ERROR: losartan missing from search response!"; exit 1; }
echo "==> drugs/search?q=losar -> HTTP 200 OK (losartan verified)"

curl -fsS -o /dev/null -w "==> wgs.drugsconcomitant.com/cubo -> HTTP %{http_code}\n" https://wgs.drugsconcomitant.com/cubo
curl -fsS -o /dev/null -w "==> clinico.drugsconcomitant.com/healthz -> HTTP %{http_code}\n" https://clinico.drugsconcomitant.com/healthz

echo "==> All smoke checks passed! Pruning obsolete images..."
docker image prune -f >/dev/null || true
echo "==> Deploy verified 100% green."
