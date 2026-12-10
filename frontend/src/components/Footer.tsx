"use client";

import Link from "next/link";
import { FormEvent, useState } from "react";
import { CheckCircle2, ExternalLink, FileCheck2, HeartHandshake, Layers, Lock, MessageSquareHeart, PlusCircle, ShieldAlert } from "lucide-react";
import { submitPilotFeedback, suggestMissingDrug } from "@/lib/api";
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
            <span>Drugs Concomitant Pascal (v1.3.0) · Acceso público gratuito y no comercial</span>
          </div>
          <nav aria-label="Enlaces legales, guías y transparencia" className="flex flex-wrap items-center gap-3">
            <Link
              href="/interacciones"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              Guía de interacciones
            </Link>
            <Link
              href="/combinaciones"
              className="inline-flex items-center gap-1 font-semibold text-indigo-800 underline hover:text-indigo-950"
            >
              <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              125 combinaciones fijas
            </Link>
            <Link
              href="/aviso-clinico"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <FileCheck2 className="h-3.5 w-3.5" aria-hidden="true" />
              Aviso clínico y licencias
            </Link>
            <Link
              href="/privacidad"
              className="inline-flex items-center gap-1 font-semibold text-teal-800 underline hover:text-teal-950"
            >
              <Lock className="h-3.5 w-3.5" aria-hidden="true" />
              Privacidad (0 % PHI)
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
              Sugerir medicamento faltante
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
              Opinión del piloto (0 % PHI)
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

        <div className="grid gap-3 border-t border-slate-100 pt-4 md:grid-cols-2">
          <div className="space-y-1.5">
            <h2 className="font-bold text-slate-800">Fuentes científicas abiertas y licencias</h2>
            <ul className="space-y-1 leading-relaxed">
              <li>
                <strong>CPIC Guidelines &amp; API:</strong>{" "}
                <a
                  href="https://cpicpgx.org"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-0.5 text-teal-800 underline hover:text-teal-950"
                >
                  cpicpgx.org <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>{" "}
                (CC BY 4.0 / CC0).
              </li>
              <li>
                <strong>ClinPGx (PharmGKB + CPIC + PharmCAT) &amp; DPWG:</strong> guías clínicas y frecuencias
                biogeográficas (
                <a
                  href="https://www.clinpgx.org"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-teal-800 underline hover:text-teal-950"
                >
                  clinpgx.org
                </a>
                ) + evidencia regional <strong>RIBEF-CEIBA / SEFF</strong>.
              </li>
              <li>
                <strong>AEMPS CIMA &amp; Biomarcadores Farmacogenómicos (España):</strong> prospectos,
                desabastecimientos y Cartera SNS (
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
                ).
              </li>
              <li>
                <strong>DDInter 2.0:</strong> base abierta de interacciones (
                <a
                  href="https://ddinter2.scbdd.com"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-teal-800 underline hover:text-teal-950"
                >
                  ddinter2.scbdd.com
                </a>
                , licencia{" "}
                <a
                  href="https://creativecommons.org/licenses/by-nc-sa/4.0/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-teal-800 underline hover:text-teal-950"
                >
                  CC BY-NC-SA 4.0 — uso no comercial
                </a>
                ).
              </li>
              <li>
                <strong>RxNav / RxNorm</strong> (U.S. National Library of Medicine) y{" "}
                <strong>FDA Table of Substrates, Inhibitors &amp; Inducers</strong> (dominio público).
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
                <strong>Última revisión clínica médica:</strong> 2026-12-09 (versión <strong>v1.3.0</strong> · 382
                principios activos · 125 combinaciones fijas · 192.566 pares DDInter 2.0 · modo <em>offline-first</em> sin bloqueos por APIs de terceros,
                actualización periódica quincenal/mensual).
              </p>
              <p>
                <strong>Financiación y conflictos de interés:</strong> iniciativa 100 % independiente, sin
                publicidad, sin patrocinio de la industria farmacéutica y sin venta de pruebas genéticas.
              </p>
              <p>
                <strong>Separación de licencias:</strong> código fuente, catálogo curado e ilustraciones bajo licencia{" "}
                <strong>propietaria en repositorio privado</strong> (ver archivo <code>LICENSE</code>) con acceso web
                público gratuito y no comercial; datasets científicos regidos por sus licencias de origen (
                <strong>DDInter 2.0: CC BY-NC-SA 4.0</strong> estrictamente no comercial; CPIC/ClinPGx: CC BY 4.0 /
                CC0).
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
                <strong>Límites regulatorios:</strong> herramienta educativa y bibliográfica (criterios informativos
                DISCERN); consulta los detalles completos en{" "}
                <Link href="/aviso-clinico" className="font-semibold text-teal-800 underline">
                  /aviso-clinico
                </Link>{" "}
                y{" "}
                <Link href="/privacidad" className="font-semibold text-teal-800 underline">
                  /privacidad
                </Link>
                .
              </p>
            </div>
          </div>
        </details>
      </div>
    </footer>
  );
}
