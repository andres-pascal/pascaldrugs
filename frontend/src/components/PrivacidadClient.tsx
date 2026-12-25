"use client";

import Link from "next/link";
import { ArrowLeft, EyeOff, KeyRound, Lock, Mail, ServerOff, ShieldCheck } from "lucide-react";
import { APP_VERSION, IS_NATIVE_SHELL } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { SupportedLocale } from "@/lib/i18n/types";

const PRIVACY_COPY: Record<
  SupportedLocale,
  {
    back: string;
    badge: string;
    h1: string;
    intro: string;
    cards: { title: string; body: string }[];
    cookiesTitle: string;
    cookiesBullets: { bold: string; text: string; webOnly?: boolean }[];
    footerLeft: string;
    noticeLink: string;
  }
> = {
  es: {
    back: "Volver a Concomitant Pascal",
    badge: "Privacidad desde el Diseño · RGPD Art. 9 · Ley 21.719 (Chile) · LGPD (Brasil) · 0 % PHI",
    h1: "Política de Privacidad y Protección de Datos de Salud",
    intro:
      "En Concomitant Pascal los datos de salud nunca se monetizan ni se almacenan en servidores de terceros. La arquitectura opera sin cuentas, sin rastreadores y con procesamiento estrictamente efímero.",
    cards: [
      {
        title: "Cero cuentas y cero PHI en servidor",
        body: "No pedimos nombre, correo, RUT/DNI/CPF, teléfono ni registro de usuario. El servidor evalúa la lista anónima de medicamentos en milisegundos en RAM y jamás guarda consultas ni perfiles clínicos en disco ni en logs.",
      },
      {
        title: "Fotos de cajas, OCR y texto libre: 100 % efímero",
        body: "El lector óptico (ZXing-WASM) y el OCR de fotos de cajas/recetas se ejecutan 100 % dentro de tu teléfono o navegador: ninguna imagen sale jamás de tu dispositivo. El texto libre de molestias o coincidencias de receta se procesa en memoria volátil y se descarta al instante.",
      },
      {
        title: "Enlace / QR #case= y respaldo cifrado AES-256-GCM",
        body: "Al compartir un plan por enlace o QR, el esquema viaja únicamente en el fragmento local (#case=...), que por estándar HTTP nunca se envía al servidor. Tanto los enlaces compartidos como los respaldos locales de tus botiquines admiten cifrado AES-256-GCM por PIN.",
      },
      {
        title: "Botiquín local resistente (IndexedDB + localStorage)",
        body: "Tus botiquines familiares, historial diario de tomas y preferencia de país/idioma viven exclusivamente en tu dispositivo (IndexedDB y localStorage) y puedes exportarlos cifrados o borrarlos en 1 clic. La detección inicial de país usa solo zona horaria/idioma local (sin GPS ni IP).",
      },
    ],
    cookiesTitle: "Cookies, analítica y servicios externos",
    cookiesBullets: [
      {
        bold: "Sin cookies publicitarias ni rastreadores:",
        text: "Concomitant Pascal no utiliza Google Analytics, Meta Pixel, SDKs publicitarios ni redes de anuncios (0 % Data Used to Track You).",
      },
      {
        bold: "Operación offline-first en producción:",
        text: "las consultas de interacciones se resuelven directamente contra el Cubo Comercial Limpio sin reenviar listas de medicamentos a APIs externas de terceros.",
      },
      {
        bold: "Licencias Pascal Pro Clínico (Zero-PHI Ed25519):",
        text: "la verificación utiliza firma criptográfica sin estado sin vincular la licencia a consultas de pacientes. El membrete y logotipo profesional viven únicamente en tu dispositivo.",
        webOnly: true,
      },
      {
        bold: "Enlaces voluntarios a organismos públicos:",
        text: "si abres voluntariamente un prospecto oficial (AEMPS CIMA, OpenFDA, EMA) o un portal nacional de farmacovigilancia, regirá la política de privacidad de ese organismo.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · 0 % PHI en servidor`,
    noticeLink: "Ver Aviso Clínico y Fuentes →",
  },
  en: {
    back: "Back to Concomitant Pascal",
    badge: "Privacy by Design · GDPR Art. 9 · HIPAA-Friendly Architecture · LGPD · Zero-PHI",
    h1: "Privacy Policy & Zero-PHI Health Data Protection",
    intro:
      "At Concomitant Pascal, health information is never sold, tracked, or stored in user databases. Our architecture runs with zero accounts, zero ad trackers, and strictly ephemeral processing.",
    cards: [
      {
        title: "Zero Accounts & Zero Server-Side PHI",
        body: "We never ask for names, emails, national IDs, phone numbers, or logins. Anonymous medication lists are evaluated in volatile RAM in milliseconds and are never persisted to server disks or application logs.",
      },
      {
        title: "Box/Prescription Photos, OCR & Symptom Text: On-Device & Ephemeral",
        body: "Barcode/DataMatrix scanning (ZXing-WASM) and box/prescription photo OCR run 100% locally on your device: zero images ever leave your phone. Optional symptom text or OCR line matching is processed ephemerally in RAM and discarded immediately.",
      },
      {
        title: "Stateless #case= QR Links & AES-256-GCM PIN Encryption",
        body: "Shared plans travel exclusively inside the client-side URL fragment (#case=...), which browsers never transmit to web servers. Both shared QR/links and local multi-profile backups support optional AES-256-GCM PIN encryption.",
      },
      {
        title: "Resilient On-Device Storage (IndexedDB + localStorage)",
        body: "Saved family profiles, daily dose checkmarks, and country/language settings remain exclusively on your device and can be exported encrypted or erased in 1 tap. Initial country selection uses only browser locale/timezone (zero GPS or IP tracking).",
      },
    ],
    cookiesTitle: "Cookies, Analytics & External Services",
    cookiesBullets: [
      {
        bold: "Zero advertising cookies or tracking pixels:",
        text: "Concomitant Pascal contains no Google Analytics, Meta Pixel, ad SDKs, or cross-app trackers (0% Data Used to Track You).",
      },
      {
        bold: "Offline-first curated backend:",
        text: "clinical interaction queries resolve against our self-hosted Clean-Room Knowledge Cube without forwarding medication lists to third-party APIs at runtime.",
      },
      {
        bold: "Pascal Pro Clinical Licensing (Zero-PHI Ed25519):",
        text: "stateless cryptographic signature verification never links a license to any patient case. Clinic logos and headers stay strictly on your local device.",
        webOnly: true,
      },
      {
        bold: "Optional links to official public regulators:",
        text: "if you voluntarily open an official regulator leaflet (FDA, EMA, AEMPS CIMA) or national pharmacovigilance portal, that public agency's privacy policy applies.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · Zero-PHI`,
    noticeLink: "View Clinical Notice & Sources →",
  },
  pt: {
    back: "Voltar ao Concomitant Pascal",
    badge: "Privacidade desde o Design · LGPD (Brasil) · RGPD Art. 9 · 0% PHI",
    h1: "Política de Privacidade e Proteção de Dados de Saúde",
    intro:
      "No Concomitant Pascal, dados de saúde nunca são vendidos, rastreados nem armazenados em bancos de usuários. Nossa arquitetura opera sem contas, sem anúncios e com processamento estritamente efêmero.",
    cards: [
      {
        title: "Zero contas e zero PHI no servidor",
        body: "Não pedimos nome, e-mail, CPF/RG, telefone nem cadastro. A lista anônima de medicamentos é avaliada em milissegundos na memória RAM e nunca é gravada em disco nem em logs do servidor.",
      },
      {
        title: "Fotos de caixas, OCR e texto livre: 100% local e efêmero",
        body: "O leitor óptico (ZXing-WASM) e o OCR de fotos de caixas/receitas rodam 100% no seu aparelho: nenhuma imagem sai do celular. O texto livre de sintomas ou leitura OCR é processado de forma efêmera em memória e descartado na hora.",
      },
      {
        title: "Link / QR #case= e backup criptografado AES-256-GCM",
        body: "Ao compartilhar um plano por link ou QR, o esquema viaja apenas no fragmento local do navegador (#case=...), nunca enviado ao servidor. Links compartilhados e backups dos perfis familiares aceitam criptografia AES-256-GCM por PIN.",
      },
      {
        title: "Perfis locais resistentes (IndexedDB + localStorage)",
        body: "Seus perfis familiares, registros diários de doses e preferências ficam apenas no seu aparelho (IndexedDB e localStorage) e podem ser exportados com PIN ou apagados em 1 toque. O país inicial usa apenas fuso horário/idioma local (sem GPS ou IP).",
      },
    ],
    cookiesTitle: "Cookies, analytics e serviços externos",
    cookiesBullets: [
      {
        bold: "Sem cookies publicitários nem rastreadores:",
        text: "O Concomitant Pascal não utiliza Google Analytics, Meta Pixel, SDKs de anúncios nem redes de publicidade (0% Data Used to Track You).",
      },
      {
        bold: "Operação offline-first em produção:",
        text: "as consultas de interações são resolvidas diretamente no Cubo Comercial Limpo sem reenviar listas de medicamentos para APIs externas.",
      },
      {
        bold: "Licenças Pascal Pro Clínico (Zero-PHI Ed25519):",
        text: "a verificação usa assinatura criptográfica sem estado, sem vincular sua chave a consultas de pacientes. Logotipo e cabeçalho ficam exclusivamente no seu dispositivo.",
        webOnly: true,
      },
      {
        bold: "Links voluntários para órgãos públicos:",
        text: "se você abrir voluntariamente uma bula oficial (ANVISA, AEMPS CIMA, FDA, EMA) ou portal de farmacovigilância, aplica-se a política de privacidade do órgão público.",
      },
    ],
    footerLeft: `Concomitant Pascal · v${APP_VERSION} · ES / EN / PT · 0% PHI no servidor`,
    noticeLink: "Ver Aviso Clínico e Fontes →",
  },
};

const CARD_ICONS = [ServerOff, EyeOff, KeyRound, ShieldCheck] as const;

export function PrivacidadClient() {
  const { locale, setLocale } = useLocale();
  const c = PRIVACY_COPY[locale] || PRIVACY_COPY.es;

  return (
    <main className="mx-auto max-w-4xl px-4 py-10 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-2">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-teal-800 shadow-xs transition hover:border-teal-300 hover:bg-teal-50"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          {c.back}
        </Link>
        <div className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-white p-1 text-[11px] font-bold">
          {(["es", "en", "pt"] as SupportedLocale[]).map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => setLocale(code)}
              className={`rounded-full px-2.5 py-1 uppercase transition ${
                locale === code ? "bg-teal-800 text-white" : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {code}
            </button>
          ))}
        </div>
      </div>

      <article className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs sm:p-8">
        <header className="space-y-2 border-b border-slate-100 pb-5">
          <div className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-800">
            <Lock className="h-3.5 w-3.5" aria-hidden="true" />
            {c.badge}
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">{c.h1}</h1>
          <p className="text-sm leading-relaxed text-slate-600">{c.intro}</p>
        </header>

        <section className="grid gap-4 sm:grid-cols-2">
          {c.cards.map((card, idx) => {
            const Icon = CARD_ICONS[idx] || ShieldCheck;
            return (
              <div key={card.title} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm">
                <h2 className="flex items-center gap-2 font-bold text-slate-900">
                  <Icon className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                  {card.title}
                </h2>
                <p className="mt-1.5 leading-relaxed text-slate-700">{card.body}</p>
              </div>
            );
          })}
        </section>

        <section className="space-y-2 text-sm leading-relaxed text-slate-700">
          <h2 className="text-base font-bold text-slate-900">{c.cookiesTitle}</h2>
          <ul className="list-disc space-y-1.5 pl-5">
            {c.cookiesBullets
              .filter((b) => !IS_NATIVE_SHELL || !b.webOnly)
              .map((b) => (
                <li key={b.bold}>
                  <strong>{b.bold}</strong> {b.text}
                </li>
              ))}
          </ul>
        </section>

        {!IS_NATIVE_SHELL && (
          <section className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4 text-xs leading-relaxed text-indigo-950">
            <div className="font-bold text-indigo-950">
              Canal de privacidad, derechos ARCO/RGPD y soporte técnico
            </div>
            <p className="mt-1">
              Aunque la aplicación opera con <strong>0 % PHI</strong> en servidor, cualquier solicitud administrativa o institucional se atiende directamente en:
            </p>
            <div className="mt-2.5 flex flex-wrap items-center gap-2.5">
              <a
                href="mailto:soporte@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-900 px-3 py-1.5 font-bold text-white hover:bg-indigo-950"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                soporte@drugsconcomitant.com
              </a>
              <a
                href="mailto:contacto@drugsconcomitant.com"
                className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-300 bg-white px-3 py-1.5 font-bold text-indigo-900 hover:bg-indigo-50"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                contacto@drugsconcomitant.com
              </a>
            </div>
          </section>
        )}

        <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4 text-xs text-slate-500">
          <span>© 2025–2026 {c.footerLeft} · v{APP_VERSION}</span>
          <div className="flex flex-wrap items-center gap-3">
            <Link href="/rapido" className="font-semibold text-teal-800 underline hover:text-teal-950">
              ⚡ Radar Rápido →
            </Link>
            <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline hover:text-teal-950">
              {c.noticeLink}
            </Link>
            <Link href="/terminos" className="font-semibold text-teal-800 underline hover:text-teal-950">
              Términos →
            </Link>
          </div>
        </footer>
      </article>
    </main>
  );
}
