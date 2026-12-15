"use client";

import { useEffect, useState } from "react";
import {
  AlertOctagon,
  Check,
  CheckCircle2,
  Copy,
  PhoneCall,
  Pill,
  QrCode,
  Share2,
  ShieldAlert,
  X,
} from "lucide-react";
import { QrCodeSvg } from "@/components/QrCodeSvg";
import { SITE_URL } from "@/lib/brand";
import { formatPosologySummary } from "@/lib/posologySafety";
import {
  copyTextSafe,
  formatProfileClinicalMarkersEs,
  getTodayLocalYmd,
  loadDailyTakenDoses,
  shareNativeMobile,
  type DailyTakenDoseMap,
} from "@/lib/mobileUtils";
import type { AgreedActionPlan, AnalyzeResponse, PrintableScheduleConfig } from "@/lib/types";

interface EmergencyWalletModalProps {
  open: boolean;
  onClose: () => void;
  data: AnalyzeResponse;
  profileKey: string;
  scheduleConfig?: PrintableScheduleConfig | null;
  agreedPlan?: AgreedActionPlan | null;
  proShareUrl?: string;
}

export function extractPrimaryEmergencyTel(emergencyText: string): string {
  const match = emergencyText.match(/\b(\d{3,4})\b/);
  return match ? match[1] : "911";
}

export function EmergencyWalletModal({
  open,
  onClose,
  data,
  profileKey,
  scheduleConfig,
  agreedPlan,
  proShareUrl,
}: EmergencyWalletModalProps) {
  const [takenToday, setTakenToday] = useState<DailyTakenDoseMap>({});
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!open) return;
    setTakenToday(loadDailyTakenDoses(profileKey));
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, profileKey, onClose]);

  if (!open) return null;

  const ALLERGY_LABEL_ES: Record<string, string> = {
    penicillin_betalactam: "Penicilinas / betalactámicos",
    sulfonamide: "Sulfamidas",
    nsaid_aspirin: "AINEs / Aspirina",
    macrolides: "Macrólidos (azitromicina / claritromicina)",
    fluoroquinolones: "Fluoroquinolonas (ciprofloxacino / levofloxacino)",
    opioids: "Opioides (tramadol / codeína / morfina)",
    ace_inhibitors: "IECA (enalapril / lisinopril — angioedema)",
    statins: "Estatinas (miopatía / intolerancia severa)",
    iodine_contrast: "Contraste yodado",
    latex: "Látex natural",
  };
  const telDigits = extractPrimaryEmergencyTel(data.country_context.emergency_number_es);
  const allergies = (data.profile_echo.allergies || []).map((a) => ALLERGY_LABEL_ES[a] || a);
  const clinicalMarkers = formatProfileClinicalMarkersEs(data.profile_echo);
  const todayYmd = getTodayLocalYmd();

  const heldKeys = new Set<string>();
  const holdSlot = data.daily_schedule?.slots.find((s) => s.slot_id === "hold_confirm");
  for (const item of holdSlot?.items || []) {
    heldKeys.add(item.drug_inn_en.trim().toLowerCase());
  }
  if (scheduleConfig?.rowOverrides) {
    for (const [innEn, ov] of Object.entries(scheduleConfig.rowOverrides)) {
      if (ov.slot_override === "hold_confirm") {
        heldKeys.add(innEn.trim().toLowerCase());
      } else if (ov.slot_override) {
        heldKeys.delete(innEn.trim().toLowerCase());
      }
    }
  }
  const agreedPosByKey = new Map<string, NonNullable<AgreedActionPlan["posologies"]>[number]>();
  for (const pos of agreedPlan?.posologies || []) {
    const k = pos.drug_inn_en.trim().toLowerCase();
    agreedPosByKey.set(k, pos);
    if (pos.status === "stop" || pos.status === "pause") {
      heldKeys.add(k);
    } else if (pos.status === "keep" || pos.status === "adjust" || pos.status === "start") {
      heldKeys.delete(k);
    }
  }
  const existingDrugKeys = new Set(data.drugs.map((ds) => ds.drug.inn_en.trim().toLowerCase()));
  const newlyStartedPlanDrugs = (agreedPlan?.posologies || []).filter(
    (p) => p.status === "start" && !existingDrugKeys.has(p.drug_inn_en.trim().toLowerCase()),
  );

  const takenListForDrug = (innEs: string): string[] => {
    const prefix = `${innEs.trim().toLowerCase()}::`;
    return Object.entries(takenToday)
      .filter(([k]) => k.startsWith(prefix))
      .map(([, v]) => v);
  };

  const buildPlainSummary = (): string => {
    const lines: string[] = [
      `TARJETA DE URGENCIAS — Concomitant Pascal (${todayYmd})`,
      `País: ${data.country_context.country_name_es} | Urgencias: ${data.country_context.emergency_number_es}`,
      `Perfil: ${clinicalMarkers.summaryTokens.join(" · ")}`,
      `ALERGIAS DECLARADAS: ${allergies.length > 0 ? allergies.join(", ") : "Ninguna declarada"}`,
      "",
      "MEDICAMENTOS EN CURSO:",
    ];
    for (const ds of data.drugs) {
      const key = ds.drug.inn_en.trim().toLowerCase();
      const pos = agreedPosByKey.get(key);
      const held = heldKeys.has(key);
      const takenTimes = takenListForDrug(ds.drug.inn_es);
      const dose = ds.drug.raw_dose_text ? ` (${ds.drug.raw_dose_text})` : "";
      const status =
        pos?.status === "stop"
          ? " [SUSPENDIDO (Plan acordado)]"
          : pos?.status === "pause"
            ? " [PAUSADO (Plan acordado)]"
            : held
              ? " [RETENIDO / SIN INICIAR]"
              : takenTimes.length > 0
                ? ` [Tomado hoy: ${takenTimes.join(", ")}]`
                : "";
      lines.push(`- ${ds.drug.inn_es}${dose}${status}`);
    }
    for (const np of newlyStartedPlanDrugs) {
      lines.push(`- ${np.drug_display_es} (${formatPosologySummary(np)}) [NUEVO (Plan acordado)]`);
    }
    lines.push("");
    lines.push(`Generado gratis (0 % PHI) con Concomitant Pascal · ${SITE_URL}`);
    return lines.join("\n");
  };

  const handleCopy = async () => {
    const ok = await copyTextSafe(buildPlainSummary());
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    }
  };

  const handleShare = async () => {
    const text = buildPlainSummary();
    const shared = await shareNativeMobile({
      title: "Tarjeta de Urgencias — Medicamentos",
      text,
    });
    if (shared === "unsupported") {
      await handleCopy();
    }
  };

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-3 backdrop-blur-xs sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="emergency-wallet-title"
    >
      <div className="flex max-h-[92dvh] w-full max-w-lg flex-col overflow-hidden rounded-3xl border-2 border-rose-500 bg-white shadow-2xl">
        {/* High-contrast emergency red header */}
        <div className="shrink-0 bg-rose-700 px-5 py-4 text-white">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/15">
                <ShieldAlert className="h-6 w-6 text-white" aria-hidden="true" />
              </span>
              <div>
                <h2 id="emergency-wallet-title" className="text-base font-extrabold tracking-tight sm:text-lg">
                  Tarjeta de Urgencias / Guardia
                </h2>
                <p className="text-xs text-rose-100">
                  Mostrar en ambulancia, urgencias o farmacia · {todayYmd}
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Cerrar tarjeta de urgencias"
              className="inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-xl text-rose-100 hover:bg-white/15 hover:text-white"
            >
              <X className="h-5 w-5" aria-hidden="true" />
            </button>
          </div>

          <a
            href={`tel:${telDigits}`}
            className="mt-3 flex min-h-[48px] w-full items-center justify-center gap-2 rounded-xl bg-white px-4 py-2.5 text-sm font-extrabold text-rose-800 shadow-sm transition hover:bg-rose-50"
          >
            <PhoneCall className="h-5 w-5 shrink-0" aria-hidden="true" />
            Llamar a Emergencias: {telDigits} ({data.country_context.country_name_es})
          </a>
        </div>

        {/* Scrollable body */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-5">
          {/* Allergies block */}
          <div
            className={`rounded-2xl border-2 p-3.5 ${
              allergies.length > 0
                ? "border-rose-400 bg-rose-50 text-rose-950"
                : "border-slate-200 bg-slate-50 text-slate-800"
            }`}
          >
            <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide">
              <AlertOctagon
                className={`h-4 w-4 shrink-0 ${allergies.length > 0 ? "text-rose-700" : "text-slate-500"}`}
                aria-hidden="true"
              />
              Alergias medicamentosas declaradas
            </div>
            {allergies.length > 0 ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {allergies.map((al) => (
                  <span
                    key={al}
                    className="rounded-lg bg-rose-700 px-2.5 py-1 text-xs font-extrabold text-white"
                  >
                    {al}
                  </span>
                ))}
              </div>
            ) : (
              <p className="mt-1 text-xs text-slate-600">
                Ninguna alergia medicamentosa ingresada en este perfil.
              </p>
            )}
          </div>

          {/* Clinical context */}
          <div className="rounded-2xl border border-slate-200 bg-slate-50/80 p-3.5">
            <div className="text-[11px] font-bold uppercase tracking-wide text-slate-500">
              Datos clínicos clave (sin nombre ni DNI)
            </div>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {clinicalMarkers.summaryTokens.map((mk) => (
                <span
                  key={mk}
                  className="rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-slate-900 ring-1 ring-slate-200"
                >
                  {mk}
                </span>
              ))}
            </div>
          </div>

          {/* Active medications + today's confirmed doses */}
          <div className="space-y-2">
            <div className="flex items-center justify-between gap-2 text-xs font-extrabold uppercase tracking-wide text-slate-700">
              <span className="inline-flex items-center gap-1.5">
                <Pill className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Medicamentos en el esquema ({data.drugs.length + newlyStartedPlanDrugs.length})
              </span>
              <span className="text-[11px] font-medium normal-case text-slate-500">
                {data.country_context.emergency_number_es}
              </span>
            </div>

            <ul className="divide-y divide-slate-200 rounded-2xl border border-slate-200 bg-white">
              {data.drugs.map((ds) => {
                const key = ds.drug.inn_en.trim().toLowerCase();
                const pos = agreedPosByKey.get(key);
                const held = heldKeys.has(key);
                const takenTimes = takenListForDrug(ds.drug.inn_es);
                return (
                  <li key={ds.drug.inn_en} className="flex flex-wrap items-center justify-between gap-2 px-3.5 py-2.5">
                    <div>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span
                          className={`text-sm font-bold ${
                            pos?.status === "stop" ? "text-rose-900 line-through" : "text-slate-950"
                          }`}
                        >
                          {ds.drug.inn_es}
                        </span>
                        {ds.drug.raw_dose_text && (
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono-code text-xs font-semibold text-slate-800">
                            {ds.drug.raw_dose_text}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-600">{ds.drug.therapeutic_class_es}</p>
                    </div>
                    <div className="flex flex-wrap items-center gap-1">
                      {pos?.status === "stop" ? (
                        <span className="rounded-full bg-rose-700 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                          SUSPENDIDO (Plan)
                        </span>
                      ) : pos?.status === "pause" ? (
                        <span className="rounded-full bg-amber-700 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                          PAUSADO (Plan)
                        </span>
                      ) : held ? (
                        <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
                          Retenido · sin tomar
                        </span>
                      ) : takenTimes.length > 0 ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900">
                          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                          Hoy: {takenTimes.join(", ")}
                        </span>
                      ) : (
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                          {ds.drug.treatment_stage === "chronic_months"
                            ? "Crónico"
                            : ds.drug.treatment_stage === "prn_otc"
                              ? "Puntual"
                              : "Activo / nuevo"}
                        </span>
                      )}
                    </div>
                  </li>
                );
              })}
              {newlyStartedPlanDrugs.map((np) => (
                <li
                  key={`er-plan-start-${np.drug_inn_en}`}
                  className="flex flex-wrap items-center justify-between gap-2 bg-teal-50/40 px-3.5 py-2.5"
                >
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="text-sm font-bold text-slate-950">{np.drug_display_es}</span>
                      {typeof np.dose_value === "number" && np.dose_value > 0 && (
                        <span className="rounded bg-teal-100 px-1.5 py-0.5 font-mono-code text-xs font-semibold text-teal-950">
                          {np.dose_value} {np.dose_unit || "mg"}
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-600">{formatPosologySummary(np)}</p>
                  </div>
                  <span className="rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                    NUEVO (Plan)
                  </span>
                </li>
              ))}
            </ul>
          </div>

          {/* 2-Second Clinician / ER QR Handoff (stateless #case= opening directly in Professional lens) */}
          {proShareUrl && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-indigo-200 bg-indigo-50/70 p-3.5">
              <div className="min-w-[180px] flex-1 space-y-1">
                <div className="inline-flex items-center gap-1.5 text-xs font-extrabold text-indigo-950">
                  <QrCode className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  QR Rápido para Médico / Urgencias (2 s)
                </div>
                <p className="text-[11px] leading-relaxed text-slate-700">
                  El profesional puede escanear este QR desde su cámara o desde el escáner de Pascal para abrir esta lista
                  directamente en <strong>Vista Profesional</strong> sin tipear nada (0 % PHI en servidor).
                </p>
              </div>
              <div className="rounded-xl bg-white p-2 shadow-2xs ring-1 ring-indigo-200">
                <QrCodeSvg value={proShareUrl} size={96} label="QR Médico de conciliación rápida" />
              </div>
            </div>
          )}
        </div>

        {/* Footer actions */}
        <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-4 py-3">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void handleShare()}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-bold text-white hover:bg-teal-900"
            >
              <Share2 className="h-4 w-4" aria-hidden="true" />
              Compartir
            </button>
            <button
              type="button"
              onClick={() => void handleCopy()}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-100"
            >
              {copied ? <Check className="h-4 w-4 text-emerald-700" aria-hidden="true" /> : <Copy className="h-4 w-4" aria-hidden="true" />}
              {copied ? "Copiado" : "Copiar texto"}
            </button>
          </div>
          <span className="text-[11px] text-slate-500">0 % PHI · Solo en tu pantalla</span>
        </div>
      </div>
    </div>
  );
}
