"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { getGuidelinesCatalog } from "@/lib/api";
import { useLocale } from "@/lib/i18n/LocaleContext";
import type {
  ClinicalGuidelineLocalDelta,
  ClinicalGuidelineRef,
  DrugGuidelineMatchItem,
  ExploratoryAlternativeItem,
  ExploratorySelectableDrug,
  TreatmentLineStep,
  ViewMode,
} from "@/lib/types";
import {
  AlertTriangle,
  ArrowRightLeft,
  Award,
  BookOpenCheck,
  Check,
  CheckCircle2,
  ChevronDown,
  Compass,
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
  Plus,
  PlusCircle,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Target,
  X,
} from "lucide-react";

type ExploratoryScenarioFilter = "all" | "unavailable" | "intolerance" | "contraindication" | "add_on_control";

interface ActiveDrugSummaryItem {
  inn_en: string;
  inn_es: string;
  input_query: string;
}

interface SelectedExploratoryChoice {
  queryValue: string;
  labelEs: string;
  sourceGuideTitle: string;
}

interface ClinicalGuidelinesPanelProps {
  matchedGuidelines: ClinicalGuidelineRef[];
  drugGuidelineMatches?: DrugGuidelineMatchItem[];
  activeDrugsSummary?: ActiveDrugSummaryItem[];
  currentMedications?: string[];
  maxMedications?: number;
  viewMode?: ViewMode;
  defaultCountryIso2: string;
  defaultCountryNameEs: string;
  onJumpToExam?: (examId: string) => void;
  onTestAlternativeDrug?: (drugName: string) => void;
  onIntegrateExploratoryDrugs?: (
    drugsToAdd: string[],
    options: { runImmediately: boolean; replaceMedication?: string | null },
  ) => void;
  defaultShowAll?: boolean;
}

const SCENARIO_LABELS_ES: Record<ExploratoryScenarioFilter, string> = {
  all: "Todos los motivos",
  unavailable: "Sin stock / no disponible",
  intolerance: "Efecto adverso / intolerancia",
  contraindication: "Contraindicado / perfil",
  add_on_control: "Complemento de control",
};

const SCENARIO_CHIP_SHORT_ES: Record<Exclude<ExploratoryScenarioFilter, "all">, string> = {
  unavailable: "Sin stock",
  intolerance: "Efecto adverso",
  contraindication: "Contraindicado",
  add_on_control: "Complemento",
};

const SCENARIO_CONTEXT_DESC_ES: Record<ExploratoryScenarioFilter, string> = {
  all: "Mostrando alternativas MBE útiles si falta en stock, genera efecto adverso, está contraindicado o requiere apoyo terapéutico.",
  unavailable: "Opciones con evidencia oficial para mantener control terapéutico cuando el fármaco habitual no está disponible en stock o farmacia.",
  intolerance: "Alternativas respaldadas por guías para valorar sustitución ante efectos adversos o mala tolerancia clínica.",
  contraindication: "Opciones con perfil de seguridad diferenciado ante contraindicación, comorbilidades, embarazo, función renal/hepática o farmacogenética.",
  add_on_control: "Fármacos complementarios con respaldo de guías para potenciar el control clínico cuando un agente no basta.",
};

const CERTAINTY_BADGE: Record<
  ExploratoryAlternativeItem["evidence_certainty_tier"],
  { label: string; style: string }
> = {
  high: { label: "Evidencia alta", style: "bg-emerald-100 text-emerald-950 ring-emerald-300" },
  moderate: { label: "Evidencia moderada", style: "bg-sky-100 text-sky-950 ring-sky-300" },
  conditional: { label: "Condicional / 2.ª línea", style: "bg-amber-100 text-amber-950 ring-amber-300" },
  limited: { label: "Evidencia limitada", style: "bg-slate-100 text-slate-800 ring-slate-300" },
};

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
  activeDrugsSummary = [],
  currentMedications = [],
  maxMedications = 18,
  viewMode = "professional",
  defaultCountryIso2,
  defaultCountryNameEs,
  onJumpToExam,
  onTestAlternativeDrug,
  onIntegrateExploratoryDrugs,
  defaultShowAll = false,
}: ClinicalGuidelinesPanelProps) {
  const { locale, t } = useLocale();
  const isPro = viewMode === "professional";
  // Local country adaptation is ACTIVE by default so users see local formulary/access right away!
  const [showLocalDelta, setShowLocalDelta] = useState<boolean>(true);
  const [localCountryIso2, setLocalCountryIso2] = useState<string>(defaultCountryIso2 || "CL");
  const [showAllCatalog, setShowAllCatalog] = useState<boolean>(defaultShowAll);
  const [exploratoryOpenAll, setExploratoryOpenAll] = useState<boolean>(false);
  const [expandedExploratoryIds, setExpandedExploratoryIds] = useState<Record<string, boolean>>({});
  const [selectedDrugFocus, setSelectedDrugFocus] = useState<string>("all");
  const [scenarioFilter, setScenarioFilter] = useState<ExploratoryScenarioFilter>("all");
  const [selectedExploratory, setSelectedExploratory] = useState<SelectedExploratoryChoice[]>([]);
  const [cardQuickChoice, setCardQuickChoice] = useState<Record<string, string>>({});
  const [replaceTarget, setReplaceTarget] = useState<string>("");
  const [copiedGuideId, setCopiedGuideId] = useState<string | null>(null);
  const [copiedAltId, setCopiedAltId] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState<string>("");

  const [catalogCache, setCatalogCache] = useState<Record<string, ClinicalGuidelineRef[]>>({});
  const [supportedCountriesCache, setSupportedCountriesCache] = useState<
    Array<{ iso2: string; label: string }>
  >([]);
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
      if (res.supported_local_countries && res.supported_local_countries.length > 0) {
        setSupportedCountriesCache(
          res.supported_local_countries.map((c) => ({
            iso2: c.iso2,
            label: `${c.name_es} · ${c.authority_short_es}`,
          })),
        );
      }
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

  const normalizedActiveDrugs = useMemo(() => {
    const seen = new Set<string>();
    const list: Array<{ inn_en: string; displayName: string; input_query: string }> = [];
    const source =
      activeDrugsSummary.length > 0
        ? activeDrugsSummary.map((d) => ({
            inn_en: d.inn_en.toLowerCase().trim(),
            displayName: d.inn_es.split(" (")[0].trim(),
            input_query: d.input_query,
          }))
        : drugGuidelineMatches.map((m) => ({
            inn_en: m.drug_inn_en.toLowerCase().trim(),
            displayName: m.drug_display_es.split(" (")[0].trim(),
            input_query: m.drug_display_es,
          }));

    for (const item of source) {
      if (!item.inn_en || seen.has(item.inn_en)) continue;
      seen.add(item.inn_en);
      list.push(item);
    }
    return list;
  }, [activeDrugsSummary, drugGuidelineMatches]);

  useEffect(() => {
    if (
      selectedDrugFocus !== "all" &&
      !normalizedActiveDrugs.some((d) => d.inn_en === selectedDrugFocus)
    ) {
      setSelectedDrugFocus("all");
    }
  }, [normalizedActiveDrugs, selectedDrugFocus]);

  const focusedDrugObj = useMemo(
    () =>
      selectedDrugFocus === "all"
        ? null
        : normalizedActiveDrugs.find((d) => d.inn_en === selectedDrugFocus) || null,
    [normalizedActiveDrugs, selectedDrugFocus],
  );

  const focusedCurrentMedMatch = useMemo(() => {
    if (!focusedDrugObj || currentMedications.length === 0) return "";
    const qLow = focusedDrugObj.input_query.trim().toLowerCase();
    const dispLow = focusedDrugObj.displayName.trim().toLowerCase();
    const exactQuery = currentMedications.find((m) => m.trim().toLowerCase() === qLow);
    if (exactQuery) return exactQuery;
    const exactDisp = currentMedications.find((m) => m.trim().toLowerCase() === dispLow);
    if (exactDisp) return exactDisp;
    const partial = currentMedications.find((m) => m.trim().toLowerCase().includes(dispLow));
    return partial || "";
  }, [focusedDrugObj, currentMedications]);

  const baseGuidelines = useMemo(() => {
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
              exploratory_alternatives: hit.exploratory_alternatives?.length
                ? hit.exploratory_alternatives
                : g.exploratory_alternatives,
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

  const altMatchesDrugInn = (
    guide: ClinicalGuidelineRef,
    alt: ExploratoryAlternativeItem,
    innEn: string,
  ): boolean => {
    if (innEn === "all") return true;
    if (alt.linked_active_drugs_en && alt.linked_active_drugs_en.length > 0) {
      return alt.linked_active_drugs_en.some((x) => x.toLowerCase() === innEn);
    }
    const drug = normalizedActiveDrugs.find((d) => d.inn_en === innEn);
    if (!drug) return false;
    const dispLow = drug.displayName.toLowerCase();
    return (guide.matched_drugs_es || []).some((md) => md.split(" (")[0].trim().toLowerCase() === dispLow);
  };

  const mbeStats = useMemo(() => {
    const allUniqueIds = new Set<string>();
    const drugIdSets: Record<string, Set<string>> = {};
    for (const d of normalizedActiveDrugs) {
      drugIdSets[d.inn_en] = new Set<string>();
    }
    const scenarioIdSets: Record<ExploratoryScenarioFilter, Set<string>> = {
      all: new Set<string>(),
      unavailable: new Set<string>(),
      intolerance: new Set<string>(),
      contraindication: new Set<string>(),
      add_on_control: new Set<string>(),
    };

    for (const guide of baseGuidelines) {
      for (const alt of guide.exploratory_alternatives || []) {
        allUniqueIds.add(alt.option_id);
        for (const d of normalizedActiveDrugs) {
          if (altMatchesDrugInn(guide, alt, d.inn_en)) {
            drugIdSets[d.inn_en].add(alt.option_id);
          }
        }
        if (altMatchesDrugInn(guide, alt, selectedDrugFocus)) {
          scenarioIdSets.all.add(alt.option_id);
          for (const sc of alt.scenario_codes) {
            if (scenarioIdSets[sc]) {
              scenarioIdSets[sc].add(alt.option_id);
            }
          }
        }
      }
    }

    const byDrugInn: Record<string, number> = {};
    for (const d of normalizedActiveDrugs) {
      byDrugInn[d.inn_en] = drugIdSets[d.inn_en].size;
    }

    const byScenario: Record<ExploratoryScenarioFilter, number> = {
      all: scenarioIdSets.all.size,
      unavailable: scenarioIdSets.unavailable.size,
      intolerance: scenarioIdSets.intolerance.size,
      contraindication: scenarioIdSets.contraindication.size,
      add_on_control: scenarioIdSets.add_on_control.size,
    };

    return {
      totalOptions: allUniqueIds.size,
      byDrugInn,
      byScenario,
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [baseGuidelines, normalizedActiveDrugs, selectedDrugFocus]);

  const displayedGuidelines = useMemo(() => {
    if (selectedDrugFocus === "all" || !focusedDrugObj) {
      return baseGuidelines;
    }
    const dispLow = focusedDrugObj.displayName.toLowerCase();
    return baseGuidelines.filter((guide) => {
      const hasMbeForDrug = (guide.exploratory_alternatives || []).some((alt) =>
        altMatchesDrugInn(guide, alt, selectedDrugFocus),
      );
      const hasMatchedDrug = (guide.matched_drugs_es || []).some(
        (md) => md.split(" (")[0].trim().toLowerCase() === dispLow,
      );
      return hasMbeForDrug || hasMatchedDrug;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [baseGuidelines, selectedDrugFocus, focusedDrugObj]);

  const handleSelectDrugFocus = (innEn: string) => {
    setSelectedDrugFocus(innEn);
    if (innEn !== "all") {
      setExploratoryOpenAll(true);
      if (scenarioFilter !== "all") {
        // Keep the clinical motive filter if the newly focused drug has options under it; otherwise reset cleanly to "all".
        const hasSameScenario = baseGuidelines.some((guide) =>
          (guide.exploratory_alternatives || []).some(
            (alt) => altMatchesDrugInn(guide, alt, innEn) && alt.scenario_codes.includes(scenarioFilter),
          ),
        );
        if (!hasSameScenario) {
          setScenarioFilter("all");
        }
      }
    } else if (selectedExploratory.length === 0) {
      setReplaceTarget("");
    }
  };

  const handleSelectScenario = (sc: ExploratoryScenarioFilter) => {
    setScenarioFilter(sc);
    setExploratoryOpenAll(true);
  };

  const countryOptions = useMemo(() => {
    const baseList = supportedCountriesCache.length > 0 ? supportedCountriesCache : LOCAL_COUNTRY_OPTIONS;
    const exists = baseList.some((o) => o.iso2 === defaultCountryIso2.toUpperCase());
    if (exists || !defaultCountryIso2) return baseList;
    return [
      {
        iso2: defaultCountryIso2.toUpperCase(),
        label: `${defaultCountryNameEs} · ${t.guidelines.heartsFallbackLabel}`,
      },
      ...baseList,
    ];
  }, [supportedCountriesCache, defaultCountryIso2, defaultCountryNameEs, t.guidelines.heartsFallbackLabel]);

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

  const copyExploratoryQuestion = async (guide: ClinicalGuidelineRef, alt: ExploratoryAlternativeItem) => {
    const text = `Consulta para mi médico (${guide.title_es}):\nSi no está disponible o no tolero el medicamento habitual (${alt.when_absent_or_needed_es.toLowerCase()}), ¿podría evaluarse ${alt.drug_or_class_es} para mi caso? (Ref. ${alt.evidence_grade_es} · Concomitant Pascal No-SaMD).`;
    try {
      await navigator.clipboard.writeText(text);
      setCopiedAltId(alt.option_id);
      setTimeout(() => setCopiedAltId((cur) => (cur === alt.option_id ? null : cur)), 2200);
    } catch {
      /* clipboard blocked */
    }
  };

  const toggleExploratoryForGuide = (guidelineId: string) => {
    setExpandedExploratoryIds((prev) => ({ ...prev, [guidelineId]: !prev[guidelineId] }));
  };

  const currentMedsLower = useMemo(
    () => new Set(currentMedications.map((m) => m.trim().toLowerCase())),
    [currentMedications],
  );

  const selectedLowerSet = useMemo(
    () => new Set(selectedExploratory.map((s) => s.queryValue.toLowerCase())),
    [selectedExploratory],
  );

  const maxAdditionalAllowed = Math.max(0, maxMedications - currentMedications.length + (replaceTarget ? 1 : 0));

  const getSelectableChips = (alt: ExploratoryAlternativeItem): ExploratorySelectableDrug[] => {
    if (alt.selectable_drugs && alt.selectable_drugs.length > 0) {
      return alt.selectable_drugs.map((sd) => ({
        ...sd,
        already_in_regimen:
          sd.already_in_regimen ||
          currentMedsLower.has(sd.query_value.trim().toLowerCase()) ||
          currentMedsLower.has(sd.label_es.trim().toLowerCase()),
      }));
    }
    return alt.example_drugs_es.map((ex, idx) => {
      const cleanTok = ex.split(" / ")[0].split(" (")[0].trim();
      return {
        label_es: ex,
        query_value: cleanTok,
        inn_en: alt.example_inns_en[idx] || "",
        already_in_regimen:
          currentMedsLower.has(cleanTok.toLowerCase()) || currentMedsLower.has(ex.trim().toLowerCase()),
      };
    });
  };

  const toggleSelectExploratoryDrug = (queryValue: string, labelEs: string, sourceGuideTitle: string) => {
    const clean = queryValue.trim();
    if (!clean) return;
    const key = clean.toLowerCase();
    const alreadyExists = selectedExploratory.some((item) => item.queryValue.toLowerCase() === key);
    if (!alreadyExists && selectedDrugFocus !== "all" && scenarioFilter !== "add_on_control" && !replaceTarget && focusedCurrentMedMatch) {
      setReplaceTarget(focusedCurrentMedMatch);
    }
    setSelectedExploratory((prev) => {
      const exists = prev.some((item) => item.queryValue.toLowerCase() === key);
      if (exists) {
        return prev.filter((item) => item.queryValue.toLowerCase() !== key);
      }
      if (!defaultShowAll && currentMedications.length + prev.length >= maxMedications && !replaceTarget) {
        return prev;
      }
      return [...prev, { queryValue: clean, labelEs, sourceGuideTitle }];
    });
  };

  const handleCommitExploratorySelection = (runImmediately: boolean) => {
    if (!onIntegrateExploratoryDrugs || selectedExploratory.length === 0) return;
    const values = selectedExploratory.map((s) => s.queryValue);
    onIntegrateExploratoryDrugs(values, {
      runImmediately,
      replaceMedication: replaceTarget || null,
    });
    setSelectedExploratory([]);
    setReplaceTarget("");
  };

  // STRICT 3-LENS SAFETY HARD SPLIT:
  // Patient and Caregiver lenses NEVER mount treatment ladders, recommendation grades, MBE exploratory consoles,
  // or drug-substitution controls in the DOM — showing only anti-nocebo summaries, doctor questions & lab jumps!
  if (!isPro) {
    const patientGuides = displayedGuidelines;
    return (
      <section
        aria-label="Guía educativa y preguntas para conversar con tu médico"
        className="space-y-4"
      >
        {drugGuidelineMatches.length > 0 && (
          <div className="rounded-2xl border border-teal-200 bg-gradient-to-br from-teal-50/70 via-white to-sky-50/40 p-4 shadow-xs sm:p-5">
            <div className="inline-flex items-center gap-1.5 rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-bold text-white">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
              {locale === "en"
                ? "How your medicines work (plain summary)"
                : locale === "pt"
                  ? "Para que servem seus medicamentos (resumo simples)"
                  : "Para qué se suelen usar tus medicamentos (lenguaje claro)"}
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
              {locale === "en"
                ? "General educational reference — Pascal never assumes your diagnosis and never replaces your clinician."
                : locale === "pt"
                  ? "Referência educativa geral — o Pascal não deduz diagnósticos nem substitui seu médico."
                  : "Referencia educativa general — Pascal nunca deduce tu diagnóstico ni reemplaza a tu médico. Nunca suspendas ni cambies un medicamento por tu cuenta."}
            </p>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {drugGuidelineMatches.map((m) => (
                <div
                  key={`pat-dgm-${m.drug_inn_en}`}
                  className="rounded-xl border border-teal-200/80 bg-white p-3.5 shadow-2xs"
                >
                  <div className="flex items-center gap-1.5">
                    {m.product_category === "supplement" ? (
                      <Leaf className="h-4 w-4 shrink-0 text-emerald-700" aria-hidden="true" />
                    ) : (
                      <Pill className="h-4 w-4 shrink-0 text-teal-800" aria-hidden="true" />
                    )}
                    <h3 className="text-sm font-extrabold text-slate-950">{m.drug_display_es}</h3>
                  </div>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{m.patient_plain_es}</p>
                  {m.multi_indication_ambiguity && m.indication_uncertainty_note_es && (
                    <p className="mt-2 rounded-lg bg-sky-50 px-2.5 py-1.5 text-[11px] text-sky-950 ring-1 ring-sky-200">
                      {m.indication_uncertainty_note_es}
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="space-y-3">
          {loading && patientGuides.length === 0 ? (
            <div className="flex items-center gap-2 rounded-2xl border border-slate-200 bg-white p-5 text-sm text-slate-600">
              <Loader2 className="h-4 w-4 animate-spin text-teal-700" aria-hidden="true" />
              {t.guidelines.loadingLocal}
            </div>
          ) : (
            patientGuides.map((guide) => {
              const delta = localDeltaByGuidelineId[guide.guideline_id] || guide.local_delta || null;
              const questions = guide.patient_questions_es || [];
              return (
                <article
                  key={`pat-guide-${guide.guideline_id}`}
                  className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200">
                        <BookOpenCheck className="h-3 w-3" aria-hidden="true" />
                        {guide.domain_label_es}
                      </span>
                      <h3 className="mt-1.5 text-base font-extrabold text-slate-950">{guide.title_es}</h3>
                    </div>
                    {onJumpToExam && guide.related_exam_ids.length > 0 && (
                      <button
                        type="button"
                        onClick={() => onJumpToExam(guide.related_exam_ids[0])}
                        className="inline-flex items-center gap-1 rounded-xl bg-teal-50 px-3 py-1.5 text-xs font-bold text-teal-900 ring-1 ring-teal-200 hover:bg-teal-100"
                      >
                        <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                        {t.guidelines.jumpToLabs}
                      </button>
                    )}
                  </div>

                  {guide.patient_plain_summary_es && (
                    <p className="mt-2.5 rounded-xl bg-teal-50/50 p-3 text-xs leading-relaxed text-slate-800 sm:text-sm">
                      {guide.patient_plain_summary_es}
                    </p>
                  )}

                  {questions.length > 0 && (
                    <div className="mt-3 rounded-xl border border-indigo-100 bg-indigo-50/40 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="text-xs font-extrabold text-indigo-950">
                          {locale === "en"
                            ? "Helpful questions for your doctor or pharmacist"
                            : locale === "pt"
                              ? "Perguntas úteis para levar ao médico ou farmacêutico"
                              : "Preguntas útiles para llevar a tu próxima consulta"}
                        </div>
                        <button
                          type="button"
                          onClick={() => void copyQuestions(guide)}
                          className="inline-flex items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
                        >
                          {copiedGuideId === guide.guideline_id ? (
                            <>
                              <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                              Copiado
                            </>
                          ) : (
                            <>
                              <Copy className="h-3 w-3" aria-hidden="true" />
                              Copiar preguntas
                            </>
                          )}
                        </button>
                      </div>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-relaxed text-slate-800">
                        {questions.slice(0, 3).map((q, idx) => (
                          <li key={`${guide.guideline_id}-pq-${idx}`}>{q}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {delta && (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700">
                      <span>
                        <strong>{delta.country_name_es}:</strong> {delta.authority_name_es}
                      </span>
                      <a
                        href={delta.official_portal_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 font-bold text-teal-800 underline hover:text-teal-950"
                      >
                        {t.guidelines.officialPortal}
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    </div>
                  )}
                </article>
              );
            })
          )}
        </div>
      </section>
    );
  }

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

                    {m.multi_indication_ambiguity && m.indication_uncertainty_note_es && (
                      <div className="rounded-lg border border-sky-200 bg-sky-50 px-2.5 py-1.5 text-[11px] leading-snug text-sky-950">
                        {m.indication_uncertainty_note_es}
                      </div>
                    )}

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

                  {(m.matched && m.guideline_id) || (mbeStats.byDrugInn[m.drug_inn_en.toLowerCase()] || 0) > 0 ? (
                    <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2">
                      {m.matched && m.guideline_id ? (
                        <a
                          href={`#guideline-${m.guideline_id}`}
                          className="inline-flex items-center gap-1 text-[11px] font-bold text-teal-800 hover:text-teal-950 hover:underline"
                        >
                          {locale === "en"
                            ? "Jump to full treatment ladder ↓"
                            : locale === "pt"
                              ? "Ver escada completa abaixo ↓"
                              : "Ver escalera y guía local ↓"}
                        </a>
                      ) : (
                        <span />
                      )}
                      {(mbeStats.byDrugInn[m.drug_inn_en.toLowerCase()] || 0) > 0 && (
                        <button
                          type="button"
                          onClick={() => {
                            handleSelectDrugFocus(m.drug_inn_en.toLowerCase());
                            document
                              .getElementById("pascal-mbe-console")
                              ?.scrollIntoView({ behavior: "smooth", block: "start" });
                          }}
                          className="inline-flex items-center gap-1 rounded-full bg-violet-100 px-2.5 py-0.5 text-[11px] font-extrabold text-violet-950 ring-1 ring-violet-300 transition hover:bg-violet-200"
                        >
                          <Compass className="h-3 w-3 shrink-0 text-violet-700" aria-hidden="true" />
                          Explorar MBE ({mbeStats.byDrugInn[m.drug_inn_en.toLowerCase()]})
                        </button>
                      )}
                    </div>
                  ) : null}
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

        {/* Exploratory EBM Mode Control Console — Ordered 2-Step Filters: (1) Per-Drug or All + (2) Clinical Motive */}
        <div
          id="pascal-mbe-console"
          className="mt-3 scroll-mt-24 rounded-2xl border-2 border-violet-200 bg-gradient-to-br from-violet-50/85 via-white to-indigo-50/50 p-3.5 sm:p-4"
        >
          <div className="flex flex-wrap items-start justify-between gap-2.5">
            <div className="flex items-start gap-2">
              <Compass className="mt-0.5 h-4 w-4 shrink-0 text-violet-700" aria-hidden="true" />
              <div className="text-xs">
                <div className="font-extrabold text-violet-950">
                  Modo Explorativo (MBE) · Explorador ordenado de alternativas
                </div>
                <p className="mt-0.5 text-[11px] leading-relaxed text-slate-700">
                  Selecciona un <strong>medicamento puntual</strong> (o <strong>Todos</strong>) y el{" "}
                  <strong>motivo clínico</strong> (sin stock, efecto adverso, contraindicado o complemento) para ver
                  alternativas con evidencia oficial y cruce de seguridad con el perfil.
                </p>
              </div>
            </div>
            <button
              type="button"
              aria-pressed={exploratoryOpenAll}
              onClick={() => setExploratoryOpenAll((prev) => !prev)}
              className={`inline-flex min-h-[36px] shrink-0 items-center gap-1.5 rounded-xl px-3.5 py-1.5 text-xs font-extrabold transition ${
                exploratoryOpenAll
                  ? "bg-violet-800 text-white shadow-xs hover:bg-violet-900"
                  : "border border-violet-300 bg-white text-violet-950 hover:bg-violet-100"
              }`}
            >
              <Compass className="h-3.5 w-3.5" aria-hidden="true" />
              {exploratoryOpenAll
                ? `Modo Explorativo abierto (${mbeStats.byScenario[scenarioFilter]}) ✓`
                : `Abrir Modo Explorativo MBE (${mbeStats.totalOptions})`}
            </button>
          </div>

          {/* Step 1: Select Medication to Explore (All or Drug-by-Drug) */}
          {normalizedActiveDrugs.length > 0 && (
            <div className="mt-3 space-y-1.5 border-t border-violet-200/70 pt-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wide text-violet-950">
                  <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-violet-800 text-[10px] font-extrabold text-white">
                    1
                  </span>
                  Medicamento a explorar
                </span>
                {selectedDrugFocus !== "all" && (
                  <button
                    type="button"
                    onClick={() => {
                      setSelectedDrugFocus("all");
                      setScenarioFilter("all");
                      if (selectedExploratory.length === 0) setReplaceTarget("");
                    }}
                    className="text-[11px] font-bold text-violet-800 underline decoration-dotted hover:text-violet-950"
                  >
                    Restablecer a todos
                  </button>
                )}
              </div>
              <div
                className="flex flex-wrap items-center gap-1.5"
                role="group"
                aria-label="Seleccionar medicamento para explorar alternativas MBE"
              >
                <button
                  type="button"
                  aria-pressed={selectedDrugFocus === "all"}
                  onClick={() => handleSelectDrugFocus("all")}
                  className={`inline-flex min-h-[32px] items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold transition ${
                    selectedDrugFocus === "all"
                      ? "bg-violet-900 text-white shadow-2xs"
                      : "bg-white text-slate-800 ring-1 ring-violet-200 hover:bg-violet-100"
                  }`}
                >
                  <Layers className="h-3 w-3 shrink-0" aria-hidden="true" />
                  <span>Todos ({mbeStats.totalOptions})</span>
                </button>
                {normalizedActiveDrugs.map((drug) => {
                  const count = mbeStats.byDrugInn[drug.inn_en] || 0;
                  const active = selectedDrugFocus === drug.inn_en;
                  return (
                    <button
                      key={`mbe-drug-${drug.inn_en}`}
                      type="button"
                      aria-pressed={active}
                      onClick={() => handleSelectDrugFocus(drug.inn_en)}
                      className={`inline-flex min-h-[32px] items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold transition ${
                        active
                          ? "bg-teal-800 text-white shadow-2xs ring-2 ring-teal-300"
                          : count > 0
                            ? "bg-white text-slate-800 ring-1 ring-slate-300 hover:border-teal-400 hover:bg-teal-50 hover:text-teal-950"
                            : "bg-slate-50 text-slate-500 ring-1 ring-slate-200 hover:bg-slate-100"
                      }`}
                    >
                      <Pill className="h-3 w-3 shrink-0" aria-hidden="true" />
                      <span>{drug.displayName}</span>
                      <span
                        className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                          active
                            ? "bg-teal-950/60 text-amber-200"
                            : count > 0
                              ? "bg-violet-100 text-violet-900"
                              : "bg-slate-200/80 text-slate-600"
                        }`}
                      >
                        {count}
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          {/* Step 2: Select Clinical Motive (Stockout / Adverse Effect / Contraindication / Add-on) */}
          <div className="mt-2.5 space-y-1.5 border-t border-violet-200/60 pt-2.5">
            <span className="inline-flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wide text-violet-950">
              <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-violet-800 text-[10px] font-extrabold text-white">
                {normalizedActiveDrugs.length > 0 ? "2" : "1"}
              </span>
              Motivo clínico {focusedDrugObj ? `para ${focusedDrugObj.displayName}` : "(esquema completo)"}
            </span>
            <div
              className="flex flex-wrap items-center gap-1.5"
              role="group"
              aria-label="Filtrar alternativas MBE por motivo clínico"
            >
              {(["all", "unavailable", "intolerance", "contraindication", "add_on_control"] as const).map(
                (sc) => {
                  const active = scenarioFilter === sc;
                  const count = mbeStats.byScenario[sc];
                  return (
                    <button
                      key={`sc-${sc}`}
                      type="button"
                      aria-pressed={active}
                      onClick={() => handleSelectScenario(sc)}
                      className={`inline-flex min-h-[30px] items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                        active
                          ? "bg-violet-800 text-white shadow-2xs"
                          : count > 0
                            ? "bg-white text-slate-700 ring-1 ring-violet-200 hover:bg-violet-100"
                            : "bg-slate-50 text-slate-400 ring-1 ring-slate-200 hover:bg-slate-100 hover:text-slate-600"
                      }`}
                    >
                      <span>{SCENARIO_LABELS_ES[sc]}</span>
                      <span
                        className={`rounded-full px-1.5 py-0.5 text-[10px] font-extrabold ${
                          active
                            ? "bg-violet-950/60 text-violet-100"
                            : count > 0
                              ? "bg-slate-100 text-slate-700"
                              : "bg-slate-200/70 text-slate-500"
                        }`}
                      >
                        {count}
                      </span>
                    </button>
                  );
                },
              )}
            </div>
          </div>

          {/* Contextual Clinical Focus Banner when inspecting a single medication */}
          {focusedDrugObj && (
            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-teal-300 bg-teal-50/80 px-3 py-2 text-xs text-teal-950">
              <div className="space-y-0.5">
                <div className="flex flex-wrap items-center gap-1.5 font-extrabold">
                  <Pill className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                  <span>
                    Enfoque activo: {focusedDrugObj.displayName}
                    {scenarioFilter !== "all" ? ` · ${SCENARIO_LABELS_ES[scenarioFilter]}` : ""}
                  </span>
                  <span className="rounded-full bg-teal-800 px-2 py-0.5 text-[10px] font-extrabold text-white">
                    {mbeStats.byScenario[scenarioFilter]}{" "}
                    {mbeStats.byScenario[scenarioFilter] === 1 ? "alternativa MBE" : "alternativas MBE"}
                  </span>
                </div>
                <p className="text-[11px] leading-relaxed text-teal-900">
                  {SCENARIO_CONTEXT_DESC_ES[scenarioFilter]}
                  {focusedCurrentMedMatch && scenarioFilter !== "add_on_control"
                    ? ` Al tocar una opción, podrás reemplazar «${focusedCurrentMedMatch}» o sumarla al esquema.`
                    : ""}
                </p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setSelectedDrugFocus("all");
                  setScenarioFilter("all");
                  if (selectedExploratory.length === 0) setReplaceTarget("");
                }}
                className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-teal-400 bg-white px-2.5 py-1.5 text-[11px] font-extrabold text-teal-950 transition hover:bg-teal-100"
              >
                Ver todos los medicamentos
              </button>
            </div>
          )}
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
          {focusedDrugObj ? (
            <>
              <h3 className="mt-2 text-sm font-bold text-slate-900">
                Sin alternativas MBE específicas en las 13 guías núcleo para {focusedDrugObj.displayName}
              </h3>
              <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
                Este principio activo o suplemento no tiene una alternativa exploratoria estructurada en las guías
                cargadas para esta consulta. Puedes revisar el esquema completo o cambiar de medicamento arriba.
              </p>
              <button
                type="button"
                onClick={() => {
                  setSelectedDrugFocus("all");
                  setScenarioFilter("all");
                }}
                className="mt-3 inline-flex items-center gap-1.5 rounded-xl bg-violet-800 px-3.5 py-2 text-xs font-extrabold text-white hover:bg-violet-900"
              >
                Ver todos los medicamentos ({mbeStats.totalOptions})
              </button>
            </>
          ) : (
            <>
              <h3 className="mt-2 text-sm font-bold text-slate-900">{t.guidelines.emptyTitle}</h3>
              <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">{t.guidelines.emptyDesc}</p>
            </>
          )}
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
            const allExploratory = guide.exploratory_alternatives || [];
            const drugScopedExploratory =
              selectedDrugFocus === "all"
                ? allExploratory
                : allExploratory.filter((alt) => altMatchesDrugInn(guide, alt, selectedDrugFocus));
            const filteredExploratory =
              scenarioFilter === "all"
                ? drugScopedExploratory
                : drugScopedExploratory.filter((alt) => alt.scenario_codes.includes(scenarioFilter));
            const isExploratoryExpanded =
              exploratoryOpenAll ||
              selectedDrugFocus !== "all" ||
              Boolean(expandedExploratoryIds[guide.guideline_id]);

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

                {/* MODO EXPLORATIVO MBE: Alternatives when 1st-line is unavailable / not tolerated / contraindicated */}
                {drugScopedExploratory.length > 0 && (
                  <div className="mt-3 rounded-2xl border border-violet-200 bg-violet-50/40 p-3.5">
                    <button
                      type="button"
                      aria-expanded={isExploratoryExpanded}
                      onClick={() => toggleExploratoryForGuide(guide.guideline_id)}
                      className="flex w-full flex-wrap items-center justify-between gap-2 text-left"
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-full bg-violet-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
                          <Compass className="h-3 w-3 shrink-0" aria-hidden="true" />
                          Modo Explorativo MBE ({filteredExploratory.length}
                          {filteredExploratory.length !== drugScopedExploratory.length
                            ? `/${drugScopedExploratory.length}`
                            : ""}
                          )
                        </span>
                        <span className="text-xs font-extrabold text-violet-950">
                          {focusedDrugObj
                            ? `Alternativas basadas en evidencia para ${focusedDrugObj.displayName}`
                            : "¿Falta o no se tolera el fármaco principal? Ver alternativas basadas en evidencia"}
                        </span>
                      </div>
                      <ChevronDown
                        className={`h-4 w-4 shrink-0 text-violet-800 transition-transform ${
                          isExploratoryExpanded ? "rotate-180" : ""
                        }`}
                        aria-hidden="true"
                      />
                    </button>

                    {isExploratoryExpanded && (
                      <div className="mt-3 space-y-3 border-t border-violet-200/70 pt-3">
                        <div className="text-[11px] text-violet-950">
                          Referencia bibliográfica para valorar en consulta cuando la 1.ª línea habitual no está
                          disponible, no se tolera o está contraindicada (<strong>No-SaMD</strong> · nunca sustituye la
                          receta médica).
                        </div>

                        {filteredExploratory.length === 0 ? (
                          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-violet-200 bg-white p-3 text-xs text-slate-600">
                            <span>
                              No hay alternativas en esta guía para{" "}
                              <strong>{focusedDrugObj ? focusedDrugObj.displayName : "este esquema"}</strong> bajo el
                              motivo <strong>{SCENARIO_LABELS_ES[scenarioFilter]}</strong>.
                            </span>
                            <button
                              type="button"
                              onClick={() => setScenarioFilter("all")}
                              className="inline-flex shrink-0 items-center rounded-lg bg-violet-100 px-2.5 py-1 text-[11px] font-extrabold text-violet-950 hover:bg-violet-200"
                            >
                              Ver todos los motivos
                            </button>
                          </div>
                        ) : (
                          <div className="grid gap-3 md:grid-cols-2">
                            {filteredExploratory.map((alt) => {
                              const cert = CERTAINTY_BADGE[alt.evidence_certainty_tier] || CERTAINTY_BADGE.moderate;
                              const selectableChips = getSelectableChips(alt);
                              const availableChips = selectableChips.filter((c) => !c.already_in_regimen);
                              const chosenFromDropdown = cardQuickChoice[alt.option_id];
                              const activeSingleChip =
                                availableChips.find((c) => c.query_value === chosenFromDropdown) ||
                                availableChips[0] ||
                                selectableChips[0];
                              const cleanTestToken = activeSingleChip?.query_value || "";
                              const selectedInThisCard = selectableChips.filter((c) =>
                                selectedLowerSet.has(c.query_value.toLowerCase()),
                              );
                              return (
                                <div
                                  key={alt.option_id}
                                  className={`flex flex-col justify-between rounded-xl border bg-white p-3.5 text-xs shadow-2xs transition ${
                                    selectedInThisCard.length > 0
                                      ? "border-teal-500 ring-1 ring-teal-300"
                                      : "border-violet-200/90"
                                  }`}
                                >
                                  <div className="space-y-2">
                                    {/* Per-Drug Attribution + Scenario Tags (crystal-clear context!) */}
                                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                                      <div className="flex flex-wrap items-center gap-1">
                                        {selectedDrugFocus === "all" &&
                                          alt.linked_active_drugs_es &&
                                          alt.linked_active_drugs_es.length > 0 && (
                                            <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2 py-0.5 text-[10px] font-extrabold text-teal-900 ring-1 ring-teal-300">
                                              <Pill className="h-2.5 w-2.5 shrink-0 text-teal-700" aria-hidden="true" />
                                              Para: {alt.linked_active_drugs_es.join(" · ")}
                                            </span>
                                          )}
                                        {alt.scenario_codes.map((sc) => (
                                          <span
                                            key={`${alt.option_id}-stag-${sc}`}
                                            className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-bold ${
                                              scenarioFilter === sc
                                                ? "bg-violet-800 text-white"
                                                : "bg-violet-50 text-violet-900 ring-1 ring-violet-200"
                                            }`}
                                          >
                                            {SCENARIO_CHIP_SHORT_ES[sc]}
                                          </span>
                                        ))}
                                      </div>
                                      <a
                                        href={alt.official_source_url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        title={t.guidelines.officialSource}
                                        className="inline-flex shrink-0 items-center gap-0.5 text-[10px] font-bold text-indigo-800 hover:underline"
                                      >
                                        Fuente
                                        <ExternalLink className="h-2.5 w-2.5" aria-hidden="true" />
                                      </a>
                                    </div>

                                    {/* Evidence Certainty & Official Grade Badges */}
                                    <div className="flex flex-wrap items-center gap-1">
                                      <span
                                        className={`inline-flex items-center rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${cert.style}`}
                                      >
                                        {cert.label}
                                      </span>
                                      <span
                                        title={alt.evidence_scale_note_es}
                                        className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white"
                                      >
                                        <Award className="h-2.5 w-2.5 text-amber-300" aria-hidden="true" />
                                        {alt.evidence_grade_es}
                                      </span>
                                    </div>

                                    {/* When absent / trigger scenario */}
                                    <div className="rounded-lg bg-violet-50 px-2.5 py-1.5 text-[11px] font-semibold text-violet-950">
                                      <span className="font-extrabold">Cuándo se valora:</span>{" "}
                                      {alt.when_absent_or_needed_es}
                                    </div>

                                    {/* Drug / Class Name + Interactive Selectable Drug Chips */}
                                    <div>
                                      <h4 className="text-sm font-extrabold text-slate-950">{alt.drug_or_class_es}</h4>
                                      {selectableChips.length > 0 && (
                                        <div className="mt-1.5 space-y-1">
                                          <div className="text-[10px] font-bold text-violet-900">
                                            {locale === "en"
                                              ? "Tap to select and add to your analysis:"
                                              : locale === "pt"
                                                ? "Toque para selecionar e integrar à análise:"
                                                : "Toca una o más opciones para agregarlas a tu análisis:"}
                                          </div>
                                          <div className="flex flex-wrap gap-1.5">
                                            {selectableChips.map((chip) => {
                                              const isSelected = selectedLowerSet.has(chip.query_value.toLowerCase());
                                              if (chip.already_in_regimen) {
                                                return (
                                                  <span
                                                    key={`${alt.option_id}-chip-${chip.query_value}`}
                                                    className="inline-flex min-h-[28px] items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-300"
                                                  >
                                                    <CheckCircle2 className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                                                    {chip.label_es}
                                                    <span className="text-[10px] font-semibold text-teal-700">(en tu lista)</span>
                                                  </span>
                                                );
                                              }
                                              const chipSafety = chip.chip_safety_status;
                                              const chipTip =
                                                chip.chip_safety_reasons_es && chip.chip_safety_reasons_es.length > 0
                                                  ? chip.chip_safety_reasons_es.join(" · ")
                                                  : undefined;
                                              const safetyRing =
                                                !isSelected && chipSafety === "avoid"
                                                  ? "bg-rose-50 text-rose-950 ring-1 ring-rose-300 hover:bg-rose-100"
                                                  : !isSelected && chipSafety === "caution"
                                                    ? "bg-amber-50 text-amber-950 ring-1 ring-amber-300 hover:bg-amber-100"
                                                    : !isSelected && chipSafety === "compatible"
                                                      ? "bg-emerald-50/70 text-emerald-950 ring-1 ring-emerald-300 hover:bg-emerald-100"
                                                      : "bg-slate-100 text-slate-900 ring-1 ring-slate-300 hover:bg-teal-50 hover:text-teal-950 hover:ring-teal-400";
                                              return (
                                                <button
                                                  key={`${alt.option_id}-chip-${chip.query_value}`}
                                                  type="button"
                                                  aria-pressed={isSelected}
                                                  title={chipTip}
                                                  onClick={() =>
                                                    toggleSelectExploratoryDrug(
                                                      chip.query_value,
                                                      chip.label_es,
                                                      guide.title_es,
                                                    )
                                                  }
                                                  className={`inline-flex min-h-[30px] items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold transition ${
                                                    isSelected
                                                      ? "bg-teal-800 text-white ring-2 ring-teal-400 shadow-2xs"
                                                      : safetyRing
                                                  }`}
                                                >
                                                  {isSelected ? (
                                                    <Check className="h-3 w-3 shrink-0 text-amber-300" aria-hidden="true" />
                                                  ) : chipSafety === "avoid" ? (
                                                    <ShieldAlert className="h-3 w-3 shrink-0 text-rose-700" aria-hidden="true" />
                                                  ) : chipSafety === "caution" ? (
                                                    <AlertTriangle className="h-3 w-3 shrink-0 text-amber-700" aria-hidden="true" />
                                                  ) : (
                                                    <Plus className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                                                  )}
                                                  {chip.label_es}
                                                  {chip.public_formulary_friendly && !isSelected && (
                                                    <span className="ml-0.5 rounded bg-white/80 px-1 text-[9px] font-extrabold text-teal-800">
                                                      Público
                                                    </span>
                                                  )}
                                                </button>
                                              );
                                            })}
                                          </div>
                                        </div>
                                      )}
                                    </div>

                                    {/* Live Profile & DDI Safety Cross-Check Banner */}
                                    {alt.profile_safety_status === "caution_in_profile" && (
                                      <div className="rounded-lg border border-rose-300 bg-rose-50 px-2.5 py-2 text-[11px] text-rose-950">
                                        <div className="flex items-center gap-1 font-extrabold">
                                          <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-rose-700" aria-hidden="true" />
                                          Precaución detectada en tu perfil actual:
                                        </div>
                                        <ul className="mt-1 list-disc space-y-0.5 pl-4">
                                          {alt.profile_safety_notes_es.map((note, idx) => (
                                            <li key={`${alt.option_id}-sn-${idx}`}>{note}</li>
                                          ))}
                                        </ul>
                                      </div>
                                    )}
                                    {alt.profile_safety_status === "compatible_basic" && (
                                      <div className="flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/80 px-2.5 py-1.5 text-[11px] font-semibold text-emerald-950">
                                        <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-emerald-700" aria-hidden="true" />
                                        <span>{alt.profile_safety_notes_es[0]}</span>
                                      </div>
                                    )}
                                    {alt.profile_safety_status === "already_active" && (
                                      <div className="flex items-center gap-1.5 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1.5 text-[11px] font-bold text-teal-950">
                                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                                        <span>Ya presente en tu consulta actual.</span>
                                      </div>
                                    )}

                                    {/* Honest EBM Benefit Comparison vs 1st-Line */}
                                    <div className="rounded-lg bg-slate-50 px-2.5 py-2 text-[11px] leading-relaxed text-slate-800 ring-1 ring-slate-200/70">
                                      <strong className="text-slate-950">Balance frente a 1.ª línea:</strong>{" "}
                                      {alt.benefit_vs_first_line_es}
                                    </div>

                                    {/* Dual Lens: Patient Plain vs Clinical Usage Recommendations */}
                                    {!isPro && (
                                      <p className="rounded-lg bg-teal-50/70 px-2.5 py-2 text-xs leading-relaxed text-teal-950 ring-1 ring-teal-200/70">
                                        {alt.patient_plain_es}
                                      </p>
                                    )}

                                    <div className="space-y-1.5">
                                      <div className="text-[11px] font-extrabold text-slate-900">
                                        Recomendaciones prácticas de uso:
                                      </div>
                                      <ul className="list-disc space-y-1 pl-4 text-[11px] leading-relaxed text-slate-700">
                                        {alt.usage_recommendations_es.map((rec, idx) => (
                                          <li key={`${alt.option_id}-u-${idx}`}>{rec}</li>
                                        ))}
                                      </ul>
                                    </div>

                                    <div className="space-y-1 rounded-lg border border-amber-200/80 bg-amber-50/40 px-2.5 py-2">
                                      <div className="flex items-center gap-1 text-[11px] font-extrabold text-amber-950">
                                        <AlertTriangle className="h-3 w-3 text-amber-700" aria-hidden="true" />
                                        Precauciones y seguimiento:
                                      </div>
                                      <ul className="list-disc space-y-0.5 pl-4 text-[11px] leading-relaxed text-slate-800">
                                        {alt.cautions_and_monitoring_es.map((c, idx) => (
                                          <li key={`${alt.option_id}-c-${idx}`}>{c}</li>
                                        ))}
                                      </ul>
                                    </div>
                                  </div>

                                  {/* Action Footer: Pick ANY drug from this pool OR Integrate Selected Chips + Copy Note */}
                                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-2.5">
                                    {onIntegrateExploratoryDrugs && availableChips.length > 0 ? (
                                      <div className="flex flex-wrap items-center gap-1.5">
                                        {selectedInThisCard.length === 0 && availableChips.length > 1 && (
                                          <select
                                            aria-label={`Elegir medicamento de ${alt.drug_or_class_es}`}
                                            value={activeSingleChip?.query_value || ""}
                                            onChange={(e) =>
                                              setCardQuickChoice((prev) => ({
                                                ...prev,
                                                [alt.option_id]: e.target.value,
                                              }))
                                            }
                                            className="min-h-[32px] max-w-[170px] rounded-lg border border-teal-300 bg-teal-50/70 px-2 py-1 text-[11px] font-bold text-teal-950 focus:border-teal-600 focus:outline-none"
                                          >
                                            {availableChips.map((chip) => (
                                              <option key={`${alt.option_id}-opt-${chip.query_value}`} value={chip.query_value}>
                                                {chip.label_es}
                                              </option>
                                            ))}
                                          </select>
                                        )}
                                        <button
                                          type="button"
                                          onClick={() => {
                                            const targets =
                                              selectedInThisCard.length > 0
                                                ? selectedInThisCard.map((c) => c.query_value)
                                                : activeSingleChip
                                                  ? [activeSingleChip.query_value]
                                                  : [];
                                            if (targets.length === 0) return;
                                            const shouldReplace =
                                              selectedInThisCard.length > 0 && replaceTarget ? replaceTarget : null;
                                            onIntegrateExploratoryDrugs(targets, {
                                              runImmediately: true,
                                              replaceMedication: shouldReplace,
                                            });
                                            if (selectedInThisCard.length > 0) {
                                              const removedSet = new Set(targets.map((v) => v.toLowerCase()));
                                              setSelectedExploratory((prev) =>
                                                prev.filter((p) => !removedSet.has(p.queryValue.toLowerCase())),
                                              );
                                              if (shouldReplace) setReplaceTarget("");
                                            }
                                          }}
                                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                                        >
                                          <RefreshCw className="h-3 w-3 shrink-0" aria-hidden="true" />
                                          {selectedInThisCard.length > 1
                                            ? replaceTarget
                                              ? `Reemplazar y re-analizar (${selectedInThisCard.length})`
                                              : `Integrar seleccionadas (${selectedInThisCard.length}) y re-analizar`
                                            : selectedInThisCard.length === 1
                                              ? replaceTarget
                                                ? `Reemplazar por ${selectedInThisCard[0].query_value} y re-analizar`
                                                : `Integrar ${selectedInThisCard[0].query_value} y re-analizar`
                                              : `Integrar ${activeSingleChip?.query_value || ""} y re-analizar`}
                                        </button>
                                      </div>
                                    ) : onTestAlternativeDrug && cleanTestToken && !alt.already_in_regimen ? (
                                      <button
                                        type="button"
                                        onClick={() => onTestAlternativeDrug(cleanTestToken)}
                                        className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                                      >
                                        <Sparkles className="h-3 w-3" aria-hidden="true" />
                                        Probar {cleanTestToken} en Pascal (+1)
                                      </button>
                                    ) : defaultShowAll && selectableChips.length > 0 ? (
                                      <div className="flex flex-wrap items-center gap-1.5">
                                        {selectedInThisCard.length === 0 && selectableChips.length > 1 && (
                                          <select
                                            aria-label={`Elegir medicamento de ${alt.drug_or_class_es}`}
                                            value={activeSingleChip?.query_value || ""}
                                            onChange={(e) =>
                                              setCardQuickChoice((prev) => ({
                                                ...prev,
                                                [alt.option_id]: e.target.value,
                                              }))
                                            }
                                            className="min-h-[32px] max-w-[170px] rounded-lg border border-teal-300 bg-teal-50/70 px-2 py-1 text-[11px] font-bold text-teal-950 focus:border-teal-600 focus:outline-none"
                                          >
                                            {selectableChips.map((chip) => (
                                              <option key={`${alt.option_id}-gopt-${chip.query_value}`} value={chip.query_value}>
                                                {chip.label_es}
                                              </option>
                                            ))}
                                          </select>
                                        )}
                                        <Link
                                          href={`/?meds=${encodeURIComponent(
                                            selectedInThisCard.length > 0
                                              ? selectedInThisCard.map((c) => c.query_value).join(",")
                                              : cleanTestToken,
                                          )}`}
                                          className="inline-flex min-h-[32px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                                        >
                                          <Sparkles className="h-3 w-3" aria-hidden="true" />
                                          {selectedInThisCard.length > 1
                                            ? `Analizar (${selectedInThisCard.length}) en Pascal →`
                                            : `Analizar ${
                                                selectedInThisCard.length === 1
                                                  ? selectedInThisCard[0].query_value
                                                  : cleanTestToken
                                              } en Pascal →`}
                                        </Link>
                                      </div>
                                    ) : (
                                      <span className="text-[10px] font-semibold text-slate-500">
                                        {alt.evidence_scale_note_es.slice(0, 72)}…
                                      </span>
                                    )}

                                    <button
                                      type="button"
                                      onClick={() => void copyExploratoryQuestion(guide, alt)}
                                      className="inline-flex min-h-[32px] items-center gap-1 rounded-lg border border-violet-200 bg-violet-50 px-2.5 py-1 text-[11px] font-bold text-violet-950 hover:bg-violet-100"
                                    >
                                      {copiedAltId === alt.option_id ? (
                                        <>
                                          <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                                          ¡Pregunta copiada!
                                        </>
                                      ) : (
                                        <>
                                          <Copy className="h-3 w-3" aria-hidden="true" />
                                          {isPro ? "Copiar nota MBE" : "Copiar pregunta al médico"}
                                        </>
                                      )}
                                    </button>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}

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
                        <div className="flex flex-wrap items-center gap-1.5">
                          <div className="font-bold text-teal-900">{delta.program_label_es}</div>
                          {delta.delta_specificity && (
                            <span className="rounded-full bg-white/80 px-2 py-0.5 text-[10px] font-bold text-teal-900 ring-1 ring-teal-300">
                              {delta.delta_specificity === "domain_curated"
                                ? "Guía nacional específica"
                                : delta.delta_specificity === "country_system_synthesized"
                                  ? "Sistema y formulario nacional"
                                  : "Referencia regional"}
                            </span>
                          )}
                        </div>
                        {delta.formulary_badges && delta.formulary_badges.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-0.5">
                            {delta.formulary_badges.map((fb, fbIdx) => (
                              <span
                                key={`${guide.guideline_id}-fb-${fbIdx}`}
                                className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold ring-1 ${
                                  fb.access_tier === "universal_public"
                                    ? "bg-emerald-100/80 text-emerald-950 ring-emerald-300"
                                    : fb.access_tier === "criteria_prior_auth"
                                      ? "bg-sky-100/80 text-sky-950 ring-sky-300"
                                      : fb.access_tier === "specialist_program"
                                        ? "bg-indigo-100/80 text-indigo-950 ring-indigo-300"
                                        : "bg-amber-100/80 text-amber-950 ring-amber-300"
                                }`}
                              >
                                <span>{fb.drug_or_class_label}:</span>
                                <span className="font-extrabold">{fb.program_tag}</span>
                              </span>
                            ))}
                          </div>
                        )}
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

      {/* STICKY EXPLORATORY SELECTION & INTEGRATION BAR (Multi-Select -> Integrate & Re-Analyze OR Add to Search!) */}
      {selectedExploratory.length > 0 && (
        <div
          role="region"
          aria-label="Opciones exploratorias seleccionadas para integrar"
          className="sticky bottom-16 z-20 rounded-2xl border-2 border-teal-600 bg-white/98 p-3.5 shadow-xl backdrop-blur-md sm:bottom-3 sm:p-4"
        >
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex shrink-0 items-center gap-1 rounded-full bg-teal-800 px-2.5 py-0.5 text-[11px] font-extrabold text-white">
              <Sparkles className="h-3 w-3 text-amber-300" aria-hidden="true" />
              Selección exploratoria ({selectedExploratory.length})
            </span>
            <button
              type="button"
              onClick={() => {
                setSelectedExploratory([]);
                setReplaceTarget("");
              }}
              className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] font-bold text-slate-600 hover:bg-slate-100 hover:text-slate-900"
            >
              <X className="h-3 w-3" aria-hidden="true" />
              Limpiar
            </button>
          </div>
          <p className="mt-1 text-xs font-semibold text-slate-700">
            {onIntegrateExploratoryDrugs
              ? "Intégralas a tu búsqueda actual para re-analizar interacciones, horarios y guías."
              : "Ábrelas juntas en el analizador de Concomitant Pascal."}
          </p>

          {/* Removable selected drug pills */}
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {selectedExploratory.map((item) => (
              <span
                key={`tray-${item.queryValue}`}
                className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-1 text-xs font-extrabold text-teal-950 ring-1 ring-teal-300"
              >
                <Pill className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                {item.labelEs}
                <button
                  type="button"
                  aria-label={`Quitar ${item.labelEs}`}
                  onClick={() =>
                    setSelectedExploratory((prev) =>
                      prev.filter((p) => p.queryValue.toLowerCase() !== item.queryValue.toLowerCase()),
                    )
                  }
                  className="ml-0.5 rounded-full p-0.5 text-teal-800 hover:bg-teal-200/70"
                >
                  <X className="h-3 w-3" aria-hidden="true" />
                </button>
              </span>
            ))}
          </div>

          {/* Optional Replace Absent/Intolerated Drug Selector (when active regimen exists) */}
          {onIntegrateExploratoryDrugs && currentMedications.length > 0 && (
            <div className="mt-2.5 flex flex-wrap items-center gap-2 rounded-xl border border-violet-200/80 bg-violet-50/50 px-2.5 py-2 text-[11px]">
              <label
                htmlFor="pascal-exploratory-replace-select"
                className="inline-flex items-center gap-1 font-extrabold text-violet-950"
              >
                <ArrowRightLeft className="h-3.5 w-3.5 shrink-0 text-violet-700" aria-hidden="true" />
                ¿Reemplazar un medicamento ausente o no tolerado?
              </label>
              <select
                id="pascal-exploratory-replace-select"
                value={replaceTarget}
                onChange={(e) => setReplaceTarget(e.target.value)}
                className="min-w-0 max-w-full flex-1 rounded-lg border border-violet-300 bg-white px-2.5 py-1 text-xs font-bold text-slate-900 focus:border-teal-600 focus:outline-none sm:flex-none"
              >
                <option value="">No reemplazar — solo sumar al esquema actual</option>
                {currentMedications.map((med) => (
                  <option key={`rep-${med}`} value={med}>
                    Reemplazar «{med}»
                  </option>
                ))}
              </select>
              {maxAdditionalAllowed < selectedExploratory.length && (
                <span className="font-bold text-amber-800">
                  (Tope {maxMedications} medicamentos por consulta)
                </span>
              )}
            </div>
          )}

          {/* Primary & Secondary Action Buttons */}
          <div className="mt-3 flex flex-wrap items-center gap-2">
            {onIntegrateExploratoryDrugs ? (
              <>
                <button
                  type="button"
                  onClick={() => handleCommitExploratorySelection(true)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900"
                >
                  <RefreshCw className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  {replaceTarget
                    ? `Reemplazar y re-analizar esquema (${selectedExploratory.length})`
                    : `Integrar y re-analizar esquema (+${selectedExploratory.length})`}
                </button>
                <button
                  type="button"
                  onClick={() => handleCommitExploratorySelection(false)}
                  className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3.5 py-2 text-xs font-extrabold text-indigo-950 transition hover:bg-indigo-100"
                >
                  <PlusCircle className="h-3.5 w-3.5 shrink-0 text-indigo-700" aria-hidden="true" />
                  Solo agregar a la búsqueda (+{selectedExploratory.length})
                </button>
              </>
            ) : (
              <Link
                href={`/?meds=${encodeURIComponent(selectedExploratory.map((s) => s.queryValue).join(","))}`}
                className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900"
              >
                <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-300" aria-hidden="true" />
                Analizar seleccionadas en Pascal ({selectedExploratory.length}) →
              </Link>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
