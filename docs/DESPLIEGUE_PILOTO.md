# Guía de Despliegue del Piloto Cerrado (`v1.0.5`)

Esta guía describe cómo publicar **Drugs Concomitant Pascal** en un servidor Linux con **HTTPS automático**, **0 % PHI** y el **Cubo Curado offline-first** precargado en menos de 5 minutos.

## 1. Requisitos mínimos
- Un VPS Linux (1–2 vCPU, 2 GB RAM, 10 GB disco) con Docker y Docker Compose v2.
- Un subdominio apuntando a la IP pública del servidor (ej. `piloto.pascalmed.org`, registro DNS tipo `A`).
- Puertos `80` y `443` abiertos (el backend FastAPI permanece **interno** en la red Docker, nunca expuesto públicamente).

## 2. Configuración `.env`
```bash
cp .env.example .env
```
Editar `.env` con tu dominio real:
```env
PASCAL_ENABLE_LIVE_APIS=false
PASCAL_ENABLE_CIMA_BARCODE_LOOKUP=true
PASCAL_ENABLE_DOCS=false
PASCAL_CORS_ORIGINS=["https://piloto.pascalmed.org"]
NEXT_PUBLIC_SITE_URL=https://piloto.pascalmed.org
PASCAL_PILOT_DOMAIN=piloto.pascalmed.org
```

## 3. Arranque con HTTPS automático (Caddy 2)
```bash
docker compose -f docker-compose.yml -f docker-compose.pilot.yml up -d --build
```
En el primer arranque, `backend/scripts/bootstrap_cube.py`:
1. Copia automáticamente el Cubo Curado precargado (`/app/seed/pascal_cache.db`) al volumen persistente `/app/data/pascal_cache.db`.
2. Verifica que `ddinter_pairs > 0` (si faltara, ingesta automáticamente los CSV de `ddinter_data/`).
3. Caddy emite y renueva automáticamente el certificado TLS (indispensable para **cifrado AES-256-GCM con PIN** y **cámara de escaneo CIMA España** en móviles).

## 4. Verificación post-despliegue (30 segundos)
```bash
curl -fsS https://piloto.pascalmed.org/api/v1/health/ready
```
Confirmar en la respuesta JSON:
- `"status": "ok"`
- `"ddinter_ready": true`
- `"version": "1.0.5"`
- `"cube_mode_offline_first": true`
- `"ddinter_pairs_loaded"` > 100,000

## 5. Monitoreo anónimo (0 % PHI) durante el piloto (2 semanas)
Consultar semanalmente la cola de marcas faltantes y las valoraciones estructuradas (sin texto libre ni datos personales):
```bash
curl -fsS https://piloto.pascalmed.org/api/v1/cube/status
```
Revisa:
- `top_unresolved_demand_anonymous`: marcas comerciales o DCI buscadas que aún no están en el catálogo.
- `pilot_feedback_summary_anonymous`: promedio de utilidad (1–5) y categorías más marcadas por país.

## 6. Actualización quincenal/mensual del Cubo Curado (sin bloqueos)
```bash
docker compose exec backend python scripts/refresh_knowledge_cube.py --cima --cpic --openfda --missing-only --limit 80 --diff-out /app/data/cube_diff_report.md
```
Revisa el resumen en `/app/data/cube_diff_report.md` (desabastecimientos CIMA, nuevos pares CPIC, Boxed Warnings y cola de términos faltantes).
