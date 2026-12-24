/**
 * Concomitant Pascal — Air-Gapped Ed25519 v2 Trial License Issuer Worker (v2.44.0 · 0% PHI).
 *
 * Architecture & Privacy Guarantees:
 * - Completely decoupled from the clinical VPS (zero shared DB, zero PHI, zero clinical traffic).
 * - Deduplicates 14-day no-card Pro trials by storing ONLY `SHA-256(normalized_email + salt)`
 *   in Cloudflare KV with automatic 90-day TTL expiration (raw email is NEVER persisted or logged).
 * - Signs stateless Ed25519 v2 `pro_trial` keys verifiable in <0.05 ms by FastAPI & browser.
 * - Optional Cloudflare Turnstile check + optional transactional email delivery via `ctx.waitUntil`.
 */

import { createHash } from "node:crypto";
import { issueV2LicenseToken } from "./ed25519";

export interface LicenseIssuerEnv {
  TRIAL_LEDGER?: KVNamespace;
  PUBLIC_APP_ORIGIN?: string;
  ALLOWED_ORIGINS?: string;
  TRIAL_DAYS?: string;
  TRIAL_DEDUP_DAYS?: string;
  KEY_ID?: string;
  ED25519_PRIVATE_KEY_B64?: string;
  EMAIL_HASH_SALT?: string;
  TURNSTILE_SECRET_KEY?: string;
  RESEND_API_KEY?: string;
  EMAIL_FROM?: string;
}

const MAX_BODY_BYTES = 4096;
const EMAIL_RE = /^[a-z0-9._%+-]{1,64}@[a-z0-9.-]{2,190}\.[a-z]{2,24}$/i;

const DISPOSABLE_EMAIL_DOMAINS = new Set([
  "mailinator.com",
  "guerrillamail.com",
  "10minutemail.com",
  "tempmail.com",
  "temp-mail.org",
  "yopmail.com",
  "throwawaymail.com",
  "trashmail.com",
  "sharklasers.com",
  "getnada.com",
]);

function resolveCorsOrigin(request: Request, env: LicenseIssuerEnv): string | null {
  const origin = request.headers.get("Origin");
  if (!origin) return null;
  const allowed = (env.ALLOWED_ORIGINS || "https://drugsconcomitant.com,https://www.drugsconcomitant.com")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  return allowed.includes(origin) ? origin : null;
}

function buildCorsHeaders(request: Request, env: LicenseIssuerEnv): Record<string, string> {
  const allowedOrigin = resolveCorsOrigin(request, env);
  const headers: Record<string, string> = {
    "Vary": "Origin",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  };
  if (allowedOrigin) {
    headers["Access-Control-Allow-Origin"] = allowedOrigin;
    headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS";
    headers["Access-Control-Allow-Headers"] = "Content-Type";
    headers["Access-Control-Max-Age"] = "600";
  }
  return headers;
}

function jsonResponse(
  body: Record<string, unknown>,
  status: number,
  request: Request,
  env: LicenseIssuerEnv,
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...buildCorsHeaders(request, env),
    },
  });
}

function sha256Hex(value: string, salt: string): string {
  return createHash("sha256").update(`${salt}:${value}`, "utf-8").digest("hex");
}

function sanitizeRoleLabel(raw: unknown): string {
  if (typeof raw !== "string") return "Profesional Clínico";
  const cleaned = raw.replace(/[^\p{L}\p{N}\s./-]/gu, " ").replace(/\s+/g, " ").trim();
  return cleaned.slice(0, 48) || "Profesional Clínico";
}

async function readBoundedJson(request: Request): Promise<Record<string, unknown> | null> {
  const contentLen = Number(request.headers.get("Content-Length") || "0");
  if (Number.isFinite(contentLen) && contentLen > MAX_BODY_BYTES) {
    return null;
  }
  const reader = request.body?.getReader();
  if (!reader) return null;
  const chunks: Uint8Array[] = [];
  let total = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      if (value) {
        total += value.byteLength;
        if (total > MAX_BODY_BYTES) {
          await reader.cancel();
          return null;
        }
        chunks.push(value);
      }
    }
  } finally {
    reader.releaseLock();
  }
  const rawText = new TextDecoder().decode(Buffer.concat(chunks));
  try {
    const parsed: unknown = JSON.parse(rawText);
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return null;
    return parsed as Record<string, unknown>;
  } catch {
    return null;
  }
}

async function verifyTurnstileIfConfigured(
  token: string,
  ip: string,
  env: LicenseIssuerEnv,
): Promise<boolean> {
  const secret = (env.TURNSTILE_SECRET_KEY || "").trim();
  if (!secret) return true;
  if (!token) return false;
  const form = new URLSearchParams({ secret, response: token, remoteip: ip });
  const resp = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", {
    method: "POST",
    body: form,
  });
  if (!resp.ok) return false;
  const data = (await resp.json()) as { success?: boolean };
  return Boolean(data.success);
}

async function sendMagicLinkEmailOptional(
  recipientEmail: string,
  activationUrl: string,
  expiresAtIso: string,
  env: LicenseIssuerEnv,
): Promise<void> {
  const apiKey = (env.RESEND_API_KEY || "").trim();
  if (!apiKey) return;
  const from = (env.EMAIL_FROM || "Concomitant Pascal <soporte@drugsconcomitant.com>").trim();
  const html = [
    "<p>Tu <strong>Prueba Pro de 14 días (sin tarjeta)</strong> para Concomitant Pascal está lista.</p>",
    `<p><a href="${activationUrl}" style="display:inline-block;padding:12px 20px;background:#3730a3;color:#fff;text-decoration:none;border-radius:8px;font-weight:bold;">Activar Pascal Pro en 1 clic</a></p>`,
    `<p>Vigencia hasta: <strong>${expiresAtIso}</strong> · Arquitectura 0 % PHI (la llave se valida en tu dispositivo sin cuentas ni contraseñas).</p>`,
    "<p>Si prefieres activar en otro navegador, copia el enlace desde el botón anterior. Para pilotos hospitalarios (≤40 fármacos · 4 ejes · petitorio en stock), responde a soporte@drugsconcomitant.com.</p>",
  ].join("");

  const resp = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      from,
      to: [recipientEmail],
      subject: "Tu Prueba Pro de 14 días — Concomitant Pascal",
      html,
    }),
  });
  if (!resp.ok) {
    console.error(
      JSON.stringify({
        event: "trial_email_delivery_failed",
        status: resp.status,
      }),
    );
  }
}

export default {
  async fetch(
    request: Request,
    env: LicenseIssuerEnv,
    ctx: ExecutionContext,
  ): Promise<Response> {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: buildCorsHeaders(request, env) });
    }

    if (request.method === "GET" && (url.pathname === "/health" || url.pathname === "/v1/health")) {
      return jsonResponse(
        {
          status: "ok",
          service: "pascal-license-issuer",
          version: "2.44.0",
          zero_phi: true,
          signing_configured: Boolean((env.ED25519_PRIVATE_KEY_B64 || "").trim()),
        },
        200,
        request,
        env,
      );
    }

    if (request.method === "POST" && url.pathname === "/v1/trial/request") {
      const privB64 = (env.ED25519_PRIVATE_KEY_B64 || "").trim();
      const salt = (env.EMAIL_HASH_SALT || "").trim();
      if (!privB64 || !salt) {
        console.error(JSON.stringify({ event: "issuer_misconfigured", path: url.pathname }));
        return jsonResponse(
          {
            ok: false,
            detail_es: "El emisor automático de pruebas aún no está configurado en este entorno.",
          },
          503,
          request,
          env,
        );
      }

      const body = await readBoundedJson(request);
      if (!body) {
        return jsonResponse(
          { ok: false, detail_es: "Solicitud JSON inválida o demasiado grande." },
          400,
          request,
          env,
        );
      }

      const rawEmail = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
      if (!EMAIL_RE.test(rawEmail)) {
        return jsonResponse(
          { ok: false, detail_es: "Ingresa un correo electrónico profesional válido." },
          422,
          request,
          env,
        );
      }
      const domain = rawEmail.split("@")[1] || "";
      if (DISPOSABLE_EMAIL_DOMAINS.has(domain)) {
        return jsonResponse(
          {
            ok: false,
            detail_es: "Usa un correo profesional o institucional habitual (dominios temporales no admitidos).",
          },
          422,
          request,
          env,
        );
      }

      const clientIp = request.headers.get("CF-Connecting-IP") || "0.0.0.0";
      const turnstileToken = typeof body.turnstile_token === "string" ? body.turnstile_token.trim() : "";
      const humanOk = await verifyTurnstileIfConfigured(turnstileToken, clientIp, env);
      if (!humanOk) {
        return jsonResponse(
          { ok: false, detail_es: "Verificación anti-bot incompleta. Intenta nuevamente." },
          403,
          request,
          env,
        );
      }

      const emailHash = sha256Hex(rawEmail, salt);
      const ipDayKey = `ip:${sha256Hex(`${clientIp}:${new Date().toISOString().slice(0, 10)}`, salt)}`;
      const emailKey = `trial:${emailHash}`;
      const dedupDays = Math.max(14, Math.min(365, Number.parseInt(env.TRIAL_DEDUP_DAYS || "90", 10) || 90));
      const trialDays = Math.max(7, Math.min(30, Number.parseInt(env.TRIAL_DAYS || "14", 10) || 14));

      if (env.TRIAL_LEDGER) {
        const ipHitsRaw = await env.TRIAL_LEDGER.get(ipDayKey);
        const ipHits = Number.parseInt(ipHitsRaw || "0", 10) || 0;
        if (ipHits >= 12) {
          return jsonResponse(
            {
              ok: false,
              detail_es: "Demasiadas solicitudes de prueba desde esta red hoy. Intenta mañana o escribe a soporte@drugsconcomitant.com.",
            },
            429,
            request,
            env,
          );
        }

        const existingExp = await env.TRIAL_LEDGER.get(emailKey);
        if (existingExp) {
          return jsonResponse(
            {
              ok: false,
              already_issued: true,
              detail_es:
                "Ya se emitió una Prueba Pro de 14 días para este correo en los últimos 90 días. Tus alertas de seguridad y 3 resoluciones complejas/mes siguen activas gratis.",
            },
            409,
            request,
            env,
          );
        }
      }

      const roleLabel = sanitizeRoleLabel(body.role_label);
      const issued = issueV2LicenseToken({
        privateKeyB64: privB64,
        plan: "pro_trial",
        holderHint: `Prueba 14d · ${roleLabel}`,
        daysValid: trialDays,
        seats: 1,
        hospitalEnabled: false,
        isTrial: true,
        dailyQuota: 25,
        keyId: (env.KEY_ID || "k1").trim() || "k1",
      });

      const appOrigin = (env.PUBLIC_APP_ORIGIN || "https://drugsconcomitant.com").replace(/\/+$/, "");
      const activationUrl = `${appOrigin}/#pascal_key=${encodeURIComponent(issued.token)}`;

      if (env.TRIAL_LEDGER) {
        const ttlSec = dedupDays * 86_400;
        const ipHitsRaw = await env.TRIAL_LEDGER.get(ipDayKey);
        const nextIpHits = (Number.parseInt(ipHitsRaw || "0", 10) || 0) + 1;
        await Promise.all([
          env.TRIAL_LEDGER.put(emailKey, issued.expiresAtIso, { expirationTtl: ttlSec }),
          env.TRIAL_LEDGER.put(ipDayKey, String(nextIpHits), { expirationTtl: 86_400 }),
        ]);
      }

      ctx.waitUntil(sendMagicLinkEmailOptional(rawEmail, activationUrl, issued.expiresAtIso, env));

      console.log(
        JSON.stringify({
          event: "trial_issued",
          plan: issued.plan,
          jti: issued.jti,
          expires_at_iso: issued.expiresAtIso,
          zero_phi: true,
        }),
      );

      return jsonResponse(
        {
          ok: true,
          plan: issued.plan,
          token: issued.token,
          activation_url: activationUrl,
          expires_at_iso: issued.expiresAtIso,
          days_valid: trialDays,
          email_dispatched: Boolean((env.RESEND_API_KEY || "").trim()),
          detail_es: `Prueba Pro activada por ${trialDays} días (hasta ${issued.expiresAtIso}) sin tarjeta.`,
        },
        200,
        request,
        env,
      );
    }

    return jsonResponse({ ok: false, detail_es: "Ruta no encontrada." }, 404, request, env);
  },
} satisfies ExportedHandler<LicenseIssuerEnv>;
