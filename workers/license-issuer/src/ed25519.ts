/**
 * Stateless Zero-PHI Ed25519 v2 License Token Signer & Verifier.
 *
 * Byte-for-byte wire-compatible with `backend/app/services/pro_license.py`:
 *   Format: `PASCAL-PRO.<payload_b64url>.<sig_b64url>`
 *   Payload JSON: deterministic sorted keys, compact UTF-8 separators (`:` / `,`), matching Python
 *   `json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")`.
 *
 * Uses `node:crypto` (enabled via `nodejs_compat`) with PKCS#8 / SPKI DER wrappers for raw 32-byte keys.
 */

import { createPrivateKey, createPublicKey, randomUUID, sign, verify } from "node:crypto";

export const TOKEN_PREFIX = "PASCAL-PRO";

// RFC 8410 ASN.1 DER prefixes for raw 32-byte Ed25519 private (PKCS#8) and public (SPKI) keys
const ED25519_PKCS8_PREFIX = Buffer.from("302e020100300506032b657004220420", "hex");
const ED25519_SPKI_PREFIX = Buffer.from("302a300506032b6570032100", "hex");

export type TrialPlanTier =
  | "pro_trial"
  | "residente"
  | "pro_clinico"
  | "farmacia"
  | "campus"
  | "hospital_pilot"
  | "hospital_servicio"
  | "hospital_institucional";

export interface IssueV2LicenseOptions {
  privateKeyB64: string;
  plan?: TrialPlanTier;
  holderHint?: string;
  daysValid?: number;
  seats?: number;
  hospitalEnabled?: boolean;
  isTrial?: boolean;
  features?: string[];
  dailyQuota?: number;
  keyId?: string;
  jti?: string;
  issuedOn?: Date;
}

export interface IssuedV2LicenseResult {
  token: string;
  jti: string;
  issuedAtIso: string;
  expiresAtIso: string;
  plan: TrialPlanTier;
}

export function b64urlEncode(buf: Uint8Array): string {
  return Buffer.from(buf)
    .toString("base64")
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/g, "");
}

export function b64urlDecode(encoded: string): Buffer {
  const cleaned = encoded.trim().replace(/-/g, "+").replace(/_/g, "/");
  const pad = (4 - (cleaned.length % 4)) % 4;
  return Buffer.from(cleaned + "=".repeat(pad), "base64");
}

/** Deterministic compact JSON serialization with lexicographically sorted keys (matches Python json.dumps). */
export function canonicalJsonEncode(value: unknown): string {
  if (value === null || typeof value !== "object") {
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) {
    return `[${value.map((item) => canonicalJsonEncode(item)).join(",")}]`;
  }
  const obj = value as Record<string, unknown>;
  const keys = Object.keys(obj).sort();
  return `{${keys
    .filter((k) => obj[k] !== undefined)
    .map((k) => `${JSON.stringify(k)}:${canonicalJsonEncode(obj[k])}`)
    .join(",")}}`;
}

function isoDateUtc(d: Date): string {
  return d.toISOString().slice(0, 10);
}

export function issueV2LicenseToken(opts: IssueV2LicenseOptions): IssuedV2LicenseResult {
  const rawPriv = b64urlDecode(opts.privateKeyB64);
  if (rawPriv.length !== 32) {
    throw new Error("ED25519_PRIVATE_KEY_B64 must decode to 32 raw bytes.");
  }

  const plan: TrialPlanTier = opts.plan ?? "pro_trial";
  const now = opts.issuedOn ?? new Date();
  const daysValid = Math.max(1, Math.min(3650, Math.round(opts.daysValid ?? 14)));
  const expDate = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + daysValid));
  const issuedAtIso = isoDateUtc(now);
  const expiresAtIso = isoDateUtc(expDate);
  const jti = (opts.jti?.trim() || randomUUID().replace(/-/g, "").slice(0, 16));
  const hosp =
    opts.hospitalEnabled ??
    (plan === "hospital_pilot" || plan === "hospital_servicio" || plan === "hospital_institucional");
  const trial = opts.isTrial ?? (plan === "pro_trial" || plan === "hospital_pilot");
  const feats = opts.features ?? ["opt", "pro_docs", "hce", "protocols", "formulary"];
  const qday = Math.max(1, Math.round(opts.dailyQuota ?? 25));

  const payload: Record<string, unknown> = {
    v: 2,
    plan,
    sub: (opts.holderHint?.trim() || "Prueba Pro 14 días").slice(0, 60),
    seats: Math.max(1, Math.round(opts.seats ?? 1)),
    iat: issuedAtIso,
    exp: expiresAtIso,
    hosp,
    trial,
    feats,
    qday,
    jti,
    kid: (opts.keyId?.trim() || "k1").slice(0, 16),
  };

  const payloadBytes = Buffer.from(canonicalJsonEncode(payload), "utf-8");
  const payloadB64 = b64urlEncode(payloadBytes);
  const signingInput = Buffer.from(`${TOKEN_PREFIX}.${payloadB64}`, "ascii");
  const pkcs8Der = Buffer.concat([ED25519_PKCS8_PREFIX, rawPriv]);
  const privKey = createPrivateKey({ key: pkcs8Der, format: "der", type: "pkcs8" });
  const sigBytes = sign(null, signingInput, privKey);

  const token = `${TOKEN_PREFIX}.${payloadB64}.${b64urlEncode(sigBytes)}`;
  return { token, jti, issuedAtIso, expiresAtIso, plan };
}

export function verifyV2LicenseSignature(token: string, publicKeyB64: string): boolean {
  const parts = token.trim().split(".");
  if (parts.length !== 3 || parts[0] !== TOKEN_PREFIX) return false;
  const rawPub = b64urlDecode(publicKeyB64);
  if (rawPub.length !== 32) return false;
  const signingInput = Buffer.from(`${TOKEN_PREFIX}.${parts[1]}`, "ascii");
  const sigBytes = b64urlDecode(parts[2]);
  const spkiDer = Buffer.concat([ED25519_SPKI_PREFIX, rawPub]);
  const pubKey = createPublicKey({ key: spkiDer, format: "der", type: "spki" });
  return verify(null, signingInput, pubKey, sigBytes);
}
