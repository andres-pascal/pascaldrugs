"use client";

import { useState } from "react";
import {
  Check,
  ClipboardList,
  Clock,
  Copy,
  Link2,
  Lock,
  MessageCircle,
  MessageSquareHeart,
  Printer,
  QrCode,
  ShieldCheck,
  Siren,
  Stethoscope,
  Store,
} from "lucide-react";
import type { AnalyzeResponse, PrintTemplateMode, ViewMode } from "@/lib/types";
import { QrCodeSvg } from "./QrCodeSvg";

interface PrintableReportProps {
  data: AnalyzeResponse;
  viewMode: ViewMode;
  isStale: boolean;
  proShareUrl: string;
  caregiverShareUrl: string;
  sharePin?: string;
  onSharePinChange?: (pin: string) => void;
  hasAgreedPlan: boolean;
  onPrintTemplate: (template: PrintTemplateMode) => void;
}

function buildFamilyHandoffText(data: AnalyzeResponse, caregiverUrl: string): string {
  const meds = data.drugs
    .map((d) => `${d.drug.inn_es}${d.drug.raw_dose_text ? ` ${d.drug.raw_dose_text}` : ""}`)
    .join(", ");
  const lines: string[] = [
    `*Relevo de medicamentos en casa (Pascal)*`,
    `• Lista (${data.drugs.length}): ${meds}`,
    `• Urgencias locales: ${data.country_context.emergency_number_es}`,
    ``,
  ];
  if (data.duplicate_alerts.length > 0) {
    lines.push(`*⚠️ DUPLICIDAD DE CAJAS:* ${data.duplicate_alerts[0].title_es}`);
    lines.push(``);
  }
  if (data.daily_schedule && data.daily_schedule.slots.length > 0) {
    lines.push(`*Horarios sugeridos:*`);
    for (const slot of data.daily_schedule.slots) {
      const names = slot.items.map((it) => it.drug_inn_es).join(", ");
      lines.push(`- ${slot.suggested_time_es} (${slot.label_es}): ${names}`);
    }
    lines.push(``);
  }
  if (data.red_flag_checklist_es.length > 0) {
    lines.push(`*Señales para consultar hoy:*`);
    for (const rf of data.red_flag_checklist_es.slice(0, 4)) {
      lines.push(`- ${rf}`);
    }
    lines.push(``);
  }
  lines.push(`Abrir pastillero y brújula en Pascal (sin registro):`);
  lines.push(caregiverUrl);
  return lines.join("\n");
}

function buildClinicalHandoffText(data: AnalyzeResponse, proUrl: string): string {
  const lines: string[] = [
    `*Resumen farmacológico para consulta / farmacia (Pascal)*`,
    data.clinical_brief_30s?.reconciliation_summary_es ||
      `Medicamentos: ${data.drugs.map((d) => d.drug.inn_es).join(", ")}`,
    ``,
  ];
  if (data.interactions.length > 0) {
    lines.push(`*Interacciones detectadas:*`);
    for (const inter of data.interactions.slice(0, 4)) {
      lines.push(`- ${inter.drug_a_es} + ${inter.drug_b_es}: ${inter.title_es}`);
    }
    lines.push(``);
  }
  if (data.consultation_questions.length > 0) {
    lines.push(`*Preguntas priorizadas:*`);
    data.consultation_questions.slice(0, 3).forEach((q, idx) => {
      lines.push(`${idx + 1}. ${q.question_es}`);
    });
    lines.push(``);
  }
  lines.push(`Abrir Vista Profesional (30s brief) en Pascal:`);
  lines.push(proUrl);
  return lines.join("\n");
}

export function PrintableReport({
  data,
  viewMode,
  isStale,
  proShareUrl,
  caregiverShareUrl,
  sharePin = "",
  onSharePinChange,
  hasAgreedPlan,
  onPrintTemplate,
}: PrintableReportProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const copyText = async (text: string, id: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2500);
    } catch {
      // Clipboard unavailable
    }
  };

  const openWhatsapp = (text: string) => {
    const encoded = encodeURIComponent(text);
    window.open(`https://wa.me/?text=${encoded}`, "_blank", "noopener,noreferrer");
  };

  const familyText = buildFamilyHandoffText(data, caregiverShareUrl);
  const clinicalText = buildClinicalHandoffText(data, proShareUrl);

  return (
    <section className="no-print space-y-5 rounded-2xl border border-teal-200 bg-white p-5 shadow-xs">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <MessageSquareHeart className="h-5 w-5 text-teal-800" aria-hidden="true" />
            Compartir, llevar a consulta e imprimir (hojas exactas de 1 página)
          </h2>
          <p className="mt-0.5 text-xs text-slate-600">
            Un solo caso anónimo con cierre de ciclo: imprime la hoja justa para el refrigerador o el box médico, o comparte por WhatsApp y código QR sin guardar datos en ningún servidor.
          </p>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-200">
          <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
          {viewMode === "professional"
            ? "Privacidad #hash · Cero PHI en servidor"
            : "Privado: tus datos nunca se guardan en un servidor"}
        </span>
      </div>

      {/* 3 Dedicated 1-Page Print Templates */}
      <div className="grid gap-2.5 sm:grid-cols-3">
        <button
          type="button"
          disabled={isStale}
          onClick={() => onPrintTemplate("consultation")}
          className="flex items-center gap-2.5 rounded-xl border border-teal-300 bg-teal-50/70 p-3 text-left transition hover:bg-teal-100/80 disabled:opacity-50"
        >
          <Printer className="h-5 w-5 shrink-0 text-teal-800" aria-hidden="true" />
          <div>
            <div className="text-xs font-bold text-teal-950">Hoja de Consulta / Farmacia (1 pág.)</div>
            <div className="text-[11px] text-slate-700">Tabla conciliada, preguntas y QR Profesional</div>
          </div>
        </button>

        <button
          type="button"
          disabled={isStale}
          onClick={() => onPrintTemplate("fridge_pillbox")}
          className="flex items-center gap-2.5 rounded-xl border border-amber-300 bg-amber-50/70 p-3 text-left transition hover:bg-amber-100/80 disabled:opacity-50"
        >
          <Printer className="h-5 w-5 shrink-0 text-amber-800" aria-hidden="true" />
          <div>
            <div className="text-xs font-bold text-amber-950">Horario Personalizado de Medicamentos (PDF)</div>
            <div className="text-[11px] text-slate-700">Días, horarios exactos, comidas, interacciones y recomendaciones</div>
          </div>
        </button>

        <button
          type="button"
          disabled={isStale}
          onClick={() => onPrintTemplate("agreed_plan")}
          className="flex items-center gap-2.5 rounded-xl border border-indigo-300 bg-indigo-50/70 p-3 text-left transition hover:bg-indigo-100/80 disabled:opacity-50"
        >
          <Printer className="h-5 w-5 shrink-0 text-indigo-800" aria-hidden="true" />
          <div>
            <div className="text-xs font-bold text-indigo-950">
              {hasAgreedPlan ? "Plan Acordado en Consulta (1 pág.)" : "Hoja Plan para Casa (1 pág.)"}
            </div>
            <div className="text-[11px] text-slate-700">Decisiones, laboratorios, alarmas y QR de retorno</div>
          </div>
        </button>
      </div>

      {/* Optional AES-256-GCM PIN Encryption Strip (RGPD Art. 9 / Privacy protection for shared URLs & QRs) */}
      {onSharePinChange && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50/90 p-3 text-xs">
          <div className="flex items-start gap-2">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
            <div>
              <div className="font-bold text-slate-900">
                Proteger enlace/QR con PIN opcional (cifrado AES-256-GCM local)
              </div>
              <p className="text-[11px] text-slate-600">
                El enlace contiene datos de salud (RGPD Art. 9). Si lo enviarás por WhatsApp o incluye genotipos/embarazo, escribe un PIN de 4–8 caracteres para cifrarlo en tu navegador antes de compartir.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <input
              type="password"
              inputMode="text"
              maxLength={12}
              value={sharePin}
              onChange={(e) => onSharePinChange(e.target.value)}
              placeholder="PIN opcional (4+ car.)"
              aria-label="PIN opcional para cifrar enlace y código QR"
              className="w-40 rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            />
            {sharePin.trim().length >= 4 && (
              <span className="rounded-full bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-950 ring-1 ring-emerald-300">
                Cifrado AES activo
              </span>
            )}
          </div>
        </div>
      )}

      {/* WhatsApp Handoffs + Live Professional QR */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-2.5 lg:col-span-2">
          <div className="text-xs font-bold uppercase tracking-wide text-slate-700">
            {viewMode === "professional"
              ? "Mensajes listos para WhatsApp / enlace sin servidor (#case=)"
              : "Compartir por WhatsApp o enlace privado (sin guardar datos)"}
          </div>
          <div className="grid gap-2.5 sm:grid-cols-2">
            {/* Family / Caregiver Handoff */}
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3">
              <div className="text-xs font-bold text-emerald-950">Relevo Familiar / Cuidador</div>
              <p className="mt-0.5 text-[11px] text-slate-700">
                Envía horarios, alertas clave y enlace que abre directo en lente Cuidador/a.
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => openWhatsapp(familyText)}
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-800 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-900 disabled:opacity-50"
                >
                  <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  Abrir WhatsApp
                </button>
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => void copyText(familyText, "wa_fam")}
                  className="inline-flex items-center gap-1 rounded-lg border border-emerald-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-emerald-950 hover:bg-emerald-50"
                >
                  {copiedId === "wa_fam" ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
                  {copiedId === "wa_fam" ? "Copiado" : "Copiar texto"}
                </button>
              </div>
            </div>

            {/* Telehealth / Pharmacy Handoff */}
            <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-3">
              <div className="text-xs font-bold text-teal-950">Resumen Teleconsulta / Farmacia</div>
              <p className="mt-0.5 text-[11px] text-slate-700">
                Envía lista conciliada, cruces clave y enlace que abre directo en lente Profesional.
              </p>
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => openWhatsapp(clinicalText)}
                  className="inline-flex items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1.5 text-xs font-semibold text-white hover:bg-teal-900 disabled:opacity-50"
                >
                  <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
                  Abrir WhatsApp
                </button>
                <button
                  type="button"
                  onClick={() => void copyText(proShareUrl, "link_pro")}
                  className="inline-flex items-center gap-1 rounded-lg border border-teal-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-teal-950 hover:bg-teal-50"
                >
                  {copiedId === "link_pro" ? <Check className="h-3.5 w-3.5" /> : <Link2 className="h-3.5 w-3.5" />}
                  {copiedId === "link_pro" ? "Enlace copiado" : "Copiar enlace"}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Live QR on Screen for Showing at Pharmacy / Clinic */}
        <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50/80 p-3">
          <QrCodeSvg value={proShareUrl} size={96} label="Código QR para abrir este caso en Vista Profesional" />
          <div className="space-y-1 text-xs">
            <div className="inline-flex items-center gap-1 font-bold text-slate-900">
              <QrCode className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
              Muestra este QR en consulta o farmacia
            </div>
            <p className="text-[11px] leading-snug text-slate-600">
              El médico o farmacéutico lo escanea y abre al instante tu Resumen Clínico de 30s con todos los medicamentos y dosis.
            </p>
          </div>
        </div>
      </div>

      {/* Collaborative Consultation Questions + Checklists */}
      <div className="grid gap-4 border-t border-slate-100 pt-4 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-xs font-bold uppercase tracking-wide text-teal-950">
            Preguntas priorizadas para tu consulta ({data.consultation_questions.length})
          </h3>
          <ol className="space-y-2">
            {data.consultation_questions.map((q, idx) => (
              <li key={idx} className="rounded-xl bg-teal-50/60 p-3 ring-1 ring-teal-200/80">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="text-xs font-semibold text-slate-900">
                    {idx + 1}.{" "}
                    {viewMode === "caregiver" && q.question_caregiver_es
                      ? q.question_caregiver_es
                      : q.question_es}
                  </div>
                  <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-200">
                    {q.resolution_owner === "pharmacist" ? (
                      <>
                        <Store className="h-2.5 w-2.5" aria-hidden="true" /> Farmacia
                      </>
                    ) : q.resolution_owner === "shared" ? (
                      <>
                        <Store className="h-2.5 w-2.5" aria-hidden="true" /> Farmacia / Médico
                      </>
                    ) : (
                      <>
                        <Stethoscope className="h-2.5 w-2.5" aria-hidden="true" /> Médico
                      </>
                    )}
                  </span>
                </div>
                <div className="mt-1 text-xs text-slate-600">Motivo: {q.rationale_es}</div>
              </li>
            ))}
          </ol>
        </div>

        <div className="space-y-3">
          {data.red_flag_checklist_es.length > 0 ? (
            <div>
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-rose-900">
                <Siren className="h-3.5 w-3.5 text-rose-700" aria-hidden="true" />
                Checklist de señales de alarma
              </h3>
              <ul className="space-y-1.5 rounded-xl bg-rose-50/50 p-3.5 ring-1 ring-rose-200">
                {data.red_flag_checklist_es.map((symptom) => (
                  <li key={symptom} className="flex items-start gap-2 text-xs text-slate-900">
                    <span className="mt-0.5 h-3.5 w-3.5 shrink-0 rounded border border-rose-400 bg-white" aria-hidden="true" />
                    <span>{symptom}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : data.symptoms_checklist_es.length > 0 ? (
            <div>
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-slate-800">
                <ClipboardList className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                Vigilancia general
              </h3>
              <ul className="space-y-1.5 rounded-xl bg-slate-50 p-3.5 ring-1 ring-slate-200">
                {data.symptoms_checklist_es.map((symptom) => (
                  <li key={symptom} className="flex items-start gap-2 text-xs text-slate-800">
                    <span className="mt-0.5 h-3.5 w-3.5 shrink-0 rounded border border-slate-400 bg-white" aria-hidden="true" />
                    <span>{symptom}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          {data.practical_tips_summary_es.length > 0 && (
            <div>
              <h3 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-teal-950">
                <Clock className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
                Consejos prácticos de toma
              </h3>
              <ul className="list-disc space-y-1 rounded-xl bg-teal-50/40 p-3.5 pl-7 text-xs text-slate-800 ring-1 ring-teal-200">
                {data.practical_tips_summary_es.map((tip) => (
                  <li key={tip}>{tip}</li>
                ))}
              </ul>
            </div>
          )}

          <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600 ring-1 ring-slate-200">
            <strong className="text-slate-800">Fuentes consultadas en este informe:</strong>{" "}
            {data.data_sources_used.join(" · ")}
          </div>
        </div>
      </div>
    </section>
  );
}
