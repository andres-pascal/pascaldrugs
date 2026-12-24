/**
 * Pure Fetch API Client for Query & Action Cube v3.1 (DOM-free · portable to Expo/React Native).
 * Connects directly to FastAPI /api/v1/cube/{kb/manifest, query, triage-decision, passport/export}.
 */

import type {
  CubeQueryRequest,
  CubeSliceResponse,
  KbManifestStatus,
  PassportExportRequest,
  PassportExportResponse,
  TriageDecisionRequest,
  TriageDecisionResponse,
} from "./types";

const DEFAULT_API_BASE = process.env.NEXT_PUBLIC_API_BASE || "/api/v1";

async function cubeFetch<T>(
  path: string,
  init: RequestInit,
  apiBase = DEFAULT_API_BASE,
  timeoutMs = 25_000,
): Promise<T> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const res = await fetch(`${apiBase.replace(/\/$/, "")}${path}`, {
      ...init,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(init.headers || {}),
      },
    });
    if (!res.ok) {
      let detail = `Error HTTP ${res.status}`;
      try {
        const errBody = (await res.json()) as { detail?: string };
        if (errBody?.detail) detail = String(errBody.detail);
      } catch {
        // ignore JSON parse failure
      }
      throw new Error(detail);
    }
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}

export function fetchCubeKbManifest(apiBase = DEFAULT_API_BASE): Promise<KbManifestStatus> {
  return cubeFetch<KbManifestStatus>("/cube/kb/manifest", { method: "GET" }, apiBase);
}

export function queryCubeV31(
  payload: CubeQueryRequest,
  apiBase = DEFAULT_API_BASE,
): Promise<CubeSliceResponse> {
  return cubeFetch<CubeSliceResponse>(
    "/cube/query",
    { method: "POST", body: JSON.stringify(payload) },
    apiBase,
  );
}

export function evaluateCubeTriage(
  payload: TriageDecisionRequest,
  apiBase = DEFAULT_API_BASE,
): Promise<TriageDecisionResponse> {
  return cubeFetch<TriageDecisionResponse>(
    "/cube/triage-decision",
    { method: "POST", body: JSON.stringify(payload) },
    apiBase,
  );
}

export function exportCubePassport(
  payload: PassportExportRequest,
  apiBase = DEFAULT_API_BASE,
): Promise<PassportExportResponse> {
  return cubeFetch<PassportExportResponse>(
    "/cube/passport/export",
    { method: "POST", body: JSON.stringify(payload) },
    apiBase,
  );
}
