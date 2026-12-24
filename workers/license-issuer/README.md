# Pascal License Issuer (`licencias.drugsconcomitant.com`)

Worker air-gapped en **Cloudflare Workers (plan Free: 100.000 req/día)** que emite llaves **Ed25519 v2** de Prueba Pro de 14 días sin tarjeta (`0 % PHI`).

## Privacidad 0 % PHI
- Aislado del VPS clínico (`drugsconcomitant.com`).
- Nunca almacena ni registra correos electrónicos en claro: únicamente persiste `SHA-256(email + salt)` en Cloudflare KV con TTL automático de 90 días para evitar abuso de pruebas repetidas.
- Las llaves emitidas (`PASCAL-PRO.<payload>.<sig>`) son 100 % compatibles byte a byte con `backend/app/services/pro_license.py` (`<0,05 ms` en RAM).

## Despliegue en 3 minutos (0 USD)

```bash
cd workers/license-issuer
npm install
npx wrangler login

# 1. Crear KV de deduplicación 90 días y pegar el ID en wrangler.jsonc
npx wrangler kv namespace create TRIAL_LEDGER

# 2. Cargar secretos (misma llave privada Ed25519 cuyo par público está en el VPS)
npx wrangler secret put ED25519_PRIVATE_KEY_B64
npx wrangler secret put EMAIL_HASH_SALT
# Opcionales:
# npx wrangler secret put TURNSTILE_SECRET_KEY
# npx wrangler secret put RESEND_API_KEY

# 3. Desplegar Worker y enlazar dominio personalizado licencias.drugsconcomitant.com
npx wrangler deploy
```

Luego agrega en `frontend/.env` / build de producción:
```bash
NEXT_PUBLIC_LICENSE_ISSUER_URL=https://licencias.drugsconcomitant.com
```
