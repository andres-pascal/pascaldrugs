"use client";

import {
  buildDefaultPrintableScheduleConfig,
  resolveScheduleRow,
} from "./schedulePrintUtils";
import type {
  AnalyzeResponse,
  DailySchedulePlan,
  PatientProfileInput,
  PrintableScheduleConfig,
  ProClinicBranding,
} from "./types";

const ALLERGY_LABELS_ES: Record<string, string> = {
  penicillin_betalactam: "Penicilinas / Betalactámicos",
  sulfonamide: "Sulfamidas",
  nsaid_aspirin: "AINEs / Aspirina",
  penicillin: "Penicilinas / Betalactámicos",
  sulfonamides: "Sulfamidas",
  nsaids: "AINEs / Aspirina",
  opioids: "Opioides",
  macrolides: "Macrólidos",
  fluoroquinolones: "Fluoroquinolonas",
  iodine_contrast: "Contraste yodado",
  latex: "Látex",
  statins: "Estatinas",
  ace_inhibitors: "IECA (angioedema/tos)",
};

const PED_BAND_LABELS_ES: Record<string, string> = {
  "0-2": "Lactante (0–2 años)",
  "3-5": "Preescolar (3–5 años)",
  "6-11": "Escolar (6–11 años)",
  "12-17": "Adolescente (12–17 años)",
};

/** Universal safe clipboard copy with textarea/execCommand fallback for iOS Safari & hospital WebViews. */
export async function copyTextSafe(text: string): Promise<boolean> {
  if (!text) return false;
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fall through to legacy textarea copy
    }
  }
  if (typeof document === "undefined") return false;
  try {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "true");
    ta.style.position = "fixed";
    ta.style.top = "-9999px";
    ta.style.left = "-9999px";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    ta.setSelectionRange(0, ta.value.length);
    const ok = document.execCommand("copy");
    document.body.removeChild(ta);
    return ok;
  } catch {
    return false;
  }
}

/** Native Web Share API helper with optional file attachment (PNG / .ics). */
export async function shareNativeMobile(payload: {
  title: string;
  text: string;
  url?: string;
  file?: File;
}): Promise<"shared" | "aborted" | "unsupported"> {
  if (typeof navigator === "undefined" || typeof navigator.share !== "function") {
    return "unsupported";
  }
  try {
    if (
      payload.file &&
      typeof navigator.canShare === "function" &&
      navigator.canShare({ files: [payload.file] })
    ) {
      await navigator.share({
        title: payload.title,
        text: payload.text,
        files: [payload.file],
      });
      return "shared";
    }
    await navigator.share({
      title: payload.title,
      text: payload.text,
      ...(payload.url ? { url: payload.url } : {}),
    });
    return "shared";
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      return "aborted";
    }
    return "unsupported";
  }
}

export function isAndroidUserAgent(): boolean {
  if (typeof navigator === "undefined") return false;
  return /Android/i.test(navigator.userAgent);
}

export function isMobileViewportOrTouch(): boolean {
  if (typeof window === "undefined") return false;
  return window.innerWidth < 640 || /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
}

/** Build RFC 6068 compliant mailto: URL using %20 (never '+') with safe length cap for iOS Mail / Android Gmail. */
export function buildSafeMailtoUrl(
  to: string,
  subject: string,
  body: string,
  maxUrlChars = 1850,
): { url: string; wasTruncated: boolean } {
  const recipient = encodeURIComponent(to.trim()).replace(/%40/g, "@").replace(/%2C/g, ",");
  const encSubj = encodeURIComponent(subject);
  const prefix = `mailto:${recipient}?subject=${encSubj}&body=`;
  const fullEncodedBody = encodeURIComponent(body);
  if (prefix.length + fullEncodedBody.length <= maxUrlChars) {
    return { url: `${prefix}${fullEncodedBody}`, wasTruncated: false };
  }

  // Trim body cleanly at line boundary so iOS Mail / Android Gmail never fail silently
  const suffixNote = "\n\n[Resumen acortado para app de correo móvil — puedes copiar el texto completo desde Pascal.]";
  const encSuffix = encodeURIComponent(suffixNote);
  const budget = Math.max(240, maxUrlChars - prefix.length - encSuffix.length);
  const lines = body.split("\n");
  let acc = "";
  for (const line of lines) {
    const candidate = acc ? `${acc}\n${line}` : line;
    if (encodeURIComponent(candidate).length > budget) break;
    acc = candidate;
  }
  if (!acc) {
    acc = body.slice(0, 260);
  }
  return {
    url: `${prefix}${encodeURIComponent(acc)}${encSuffix}`,
    wasTruncated: true,
  };
}

/** Extract critical profile clinical markers (allergies, pediatric weight, frailty, renal, hepatic, pregnancy). */
export function formatProfileClinicalMarkersEs(profile: Partial<PatientProfileInput> | undefined): {
  summaryTokens: string[];
  allergiesText: string | null;
  pediatricText: string | null;
} {
  if (!profile) return { summaryTokens: [], allergiesText: null, pediatricText: null };

  const tokens: string[] = [];
  let pediatricText: string | null = null;
  if (profile.age_band === "0-17") {
    const sub = profile.pediatric_sub_band ? PED_BAND_LABELS_ES[profile.pediatric_sub_band] || profile.pediatric_sub_band : "Pediatría (0–17 años)";
    const wt = typeof profile.weight_kg === "number" && profile.weight_kg > 0 ? ` · Peso ${profile.weight_kg} kg` : "";
    pediatricText = `${sub}${wt}`;
    tokens.push(pediatricText);
  } else if (profile.age_band) {
    tokens.push(`${profile.age_band} años`);
  }

  if (profile.is_frail_older_adult) tokens.push("Adulto mayor frágil");
  if (profile.pregnant) tokens.push("Embarazo");
  if (profile.lactating) tokens.push("Lactancia");
  if (profile.renal_status === "moderate_ckd") tokens.push("ERC moderada");
  if (profile.renal_status === "severe_ckd") tokens.push("Insuficiencia renal avanzada");
  if (profile.hepatic_status === "impaired") tokens.push("Enfermedad hepática");

  const allergyLabels = (profile.allergies || [])
    .map((a) => ALLERGY_LABELS_ES[a] || a)
    .filter(Boolean);
  const allergiesText = allergyLabels.length > 0 ? allergyLabels.join(", ") : null;
  if (allergiesText) {
    tokens.push(`ALERGIAS: ${allergiesText}`);
  }

  const highImpactPgx = (profile.known_genotypes || [])
    .filter(
      (g) =>
        g.phenotype !== "NM" &&
        g.phenotype !== "NEG" &&
        g.evidence_status !== "exploratory_raw_unconfirmed" &&
        (!g.assay_modality || g.assay_modality === "validated_pgx_report"),
    )
    .slice(0, 4)
    .map((g) => `${g.gene} ${g.diplotype ? `${g.diplotype} ` : ""}(${g.phenotype})`);
  if (highImpactPgx.length > 0) {
    tokens.push(`PGx: ${highImpactPgx.join(", ")}`);
  }

  return { summaryTokens: tokens, allergiesText, pediatricText };
}

/** Local daily adherence checklist (per profile + YYYY-MM-DD, 0% PHI on server). */
export const DAILY_TAKEN_STORAGE_KEY = "pascal_daily_taken_v1";
export const DAILY_TAKEN_UPDATED_EVENT = "pascal:taken-updated";
export type DailyTakenDoseMap = Record<string, string>;

function emitDailyTakenUpdated(profileKey: string): void {
  if (typeof window === "undefined") return;
  try {
    window.dispatchEvent(new CustomEvent(DAILY_TAKEN_UPDATED_EVENT, { detail: { profileKey } }));
  } catch {
    // Ignore CustomEvent issues in constrained environments
  }
}

export function getTodayLocalYmd(): string {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export function loadDailyTakenDoses(profileKey: string, dateYmd = getTodayLocalYmd()): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(DAILY_TAKEN_STORAGE_KEY);
    if (!raw) return {};
    const parsed = JSON.parse(raw) as Record<string, Record<string, string>>;
    return parsed[`${profileKey}::${dateYmd}`] || {};
  } catch {
    return {};
  }
}

export function toggleDailyTakenDose(
  profileKey: string,
  doseKey: string,
  dateYmd = getTodayLocalYmd(),
): Record<string, string> {
  if (typeof window === "undefined") return {};
  try {
    const raw = window.localStorage.getItem(DAILY_TAKEN_STORAGE_KEY);
    const parsed: Record<string, Record<string, string>> = raw ? JSON.parse(raw) : {};
    // Keep only last 14 days so localStorage stays tiny
    const bucketKey = `${profileKey}::${dateYmd}`;
    const current = { ...(parsed[bucketKey] || {}) };
    if (current[doseKey]) {
      delete current[doseKey];
    } else {
      const now = new Date();
      current[doseKey] = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    }
    parsed[bucketKey] = current;
    // Prune per-profile (keep last 14 days for EACH profile independently so 5 profiles never overwrite each other!)
    const byProfile: Record<string, string[]> = {};
    for (const k of Object.keys(parsed)) {
      const sep = k.lastIndexOf("::");
      const pKey = sep > 0 ? k.slice(0, sep) : "default";
      if (!byProfile[pKey]) byProfile[pKey] = [];
      byProfile[pKey].push(k);
    }
    for (const pKeys of Object.values(byProfile)) {
      pKeys.sort();
      if (pKeys.length > 14) {
        for (const oldKey of pKeys.slice(0, pKeys.length - 14)) {
          delete parsed[oldKey];
        }
      }
    }
    window.localStorage.setItem(DAILY_TAKEN_STORAGE_KEY, JSON.stringify(parsed));
    emitDailyTakenUpdated(profileKey);
    return current;
  } catch {
    return {};
  }
}

/** Explicitly mark a single dose as taken (idempotent, never un-checks if already marked). */
export function markSingleDoseTaken(
  profileKey: string,
  doseKey: string,
  dateYmd = getTodayLocalYmd(),
): Record<string, string> {
  const existing = loadDailyTakenDoses(profileKey, dateYmd);
  if (existing[doseKey]) return existing;
  return toggleDailyTakenDose(profileKey, doseKey, dateYmd);
}

/** Migrate today's taken checkmarks when a user saves their first named family profile. */
export function migrateDailyTakenDoses(
  fromProfileKey: string,
  toProfileKey: string,
  dateYmd = getTodayLocalYmd(),
): void {
  if (typeof window === "undefined" || !fromProfileKey || !toProfileKey || fromProfileKey === toProfileKey) {
    return;
  }
  try {
    const raw = window.localStorage.getItem(DAILY_TAKEN_STORAGE_KEY);
    if (!raw) return;
    const parsed = JSON.parse(raw) as Record<string, Record<string, string>>;
    const srcKey = `${fromProfileKey}::${dateYmd}`;
    const dstKey = `${toProfileKey}::${dateYmd}`;
    if (!parsed[srcKey] || Object.keys(parsed[srcKey]).length === 0) return;
    parsed[dstKey] = { ...(parsed[dstKey] || {}), ...parsed[srcKey] };
    window.localStorage.setItem(DAILY_TAKEN_STORAGE_KEY, JSON.stringify(parsed));
  } catch {
    // Ignore storage errors
  }
}

/** Mark an entire time-band's doses as taken in 1 tap (or unmark all if already complete). */
export function markSlotDosesTaken(
  profileKey: string,
  doseKeys: string[],
  dateYmd = getTodayLocalYmd(),
): Record<string, string> {
  if (typeof window === "undefined" || doseKeys.length === 0) return {};
  try {
    const raw = window.localStorage.getItem(DAILY_TAKEN_STORAGE_KEY);
    const parsed: Record<string, Record<string, string>> = raw ? JSON.parse(raw) : {};
    const bucketKey = `${profileKey}::${dateYmd}`;
    const current = { ...(parsed[bucketKey] || {}) };
    const allDone = doseKeys.every((dk) => Boolean(current[dk]));
    const now = new Date();
    const stamp = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
    for (const dk of doseKeys) {
      if (allDone) {
        delete current[dk];
      } else if (!current[dk]) {
        current[dk] = stamp;
      }
    }
    parsed[bucketKey] = current;
    window.localStorage.setItem(DAILY_TAKEN_STORAGE_KEY, JSON.stringify(parsed));
    emitDailyTakenUpdated(profileKey);
    return current;
  } catch {
    return {};
  }
}

export interface AdherenceDayPoint {
  ymd: string;
  dayCode: string;
  labelShort: string;
  takenCount: number;
  expectedCount: number;
  pct: number;
  isToday: boolean;
}

const JS_DAY_TO_CODE_ES = ["D", "L", "M", "X", "J", "V", "S"];

/** Return the last 7 local calendar days of adherence for a profile (0% PHI, strictly localStorage). */
export function get7DayAdherenceSummary(
  profileKey: string,
  expectedDailyDoses: number,
): AdherenceDayPoint[] {
  const safeExpected = Math.max(1, expectedDailyDoses);
  let parsed: Record<string, Record<string, string>> = {};
  if (typeof window !== "undefined") {
    try {
      const raw = window.localStorage.getItem(DAILY_TAKEN_STORAGE_KEY);
      if (raw) parsed = JSON.parse(raw) as Record<string, Record<string, string>>;
    } catch {
      parsed = {};
    }
  }
  const today = new Date();
  const points: AdherenceDayPoint[] = [];
  for (let offset = 6; offset >= 0; offset -= 1) {
    const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() - offset);
    const ymd = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const bucket = parsed[`${profileKey}::${ymd}`] || {};
    const takenCount = Object.keys(bucket).filter((k) => !k.startsWith("prn:")).length;
    const pct = Math.min(100, Math.round((takenCount / safeExpected) * 100));
    points.push({
      ymd,
      dayCode: JS_DAY_TO_CODE_ES[d.getDay()] || "?",
      labelShort: `${d.getDate()}/${d.getMonth() + 1}`,
      takenCount,
      expectedCount: safeExpected,
      pct,
      isToday: offset === 0,
    });
  }
  return points;
}

/** Auto-decrement stored stock_days_left based on elapsed local calendar days since last update. */
export function computeLiveStockDaysLeft(
  stockDaysLeft: number | null | undefined,
  stockUpdatedAtIso: string | null | undefined,
): number | null {
  if (typeof stockDaysLeft !== "number" || Number.isNaN(stockDaysLeft)) return null;
  if (!stockUpdatedAtIso) return Math.max(0, Math.round(stockDaysLeft));
  const parts = stockUpdatedAtIso.slice(0, 10).split("-").map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return Math.max(0, Math.round(stockDaysLeft));
  const savedDate = new Date(parts[0], parts[1] - 1, parts[2]);
  const now = new Date();
  const todayDate = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const elapsedDays = Math.max(0, Math.round((todayDate.getTime() - savedDate.getTime()) / 86_400_000));
  return Math.max(0, Math.round(stockDaysLeft) - elapsedDays);
}

/** Lightweight local regimen change mini-log ("Qué cambió hoy", 0% PHI on server). */
export const REGIMEN_CHANGELOG_STORAGE_KEY = "pascal_regimen_changelog_v1";

export interface RegimenChangeLogEntry {
  date_iso: string;
  date_label: string;
  summary: string;
}

export function loadRegimenChangelog(profileKey: string): RegimenChangeLogEntry[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(REGIMEN_CHANGELOG_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as Record<string, RegimenChangeLogEntry[]>;
    return parsed[profileKey || "default"] || [];
  } catch {
    return [];
  }
}

export function appendRegimenChange(profileKey: string, summary: string): RegimenChangeLogEntry[] {
  if (typeof window === "undefined" || !summary.trim()) return [];
  const key = profileKey || "default";
  try {
    const raw = window.localStorage.getItem(REGIMEN_CHANGELOG_STORAGE_KEY);
    const parsed: Record<string, RegimenChangeLogEntry[]> = raw ? JSON.parse(raw) : {};
    const existing = parsed[key] || [];
    const now = new Date();
    const date_iso = getTodayLocalYmd();
    const date_label = now.toLocaleDateString("es-CL", { day: "numeric", month: "short" });
    // Avoid duplicate consecutive identical log entries on the same day
    if (existing[0]?.date_iso === date_iso && existing[0]?.summary === summary.trim()) {
      return existing;
    }
    const next = [{ date_iso, date_label, summary: summary.trim() }, ...existing].slice(0, 10);
    parsed[key] = next;
    window.localStorage.setItem(REGIMEN_CHANGELOG_STORAGE_KEY, JSON.stringify(parsed));
    return next;
  } catch {
    return [];
  }
}

/** Generate a clean, high-contrast PNG card of the Virtual Pillbox for WhatsApp sharing (zero printer required). */
export async function generatePillboxCardPngBlob(
  schedule: DailySchedulePlan,
  config?: PrintableScheduleConfig | null,
  fullData?: AnalyzeResponse | null,
  proBranding?: ProClinicBranding | null,
): Promise<Blob | null> {
  if (typeof document === "undefined") return null;
  const effectiveConfig = config || buildDefaultPrintableScheduleConfig(schedule);
  const markers = formatProfileClinicalMarkersEs(fullData?.profile_echo);

  // Group active rows by effective slot_override (excluding hold_confirm!)
  const slotLabels: Record<string, { title: string; time: string }> = {
    fasting_early: { title: "Al despertar (en ayunas)", time: "07:00" },
    before_breakfast: { title: "Antes del desayuno", time: "07:30" },
    with_breakfast: { title: "Con el desayuno (Mañana)", time: "08:30" },
    midday: { title: "Mediodía / Almuerzo", time: "13:30" },
    with_dinner: { title: "Cena", time: "20:00" },
    bedtime: { title: "Antes de dormir (Noche)", time: "22:30" },
    weekly_fixed: { title: "1 vez por semana", time: "Día fijo" },
    single_dose: { title: "Dosis única", time: "Toma única" },
    prn_as_needed: { title: "Solo si hay molestia", time: "Según necesidad" },
  };
  const orderedIds = Object.keys(slotLabels);
  const grouped = new Map<string, Array<{ name: string; meta: string; food: string; note: string }>>();
  const holdItems: string[] = [];

  for (const slot of schedule.slots) {
    for (const item of slot.items) {
      const row = resolveScheduleRow(item, slot.suggested_time_es, effectiveConfig, slot.slot_id);
      const eff = row.slot_override || slot.slot_id;
      if (eff === "hold_confirm") {
        holdItems.push(`${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}`);
        continue;
      }
      const list = grouped.get(eff) || [];
      const dur = row.duration_days ? ` · ${row.duration_days} días` : "";
      const wk = eff === "weekly_fixed" ? ` [${row.weekly_day_es || "Domingo"}]` : "";
      list.push({
        name: `${item.drug_inn_es}${row.dose_text ? ` (${row.dose_text})` : ""}`,
        meta: `${row.times_text}${wk}${dur}`,
        food: row.food_instruction_es,
        note: row.recommendation_es.trim(),
      });
      grouped.set(eff, list);
    }
  }

  const width = 1080;
  const pad = 48;
  // Estimate height dynamically
  let estHeight = 260;
  if (markers.allergiesText) estHeight += 90;
  if (holdItems.length > 0) estHeight += 95 + holdItems.length * 36;
  for (const sid of orderedIds) {
    const arr = grouped.get(sid);
    if (!arr || arr.length === 0) continue;
    estHeight += 72 + arr.length * 92;
  }
  if (effectiveConfig.customFooterNote.trim()) estHeight += 90;
  estHeight = Math.max(760, Math.min(3400, estHeight + 110));

  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = estHeight;
  const ctx = canvas.getContext("2d");
  if (!ctx) return null;

  const drawWrapped = (text: string, x: number, y: number, maxW: number, lineH: number, maxLines = 2): number => {
    const words = text.split(/\s+/);
    let line = "";
    let curY = y;
    let count = 0;
    for (const w of words) {
      const test = line ? `${line} ${w}` : w;
      if (ctx.measureText(test).width > maxW && line) {
        count += 1;
        if (count >= maxLines) {
          ctx.fillText(`${line.slice(0, -1)}…`, x, curY);
          return curY + lineH;
        }
        ctx.fillText(line, x, curY);
        curY += lineH;
        line = w;
      } else {
        line = test;
      }
    }
    if (line) {
      ctx.fillText(line, x, curY);
      curY += lineH;
    }
    return curY;
  };

  // Background
  ctx.fillStyle = "#f8fafc";
  ctx.fillRect(0, 0, width, estHeight);

  // Header banner (customizable by Pascal Pro Clínico local letterhead!)
  const brandTitle =
    proBranding && (proBranding.clinic_or_pharmacy.trim() || proBranding.clinician_name.trim())
      ? `${proBranding.clinic_or_pharmacy.trim() || "Pastillero Diario"} · ${proBranding.clinician_name.trim() || "Pascal Pro"}`
      : "Pastillero Diario · Pascal";
  const brandMeta =
    proBranding && (proBranding.specialty_or_role.trim() || proBranding.registration_number.trim() || proBranding.contact_line.trim())
      ? [
          proBranding.specialty_or_role.trim(),
          proBranding.registration_number.trim(),
          proBranding.contact_line.trim(),
        ]
          .filter(Boolean)
          .join(" · ")
      : "";

  ctx.fillStyle = proBranding && brandMeta ? "#312e81" : "#0f766e";
  ctx.fillRect(0, 0, width, 168);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 36px system-ui, -apple-system, sans-serif";
  drawWrapped(brandTitle, pad, 66, width - pad * 2, 40, 1);
  ctx.font = "500 22px system-ui, -apple-system, sans-serif";
  ctx.fillStyle = "#ccfbf1";
  const subHeader = [
    brandMeta,
    fullData?.country_context?.country_name_es || "",
    markers.pediatricText || (fullData?.profile_echo?.age_band ? `${fullData.profile_echo.age_band} años` : ""),
    fullData?.country_context?.emergency_number_es ? `Urgencias: ${fullData.country_context.emergency_number_es}` : "",
  ]
    .filter(Boolean)
    .join(" · ");
  drawWrapped(subHeader || "Guía orientativa de horarios (0% datos personales)", pad, 120, width - pad * 2, 28, 1);

  let y = 204;

  // Allergies banner if present
  if (markers.allergiesText) {
    ctx.fillStyle = "#fef2f2";
    ctx.strokeStyle = "#fca5a5";
    ctx.lineWidth = 3;
    ctx.fillRect(pad, y, width - pad * 2, 74);
    ctx.strokeRect(pad, y, width - pad * 2, 74);
    ctx.fillStyle = "#991b1b";
    ctx.font = "bold 24px system-ui, -apple-system, sans-serif";
    drawWrapped(`ALERGIAS DECLARADAS: ${markers.allergiesText}`, pad + 22, y + 46, width - pad * 2 - 44, 30, 1);
    y += 96;
  }

  // Hold confirm warning block if present
  if (holdItems.length > 0) {
    const boxH = 68 + holdItems.length * 36;
    ctx.fillStyle = "#fff1f2";
    ctx.strokeStyle = "#e11d48";
    ctx.lineWidth = 3;
    ctx.fillRect(pad, y, width - pad * 2, boxH);
    ctx.strokeRect(pad, y, width - pad * 2, boxH);
    ctx.fillStyle = "#9f1239";
    ctx.font = "bold 24px system-ui, -apple-system, sans-serif";
    ctx.fillText("RETENIDO — NO TOMAR SIN CONFIRMAR CON MÉDICO:", pad + 22, y + 38);
    ctx.font = "600 22px system-ui, -apple-system, sans-serif";
    holdItems.forEach((h, idx) => {
      ctx.fillText(`• ${h}`, pad + 26, y + 76 + idx * 34);
    });
    y += boxH + 24;
  }

  // Active slots
  for (const sid of orderedIds) {
    const arr = grouped.get(sid);
    if (!arr || arr.length === 0) continue;
    const metaSlot = slotLabels[sid];
    const blockH = 56 + arr.length * 84;
    if (y + blockH > estHeight - 90) break;

    ctx.fillStyle = "#ffffff";
    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 2;
    ctx.fillRect(pad, y, width - pad * 2, blockH);
    ctx.strokeRect(pad, y, width - pad * 2, blockH);

    ctx.fillStyle = "#f0fdfa";
    ctx.fillRect(pad + 1, y + 1, width - pad * 2 - 2, 46);
    ctx.fillStyle = "#115e59";
    ctx.font = "bold 24px system-ui, -apple-system, sans-serif";
    ctx.fillText(`${metaSlot.title}`, pad + 20, y + 32);

    let ry = y + 78;
    for (const row of arr) {
      ctx.fillStyle = "#0f172a";
      ctx.font = "bold 24px system-ui, -apple-system, sans-serif";
      ctx.fillText(`• ${row.name}`, pad + 22, ry);

      ctx.fillStyle = "#0f766e";
      ctx.font = "bold 22px system-ui, -apple-system, sans-serif";
      const metaW = ctx.measureText(row.meta).width;
      ctx.fillText(row.meta, width - pad - 22 - metaW, ry);

      ctx.fillStyle = "#475569";
      ctx.font = "500 19px system-ui, -apple-system, sans-serif";
      drawWrapped(
        `${row.food}${row.note ? ` · ${row.note}` : ""}`,
        pad + 40,
        ry + 28,
        width - pad * 2 - 64,
        24,
        1,
      );
      ry += 82;
    }
    y += blockH + 20;
  }

  // Footer
  ctx.fillStyle = "#64748b";
  ctx.font = "500 19px system-ui, -apple-system, sans-serif";
  const footerTxt = proBranding?.footer_signature?.trim()
    ? `${proBranding.footer_signature.trim()} · drugsconcomitant.com`
    : "drugsconcomitant.com · Guía orientativa sin datos personales · Confirmar siempre con la receta médica.";
  drawWrapped(footerTxt, pad, estHeight - 36, width - pad * 2, 24, 1);

  return new Promise((resolve) => {
    canvas.toBlob((blob) => resolve(blob), "image/png");
  });
}
