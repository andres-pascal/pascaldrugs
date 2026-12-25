"use client";

import { useState } from "react";
import {
  CalendarPlus,
  CalendarRange,
  Check,
  ClipboardCopy,
  Link2,
  Lock,
  Printer,
  QrCode,
  Send,
  Share2,
  ShieldCheck,
  X,
} from "lucide-react";
import { QrCodeSvg } from "./QrCodeSvg";
import { assessQrPayloadCapacity } from "@/lib/caseCodec";
import { downloadPlanIcs } from "@/lib/calendarIcs";
import { triggerNativeHaptic, triggerNativeShare } from "@/lib/nativeBridge";
import type { AgreedActionPlan, AgreedDrugPosology } from "@/lib/types";

interface MobilePatientHandoffSheetProps {
  returnShareUrl: string;
  drugsCount: number;
  currentPlan: AgreedActionPlan;
  currentPosologies: AgreedDrugPosology[];
  hasUnackedCritical: boolean;
  criticalAlertsCount: number;
  unresolvedDupCount: number;
  onToggleCriticalOverride: (checked: boolean) => void;
  onPrintAgreedPlan: () => void;
  onPrintAdjustedPillbox?: () => void;
  onOpenAdjustedPillbox: () => void;
  onCopyReturnLink: () => Promise<void>;
  copiedReturn: boolean;
}

/** Build a concise 0 % PHI clinical handoff note ready to paste into any EHR / HCE. */
export function buildZeroPhiHceHandoffNote(
  plan: AgreedActionPlan,
  posologies: AgreedDrugPosology[],
): string {
  const lines: string[] = [
    `CONCILIACIÓN TERAPÉUTICA (Concomitant Pascal · 0 % PHI · ${plan.created_date_iso})`,
  ];
  if (plan.decisions.length > 0) {
    lines.push("Conductas acordadas:");
    for (const d of plan.decisions) {
      lines.push(`- ${d.target_drug_es}: ${d.label_es}`);
    }
  }
  const activePos = posologies.filter((p) => p.status !== "keep" || p.dose_value != null);
  if (activePos.length > 0) {
    lines.push("Posología / estado:");
    for (const p of activePos.slice(0, 20)) {
      const stLabel =
        p.status === "stop"
          ? "SUSPENDER"
          : p.status === "pause"
            ? `PAUSA${p.resume_days ? ` (${p.resume_days} d)` : ""}`
            : p.status === "start"
              ? "INICIAR"
              : p.status === "adjust"
                ? "AJUSTAR"
                : "MANTENER";
      const doseTxt = p.dose_value != null ? ` ${p.dose_value} ${p.dose_unit}` : "";
      const noteTxt = p.timing_note_es ? ` · ${p.timing_note_es}` : "";
      lines.push(`- [${stLabel}] ${p.drug_display_es}${doseTxt}${noteTxt}`);
    }
  }
  if (plan.follow_up_labs.length > 0) {
    lines.push(`Seguimiento / controles: ${plan.follow_up_labs.slice(0, 6).join("; ")}.`);
  }
  return lines.join("\n");
}

export function MobilePatientHandoffSheet({
  returnShareUrl,
  drugsCount,
  currentPlan,
  currentPosologies,
  hasUnackedCritical,
  criticalAlertsCount,
  unresolvedDupCount,
  onToggleCriticalOverride,
  onPrintAgreedPlan,
  onPrintAdjustedPillbox,
  onOpenAdjustedPillbox,
  onCopyReturnLink,
  copiedReturn,
}: MobilePatientHandoffSheetProps) {
  const [open, setOpen] = useState(false);
  const [sharedStatus, setSharedStatus] = useState<string | null>(null);
  const [copiedHce, setCopiedHce] = useState(false);

  const hasIcsContent =
    currentPlan.decisions.some((d) => Boolean(d.resume_days)) ||
    currentPosologies.some((p) => p.status !== "stop" && p.frequency_code !== "prn") ||
    currentPlan.follow_up_labs.length > 0;

  const handleNativeShare = async () => {
    void triggerNativeHaptic("MEDIUM");
    const mode = await triggerNativeShare({
      title: "Plan de Medicamentos Acordado · Concomitant Pascal",
      text: "Abre este enlace privado en tu teléfono para ver tu horario, dosis y alarmas acordadas (0 % PHI en servidor):",
      url: returnShareUrl,
    });
    setSharedStatus(
      mode === "clipboard"
        ? "Enlace copiado al portapapeles"
        : mode === "unavailable"
          ? "Usa el código QR o el botón Copiar enlace"
          : "¡Compartido con éxito!",
    );
    window.setTimeout(() => setSharedStatus(null), 2800);
  };

  const handleCopyHce = async () => {
    const note = buildZeroPhiHceHandoffNote(currentPlan, currentPosologies);
    try {
      await navigator.clipboard.writeText(note);
      void triggerNativeHaptic("LIGHT");
      setCopiedHce(true);
      window.setTimeout(() => setCopiedHce(false), 2600);
    } catch {
      // Ignore restricted clipboard
    }
  };

  const qrCap = assessQrPayloadCapacity(returnShareUrl, drugsCount);

  return (
    <div className="lg:hidden">
      {/* Unified 1-thumb Box CTA on Mobile (<1024px) */}
      <button
        type="button"
        onClick={() => {
          void triggerNativeHaptic("LIGHT");
          setOpen(true);
        }}
        className="flex min-h-[54px] w-full items-center justify-between gap-3 rounded-2xl bg-indigo-900 px-4 py-3 text-left text-white shadow-md transition active:scale-[0.99] hover:bg-indigo-950"
      >
        <div className="flex items-center gap-3">
          <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white/15">
            <Send className="h-5 w-5" aria-hidden="true" />
          </span>
          <div>
            <div className="text-sm font-extrabold leading-tight">
              Entregar al paciente / HCE
            </div>
            <div className="text-[11px] font-medium text-indigo-200">
              {hasUnackedCritical
                ? `⚠️ ${criticalAlertsCount} alerta(s) crítica(s) por verificar`
                : "QR de retorno · PDF 1 pág. · Compartir · Nota HCE · .ics"}
            </div>
          </div>
        </div>
        <QrCode className="h-5 w-5 shrink-0 text-indigo-200" aria-hidden="true" />
      </button>

      {open && (
        <div
          className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/60 backdrop-blur-[2px]"
          role="dialog"
          aria-modal="true"
          aria-label="Entregar plan al paciente"
        >
          <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-3xl bg-white p-4 pb-6 shadow-2xl">
            <div className="mb-3 flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <h3 className="text-base font-extrabold text-indigo-950">
                  Entregar al paciente / HCE
                </h3>
                <p className="text-[11px] text-slate-600">
                  Todo en un toque · fragmento #hash privado · 0 % PHI en servidor
                </p>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-slate-100 text-slate-700 hover:bg-slate-200"
                aria-label="Cerrar hoja de entrega"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {hasUnackedCritical ? (
              <div className="mb-4 space-y-2.5 rounded-2xl border-2 border-rose-500 bg-rose-50 p-3.5 text-left text-xs text-rose-950">
                <div className="flex items-start gap-2">
                  <Lock className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                  <div>
                    <div className="font-extrabold">
                      Entrega bloqueada ({criticalAlertsCount} alerta{criticalAlertsCount > 1 ? "s" : ""} crítica{criticalAlertsCount > 1 ? "s" : ""})
                    </div>
                    <p className="mt-0.5 text-[11px] leading-relaxed">
                      {unresolvedDupCount > 0
                        ? `Hay ${unresolvedDupCount} duplicidad(es) sin resolver o alertas rojas activas.`
                        : "Corrige la dosis/unidad en rojo o confirma abajo si es una pauta excepcional bajo tu criterio clínico."}
                    </p>
                  </div>
                </div>
                <label className="flex cursor-pointer items-start gap-2 rounded-xl bg-white p-2.5 text-[11px] font-bold text-rose-950 ring-1 ring-rose-300">
                  <input
                    type="checkbox"
                    checked={false}
                    onChange={(e) => onToggleCriticalOverride(e.target.checked)}
                    className="mt-0.5 h-4 w-4 shrink-0 accent-rose-700"
                  />
                  <span>Verifiqué esta dosis excepcional bajo criterio clínico</span>
                </label>
              </div>
            ) : (
              <div className="mb-4 flex flex-col items-center rounded-2xl border border-indigo-100 bg-indigo-50/40 p-3 text-center">
                {qrCap.status === "too_large_for_qr" ? (
                  <p className="text-xs font-semibold text-indigo-950">{qrCap.message_es}</p>
                ) : (
                  <QrCodeSvg
                    value={returnShareUrl}
                    size={168}
                    expandable
                    label="Código QR de retorno para Paciente / Cuidador"
                  />
                )}
                <p className="mt-2 text-[11px] text-slate-600">
                  El paciente escanea con su cámara para abrir su horario y alarmas «Mi Día».
                </p>
              </div>
            )}

            <div className="space-y-2.5">
              <button
                type="button"
                disabled={hasUnackedCritical}
                onClick={() => void handleNativeShare()}
                className="inline-flex min-h-[50px] w-full items-center justify-center gap-2 rounded-2xl bg-emerald-700 px-4 py-2.5 text-sm font-extrabold text-white hover:bg-emerald-800 disabled:opacity-45"
              >
                <Share2 className="h-4 w-4" aria-hidden="true" />
                {sharedStatus || "Compartir enlace con Paciente / Cuidador"}
              </button>

              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  disabled={hasUnackedCritical}
                  onClick={() => {
                    setOpen(false);
                    onPrintAgreedPlan();
                  }}
                  className="inline-flex min-h-[48px] items-center justify-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-2 text-xs font-bold text-white hover:bg-indigo-900 disabled:opacity-45"
                >
                  <Printer className="h-4 w-4 shrink-0" aria-hidden="true" />
                  Plan PDF (1 pág.)
                </button>
                <button
                  type="button"
                  disabled={hasUnackedCritical}
                  onClick={() => {
                    setOpen(false);
                    if (onPrintAdjustedPillbox) {
                      onPrintAdjustedPillbox();
                    } else {
                      onOpenAdjustedPillbox();
                    }
                  }}
                  className="inline-flex min-h-[48px] items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3 py-2 text-xs font-bold text-white hover:bg-teal-900 disabled:opacity-45"
                >
                  <CalendarRange className="h-4 w-4 shrink-0" aria-hidden="true" />
                  Pastillero PDF
                </button>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <button
                  type="button"
                  disabled={hasUnackedCritical}
                  onClick={() => void handleCopyHce()}
                  className="inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-slate-50 px-3 py-2 text-xs font-bold text-slate-900 hover:bg-slate-100 disabled:opacity-45"
                >
                  {copiedHce ? (
                    <Check className="h-4 w-4 text-emerald-700" />
                  ) : (
                    <ClipboardCopy className="h-4 w-4 text-indigo-700" />
                  )}
                  {copiedHce ? "¡Nota HCE copiada!" : "Copiar nota HCE"}
                </button>
                <button
                  type="button"
                  disabled={hasUnackedCritical}
                  onClick={() => void onCopyReturnLink()}
                  className="inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs font-bold text-indigo-950 hover:bg-indigo-100 disabled:opacity-45"
                >
                  {copiedReturn ? <Check className="h-4 w-4 text-emerald-700" /> : <Link2 className="h-4 w-4" />}
                  {copiedReturn ? "¡Copiado!" : "Copiar #case="}
                </button>
              </div>

              {hasIcsContent && (
                <button
                  type="button"
                  disabled={hasUnackedCritical}
                  onClick={() => downloadPlanIcs(currentPlan)}
                  className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-45"
                >
                  <CalendarPlus className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Descargar calendario (.ics)
                </button>
              )}
            </div>

            <p className="mt-3 flex items-center justify-center gap-1 text-[10.5px] text-slate-500">
              <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              0 % PHI en servidor · No-SaMD · Verificado en dispositivo
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
