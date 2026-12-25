"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { Award, BookOpenCheck, Building2, CheckCircle2, ExternalLink, FileCheck2, HeartHandshake, Layers, Lock, Mail, MessageSquareHeart, Network, PlusCircle, Scale, ShieldAlert, Syringe, Zap } from "lucide-react";
import { submitPilotFeedback, suggestMissingDrug } from "@/lib/api";
import { APP_VERSION, CATALOG_METRICS, IS_NATIVE_SHELL } from "@/lib/brand";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type { ViewMode } from "@/lib/types";

type FeedbackCategory =
  | "very_clear"
  | "missing_brand"
  | "interaction_helpful"
  | "schedule_helpful"
  | "confusing_ui"
  | "other";

const PILOT_FEEDBACK_CATEGORIES: { id: FeedbackCategory; label: string }[] = [
  { id: "very_clear", label: "Muy claro y tranquilizador" },
  { id: "interaction_helpful", label: "Me ayudó a revisar un cruce" },
  { id: "schedule_helpful", label: "Horario imprimible útil" },
  { id: "missing_brand", label: "Faltó una marca de mi país" },
  { id: "confusing_ui", label: "Algo me resultó confuso" },
  { id: "other", label: "Otro aspecto" },
];

interface FooterProps {
  countryIso2?: string;
  viewMode?: ViewMode;
}

export function Footer({ countryIso2 = "ES", viewMode = "patient" }: FooterProps = {}) {
  const { t } = useLocale();
  const [showSuggest, setShowSuggest] = useState(false);
  const [term, setTerm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [showPilotBox, setShowPilotBox] = useState(false);
  const [pilotRating, setPilotRating] = useState<number>(5);
  const [pilotCategory, setPilotCategory] = useState<FeedbackCategory>("very_clear");
  const [pilotSending, setPilotSending] = useState(false);
  const [pilotAck, setPilotAck] = useState<string | null>(null);

  async function handleSuggestSubmit(e: FormEvent) {
    e.preventDefault();
    const cleaned = term.trim();
    if (cleaned.length < 2 || submitting) return;
    setSubmitting(true);
    setFeedback(null);
    try {
      const res = await suggestMissingDrug(cleaned);
      setFeedback(res.message_es);
      setTerm("");
    } catch (err) {
      setFeedback(err instanceof Error ? err.message : "No se pudo enviar la sugerencia en este momento.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handlePilotFeedbackSubmit() {
    if (pilotSending) return;
    setPilotSending(true);
    setPilotAck(null);
    const mappedRole =
      viewMode === "professional" ? "clinician" : viewMode === "caregiver" ? "caregiver" : "patient";
    try {
      const res = await submitPilotFeedback({
        role: mappedRole,
        country_iso2: countryIso2.toUpperCase(),
        helpfulness: pilotRating,
        category: pilotCategory,
      });
      setPilotAck(res.message_es);
    } catch (err) {
      setPilotAck(err instanceof Error ? err.message : "No se pudo enviar tu valoración en este momento.");
    } finally {
      setPilotSending(false);
    }
  }

  return (
    <footer className="mt-14 border-t border-slate-200 bg-white px-4 py-8 text-xs text-slate-600 sm:px-6 print:hidden">
      <div className="mx-auto max-w-6xl space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2 font-semibold text-slate-800">
            <HeartHandshake className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>{t.footer.summaryLine}</span>
          </div>
          <nav aria-label="Enlaces legales, guías y transparencia" className="flex flex-wrap items-center gap-3">
            <Link
              href="/rapido"
              className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 font-extrabold text-teal-900 ring-1 ring-teal-300 transition hover:bg-teal-100"
            >
              <Zap className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              Radar Rápido (10 s)
            </Link>
            {!IS_NATIVE_SHELL && (
              <Link
                href="/profesionales"
                className="inline-flex items-center gap-1 font-bold text-indigo-800 underline hover:text-indigo-950"
              >
                <Award className="h-3.5 w-3.5" aria-hidden="true" />
                {t.footer.proLink}
              </Link>
            )}
            <Link
              href="/guias"
              className="inline-flex items-center gap-1 font-bold text-indigo-800 underline hover:text-indigo-950"
            >
              <BookOpenCheck className="h-3.5 w-3.5" aria-hidden="true" />
              {t.footer.guidelinesLink}
            </Link>
            <Link
              href="/en/guidelines"
              className="inline-flex items-center gap-1 font-semibold text-slate-600 underline hover:text-slate-900"
            >
              EN Guidelines
            </Link>
            <Link
              href="/pt/diretrizes"
              className="inline-flex items-center gap-1 font-semibold text-slate-600 underline hover:text-slate-900"
            >
              PT Diretrizes
            </Link>
            <Link
              href="/grafo"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <Network className="h-3.5 w-3.5" aria-hidden="true" />
              Atlas del Grafo
            </Link>
            <Link
              href="/vacunas"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <Syringe className="h-3.5 w-3.5" aria-hidden="true" />
              Vacunas
            </Link>
            <Link
              href="/interacciones"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              {t.footer.interactionsLink}
            </Link>
            <Link
              href="/combinaciones"
              className="inline-flex items-center gap-1 font-semibold text-indigo-800 underline hover:text-indigo-950"
            >
              <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              {t.footer.combosLink}
            </Link>
            <Link
              href="/aviso-clinico"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <FileCheck2 className="h-3.5 w-3.5" aria-hidden="true" />
              {t.footer.noticeLink}
            </Link>
            <Link
              href="/privacidad"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <Lock className="h-3.5 w-3.5" aria-hidden="true" />
              {t.footer.privacyLink}
            </Link>
            <Link
              href="/terminos"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <Scale className="h-3.5 w-3.5" aria-hidden="true" />
              Términos
            </Link>
            <button
              type="button"
              onClick={() => {
                setShowSuggest((prev) => !prev);
                setShowPilotBox(false);
                setFeedback(null);
              }}
              className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-900"
            >
              <PlusCircle className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              {t.footer.suggestBtn}
            </button>
            <button
              type="button"
              onClick={() => {
                setShowPilotBox((prev) => !prev);
                setShowSuggest(false);
                setPilotAck(null);
              }}
              className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 font-semibold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-900"
            >
              <MessageSquareHeart className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
              {t.footer.pilotBtn}
            </button>
          </nav>
        </div>

        {showPilotBox && (
          <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3.5 space-y-2.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-slate-900">
                ¿Qué tan útil te resultó Pascal hoy? (100 % anónimo · sin texto libre ni datos personales)
              </span>
              <div className="inline-flex items-center gap-1" role="group" aria-label="Valoración de 1 a 5">
                {[1, 2, 3, 4, 5].map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setPilotRating(n)}
                    className={`rounded-lg px-2.5 py-1 text-xs font-bold transition ${
                      pilotRating === n
                        ? "bg-teal-700 text-white shadow-sm"
                        : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    {n} ★
                  </button>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {PILOT_FEEDBACK_CATEGORIES.map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => setPilotCategory(cat.id)}
                  className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                    pilotCategory === cat.id
                      ? "bg-slate-900 text-white"
                      : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={pilotSending}
                onClick={() => void handlePilotFeedbackSubmit()}
                className="rounded-lg bg-teal-700 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-teal-800 disabled:opacity-50"
              >
                {pilotSending ? "Enviando..." : "Enviar valoración anónima"}
              </button>
              {pilotAck && (
                <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-teal-900">
                  <CheckCircle2 className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {pilotAck}
                </span>
              )}
            </div>
          </div>
        )}

        {showSuggest && (
          <div className="rounded-xl border border-teal-200 bg-teal-50/50 p-3.5">
            <form onSubmit={handleSuggestSubmit} className="flex flex-wrap items-center gap-2">
              <label htmlFor="suggest-missing-drug" className="sr-only">
                Nombre del medicamento o marca comercial local
              </label>
              <input
                id="suggest-missing-drug"
                type="text"
                maxLength={60}
                value={term}
                onChange={(e) => setTerm(e.target.value)}
                placeholder="Ej: nombre de marca o principio activo (sin datos personales)..."
                className="min-w-[230px] flex-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:outline-none"
              />
              <button
                type="submit"
                disabled={submitting || term.trim().length < 2}
                className="rounded-lg bg-teal-700 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-teal-800 disabled:opacity-50"
              >
                {submitting ? "Enviando..." : "Enviar sugerencia anónima"}
              </button>
            </form>
            <p className="mt-1.5 text-[11px] text-slate-600">
              100 % anónimo: solo se contabiliza el nombre del medicamento para incluirlo en la próxima curación
              quincenal/mensual del Cubo (nunca escribas nombres de personas, correos ni teléfonos).
            </p>
            {feedback && (
              <p className="mt-2 inline-flex items-center gap-1.5 text-[11px] font-semibold text-teal-900">
                <CheckCircle2 className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                {feedback}
              </p>
            )}
          </div>
        )}

        {!IS_NATIVE_SHELL && (
          <div className="rounded-2xl border border-indigo-200 bg-gradient-to-r from-indigo-50/90 via-white to-teal-50/80 p-4 text-xs text-slate-800 shadow-2xs">
            <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
              <div className="space-y-1.5">
                <div className="inline-flex items-center gap-1.5 font-extrabold text-indigo-950">
                  <Building2 className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  <span>Contacto Institucional, Soporte Técnico y Entorno Hospitalario · Official Contact</span>
                </div>
                <p className="leading-relaxed text-slate-700">
                  <strong>ES:</strong> El entorno hospitalario cubre hasta <strong>40 medicamentos</strong> con abordaje{" "}
                  <strong>nutricional, hepático, metabólico y renal</strong>.{" "}
                  <em>
                    Es posible adecuar protocolos institucionales, incluyendo Pascal Pro o petitorios basados en stock local.
                  </em>
                </p>
                <p className="leading-relaxed text-slate-600">
                  <strong>EN:</strong> The hospital environment covers up to <strong>40 medications</strong> with a{" "}
                  <strong>nutritional, hepatic, metabolic, and renal</strong> clinical workflow.{" "}
                  <em>
                    Institutional protocols—including Pascal Pro or stock-based formularies—can be tailored to your center.
                  </em>
                </p>
              </div>
              <div className="flex shrink-0 flex-col gap-2 sm:flex-row md:flex-col">
                <a
                  href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                    "Soporte / Entorno Hospitalario — Concomitant Pascal",
                  )}`}
                  className="inline-flex min-h-[38px] items-center justify-center gap-1.5 rounded-xl bg-indigo-900 px-4 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-indigo-950"
                >
                  <Mail className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  soporte@drugsconcomitant.com
                </a>
                <a
                  href={`mailto:contacto@drugsconcomitant.com?subject=${encodeURIComponent(
                    "Contacto Institucional / Alianzas — Concomitant Pascal",
                  )}`}
                  className="inline-flex min-h-[36px] items-center justify-center gap-1.5 rounded-xl border border-indigo-300 bg-white px-4 py-1.5 text-xs font-bold text-indigo-900 transition hover:bg-indigo-50"
                >
                  <Mail className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  contacto@drugsconcomitant.com
                </a>
              </div>
            </div>
          </div>
        )}

        <div className="grid gap-3 border-t border-slate-100 pt-4 md:grid-cols-2">
          <div className="space-y-1.5">
            <h2 className="font-bold text-slate-800">Fuentes científicas abiertas y licencias</h2>
            <ul className="space-y-1 leading-relaxed">
              <li>
                <strong>CPIC Guidelines &amp; API (Frecuencias Biogeográficas):</strong>{" "}
                <a
                  href="https://cpicpgx.org"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-0.5 text-teal-800 underline hover:text-teal-950"
                >
                  cpicpgx.org <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>{" "}
                (dominio público CC0) + evidencia regional <strong>RIBEF-CEIBA / SEFF</strong>.
              </li>
              <li>
                <strong>AEMPS CIMA &amp; Biomarcadores Farmacogenómicos (MUH 16/2024):</strong> prospectos,
                desabastecimientos y Cartera SNS España (
                <a
                  href="https://cima.aemps.es"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-teal-800 underline hover:text-teal-950"
                >
                  cima.aemps.es
                </a>
                {" · "}
                <a
                  href="https://cgen.sanidad.gob.es"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-teal-800 underline hover:text-teal-950"
                >
                  cgen.sanidad.gob.es
                </a>
                ) + fichas oficiales <strong>EMA EPAR</strong>.
              </li>
              <li>
                <strong>FDA / OpenFDA (FAERS, Drug Labels SPL &amp; CYP/PGx Tables)</strong> y{" "}
                <strong>RxNav / RxNorm</strong> (U.S. National Library of Medicine, dominio público EE. UU.).
              </li>
            </ul>
          </div>

          <div className="space-y-1.5">
            <h2 className="font-bold text-slate-800">Aviso regulatorio OpenFDA y uso clínico</h2>
            <p className="leading-relaxed">
              Este recurso utiliza datos públicos de <strong>OpenFDA (FAERS y Drug Labels)</strong>; no está avalado,
              certificado ni validado por la FDA ni por autoridades sanitarias locales. Los reportes espontáneos de
              farmacovigilancia no demuestran causalidad ni miden la probabilidad individual de sufrir un efecto
              adverso.
            </p>
            <p className="leading-relaxed font-medium text-slate-700">
              Pascal tiene fines exclusivamente educativos e informativos.{" "}
              <strong>No es un Producto Sanitario (SaMD)</strong>, no diagnostica ni descarta urgencias médicas. Nunca
              suspendas ni modifiques tu tratamiento sin conversarlo con tu médico o farmacéutico.
            </p>
          </div>
        </div>

        {/* Editorial Transparency & Governance Drawer (LSSI-CE · DISCERN · RGPD Art. 9 · License Separation) */}
        <details className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-[11px] text-slate-700">
          <summary className="cursor-pointer font-bold text-slate-900">
            Transparencia editorial, gobernanza clínica, licencias y privacidad (DISCERN · RGPD · no-SaMD)
          </summary>
          <div className="mt-2.5 grid gap-3 border-t border-slate-200 pt-2.5 md:grid-cols-2">
            <div className="space-y-1">
              <p>
                <strong>Última revisión clínica médica:</strong> {CATALOG_METRICS.reviewedIso} (versión <strong>v{APP_VERSION} · Cubo Comercial Limpio</strong> · {CATALOG_METRICS.inns}
                {" "}activos: {CATALOG_METRICS.medications} medicamentos y {CATALOG_METRICS.supplements} suplementos/vitaminas · {CATALOG_METRICS.combos} combinaciones fijas · {CATALOG_METRICS.ddis} reglas DDI de alto impacto · {CATALOG_METRICS.vaccines} vacunas núcleo · motor multicapa <strong>BAP-Rx</strong> con 5 lentes Pareto, Pirámide de Evidencia I–IV, Guardia PK-Temporal, 7 clústeres RAM sin sesgo de conteos FAERS, comparador <strong>SmPC §4.8</strong> y cobertura regulatoria 100 % <em>offline-first</em> FDA Boxed / EMA ▲).
              </p>
              <p>
                <strong>Financiación y conflictos de interés:</strong> iniciativa 100 % independiente, sin
                publicidad, sin patrocinio de la industria farmacéutica y sin venta de pruebas genéticas
                {!IS_NATIVE_SHELL ? (
                  <>
                    ; sostenida mediante suscripciones opcionales de productividad profesional (
                    <Link href="/profesionales" className="font-semibold text-indigo-800 underline">
                      Pascal Pro Clínico
                    </Link>
                    ).
                  </>
                ) : (
                  "."
                )}
              </p>
              <p>
                <strong>Propiedad intelectual y fuentes públicas:</strong> código fuente, catálogo curado e ilustraciones bajo
                propiedad intelectual reservada; fuentes científicas 100 % aptas para uso comercial (CPIC CC0, FDA/OpenFDA y
                RxNorm en dominio público, AEMPS CIMA y Base Biomarcadores MUH 16/2024 bajo Ley 37/2007 RISP, y EMA EPAR).
              </p>
            </div>
            <div className="space-y-1">
              <p>
                <strong>Privacidad (RGPD Art. 9 / Ley 21.719 Chile):</strong> no existen cuentas ni almacenamiento de
                datos identificables en servidor. El módulo pasivo de texto libre se evalúa 100 % en memoria RAM. Los
                botiquines viven solo en tu navegador (<code>localStorage</code>) y los enlaces <code>#case=</code>{" "}
                admiten cifrado <strong>AES-256-GCM por PIN</strong>.
              </p>
              <p>
                <strong>Límites regulatorios y marco legal:</strong> herramienta educativa y de referencia bibliográfica
                <strong> No-SaMD</strong> (sin diagnóstico automatizado ni dosificación individualizada; criterios
                informativos DISCERN). Consulta los documentos íntegros en{" "}
                <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline">
                  /aviso-clinico
                </Link>
                ,{" "}
                <Link href="/privacidad" className="font-semibold text-teal-800 underline">
                  /privacidad
                </Link>{" "}
                y{" "}
                <Link href="/terminos" className="font-semibold text-teal-800 underline">
                  /terminos
                </Link>
                .
              </p>
            </div>
          </div>
        </details>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-3 text-[11px] text-slate-500">
          <span>
            © 2025–2026 <strong>Concomitant Pascal</strong> · v{APP_VERSION} · Clean-Room Comercial · 100 % No-SaMD · 0 % PHI
          </span>
          <span className="flex flex-wrap items-center gap-2.5">
            <Link href="/aviso-clinico" className="font-semibold text-slate-600 hover:text-teal-800 hover:underline">
              Aviso Clínico
            </Link>
            <span aria-hidden="true">·</span>
            <Link href="/privacidad" className="font-semibold text-slate-600 hover:text-teal-800 hover:underline">
              Privacidad (0 % PHI)
            </Link>
            <span aria-hidden="true">·</span>
            <Link href="/terminos" className="font-semibold text-slate-600 hover:text-teal-800 hover:underline">
              Términos de Uso
            </Link>
            {!IS_NATIVE_SHELL && (
              <>
                <span aria-hidden="true">·</span>
                <a
                  href="mailto:soporte@drugsconcomitant.com"
                  className="font-semibold text-indigo-800 hover:underline"
                >
                  soporte@drugsconcomitant.com
                </a>
              </>
            )}
          </span>
        </div>
      </div>
    </footer>
  );
}
