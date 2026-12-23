"use client";

import { useEffect, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Printer,
  ShieldAlert,
  ShieldCheck,
  X,
} from "lucide-react";
import type { PrintSafetyAudit, PrintTemplateMode } from "@/lib/types";

interface PrePrintVerificationModalProps {
  open: boolean;
  templateMode: PrintTemplateMode;
  audit: PrintSafetyAudit | null;
  onCancel: () => void;
  onConfirmPrint: (clinicianAckNoteEs: string) => void;
}

const TEMPLATE_LABELS_ES: Record<PrintTemplateMode, string> = {
  agreed_plan: "Plan Acordado en Consulta (1 pág.)",
  fridge_pillbox: "Pastillero Ajustado / Horario (PDF)",
  clinical_dossier: "Dossier Clínico / Pase de Visita",
  consultation: "Hoja de Consulta / Farmacia (1 pág.)",
};

export function PrePrintVerificationModal({
  open,
  templateMode,
  audit,
  onCancel,
  onConfirmPrint,
}: PrePrintVerificationModalProps) {
  const [ackNote, setAckNote] = useState("");

  useEffect(() => {
    if (!open) {
      setAckNote("");
      return;
    }
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onCancel();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onCancel]);

  if (!open || !audit) return null;

  const isBlocking = audit.status === "persisting_alerts";
  const isDocumentedAnchorOnly = audit.status === "passed_with_documented_monitoring";
  const documentedAnchors = audit.documented_anchor_items || [];
  const totalPersisting = audit.blocking_items.length + audit.caution_items.length;

  return (
    <div
      className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-950/65 p-3 backdrop-blur-xs sm:p-5"
      role="dialog"
      aria-modal="true"
      aria-label="Verificación final de seguridad previa a impresión"
    >
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl border-2 border-slate-200 bg-white shadow-2xl">
        {/* Header */}
        <div
          className={`flex items-start justify-between gap-3 px-5 py-4 text-white ${
            isBlocking
              ? "bg-gradient-to-r from-rose-900 via-rose-800 to-amber-900"
              : isDocumentedAnchorOnly
                ? "bg-gradient-to-r from-teal-900 via-indigo-900 to-teal-800"
                : "bg-gradient-to-r from-amber-800 via-amber-700 to-teal-800"
          }`}
        >
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2.5 py-0.5 text-[10.5px] font-extrabold text-amber-100 ring-1 ring-white/25">
                {isBlocking ? (
                  <AlertOctagon className="h-3.5 w-3.5" aria-hidden="true" />
                ) : isDocumentedAnchorOnly ? (
                  <ShieldCheck className="h-3.5 w-3.5 text-teal-200" aria-hidden="true" />
                ) : (
                  <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                Última verificación previa a impresión
              </span>
              <span className="rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-bold">
                {TEMPLATE_LABELS_ES[templateMode]}
              </span>
            </div>
            <h2 className="text-sm font-extrabold sm:text-base">
              {isBlocking
                ? `Persiste${audit.blocking_items.length === 1 ? "" : "n"} ${audit.blocking_items.length} interacción${audit.blocking_items.length === 1 ? "" : "es"} o alerta${audit.blocking_items.length === 1 ? "" : "s"} mayor${audit.blocking_items.length === 1 ? "" : "es"} sin resolver`
                : isDocumentedAnchorOnly
                  ? `Sin alertas sin resolver · ${documentedAnchors.length} vigilancia(s) de ancla documentada(s) en el Plan`
                  : `Sin alertas sin resolver · persisten ${audit.caution_items.length} precaución(es) de vigilancia u horario`}
            </h2>
            <p className="text-[11.5px] text-white/90">
              {isBlocking
                ? "Puedes volver ahora para corregir el esquema o continuar: si imprimes, estas alertas quedarán impresas por escrito en un recuadro visible."
                : isDocumentedAnchorOnly
                  ? "Todos los conflictos modificables fueron resueltos y el monitoreo de fármaco(s) ancla protegido(s) ya está registrado en el Plan Acordado. Quedará visible por escrito al imprimir."
                  : "El esquema final pasó la revisión de alertas mayores no resueltas. Las precauciones abajo quedarán escritas de forma visible en la impresión."}
            </p>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Cerrar verificación previa a impresión"
            className="rounded-xl p-1.5 text-white/85 transition hover:bg-white/15 hover:text-white"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-3.5 overflow-y-auto p-4 sm:p-5">
          {/* Evaluated Final Regimen Summary */}
          <div className="rounded-xl border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs">
            <div className="font-extrabold text-slate-900">
              Esquema final evaluado ({audit.evaluated_active_drugs_es.length} activos · {audit.verified_at_es}):
            </div>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {audit.evaluated_active_drugs_es.map((name) => (
                <span
                  key={name}
                  className="rounded-md bg-white px-2 py-0.5 text-[11px] font-bold text-slate-900 ring-1 ring-slate-300"
                >
                  {name}
                </span>
              ))}
            </div>
            {audit.stopped_or_paused_drugs_es.length > 0 && (
              <div className="mt-1.5 text-[11px] text-slate-600">
                <strong>Excluidos de este análisis final:</strong>{" "}
                {audit.stopped_or_paused_drugs_es.join(" · ")}
              </div>
            )}
          </div>

          {/* Blocking / Major Persisting Items */}
          {audit.blocking_items.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-rose-900">
                <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
                Interacciones / alertas mayores o críticas que persisten ({audit.blocking_items.length})
              </div>
              <div className="space-y-2">
                {audit.blocking_items.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border-2 border-rose-300 bg-rose-50/75 p-3 text-xs text-rose-950"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-rose-800 px-2 py-0.5 text-[10px] font-extrabold uppercase text-white">
                        {item.severity === "critical" ? "Crítica" : "Mayor"}
                      </span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-rose-900 ring-1 ring-rose-300">
                        {item.category_label_es}
                      </span>
                      <span className="font-extrabold text-slate-950">{item.drugs_label_es}</span>
                    </div>
                    <div className="mt-1 font-bold text-rose-950">{item.title_es}</div>
                    {item.action_note_es && (
                      <p className="mt-0.5 text-[11px] leading-snug text-slate-800">
                        {item.action_note_es}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Documented Peldaño 5 Anchor Monitoring Items */}
          {documentedAnchors.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-teal-900">
                <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Vigilancia documentada en Plan (ancla protegida) ({documentedAnchors.length})
              </div>
              <div className="space-y-1.5">
                {documentedAnchors.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-teal-300 bg-teal-50/75 p-2.5 text-xs text-teal-950"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-teal-800 px-2 py-0.5 text-[10px] font-extrabold text-white">
                        Vigilancia documentada
                      </span>
                      <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-300">
                        {item.documented_decision_grade_es || "Peldaño 5 · Ancla protegida"}
                      </span>
                      <span className="font-extrabold text-slate-950">{item.drugs_label_es}</span>
                    </div>
                    <div className="mt-1 font-bold text-teal-950">{item.title_es}</div>
                    {item.documented_decision_label_es && (
                      <p className="mt-0.5 text-[11px] font-semibold text-indigo-950">
                        Plan acordado: {item.documented_decision_label_es}
                      </p>
                    )}
                    {item.documented_monitoring_cues_es && item.documented_monitoring_cues_es.length > 0 && (
                      <p className="mt-0.5 text-[10.5px] text-teal-900">
                        <strong>Controles registrados:</strong>{" "}
                        {item.documented_monitoring_cues_es.join(" · ")}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Moderate / Spacing Caution Items */}
          {audit.caution_items.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-amber-900">
                <AlertTriangle className="h-4 w-4 text-amber-700" aria-hidden="true" />
                Precauciones moderadas / separación horaria ({audit.caution_items.length})
              </div>
              <div className="space-y-1.5">
                {audit.caution_items.map((item) => (
                  <div
                    key={item.id}
                    className="rounded-xl border border-amber-300 bg-amber-50/70 p-2.5 text-xs text-amber-950"
                  >
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-amber-700 px-2 py-0.5 text-[10px] font-extrabold text-white">
                        {item.category_label_es}
                      </span>
                      <span className="font-extrabold text-slate-950">{item.drugs_label_es}</span>
                    </div>
                    <div className="mt-0.5 font-semibold text-amber-950">{item.title_es}</div>
                    {item.action_note_es && (
                      <p className="mt-0.5 text-[11px] leading-snug text-slate-700">
                        {item.action_note_es}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Optional Written Clinical Note that prints inside the visible box */}
          <div className="rounded-xl border border-indigo-200 bg-indigo-50/45 p-3 text-xs">
            <label
              htmlFor="preprint-ack-note"
              className="block font-extrabold text-indigo-950"
            >
              Constancia escrita opcional para el recuadro impreso (0 % PHI · sin nombre ni RUT/DNI):
            </label>
            <input
              id="preprint-ack-note"
              type="text"
              maxLength={160}
              value={ackNote}
              onChange={(e) => setAckNote(e.target.value)}
              placeholder="Ej.: Beneficio-riesgo asumido por especialista · separar tomas ≥2 h y controlar K+ en 72 h"
              className="mt-1.5 w-full rounded-lg border border-indigo-300 bg-white px-3 py-2 text-xs text-slate-900 placeholder:text-slate-400 focus:border-indigo-700 focus:outline-none"
            />
            <p className="mt-1 text-[10.5px] text-slate-600">
              Si lo dejas en blanco, la hoja imprimirá un renglón visible para escribir el plan de vigilancia a mano.
            </p>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 bg-slate-50 px-5 py-3.5">
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex min-h-[40px] items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-extrabold text-slate-800 transition hover:bg-slate-100"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Volver para ajustar antes de imprimir
          </button>

          <button
            type="button"
            onClick={() => onConfirmPrint(ackNote.trim())}
            className={`inline-flex min-h-[40px] items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-extrabold text-white shadow-xs transition ${
              isBlocking
                ? "bg-rose-800 hover:bg-rose-900"
                : "bg-teal-800 hover:bg-teal-900"
            }`}
          >
            {isBlocking ? (
              <Printer className="h-4 w-4" aria-hidden="true" />
            ) : (
              <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
            )}
            {isBlocking
              ? `Imprimir con alerta escrita visible (${totalPersisting})`
              : isDocumentedAnchorOnly
                ? "Imprimir con vigilancia de ancla documentada"
                : "Imprimir con precauciones visibles"}
          </button>
        </div>
      </div>
    </div>
  );
}
