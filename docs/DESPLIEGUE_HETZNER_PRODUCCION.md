# Guía de Despliegue en Producción — Pascal `v1.1.0`
**Arquitectura:** GitHub Privado + Cloudflare Free (USD 0) + VPS Hetzner Cloud (4 GB RAM · ~USD 6–7/mes) + Docker + Caddy HTTPS

Esta configuración maximiza **costo-beneficio** (tarifa fija ~USD 7–8/mes incluyendo dominio, inmune a picos virales), **privacidad 0 % PHI**, **resguardo del código en repositorio privado** y **actualizaciones seguras con rollback por versión (`tag`)**.

---

## 1. Preparación previa (15 minutos, una sola vez)

1. **Repositorio privado en GitHub (USD 0):**
   - Crea un repositorio **Private** (ej. `drugs-concomitant-pascal`) en tu cuenta de GitHub (sin README ni licencia inicial).
   - Desde tu PC en `d:\proyecto_farmaco_poblacional`, conecta y sube `main` y la etiqueta `v1.1.0`:
     ```powershell
     git remote add origin https://github.com/TU_USUARIO/drugs-concomitant-pascal.git
     git push -u origin main
     git push origin v1.1.0
     ```
   - GitHub Actions (`.github/workflows/ci.yml`) ejecutará automáticamente los **44 tests `pytest`** + **lint/build Next.js** en cada `push`.

2. **Dominio + Cloudflare Free (USD 0/mes + ~USD 10–15/año dominio):**
   - Compra tu dominio (ej. `pascalmed.org` o similar; Cloudflare Registrar lo cobra al costo sin recargos).
   - Si compraste el dominio fuera de Cloudflare, agrega la zona en **Cloudflare Free** y apunta los nameservers.
   - En Cloudflare → **SSL/TLS → Overview**: configura el modo en **`Full (strict)`**.

3. **Servidor VPS en Hetzner Cloud (~USD 6–7/mes):**
   - Crea un servidor **Ubuntu 24.04 LTS**, **2 vCPU / 4 GB RAM / 40 GB NVMe** (ej. `CX23`/`CPX21` o `CAX11` ARM) con **IPv4 pública**.
   - **Ubicación sugerida:**
     - Si el foco inicial principal es **LATAM**: `Ashburn, VA (US-East)` (baja latencia hacia Colombia, México, Chile, Perú y Argentina; además Cloudflare cachea activos estáticos localmente).
     - Si el foco inicial principal es **España / Europa**: `Falkenstein / Nuremberg (DE)`.
   - Agrega tu llave SSH pública al crear el servidor.
   - En **Cloudflare → DNS**, crea un registro `A`:
     - Name: `@`, IPv4: `IP_DEL_VPS`, Proxy status: **DNS only (nube gris)** durante el primer arranque para que Caddy emita el certificado TLS sin fricción; una vez verifique HTTPS, cámbialo a **Proxied (nube naranja)**.
     - *(Opcional para `www`: agrega un registro `CNAME` `www` → `@` en Proxied + una regla gratuita en Cloudflare **Rules → Redirect Rules** que redirija `www.pascalmed.org` → `https://pascalmed.org`.)*

---

## 2. Seguridad base e instalación en el VPS (5 minutos)

Conéctate por SSH al VPS (`ssh root@IP_DEL_VPS`) y ejecuta:

```bash
# 1. Actualizaciones automáticas de seguridad del sistema operativo
apt update && apt upgrade -y
apt install -y ca-certificates curl git ufw unattended-upgrades
dpkg-reconfigure -f noninteractive unattended-upgrades

# 2. Firewall estricto: SOLO SSH (22) + HTTP/HTTPS (80, 443)
ufw default deny incoming
ufw default allow outgoing
ufw allow 22/tcp
ufw allow 80/tcp
ufw allow 443/tcp
ufw --force enable

# 3. Instalar Docker Engine + Docker Compose v2
curl -fsSL https://get.docker.com | sh

# 4. Usuario dedicado no-root para operar Pascal
adduser --disabled-password --gecos "" pascal
usermod -aG docker pascal
```

---

## 3. Conectar el VPS al repositorio privado de GitHub (Deploy Key de solo lectura)

Usa una llave SSH **solo lectura** exclusiva de este servidor (nunca tu contraseña ni un token con permisos de escritura):

```bash
su - pascal
ssh-keygen -t ed25519 -C "pascal-vps-deploy" -f ~/.ssh/pascal_deploy -N ""
cat ~/.ssh/pascal_deploy.pub
```

1. Copia la clave pública impresa.
2. En GitHub → tu repositorio privado → **Settings → Deploy keys → Add deploy key**:
   - Title: `Hetzner Production VPS`
   - Key: pega la clave pública
   - **NO** marques *Allow write access* (solo lectura).
3. Configura SSH y clona la versión congelada `v1.1.0`:

```bash
cat <<'EOF' > ~/.ssh/config
Host github.com
  HostName github.com
  User git
  IdentityFile ~/.ssh/pascal_deploy
  IdentitiesOnly yes
EOF
chmod 600 ~/.ssh/config

git clone git@github.com:TU_USUARIO/drugs-concomitant-pascal.git ~/pascal
cd ~/pascal
git checkout v1.1.0
```

---

## 4. Configurar `.env`, Cubo Curado y levantar con HTTPS automático

```bash
cd ~/pascal
cp .env.example .env
nano .env
```

Contenido recomendado para producción (reemplaza `pascalmed.org` por tu dominio real):

```env
PASCAL_ENABLE_LIVE_APIS=false
PASCAL_ENABLE_CIMA_BARCODE_LOOKUP=true
PASCAL_ENABLE_DOCS=false
PASCAL_CORS_ORIGINS=["https://pascalmed.org","https://www.pascalmed.org"]
NEXT_PUBLIC_SITE_URL=https://pascalmed.org
PASCAL_PILOT_DOMAIN=pascalmed.org
```

*(Opcional recomendado — copia rápida del Cubo precalentado con FAERS/CIMA/192.566 pares desde tu PC en ~15 segundos):*
```powershell
# Desde tu PC Windows (en d:\proyecto_farmaco_poblacional):
scp backend\pascal_cache.db pascal@IP_DEL_VPS:~/pascal/backend/seed/pascal_cache.db
```
*(Si omites el `scp`, el contenedor igualmente descargará e ingestará DDInter 2.0 automáticamente en el primer arranque mediante `bootstrap_cube.py`; tarda ~60–90 s la primera vez antes de pasar a estado `healthy`.)*

Arranca producción con HTTPS automático:

```bash
cd ~/pascal
docker compose -f docker-compose.yml -f docker-compose.pilot.yml up -d --build
```

### Verificación en vivo (30 segundos)

```bash
curl -fsS https://pascalmed.org/api/v1/health/ready
```

Debe responder `"status": "ok"`, `"version": "1.1.0"`, `"ddinter_ready": true`, `"cube_mode_offline_first": true` y `"ddinter_pairs_loaded": 192566`.

---

## 5. Flujo seguro de actualizaciones continuas y rollback

### Publicar una nueva versión validada (ej. `v1.1.1`)
1. En tu PC: pruebas locales → `pytest` (44/44 verde) → `git commit` + `git tag v1.1.1` → `git push origin main --tags`.
2. Confirma que el check **Pascal CI** en GitHub pasó en verde.
3. En el VPS:
   ```bash
   cd ~/pascal
   git fetch --tags
   git checkout v1.1.1
   docker compose -f docker-compose.yml -f docker-compose.pilot.yml up -d --build
   curl -fsS https://pascalmed.org/api/v1/health/ready
   ```

### Rollback instantáneo si algo no convence
```bash
cd ~/pascal
git checkout v1.1.0
docker compose -f docker-compose.yml -f docker-compose.pilot.yml up -d --build
```

### Refresco mensual supervisado del Cubo Curado (sin caída)
```bash
cd ~/pascal
docker compose exec backend python scripts/refresh_knowledge_cube.py --cima --cpic --openfda --missing-only --limit 80 --diff-out /app/data/cube_diff_report.md
docker compose exec backend cat /app/data/cube_diff_report.md
```
Revisa también la demanda anónima (0 % PHI) de marcas comerciales faltantes:
```bash
curl -fsS https://pascalmed.org/api/v1/cube/status
```
