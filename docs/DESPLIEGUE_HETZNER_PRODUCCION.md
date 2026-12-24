# Guía de Despliegue en Producción — Pascal `v1.1.0`
**Arquitectura:** GitHub Privado + Cloudflare Free (USD 0) + VPS Hetzner Cloud (4 GB RAM · ~USD 6–7/mes) + Docker + Caddy HTTPS

Esta configuración maximiza **costo-beneficio** (tarifa fija ~USD 7–8/mes incluyendo dominio, inmune a picos virales), **privacidad 0 % PHI**, **resguardo del código en repositorio privado** y **actualizaciones seguras con rollback por versión (`tag`)**.

---

## 1. Preparación previa (15 minutos, una sola vez)

1. **Repositorio privado en GitHub (USD 0):**
   - Repositorio privado creado: `https://github.com/andres-pascal/pascaldrugs.git`.
   - Desde tu PC en `d:\proyecto_farmaco_poblacional`, conecta y sube `main` y la etiqueta `v1.1.0`:
     ```powershell
     git remote add origin https://github.com/andres-pascal/pascaldrugs.git
     git push -u origin main
     git push origin v1.1.0
     ```
   - GitHub Actions (`.github/workflows/ci.yml`) ejecutará automáticamente los **44 tests `pytest`** + **lint/build Next.js** en cada `push`.

2. **Dominio + Cloudflare Free (USD 0/mes — ya activo: `drugsconcomitant.com`):**
   - Dominio registrado en Cloudflare Registrar: **`drugsconcomitant.com`** (WHOIS privacy y renovación automática activos).
   - En Cloudflare → `drugsconcomitant.com` → **SSL/TLS → Overview**: configura el modo en **`Full (strict)`**.

3. **Servidor VPS en Hetzner Cloud (~USD 6–7/mes):**
   - Crea un servidor **Ubuntu 24.04 LTS**, **2 vCPU / 4 GB RAM / 40 GB NVMe** (ej. `CX23`/`CPX21` o `CAX11` ARM) con **IPv4 pública**.
   - **Ubicación sugerida:**
     - Si el foco inicial principal es **LATAM**: `Ashburn, VA (US-East)` (baja latencia hacia Colombia, México, Chile, Perú y Argentina; además Cloudflare cachea activos estáticos localmente).
     - Si el foco inicial principal es **España / Europa**: `Falkenstein / Nuremberg (DE)`.
   - Agrega tu llave SSH pública al crear el servidor.
   - En **Cloudflare → `drugsconcomitant.com` → DNS**, crea un registro `A`:
     - Name: `@`, IPv4: `IP_DEL_VPS`, Proxy status: **DNS only (nube gris)** durante el primer arranque para que Caddy emita el certificado TLS sin fricción; una vez verifique HTTPS, cámbialo a **Proxied (nube naranja)**.
     - *(Opcional para `www`: agrega un registro `CNAME` `www` → `@` en Proxied + una regla gratuita en Cloudflare **Rules → Redirect Rules** que redirija `www.drugsconcomitant.com` → `https://drugsconcomitant.com`.)*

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

git clone git@github.com:andres-pascal/pascaldrugs.git ~/pascal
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

Contenido recomendado para producción (`drugsconcomitant.com`):

```env
PASCAL_ENABLE_LIVE_APIS=false
PASCAL_ENABLE_CIMA_BARCODE_LOOKUP=true
PASCAL_ENABLE_DOCS=false
PASCAL_ADMIN_STATUS_TOKEN=<token-admin-aleatorio>
PASCAL_HOSPITAL_ACCESS_CODE=<clave-hospitalaria>
PASCAL_CORS_ORIGINS=["https://drugsconcomitant.com","https://www.drugsconcomitant.com","https://clinico.drugsconcomitant.com","https://wgs.drugsconcomitant.com","capacitor://localhost","https://localhost"]
NEXT_PUBLIC_SITE_URL=https://drugsconcomitant.com
PASCAL_PILOT_DOMAIN=drugsconcomitant.com
```

*(Opcional recomendado — copia rápida del Cubo Comercial Limpio precalentado con snapshots FAERS/CIMA/CPIC desde tu PC en ~15 segundos):*
```powershell
# Desde tu PC Windows (en d:\proyecto_farmaco_poblacional):
scp backend\pascal_cache.db pascal@IP_DEL_VPS:~/pascal/backend/seed/pascal_cache.db
```
*(Si omites el `scp`, el contenedor arranca igualmente en modo Clean-Room Comercial `enable_ddinter=false` usando los catálogos deterministas empaquetados y `bootstrap_cube.py` inicializa SQLite WAL en segundos.)*

Arranca producción con HTTPS automático:

```bash
cd ~/pascal
bash deploy.sh
```

### Verificación en vivo (30 segundos)

```bash
curl -fsS https://drugsconcomitant.com/api/v1/health/ready
```

Debe responder `"status": "ok"`, `"commercial_clean_cube": true`, `"ddinter_enabled": false` y `"cube_mode_offline_first": true`.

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
   curl -fsS https://drugsconcomitant.com/api/v1/health/ready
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
curl -fsS https://drugsconcomitant.com/api/v1/cube/status
```
