"use client";

import { useState } from "react";
import {
  BellRing,
  Check,
  Copy,
  Lock,
  Mail,
  MessageCircle,
  QrCode,
  Send,
  Smartphone,
  Stethoscope,
} from "lucide-react";
import {
  buildCaregiverEmailPayload,
  buildPillboxWhatsappText,
  downloadPillboxAlarmsIcs,
} from "@/lib/calendarIcs";
import type {
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
  ViewMode,
} from "@/lib/types";
import { QrCodeSvg } from "./QrCodeSvg";

interface PillboxMobileHandoffProps {
  schedule: DailySchedulePlan;
  config?: PrintableScheduleConfig | null;
  fullData?: AnalyzeResponse | null;
  caregiverShareUrl?: string;
  viewMode: ViewMode;
}

export function PillboxMobileHandoff({
  schedule,
  config,
  fullData,
  caregiverShareUrl,
  viewMode,
}: PillboxMobileHandoffProps) {
  const [alarmsCount, setAlarmsCount] = useState<number | null>(null);
  const [includeWaLink, setIncludeWaLink] = useState(false);
  const [showQr, setShowQr] = useState(viewMode === "professional");

  // Physician -> Caregiver/Family Email Composer (100% browser memory, 0% PHI server-side)
  const [emailOpen, setEmailOpen] = useState(false);
  const [recipientEmail, setRecipientEmail] = useState("");
  const [recipientGreeting, setRecipientGreeting] = useState("Familia / Cuidador/a");
  const [clinicianNote, setClinicianNote] = useState("");
  const [includeEmailLink, setIncludeEmailLink] = useState(false);
  const [copiedEmail, setCopiedEmail] = useState(false);

  const handleDownloadAlarms = () => {
    const count = downloadPillboxAlarmsIcs(schedule, config);
    setAlarmsCount(count);
  };

  const handleOpenWhatsapp = () => {
    const text = buildPillboxWhatsappText(
      schedule,
      config,
      fullData,
      caregiverShareUrl,
      includeWaLink,
    );
    const encoded = encodeURIComponent(text);
    window.open(`https://wa.me/?text=${encoded}`, "_blank", "noopener,noreferrer");
  };

  const emailPayload = buildCaregiverEmailPayload(
    schedule,
    config,
    fullData,
    caregiverShareUrl,
    recipientGreeting,
    clinicianNote,
    includeEmailLink,
  );

  const handleOpenMailto = () => {
    const cleanTo = recipientEmail.trim();
    const params = new URLSearchParams({
      subject: emailPayload.subject,
      body: emailPayload.body,
    });
    window.location.href = `mailto:${encodeURIComponent(cleanTo)}?${params.toString()}`;
  };

  const handleOpenGmail = () => {
    const cleanTo = recipientEmail.trim();
    const url = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(cleanTo)}&su=${encodeURIComponent(emailPayload.subject)}&body=${encodeURIComponent(emailPayload.body)}`;
    window.open(url, "_blank", "noopener,noreferrer");
  };

  const handleCopyEmail = async () => {
    try {
      await navigator.clipboard.writeText(
        `Asunto: ${emailPayload.subject}\n\n${emailPayload.body}`,
      );
      setCopiedEmail(true);
      setTimeout(() => setCopiedEmail(false), 2600);
    } catch {
      // Ignore clipboard failures
    }
  };

  return (
    <div className="no-print space-y-3 border-t border-slate-200 pt-4">
      {/* 1. Mobile Pillbox Handoff: Alarms (.ics) + WhatsApp + QR */}
      <div className="rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50/80 via-white to-sky-50/50 p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="max-w-2xl space-y-1">
            <div className="flex items-center gap-2 text-sm font-bold text-teal-950">
              <Smartphone className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Llevar este pastillero al celular (Alarmas · WhatsApp · QR)
            </div>
            <p className="text-xs leading-relaxed text-slate-700">
              Crea <strong>alarmas automáticas recurrentes en tu celular (.ics)</strong> para iPhone
              y Android sin guardar datos ni depender de internet, comparte la pauta por{" "}
              <strong>WhatsApp</strong> con tu familia/cuidador o escanea el <strong>QR</strong> en
              consulta.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-1 text-[11px] font-semibold text-teal-900 ring-1 ring-teal-200">
            <Lock className="h-3 w-3 text-teal-700" aria-hidden="true" />
            100 % local · $0 · 0 % PHI
          </span>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleDownloadAlarms}
            className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            <BellRing className="h-3.5 w-3.5" aria-hidden="true" />
            Descargar alarmas al calendario (.ics)
          </button>

          <button
            type="button"
            onClick={handleOpenWhatsapp}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-700 px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-emerald-800"
          >
            <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
            Enviar pastillero por WhatsApp
          </button>

          {caregiverShareUrl && (
            <button
              type="button"
              onClick={() => setShowQr((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3 py-2 text-xs font-semibold text-slate-800 ring-1 ring-slate-300 transition hover:bg-slate-50"
            >
              <QrCode className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              {showQr ? "Ocultar QR del pastillero" : "Mostrar QR para escanear"}
            </button>
          )}
        </div>

        <div className="mt-2.5 flex flex-wrap items-center gap-4 text-[11px] text-slate-600">
          <label className="inline-flex cursor-pointer items-center gap-1.5">
            <input
              type="checkbox"
              checked={includeWaLink}
              onChange={(e) => setIncludeWaLink(e.target.checked)}
              className="h-3.5 w-3.5 rounded border-slate-300 text-teal-700"
            />
            <span>Incluir enlace interactivo del pastillero al abrir WhatsApp</span>
          </label>
          <span className="text-slate-500">
            Nota: WhatsApp no envía alarmas programadas gratuitas sin guardar tu número; para
            recordatorios con sonido usa el botón <strong>Alarmas (.ics)</strong>.
          </span>
        </div>

        {alarmsCount !== null && (
          <div className="mt-3 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-950">
            <strong>
              {alarmsCount > 0
                ? `Listo: se generó el archivo con ${alarmsCount} ${alarmsCount === 1 ? "alarma programada" : "alarmas programadas"} (aviso 10 min antes y a la hora exacta).`
                : "No hay tomas con horario fijo para generar alarmas (solo medicamentos PRN o por confirmar)."}
            </strong>{" "}
            {alarmsCount > 0 &&
              "Ábrelo desde tu teléfono para importar todas las alertas a Google Calendar o Apple Calendar (los tratamientos cortos terminan solos al cumplir los días)."}
          </div>
        )}

        {showQr && caregiverShareUrl && (
          <div className="mt-3 flex flex-col items-start gap-3 rounded-xl border border-teal-200/80 bg-white p-3.5 sm:flex-row sm:items-center">
            <div className="shrink-0 rounded-lg bg-white p-1.5 ring-1 ring-slate-200">
              <QrCodeSvg
                value={caregiverShareUrl}
                size={112}
                label="Código QR del pastillero Pascal para abrir en el celular"
              />
            </div>
            <div className="space-y-1 text-xs text-slate-700">
              <div className="font-bold text-slate-900">
                Escanea con la cámara del celular para llevar este pastillero a casa
              </div>
              <p className="leading-relaxed">
                Abre directamente la vista <strong>Cuidador/a</strong> con este esquema y permite
                descargar las <strong>alarmas (.ics)</strong> o reenviar la pauta por WhatsApp sin
                escribir nada de nuevo.
              </p>
              <p className="text-[11px] text-slate-500">
                El QR codifica los datos únicamente dentro del enlace local (<code>#case=</code>): el
                servidor de Pascal nunca los almacena.
              </p>
            </div>
          </div>
        )}
      </div>

      {/* 2. Physician-Exclusive Email Composer to Family / Caregivers */}
      {viewMode === "professional" && (
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-indigo-800">
                <Mail className="h-4 w-4" aria-hidden="true" />
              </span>
              <div>
                <div className="flex items-center gap-1.5 text-sm font-bold text-indigo-950">
                  <Stethoscope className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                  Enviar pauta por correo a familiares o cuidadores
                </div>
                <p className="text-[11px] text-indigo-900/80">
                  Sale desde tu propio correo profesional (Outlook, Mail o Gmail) · 0 % datos en
                  servidores de Pascal.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setEmailOpen((prev) => !prev)}
              className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-3 py-1.5 text-xs font-bold text-white hover:bg-indigo-800"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
              {emailOpen ? "Ocultar redactor de correo" : "Redactar correo para cuidador/familia"}
            </button>
          </div>

          {emailOpen && (
            <div className="mt-3 space-y-3 border-t border-indigo-200/80 pt-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="caregiver-email-to"
                    className="mb-1 block text-[11px] font-bold text-indigo-950"
                  >
                    Correo del familiar / cuidador (opcional, solo en memoria):
                  </label>
                  <input
                    id="caregiver-email-to"
                    type="email"
                    value={recipientEmail}
                    onChange={(e) => setRecipientEmail(e.target.value)}
                    placeholder="ej. cuidador@correo.com"
                    className="w-full rounded-xl border border-indigo-200 bg-white px-3 py-1.5 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label
                    htmlFor="caregiver-email-greeting"
                    className="mb-1 block text-[11px] font-bold text-indigo-950"
                  >
                    Saludo / destinatario:
                  </label>
                  <input
                    id="caregiver-email-greeting"
                    type="text"
                    maxLength={60}
                    value={recipientGreeting}
                    onChange={(e) => setRecipientGreeting(e.target.value)}
                    placeholder="Familia / Cuidador/a"
                    className="w-full rounded-xl border border-indigo-200 bg-white px-3 py-1.5 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="caregiver-email-note"
                  className="mb-1 block text-[11px] font-bold text-indigo-950"
                >
                  Indicación especial de tu consulta (opcional — aparece destacada arriba del
                  pastillero):
                </label>
                <textarea
                  id="caregiver-email-note"
                  rows={2}
                  maxLength={350}
                  value={clinicianNote}
                  onChange={(e) => setClinicianNote(e.target.value)}
                  placeholder="Ej.: Controlar presión arterial mañana y noche esta semana; si aparece mareo intenso o sangrado, acudir a control."
                  className="w-full rounded-xl border border-indigo-200 bg-white px-3 py-2 text-xs text-slate-900 focus:border-indigo-600 focus:outline-none"
                />
              </div>

              <label className="inline-flex cursor-pointer items-center gap-2 text-[11px] text-indigo-950">
                <input
                  type="checkbox"
                  checked={includeEmailLink}
                  onChange={(e) => setIncludeEmailLink(e.target.checked)}
                  className="h-3.5 w-3.5 rounded border-indigo-300 text-indigo-700"
                />
                <span>
                  Incluir enlace privado a la vista Cuidador/a (<code>#case=</code>; confirmar
                  autorización del paciente antes de enviar información de salud por correo)
                </span>
              </label>

              <details className="rounded-xl border border-indigo-200 bg-white p-2.5 text-xs">
                <summary className="cursor-pointer font-semibold text-indigo-950">
                  Ver vista previa del texto del correo
                </summary>
                <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-2.5 font-sans text-[11px] leading-relaxed text-slate-800">
                  {`Asunto: ${emailPayload.subject}\n\n${emailPayload.body}`}
                </pre>
              </details>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={handleOpenMailto}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-800"
                >
                  <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                  Abrir en mi correo (Outlook / Mail)
                </button>
                <button
                  type="button"
                  onClick={handleOpenGmail}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-xs font-bold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100/70"
                >
                  <Send className="h-3.5 w-3.5" aria-hidden="true" />
                  Abrir borrador en Gmail
                </button>
                <button
                  type="button"
                  onClick={() => void handleCopyEmail()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-white px-3 py-2 text-xs font-semibold text-slate-800 ring-1 ring-slate-300 hover:bg-slate-50"
                >
                  {copiedEmail ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                      Correo copiado
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5 text-slate-600" aria-hidden="true" />
                      Copiar correo listo
                    </>
                  )}
                </button>
              </div>
              <p className="text-[11px] text-slate-600">
                Tip: si deseas adjuntar la hoja imprimible para la nevera o las alarmas{" "}
                <code>.ics</code>, descárgalas arriba y adjúntalas en tu borrador de correo.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
