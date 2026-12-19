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

/** True when on iPhone/iPad inside Chrome, Firefox, Edge, Opera, or in-app WebView (where iOS blocks .ics -> Apple Calendar). */
export function detectIosNonSafariBrowser(): boolean {
  if (typeof navigator === "undefined") return false;
  const ua = navigator.userAgent || "";
  if (!/iPhone|iPad|iPod/i.test(ua)) return false;
  return /CriOS|FxiOS|EdgiOS|OPiOS|FBAN|FBAV|Instagram|WhatsApp|Line\/|GSA\//i.test(ua) || !/Safari/i.test(ua);
}

interface CalendarImportGuideProps {
  /** Whether the user just triggered a .ics download (shows celebratory confirmation header). */
  justDownloadedCount?: number | null;
  /** Optional callback to open the direct 1-tap Google Calendar links list (no file needed). */
  onOpenDirectGoogleCalendar?: () => void;
  /** Optional callback to open the direct 1-tap Outlook Calendar links list (no file needed). */
  onOpenDirectOutlookCalendar?: () => void;
  /** Optional callback to copy a clean plain-text alarm list for Apple Reminders / Clock. */
  onCopyChecklist?: () => void;
  /** Optional feedback state after copying checklist. */
  copiedChecklist?: boolean;
  /** Optional callback to close the guide drawer. */
  onClose?: () => void;
}

const GCAL_IMPORT_URL = "https://calendar.google.com/calendar/u/0/r/settings/export";

export function CalendarImportGuide({
  justDownloadedCount = null,
  onOpenDirectGoogleCalendar,
  onOpenDirectOutlookCalendar,
  onCopyChecklist,
  copiedChecklist = false,
  onClose,
}: CalendarImportGuideProps) {
  const { locale } = useLocale();
  const [platform, setPlatform] = useState<CalendarPlatform>("android");
  const [iosNonSafari, setIosNonSafari] = useState(false);

  useEffect(() => {
    setPlatform(detectCalendarPlatform());
    setIosNonSafari(detectIosNonSafariBrowser());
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
          <div className="space-y-2.5">
            <div className="rounded-lg border border-amber-300 bg-amber-50/90 p-2.5 text-amber-950">
              <div className="font-extrabold">
                {iosNonSafari
                  ? t(
                      "Detectamos que abriste Pascal en Chrome/app dentro de tu iPhone (por eso iOS no abre el .ics)",
                      "You opened Pascal in Chrome or an in-app browser on iPhone (iOS blocks .ics handoff outside Safari)",
                      "Detectamos que você abriu o Pascal no Chrome/app no iPhone (o iOS bloqueia .ics fora do Safari)",
                    )
                  : t(
                      "¿Tu iPhone dice que «no hay una app» para abrir el .ics? Aquí tienes 3 soluciones sin trabas:",
                      "Does your iPhone say there is 'no app' to open the .ics file? Here are 3 reliable fixes:",
                      "Seu iPhone diz que «não há app» para abrir o .ics? Aqui estão 3 soluções diretas:",
                    )}
              </div>
              <p className="mt-1">
                {t(
                  "Apple solo permite abrir archivos .ics desde Safari y únicamente si tienes instalada la app oficial «Calendario» de Apple. Si usas Chrome/WhatsApp en iPhone o desinstalaste Calendario de Apple, usa cualquiera de estas opciones sin descargar archivos:",
                  "Apple only routes .ics files to Apple Calendar from Safari—and only if Apple's built-in Calendar app is still installed. If you use Chrome/in-app browser on iPhone or uninstalled Apple Calendar, use any of these zero-file options:",
                  "A Apple só abre arquivos .ics direto no Calendário a partir do Safari e se o app nativo «Calendário» estiver instalado. Se usa Chrome ou removeu o Calendário da Apple, use uma destas opções sem arquivo:",
                )}
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {onOpenDirectGoogleCalendar && (
                  <button
                    type="button"
                    onClick={onOpenDirectGoogleCalendar}
                    className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white hover:bg-teal-900"
                  >
                    <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
                    {t("Google Calendar directo (sin archivo)", "Direct Google Calendar (no file)", "Google Agenda direto (sem arquivo)")}
                  </button>
                )}
                {onOpenDirectOutlookCalendar && (
                  <button
                    type="button"
                    onClick={onOpenDirectOutlookCalendar}
                    className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-teal-300 bg-white px-2.5 py-1 text-[11px] font-bold text-teal-950 hover:bg-teal-50"
                  >
                    <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    {t("Outlook Calendar (sin archivo)", "Outlook Calendar (no file)", "Outlook Agenda (sem arquivo)")}
                  </button>
                )}
                {onCopyChecklist && (
                  <button
                    type="button"
                    onClick={onCopyChecklist}
                    className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-amber-400 bg-white px-2.5 py-1 text-[11px] font-bold text-amber-950 hover:bg-amber-100"
                  >
                    {copiedChecklist
                      ? t("✓ Lista copiada", "✓ List copied", "✓ Lista copiada")
                      : t("Copiar para Recordatorios / Reloj", "Copy for Reminders / Clock", "Copiar para Lembretes / Relógio")}
                  </button>
                )}
              </div>
            </div>

            <div className="space-y-1">
              <div className="font-bold text-slate-900">
                {t(
                  "Si prefieres cargarlo en Apple Calendar (requiere Safari + app Calendario instalada):",
                  "If you prefer Apple Calendar (requires Safari + Apple Calendar app installed):",
                  "Se preferir carregar no Apple Calendar (requer Safari + app Calendário instalado):",
                )}
              </div>
              <ol className="list-decimal space-y-1 pl-4">
                <li>
                  {t(
                    "Abre Pascal en Safari (no en Chrome/Instagram/WhatsApp) y verifica que la app oficial «Calendario» de Apple esté instalada en tu iPhone.",
                    "Open Pascal in Safari (not Chrome/in-app browser) and verify Apple's official 'Calendar' app is installed.",
                    "Abra o Pascal no Safari (não no Chrome/app interno) e verifique se o app «Calendário» da Apple está instalado.",
                  )}
                </li>
                <li>
                  {t(
                    "Toca «Exportar alarmas (.ics)» → «Descargar» → toca la flecha azul (↓) en la barra de Safari → toca el archivo → «Añadir todo».",
                    "Tap 'Export alarms (.ics)' → 'Download' → tap the blue download arrow (↓) in Safari → open the file → 'Add All'.",
                    "Toque em «Exportar alarmes (.ics)» → «Baixar» → seta azul (↓) no Safari → toque no arquivo → «Adicionar Tudo».",
                  )}
                </li>
                <li>
                  {t(
                    "Truco infalible si el archivo quedó en «Archivos» y no abre: compártelo por correo a ti mismo en la app «Mail» de iPhone y toca el adjunto .ics ahí (Mail siempre abre la ventana «Añadir todo» de Apple Calendar).",
                    "Foolproof trick if the file in 'Files' won't open: email the .ics to yourself in Apple's Mail app and tap the attachment (Apple Mail always opens the native 'Add All' Calendar sheet).",
                    "Truque infalível se o arquivo em «Arquivos» não abrir: envie o .ics para seu próprio e-mail no app «Mail» do iPhone e toque no anexo (o Mail sempre abre «Adicionar Tudo» no Calendário).",
                  )}
                </li>
              </ol>
            </div>
          </div>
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
