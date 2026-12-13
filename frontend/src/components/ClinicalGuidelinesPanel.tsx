"use client";

import { useEffect, useMemo, useState } from "react";
import { getGuidelinesCatalog } from "@/lib/api";
import type { ClinicalGuidelineLocalDelta, ClinicalGuidelineRef } from "@/lib/types";
import {
  AlertTriangle,
  BookOpenCheck,
  CheckCircle2,
  ExternalLink,
  FlaskConical,
  Globe,
  Landmark,
  Loader2,
  MapPin,
  ShieldCheck,
} from "lucide-react";

interface ClinicalGuidelinesPanelProps {
  matchedGuidelines: ClinicalGuidelineRef[];
  defaultCountryIso2: string;
  defaultCountryNameEs: string;
  onJumpToExam?: (examId: string) => void;
}

const LOCAL_COUNTRY_OPTIONS: Array<{ iso2: string; label: string }> = [
  { iso2: "CL", label: "Chile · MINSAL / GES / PSCV" },
  { iso2: "ES", label: "España · GuíaSalud / AEMPS IPT / PRAN" },
  { iso2: "MX", label: "México · CENETEC / GPC / CNIS" },
  { iso2: "CO", label: "Colombia · MinSalud / RIAS / PBS" },
  { iso2: "AR", label: "Argentina · MSAL / Remediar / PAMI" },
  { iso2: "PE", label: "Perú · MINSA / IETSI / PNUME" },
  { iso2: "BR", label: "Brasil · CONITEC / PCDT / SUS" },
  { iso2: "PT", label: "Portugal · DGS / INFARMED / SNS" },
  { iso2: "GB", label: "Reino Unido · NICE / NHS" },
  { iso2: "US", label: "Estados Unidos · ACC-AHA / ADA / FDA" },
];

export function ClinicalGuidelinesPanel({
  matchedGuidelines,
  defaultCountryIso2,
  defaultCountryNameEs,
  onJumpToExam,
}: ClinicalGuidelinesPanelProps) {
  const [layerMode, setLayerMode] = useState<"international" | "local">("international");
  const [localCountryIso2, setLocalCountryIso2] = useState<string>(defaultCountryIso2 || "CL");
  const [showAll12, setShowAll12] = useState(false);

  const [catalogCache, setCatalogCache] = useState<Record<string, ClinicalGuidelineRef[]>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (defaultCountryIso2) {
      setLocalCountryIso2(defaultCountryIso2);
    }
  }, [defaultCountryIso2]);

  const fetchCatalogForCountry = async (iso2: string) => {
    const key = iso2.toUpperCase();
    if (catalogCache[key]) return;
    setLoading(true);
    setError(null);
    try {
      const res = await getGuidelinesCatalog(key, true);
      setCatalogCache((prev) => ({ ...prev, [key]: res.guidelines }));
    } catch {
      setError("No se pudo cargar la capa de guías locales en este momento.");
    } finally {
      setLoading(false);
    }
  };

  const handleSwitchToLocal = async () => {
    setLayerMode("local");
    await fetchCatalogForCountry(localCountryIso2);
  };

  const handleCountryChange = async (nextIso: string) => {
    setLocalCountryIso2(nextIso);
    if (layerMode === "local" || showAll12) {
      await fetchCatalogForCountry(nextIso);
    }
  };

  const handleToggleAll12 = async () => {
    const next = !showAll12;
    setShowAll12(next);
    if (next) {
      await fetchCatalogForCountry(localCountryIso2);
    }
  };

  const localDeltaByGuidelineId = useMemo(() => {
    const list = catalogCache[localCountryIso2.toUpperCase()] || [];
    const map: Record<string, ClinicalGuidelineLocalDelta> = {};
    for (const item of list) {
      if (item.local_delta) {
        map[item.guideline_id] = item.local_delta;
      }
    }
    return map;
  }, [catalogCache, localCountryIso2]);

  const displayedGuidelines = useMemo(() => {
    const cachedFull = catalogCache[localCountryIso2.toUpperCase()];
    if (showAll12 && cachedFull) {
      // Preserve matched drug chips from the current regimen
      const matchedMap = new Map(matchedGuidelines.map((g) => [g.guideline_id, g.matched_drugs_es]));
      return cachedFull.map((g) => ({
        ...g,
        matched_drugs_es: matchedMap.get(g.guideline_id) || [],
      }));
    }
    return matchedGuidelines;
  }, [showAll12, catalogCache, localCountryIso2, matchedGuidelines]);

  const countryOptions = useMemo(() => {
    const exists = LOCAL_COUNTRY_OPTIONS.some((o) => o.iso2 === defaultCountryIso2.toUpperCase());
    if (exists || !defaultCountryIso2) return LOCAL_COUNTRY_OPTIONS;
    return [
      {
        iso2: defaultCountryIso2.toUpperCase(),
        label: `${defaultCountryNameEs} · Referencia OPS/OMS HEARTS`,
      },
      ...LOCAL_COUNTRY_OPTIONS,
    ];
  }, [defaultCountryIso2, defaultCountryNameEs]);

  return (
    <section
      aria-label="Guías Clínicas Internacionales y Capa Local bajo demanda"
      className="space-y-4"
    >
      {/* Header + International vs Local-on-Demand Switcher */}
      <div className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="inline-flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                <BookOpenCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Guías Clínicas · Núcleo Internacional + Local bajo demanda
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
                Síntesis editorial original · Enlaces oficiales
              </span>
            </div>
            <h2 className="text-lg font-extrabold tracking-tight text-slate-900">
              Referencias Terapéuticas Internacionales y Adaptación Local
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-slate-600 sm:text-sm">
              Base global homologada (ESC, ADA, KDIGO, GINA, GOLD, Maastricht VI, OMS AWaRe/VIH-TB, CPIC CC0 y
              USPSTF/AEMPS). Activa la <strong>Guía Local bajo demanda</strong> para contrastar programas públicos,
              vademécum y matices normativos del país elegido.
            </p>
          </div>

          <button
            type="button"
            onClick={() => void handleToggleAll12()}
            disabled={loading}
            className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
              showAll12
                ? "bg-slate-800 text-white hover:bg-slate-900"
                : "border border-indigo-200 bg-indigo-50 text-indigo-900 hover:bg-indigo-100"
            }`}
          >
            {loading ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            ) : (
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            {showAll12
              ? `Solo relevantes al esquema (${matchedGuidelines.length})`
              : "Explorar las 12 guías internacionales"}
          </button>
        </div>

        {/* Layer Switcher Bar */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-2.5">
          <div className="inline-flex rounded-lg bg-white p-1 shadow-xs ring-1 ring-slate-200" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={layerMode === "international"}
              onClick={() => setLayerMode("international")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                layerMode === "international"
                  ? "bg-indigo-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              Capa Internacional (Estándar)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={layerMode === "local"}
              onClick={() => void handleSwitchToLocal()}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                layerMode === "local"
                  ? "bg-teal-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              + Guía Local bajo demanda
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="local-guideline-country" className="text-[11px] font-bold text-slate-600">
              Jurisdicción local:
            </label>
            <select
              id="local-guideline-country"
              value={localCountryIso2}
              onChange={(e) => void handleCountryChange(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-900 focus:border-teal-600 focus:outline-none"
            >
              {countryOptions.map((opt) => (
                <option key={opt.iso2} value={opt.iso2}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && (
          <p className="mt-2.5 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs font-medium text-rose-900">
            {error}
          </p>
        )}
      </div>

      {/* Empty state when regimen has no specific matched guidelines */}
      {displayedGuidelines.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-xs">
          <BookOpenCheck className="mx-auto h-8 w-8 text-indigo-700" aria-hidden="true" />
          <h3 className="mt-2 text-sm font-bold text-slate-900">
            No se activó una guía específica para los fármacos actuales
          </h3>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
            Pulsa «Explorar las 12 guías internacionales» arriba para revisar cualquier área terapéutica y su capa local.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {displayedGuidelines.map((guide) => {
            const delta = localDeltaByGuidelineId[guide.guideline_id] || guide.local_delta;
            return (
              <article
                key={guide.guideline_id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5"
              >
                {/* Header */}
                <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900">
                        {guide.domain_label_es}
                      </span>
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                        {guide.organization} · {guide.evidence_year}
                      </span>
                      {guide.matched_drugs_es.map((d) => (
                        <span
                          key={`${guide.guideline_id}-m-${d}`}
                          className="rounded-full bg-teal-50 px-2 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200"
                        >
                          {d}
                        </span>
                      ))}
                    </div>
                    <h3 className="mt-1.5 text-base font-extrabold text-slate-900">{guide.title_es}</h3>
                  </div>

                  <a
                    href={guide.official_source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-bold text-indigo-800 transition hover:border-indigo-300 hover:bg-indigo-50"
                  >
                    <span>Fuente oficial</span>
                    <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                  </a>
                </div>

                {/* First-Line Editorial Synthesis */}
                <p className="mt-3 rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-800 sm:text-sm">
                  {guide.first_line_summary_es}
                </p>

                {/* Decision Anchors & Avoid/Caution Grid */}
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3">
                    <div className="flex items-center gap-1.5 text-xs font-extrabold text-emerald-950">
                      <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                      Claves terapéuticas de referencia
                    </div>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-800">
                      {guide.key_decision_anchors_es.map((pt, i) => (
                        <li key={`${guide.guideline_id}-k-${i}`}>{pt}</li>
                      ))}
                    </ul>
                  </div>

                  <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-3">
                    <div className="flex items-center gap-1.5 text-xs font-extrabold text-amber-950">
                      <AlertTriangle className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                      Evitar o vigilar estrechamente
                    </div>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-800">
                      {guide.avoid_or_caution_es.map((pt, i) => (
                        <li key={`${guide.guideline_id}-c-${i}`}>{pt}</li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Monitoring + Jump to Lab Matrix */}
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/80 px-3 py-2 text-xs">
                  <div className="text-slate-700">
                    <strong className="text-slate-900">Monitoreo clave:</strong>{" "}
                    {guide.monitoring_anchors_es.join(" · ")}
                  </div>
                  {onJumpToExam && guide.related_exam_ids.length > 0 && (
                    <button
                      type="button"
                      onClick={() => onJumpToExam(guide.related_exam_ids[0])}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-teal-50 px-2.5 py-1 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100"
                    >
                      <FlaskConical className="h-3 w-3" aria-hidden="true" />
                      Ver umbrales de laboratorio
                    </button>
                  )}
                </div>

                {/* On-Demand Local Country Delta Block */}
                {layerMode === "local" && (
                  <div className="mt-3 rounded-xl border-2 border-teal-300 bg-teal-50/60 p-3.5 text-xs text-teal-950">
                    {loading && !delta ? (
                      <div className="flex items-center gap-2 text-teal-900">
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        Consultando guía local ({localCountryIso2})…
                      </div>
                    ) : delta ? (
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-1.5 font-extrabold text-teal-950">
                            <Landmark className="h-4 w-4 text-teal-700" aria-hidden="true" />
                            <span>
                              Adaptación Local ({delta.country_name_es}): {delta.authority_name_es}
                            </span>
                          </div>
                          <a
                            href={delta.official_portal_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-bold text-teal-900 underline hover:text-teal-950"
                          >
                            Portal oficial
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        </div>
                        <div className="font-bold text-teal-900">{delta.program_label_es}</div>
                        <p className="leading-relaxed">
                          <strong>Vademécum / Acceso:</strong> {delta.formulary_alignment_es}
                        </p>
                        <ul className="list-disc space-y-1 pl-4 leading-relaxed">
                          {delta.key_local_nuances_es.map((nuance, idx) => (
                            <li key={`${guide.guideline_id}-loc-${idx}`}>{nuance}</li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                )}

                <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                  <span>
                    Revisión editorial: {guide.last_clinical_review_iso} ·{" "}
                    {guide.license_class === "public_domain_cc0"
                      ? "Dominio público CC0 / Bibliografía regulatoria"
                      : "Síntesis editorial original (sin copia literal)"}
                  </span>
                  <span>No sustituye guías locales vigentes ni criterio médico</span>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
