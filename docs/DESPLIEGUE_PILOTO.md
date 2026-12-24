# Guía de Despliegue Institucional y Piloto (`v2.41.0` · Clean-Room · 0 % PHI)

Esta guía describe cómo publicar **Concomitant Pascal** en un servidor Linux con **HTTPS automático**, **0 % PHI**, **100 % Clean-Room Comercial** (`enable_ddinter=false`) y el **Cubo Comercial Limpio offline-first**.

## 1. Requisitos recomendados
- Un VPS Linux (recomendado **2 vCPU, 4 GB RAM**, ej. Hetzner `CX23` x86) con Docker y Docker Compose v2.
- Un dominio o subdominio apuntando a la IP pública del servidor (registro DNS tipo `A`).
- Puertos `80` y `443` abiertos (el backend FastAPI permanece **interno** en la red Docker; Caddy enruta `/api/v1/*` directo a `backend:8000`).

## 2. Configuración `.env`
```bash
cp .env.example .env
```
Editar `.env` con tu dominio real y secretos operativos:
```env
PASCAL_ENABLE_LIVE_APIS=false
PASCAL_ENABLE_CIMA_BARCODE_LOOKUP=true
PASCAL_ENABLE_DOCS=false
PASCAL_ADMIN_STATUS_TOKEN=<token-aleatorio-seguro>
PASCAL_HOSPITAL_ACCESS_CODE=<clave-institucional-segura>
PASCAL_CORS_ORIGINS=["https://drugsconcomitant.com","https://clinico.drugsconcomitant.com","https://wgs.drugsconcomitant.com","capacitor://localhost","https://localhost"]
NEXT_PUBLIC_SITE_URL=https://drugsconcomitant.com
PASCAL_PILOT_DOMAIN=drugsconcomitant.com
```

## 3. Arranque con HTTPS automático (Caddy 2)
```bash
docker compose -f docker-compose.yml -f docker-compose.pilot.yml up -d --build
```
En el primer arranque, `backend/scripts/bootstrap_cube.py` inicializa la base SQLite WAL (`pascal_cache.db`), copia el cubo precalentado si existe en `/app/seed/pascal_cache.db`, y Caddy emite/renueva automáticamente el certificado TLS (indispensable para WebCrypto AES-256-GCM y cámara de escaneo).

## 4. Verificación post-despliegue (30 segundos)
```bash
curl -fsS https://drugsconcomitant.com/api/v1/health/ready
```
Confirmar en la respuesta JSON:
- `"status": "ok"`
- `"commercial_clean_cube": true`
- `"ddinter_enabled": false`
- `"cube_mode_offline_first": true`

## 5. Monitoreo anónimo (0 % PHI) y refresco mensual del Cubo
```bash
curl -fsS -H "X-Pascal-Admin-Token: $PASCAL_ADMIN_STATUS_TOKEN" https://drugsconcomitant.com/api/v1/cube/status
```
Para refrescar snapshots abiertos comerciales (CIMA, CPIC CC0 y OpenFDA):
```bash
docker compose exec backend python scripts/refresh_knowledge_cube.py --cima --cpic --openfda --missing-only --limit 80 --diff-out /app/data/cube_diff_report.md
```
