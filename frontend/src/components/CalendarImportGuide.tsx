"use client";

import { useEffect, useState } from "react";
import {
  BookOpen,
  CalendarPlus,
  CheckCircle2,
  ExternalLink,
  HelpCircle,
  Laptop,
  Smartphone,
  X,
} from "lucide-react";
import { useLocale } from "@/lib/i18n/LocaleContext";

export type CalendarPlatform = "android" | "ios" | "windows" | "mac";

export function detectCalendarPlatform(): CalendarPlatform {
  if (typeof navigator === "undefined") return "android";
  const ua = navigator.userAgent || "";
  if (/Android/i.test(ua)) return "android";
  if (/iPhone|iPad|iPod/i.test(ua)) return "ios";
  if (/Macintosh|Mac OS X/i.test(ua)) return "mac";
  return "windows";
}

interface CalendarImportGuideProps {
  /** Whether the user just triggered a .ics download (shows celebratory confirmation header). */
  justDownloadedCount?: number | null;
  /** Optional callback to open the direct 1-tap Google Calendar links list (no file needed). */
  onOpenDirectGoogleCalendar?: () => void;
  /** Optional callback to close the guide drawer. */
  onClose?: () => void;
}

const GCAL_IMPORT_URL = "https://calendar.google.com/calendar/u/0/r/settings/export";

export function CalendarImportGuide({
  justDownloadedCount = null,
  onOpenDirectGoogleCalendar,
  onClose,
}: CalendarImportGuideProps) {
  const { locale } = useLocale();
  const [platform, setPlatform] = useState<CalendarPlatform>("android");

  useEffect(() => {
    setPlatform(detectCalendarPlatform());
  }, []);

  const t = (es: string, en: string, pt: string) =>
    locale === "en" ? en : locale === "pt" ? pt : es;

  const tabs: Array<{ id: CalendarPlatform; label: string; isMobile: boolean }> = [
    { id: "android", label: "Android", isMobile: true },
    { id: "ios", label: "iPhone / iPad", isMobile: true },
    { id: "windows", label: "Windows / PC", isMobile: false },
    { id: "mac", label: "Mac", isMobile: false },
  ];

  return (
    <div
      role="region"
      aria-label={t(
        "Tutorial paso a paso para agregar las alarmas al calendario",
        "Step-by-step tutorial to import alarms into your calendar",
        "Tutorial passo a passo para adicionar alarmes à sua agenda",
      )}
      className="space-y-3 rounded-xl border-2 border-teal-300 bg-white p-3.5 text-xs shadow-xs"
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-start gap-2">
          <span
            className={`mt-0.5 inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg ${
              justDownloadedCount && justDownloadedCount > 0
                ? "bg-emerald-100 text-emerald-800"
                : "bg-teal-100 text-teal-800"
            }`}
            aria-hidden="true"
          >
            {justDownloadedCount && justDownloadedCount > 0 ? (
              <CheckCircle2 className="h-4 w-4" />
            ) : (
              <BookOpen className="h-4 w-4" />
            )}
          </span>
          <div className="space-y-0.5">
            <div className="font-extrabold text-slate-900">
              {justDownloadedCount && justDownloadedCount > 0
                ? t(
                    `Archivo descargado (${justDownloadedCount} ${justDownloadedCount === 1 ? "alarma" : "alarmas"}): cómo cargarlo en tu calendario`,
                    `File downloaded (${justDownloadedCount} ${justDownloadedCount === 1 ? "alarm" : "alarms"}): how to load it into your calendar`,
                    `Arquivo baixado (${justDownloadedCount} ${justDownloadedCount === 1 ? "alarme" : "alarmes"}): como carregar na sua agenda`,
                  )
                : t(
                    "¿Cómo agregar el archivo .ics a tu celular o PC? (No necesitas instalar otra app)",
                    "How do I add the .ics file to my phone or PC? (No extra app required)",
                    "Como adicionar o arquivo .ics no celular ou PC? (Não precisa instalar outro app)",
                  )}
            </div>
            <p className="text-[11px] leading-relaxed text-slate-600">
              {t(
                "Un archivo .ics es el formato estándar que ya entiende el calendario de tu dispositivo (Apple Calendar, Google Calendar u Outlook). Algunos navegadores solo lo descargan sin abrirlo solos: sigue estos 3 pasos según tu equipo.",
                "An .ics file is the standard format built into your device's calendar (Apple Calendar, Google Calendar, or Outlook). Some browsers only save it to Downloads without opening it automatically—follow these 3 quick steps for your device.",
                "O arquivo .ics é o formato padrão já suportado pela agenda do seu aparelho (Apple Calendar, Google Agenda ou Outlook). Alguns navegadores apenas baixam o arquivo sem abrir sozinhos: siga estes 3 passos.",
              )}
            </p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label={t("Cerrar tutorial", "Close tutorial", "Fechar tutorial")}
            className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        )}
      </div>

      {/* Device Tabs */}
      <div className="flex flex-wrap gap-1.5" role="tablist" aria-label={t("Elige tu dispositivo", "Choose your device", "Escolha seu dispositivo")}>
        {tabs.map((tab) => {
          const active = platform === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setPlatform(tab.id)}
              className={`inline-flex min-h-[32px] items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                active
                  ? "bg-teal-800 text-white shadow-2xs"
                  : "border border-slate-200 bg-slate-50 text-slate-700 hover:border-teal-300 hover:bg-teal-50"
              }`}
            >
              {tab.isMobile ? (
                <Smartphone className="h-3 w-3" aria-hidden="true" />
              ) : (
                <Laptop className="h-3 w-3" aria-hidden="true" />
              )}
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Platform-Specific Clear 3-Step Instructions */}
      <div className="space-y-2.5 rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-[11px] leading-relaxed text-slate-800">
        {platform === "android" && (
          <>
            <div className="rounded-lg border border-teal-200 bg-teal-50/80 p-2.5 text-teal-950">
              <div className="font-extrabold">
                {t(
                  "Opción más rápida en Android (sin archivos):",
                  "Fastest option on Android (no files needed):",
                  "Opção mais rápida no Android (sem arquivos):",
                )}
              </div>
              <p className="mt-0.5">
                {t(
                  "Android Chrome suele guardar el .ics en Descargas sin abrirlo en Google Calendar. Para añadir cada medicamento con 1 toque sin descargar nada, usa el botón «Google Calendar directo»:",
                  "Android Chrome often saves .ics files to Downloads without opening Google Calendar. To add each medicine in 1 tap with no file download, use Direct Google Calendar:",
                  "O Chrome no Android costuma salvar o .ics em Downloads sem abrir o Google Agenda. Para adicionar cada remédio em 1 toque sem baixar nada, use o Google Agenda direto:",
                )}
              </p>
              {onOpenDirectGoogleCalendar && (
                <button
                  type="button"
                  onClick={onOpenDirectGoogleCalendar}
                  className="mt-2 inline-flex min-h-[34px] items-center gap-1.5 rounded-lg bg-teal-800 px-3 py-1 text-[11px] font-bold text-white hover:bg-teal-900"
                >
                  <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
                  {t("Abrir enlaces directos de Google Calendar", "Open direct Google Calendar links", "Abrir links diretos do Google Agenda")}
                </button>
              )}
            </div>
            <div className="space-y-1">
              <div className="font-bold text-slate-900">
                {t(
                  "Si ya descargaste el archivo .ics (importar todo de una sola vez):",
                  "If you already downloaded the .ics file (import everything at once):",
                  "Se você já baixou o arquivo .ics (importar tudo de uma vez):",
                )}
              </div>
              <ol className="list-decimal space-y-1 pl-4">
                <li>
                  {t(
                    "En Samsung / Xiaomi: abre la app «Mis Archivos» (o Descargas), toca el archivo pascal-alarmas-medicamentos.ics y elige tu app de Calendario → Guardar.",
                    "On Samsung / Xiaomi: open the 'My Files' (or Downloads) app, tap pascal-alarmas-medicamentos.ics, and choose your Calendar app → Save.",
                    "No Samsung / Xiaomi: abra o app «Meus Arquivos» (ou Downloads), toque em pascal-alarmas-medicamentos.ics e escolha sua Agenda → Salvar.",
                  )}
                </li>
                <li>
                  {t(
                    "En Google Calendar (cualquier Android): abre el botón «Importar en Google Calendar web» abajo, selecciona el archivo descargado y pulsa «Importar». Aparecerá al instante en la app de tu celular.",
                    "In Google Calendar (any Android): tap 'Import in Google Calendar Web' below, pick the downloaded file, and press 'Import'. It syncs automatically to your phone app.",
                    "No Google Agenda (qualquer Android): toque em «Importar no Google Agenda web» abaixo, selecione o arquivo baixado e clique em «Importar». Sincroniza na hora com seu celular.",
                  )}
                </li>
                <li>
                  {t(
                    "Verifica que las notificaciones de tu app de Calendario estén encendidas para que suene con la pantalla bloqueada.",
                    "Make sure notifications are enabled for your Calendar app so alarms ring while your screen is locked.",
                    "Verifique se as notificações do app de Agenda estão ativadas para tocar com a tela bloqueada.",
                  )}
                </li>
              </ol>
            </div>
          </>
        )}

        {platform === "ios" && (
          <ol className="list-decimal space-y-1.5 pl-4">
            <li>
              {t(
                "En Safari: pulsa «Exportar alarmas (.ics)» y luego «Descargar». Toca la flecha azul de descargas (↓) en la barra de direcciones y pulsa el archivo pascal-alarmas-medicamentos.ics.",
                "In Safari: tap 'Export alarms (.ics)' then 'Download'. Tap the blue download arrow (↓) in Safari's address bar and open pascal-alarmas-medicamentos.ics.",
                "No Safari: toque em «Exportar alarmes (.ics)» e em «Baixar». Toque na seta azul de downloads (↓) na barra do Safari e abra pascal-alarmas-medicamentos.ics.",
              )}
            </li>
            <li>
              {t(
                "Apple Calendar se abrirá mostrando todas tus tomas (con sus días y duración): toca «Añadir todo» arriba a la derecha.",
                "Apple Calendar will preview all your scheduled doses (with days and duration): tap 'Add All' at the top right.",
                "O Apple Calendar mostrará todas as suas doses (com dias e duração): toque em «Adicionar Tudo» no canto superior direito.",
              )}
            </li>
            <li>
              {t(
                "Si usas Chrome en iPhone: toca «Abrir en…» → «Calendario», o abre la app «Archivos» → «Descargas» y toca el archivo .ics.",
                "If using Chrome on iPhone: tap 'Open in…' → 'Calendar', or open the 'Files' app → 'Downloads' and tap the .ics file.",
                "Se usar Chrome no iPhone: toque em «Abrir em…» → «Calendário», ou abra o app «Arquivos» → «Downloads» e toque no .ics.",
              )}
            </li>
          </ol>
        )}

        {platform === "windows" && (
          <ol className="list-decimal space-y-1.5 pl-4">
            <li>
              {t(
                "Si usas Google Calendar (recomendado — se sincroniza directo a tu celular): pulsa el botón «Importar en Google Calendar web» abajo, elige el archivo pascal-alarmas-medicamentos.ics de tu carpeta Descargas y pulsa «Importar».",
                "If you use Google Calendar (recommended—syncs directly to your phone): click 'Import in Google Calendar Web' below, pick pascal-alarmas-medicamentos.ics from Downloads, and click 'Import'.",
                "Se você usa o Google Agenda (recomendado — sincroniza com seu celular): clique em «Importar no Google Agenda web» abaixo, escolha pascal-alarmas-medicamentos.ics em Downloads e clique em «Importar».",
              )}
            </li>
            <li>
              {t(
                "Si usas Outlook o Calendario de Windows: presiona Ctrl + J en tu navegador (o abre la carpeta Descargas) y haz doble clic en pascal-alarmas-medicamentos.ics → pulsa «Guardar / Importar».",
                "If you use Outlook or Windows Calendar: press Ctrl + J in your browser (or open Downloads) and double-click pascal-alarmas-medicamentos.ics → click 'Save / Import'.",
                "Se você usa Outlook ou Calendário do Windows: pressione Ctrl + J no navegador (ou abra Downloads) e dê duplo clique em pascal-alarmas-medicamentos.ics → «Salvar / Importar».",
              )}
            </li>
            <li>
              {t(
                "¡Listo! No necesitas instalar ninguna aplicación adicional: tus alarmas quedarán programadas por los días y la duración exacta que elegiste.",
                "Done! No extra software needed—your alarms are saved for the exact weekdays and duration you selected.",
                "Pronto! Não precisa instalar nenhum aplicativo extra: seus alarmes ficam salvos nos dias e duração exatos escolhidos.",
              )}
            </li>
          </ol>
        )}

        {platform === "mac" && (
          <ol className="list-decimal space-y-1.5 pl-4">
            <li>
              {t(
                "Abre la carpeta «Descargas» (o haz clic en el archivo descargado en la esquina superior derecha del navegador).",
                "Open your 'Downloads' folder (or click the downloaded file at the top right of your browser).",
                "Abra a pasta «Downloads» (ou clique no arquivo baixado no canto superior direito do navegador).",
              )}
            </li>
            <li>
              {t(
                "Haz doble clic en pascal-alarmas-medicamentos.ics: se abrirá automáticamente la app «Calendario» de Apple.",
                "Double-click pascal-alarmas-medicamentos.ics: Apple's built-in 'Calendar' app opens automatically.",
                "Dê duplo clique em pascal-alarmas-medicamentos.ics: o app «Calendário» da Apple abrirá automaticamente.",
              )}
            </li>
            <li>
              {t(
                "Elige tu calendario (si usas iCloud, las alarmas aparecerán también en tu iPhone y Apple Watch) y pulsa «Aceptar».",
                "Choose your calendar (if synced via iCloud, alarms also appear on your iPhone and Apple Watch) and click 'OK'.",
                "Escolha sua agenda (com iCloud, os alarmes também aparecem no iPhone e Apple Watch) e clique em «OK».",
              )}
            </li>
          </ol>
        )}
      </div>

      {/* Direct Universal Action Row */}
      <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
        <a
          href={GCAL_IMPORT_URL}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border border-teal-300 bg-teal-50 px-3 py-1 text-[11px] font-bold text-teal-950 transition hover:bg-teal-100"
        >
          <ExternalLink className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
          {t(
            "Abrir «Importar .ics» en Google Calendar web",
            "Open 'Import .ics' in Google Calendar Web",
            "Abrir «Importar .ics» no Google Agenda web",
          )}
        </a>
        <span className="inline-flex items-center gap-1 text-[10px] text-slate-500">
          <HelpCircle className="h-3 w-3 text-teal-700" aria-hidden="true" />
          {t(
            "En la futura app nativa iOS/Android de Pascal, las alarmas sonarán directo sin calendario externo.",
            "In Pascal's upcoming native iOS/Android app, alarms will ring directly with no external calendar.",
            "No futuro app nativo iOS/Android do Pascal, os alarmes tocarão direto sem agenda externa.",
          )}
        </span>
      </div>
    </div>
  );
}
