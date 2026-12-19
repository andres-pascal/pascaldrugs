"use client";

import { useMemo, useState } from "react";
import {
  BellRing,
  BookOpen,
  CalendarPlus,
  Check,
  Copy,
  ImageDown,
  Lock,
  Mail,
  MessageCircle,
  QrCode,
  Send,
  Share2,
  Smartphone,
  Stethoscope,
} from "lucide-react";
import { CalendarImportGuide } from "./CalendarImportGuide";
import { loadAlarmPrefs } from "@/lib/alarmStorage";
import {
  buildCaregiverEmailPayload,
  buildGoogleCalendarAlarmLinks,
  buildPillboxWhatsappText,
  buildPlainAlarmChecklistText,
  downloadPillboxAlarmsIcs,
} from "@/lib/calendarIcs";
import {
  buildSafeMailtoUrl,
  copyTextSafe,
  generatePillboxCardPngBlob,
  isMobileViewportOrTouch,
  loadDailyTakenDoses,
  shareNativeMobile,
} from "@/lib/mobileUtils";
import type {
  AnalyzeResponse,
  DailySchedulePlan,
  PrintableScheduleConfig,
  ProClinicBranding,
  ViewMode,
} from "@/lib/types";
import { QrCodeSvg } from "./QrCodeSvg";

interface PillboxMobileHandoffProps {
  schedule: DailySchedulePlan;
  config?: PrintableScheduleConfig | null;
  fullData?: AnalyzeResponse | null;
  caregiverShareUrl?: string;
  viewMode: ViewMode;
  pinProtected?: boolean;
  proBranding?: ProClinicBranding | null;
  isProActive?: boolean;
  profileKey?: string;
}

export function PillboxMobileHandoff({
  schedule,
  config,
  fullData,
  caregiverShareUrl,
  viewMode,
  pinProtected = false,
  proBranding = null,
  isProActive = false,
  profileKey = "default",
}: PillboxMobileHandoffProps) {
  const [alarmsCount, setAlarmsCount] = useState<number | null>(null);
  const [showImportGuide, setShowImportGuide] = useState(false);
  const [copiedChecklist, setCopiedChecklist] = useState(false);
  const [showGoogleCal, setShowGoogleCal] = useState(false);
  const [discreetCalendar, setDiscreetCalendar] = useState(false);
  const [groupedAlarms, setGroupedAlarms] = useState(true);
  const [includeWaLink, setIncludeWaLink] = useState(pinProtected);
  const [showQr, setShowQr] = useState(viewMode === "professional");
  const [pngBusy, setPngBusy] = useState(false);

  // Email Composer (100% browser memory, 0% PHI server-side — available for Clinician & Caregiver!)
  const [emailOpen, setEmailOpen] = useState(false);
  const [recipientEmail, setRecipientEmail] = useState("");
  const [recipientGreeting, setRecipientGreeting] = useState("Familia / Cuidador/a");
  const [clinicianNote, setClinicianNote] = useState("");
  const [includeEmailLink, setIncludeEmailLink] = useState(false);
  const [copiedEmail, setCopiedEmail] = useState(false);
  const [copyError, setCopyError] = useState(false);
  const [mailtoTruncatedNote, setMailtoTruncatedNote] = useState(false);

  const enabledAlarmDrugKeys = useMemo(() => {
    if (typeof window === "undefined") return null;
    const prefs = loadAlarmPrefs(profileKey);
    const disabledEntries = Object.entries(prefs.enabledByDrug).filter(([, enabled]) => enabled === false);
    if (disabledEntries.length === 0) return null;
    const enabledSet = new Set<string>();
    for (const slot of schedule.slots) {
      if (slot.slot_id === "hold_confirm" || slot.slot_id === "prn_as_needed") continue;
      for (const item of slot.items) {
        const key = item.drug_inn_en.trim().toLowerCase();
        if (prefs.enabledByDrug[key] !== false) enabledSet.add(key);
      }
    }
    return enabledSet;
  }, [schedule, profileKey]);

  const googleCalLinks = useMemo(
    () => buildGoogleCalendarAlarmLinks(schedule, config, discreetCalendar, enabledAlarmDrugKeys),
    [schedule, config, discreetCalendar, enabledAlarmDrugKeys],
  );

  const handleDownloadAlarms = () => {
    const count = downloadPillboxAlarmsIcs(schedule, config, discreetCalendar, groupedAlarms, {
      leadMinutes: 10,
      enabledDrugKeys: enabledAlarmDrugKeys,
    });
    setAlarmsCount(count);
    if (count > 0) setShowImportGuide(true);
  };

  const takenTodayMap = typeof window !== "undefined" ? loadDailyTakenDoses(profileKey) : null;

  const whatsappText = buildPillboxWhatsappText(
    schedule,
    config,
    fullData,
    caregiverShareUrl,
    includeWaLink || pinProtected,
    pinProtected,
    takenTodayMap,
  );

  const handleOpenWhatsapp = () => {
    const url = `https://wa.me/?text=${encodeURIComponent(whatsappText)}`;
    if (isMobileViewportOrTouch()) {
      window.location.href = url;
    } else {
      window.open(url, "_blank", "noopener,noreferrer");
    }
  };

  const handleNativeShare = async () => {
    const res = await shareNativeMobile({
      title: "Pastillero Diario · Pascal",
      text: whatsappText,
    });
    if (res === "unsupported") {
      handleOpenWhatsapp();
    }
  };

  const handleDownloadOrSharePng = async () => {
    setPngBusy(true);
    try {
      const blob = await generatePillboxCardPngBlob(
        schedule,
        config,
        fullData,
        isProActive ? proBranding : null,
      );
      if (!blob) return;
      const file = new File([blob], "pascal-pastillero.png", { type: "image/png" });
      const shared = await shareNativeMobile({
        title: "Pastillero Diario · Pascal",
        text: "Horario de medicamentos (sin datos personales).",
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

  const emailPayload = buildCaregiverEmailPayload(
    schedule,
    config,
    fullData,
    caregiverShareUrl,
    recipientGreeting,
    clinicianNote,
    includeEmailLink,
    isProActive ? proBranding : null,
  );

  const handleOpenMailto = () => {
    const { url, wasTruncated } = buildSafeMailtoUrl(
      recipientEmail,
      emailPayload.subject,
      emailPayload.body,
    );
    setMailtoTruncatedNote(wasTruncated);
    window.location.href = url;
  };

  const handleOpenGmail = () => {
    const cleanTo = recipientEmail.trim();
    const { wasTruncated } = buildSafeMailtoUrl(
      cleanTo,
      emailPayload.subject,
      emailPayload.body,
      1900,
    );
    const bodyForUrl = wasTruncated
      ? `${emailPayload.body.slice(0, 1250)}\n\n[Resumen acortado — usa 'Copiar correo listo' en Pascal para el texto completo.]`
      : emailPayload.body;
    const url = `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(cleanTo)}&su=${encodeURIComponent(emailPayload.subject)}&body=${encodeURIComponent(bodyForUrl)}`;
    window.open(url, "_blank", "noopener,noreferrer");
  };

  const handleCopyEmail = async () => {
    const ok = await copyTextSafe(`Asunto: ${emailPayload.subject}\n\n${emailPayload.body}`);
    if (ok) {
      setCopyError(false);
      setCopiedEmail(true);
      setTimeout(() => setCopiedEmail(false), 2600);
    } else {
      setCopyError(true);
      setTimeout(() => setCopyError(false), 3500);
    }
  };

  return (
    <div className="no-print space-y-3 border-t border-slate-200 pt-4">
      {/* 1. Mobile Pillbox Handoff: Google Calendar + .ics + Native Share/WhatsApp + PNG Card + Expandable QR */}
      <div className="rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50/80 via-white to-sky-50/50 p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="max-w-2xl space-y-1">
            <div className="flex items-center gap-2 text-sm font-bold text-teal-950">
              <Smartphone className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              Alarmas en el celular, WhatsApp, tarjeta PNG y QR
            </div>
            <p className="text-sm leading-relaxed text-slate-700 sm:text-xs">
              Activa <strong>alarmas diarias en Google Calendar (Android)</strong> o{" "}
              <strong>Apple Calendar (.ics)</strong>, comparte la pauta por{" "}
              <strong>WhatsApp / tarjeta imagen</strong> (sin impresora) o muestra el{" "}
              <strong>QR en pantalla completa</strong>.
            </p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-white px-2.5 py-1 text-xs font-semibold text-teal-900 ring-1 ring-teal-200">
            <Lock className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
            100 % local · 0 % PHI
          </span>
        </div>

        <div className="mt-3 grid gap-2 sm:flex sm:flex-wrap sm:items-center">
          {googleCalLinks.length > 0 && (
            <button
              type="button"
              onClick={() => setShowGoogleCal((prev) => !prev)}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2.5 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900"
            >
              <CalendarPlus className="h-4 w-4 shrink-0" aria-hidden="true" />
              {showGoogleCal
                ? "Ocultar alarmas Google Calendar"
                : `Alarmas Google Calendar (${googleCalLinks.length} tomas)`}
            </button>
          )}

          <button
            type="button"
            onClick={handleDownloadAlarms}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-teal-300 bg-white px-3.5 py-2.5 text-xs font-bold text-teal-950 shadow-2xs transition hover:bg-teal-50"
          >
            <BellRing className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            Apple Calendar / .ics
          </button>

          <button
            type="button"
            aria-expanded={showImportGuide}
            onClick={() => setShowImportGuide((prev) => !prev)}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2.5 text-xs font-bold text-slate-800 transition hover:border-teal-400 hover:bg-teal-50/70"
          >
            <BookOpen className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
            {showImportGuide ? "Ocultar tutorial .ics" : "¿Cómo cargar el .ics?"}
          </button>

          <button
            type="button"
            onClick={() => void handleNativeShare()}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-emerald-700 px-3.5 py-2.5 text-xs font-bold text-white shadow-xs transition hover:bg-emerald-800"
          >
            <Share2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            Compartir / WhatsApp
          </button>

          <button
            type="button"
            disabled={pngBusy}
            onClick={() => void handleDownloadOrSharePng()}
            className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl border border-emerald-300 bg-white px-3.5 py-2.5 text-xs font-bold text-emerald-950 transition hover:bg-emerald-50 disabled:opacity-50"
          >
            <ImageDown className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
            {pngBusy ? "Generando imagen..." : "Tarjeta PNG (sin impresora)"}
          </button>

          {caregiverShareUrl && (
            <button
              type="button"
              onClick={() => setShowQr((prev) => !prev)}
              className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-white px-3.5 py-2.5 text-xs font-bold text-slate-800 ring-1 ring-slate-300 transition hover:bg-slate-50"
            >
              <QrCode className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              {showQr ? "Ocultar QR" : "QR para otro celular"}
            </button>
          )}
        </div>

        <div className="mt-2.5 flex flex-wrap gap-2">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-teal-200/80 bg-white/90 px-3 py-2 text-xs text-slate-800">
            <input
              type="checkbox"
              checked={groupedAlarms}
              onChange={(e) => setGroupedAlarms(e.target.checked)}
              className="h-4 w-4 rounded border-slate-400 text-teal-800 focus:ring-teal-700"
            />
            <span>
              <strong>Agrupar por franja horaria</strong> (1 aviso por horario · evita fatiga de alarmas)
            </span>
          </label>
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-teal-200/80 bg-white/90 px-3 py-2 text-xs text-slate-800">
            <input
              type="checkbox"
              checked={discreetCalendar}
              onChange={(e) => setDiscreetCalendar(e.target.checked)}
              className="h-4 w-4 rounded border-slate-400 text-teal-800 focus:ring-teal-700"
            />
            <span>
              <strong>Modo discreto en alarmas de calendario</strong> (muestra &ldquo;Toma Mañana 💊&rdquo; en lugar del nombre del medicamento en pantalla bloqueada)
            </span>
          </label>
        </div>

        {/* Direct Android-Friendly Google Calendar 1-Tap Alarm List */}
        {showGoogleCal && googleCalLinks.length > 0 && (
          <div className="mt-3 space-y-2 rounded-xl border border-teal-200 bg-white p-3">
            <div className="text-xs font-bold text-teal-950">
              Añadir cada toma directo a Google Calendar (ideal en Android Chrome):
            </div>
            <p className="text-xs text-slate-600">
              Toca cada medicamento para guardarlo con repetición automática (los crónicos quedan activos sin cortarse a los 30 días; los ciclos cortos terminan solos).
            </p>
            <div className="grid gap-1.5 sm:grid-cols-2">
              {googleCalLinks.map((lnk) => (
                <a
                  key={lnk.id}
                  href={lnk.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex min-h-[44px] items-center justify-between gap-2 rounded-xl border border-teal-200 bg-teal-50/50 px-3 py-2 text-xs font-semibold text-teal-950 transition hover:bg-teal-100"
                >
                  <span className="truncate">
                    <strong className="text-teal-800">{lnk.time_es}</strong> · {lnk.label_es}
                  </span>
                  <span className="shrink-0 rounded-md bg-white px-2 py-0.5 text-[11px] font-bold text-teal-800 ring-1 ring-teal-200">
                    + Añadir
                  </span>
                </a>
              ))}
            </div>
          </div>
        )}

        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-slate-700">
          {!pinProtected && (
            <label className="inline-flex min-h-[36px] cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={includeWaLink}
                onChange={(e) => setIncludeWaLink(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-teal-700"
              />
              <span>Incluir enlace interactivo del pastillero al compartir</span>
            </label>
          )}
          <button
            type="button"
            onClick={handleOpenWhatsapp}
            className="inline-flex min-h-[36px] items-center gap-1 font-semibold text-emerald-800 underline hover:text-emerald-950"
          >
            <MessageCircle className="h-3.5 w-3.5" aria-hidden="true" />
            Abrir directo en WhatsApp
          </button>
        </div>

        {alarmsCount !== null && alarmsCount === 0 && (
          <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950">
            <strong>
              No hay tomas con horario fijo para generar alarmas (solo PRN o retenidos por confirmar).
            </strong>
          </div>
        )}

        {showImportGuide && (
          <div className="mt-3">
            <CalendarImportGuide
              justDownloadedCount={alarmsCount && alarmsCount > 0 ? alarmsCount : null}
              onOpenDirectGoogleCalendar={() => setShowGoogleCal(true)}
              onCopyChecklist={() => {
                const txt = buildPlainAlarmChecklistText(schedule, config, enabledAlarmDrugKeys);
                void copyTextSafe(txt).then((ok) => {
                  if (ok) {
                    setCopiedChecklist(true);
                    window.setTimeout(() => setCopiedChecklist(false), 3200);
                  }
                });
              }}
              copiedChecklist={copiedChecklist}
              onClose={() => setShowImportGuide(false)}
            />
          </div>
        )}

        {showQr && caregiverShareUrl && (
          <div className="mt-3 flex flex-col items-start gap-3 rounded-xl border border-teal-200/80 bg-white p-3.5 sm:flex-row sm:items-center">
            <QrCodeSvg
              value={caregiverShareUrl}
              size={128}
              expandable
              label="QR del pastillero Pascal"
              fullscreenCaption="Muestra este código a tu familiar o paciente para abrir el pastillero con horarios editados directamente en su celular."
            />
            <div className="space-y-1 text-xs text-slate-700">
              <div className="font-bold text-slate-900">
                Toca «Ampliar QR» para escanearlo de celular a celular
              </div>
              <p className="leading-relaxed">
                Abre directamente el <strong>Pastillero en vista Cuidador/a</strong> conservando tus horarios, dosis y notas personalizadas (<code>#case=</code>, 0 % datos en servidor).
              </p>
            </div>
          </div>
        )}
      </div>

      {/* 2. Email Composer to Family / Caregivers / Nurses (Clinician & Caregiver!) */}
      {(viewMode === "professional" || viewMode === "caregiver") && (
        <div className="rounded-2xl border border-indigo-200 bg-indigo-50/50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-indigo-100 text-indigo-800">
                <Mail className="h-4 w-4" aria-hidden="true" />
              </span>
              <div>
                <div className="flex items-center gap-1.5 text-sm font-bold text-indigo-950">
                  <Stethoscope className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                  {viewMode === "professional"
                    ? "Enviar pauta por correo a familiares o cuidadores"
                    : "Enviar pauta por correo a otro familiar, enfermera o colegio"}
                </div>
                <p className="text-xs text-indigo-900/80">
                  Sale desde tu propia app de correo · 0 % datos en servidores de Pascal.
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={() => setEmailOpen((prev) => !prev)}
              className="inline-flex min-h-[44px] items-center gap-1.5 rounded-xl bg-indigo-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-800"
            >
              <Send className="h-3.5 w-3.5" aria-hidden="true" />
              {emailOpen ? "Ocultar redactor" : "Redactar correo"}
            </button>
          </div>

          {emailOpen && (
            <div className="mt-3 space-y-3 border-t border-indigo-200/80 pt-3">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="caregiver-email-to"
                    className="mb-1 block text-xs font-bold text-indigo-950"
                  >
                    Correo destinatario (opcional, solo en memoria):
                  </label>
                  <input
                    id="caregiver-email-to"
                    type="email"
                    value={recipientEmail}
                    onChange={(e) => setRecipientEmail(e.target.value)}
                    placeholder="ej. cuidador@correo.com"
                    className="min-h-[44px] w-full rounded-xl border border-indigo-200 bg-white px-3 py-2 text-base text-slate-900 focus:border-indigo-600 focus:outline-none sm:text-sm"
                  />
                </div>
                <div>
                  <label
                    htmlFor="caregiver-email-greeting"
                    className="mb-1 block text-xs font-bold text-indigo-950"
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
                    className="min-h-[44px] w-full rounded-xl border border-indigo-200 bg-white px-3 py-2 text-base text-slate-900 focus:border-indigo-600 focus:outline-none sm:text-sm"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="caregiver-email-note"
                  className="mb-1 block text-xs font-bold text-indigo-950"
                >
                  Indicación especial (opcional — aparece destacada arriba):
                </label>
                <textarea
                  id="caregiver-email-note"
                  rows={2}
                  maxLength={350}
                  value={clinicianNote}
                  onChange={(e) => setClinicianNote(e.target.value)}
                  placeholder="Ej.: Controlar presión mañana y noche esta semana; si aparece mareo intenso o sangrado, acudir a control."
                  className="w-full rounded-xl border border-indigo-200 bg-white px-3 py-2 text-base text-slate-900 focus:border-indigo-600 focus:outline-none sm:text-sm"
                />
              </div>

              <label className="inline-flex min-h-[36px] cursor-pointer items-center gap-2 text-xs text-indigo-950">
                <input
                  type="checkbox"
                  checked={includeEmailLink}
                  onChange={(e) => setIncludeEmailLink(e.target.checked)}
                  className="h-4 w-4 rounded border-indigo-300 text-indigo-700"
                />
                <span>
                  Incluir enlace privado al Pastillero (<code>#case=</code>; confirmar autorización antes de enviar datos de salud)
                </span>
              </label>

              <details className="rounded-xl border border-indigo-200 bg-white p-3 text-xs">
                <summary className="cursor-pointer font-semibold text-indigo-950">
                  Ver vista previa del texto del correo
                </summary>
                <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-2.5 font-sans text-xs leading-relaxed text-slate-800">
                  {`Asunto: ${emailPayload.subject}\n\n${emailPayload.body}`}
                </pre>
              </details>

              {mailtoTruncatedNote && (
                <p className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-xs text-amber-950">
                  El correo era muy extenso para el límite móvil de Mail/Gmail, por lo que se envió un resumen compacto. Usa <strong>Copiar correo listo</strong> si deseas pegar la versión íntegra.
                </p>
              )}

              <div className="grid gap-2 sm:flex sm:flex-wrap sm:items-center">
                <button
                  type="button"
                  onClick={handleOpenMailto}
                  className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-indigo-700 px-3.5 py-2 text-xs font-bold text-white hover:bg-indigo-800"
                >
                  <Mail className="h-4 w-4" aria-hidden="true" />
                  Abrir app de correo (Mail / Outlook)
                </button>
                <button
                  type="button"
                  onClick={handleOpenGmail}
                  className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-xs font-bold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100/70"
                >
                  <Send className="h-4 w-4" aria-hidden="true" />
                  Borrador en Gmail
                </button>
                <button
                  type="button"
                  onClick={() => void handleCopyEmail()}
                  className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-xl bg-white px-3.5 py-2 text-xs font-bold text-slate-800 ring-1 ring-slate-300 hover:bg-slate-50"
                >
                  {copiedEmail ? (
                    <>
                      <Check className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                      Correo copiado
                    </>
                  ) : (
                    <>
                      <Copy className="h-4 w-4 text-slate-600" aria-hidden="true" />
                      {copyError ? "No se pudo copiar" : "Copiar correo listo"}
                    </>
                  )}
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
