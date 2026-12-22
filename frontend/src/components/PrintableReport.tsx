"use client";

import { useState } from "react";
import {
  Check,
  ClipboardList,
  Clock,
  Copy,
  ImageDown,
  Link2,
  Lock,
  MessageCircle,
  MessageSquareHeart,
  Printer,
  QrCode,
  Share2,
  ShieldCheck,
  Siren,
  Stethoscope,
  Store,
} from "lucide-react";
import { buildPillboxWhatsappText } from "@/lib/calendarIcs";
import {
  copyTextSafe,
  formatProfileClinicalMarkersEs,
  generatePillboxCardPngBlob,
  isMobileViewportOrTouch,
  shareNativeMobile,
} from "@/lib/mobileUtils";
import type { AnalyzeResponse, PrintableScheduleConfig, PrintTemplateMode, ViewMode } from "@/lib/types";
import { assessQrPayloadCapacity } from "@/lib/caseCodec";
import { QrCodeSvg } from "./QrCodeSvg";

interface PrintableReportProps {
  data: AnalyzeResponse;
  viewMode: ViewMode;
  isStale: boolean;
  proShareUrl: string;
  caregiverShareUrl: string;
  scheduleConfig?: PrintableScheduleConfig | null;
  sharePin?: string;
  onSharePinChange?: (pin: string) => void;
  hasAgreedPlan: boolean;
  hasUnackedCritical?: boolean;
  onPrintTemplate: (template: PrintTemplateMode) => void;
}

function buildFamilyHandoffText(
  data: AnalyzeResponse,
  caregiverUrl: string,
  scheduleConfig?: PrintableScheduleConfig | null,
  pinProtected = false,
): string {
  if (pinProtected) {
    return [
      "🔐 *Relevo de medicamentos protegido con PIN (Pascal)*",
      "",
      "Para proteger la privacidad, la lista de medicamentos y horarios viaja cifrada (AES-256-GCM) dentro del enlace. Te envío el PIN por separado.",
      "",
      caregiverUrl,
    ].join("\n");
  }
  if (data.daily_schedule && data.daily_schedule.slots.length > 0) {
    return buildPillboxWhatsappText(data.daily_schedule, scheduleConfig, data, caregiverUrl, true, false);
  }
  const markers = formatProfileClinicalMarkersEs(data.profile_echo);
  const meds = data.drugs
    .map((d) => `${d.drug.inn_es}${d.drug.raw_dose_text ? ` ${d.drug.raw_dose_text}` : ""}`)
    .join(", ");
  const lines: string[] = [
    `*Relevo de medicamentos en casa (Pascal)*`,
    ...(markers.summaryTokens.length > 0 ? [`• Perfil: ${markers.summaryTokens.join(" · ")}`] : []),
    `• Lista (${data.drugs.length}): ${meds}`,
    `• Urgencias locales: ${data.country_context.emergency_number_es}`,
    ``,
  ];
  if (data.duplicate_alerts.length > 0) {
    lines.push(`*⚠️ DUPLICIDAD DE CAJAS:* ${data.duplicate_alerts[0].title_es}`);
    lines.push(``);
  }
  if (data.red_flag_checklist_es.length > 0) {
    lines.push(`*Señales para consultar hoy:*`);
    for (const rf of data.red_flag_checklist_es.slice(0, 4)) {
      lines.push(`- ${rf}`);
    }
    lines.push(``);
  }
  lines.push(`Abrir pastillero y guía de prospectos en Concomitant Pascal (0 % PHI):`);
  lines.push(caregiverUrl);
  return lines.join("\n");
}

function buildClinicalHandoffText(data: AnalyzeResponse, proUrl: string, pinProtected = false): string {
  if (pinProtected) {
    return [
      "🔐 *Resumen farmacológico protegido con PIN (Pascal)*",
      "",
      "El caso clínico viaja cifrado localmente (AES-256-GCM) sin datos en servidor. Solicita el PIN al paciente/cuidador para abrirlo:",
      "",
      proUrl,
    ].join("\n");
  }
  const markers = formatProfileClinicalMarkersEs(data.profile_echo);
  const lines: string[] = [
    `*Resumen farmacológico para consulta / farmacia (Pascal)*`,
    ...(markers.summaryTokens.length > 0 ? [`Perfil: ${markers.summaryTokens.join(" · ")}`] : []),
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
  scheduleConfig,
  sharePin = "",
  onSharePinChange,
  hasAgreedPlan,
  hasUnackedCritical = false,
  onPrintTemplate,
}: PrintableReportProps) {
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [copyErrorId, setCopyErrorId] = useState<string | null>(null);
  const [pngBusy, setPngBusy] = useState(false);

  const isPinActive = sharePin.trim().length >= 4;

  const copyText = async (text: string, id: string) => {
    const ok = await copyTextSafe(text);
    if (ok) {
      setCopyErrorId(null);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 2500);
    } else {
      setCopyErrorId(id);
      setTimeout(() => setCopyErrorId(null), 3500);
    }
  };

  const openWhatsapp = (text: string) => {
    const encoded = encodeURIComponent(text);
    const url = `https://wa.me/?text=${encoded}`;
    if (isMobileViewportOrTouch()) {
      window.location.href = url;
    } else {
      window.open(url, "_blank", "noopener,noreferrer");
    }
  };

  const handleNativeShareFamily = async () => {
    const res = await shareNativeMobile({
      title: "Horario de medicamentos (Pascal)",
      text: familyText,
    });
    if (res === "unsupported") {
      openWhatsapp(familyText);
    }
  };

  const handleShareOrDownloadPng = async () => {
    if (!data.daily_schedule) return;
    setPngBusy(true);
    try {
      const blob = await generatePillboxCardPngBlob(data.daily_schedule, scheduleConfig, data);
      if (!blob) return;
      const file = new File([blob], "pascal-pastillero.png", { type: "image/png" });
      const shared = await shareNativeMobile({
        title: "Pastillero Diario · Pascal",
        text: "Tarjeta de horario de medicamentos generada con Pascal (0% datos personales).",
        file,
      });
      if (shared === "unsupported") {
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = "pascal-pastillero.png";
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        setTimeout(() => URL.revokeObjectURL(url), 15_000);
      }
    } finally {
      setPngBusy(false);
    }
  };

  const familyText = buildFamilyHandoffText(data, caregiverShareUrl, scheduleConfig, isPinActive);
  const clinicalText = buildClinicalHandoffText(data, proShareUrl, isPinActive);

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
          disabled={isStale || hasUnackedCritical}
          onClick={() => onPrintTemplate("agreed_plan")}
          className={`flex items-center gap-2.5 rounded-xl border p-3 text-left transition disabled:cursor-not-allowed disabled:opacity-55 ${
            hasUnackedCritical
              ? "border-rose-400 bg-rose-50/80"
              : "border-indigo-300 bg-indigo-50/70 hover:bg-indigo-100/80"
          }`}
        >
          {hasUnackedCritical ? (
            <Lock className="h-5 w-5 shrink-0 text-rose-700" aria-hidden="true" />
          ) : (
            <Printer className="h-5 w-5 shrink-0 text-indigo-800" aria-hidden="true" />
          )}
          <div>
            <div className={`text-xs font-bold ${hasUnackedCritical ? "text-rose-950" : "text-indigo-950"}`}>
              {hasUnackedCritical
                ? "Plan Acordado bloqueado (alerta crítica)"
                : hasAgreedPlan
                  ? "Plan Acordado en Consulta (1 pág.)"
                  : "Hoja Plan para Casa (1 pág.)"}
            </div>
            <div className="text-[11px] text-slate-700">
              {hasUnackedCritical
                ? "Corrige o valida la alerta posológica crítica en Resumen antes de imprimir o emitir QR."
                : "Decisiones, laboratorios, alarmas y QR de retorno"}
            </div>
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
              className="min-h-[44px] w-44 rounded-lg border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-sm"
            />
            {isPinActive && (
              <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-bold text-emerald-950 ring-1 ring-emerald-300">
                Cifrado AES activo (sin texto plano en WhatsApp)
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
              <div className="mt-2.5 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => void handleNativeShareFamily()}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-emerald-800 px-3 py-2 text-xs font-bold text-white hover:bg-emerald-900 disabled:opacity-50"
                >
                  <Share2 className="h-4 w-4" aria-hidden="true" />
                  Compartir / WhatsApp
                </button>
                {data.daily_schedule && (
                  <button
                    type="button"
                    disabled={isStale || pngBusy}
                    onClick={() => void handleShareOrDownloadPng()}
                    className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-emerald-300 bg-white px-3 py-2 text-xs font-bold text-emerald-950 hover:bg-emerald-50 disabled:opacity-50"
                  >
                    <ImageDown className="h-4 w-4" aria-hidden="true" />
                    {pngBusy ? "Generando..." : "Tarjeta PNG"}
                  </button>
                )}
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => void copyText(familyText, "wa_fam")}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-emerald-300 bg-white px-3 py-2 text-xs font-bold text-emerald-950 hover:bg-emerald-50"
                >
                  {copiedId === "wa_fam" ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  {copiedId === "wa_fam"
                    ? "Copiado"
                    : copyErrorId === "wa_fam"
                      ? "No se pudo copiar"
                      : "Copiar texto"}
                </button>
              </div>
            </div>

            {/* Telehealth / Pharmacy Handoff */}
            <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-3">
              <div className="text-xs font-bold text-teal-950">Resumen Teleconsulta / Farmacia</div>
              <p className="mt-0.5 text-xs text-slate-700">
                Envía lista conciliada, cruces clave y enlace que abre directo en lente Profesional.
              </p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={isStale}
                  onClick={() => openWhatsapp(clinicalText)}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-teal-800 px-3 py-2 text-xs font-bold text-white hover:bg-teal-900 disabled:opacity-50"
                >
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  Abrir WhatsApp
                </button>
                <button
                  type="button"
                  onClick={() => void copyText(proShareUrl, "link_pro")}
                  className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3 py-2 text-xs font-bold text-teal-950 hover:bg-teal-50"
                >
                  {copiedId === "link_pro" ? <Check className="h-4 w-4" /> : <Link2 className="h-4 w-4" />}
                  {copiedId === "link_pro"
                    ? "Enlace copiado"
                    : copyErrorId === "link_pro"
                      ? "No se pudo copiar"
                      : "Copiar enlace"}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Live QR on Screen for Showing at Pharmacy / Clinic (with Hospital >2200-char QR density guard!) */}
        {(() => {
          const qrCap = assessQrPayloadCapacity(proShareUrl, data.drugs.length);
          return (
            <div className="flex items-center gap-3 rounded-xl border border-slate-200 bg-slate-50/80 p-3">
              {qrCap.status === "too_large_for_qr" ? (
                <div className="space-y-1 text-xs">
                  <div className="inline-flex items-center gap-1 font-bold text-indigo-950">
                    <Link2 className="h-4 w-4 text-indigo-800" aria-hidden="true" />
                    Esquema extenso ({data.drugs.length} fármacos · {qrCap.charCount} car.)
                  </div>
                  <p className="text-xs leading-snug text-slate-700">{qrCap.message_es}</p>
                </div>
              ) : (
                <>
                  <QrCodeSvg
                    value={proShareUrl}
                    size={112}
                    expandable
                    label="QR para abrir en consulta o farmacia"
                    fullscreenCaption="Muestra este código al médico o farmacéutico para abrir tu Resumen Clínico de 30 s sin dictar tus medicamentos."
                  />
                  <div className="space-y-1 text-xs">
                    <div className="inline-flex items-center gap-1 font-bold text-slate-900">
                      <QrCode className="h-4 w-4 text-teal-800" aria-hidden="true" />
                      Muestra este QR en consulta o farmacia
                    </div>
                    <p className="text-xs leading-snug text-slate-600">
                      {qrCap.status === "dense"
                        ? qrCap.message_es
                        : "Toca el QR para ampliarlo a pantalla completa: el médico o farmacéutico lo escanea y abre al instante tu lista conciliada y dosis."}
                    </p>
                  </div>
                </>
              )}
            </div>
          );
        })()}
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
