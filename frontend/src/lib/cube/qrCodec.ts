/**
 * 100% Offline CUBE31: QR Passport Codec (RFC 1950 zlib + base64url, <= 1,800 bytes).
 * Compatible byte-for-byte with Python `zlib.compress` / `base64.urlsafe_b64encode` in specialist_passport.py.
 * Uses `fflate.zlibSync` / `fflate.unzlibSync` (DOM-free: works in Web, Worker, Node/Vitest, React Native).
 */

import { strFromU8, strToU8, unzlibSync, zlibSync } from "fflate";
import type { CompactQrPayload } from "./types";

const PREFIX = "CUBE31:";
const B64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

function bytesToBase64Url(bytes: Uint8Array): string {
  let out = "";
  for (let i = 0; i < bytes.length; i += 3) {
    const b0 = bytes[i];
    const has1 = i + 1 < bytes.length;
    const has2 = i + 2 < bytes.length;
    const b1 = has1 ? bytes[i + 1] : 0;
    const b2 = has2 ? bytes[i + 2] : 0;
    const triple = (b0 << 16) | (b1 << 8) | b2;
    out += B64_ALPHABET[(triple >> 18) & 0x3f];
    out += B64_ALPHABET[(triple >> 12) & 0x3f];
    out += has1 ? B64_ALPHABET[(triple >> 6) & 0x3f] : "=";
    out += has2 ? B64_ALPHABET[triple & 0x3f] : "=";
  }
  return out;
}

function base64UrlToBytes(input: string): Uint8Array {
  const clean = input.trim().replace(/\s+/g, "").replace(/\+/g, "-").replace(/\//g, "_");
  const lookup = new Int16Array(128).fill(-1);
  for (let i = 0; i < B64_ALPHABET.length; i++) {
    lookup[B64_ALPHABET.charCodeAt(i)] = i;
  }
  const unpadded = clean.replace(/=+$/, "");
  const byteLen = Math.floor((unpadded.length * 3) / 4);
  const out = new Uint8Array(byteLen);
  let pos = 0;
  for (let i = 0; i < unpadded.length; i += 4) {
    const c0 = lookup[unpadded.charCodeAt(i)] ?? -1;
    const c1 = lookup[unpadded.charCodeAt(i + 1)] ?? -1;
    const c2 = i + 2 < unpadded.length ? (lookup[unpadded.charCodeAt(i + 2)] ?? 0) : 0;
    const c3 = i + 3 < unpadded.length ? (lookup[unpadded.charCodeAt(i + 3)] ?? 0) : 0;
    if (c0 < 0 || c1 < 0) {
      throw new Error("Código QR CUBE31 corrupto (base64url inválido).");
    }
    const triple = (c0 << 18) | (c1 << 12) | (c2 << 6) | c3;
    if (pos < byteLen) out[pos++] = (triple >> 16) & 0xff;
    if (pos < byteLen) out[pos++] = (triple >> 8) & 0xff;
    if (pos < byteLen) out[pos++] = triple & 0xff;
  }
  return out;
}

export function isCube31QrPayload(text: string): boolean {
  return text.trim().startsWith(PREFIX);
}

export function encodeCube31QrPayload(payload: CompactQrPayload): string {
  const jsonBytes = strToU8(JSON.stringify(payload));
  const compressed = zlibSync(jsonBytes, { level: 9 });
  return `${PREFIX}${bytesToBase64Url(compressed)}`;
}

export function decodeCube31QrPayload(encoded: string): CompactQrPayload {
  const trimmed = encoded.trim();
  if (!trimmed.startsWith(PREFIX)) {
    throw new Error("Prefijo inválido: se esperaba 'CUBE31:'.");
  }
  const b64 = trimmed.slice(PREFIX.length);
  const compressed = base64UrlToBytes(b64);
  const decompressed = unzlibSync(compressed);
  const parsed = JSON.parse(strFromU8(decompressed)) as CompactQrPayload;
  if (!parsed || typeof parsed.v !== "string" || !Array.isArray(parsed.pgx)) {
    throw new Error("Estructura CUBE31 inválida tras descompresión.");
  }
  return parsed;
}
