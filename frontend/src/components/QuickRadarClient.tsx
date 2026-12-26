"use client";

import Link from "next/link";
import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertOctagon,
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  ExternalLink,
  FileText,
  Info,
  Layers,
  Pill,
  Plus,
  Printer,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  Trash2,
  X,
  Zap,
} from "lucide-react";
import { Footer } from "@/components/Footer";
import { analyzeMedications, optimizeRegimen, searchDrugs } from "@/lib/api";
import { APP_VERSION, IS_NATIVE_SHELL } from "@/lib/brand";
import { detectInitialCountry } from "@/lib/countryDetect";
import { shareNativeDocumentFile } from "@/lib/nativeBridge";
import {
  evaluatePosologyAlerts,
  FREQUENCY_OPTIONS,
  POSOLOGY_UNITS,
  sortWeekdays,
  TIME_OF_DAY_OPTIONS,
  WEEKDAY_FULL_ES,
} from "@/lib/posologySafety";
import {
  buildFullPatientNote,
  buildHydratedPatientDraftRows,
  buildScheduleSlotForFrequency,
  draftRowsToAgreedPosologies,
  FLEXIBLE_TIME_FREQS,
  formatDoseTextClean,
  formatDraftRowPosologyLine,
  getFrequencyLabelEs,
  QUICK_DRAFT_DURATION_PILLS,
  QUICK_DRAFT_MEAL_CHIPS,
  type PatientDraftRow,
} from "@/lib/quickDraftPosology";
import { filterAndRecrownProblemOptions } from "@/lib/viableUniverse";
import type {
  AgreedDrugPosology,
  AnalyzeResponse,
  ClinicalLensId,
  DrugPosologyReference,
  DrugSearchItem,
  GraphResolutionStep,
  PatientProfileInput,
  PosologyAlert,
  PosologyFrequencyCode,
  PosologyTimeOfDay,
  PosologyUnit,
  PosologyWeekdayCode,
  PregnancyTrimester,
  RegimenOptimizeResponse,
  TypicalRegimenItem,
} from "@/lib/types";

const QUICK_EXAMPLES: { label: string; drugs: string[]; note: string }[] = [
  {
    label: "Clopidogrel + Omeprazol",
    drugs: ["Clopidogrel", "Omeprazol"],
    note: "CYP2C19 · IBP alternativo + SmPC §4.8",
  },
  {
    label: "Warfarina + Claritromicina + Simvastatina",
    drugs: ["Warfarina", "Claritromicina", "Simvastatina"],
    note: "MBI + sangrado + rabdomiólisis",
  },
  {
    label: "Amiodarona + Digoxina + Simvastatina",
    drugs: ["Amiodarona", "Digoxina", "Simvastatina"],
    note: "Cola ultra-larga PK + margen estrecho",
  },
  {
    label: "Enalapril + HCTZ + Ibuprofeno",
    drugs: ["Enalapril", "Hidroclorotiazida", "Ibuprofeno"],
    note: "Triple Whammy renal + Boxed Warning",
  },
];

const LENS_OPTIONS: { id: ClinicalLensId; label: string; short: string }[] = [
  { id: "bap_mbe_balanced", label: "BAP-Rx Equilibrado", short: "⚖️ Equilibrado" },
  { id: "acute_organ_safety", label: "Seguridad Orgánica", short: "🛡️ Órganos" },
  { id: "minimal_mechanistic_friction", label: "Mínima Fricción CYP", short: "🧬 Mín. CYP" },
  { id: "pk_stability_washout", label: "Estabilidad PK / Lavado", short: "⏱️ PK / Lavado" },
  { id: "low_ram_tolerability", label: "Menor Carga RAM", short: "💊 Menor RAM" },
];

export const FREQUENCY_PRESETS = [
  "Cada 24 horas (1 vez/día)",
  "Cada 12 horas (2 veces/día)",
  "Cada 8 horas (3 veces/día)",
  "Cada 48 horas (día por medio)",
  "Cada 72 horas",
  "1 vez por semana",
  "Según necesidad (PRN)",
];

const DURATION_PRESETS = [
  "Tratamiento crónico / continuo",
  "5 días",
  "7 días",
  "10 días",
  "14 días",
  "30 días",
  "Hasta próximo control médico",
];

interface DraftChangeItem {
  id: string;
  actionType: string;
  sourceEs: string;
  sourceInnEn: string;
  replacementEs: string | null;
  replacementInnEn: string | null;
  labelEs: string;
  rationaleEs: string;
  accepted: boolean;
}

const DRAFT_WEEKDAYS: PosologyWeekdayCode[] = ["L", "M", "X", "J", "V", "S", "D"];
const DRAFT_WEEKDAY_PRESETS: Array<{ label: string; days: PosologyWeekdayCode[] }> = [
  { label: "L · X · V", days: ["L", "X", "V"] },
  { label: "M · J · S", days: ["M", "J", "S"] },
  { label: "L – V", days: ["L", "M", "X", "J", "V"] },
];

function splitPastedMeds(raw: string): string[] {
  return raw
    .split(/[\n,;+]+/)
    .map((s) => s.replace(/^\s*\d+[.)\-]\s*/, "").trim())
    .filter((s) => s.length >= 2 && s.length <= 120);
}

function trimAtWordBoundary(text: string, maxLen: number): string {
  const clean = text.replace(/\s+/g, " ").trim();
  if (clean.length <= maxLen) return clean;
  const cut = clean.slice(0, maxLen);
  const lastSpace = cut.lastIndexOf(" ");
  return `${(lastSpace > maxLen * 0.6 ? cut.slice(0, lastSpace) : cut).trim()}…`;
}

function formatStepHeadline(step: GraphResolutionStep): string {
  if (step.action_type === "deprescribe") {
    return `Retirar / suspender ${step.source_drug_es}`;
  }
  if (step.action_type === "pause_temporary") {
    return `Pausar temporalmente ${step.source_drug_es}`;
  }
  if (step.action_type === "switch_drug" && step.replacement_drug_es) {
    return `Cambiar ${step.source_drug_es} → ${step.replacement_drug_es}`;
  }
  if (step.action_type === "add_enabler" && step.replacement_drug_es) {
    return `Añadir soporte ${step.replacement_drug_es}`;
  }
  return step.summary_es || `Vigilar / ajustar ${step.source_drug_es}`;
}

export function QuickRadarClient() {
  const [countryIso2, setCountryIso2] = useState<string>("ES");
  const [meds, setMeds] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [suggestions, setSuggestions] = useState<DrugSearchItem[]>([]);
  const [searching, setSearching] = useState(false);

  // Minimal 1-click optional patient chips (zero long forms!)
  const [isOlderFrail, setIsOlderFrail] = useState(false);
  const [hasCkd, setHasCkd] = useState(false);
  const [hasCirrhosis, setHasCirrhosis] = useState(false);
  const [isPregnant, setIsPregnant] = useState(false);
  const [trimester, setTrimester] = useState<PregnancyTrimester>("unspecified");

  // Analysis + 5-Layer Optimizer results
  const [running, setRunning] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [optimization, setOptimization] = useState<RegimenOptimizeResponse | null>(null);
  const [elapsedMs, setElapsedMs] = useState<number | null>(null);

  // 0 ms client-side Lens Switcher + Stock Cross-Out + Problem breakdown toggle
  const [activeLensId, setActiveLensId] = useState<ClinicalLensId>("bap_mbe_balanced");
  const [crossedOutInns, setCrossedOutInns] = useState<string[]>([]);
  const [showAllDdis, setShowAllDdis] = useState(false);
  const [showDetailedNodes, setShowDetailedNodes] = useState(false);

  // Editable & Printable Patient Draft Sheet state (Confirm -> Print!)
  const [draftOpen, setDraftOpen] = useState(false);
  const [draftLoading, setDraftLoading] = useState(false);
  const [draftChanges, setDraftChanges] = useState<DraftChangeItem[]>([]);
  const [draftRows, setDraftRows] = useState<PatientDraftRow[]>([]);
  const [draftAnalysis, setDraftAnalysis] = useState<AnalyzeResponse | null>(null);
  const [draftPosologyRefs, setDraftPosologyRefs] = useState<Record<string, DrugPosologyReference>>({});
  const [draftRedFlags, setDraftRedFlags] = useState<string[]>([]);
  const [draftGeneralNote, setDraftGeneralNote] = useState("");
  const [draftClinicianName, setDraftClinicianName] = useState("");
  const [draftConfirmed, setDraftConfirmed] = useState(false);

  const searchAbortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    const detected = detectInitialCountry();
    if (detected?.iso2) {
      setCountryIso2(detected.iso2);
    }
  }, []);

  useEffect(() => {
    const cleaned = query.trim();
    if (cleaned.length < 2 || /[\n,;]/.test(cleaned)) {
      setSuggestions([]);
      setSearching(false);
      return;
    }
    const timer = window.setTimeout(async () => {
      searchAbortRef.current?.abort();
      const ctrl = new AbortController();
      searchAbortRef.current = ctrl;
      setSearching(true);
      try {
        const res = await searchDrugs(cleaned, countryIso2, ctrl.signal, "es");
        setSuggestions(res.slice(0, 7));
      } catch {
        setSuggestions([]);
      } finally {
        setSearching(false);
      }
    }, 170);
    return () => window.clearTimeout(timer);
  }, [query, countryIso2]);

  function addMedNames(rawItems: string[]) {
    setMeds((prev) => {
      const seen = new Set(prev.map((m) => m.toLowerCase()));
      const next = [...prev];
      for (const item of rawItems) {
        const clean = item.trim();
        if (!clean || seen.has(clean.toLowerCase())) continue;
        if (next.length >= 20) break;
        seen.add(clean.toLowerCase());
        next.push(clean);
      }
      return next;
    });
  }

  function handleAddSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    const parts = splitPastedMeds(trimmed);
    addMedNames(parts.length > 0 ? parts : [trimmed]);
    setQuery("");
    setSuggestions([]);
  }

  function buildProfile(): PatientProfileInput {
    return {
      age_band: isOlderFrail ? "80+" : isPregnant ? "18-39" : "40-64",
      country_iso2: countryIso2,
      sex: isPregnant ? "female" : "unspecified",
      pregnant: isPregnant,
      pregnancy_trimester: isPregnant ? trimester : "unspecified",
      lactating: false,
      pregnant_or_lactating: isPregnant,
      renal_status: hasCkd ? "moderate_ckd" : "normal",
      hepatic_status: hasCirrhosis ? "impaired" : "normal",
      hepatic_child_pugh: hasCirrhosis ? "child_b" : "none",
      care_setting: meds.length >= 10 ? "outpatient_complex" : "outpatient",
      treatment_duration: "chronic",
      exposures: [],
      is_frail_older_adult: isOlderFrail,
      known_genotypes: [],
    };
  }

  async function runRadarCheck(overrideMeds?: string[]) {
    const targetMeds = overrideMeds ?? meds;
    if (targetMeds.length < 1 || running) return;
    setRunning(true);
    setErrorMsg(null);
    setCrossedOutInns([]);
    setShowAllDdis(false);
    setShowDetailedNodes(false);
    setDraftOpen(false);
    setDraftConfirmed(false);
    const t0 = performance.now();
    const profile = buildProfile();

    try {
      const [anRes, optRes] = await Promise.all([
        analyzeMedications({
          medications: targetMeds,
          profile,
          lang: "es",
          use_live_apis: false,
        }),
        optimizeRegimen({
          medications: targetMeds,
          profile,
          decision_lens: activeLensId,
          lang: "es",
          use_live_apis: false,
        }).catch(() => null),
      ]);
      setAnalysis(anRes);
      setOptimization(optRes);
      setElapsedMs(Math.round(performance.now() - t0));
    } catch (err) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "No fue posible evaluar los medicamentos en este momento.",
      );
    } finally {
      setRunning(false);
    }
  }

  const crossedSet = useMemo(() => new Set(crossedOutInns), [crossedOutInns]);

  const radarSummary = useMemo(() => {
    if (!analysis) return null;
    const majorDdis = (analysis.interactions || []).filter((i) => i.severity === "major");
    const modDdis = (analysis.interactions || []).filter((i) => i.severity === "moderate");
    const dups = analysis.duplicate_alerts || [];
    const problems = optimization?.conflict_problems || [];
    const criticalProblems = problems.filter((p) => p.severity === "critical");

    const pvItems = (analysis.drugs || [])
      .map((d) => d.pharmacovigilance)
      .filter((p): p is NonNullable<typeof p> => Boolean(p));
    const boxedDrugs = pvItems.filter((p) => p.boxed_warning_present);
    const emaTriDrugs = pvItems.filter((p) => p.additional_monitoring_triangle);
    const drivingDrugs = pvItems.filter((p) => p.cima_driving_warning);
    const pregAlerts = pvItems.filter((p) => Boolean(p.pregnancy_alert_es));
    const organAlerts = pvItems.flatMap((p) =>
      (p.organ_function_alerts_es || []).map((msg) => ({ drug: p.drug_inn_es, msg })),
    );

    // Consolidated deduplicated steps from default_full_bundle (replaces repetitive per-node cards!)
    const rawBundleSteps = optimization?.default_full_bundle?.steps || [];
    const bundleActiveSteps = rawBundleSteps.filter(
      (s) =>
        s.action_type === "switch_drug" ||
        s.action_type === "deprescribe" ||
        s.action_type === "pause_temporary" ||
        s.action_type === "add_enabler" ||
        s.action_type === "schedule_space",
    );

    const pkCards: { id: string; headline: string; washout?: string | null; steady?: string | null; accum?: string | null }[] = [];
    const seenPk = new Set<string>();
    const smpcBadges: { drug: string; badge: string }[] = [];
    const seenSmpc = new Set<string>();

    const recrownedProblems = problems.map((prob) => {
      const view = filterAndRecrownProblemOptions(prob, crossedSet, 4, activeLensId);
      const winner =
        view.primaryVisible.find((o) => o.option_id === view.effectiveBapWinnerId) ||
        view.primaryVisible[0] ||
        null;
      for (const opt of view.primaryVisible.slice(0, 3)) {
        const pk = opt.transition_pk_protocol;
        if (pk && !seenPk.has(pk.headline_es)) {
          seenPk.add(pk.headline_es);
          pkCards.push({
            id: `${prob.problem_id}:${pk.headline_es}`,
            headline: pk.headline_es,
            washout: pk.washout_window_es,
            steady: pk.steady_state_recheck_es,
            accum: pk.accumulation_caution_es,
          });
        }
        if (opt.smpc_tolerability_badge_es) {
          const dName = opt.replacement_drug_es || opt.source_drug_es || "";
          const key = `${dName}:${opt.smpc_tolerability_badge_es}`;
          if (!seenSmpc.has(key)) {
            seenSmpc.add(key);
            smpcBadges.push({ drug: dName, badge: opt.smpc_tolerability_badge_es });
          }
        }
      }
      return { prob, view, winner };
    });

    // Transparent 5-layer concordance indicator (honest check across DDI, BAP lenses, PK & RAM!)
    const tradeoffCount = problems.filter((p) => p.decision_geometry === "explicit_tradeoff").length;
    const constrainedCount = problems.filter((p) => p.decision_geometry === "constrained_viability").length;
    const bundleClean =
      !optimization?.default_full_bundle ||
      optimization.default_full_bundle.verification_status === "verified_100pct_clean" ||
      optimization.default_full_bundle.verification_status === "verified_with_anchor_monitoring";
    const concordanceState: "full" | "tradeoff" =
      bundleClean && tradeoffCount === 0 && constrainedCount === 0 ? "full" : "tradeoff";

    const isRed =
      majorDdis.length > 0 ||
      criticalProblems.length > 0 ||
      dups.some((d) => d.severity === "major") ||
      pregAlerts.length > 0;
    const isAmber =
      !isRed &&
      (modDdis.length > 0 ||
        problems.length > 0 ||
        boxedDrugs.length > 0 ||
        emaTriDrugs.length > 0 ||
        organAlerts.length > 0);
    const status: "red" | "amber" | "green" = isRed ? "red" : isAmber ? "amber" : "green";

    return {
      status,
      majorDdis,
      modDdis,
      allDdis: analysis.interactions || [],
      dups,
      bundleActiveSteps,
      bundleSummary: optimization?.default_full_bundle?.summary_es || null,
      bundleStatusBadge: optimization?.default_full_bundle?.status_badge_es || null,
      concordanceState,
      tradeoffCount,
      constrainedCount,
      recrownedProblems,
      boxedDrugs,
      emaTriDrugs,
      drivingDrugs,
      pregAlerts,
      organAlerts,
      pkCards: pkCards.slice(0, 6),
      smpcBadges: smpcBadges.slice(0, 8),
      adrClusters: optimization?.adr_tolerability_before || null,
      acbTotal: analysis.anticholinergic_burden?.total_acb_score ?? 0,
    };
  }, [analysis, optimization, activeLensId, crossedSet]);

  async function buildAndOpenPatientDraft(customChanges?: DraftChangeItem[]) {
    if (!analysis || !radarSummary) return;
    setDraftLoading(true);
    setDraftConfirmed(false);

    // 1. Build proposed changes list from consolidated bundle (or keep user's toggled changes)
    const initialChanges: DraftChangeItem[] =
      customChanges ??
      radarSummary.bundleActiveSteps
        .filter((s) => s.action_type !== "schedule_space")
        .map((s) => ({
          id: `${s.action_type}:${s.source_drug_inn_en}:${s.replacement_drug_inn_en || "none"}`,
          actionType: s.action_type,
          sourceEs: s.source_drug_es,
          sourceInnEn: s.source_drug_inn_en.toLowerCase(),
          replacementEs: s.replacement_drug_es || null,
          replacementInnEn: s.replacement_drug_inn_en ? s.replacement_drug_inn_en.toLowerCase() : null,
          labelEs: formatStepHeadline(s),
          rationaleEs: s.mbe_basis_es || s.mechanism_basis_es || s.summary_es,
          accepted: true,
        }));
    setDraftChanges(initialChanges);

    // 2. Compute resulting medication list after accepted changes
    const accepted = initialChanges.filter((c) => c.accepted);
    const removedInns = new Set(
      accepted
        .filter((c) => c.actionType === "deprescribe" || c.actionType === "pause_temporary")
        .map((c) => c.sourceInnEn),
    );
    const swappedMap = new Map<string, { innEn: string; labelEs: string }>();
    for (const c of accepted) {
      if (c.actionType === "switch_drug" && c.replacementInnEn && c.replacementEs) {
        swappedMap.set(c.sourceInnEn, { innEn: c.replacementInnEn, labelEs: c.replacementEs });
      }
    }
    const addedDrugs: { innEn: string; labelEs: string }[] = accepted
      .filter((c) => c.actionType === "add_enabler" && c.replacementInnEn && c.replacementEs)
      .map((c) => ({ innEn: c.replacementInnEn!, labelEs: c.replacementEs! }));

    const resultingMedQueries: string[] = [];
    const newSwapInns = new Set<string>();
    const seenResult = new Set<string>();

    for (const d of analysis.drugs || []) {
      const innLow = d.drug.inn_en.toLowerCase();
      if (removedInns.has(innLow)) continue;
      const swap = swappedMap.get(innLow);
      if (swap) {
        if (!seenResult.has(swap.innEn)) {
          seenResult.add(swap.innEn);
          newSwapInns.add(swap.innEn);
          resultingMedQueries.push(swap.labelEs);
        }
      } else if (!seenResult.has(innLow)) {
        seenResult.add(innLow);
        resultingMedQueries.push(d.drug.inn_es);
      }
    }
    for (const ad of addedDrugs) {
      if (!seenResult.has(ad.innEn)) {
        seenResult.add(ad.innEn);
        newSwapInns.add(ad.innEn);
        resultingMedQueries.push(ad.labelEs);
      }
    }

    // 3. Query backend engine on the RESULTING regimen for real conflict-free schedule + meals + plain-Spanish tips!
    let targetAnalysis: AnalyzeResponse = analysis;
    if (resultingMedQueries.length > 0 && accepted.length > 0) {
      try {
        targetAnalysis = await analyzeMedications({
          medications: resultingMedQueries,
          profile: buildProfile(),
          lang: "es",
          use_live_apis: false,
        });
      } catch {
        targetAnalysis = analysis;
      }
    }

    // 4. Hydrate structured posology + reference doses + multi-slot schedule + complete patient recommendations
    const { rows: builtRows, refsByInn } = buildHydratedPatientDraftRows({
      targetAnalysis,
      newSwapInns,
      flags: { isOlderFrail, hasCkd, hasCirrhosis, isPregnant },
    });

    setDraftAnalysis(targetAnalysis);
    setDraftPosologyRefs(refsByInn);
    setDraftRows(builtRows);
    setDraftRedFlags((targetAnalysis.red_flag_checklist_es || []).slice(0, 5));
    const spacingNotes = [
      ...(targetAnalysis.daily_schedule?.spacing_conflicts_resolved_es || []),
      ...(targetAnalysis.daily_schedule?.pillbox_warnings_es || []),
    ];
    setDraftGeneralNote(
      spacingNotes.slice(0, 2).join(" · ") ||
        "Seguir estos horarios todos los días. Nunca suspendas ni cambies dosis por tu cuenta; ante dudas o efectos molestos, consulta a tu médico o farmacéutico.",
    );
    setDraftOpen(true);
    setDraftLoading(false);
  }

  function updateDraftRow(id: string, patch: Partial<PatientDraftRow>) {
    setDraftRows((prev) =>
      prev.map((r) => {
        if (r.id !== id) return r;
        const next: PatientDraftRow = { ...r, ...patch };
        if (patch.doseValue !== undefined || patch.doseUnit !== undefined) {
          next.doseText = formatDoseTextClean(next.doseValue, next.doseUnit);
        }
        return next;
      }),
    );
  }

  function applyTypicalRegimenToDraftRow(row: PatientDraftRow, reg: TypicalRegimenItem) {
    const nextFreq = reg.frequency_code as PosologyFrequencyCode;
    const nextTimeOfDay: PosologyTimeOfDay =
      nextFreq === "q24h_fasting" ? "fasting" : nextFreq === "q24h_pm" ? "pm" : row.timeOfDay || "am";
    const nextDurDays = reg.duration_days_hint ?? row.durationDays;
    const nextDurEs =
      nextDurDays != null && nextDurDays > 0
        ? `${nextDurDays} días`
        : row.durationEs || "Tratamiento crónico / continuo";
    const nextSlot = buildScheduleSlotForFrequency({
      frequencyCode: nextFreq,
      timeOfDay: nextTimeOfDay,
      weekdays: row.weekdays,
      weeklyDay: row.weeklyDay,
      isHospitalIvOnly: row.isHospitalIvOnly,
    });
    const nextNote = reg.note_es
      ? buildFullPatientNote([row.patientNoteEs, reg.note_es])
      : row.patientNoteEs;
    updateDraftRow(row.id, {
      doseValue: reg.dose_value,
      rawDoseInput: String(reg.dose_value),
      doseUnit: reg.unit as PosologyUnit,
      doseOrigin: "smpc_reference",
      selectedRegimenId: reg.regimen_id,
      frequencyCode: nextFreq,
      frequencyEs: getFrequencyLabelEs(nextFreq),
      timeOfDay: nextTimeOfDay,
      scheduleSlotEs: nextSlot,
      durationDays: nextDurDays,
      durationEs: nextDurEs,
      patientNoteEs: nextNote,
    });
  }

  function applyPosologyAlertPatchToDraftRow(row: PatientDraftRow, patch: Partial<AgreedDrugPosology>) {
    const nextDose = patch.dose_value !== undefined ? patch.dose_value : row.doseValue;
    const nextUnit = (patch.dose_unit as PosologyUnit) || row.doseUnit;
    const nextFreq = (patch.frequency_code as PosologyFrequencyCode) || row.frequencyCode;
    const nextDurDays = patch.duration_days !== undefined ? patch.duration_days : row.durationDays;
    const nextWeekdays = patch.weekdays ? sortWeekdays(patch.weekdays) : row.weekdays;
    const nextWeeklyDay = (patch.weekly_day as PosologyWeekdayCode) || row.weeklyDay;
    const nextTimeOfDay = (patch.time_of_day as PosologyTimeOfDay) || row.timeOfDay;
    updateDraftRow(row.id, {
      doseValue: nextDose,
      rawDoseInput: nextDose != null ? String(nextDose) : row.rawDoseInput,
      doseUnit: nextUnit,
      doseOrigin: "manual",
      frequencyCode: nextFreq,
      frequencyEs: getFrequencyLabelEs(nextFreq),
      weekdays: nextWeekdays,
      weeklyDay: nextWeeklyDay,
      timeOfDay: nextTimeOfDay,
      scheduleSlotEs: buildScheduleSlotForFrequency({
        frequencyCode: nextFreq,
        timeOfDay: nextTimeOfDay,
        weekdays: nextWeekdays,
        weeklyDay: nextWeeklyDay,
        isHospitalIvOnly: row.isHospitalIvOnly,
      }),
      durationDays: nextDurDays,
      durationEs: nextDurDays != null && nextDurDays > 0 ? `${nextDurDays} días` : "Tratamiento crónico / continuo",
    });
  }

  const draftPosologyAlerts = useMemo<PosologyAlert[]>(() => {
    if (!draftOpen || !draftAnalysis || draftRows.length === 0) return [];
    return evaluatePosologyAlerts(
      draftRowsToAgreedPosologies(draftRows),
      draftAnalysis,
      draftPosologyRefs,
    );
  }, [draftOpen, draftAnalysis, draftRows, draftPosologyRefs]);

  const globalDraftPosologyAlerts = useMemo(
    () =>
      draftPosologyAlerts.filter(
        (a) =>
          a.rule_id === "DUPLICATE_INGREDIENT_DAILY_SUM" ||
          a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY",
      ),
    [draftPosologyAlerts],
  );

  const draftPosologyAlertsByInn = useMemo(() => {
    const map: Record<string, PosologyAlert[]> = {};
    for (const a of draftPosologyAlerts) {
      if (
        a.rule_id === "DUPLICATE_INGREDIENT_DAILY_SUM" ||
        a.rule_id === "SAME_CLASS_DUPLICATE_POSOLOGY"
      ) {
        continue;
      }
      const k = a.drug_inn_en.toLowerCase();
      if (!map[k]) map[k] = [];
      map[k].push(a);
    }
    return map;
  }, [draftPosologyAlerts]);

  function toggleDraftChange(changeId: string) {
    const next = draftChanges.map((c) => (c.id === changeId ? { ...c, accepted: !c.accepted } : c));
    void buildAndOpenPatientDraft(next);
  }

  const fullAppHref = useMemo(() => {
    if (meds.length === 0) return "/";
    return `/?meds=${encodeURIComponent(meds.join(","))}`;
  }, [meds]);

  const anyContextChip = isOlderFrail || hasCkd || hasCirrhosis || isPregnant;
  const acceptedDraftChanges = draftChanges.filter((c) => c.accepted);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Compact Header (hidden on patient sheet print!) */}
      <header className="pt-safe border-b border-slate-200 bg-white/95 backdrop-blur-xs print:hidden">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-bold text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-900"
            >
              <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
              Análisis Completo
            </Link>
            <div>
              <div className="flex items-center gap-2">
                <Zap className="h-4 w-4 text-amber-500" aria-hidden="true" />
                <span className="text-sm font-extrabold tracking-tight text-slate-950">
                  Radar Rápido Multicapa
                </span>
                <span className="rounded-full bg-teal-100 px-2 py-0.5 text-[10px] font-extrabold text-teal-900">
                  v{APP_VERSION} · 0 % PHI
                </span>
              </div>
              <p className="text-[11px] text-slate-600">
                Solo escribe los medicamentos → alertas, 5 capas y borrador imprimible al paciente en &lt;10 s
              </p>
            </div>
          </div>
          <Link
            href={fullAppHref}
            className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-3.5 py-2 text-xs font-bold text-white shadow-xs transition hover:bg-teal-900"
          >
            Ir a vista completa (horario · PGx · PDF)
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
      </header>

      {/* Main Interactive Radar UI (hidden when printing the Patient Sheet) */}
      <main className="mx-auto max-w-5xl space-y-5 px-4 py-6 sm:px-6 print:hidden">
        {/* 1-Field Ultra-Fast Input Card */}
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h1 className="text-base font-extrabold text-slate-950 sm:text-lg">
              ¿Chocan estos medicamentos? Verificación rápida en 5 capas
            </h1>
            <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
              No-SaMD · Motor 100 % offline-first
            </span>
          </div>

          <form onSubmit={handleAddSubmit} className="relative flex flex-col gap-2 sm:flex-row">
            <div className="relative flex-1">
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Escribe o pega medicamentos (ej: Clopidogrel, Omeprazol, Warfarina)..."
                aria-label="Agregar medicamentos para verificación rápida"
                className="w-full rounded-xl border border-slate-300 bg-slate-50/70 px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:outline-none"
              />
              {suggestions.length > 0 && (
                <ul
                  role="listbox"
                  aria-label="Sugerencias de medicamentos"
                  className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-xl border border-slate-200 bg-white p-1 shadow-lg"
                >
                  {suggestions.map((item) => {
                    const label = item.matched_alias
                      ? `${item.matched_alias} (${item.inn_es})`
                      : item.inn_es;
                    return (
                      <li key={`${item.inn_en}:${item.inn_es}:${item.matched_alias || ""}`}>
                        <button
                          type="button"
                          onClick={() => {
                            addMedNames([item.preferred_add_value || item.inn_es]);
                            setQuery("");
                            setSuggestions([]);
                          }}
                          className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs hover:bg-teal-50"
                        >
                          <span className="font-bold text-slate-900">{label}</span>
                          <span className="text-[10.5px] text-slate-500">{item.therapeutic_class_es}</span>
                        </button>
                      </li>
                    );
                  })}
                </ul>
              )}
              {searching && (
                <span className="pointer-events-none absolute right-3 top-3 text-[11px] text-slate-400">
                  Buscando...
                </span>
              )}
            </div>
            <button
              type="submit"
              disabled={!query.trim()}
              className="inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl border border-teal-700 bg-teal-50 px-4 py-2 text-xs font-extrabold text-teal-900 transition hover:bg-teal-100 disabled:opacity-40"
            >
              <Plus className="h-4 w-4" aria-hidden="true" />
              Agregar
            </button>
            <button
              type="button"
              disabled={meds.length === 0 || running}
              onClick={() => void runRadarCheck()}
              className="inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-xl bg-indigo-900 px-5 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-950 disabled:opacity-40"
            >
              <Zap className="h-4 w-4 text-amber-300" aria-hidden="true" />
              {running ? "Evaluando 5 capas..." : `Verificar (${meds.length})`}
            </button>
          </form>

          {/* Selected Medication Pills */}
          {meds.length > 0 ? (
            <div className="flex flex-wrap items-center gap-2">
              {meds.map((m) => (
                <span
                  key={m}
                  className="inline-flex items-center gap-1.5 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-bold text-teal-950"
                >
                  <Pill className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                  {m}
                  <button
                    type="button"
                    aria-label={`Quitar ${m}`}
                    onClick={() => setMeds((prev) => prev.filter((x) => x !== m))}
                    className="rounded-full p-0.5 text-teal-700 hover:bg-teal-200 hover:text-teal-950"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </span>
              ))}
              <button
                type="button"
                onClick={() => {
                  setMeds([]);
                  setAnalysis(null);
                  setOptimization(null);
                  setDraftOpen(false);
                  setErrorMsg(null);
                }}
                className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-[11px] font-semibold text-slate-500 hover:bg-slate-100 hover:text-slate-800"
              >
                <Trash2 className="h-3 w-3" aria-hidden="true" />
                Limpiar
              </button>
            </div>
          ) : (
            <div className="space-y-1.5">
              <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wide">
                Probar en 1 clic (ejemplos clínicos reales):
              </span>
              <div className="flex flex-wrap gap-2">
                {QUICK_EXAMPLES.map((ex) => (
                  <button
                    key={ex.label}
                    type="button"
                    onClick={() => {
                      setMeds(ex.drugs);
                      void runRadarCheck(ex.drugs);
                    }}
                    className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-left transition hover:border-indigo-300 hover:bg-indigo-50"
                  >
                    <div className="text-xs font-bold text-slate-900">{ex.label}</div>
                    <div className="text-[10.5px] text-slate-600">{ex.note}</div>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 4 Optional 1-Click Clinical Context Chips */}
          <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3 text-xs">
            <span className="inline-flex items-center gap-1 text-[11px] font-bold text-slate-500">
              <SlidersHorizontal className="h-3.5 w-3.5" aria-hidden="true" />
              Contexto rápido opcional:
            </span>
            <button
              type="button"
              aria-pressed={isOlderFrail}
              onClick={() => setIsOlderFrail((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                isOlderFrail
                  ? "bg-amber-700 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              ≥65 años / Frágil (Beers)
            </button>
            <button
              type="button"
              aria-pressed={hasCkd}
              onClick={() => setHasCkd((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                hasCkd
                  ? "bg-indigo-800 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              ERC / Riñón
            </button>
            <button
              type="button"
              aria-pressed={hasCirrhosis}
              onClick={() => setHasCirrhosis((v) => !v)}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                hasCirrhosis
                  ? "bg-purple-800 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Cirrosis / Hígado
            </button>
            <button
              type="button"
              aria-pressed={isPregnant}
              onClick={() => {
                setIsPregnant((v) => !v);
                if (isPregnant) setTrimester("unspecified");
              }}
              className={`rounded-full px-3 py-1 text-[11px] font-bold transition ${
                isPregnant
                  ? "bg-rose-700 text-white"
                  : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Embarazo
            </button>
            {isPregnant && (
              <select
                aria-label="Trimestre en Radar Rápido"
                value={trimester}
                onChange={(e) => setTrimester(e.target.value as PregnancyTrimester)}
                className="rounded-lg border border-rose-300 bg-rose-50 px-2 py-1 text-[11px] font-bold text-rose-950"
              >
                <option value="unspecified">Trimestre: cualquiera</option>
                <option value="t1">T1 (1–13 sem)</option>
                <option value="t2">T2 (14–27 sem)</option>
                <option value="t3">T3 (≥28 sem)</option>
              </select>
            )}
          </div>
        </section>

        {errorMsg && (
          <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 text-xs font-semibold text-rose-900">
            {errorMsg}
          </div>
        )}

        {/* Unified 5-Layer Verdict Screen */}
        {analysis && radarSummary && (
          <div className="space-y-4">
            {/* Semaphore Headline Banner + Primary CTA to Editable Patient Draft */}
            <section
              className={`rounded-2xl border p-5 shadow-xs ${
                radarSummary.status === "red"
                  ? "border-rose-300 bg-rose-50/90 text-rose-950"
                  : radarSummary.status === "amber"
                    ? "border-amber-300 bg-amber-50/90 text-amber-950"
                    : "border-emerald-300 bg-emerald-50/90 text-emerald-950"
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  {radarSummary.status === "red" ? (
                    <AlertOctagon className="mt-0.5 h-6 w-6 shrink-0 text-rose-700" aria-hidden="true" />
                  ) : radarSummary.status === "amber" ? (
                    <AlertTriangle className="mt-0.5 h-6 w-6 shrink-0 text-amber-700" aria-hidden="true" />
                  ) : (
                    <CheckCircle2 className="mt-0.5 h-6 w-6 shrink-0 text-emerald-700" aria-hidden="true" />
                  )}
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-base font-extrabold">
                        {radarSummary.status === "red"
                          ? "Alerta clínica relevante detectada — plan propuesto listo abajo"
                          : radarSummary.status === "amber"
                            ? "Precaución / vigilancia dirigida — sin bloqueos mayores directos"
                            : "Sin alertas críticas ni mayores detectadas en el perfil evaluado"}
                      </h2>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[10.5px] font-extrabold ${
                          radarSummary.concordanceState === "full"
                            ? "bg-emerald-800 text-white"
                            : "bg-amber-800 text-white"
                        }`}
                      >
                        {radarSummary.concordanceState === "full"
                          ? "✓ Concordancia entre las 5 capas"
                          : `⚠️ Matiz / trade-off entre lentes (${radarSummary.tradeoffCount + radarSummary.constrainedCount})`}
                      </span>
                    </div>
                    <p className="text-xs leading-relaxed opacity-90">
                      {analysis.overall_headline_clinical_es}
                    </p>
                  </div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {elapsedMs !== null && (
                    <span className="rounded-full bg-white/80 px-2.5 py-1 font-mono-code text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                      ⚡ {elapsedMs} ms
                    </span>
                  )}
                  <button
                    type="button"
                    disabled={draftLoading}
                    onClick={() => void buildAndOpenPatientDraft()}
                    className="inline-flex min-h-[38px] items-center gap-1.5 rounded-xl bg-teal-900 px-4 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-teal-950 disabled:opacity-50"
                  >
                    <FileText className="h-3.5 w-3.5 text-amber-300" aria-hidden="true" />
                    {draftLoading
                      ? "Preparando borrador..."
                      : "Borrador de indicaciones al paciente (Confirmar e imprimir)"}
                  </button>
                </div>
              </div>

              {/* KPI Strip */}
              <div className="mt-3.5 grid grid-cols-2 gap-2 sm:grid-cols-4">
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Cruces mayores</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.majorDdis.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Ajustes consolidados</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.bundleActiveSteps.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Guardia PK / Lavado</div>
                  <div className="text-base font-extrabold text-slate-950">{radarSummary.pkCards.length}</div>
                </div>
                <div className="rounded-xl bg-white/85 px-3 py-2 ring-1 ring-slate-200/80">
                  <div className="text-[10.5px] font-semibold text-slate-500">Boxed / EMA ▲</div>
                  <div className="text-base font-extrabold text-slate-950">
                    {radarSummary.boxedDrugs.length} / {radarSummary.emaTriDrugs.length}
                  </div>
                </div>
              </div>

              <p className="mt-3 rounded-lg bg-white/75 px-3 py-1.5 text-[11px] text-slate-700 ring-1 ring-slate-200/80">
                <strong>Referencia clínica No-SaMD:</strong> herramienta bibliográfica de apoyo (CPIC, FDA SPL, AEMPS CIMA, EMA EPAR). No sustituye el criterio médico ni calcula dosis individualizadas.{" "}
                {!anyContextChip && (
                  <span>
                    Evaluado con perfil adulto estándar; activa los chips superiores si hay ERC, cirrosis, ≥65 años o embarazo.
                  </span>
                )}
              </p>
            </section>

            {/* EDITABLE & PRINTABLE PATIENT DRAFT SHEET DRAWER */}
            {draftOpen && (
              <section
                aria-label="Borrador editable de indicaciones para el paciente"
                className="rounded-2xl border-2 border-teal-600 bg-white p-5 shadow-md space-y-4"
              >
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-3">
                  <div>
                    <div className="inline-flex items-center gap-2 text-sm font-extrabold text-teal-950">
                      <FileText className="h-4 w-4 text-teal-700" aria-hidden="true" />
                      Borrador de Indicaciones para el Paciente (Revisar, Ajustar e Imprimir)
                    </div>
                    <p className="mt-0.5 text-xs text-slate-600">
                      Pre-llenado automáticamente con el plan consolidado y horarios sin choques de absorción. Confirma o ajusta cualquier campo y pulsa Imprimir para entregar al paciente.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => setDraftOpen(false)}
                    className="rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-bold text-slate-600 hover:bg-slate-100"
                  >
                    Cerrar borrador
                  </button>
                </div>

                {/* Proposed adjustments checkboxes */}
                {draftChanges.length > 0 && (
                  <div className="rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5 space-y-2">
                    <div className="text-xs font-extrabold text-indigo-950">
                      1. Ajustes propuestos respecto al esquema previo (marca/desmarca para recalcular la hoja):
                    </div>
                    <div className="space-y-1.5">
                      {draftChanges.map((ch) => (
                        <label
                          key={ch.id}
                          className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-indigo-100 bg-white p-2.5 text-xs"
                        >
                          <input
                            type="checkbox"
                            checked={ch.accepted}
                            onChange={() => toggleDraftChange(ch.id)}
                            className="mt-0.5 h-4 w-4 rounded border-slate-400 text-teal-700 focus:ring-teal-600"
                          />
                          <div className="space-y-0.5">
                            <div className="font-extrabold text-slate-950">{ch.labelEs}</div>
                            <div className="text-[11px] text-slate-600">{trimAtWordBoundary(ch.rationaleEs, 180)}</div>
                          </div>
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {/* Editable per-medication patient schedule, SmPC posology & guidance cards */}
                <div className="space-y-2.5">
                  <div>
                    <div className="text-xs font-extrabold text-slate-900">
                      2. Indicaciones de uso y posología por medicamento (dosis de ficha técnica, frecuencia, horario, comidas y duración):
                    </div>
                    <p className="mt-0.5 text-[11px] text-slate-600">
                      <strong>Orientativo de ficha técnica (No-SaMD · 0 % PHI):</strong> dosis y recomendaciones precargadas según perfil activo. Toca un chip de ficha técnica para cambiar pauta o edita cualquier campo; validación de topes y alertas en 0 ms.
                    </p>
                  </div>

                  {/* Global cross-drug posology safety alerts (cumulative paracetamol, dual NSAIDs/anticoagulants) */}
                  {globalDraftPosologyAlerts.map((alert) => (
                    <div
                      key={alert.alert_id}
                      role={alert.severity === "critical" ? "alert" : "status"}
                      className={`rounded-xl border-2 p-3 text-xs ${
                        alert.severity === "critical"
                          ? "border-rose-600 bg-rose-50 text-rose-950"
                          : "border-amber-400 bg-amber-50 text-amber-950"
                      }`}
                    >
                      <div className="flex items-start gap-2">
                        {alert.severity === "critical" ? (
                          <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                        ) : (
                          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                        )}
                        <div className="space-y-0.5">
                          <div className="font-extrabold">{alert.title_es}</div>
                          <p className="text-[11px] leading-relaxed">{alert.detail_es}</p>
                          <div className="text-[10.5px] font-semibold opacity-90">
                            Verificar: {alert.suggested_check_es} ({alert.source})
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}

                  <div className="space-y-3">
                    {draftRows.map((row) => {
                      const ref = draftPosologyRefs[row.drugInnEn];
                      const rowAlerts = draftPosologyAlertsByInn[row.drugInnEn] || [];
                      const hasCrit = rowAlerts.some((a) => a.severity === "critical");
                      const posoLine = formatDraftRowPosologyLine(row);
                      const showFlexibleTod = FLEXIBLE_TIME_FREQS.has(row.frequencyCode);
                      return (
                        <div
                          key={row.id}
                          className={`rounded-xl border p-3.5 text-xs space-y-2.5 ${
                            hasCrit
                              ? "border-2 border-rose-500 bg-rose-50/40"
                              : row.isHospitalIvOnly
                                ? "border-indigo-300 bg-indigo-50/35"
                                : row.statusTag === "nuevo_cambio"
                                  ? "border-teal-300 bg-teal-50/25"
                                  : "border-slate-200 bg-slate-50/60"
                          }`}
                        >
                          {/* Card Header with Posology Summary Badge & Safety Tags */}
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              <Pill className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
                              <span className="text-sm font-extrabold text-slate-950">{row.drugEs}</span>
                              <span
                                className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold ${
                                  row.statusTag === "nuevo_cambio"
                                    ? "bg-teal-100 text-teal-900"
                                    : "bg-slate-200 text-slate-800"
                                }`}
                              >
                                {row.statusTag === "nuevo_cambio" ? "Cambio propuesto" : "Continúa"}
                              </span>
                              <span className="inline-flex items-center gap-1 rounded-lg bg-white px-2 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                                <Check className="h-3 w-3 text-emerald-700" aria-hidden="true" />
                                {posoLine}
                              </span>
                              {row.doseOrigin === "smpc_reference" && row.doseValue != null && (
                                <span className="rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-bold text-indigo-900">
                                  Ref. ficha técnica · confirmar
                                </span>
                              )}
                              {row.isNarrowTi && (
                                <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-extrabold text-amber-950 ring-1 ring-amber-300">
                                  Margen estrecho · titular
                                </span>
                              )}
                              {row.doNotCrush && (
                                <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-950">
                                  No triturar
                                </span>
                              )}
                              {row.isHospitalIvOnly && (
                                <span className="rounded-full bg-indigo-800 px-2 py-0.5 text-[10px] font-extrabold text-white">
                                  Uso hospitalario / IV
                                </span>
                              )}
                            </div>
                            <button
                              type="button"
                              onClick={() => setDraftRows((prev) => prev.filter((x) => x.id !== row.id))}
                              className="text-[11px] font-semibold text-slate-500 hover:text-rose-700"
                            >
                              Quitar de la hoja
                            </button>
                          </div>

                          {/* 1-Tap Ficha Técnica / Stratum Quick-Select Chips (matching PosologyPlanEditor) */}
                          {!row.isHospitalIvOnly && ref && ref.typical_regimens.length > 0 && (
                            <div className="flex flex-wrap items-center gap-1.5">
                              <span className="text-[10px] font-bold text-slate-500">
                                {ref.typical_regimens.some((r) => r.population !== "adult")
                                  ? "Ajuste estrato / ficha:"
                                  : "Ficha técnica:"}
                              </span>
                              {ref.typical_regimens.slice(0, 4).map((reg) => {
                                const isStratum = reg.population !== "adult";
                                const isPicked =
                                  row.doseValue === reg.dose_value &&
                                  row.doseUnit === reg.unit &&
                                  row.frequencyCode === reg.frequency_code;
                                return (
                                  <button
                                    key={reg.regimen_id}
                                    type="button"
                                    title={`${reg.indication_es}${reg.note_es ? ` — ${reg.note_es}` : ""} (${ref.official_source})`}
                                    onClick={() => applyTypicalRegimenToDraftRow(row, reg)}
                                    className={`inline-flex min-h-[26px] items-center gap-1 rounded-full px-2.5 py-0.5 text-[10.5px] font-bold transition ${
                                      isPicked
                                        ? isStratum
                                          ? "bg-teal-800 text-white shadow-2xs"
                                          : "bg-indigo-800 text-white shadow-2xs"
                                        : isStratum
                                          ? "bg-teal-50 text-teal-950 ring-1 ring-teal-400 hover:bg-teal-100"
                                          : "bg-white text-indigo-950 ring-1 ring-indigo-200 hover:bg-indigo-50"
                                    }`}
                                  >
                                    <Sparkles className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                                    {reg.label_es}
                                  </button>
                                );
                              })}
                            </div>
                          )}

                          {/* Inline Real-Time Posology Alerts (0 ms) with 1-Tap Quick Fix */}
                          {rowAlerts.length > 0 && (
                            <div className="space-y-1.5">
                              {rowAlerts.map((alert) => {
                                const isCrit = alert.severity === "critical";
                                const isMaj = alert.severity === "major";
                                return (
                                  <div
                                    key={alert.alert_id}
                                    role={isCrit ? "alert" : "status"}
                                    className={`rounded-xl border p-2.5 text-xs ${
                                      isCrit
                                        ? "border-rose-600 bg-rose-50 text-rose-950"
                                        : isMaj
                                          ? "border-amber-400 bg-amber-50 text-amber-950"
                                          : "border-sky-300 bg-sky-50/80 text-sky-950"
                                    }`}
                                  >
                                    <div className="flex flex-wrap items-start justify-between gap-2">
                                      <div className="flex min-w-0 flex-1 items-start gap-2">
                                        {isCrit ? (
                                          <AlertOctagon className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                                        ) : isMaj ? (
                                          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" aria-hidden="true" />
                                        ) : (
                                          <Info className="mt-0.5 h-4 w-4 shrink-0 text-sky-700" aria-hidden="true" />
                                        )}
                                        <div className="min-w-0 space-y-0.5">
                                          <div className="font-extrabold">{alert.title_es}</div>
                                          <p className="text-[11px] leading-relaxed">{alert.detail_es}</p>
                                          <div className="text-[10px] font-semibold opacity-80">
                                            {alert.suggested_check_es} · Fuente: {alert.source}
                                          </div>
                                        </div>
                                      </div>
                                      {alert.quick_fix_label_es && alert.quick_fix_patch && (
                                        <button
                                          type="button"
                                          onClick={() => applyPosologyAlertPatchToDraftRow(row, alert.quick_fix_patch!)}
                                          className={`shrink-0 rounded-lg px-2.5 py-1.5 text-[11px] font-extrabold text-white transition ${
                                            isCrit
                                              ? "bg-rose-700 hover:bg-rose-800"
                                              : isMaj
                                                ? "bg-amber-700 hover:bg-amber-800"
                                                : "bg-sky-700 hover:bg-sky-800"
                                          }`}
                                        >
                                          {alert.quick_fix_label_es}
                                        </button>
                                      )}
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          )}

                          {/* Row 1: Structured Dose + Unit + Frequency + Duration */}
                          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-12">
                            <div className="grid grid-cols-12 gap-1.5 lg:col-span-3">
                              <label className="col-span-6 space-y-1">
                                <span className="block text-[10.5px] font-bold text-slate-600">Dosis / toma</span>
                                <input
                                  type="text"
                                  inputMode="decimal"
                                  value={row.rawDoseInput}
                                  onChange={(e) => {
                                    const raw = e.target.value.replace(",", ".");
                                    const num = Number(raw);
                                    updateDraftRow(row.id, {
                                      rawDoseInput: raw,
                                      doseValue: raw.trim() && Number.isFinite(num) && num > 0 ? num : null,
                                      doseOrigin: "manual",
                                    });
                                  }}
                                  placeholder={ref?.typical_regimens?.[0] ? `Ej: ${ref.typical_regimens[0].dose_value}` : "Ej: 40"}
                                  className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-bold text-slate-900"
                                />
                              </label>
                              <label className="col-span-6 space-y-1">
                                <span className="block text-[10.5px] font-bold text-slate-600">Unidad</span>
                                <select
                                  value={row.doseUnit}
                                  onChange={(e) =>
                                    updateDraftRow(row.id, {
                                      doseUnit: e.target.value as PosologyUnit,
                                      doseOrigin: "manual",
                                    })
                                  }
                                  className="w-full rounded-lg border border-slate-300 bg-white px-1.5 py-1.5 text-xs font-semibold text-slate-900"
                                >
                                  {POSOLOGY_UNITS.map((u) => (
                                    <option key={u} value={u}>
                                      {u}
                                      {ref?.canonical_unit === u ? " (hab.)" : ""}
                                    </option>
                                  ))}
                                </select>
                              </label>
                            </div>

                            <label className="space-y-1 lg:col-span-3">
                              <span className="block text-[10.5px] font-bold text-slate-600">Frecuencia</span>
                              <select
                                value={row.frequencyCode}
                                onChange={(e) => {
                                  const nextFreq = e.target.value as PosologyFrequencyCode;
                                  const nextTod: PosologyTimeOfDay =
                                    nextFreq === "q24h_fasting"
                                      ? "fasting"
                                      : nextFreq === "q24h_pm"
                                        ? "pm"
                                        : row.timeOfDay || "am";
                                  updateDraftRow(row.id, {
                                    frequencyCode: nextFreq,
                                    frequencyEs: getFrequencyLabelEs(nextFreq),
                                    timeOfDay: nextTod,
                                    scheduleSlotEs: buildScheduleSlotForFrequency({
                                      frequencyCode: nextFreq,
                                      timeOfDay: nextTod,
                                      weekdays: row.weekdays,
                                      weeklyDay: row.weeklyDay,
                                      isHospitalIvOnly: row.isHospitalIvOnly,
                                    }),
                                  });
                                }}
                                className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs font-semibold text-slate-900"
                              >
                                {FREQUENCY_OPTIONS.map((f) => (
                                  <option key={f.code} value={f.code}>
                                    {f.label_es}
                                  </option>
                                ))}
                              </select>
                            </label>

                            <label className="space-y-1 lg:col-span-3">
                              <span className="block text-[10.5px] font-bold text-slate-600">Horario sugerido</span>
                              <input
                                type="text"
                                value={row.scheduleSlotEs}
                                onChange={(e) => updateDraftRow(row.id, { scheduleSlotEs: e.target.value })}
                                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                              />
                            </label>

                            <div className="space-y-1 lg:col-span-3">
                              <span className="block text-[10.5px] font-bold text-slate-600">Duración</span>
                              <select
                                value={row.durationEs}
                                onChange={(e) => {
                                  const val = e.target.value;
                                  const mDays = /^(\d+)\s*d[ií]as/i.exec(val);
                                  updateDraftRow(row.id, {
                                    durationEs: val,
                                    durationDays: mDays ? Number(mDays[1]) : null,
                                  });
                                }}
                                className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-900"
                              >
                                {!DURATION_PRESETS.includes(row.durationEs) && (
                                  <option value={row.durationEs}>{row.durationEs}</option>
                                )}
                                {DURATION_PRESETS.map((dur) => (
                                  <option key={dur} value={dur}>
                                    {dur}
                                  </option>
                                ))}
                              </select>
                              <div className="flex flex-wrap gap-1 pt-0.5">
                                {QUICK_DRAFT_DURATION_PILLS.map((dp) => {
                                  const active =
                                    dp.days === null ? row.durationDays === null && /cr[oó]nico|continuo/i.test(row.durationEs) : row.durationDays === dp.days;
                                  return (
                                    <button
                                      key={dp.label}
                                      type="button"
                                      onClick={() =>
                                        updateDraftRow(row.id, {
                                          durationDays: dp.days,
                                          durationEs: dp.text,
                                        })
                                      }
                                      className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold ${
                                        active
                                          ? "bg-teal-800 text-white"
                                          : "bg-white text-slate-700 ring-1 ring-slate-200 hover:bg-teal-50"
                                      }`}
                                    >
                                      {dp.label}
                                    </button>
                                  );
                                })}
                              </div>
                            </div>
                          </div>

                          {/* Conditional Weekday Picker (Días específicos) & Jornada (Cada 48h / 72h / semanal / PRN) */}
                          {(row.frequencyCode === "specific_weekdays" || row.frequencyCode === "weekly" || showFlexibleTod) && (
                            <div className="flex flex-wrap items-center gap-2 rounded-lg bg-indigo-50/75 px-2.5 py-2 text-[11px] ring-1 ring-indigo-200">
                              {row.frequencyCode === "specific_weekdays" && (
                                <div className="flex flex-wrap items-center gap-1">
                                  <span className="font-extrabold text-indigo-950">Días:</span>
                                  {DRAFT_WEEKDAYS.map((wd) => {
                                    const isSel = row.weekdays.includes(wd);
                                    return (
                                      <button
                                        key={wd}
                                        type="button"
                                        title={WEEKDAY_FULL_ES[wd]}
                                        aria-pressed={isSel}
                                        onClick={() => {
                                          const nextDays = isSel
                                            ? row.weekdays.length > 1
                                              ? row.weekdays.filter((d) => d !== wd)
                                              : row.weekdays
                                            : sortWeekdays([...row.weekdays, wd]);
                                          updateDraftRow(row.id, {
                                            weekdays: nextDays,
                                            scheduleSlotEs: buildScheduleSlotForFrequency({
                                              frequencyCode: "specific_weekdays",
                                              timeOfDay: row.timeOfDay,
                                              weekdays: nextDays,
                                            }),
                                          });
                                        }}
                                        className={`h-6 w-6 rounded-md text-[10.5px] font-extrabold ${
                                          isSel
                                            ? "bg-indigo-800 text-white"
                                            : "bg-white text-indigo-900 ring-1 ring-indigo-300"
                                        }`}
                                      >
                                        {wd}
                                      </button>
                                    );
                                  })}
                                  {DRAFT_WEEKDAY_PRESETS.map((pre) => (
                                    <button
                                      key={pre.label}
                                      type="button"
                                      onClick={() =>
                                        updateDraftRow(row.id, {
                                          weekdays: pre.days,
                                          scheduleSlotEs: buildScheduleSlotForFrequency({
                                            frequencyCode: "specific_weekdays",
                                            timeOfDay: row.timeOfDay,
                                            weekdays: pre.days,
                                          }),
                                        })
                                      }
                                      className="rounded-md bg-white px-1.5 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200 hover:bg-indigo-100"
                                    >
                                      {pre.label}
                                    </button>
                                  ))}
                                </div>
                              )}
                              {row.frequencyCode === "weekly" && (
                                <div className="flex flex-wrap items-center gap-1">
                                  <span className="font-extrabold text-indigo-950">Día fijo:</span>
                                  {DRAFT_WEEKDAYS.map((wd) => (
                                    <button
                                      key={wd}
                                      type="button"
                                      title={WEEKDAY_FULL_ES[wd]}
                                      onClick={() =>
                                        updateDraftRow(row.id, {
                                          weeklyDay: wd,
                                          scheduleSlotEs: buildScheduleSlotForFrequency({
                                            frequencyCode: "weekly",
                                            timeOfDay: row.timeOfDay,
                                            weeklyDay: wd,
                                          }),
                                        })
                                      }
                                      className={`h-6 w-6 rounded-md text-[10.5px] font-extrabold ${
                                        row.weeklyDay === wd
                                          ? "bg-indigo-800 text-white"
                                          : "bg-white text-indigo-900 ring-1 ring-indigo-300"
                                      }`}
                                    >
                                      {wd}
                                    </button>
                                  ))}
                                </div>
                              )}
                              {showFlexibleTod && (
                                <div className="flex flex-wrap items-center gap-1">
                                  <span className="font-extrabold text-indigo-950">Jornada:</span>
                                  {TIME_OF_DAY_OPTIONS.map((tod) => (
                                    <button
                                      key={tod.code}
                                      type="button"
                                      onClick={() =>
                                        updateDraftRow(row.id, {
                                          timeOfDay: tod.code,
                                          scheduleSlotEs: buildScheduleSlotForFrequency({
                                            frequencyCode: row.frequencyCode,
                                            timeOfDay: tod.code,
                                            weekdays: row.weekdays,
                                            weeklyDay: row.weeklyDay,
                                          }),
                                        })
                                      }
                                      className={`rounded-md px-2 py-0.5 text-[10.5px] font-bold ${
                                        row.timeOfDay === tod.code
                                          ? "bg-teal-800 text-white"
                                          : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-teal-50"
                                      }`}
                                    >
                                      {tod.short_es}
                                    </button>
                                  ))}
                                </div>
                              )}
                            </div>
                          )}

                          {/* Row 2: Meal timing + Full multi-line Patient Recommendations (ZERO truncation!) */}
                          <div className="grid gap-2.5 lg:grid-cols-12">
                            <div className="space-y-1.5 lg:col-span-5">
                              <label className="block space-y-1">
                                <span className="block text-[10.5px] font-bold text-slate-600">
                                  Uso con comidas / separación
                                </span>
                                <input
                                  type="text"
                                  value={row.foodInstructionEs}
                                  onChange={(e) => updateDraftRow(row.id, { foodInstructionEs: e.target.value })}
                                  className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                                />
                              </label>
                              {!row.isHospitalIvOnly && (
                                <div className="flex flex-wrap gap-1">
                                  {QUICK_DRAFT_MEAL_CHIPS.slice(0, 4).map((chip) => (
                                    <button
                                      key={chip}
                                      type="button"
                                      onClick={() => updateDraftRow(row.id, { foodInstructionEs: chip })}
                                      className="rounded-md bg-white px-1.5 py-0.5 text-[10px] font-semibold text-slate-600 ring-1 ring-slate-200 hover:bg-teal-50 hover:text-teal-900"
                                    >
                                      {chip.split("(")[0].trim()}
                                    </button>
                                  ))}
                                </div>
                              )}
                            </div>
                            <label className="space-y-1 lg:col-span-7">
                              <span className="block text-[10.5px] font-bold text-slate-600">
                                Recomendaciones e indicación clara para el paciente (editable)
                              </span>
                              <textarea
                                rows={2}
                                value={row.patientNoteEs}
                                onChange={(e) => updateDraftRow(row.id, { patientNoteEs: e.target.value })}
                                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs leading-relaxed text-slate-900"
                              />
                            </label>
                          </div>

                          {/* Compact SmPC Reference Bar (Max daily dose + Organ/Age cues + Verifiable Source) */}
                          {ref && (
                            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-1.5 text-[10.5px] text-slate-600">
                              <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5">
                                {(ref.effective_max_daily_dose || ref.max_daily_dose) && (
                                  <span>
                                    <strong>Tope diario ref.:</strong>{" "}
                                    {ref.effective_max_daily_dose ?? ref.max_daily_dose} {ref.canonical_unit}/día
                                    {ref.effective_cap_reason_es ? ` (${ref.effective_cap_reason_es})` : ""}
                                  </span>
                                )}
                                {ref.organ_and_age_cues_es?.[0] && (
                                  <span className="text-teal-900 font-semibold">
                                    · {ref.organ_and_age_cues_es[0]}
                                  </span>
                                )}
                              </div>
                              <div className="shrink-0 font-semibold text-slate-500">
                                {ref.official_reference_url ? (
                                  <a
                                    href={ref.official_reference_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1 text-teal-800 hover:underline"
                                  >
                                    {ref.official_source}
                                    <ExternalLink className="h-2.5 w-2.5" aria-hidden="true" />
                                  </a>
                                ) : (
                                  <span>Fuente: {ref.official_source}</span>
                                )}
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* General note & optional clinician header (local only, 0% PHI) */}
                <div className="grid gap-3 sm:grid-cols-2 text-xs">
                  <label className="space-y-1">
                    <span className="block font-bold text-slate-700">Recomendaciones generales / control</span>
                    <textarea
                      rows={2}
                      value={draftGeneralNote}
                      onChange={(e) => setDraftGeneralNote(e.target.value)}
                      className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                    />
                  </label>
                  <label className="space-y-1">
                    <span className="block font-bold text-slate-700">Médico / Centro (opcional, solo impreso local)</span>
                    <input
                      type="text"
                      value={draftClinicianName}
                      onChange={(e) => setDraftClinicianName(e.target.value)}
                      placeholder="Ej: Dr./Dra. — Medicina Interna / Consultorio (0 % PHI)"
                      className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs text-slate-900"
                    />
                  </label>
                </div>

                {/* Clinician Confirmation + Single Print Button */}
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200 bg-teal-50/70 p-3.5">
                  <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-bold text-teal-950">
                    <input
                      type="checkbox"
                      checked={draftConfirmed}
                      onChange={(e) => setDraftConfirmed(e.target.checked)}
                      className="h-4 w-4 rounded border-teal-600 text-teal-800 focus:ring-teal-700"
                    />
                    Confirmo que he revisado y ajustado este borrador para entregarlo al paciente
                  </label>
                  <button
                    type="button"
                    disabled={!draftConfirmed || draftRows.length === 0}
                    onClick={() => {
                      if (!IS_NATIVE_SHELL) {
                        window.print();
                        return;
                      }
                      const lines: string[] = [
                        `CONCOMITANT PASCAL v${APP_VERSION} · Hoja de Indicaciones para el Paciente (0 % PHI)`,
                        ...(draftClinicianName.trim() ? [`Profesional / Centro: ${draftClinicianName.trim()}`] : []),
                        "",
                        ...draftRows.map(
                          (row, idx) =>
                            `${idx + 1}. ${row.drugEs} (${row.statusTag === "nuevo_cambio" ? "Cambio propuesto" : "Continúa"}) — ${formatDraftRowPosologyLine(row)}\n   Horario: ${row.scheduleSlotEs} · Duración: ${row.durationEs}\n   Comidas/separación: ${row.foodInstructionEs}${row.doNotCrush ? " · NO TRITURAR" : ""}${row.patientNoteEs ? `\n   Indicaciones: ${row.patientNoteEs}` : ""}`,
                        ),
                        ...(draftGeneralNote.trim() ? ["", `Recomendaciones generales: ${draftGeneralNote.trim()}`] : []),
                        "",
                        "Material informativo de apoyo (No-SaMD · 0 % PHI). No sustituye la evaluación ni prescripción médica.",
                      ];
                      void shareNativeDocumentFile({
                        filename: "pascal-hoja-paciente.txt",
                        title: "Hoja de Indicaciones · Concomitant Pascal",
                        textContent: lines.join("\n"),
                      });
                    }}
                    className="inline-flex min-h-[40px] items-center gap-2 rounded-xl bg-teal-900 px-5 py-2 text-xs font-extrabold text-white shadow-sm transition hover:bg-teal-950 disabled:cursor-not-allowed disabled:opacity-45"
                  >
                    <Printer className="h-4 w-4" aria-hidden="true" />
                    {IS_NATIVE_SHELL
                      ? "Confirmar y Compartir / Guardar Hoja para el Paciente"
                      : "Confirmar e Imprimir / Guardar PDF para el Paciente"}
                  </button>
                </div>
              </section>
            )}

            {/* CAPA 1: DDI & Mechanism (with visible verifiable source citations for Apple 1.4.1!) */}
            <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="inline-flex items-center gap-1.5 text-sm font-extrabold text-slate-950">
                  <ShieldAlert className="h-4 w-4 text-rose-700" aria-hidden="true" />
                  Capa 1 · Interacciones (DDI), Duplicidades y Vías CYP/Transporte
                </h3>
                {radarSummary.allDdis.length > 3 && (
                  <button
                    type="button"
                    onClick={() => setShowAllDdis((v) => !v)}
                    className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-bold text-slate-700 hover:bg-slate-100"
                  >
                    {showAllDdis ? "Mostrar solo Top-3" : `Ver todas (${radarSummary.allDdis.length})`}
                  </button>
                )}
              </div>
              {radarSummary.allDdis.length === 0 && radarSummary.dups.length === 0 ? (
                <p className="text-xs text-emerald-800 font-semibold">
                  ✓ Sin interacciones farmacocinéticas/farmacodinámicas ni duplicidades detectadas entre los fármacos ingresados.
                </p>
              ) : (
                <div className="space-y-2">
                  {radarSummary.dups.map((dup) => (
                    <div
                      key={`dup:${dup.inn_en}:${dup.title_es}`}
                      className="rounded-xl border border-rose-200 bg-rose-50/70 p-3 text-xs"
                    >
                      <div className="font-extrabold text-rose-950">Duplicidad: {dup.title_es}</div>
                      <p className="mt-0.5 text-rose-900">{dup.clinical_detail_es}</p>
                    </div>
                  ))}
                  {(showAllDdis ? radarSummary.allDdis : radarSummary.allDdis.slice(0, 3)).map((ddi) => (
                    <div
                      key={ddi.finding_id}
                      className={`rounded-xl border p-3 text-xs ${
                        ddi.severity === "major"
                          ? "border-rose-200 bg-rose-50/60"
                          : "border-amber-200 bg-amber-50/50"
                      }`}
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-extrabold uppercase ${
                            ddi.severity === "major"
                              ? "bg-rose-700 text-white"
                              : "bg-amber-700 text-white"
                          }`}
                        >
                          {ddi.severity === "major" ? "Mayor / Crítica" : "Moderada"}
                        </span>
                        <span className="font-extrabold text-slate-950">{ddi.title_es}</span>
                      </div>
                      <p className="mt-1 leading-relaxed text-slate-700">{ddi.management_es}</p>
                      {ddi.source && (
                        <div className="mt-1.5 flex flex-wrap items-center gap-2 text-[10.5px] text-slate-500">
                          <span>Fuente: {ddi.source}</span>
                          {ddi.evidence_url && (
                            <a
                              href={ddi.evidence_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-0.5 font-semibold text-teal-800 underline hover:text-teal-950"
                            >
                              Ver referencia oficial <ExternalLink className="h-2.5 w-2.5" aria-hidden="true" />
                            </a>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* CAPA 2: Consolidated BAP-Rx Plan (deduplicated!) + Expandable Per-Node 0ms Lens & Stock Cross-Out */}
            <section className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-xs space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="inline-flex items-center gap-1.5 text-sm font-extrabold text-indigo-950">
                  <Sparkles className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Capa 2 · Plan Consolidado BAP-Rx (Pirámide I–IV · 5 Lentes · Stock en 0 ms)
                </h3>
                {radarSummary.bundleStatusBadge && (
                  <span className="rounded-full bg-indigo-100 px-2.5 py-0.5 text-[10.5px] font-extrabold text-indigo-950">
                    {radarSummary.bundleStatusBadge}
                  </span>
                )}
              </div>

              {/* Consolidated Bundle Steps — 1 clear line per real change (zero repetitive cards!) */}
              {radarSummary.bundleActiveSteps.length > 0 ? (
                <div className="space-y-2">
                  {radarSummary.bundleActiveSteps.map((step, idx) => (
                    <div
                      key={`bstep:${step.option_id}:${idx}`}
                      className="rounded-xl border border-teal-200 bg-teal-50/45 p-3 text-xs space-y-1"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-extrabold text-teal-950">
                          {idx + 1}. ★ {formatStepHeadline(step)}
                        </span>
                        <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                          {step.action_type === "deprescribe"
                            ? "Consolidar / retirar duplicado"
                            : step.action_type === "switch_drug"
                              ? "Sustitución verificada en conjunto"
                              : "Ajuste / protocolo"}
                        </span>
                      </div>
                      <p className="text-[11px] text-slate-700">
                        {step.mbe_basis_es || step.mechanism_basis_es || step.summary_es}
                      </p>
                      {step.suggested_timing_note_es && (
                        <div className="text-[10.5px] font-semibold text-teal-900">
                          🕒 {step.suggested_timing_note_es}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs font-semibold text-emerald-800">
                  ✓ No se requieren sustituciones activas en el Grafo BAP-Rx para este esquema.
                </p>
              )}

              {/* Expandable Per-Node 5-Lens Switcher & 0 ms Stock Cross-Out */}
              {radarSummary.recrownedProblems.length > 0 && (
                <div className="border-t border-slate-100 pt-2.5 space-y-2.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setShowDetailedNodes((v) => !v)}
                      className="inline-flex items-center gap-1.5 rounded-lg border border-indigo-200 bg-indigo-50/60 px-3 py-1.5 text-[11px] font-bold text-indigo-950 hover:bg-indigo-100"
                    >
                      {showDetailedNodes ? (
                        <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                      ) : (
                        <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                      )}
                      {showDetailedNodes
                        ? "Ocultar desglose por conflicto y tachado de stock"
                        : `Explorar 5 lentes BAP-Rx y tachar stock en 0 ms (${radarSummary.recrownedProblems.length} conflictos)`}
                    </button>
                    {crossedOutInns.length > 0 && (
                      <button
                        type="button"
                        onClick={() => setCrossedOutInns([])}
                        className="inline-flex items-center gap-1 rounded-lg border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-900 hover:bg-indigo-100"
                      >
                        <RotateCcw className="h-3 w-3" aria-hidden="true" />
                        Restaurar stock tachado ({crossedOutInns.length})
                      </button>
                    )}
                  </div>

                  {showDetailedNodes && (
                    <div className="space-y-2.5">
                      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Selector de lente clínico BAP-Rx en 0 ms">
                        {LENS_OPTIONS.map((lens) => (
                          <button
                            key={lens.id}
                            type="button"
                            aria-pressed={activeLensId === lens.id}
                            onClick={() => setActiveLensId(lens.id)}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                              activeLensId === lens.id
                                ? "bg-indigo-900 text-white shadow-2xs"
                                : "border border-slate-200 bg-slate-50 text-slate-700 hover:bg-indigo-50"
                            }`}
                          >
                            {lens.short}
                          </button>
                        ))}
                      </div>

                      <div className="space-y-2">
                        {radarSummary.recrownedProblems.map(({ prob, winner }) => (
                          <div
                            key={prob.problem_id}
                            className="rounded-xl border border-indigo-100 bg-indigo-50/35 p-3 text-xs space-y-1.5"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-extrabold text-slate-950">{prob.title_es}</span>
                              {prob.decision_geometry && (
                                <span className="rounded-full bg-white px-2 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                                  {prob.decision_geometry === "robust_consensus"
                                    ? "Consenso 5 lentes"
                                    : prob.decision_geometry === "explicit_tradeoff"
                                      ? "Trade-off entre lentes"
                                      : "Viabilidad acotada"}
                                </span>
                              )}
                            </div>
                            {winner && (
                              <div className="rounded-lg border border-teal-200 bg-white p-2.5 space-y-1">
                                <div className="flex flex-wrap items-center justify-between gap-2">
                                  <span className="font-extrabold text-teal-950">★ {winner.title_es}</span>
                                  {winner.replacement_drug_inn_en &&
                                    (winner.action_type === "switch_drug" || winner.action_type === "add_enabler") && (
                                      <button
                                        type="button"
                                        onClick={() =>
                                          setCrossedOutInns((prev) =>
                                            prev.includes(winner.replacement_drug_inn_en!.toLowerCase())
                                              ? prev
                                              : [...prev, winner.replacement_drug_inn_en!.toLowerCase()],
                                          )
                                        }
                                        className="rounded-md border border-slate-300 bg-slate-50 px-2 py-0.5 text-[10px] font-bold text-slate-700 hover:border-rose-300 hover:bg-rose-50 hover:text-rose-900"
                                      >
                                        No hay {winner.replacement_drug_es || winner.replacement_drug_inn_en} (tachar 0 ms)
                                      </button>
                                    )}
                                </div>
                                {winner.bap_evidence_weight_label_es && (
                                  <div className="text-[10.5px] font-semibold text-indigo-800">
                                    ▲ {winner.bap_evidence_weight_label_es}
                                  </div>
                                )}
                                <p className="text-[11px] text-slate-700">
                                  {winner.bap_rationale_es || winner.mbe_guideline_basis_es || winner.mechanism_basis_es}
                                </p>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </section>

            {/* CAPAS 3, 4 y 5 en cuadrícula limpia */}
            <div className="grid gap-4 md:grid-cols-3">
              {/* CAPA 3: PK-Temporal */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Clock className="h-4 w-4 text-amber-700" aria-hidden="true" />
                  Capa 3 · Guardia PK-Temporal
                </h3>
                {radarSummary.pkCards.length === 0 ? (
                  <p className="text-[11.5px] text-slate-600">
                    Sin ventanas obligatorias de lavado, cola ultra-larga ni des-inducción activas.
                  </p>
                ) : (
                  <ul className="space-y-2 text-[11px]">
                    {radarSummary.pkCards.map((pk) => (
                      <li key={pk.id} className="rounded-lg border border-amber-200 bg-amber-50/70 p-2">
                        <div className="font-bold text-amber-950">{pk.headline}</div>
                        {pk.washout && <p className="mt-0.5 text-amber-900">{pk.washout}</p>}
                        {pk.steady && <p className="mt-0.5 text-slate-700">{pk.steady}</p>}
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              {/* CAPA 4: RAM 7-Cluster & SmPC §4.8 */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Activity className="h-4 w-4 text-teal-700" aria-hidden="true" />
                  Capa 4 · RAM &amp; SmPC §4.8
                </h3>
                <div className="text-[11px] font-semibold text-slate-700">
                  Carga anticolinérgica (ACB):{" "}
                  <span className={radarSummary.acbTotal >= 3 ? "font-extrabold text-rose-700" : "font-bold text-teal-800"}>
                    {radarSummary.acbTotal}
                  </span>
                </div>
                {radarSummary.adrClusters &&
                  radarSummary.adrClusters.clusters.some((c) => c.band !== "bajo") && (
                    <div className="flex flex-wrap gap-1">
                      {radarSummary.adrClusters.clusters
                        .filter((c) => c.band !== "bajo")
                        .slice(0, 4)
                        .map((c) => (
                          <span
                            key={c.cluster_id}
                            className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                              c.band === "elevado"
                                ? "bg-rose-100 text-rose-900"
                                : "bg-amber-100 text-amber-950"
                            }`}
                          >
                            {c.label_es} ({c.band})
                          </span>
                        ))}
                    </div>
                  )}
                {radarSummary.smpcBadges.length > 0 ? (
                  <ul className="space-y-1 text-[11px]">
                    {radarSummary.smpcBadges.slice(0, 4).map((b) => (
                      <li key={`${b.drug}:${b.badge}`} className="rounded-md bg-teal-50 px-2 py-1 text-teal-950">
                        <strong>{b.drug}:</strong> {b.badge}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-[11px] text-slate-600">
                    Evaluación mecanística sin sesgo por conteos crudos FAERS.
                  </p>
                )}
              </section>

              {/* CAPA 5: Offline Regulatory (FDA Boxed / EMA ▲) */}
              <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs space-y-2">
                <h3 className="inline-flex items-center gap-1.5 text-xs font-extrabold text-slate-950">
                  <Layers className="h-4 w-4 text-indigo-700" aria-hidden="true" />
                  Capa 5 · Regulatoria 100 % Offline
                </h3>
                {radarSummary.boxedDrugs.length === 0 &&
                radarSummary.emaTriDrugs.length === 0 &&
                radarSummary.pregAlerts.length === 0 &&
                radarSummary.organAlerts.length === 0 ? (
                  <p className="text-[11.5px] text-emerald-800 font-semibold">
                    ✓ Sin Boxed Warnings ni Triángulo Negro EMA ▲ en los fármacos consultados.
                  </p>
                ) : (
                  <ul className="space-y-1.5 text-[11px]">
                    {radarSummary.emaTriDrugs.map((p) => (
                      <li key={`tri:${p.drug_inn_en}`} className="rounded-lg bg-slate-900 px-2 py-1 font-bold text-white">
                        ▲ {p.drug_inn_es}: Seguimiento adicional EMA/AEMPS
                      </li>
                    ))}
                    {radarSummary.boxedDrugs.slice(0, 4).map((p) => (
                      <li key={`box:${p.drug_inn_en}`} className="rounded-lg border border-rose-200 bg-rose-50 px-2 py-1 text-rose-950">
                        <strong>Boxed · {p.drug_inn_es}:</strong>{" "}
                        {trimAtWordBoundary(p.boxed_warning_excerpt || "Advertencia de recuadro negro en ficha técnica.", 150)}
                      </li>
                    ))}
                    {radarSummary.pregAlerts.slice(0, 2).map((p) => (
                      <li key={`preg:${p.drug_inn_en}`} className="rounded-lg border border-rose-300 bg-rose-100/70 px-2 py-1 text-rose-950">
                        <strong>Embarazo · {p.drug_inn_es}:</strong>{" "}
                        {trimAtWordBoundary(p.pregnancy_alert_es || "", 150)}
                      </li>
                    ))}
                    {radarSummary.drivingDrugs.length > 0 && (
                      <li className="rounded-lg bg-amber-50 px-2 py-1 font-semibold text-amber-950">
                        🚗 Precaución conducción: {radarSummary.drivingDrugs.map((d) => d.drug_inn_es).join(", ")}
                      </li>
                    )}
                  </ul>
                )}
              </section>
            </div>

            {/* Bottom Bridge to Full Cockpit + Quick Print Draft Trigger */}
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-teal-200 bg-gradient-to-r from-teal-50 to-indigo-50 p-4">
              <div className="flex items-center gap-2 text-xs text-slate-800">
                <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>
                  ¿Listo para entregar al paciente o profundizar con <strong>PGx, petitorio completo o Dossier PDF</strong>?
                </span>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={draftLoading}
                  onClick={() => void buildAndOpenPatientDraft()}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-900 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-950"
                >
                  <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                  Borrador e Imprimir para Paciente
                </button>
                <Link
                  href={fullAppHref}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-teal-800 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-teal-900"
                >
                  Análisis Completo
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* DEDICATED CLEAN PRINTABLE PATIENT INDICATIONS SHEET (ONLY visible on print!) */}
      {draftOpen && draftRows.length > 0 && (
        <article className="hidden print:block bg-white p-6 text-slate-950">
          <header className="border-b-2 border-teal-800 pb-3 mb-4 flex items-start justify-between gap-4">
            <div>
              <h1 className="text-xl font-extrabold text-teal-950">
                Hoja de Indicaciones de Medicamentos para el Paciente
              </h1>
              <p className="text-xs text-slate-600 mt-0.5">
                Plan revisado y confirmado por su profesional tratante · Generado con Concomitant Pascal (0 % datos personales almacenados)
              </p>
            </div>
            <div className="text-right text-xs text-slate-600">
              <div>Fecha: {new Date().toLocaleDateString("es")}</div>
              {draftClinicianName && <div className="font-bold text-slate-900">{draftClinicianName}</div>}
            </div>
          </header>

          {acceptedDraftChanges.length > 0 && (
            <section className="mb-4 rounded-xl border border-amber-400 bg-amber-50 p-3">
              <h2 className="text-sm font-extrabold text-amber-950 mb-1.5">
                Cambios importantes en su tratamiento desde hoy:
              </h2>
              <ul className="list-disc pl-5 space-y-1 text-xs text-slate-900">
                {acceptedDraftChanges.map((ch) => (
                  <li key={`pr-ch:${ch.id}`}>
                    <strong>{ch.labelEs}</strong>
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="mb-4">
            <h2 className="text-sm font-extrabold text-slate-950 mb-2">
              Cómo tomar sus medicamentos (horarios, comidas y duración):
            </h2>
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b-2 border-slate-300 bg-slate-100 text-left">
                  <th className="p-2 font-extrabold">Medicamento y dosis</th>
                  <th className="p-2 font-extrabold">Frecuencia y horario</th>
                  <th className="p-2 font-extrabold">Uso con comidas</th>
                  <th className="p-2 font-extrabold">Duración e indicaciones</th>
                </tr>
              </thead>
              <tbody>
                {draftRows.map((row) => (
                  <tr key={`pr-row:${row.id}`} className="border-b border-slate-200 align-top">
                    <td className="p-2">
                      <div className="font-extrabold text-slate-950">{row.drugEs}</div>
                      <div className="font-semibold text-teal-900">{formatDraftRowPosologyLine(row)}</div>
                      {row.statusTag === "nuevo_cambio" && (
                        <div className="text-[10px] font-bold text-teal-800 uppercase">Nuevo ajuste</div>
                      )}
                      {row.isNarrowTi && (
                        <div className="text-[10px] font-bold text-amber-900">Margen estrecho · seguir control</div>
                      )}
                      {row.doNotCrush && (
                        <div className="text-[10px] font-bold text-amber-900">No triturar ni partir</div>
                      )}
                    </td>
                    <td className="p-2">
                      <div className="font-bold">{row.frequencyEs}</div>
                      <div className="text-slate-700">{row.scheduleSlotEs}</div>
                    </td>
                    <td className="p-2 text-slate-800">{row.foodInstructionEs}</td>
                    <td className="p-2">
                      <div className="font-semibold text-slate-900">{row.durationEs}</div>
                      <div className="text-slate-700 mt-0.5">{row.patientNoteEs}</div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>

          {draftGeneralNote && (
            <section className="mb-3 rounded-lg border border-slate-300 bg-slate-50 p-3 text-xs">
              <div className="font-extrabold text-slate-900 mb-0.5">Indicaciones generales:</div>
              <p className="text-slate-800">{draftGeneralNote}</p>
            </section>
          )}

          {draftRedFlags.length > 0 && (
            <section className="mb-4 rounded-lg border border-rose-300 bg-rose-50 p-3 text-xs">
              <div className="font-extrabold text-rose-950 mb-1">
                Cuándo consultar de inmediato a su médico o urgencias:
              </div>
              <ul className="list-disc pl-5 space-y-0.5 text-rose-950">
                {draftRedFlags.map((rf, i) => (
                  <li key={`rf:${i}`}>{rf}</li>
                ))}
              </ul>
            </section>
          )}

          <footer className="mt-6 pt-3 border-t border-slate-300 flex items-end justify-between text-[10.5px] text-slate-600">
            <div>
              No suspenda ni cambie sus medicamentos sin consultar a su médico o farmacéutico.
              <br />
              Herramienta informativa de apoyo (Concomitant Pascal v{APP_VERSION} · No-SaMD).
            </div>
            <div className="w-56 border-t border-slate-500 pt-1 text-center font-semibold text-slate-800">
              Firma y timbre del profesional
            </div>
          </footer>
        </article>
      )}

      <Footer viewMode="professional" />
    </div>
  );
}
