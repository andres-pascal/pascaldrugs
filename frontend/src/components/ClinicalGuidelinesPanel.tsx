"use client";

import { useEffect, useMemo, useState } from "react";
import { getGuidelinesCatalog } from "@/lib/api";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type {
  ClinicalGuidelineLocalDelta,
  ClinicalGuidelineRef,
  DrugGuidelineMatchItem,
  TreatmentLineStep,
  ViewMode,
} from "@/lib/types";
import {
  AlertTriangle,
  Award,
  BookOpenCheck,
  Check,
  CheckCircle2,
  Copy,
  ExternalLink,
  FlaskConical,
  Globe,
  HelpCircle,
  Landmark,
  Layers,
  Leaf,
  Loader2,
  MapPin,
  Pill,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";

interface ClinicalGuidelinesPanelProps {
  matchedGuidelines: ClinicalGuidelineRef[];
  drugGuidelineMatches?: DrugGuidelineMatchItem[];
  viewMode?: ViewMode;
  defaultCountryIso2: string;
  defaultCountryNameEs: string;
  onJumpToExam?: (examId: string) => void;
  defaultShowAll?: boolean;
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

const LINE_BADGE_STYLE: Record<DrugGuidelineMatchItem["treatment_line_code"], string> = {
  first_line: "bg-emerald-100 text-emerald-950 ring-emerald-300",
  first_line_comorbidity: "bg-teal-100 text-teal-950 ring-teal-300",
  second_line: "bg-sky-100 text-sky-950 ring-sky-300",
  third_line_special: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  rescue_symptomatic: "bg-amber-100 text-amber-950 ring-amber-300",
  avoid_caution: "bg-rose-100 text-rose-950 ring-rose-300",
  no_guideline_match: "bg-slate-100 text-slate-700 ring-slate-300",
};

const STEP_STYLE: Record<TreatmentLineStep["line_code"], { border: string; badge: string; num: string }> = {
  first_line: {
    border: "border-emerald-200 bg-emerald-50/40",
    badge: "bg-emerald-700 text-white",
    num: "1.ª",
  },
  second_line: {
    border: "border-sky-200 bg-sky-50/40",
    badge: "bg-sky-700 text-white",
    num: "2.ª",
  },
  third_line_special: {
    border: "border-indigo-200 bg-indigo-50/40",
    badge: "bg-indigo-700 text-white",
    num: "3.ª",
  },
  rescue_symptomatic: {
    border: "border-amber-200 bg-amber-50/50",
    badge: "bg-amber-700 text-white",
    num: "SOS",
  },
  avoid_caution: {
    border: "border-rose-200 bg-rose-50/50",
    badge: "bg-rose-700 text-white",
    num: "!",
  },
};

export function ClinicalGuidelinesPanel({
  matchedGuidelines,
  drugGuidelineMatches = [],
  viewMode = "professional",
  defaultCountryIso2,
  defaultCountryNameEs,
  onJumpToExam,
  defaultShowAll = false,
}: ClinicalGuidelinesPanelProps) {
  const { locale, t } = useLocale();
  const isPro = viewMode === "professional";
  // Local country adaptation is ACTIVE by default so users see local formulary/access right away!
  const [showLocalDelta, setShowLocalDelta] = useState<boolean>(true);
  const [localCountryIso2, setLocalCountryIso2] = useState<string>(defaultCountryIso2 || "CL");
  const [showAllCatalog, setShowAllCatalog] = useState<boolean>(defaultShowAll);
  const [copiedGuideId, setCopiedGuideId] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>("");

  const [catalogCache, setCatalogCache] = useState<Record<string, ClinicalGuidelineRef[]>>({});
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (defaultCountryIso2) {
      setLocalCountryIso2(defaultCountryIso2);
    }
  }, [defaultCountryIso2]);

  const cacheKeyFor = (iso2: string, lang: string) => `${iso2.toUpperCase()}:${lang}`;

  const fetchCatalogForCountry = async (iso2: string, targetLang = locale) => {
    const key = cacheKeyFor(iso2, targetLang);
    if (catalogCache[key]) return;
    setLoading(true);
    setError(null);
    try {
      const res = await getGuidelinesCatalog(iso2, true, undefined, undefined, targetLang);
      setCatalogCache((prev) => ({ ...prev, [key]: res.guidelines }));
    } catch {
      setError(t.guidelines.errorLoad);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const needsFetch =
      showAllCatalog ||
      (showLocalDelta &&
        localCountryIso2.toUpperCase() !== (defaultCountryIso2 || "CL").toUpperCase());
    if (needsFetch) {
      void fetchCatalogForCountry(localCountryIso2, locale);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [locale, showAllCatalog, localCountryIso2]);

  const handleCountryChange = async (nextIso: string) => {
    setLocalCountryIso2(nextIso);
    setShowLocalDelta(true);
    await fetchCatalogForCountry(nextIso);
  };

  const handleToggleAll = async () => {
    const next = !showAllCatalog;
    setShowAllCatalog(next);
    if (next) {
      await fetchCatalogForCountry(localCountryIso2);
    }
  };

  const localDeltaByGuidelineId = useMemo(() => {
    const list = catalogCache[cacheKeyFor(localCountryIso2, locale)] || [];
    const map: Record<string, ClinicalGuidelineLocalDelta> = {};
    for (const item of list) {
      if (item.local_delta) {
        map[item.guideline_id] = item.local_delta;
      }
    }
    return map;
  }, [catalogCache, localCountryIso2, locale]);

  const displayedGuidelines = useMemo(() => {
    const cachedFull = catalogCache[cacheKeyFor(localCountryIso2, locale)];
    let baseList: ClinicalGuidelineRef[];
    if (showAllCatalog && cachedFull) {
      const matchedMap = new Map(matchedGuidelines.map((g) => [g.guideline_id, g]));
      baseList = cachedFull.map((g) => {
        const hit = matchedMap.get(g.guideline_id);
        return hit
          ? {
              ...g,
              matched_drugs_es: hit.matched_drugs_es,
              match_reason_es: hit.match_reason_es,
              treatment_lines: hit.treatment_lines?.length ? hit.treatment_lines : g.treatment_lines,
            }
          : { ...g, matched_drugs_es: [], match_reason_es: "" };
      });
    } else {
      baseList = matchedGuidelines;
    }

    const q = searchTerm.trim().toLowerCase();
    if (!q) return baseList;
    return baseList.filter((g) => {
      const hay = [
        g.title_es,
        g.domain_label_es,
        g.organization,
        g.first_line_summary_es,
        ...(g.matched_drugs_es || []),
        ...(g.treatment_lines || []).flatMap((l) => [l.line_label_es, l.summary_es, ...l.example_agents_es]),
      ]
        .join(" ")
        .toLowerCase();
      return hay.includes(q);
    });
  }, [showAllCatalog, catalogCache, localCountryIso2, locale, matchedGuidelines, searchTerm]);

  const countryOptions = useMemo(() => {
    const exists = LOCAL_COUNTRY_OPTIONS.some((o) => o.iso2 === defaultCountryIso2.toUpperCase());
    if (exists || !defaultCountryIso2) return LOCAL_COUNTRY_OPTIONS;
    return [
      {
        iso2: defaultCountryIso2.toUpperCase(),
        label: `${defaultCountryNameEs} · ${t.guidelines.heartsFallbackLabel}`,
      },
      ...LOCAL_COUNTRY_OPTIONS,
    ];
  }, [defaultCountryIso2, defaultCountryNameEs, t.guidelines.heartsFallbackLabel]);

  const copyQuestions = async (guide: ClinicalGuidelineRef) => {
    const qs = guide.patient_questions_es || [];
    if (!qs.length) return;
    const text = `${guide.title_es} (${guide.organization}):\n${qs.map((q, i) => `${i + 1}. ${q}`).join("\n")}`;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedGuideId(guide.guideline_id);
      setTimeout(() => setCopiedGuideId((cur) => (cur === guide.guideline_id ? null : cur)), 2200);
    } catch {
      /* clipboard blocked */
    }
  };

  return (
    <section
      aria-label="Guías Clínicas Internacionales, Match por Medicamento y Líneas de Tratamiento"
      className="space-y-4"
    >
      {/* 1. STAR MODULE: Drug-to-Guideline Match Matrix (Disease + Line + Guideline + Official Grade) */}
      {drugGuidelineMatches.length > 0 && (
        <div className="rounded-2xl border-2 border-teal-200 bg-gradient-to-br from-teal-50/70 via-white to-indigo-50/40 p-4 shadow-xs sm:p-5">
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="inline-flex items-center gap-1.5 rounded-full bg-teal-900 px-2.5 py-0.5 text-[11px] font-bold text-white">
                <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
                {t.guidelines.drugMatchHeading}
              </div>
              <p className="mt-1.5 max-w-3xl text-xs leading-relaxed text-slate-700 sm:text-sm">
                {isPro ? t.guidelines.drugMatchSubPro : t.guidelines.drugMatchSubPatient}
              </p>
            </div>
          </div>

          <div className="mt-3.5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {drugGuidelineMatches.map((m) => {
              const badgeCls =
                LINE_BADGE_STYLE[m.treatment_line_code] || LINE_BADGE_STYLE.no_guideline_match;
              const isSupp = m.product_category === "supplement";
              return (
                <div
                  key={`dgm-${m.drug_inn_en}`}
                  className={`flex flex-col justify-between rounded-xl border bg-white p-3.5 shadow-2xs transition ${
                    m.matched
                      ? "border-teal-200 hover:border-teal-400"
                      : "border-slate-200 bg-slate-50/60"
                  }`}
                >
                  <div className="space-y-2">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        {isSupp ? (
                          <Leaf className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                        ) : (
                          <Pill className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
                        )}
                        <h3 className="text-sm font-extrabold text-slate-950">{m.drug_display_es}</h3>
                      </div>
                      {m.official_source_url && (
                        <a
                          href={m.official_source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={t.guidelines.officialSource}
                          className="inline-flex shrink-0 items-center gap-0.5 rounded-md bg-slate-100 px-1.5 py-0.5 text-[10px] font-bold text-indigo-800 hover:bg-indigo-100"
                        >
                          <ExternalLink className="h-2.5 w-2.5" aria-hidden="true" />
                        </a>
                      )}
                    </div>

                    <div className="text-xs font-bold text-indigo-950">{m.condition_label_es}</div>

                    {/* Line of Treatment Pill */}
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-extrabold ring-1 ${badgeCls}`}
                      >
                        <Layers className="h-3 w-3 shrink-0" aria-hidden="true" />
                        {m.treatment_line_label_es}
                      </span>
                    </div>

                    {/* Guideline + Official Recommendation Grade */}
                    <div className="rounded-lg bg-slate-50 px-2.5 py-2 text-[11px] ring-1 ring-slate-200/80">
                      <div className="font-bold text-slate-800">{m.guideline_short_es}</div>
                      {m.recommendation_grade_es && (
                        <div className="mt-1 flex flex-wrap items-center gap-1.5">
                          <span
                            title={m.grade_system_note_es}
                            className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white"
                          >
                            <Award className="h-3 w-3 shrink-0 text-amber-300" aria-hidden="true" />
                            {m.recommendation_grade_es}
                          </span>
                          {m.grade_system_note_es && (
                            <span
                              title={m.grade_system_note_es}
                              className="inline-flex cursor-help items-center text-[10px] font-semibold text-slate-500 underline decoration-dotted"
                            >
                              <HelpCircle className="mr-0.5 h-3 w-3" aria-hidden="true" />
                              {locale === "en" ? "Grade scale" : locale === "pt" ? "Escala" : "¿Qué significa?"}
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    {/* Plain explanation (Patient/Caregiver) or Clinical Rationale (Pro) */}
                    <p className="text-xs leading-relaxed text-slate-700">
                      {isPro ? m.clinical_rationale_es : m.patient_plain_es}
                    </p>

                    {m.secondary_matches_es.length > 0 && (
                      <div className="space-y-1 border-t border-slate-100 pt-1.5">
                        {m.secondary_matches_es.map((sec, idx) => (
                          <div
                            key={`${m.drug_inn_en}-sec-${idx}`}
                            className="text-[11px] font-medium text-teal-900"
                          >
                            + {sec}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {m.matched && m.guideline_id && (
                    <div className="mt-2.5 border-t border-slate-100 pt-2">
                      <a
                        href={`#guideline-${m.guideline_id}`}
                        className="inline-flex items-center gap-1 text-[11px] font-bold text-teal-800 hover:text-teal-950 hover:underline"
                      >
                        {locale === "en"
                          ? "Jump to full treatment ladder ↓"
                          : locale === "pt"
                            ? "Ver escada completa abaixo ↓"
                            : "Ver escalera completa y guía local ↓"}
                      </a>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 2. Header + Country Local Layer Controls + Explore All 13 */}
      <div className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-xs sm:p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="inline-flex flex-wrap items-center gap-1.5">
              <span className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                <BookOpenCheck className="h-3.5 w-3.5" aria-hidden="true" />
                {t.guidelines.badge}
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                <ShieldCheck className="h-3 w-3 text-teal-700" aria-hidden="true" />
                {t.guidelines.synthBadge}
              </span>
            </div>
            <h2 className="text-lg font-extrabold tracking-tight text-slate-900">
              {t.guidelines.title}
            </h2>
            <p className="max-w-3xl text-xs leading-relaxed text-slate-600 sm:text-sm">
              {t.guidelines.subtitle}
            </p>
          </div>

          {!defaultShowAll && (
            <button
              type="button"
              onClick={() => void handleToggleAll()}
              disabled={loading}
              className={`inline-flex min-h-[38px] items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
                showAllCatalog
                  ? "bg-slate-800 text-white hover:bg-slate-900"
                  : "border border-indigo-200 bg-indigo-50 text-indigo-900 hover:bg-indigo-100"
              }`}
            >
              {loading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
              ) : (
                <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {showAllCatalog
                ? `${t.guidelines.backToRegimen} (${matchedGuidelines.length})`
                : t.guidelines.exploreAll12}
            </button>
          )}
        </div>

        {/* Layer Controls + Country Selector + Optional Search when browsing all 13 */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-slate-50 p-2.5">
          <div className="inline-flex rounded-lg bg-white p-1 shadow-xs ring-1 ring-slate-200" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={showLocalDelta}
              onClick={() => setShowLocalDelta(true)}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                showLocalDelta
                  ? "bg-teal-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <MapPin className="h-3.5 w-3.5" aria-hidden="true" />
              {t.guidelines.tabIntl}
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={!showLocalDelta}
              onClick={() => setShowLocalDelta(false)}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-bold transition ${
                !showLocalDelta
                  ? "bg-indigo-800 text-white"
                  : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <Globe className="h-3.5 w-3.5" aria-hidden="true" />
              {locale === "en" ? "International only" : locale === "pt" ? "Só internacional" : "Solo internacional"}
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {(showAllCatalog || defaultShowAll) && (
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder={
                  locale === "en"
                    ? "Filter condition or drug (e.g. diabetes, asthma, cetirizine)…"
                    : locale === "pt"
                      ? "Filtrar condição ou remédio…"
                      : "Filtrar enfermedad o medicamento (ej. asma, rinitis, diabetes, losartán)…"
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-teal-600 focus:outline-none sm:w-64"
              />
            )}
            <label htmlFor="local-guideline-country" className="text-[11px] font-bold text-slate-600">
              {t.guidelines.jurisdictionLabel}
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

      {/* 3. Guideline Cards (Full Treatment Line Ladder + Preferred/Avoid + Patient Calm View + Active Local Delta) */}
      {displayedGuidelines.length === 0 ? (
        <div className="rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-xs">
          <BookOpenCheck className="mx-auto h-8 w-8 text-indigo-700" aria-hidden="true" />
          <h3 className="mt-2 text-sm font-bold text-slate-900">{t.guidelines.emptyTitle}</h3>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">{t.guidelines.emptyDesc}</p>
        </div>
      ) : (
        <div className="space-y-4">
          {displayedGuidelines.map((guide) => {
            const delta = localDeltaByGuidelineId[guide.guideline_id] || guide.local_delta;
            const hasMatch = guide.matched_drugs_es.length > 0 || Boolean(guide.match_reason_es);
            const lines = guide.treatment_lines || [];
            const prefCombos = guide.preferred_combinations_es || [];
            const avoidCombos = guide.avoid_combinations_es || [];
            const goals = guide.reference_goals_es || [];
            const patientQs = guide.patient_questions_es || [];

            return (
              <article
                id={`guideline-${guide.guideline_id}`}
                key={guide.guideline_id}
                className={`scroll-mt-24 rounded-2xl border bg-white p-4 shadow-xs sm:p-5 ${
                  hasMatch ? "border-indigo-200" : "border-slate-200"
                }`}
              >
                {/* Header with Explicit Drug / Profile Traceability */}
                <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-1.5">
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-bold text-indigo-900">
                        {guide.domain_label_es}
                      </span>
                      <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                        {guide.organization} · {guide.evidence_year}
                      </span>
                      {guide.matched_drugs_es.length > 0 ? (
                        guide.matched_drugs_es.map((d) => (
                          <span
                            key={`${guide.guideline_id}-m-${d}`}
                            className="inline-flex items-center gap-1 rounded-full bg-teal-600 px-2.5 py-0.5 text-[11px] font-extrabold text-white shadow-2xs"
                          >
                            <Pill className="h-3 w-3" aria-hidden="true" />
                            {d}
                          </span>
                        ))
                      ) : guide.match_reason_es ? (
                        <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-950 ring-1 ring-amber-300">
                          {guide.match_reason_es}
                        </span>
                      ) : !defaultShowAll ? (
                        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-500">
                          {t.guidelines.notInRegimenTag}
                        </span>
                      ) : null}
                    </div>
                    <h3 className="text-base font-extrabold text-slate-900">{guide.title_es}</h3>
                    {guide.match_reason_es && guide.matched_drugs_es.length > 0 && (
                      <p className="text-[11px] font-semibold text-teal-800">{guide.match_reason_es}</p>
                    )}
                  </div>

                  <a
                    href={guide.official_source_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-[11px] font-bold text-indigo-800 transition hover:border-indigo-300 hover:bg-indigo-50"
                  >
                    <span>{t.guidelines.officialSource}</span>
                    <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                  </a>
                </div>

                {/* Patient / Caregiver Calm Explanation + 3 Copyable Questions */}
                {!isPro && guide.patient_plain_summary_es && (
                  <div className="mt-3 rounded-xl border border-teal-200 bg-teal-50/50 p-3.5 space-y-2.5">
                    <div>
                      <div className="text-xs font-extrabold text-teal-950">
                        {t.guidelines.patientViewTitle}
                      </div>
                      <p className="mt-1 text-xs leading-relaxed text-slate-800 sm:text-sm">
                        {guide.patient_plain_summary_es}
                      </p>
                    </div>
                    {patientQs.length > 0 && (
                      <div className="rounded-lg bg-white/90 p-3 ring-1 ring-teal-200/80">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-xs font-bold text-slate-900">
                            {t.guidelines.patientQuestionsTitle}
                          </span>
                          <button
                            type="button"
                            onClick={() => void copyQuestions(guide)}
                            className="inline-flex items-center gap-1 rounded-md bg-teal-50 px-2 py-1 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100"
                          >
                            {copiedGuideId === guide.guideline_id ? (
                              <>
                                <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                                {t.guidelines.copiedPatientQuestions}
                              </>
                            ) : (
                              <>
                                <Copy className="h-3 w-3" aria-hidden="true" />
                                {t.guidelines.copyPatientQuestions}
                              </>
                            )}
                          </button>
                        </div>
                        <ol className="mt-1.5 list-decimal space-y-1 pl-4 text-xs leading-relaxed text-slate-700">
                          {patientQs.map((q, idx) => (
                            <li key={`${guide.guideline_id}-pq-${idx}`}>{q}</li>
                          ))}
                        </ol>
                      </div>
                    )}
                  </div>
                )}

                {/* Visual Treatment Line Ladder (1st -> 2nd -> 3rd line) */}
                {lines.length > 0 && (
                  <div className="mt-3.5 space-y-2">
                    <div className="flex items-center gap-1.5 text-xs font-extrabold uppercase tracking-wide text-slate-700">
                      <Layers className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                      {t.guidelines.linesHeading}
                    </div>
                    <div className="grid gap-2.5 md:grid-cols-3">
                      {lines.map((step, idx) => {
                        const st = STEP_STYLE[step.line_code] || STEP_STYLE.first_line;
                        const hasUserHit = step.matched_user_drugs_es.length > 0;
                        return (
                          <div
                            key={`${guide.guideline_id}-line-${idx}`}
                            className={`rounded-xl border p-3 text-xs transition ${st.border} ${
                              hasUserHit ? "ring-2 ring-teal-500 shadow-xs" : ""
                            }`}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-1.5">
                              <span
                                className={`inline-flex items-center rounded-md px-2 py-0.5 text-[10px] font-extrabold ${st.badge}`}
                              >
                                {st.num}
                              </span>
                              {step.evidence_grade_es && (
                                <span className="inline-flex items-center gap-1 rounded-full bg-white/90 px-2 py-0.5 text-[10px] font-bold text-slate-800 ring-1 ring-slate-200">
                                  <Award className="h-2.5 w-2.5 text-amber-600" aria-hidden="true" />
                                  {step.evidence_grade_es}
                                </span>
                              )}
                            </div>

                            <div className="mt-1.5 font-extrabold text-slate-900">
                              {step.line_label_es}
                            </div>

                            {hasUserHit && (
                              <div className="mt-1.5 flex flex-wrap gap-1">
                                {step.matched_user_drugs_es.map((uDrug) => (
                                  <span
                                    key={`${guide.guideline_id}-hit-${uDrug}`}
                                    className="inline-flex items-center gap-1 rounded-full bg-teal-700 px-2 py-0.5 text-[10px] font-extrabold text-white"
                                  >
                                    <CheckCircle2 className="h-2.5 w-2.5" aria-hidden="true" />
                                    {locale === "en" ? "In your query:" : locale === "pt" ? "Na sua consulta:" : "En tu consulta:"}{" "}
                                    {uDrug}
                                  </span>
                                ))}
                              </div>
                            )}

                            <p className="mt-1.5 leading-relaxed text-slate-700">{step.summary_es}</p>

                            {step.example_agents_es.length > 0 && (
                              <div className="mt-2 flex flex-wrap gap-1">
                                {step.example_agents_es.map((ex, eIdx) => (
                                  <span
                                    key={`${guide.guideline_id}-ex-${idx}-${eIdx}`}
                                    className="rounded-md bg-white/80 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700 ring-1 ring-slate-200/80"
                                  >
                                    {ex}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* Preferred vs Avoid Combinations + Published Goals */}
                {(isPro || lines.length === 0) && (
                  <>
                    <p className="mt-3 rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-800 sm:text-sm">
                      {guide.first_line_summary_es}
                    </p>

                    <div className="mt-3 grid gap-3 sm:grid-cols-2">
                      <div className="rounded-xl border border-emerald-200 bg-emerald-50/40 p-3">
                        <div className="flex items-center gap-1.5 text-xs font-extrabold text-emerald-950">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700" aria-hidden="true" />
                          {prefCombos.length > 0 ? t.guidelines.preferredCombosTitle : t.guidelines.keysTitle}
                        </div>
                        <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-800">
                          {(prefCombos.length > 0 ? prefCombos : guide.key_decision_anchors_es).map((pt, i) => (
                            <li key={`${guide.guideline_id}-k-${i}`}>{pt}</li>
                          ))}
                        </ul>
                      </div>

                      <div className="rounded-xl border border-amber-200 bg-amber-50/40 p-3">
                        <div className="flex items-center gap-1.5 text-xs font-extrabold text-amber-950">
                          <AlertTriangle className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                          {avoidCombos.length > 0 ? t.guidelines.avoidCombosTitle : t.guidelines.cautionTitle}
                        </div>
                        <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-800">
                          {(avoidCombos.length > 0 ? avoidCombos : guide.avoid_or_caution_es).map((pt, i) => (
                            <li key={`${guide.guideline_id}-c-${i}`}>{pt}</li>
                          ))}
                        </ul>
                      </div>
                    </div>
                  </>
                )}

                {goals.length > 0 && (
                  <div className="mt-3 flex items-start gap-2 rounded-xl border border-indigo-100 bg-indigo-50/40 px-3 py-2 text-xs text-indigo-950">
                    <Target className="mt-0.5 h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                    <div>
                      <strong className="font-bold">{t.guidelines.goalsHeading}</strong>{" "}
                      {goals.join(" · ")}
                    </div>
                  </div>
                )}

                {/* Monitoring + Jump to Lab Matrix */}
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50/80 px-3 py-2 text-xs">
                  <div className="text-slate-700">
                    <strong className="text-slate-900">{t.guidelines.monitoringLabel}</strong>{" "}
                    {guide.monitoring_anchors_es.join(" · ")}
                  </div>
                  {onJumpToExam && guide.related_exam_ids.length > 0 && (
                    <button
                      type="button"
                      onClick={() => onJumpToExam(guide.related_exam_ids[0])}
                      className="inline-flex shrink-0 items-center gap-1 rounded-lg bg-teal-50 px-2.5 py-1 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100"
                    >
                      <FlaskConical className="h-3 w-3" aria-hidden="true" />
                      {t.guidelines.jumpToLabs}
                    </button>
                  )}
                </div>

                {/* Local Country Adaptation Block (ACTIVE by default!) */}
                {showLocalDelta && (
                  <div className="mt-3 rounded-xl border border-teal-300 bg-teal-50/60 p-3.5 text-xs text-teal-950">
                    {loading && !delta ? (
                      <div className="flex items-center gap-2 text-teal-900">
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        {t.guidelines.loadingLocal} ({localCountryIso2})…
                      </div>
                    ) : delta ? (
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-1.5 font-extrabold text-teal-950">
                            <Landmark className="h-4 w-4 text-teal-700" aria-hidden="true" />
                            <span>
                              {t.guidelines.localAdaptPrefix} ({delta.country_name_es}): {delta.authority_name_es}
                            </span>
                          </div>
                          <a
                            href={delta.official_portal_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-bold text-teal-900 underline hover:text-teal-950"
                          >
                            {t.guidelines.officialPortal}
                            <ExternalLink className="h-3 w-3" aria-hidden="true" />
                          </a>
                        </div>
                        <div className="font-bold text-teal-900">{delta.program_label_es}</div>
                        <p className="leading-relaxed">
                          <strong>{t.guidelines.formularyLabel}</strong> {delta.formulary_alignment_es}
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
                    {t.guidelines.editorialReview} {guide.last_clinical_review_iso} ·{" "}
                    {guide.license_class === "public_domain_cc0"
                      ? t.guidelines.cc0Label
                      : t.guidelines.origSynthLabel}
                  </span>
                  <span>{t.guidelines.disclaimerFoot}</span>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
