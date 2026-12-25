"use client";

import dynamic from "next/dynamic";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRightLeft,
  Award,
  BookOpenCheck,
  Building2,
  CalendarPlus,
  CalendarRange,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardCheck,
  Compass,
  Dna,
  ExternalLink,
  FlaskConical,
  GitBranch,
  Globe,
  GraduationCap,
  Landmark,
  Link2,
  Lock,
  Mail,
  Printer,
  QrCode,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { getDrugPosologyReference } from "@/lib/api";
import { IS_NATIVE_SHELL } from "@/lib/brand";
import { downloadPlanIcs, formatResumeDateEs } from "@/lib/calendarIcs";
import { assessQrPayloadCapacity } from "@/lib/caseCodec";
import { copyTextSafe } from "@/lib/mobileUtils";
import { formatPgxSourceLabel } from "@/lib/pgxDiplotypeClient";
import {
  applyDuplicationResolutionToPosologies,
  applyOptimizerBundleToPlan,
  applySwitchConductaToPosologies,
  findTargetDrugInRegimen,
  type SwitchLinkRecord,
} from "@/lib/planSwitchSync";
import {
  applyAgreedPlanToSchedule,
  buildCriticalAlertsFingerprint,
  evaluatePosologyAlerts,
  hasAgreedPlanContent,
} from "@/lib/posologySafety";
import {
  FREE_ANON_OPTIMIZER_RUNS,
  buildRegimenFingerprint,
  getRemainingFreeOptimizerRuns,
  hydrateOptimizerQuotaState,
  isExemptFromOptimizerQuota,
  readOptimizerQuotaState,
  recordRealOptimizerRun,
  subscribeProStateChanges,
  type OptimizerQuotaState,
} from "@/lib/proLicense";
import type {
  AgreedActionPlan,
  AgreedDrugPosology,
  AgreedPgxAdjustment,
  AgreedPlanDecision,
  AnalyzeResponse,
  DrugPosologyReference,
  DuplicateIngredientAlert,
  DuplicateResolutionCandidate,
  ExploratorySelectableDrug,
  ExternalConditionAlternativeLineInput,
  FullResolutionBundle,
  GraphOptimizationPath,
  PgxConstancyAction,
  PgxFinding,
  PlanBatchRegimenMutation,
  PlanEvidenceBasisKind,
  PosologyFrequencyCode,
  PosologyUnit,
  PrintableScheduleConfig,
  SimulatedReplacementOption,
  TherapeuticOption,
} from "@/lib/types";
import { AdjustedPillboxPreview } from "./AdjustedPillboxPreview";
import { DuplicationResolverCard, getDuplicationResolutionState } from "./DuplicationResolverCard";
import { PosologyPlanEditor } from "./PosologyPlanEditor";
import { getProfessionalAttestedRole } from "./ProfessionalGateModal";
import { QrCodeSvg } from "./QrCodeSvg";
import { MobilePatientHandoffSheet } from "./MobilePatientHandoffSheet";

const RegimenOptimizerModal = dynamic(
  () => import("./RegimenOptimizerModal").then((m) => m.RegimenOptimizerModal),
  { ssr: false },
);

interface ActionPlanBuilderProps {
  data: AnalyzeResponse;
  isHospitalMode?: boolean;
  agreedPlan: AgreedActionPlan | null;
  onChangePlan: (plan: AgreedActionPlan | null) => void;
  extraPosologyRefs?: Record<string, DrugPosologyReference>;
  onAddExtraPosologyRef?: (ref: DrugPosologyReference) => void;
  onApplyPlanSwapToAnalysis?: (params: {
    addDrugName?: string;
    replaceDrugName?: string | null;
    batchMutations?: PlanBatchRegimenMutation[];
    nextPlan: AgreedActionPlan;
    sourceLabel: string;
    appliedBundle?: FullResolutionBundle;
  }) => void;
  onGraphBundleApplied?: (bundle: FullResolutionBundle, sourceLabel: string) => void;
  scheduleConfig?: PrintableScheduleConfig | null;
  returnShareUrl: string;
  onPrintAgreedPlan: () => void;
  onPrintAdjustedPillbox?: () => void;
  onJumpToGuidelines?: () => void;
  onJumpToSchedule?: () => void;
  onOpenPgxModal?: (tab?: "upload" | "raw_dna" | "paste" | "guided", gene?: string) => void;
  externalConditionLines?: ExternalConditionAlternativeLineInput[];
  pascalDxDiseaseId?: string | null;
  pascalDxDiseaseNameEs?: string | null;
  isProActive?: boolean;
  isCurrentRunPreset?: boolean;
  externalOptimizerLaunchTick?: number;
  onOpenProModal?: (tab?: "license" | "branding") => void;
}

type PlanCategoryTab = "all" | "hospital_4axis" | "pgx" | "mechanism" | "guidelines" | "mbe" | "ddi_pgx";

interface EnrichedPlanCandidate extends TherapeuticOption {
  category: Exclude<PlanCategoryTab, "all">;
  evidence_kind: PlanEvidenceBasisKind;
  evidence_basis_es: string;
  evidence_grade_es?: string;
  linked_guideline_ref?: string;
  local_country_badge?: string;
  mbe_safety_status?: "compatible_basic" | "caution_in_profile" | "already_active" | "not_evaluated";
  is_duplicate_of_ddi?: boolean;
  selectable_mbe_drugs?: ExploratorySelectableDrug[];
  /** Explicit safe same-class drug(s) to replace in MBE options; null/empty means add-on ONLY (never suspend bystander drugs!). */
  mbe_replace_target_es?: string | null;
}

const UMBRELLA_GUIDELINE_IDS = new Set([
  "pgx_cpic_fda_aemps",
  "hiv_tb_who_consolidated",
  "ambulatory_thyroid_gout_geriatrics",
  "common_infections_who_aware_idsa",
]);

const KIND_BADGE: Record<PlanEvidenceBasisKind, { label: string; style: string }> = {
  duplication: {
    label: "Duplicidad resuelta",
    style: "bg-rose-100 text-rose-950 ring-rose-300",
  },
  hospital_4axis: {
    label: "Ajuste 4-Ejes Hospitalario",
    style: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
  pgx_adjustment: {
    label: "Ajuste Farmacogenético (PGx)",
    style: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
  local_guideline: {
    label: "Guía Int. + Local",
    style: "bg-teal-100 text-teal-950 ring-teal-300",
  },
  international_guideline: {
    label: "Guía Internacional",
    style: "bg-indigo-100 text-indigo-950 ring-indigo-300",
  },
  ebm_exploratory: {
    label: "Alternativa MBE",
    style: "bg-violet-100 text-violet-950 ring-violet-300",
  },
  mechanism_function: {
    label: "Función / Mecanismo",
    style: "bg-sky-100 text-sky-950 ring-sky-300",
  },
  ddi_pgx: {
    label: "Cruce / PGx",
    style: "bg-amber-100 text-amber-950 ring-amber-300",
  },
  clinical_monitoring: {
    label: "Seguimiento clínico",
    style: "bg-slate-100 text-slate-800 ring-slate-300",
  },
};

function formatOrgWithYear(organization: string, year: number): string {
  const cleanOrg = organization.trim();
  if (!year || cleanOrg.includes(String(year))) return cleanOrg;
  return `${cleanOrg} (${year})`;
}

export function ActionPlanBuilder({
  data,
  isHospitalMode = false,
  agreedPlan,
  onChangePlan,
  extraPosologyRefs: externalExtraRefs,
  onAddExtraPosologyRef,
  onApplyPlanSwapToAnalysis,
  onGraphBundleApplied,
  scheduleConfig,
  returnShareUrl,
  onPrintAgreedPlan,
  onPrintAdjustedPillbox,
  onJumpToGuidelines,
  onJumpToSchedule,
  onOpenPgxModal,
  externalConditionLines = [],
  pascalDxDiseaseId = null,
  pascalDxDiseaseNameEs = null,
  isProActive = false,
  isCurrentRunPreset = false,
  externalOptimizerLaunchTick = 0,
  onOpenProModal,
}: ActionPlanBuilderProps) {
  const [copiedReturn, setCopiedReturn] = useState(false);
  const [categoryTab, setCategoryTab] = useState<PlanCategoryTab>("all");
  const [conductsExpanded, setConductsExpanded] = useState(false);
  const [showAllInAllTab, setShowAllInAllTab] = useState(false);
  const [pillboxPreviewOpen, setPillboxPreviewOpen] = useState(false);
  const [localExtraPosologyRefs, setLocalExtraPosologyRefs] = useState<Record<string, DrugPosologyReference>>({});
  const [linkedByOption, setLinkedByOption] = useState<Record<string, SwitchLinkRecord>>({});
  const [autoExpandInn, setAutoExpandInn] = useState<string | null>(null);
  const [loadingRefInns, setLoadingRefInns] = useState<Record<string, boolean>>({});
  const [optimizerOpen, setOptimizerOpen] = useState(false);
  const [optimizerQuotaModalOpen, setOptimizerQuotaModalOpen] = useState(false);
  const [optimizerQuota, setOptimizerQuota] = useState<OptimizerQuotaState>(() => readOptimizerQuotaState());
  const lastLaunchTickRef = useRef(externalOptimizerLaunchTick);

  useEffect(() => {
    let cancelled = false;
    void hydrateOptimizerQuotaState().then((st) => {
      if (!cancelled) setOptimizerQuota(st);
    });
    const unsub = subscribeProStateChanges(() => {
      setOptimizerQuota(readOptimizerQuotaState());
    });
    return () => {
      cancelled = true;
      unsub();
    };
  }, []);

  const handleRequestOpenOptimizer = useCallback(() => {
    const activeDrugs = (data.drugs || []).filter((d) => d.drug.resolved && !d.drug.is_paused_by_md);
    const medCount = activeDrugs.length;
    const majorConflictCount =
      (data.clinical_brief_30s?.tier1_count || 0) +
      (data.duplicate_alerts?.length || 0) +
      (data.allergy_alerts?.length || 0);
    const fp = buildRegimenFingerprint(activeDrugs.map((d) => d.drug.inn_en));
    const currentQuota = readOptimizerQuotaState();
    const exempt = isExemptFromOptimizerQuota({
      medCount,
      majorConflictCount,
      careSetting: data.profile_echo?.care_setting,
      isPreset: isCurrentRunPreset,
      hasActiveLicense: isProActive,
      isHospitalUnlocked: isHospitalMode,
      runFingerprint: fp,
      quotaState: currentQuota,
    });
    if (exempt) {
      setOptimizerOpen(true);
      return;
    }
    if (getRemainingFreeOptimizerRuns(currentQuota) > 0) {
      const updated = recordRealOptimizerRun(fp);
      setOptimizerQuota(updated);
      setOptimizerOpen(true);
      return;
    }
    setOptimizerQuotaModalOpen(true);
  }, [data, isCurrentRunPreset, isProActive, isHospitalMode]);

  useEffect(() => {
    if (externalOptimizerLaunchTick > 0 && externalOptimizerLaunchTick !== lastLaunchTickRef.current) {
      lastLaunchTickRef.current = externalOptimizerLaunchTick;
      handleRequestOpenOptimizer();
    }
  }, [externalOptimizerLaunchTick, handleRequestOpenOptimizer]);

  const alertGeneratingDrugCount = useMemo(() => {
    const flagged = new Set<string>();
    for (const inter of data.interactions || []) {
      if (inter.actionability_tier === "avoid_modify" || inter.actionability_tier === "adjust_monitor") {
        for (const inn of inter.involved_drugs_en || []) flagged.add(inn.toLowerCase());
      }
    }
    for (const ph of data.phenoconversions || []) {
      if (ph.perpetrator_en) flagged.add(ph.perpetrator_en.toLowerCase());
      if (ph.victim_en) flagged.add(ph.victim_en.toLowerCase());
    }
    for (const al of data.allergy_alerts || []) {
      if (al.drug_inn_en) flagged.add(al.drug_inn_en.toLowerCase());
    }
    for (const dup of data.duplicate_alerts || []) {
      if (dup.severity === "major") {
        for (const inn of dup.involved_inns_en || [dup.inn_en]) {
          if (inn) flagged.add(inn.toLowerCase());
        }
      }
    }
    for (const ref of data.posology_references || []) {
      if (ref.is_contraindicated_in_profile) flagged.add(ref.inn_en.toLowerCase());
    }
    for (const hf of data.hospital_safety?.findings || []) {
      if ((hf.severity === "critical" || hf.severity === "major") && hf.drug_inn_en) {
        flagged.add(hf.drug_inn_en.toLowerCase());
      }
    }
    return flagged.size;
  }, [data]);
  const extraPosologyRefs = externalExtraRefs ?? localExtraPosologyRefs;
  const handleAddExtraRef = (ref: DrugPosologyReference) => {
    if (onAddExtraPosologyRef) {
      onAddExtraPosologyRef(ref);
    } else {
      setLocalExtraPosologyRefs((prev) => ({ ...prev, [ref.inn_en.toLowerCase()]: ref }));
    }
  };
  const attestedRole = getProfessionalAttestedRole();

  const posologyRefsByInn = useMemo(() => {
    const map: Record<string, DrugPosologyReference> = {};
    for (const r of data.posology_references || []) {
      map[r.inn_en.toLowerCase()] = r;
    }
    for (const [k, v] of Object.entries(extraPosologyRefs)) {
      map[k.toLowerCase()] = v;
    }
    return map;
  }, [data.posology_references, extraPosologyRefs]);

  const availableGuidelineRefs = useMemo(() => {
    const guides = data.clinical_guidelines || [];
    return guides.map((g) => {
      const orgLabel = formatOrgWithYear(g.organization, g.evidence_year);
      const localPart = g.local_delta
        ? `Local (${g.local_delta.country_name_es}): ${g.local_delta.authority_name_es}`
        : null;
      const shortRef = localPart
        ? `${g.domain_label_es} · ${orgLabel} + ${g.local_delta!.authority_name_es} (${g.local_delta!.country_iso2})`
        : `${g.domain_label_es} · ${orgLabel}`;
      return {
        guideline_id: g.guideline_id,
        domain_label_es: g.domain_label_es,
        orgLabel,
        localPart,
        localCountryIso2: g.local_delta?.country_iso2 || null,
        localCountryName: g.local_delta?.country_name_es || null,
        localProgram: g.local_delta?.program_label_es || null,
        shortRef,
        matchedDrugs: g.matched_drugs_es,
        officialUrl: g.official_source_url,
      };
    });
  }, [data.clinical_guidelines]);

  const { hosp4AxisOptions, pgxOptions, ddiOptions, mechOptions, guideOptions, mbeOptions, allOptions, relevantPgxFindings } = useMemo(() => {
    const hosp4List: EnrichedPlanCandidate[] = [];
    const pgxList: EnrichedPlanCandidate[] = [];
    const ddiList: EnrichedPlanCandidate[] = [];
    const mechList: EnrichedPlanCandidate[] = [];
    const guideList: EnrichedPlanCandidate[] = [];
    const mbeList: EnrichedPlanCandidate[] = [];
    const relevantPgx: PgxFinding[] = [];
    const seen = new Set<string>();

    // -1. Hospitalario 4-Axis structured adjustments (strictly inside Hospitalario mode, v2.29.0)
    if (isHospitalMode && data.hospital_safety?.findings?.length) {
      const axisLabelMap: Record<string, string> = {
        renal: "Eje Renal",
        hepatic: "Eje Hepático",
        metabolic_electrolyte: "Eje Metabólico/Electrolitos",
        nutritional_route: "Eje Nutrición/Sonda/Vía",
      };
      for (const f of data.hospital_safety.findings) {
        const axLabel = axisLabelMap[f.axis] || "4-Ejes";
        const hBasis = `${axLabel} · ${f.source_citation}`;
        const hGrade =
          f.severity === "critical"
            ? "Prioridad crítica 4-Ejes"
            : f.severity === "major"
              ? "Ajuste mayor 4-Ejes"
              : "Vigilancia 4-Ejes";
        for (const opt of f.structured_options || []) {
          if (!seen.has(opt.option_id)) {
            seen.add(opt.option_id);
            hosp4List.push({
              ...opt,
              category: "hospital_4axis",
              evidence_kind: "hospital_4axis",
              evidence_basis_es: hBasis,
              evidence_grade_es: opt.evidence_grade_label_es || hGrade,
            });
          }
        }
      }
    }

    // 0. Pharmacogenetic (PGx) structured options — prioritized first when patient genotype is confirmed!
    for (const ds of data.drugs) {
      for (const pgx of ds.pgx_findings) {
        if (
          pgx.using_known_genotype ||
          pgx.evidence_status === "exploratory_raw_unconfirmed" ||
          pgx.requires_pre_rx_test ||
          pgx.actionability_tier === "avoid_modify"
        ) {
          relevantPgx.push(pgx);
        }
        const gradeLabel =
          pgx.cpic_level.includes("FDA") || pgx.cpic_level.includes("AEMPS") || pgx.cpic_level.includes("EMA")
            ? pgx.cpic_level
            : `CPIC Nivel ${pgx.cpic_level}`;
        const genoTag = pgx.using_known_genotype
          ? ` (${pgx.known_diplotype ? `${pgx.known_diplotype} · ` : ""}${pgx.known_phenotype})`
          : "";
        const srcTag = pgx.using_known_genotype && pgx.genotype_source_context
          ? ` · ${formatPgxSourceLabel(pgx.genotype_source_context, "es")}`
          : "";
        const pgxBasis = `Farmacogenética ${pgx.gene}${genoTag}${srcTag} · ${gradeLabel}`;
        for (const alt of pgx.structured_alternatives) {
          if (!seen.has(alt.option_id)) {
            seen.add(alt.option_id);
            pgxList.push({
              ...alt,
              category: "pgx",
              evidence_kind: "pgx_adjustment",
              evidence_basis_es: pgxBasis,
              evidence_grade_es: alt.evidence_grade_label_es || gradeLabel,
            });
          }
        }
      }
    }

    // 1. DDI structured therapeutic options (explicitly citing DDI pathway / source)
    for (const inter of data.interactions) {
      const pathwayTag = inter.shared_pathways[0] ? ` (${inter.shared_pathways[0]})` : "";
      const srcLabel = inter.source?.trim() || "Referencia clínica DDI";
      const ddiBasis = `Interacción ${inter.drug_a_es} + ${inter.drug_b_es}${pathwayTag} · ${srcLabel}`;
      const ddiGrade =
        inter.severity === "major"
          ? "Prioridad alta DDI"
          : inter.severity === "moderate"
            ? "Ajuste / vigilancia DDI"
            : "Seguridad DDI";
      for (const alt of inter.structured_alternatives) {
        if (!seen.has(alt.option_id)) {
          seen.add(alt.option_id);
          ddiList.push({
            ...alt,
            category: "ddi_pgx",
            evidence_kind: "ddi_pgx",
            evidence_basis_es: ddiBasis,
            evidence_grade_es: ddiGrade,
          });
        }
      }
    }

    // Suppress noisy same-family swaps on classes that already have an active same-class duplication
    // (e.g. don't suggest replacing Atorvastatin with Simvastatin when Atorvastatin + Rosuvastatin must first be reconciled!)
    const duplicatedInns = new Set<string>(
      (data.duplicate_alerts || [])
        .filter((d) => d.duplication_kind === "same_class")
        .flatMap((d) => (d.involved_inns_en || []).map((x) => x.toLowerCase())),
    );
    // 1B. Function & Mechanism-of-Action clean alternatives from live same-family comparator (e.g., Fexuprazán P-CAB & Rabeprazol for Clopidogrel + Omeprazol!)
    const ddiMentionBlob = ddiList.map((d) => `${d.label_es} ${d.rationale_es}`).join(" ").toLowerCase();
    for (const comp of data.family_comparisons || []) {
      const trigMatch = findTargetDrugInRegimen(comp.trigger_drug_es, data.drugs);
      if (trigMatch && duplicatedInns.has(trigMatch.drug.inn_en.toLowerCase())) {
        continue;
      }
      const fnLabel = comp.therapeutic_function_es?.trim() || comp.family_label_es;
      const cleanOpts = (comp.options || []).filter(
        (opt) => !opt.is_current_in_regimen && !opt.has_cyp_clash,
      );
      for (const opt of cleanOpts) {
        const mechId = `mech_${comp.family_id}_${opt.inn_en}`;
        if (seen.has(mechId)) continue;
        seen.add(mechId);
        const cleanDrugDisp = opt.inn_es.split(" (")[0].split(" / ")[0].trim();
        const cleanDrugTok = cleanDrugDisp.toLowerCase();
        const alreadyMentionedInDdi = Boolean(cleanDrugTok && ddiMentionBlob.includes(cleanDrugTok));
        const mechDetail = opt.mechanism_of_action_es?.trim() || opt.cyp_note_es;
        const isPublicFriendly =
          /genérico|financiado|sns|cesfam|pública|universal/i.test(opt.public_formulary_es);
        mechList.push({
          option_id: mechId,
          action_type: "switch_drug",
          target_drug_es: comp.trigger_drug_es,
          label_es: `Sustituir ${comp.trigger_drug_es} por ${opt.inn_es} — misma función (${fnLabel})`,
          rationale_es: `${opt.cyp_note_es}. ${opt.public_formulary_es}.`,
          public_formulary_friendly: isPublicFriendly,
          monitoring_labs: [],
          replacement_drug_inn_en: opt.inn_en,
          replacement_drug_es: cleanDrugDisp,
          category: "mechanism",
          evidence_kind: "mechanism_function",
          evidence_basis_es: `Función (${fnLabel}) · Mecanismo: ${mechDetail}`,
          evidence_grade_es: "Mecanismo sin cruce CYP",
          is_duplicate_of_ddi: alreadyMentionedInDdi,
        });
      }
    }
    // Prioritize distinct-mechanism alternatives (e.g. Fexuprazán P-CAB, Rabeprazol) before options already listed in Cruces / PGx
    mechList.sort((a, b) => Number(Boolean(a.is_duplicate_of_ddi)) - Number(Boolean(b.is_duplicate_of_ddi)));

    // Index drug -> recommendation grade & drug-specific rationale from drug_guideline_matches
    const gradeByGuidelineId = new Map<string, string>();
    const rationaleByGuidelineId = new Map<string, string>();
    for (const dm of data.drug_guideline_matches || []) {
      if (dm.guideline_id && dm.recommendation_grade_es && !gradeByGuidelineId.has(dm.guideline_id)) {
        gradeByGuidelineId.set(dm.guideline_id, dm.recommendation_grade_es);
      }
      if (dm.guideline_id && dm.clinical_rationale_es && !rationaleByGuidelineId.has(dm.guideline_id)) {
        rationaleByGuidelineId.set(dm.guideline_id, dm.clinical_rationale_es);
      }
    }

    // 2. International + Local Country Guideline Conductas (no arbitrary 5-card truncation!)
    for (const guide of data.clinical_guidelines || []) {
      const orgLabel = formatOrgWithYear(guide.organization, guide.evidence_year);
      const hasLocal = Boolean(guide.local_delta);
      const isUmbrella = Boolean(guide.is_umbrella || UMBRELLA_GUIDELINE_IDS.has(guide.guideline_id));
      const basisLabel = hasLocal
        ? `${orgLabel} + Local (${guide.local_delta!.country_name_es}): ${guide.local_delta!.authority_name_es}`
        : `Guía Internacional ${orgLabel}`;
      const shortRef = hasLocal
        ? `${guide.domain_label_es} · ${orgLabel} + ${guide.local_delta!.authority_name_es} (${guide.local_delta!.country_iso2})`
        : `${guide.domain_label_es} · ${orgLabel}`;
      const targetDrugs = guide.matched_drugs_es.slice(0, 2).join(" + ") || guide.domain_label_es;
      const gradeLabel = gradeByGuidelineId.get(guide.guideline_id) || "Guía oficial vigente";

      const alignId = `guide_align_${guide.guideline_id}`;
      if (!seen.has(alignId)) {
        seen.add(alignId);
        const drugSpecificNote = rationaleByGuidelineId.get(guide.guideline_id);
        const goalSnippet = isUmbrella && drugSpecificNote
          ? `${drugSpecificNote} `
          : guide.reference_goals_es?.[0]
            ? `Meta de referencia: ${guide.reference_goals_es[0].replace(/\.+$/, "")}. `
            : "";
        const localSnippet = guide.local_delta
          ? `Cobertura local (${guide.local_delta.country_name_es}): ${guide.local_delta.formulary_alignment_es}`
          : guide.first_line_summary_es;
        guideList.push({
          option_id: alignId,
          action_type: "monitor_keep",
          target_drug_es: targetDrugs,
          label_es: hasLocal
            ? `Alinear esquema a ${guide.domain_label_es} (${orgLabel}) y adaptación local (${guide.local_delta!.country_name_es})`
            : `Alinear esquema a guía ${guide.domain_label_es} (${orgLabel})`,
          rationale_es: `${goalSnippet}${localSnippet}`.trim(),
          public_formulary_friendly: hasLocal,
          monitoring_labs: guide.monitoring_anchors_es.slice(0, 2),
          category: "guidelines",
          evidence_kind: hasLocal ? "local_guideline" : "international_guideline",
          evidence_basis_es: basisLabel,
          evidence_grade_es: gradeLabel,
          linked_guideline_ref: shortRef,
          local_country_badge: hasLocal
            ? `${guide.local_delta!.country_name_es} · ${guide.local_delta!.authority_name_es}`
            : undefined,
        });
      }

      // Skip generic multi-condition umbrella cautions that list unrelated drugs (e.g. thiopurines/tacrolimus on a Clopidogrel case!)
      if (!isUmbrella && guide.avoid_or_caution_es.length > 0) {
        const cautionId = `guide_caution_${guide.guideline_id}`;
        if (!seen.has(cautionId)) {
          seen.add(cautionId);
          const cautionText = guide.avoid_or_caution_es[0];
          const trimmedCaution =
            cautionText.length > 102 ? `${cautionText.slice(0, 99).trim()}…` : cautionText;
          guideList.push({
            option_id: cautionId,
            action_type: "monitor_keep",
            target_drug_es: guide.matched_drugs_es[0] || guide.domain_label_es,
            label_es: `Precaución clave de guía: ${trimmedCaution}`,
            rationale_es:
              guide.monitoring_anchors_es[0] ||
              guide.key_decision_anchors_es[0] ||
              `Seguimiento recomendado por ${orgLabel}.`,
            public_formulary_friendly: false,
            monitoring_labs: guide.monitoring_anchors_es.slice(0, 1),
            category: "guidelines",
            evidence_kind: hasLocal ? "local_guideline" : "international_guideline",
            evidence_basis_es: basisLabel,
            evidence_grade_es: "Seguridad de guía",
            linked_guideline_ref: shortRef,
          });
        }
      }

      // 3. Exploratory EBM (MBE) Alternatives for this guideline (keep intraclass stockout siblings selectable!)
      const sortedMbe = [...(guide.exploratory_alternatives || [])]
        .filter(
          (alt) =>
            !alt.already_in_regimen ||
            (alt.selectable_drugs || []).some((sd) => !sd.already_in_regimen),
        )
        .sort((a, b) => {
          const rank = (s: string) => (s === "compatible_basic" ? 0 : s === "not_evaluated" ? 1 : 2);
          return rank(a.profile_safety_status) - rank(b.profile_safety_status);
        });

      for (const alt of sortedMbe) {
        const mbeId = `mbe_${alt.option_id}`;
        if (seen.has(mbeId)) continue;
        seen.add(mbeId);
        const linkedTarget =
          alt.linked_active_drugs_es && alt.linked_active_drugs_es.length > 0
            ? alt.linked_active_drugs_es.slice(0, 2).join(" / ")
            : guide.matched_drugs_es[0] || guide.domain_label_es;
        const shortClass = alt.drug_or_class_es.split(" (")[0].trim();
        const shortWhen =
          alt.when_absent_or_needed_es.length > 74
            ? `${alt.when_absent_or_needed_es.slice(0, 71).trim()}…`
            : alt.when_absent_or_needed_es;
        const availableMbeChips = (alt.selectable_drugs || []).filter((sd) => !sd.already_in_regimen);
        const firstMbeChip = availableMbeChips[0] || null;
        const safeReplaceTarget = alt.replaces_active_drugs_es?.[0] || null;
        const mbeTargetLabel = safeReplaceTarget || linkedTarget;
        mbeList.push({
          option_id: mbeId,
          action_type: safeReplaceTarget ? "switch_drug" : "dose_adjust",
          target_drug_es: mbeTargetLabel,
          label_es: `Ajuste MBE — valorar ${shortClass}: ${shortWhen}`,
          rationale_es: alt.benefit_vs_first_line_es,
          public_formulary_friendly: hasLocal,
          monitoring_labs: [],
          replacement_drug_inn_en: firstMbeChip?.inn_en || alt.example_inns_en?.[0] || null,
          replacement_drug_es: firstMbeChip?.query_value || null,
          selectable_mbe_drugs: availableMbeChips,
          mbe_replace_target_es: safeReplaceTarget,
          category: "mbe",
          evidence_kind: "ebm_exploratory",
          evidence_basis_es: hasLocal
            ? `MBE (${orgLabel} + ${guide.local_delta!.country_name_es})`
            : `MBE · ${orgLabel}`,
          evidence_grade_es: alt.evidence_grade_es,
          linked_guideline_ref: shortRef,
          mbe_safety_status: alt.profile_safety_status,
        });
      }
    }

    const nonDupMech = mechList.filter((m) => !m.is_duplicate_of_ddi);
    const combined: EnrichedPlanCandidate[] = [...hosp4List, ...pgxList, ...ddiList, ...nonDupMech, ...guideList, ...mbeList];
    if (combined.length === 0) {
      const fallback: EnrichedPlanCandidate = {
        option_id: "monitor_keep_current",
        action_type: "monitor_keep",
        target_drug_es: "Esquema completo",
        label_es: "Mantener esquema actual respetando horarios del pastillero y señales de vigilancia",
        rationale_es: "Sin modificaciones obligatorias detectadas; seguimiento clínico habitual.",
        public_formulary_friendly: true,
        monitoring_labs: [],
        category: "ddi_pgx",
        evidence_kind: "clinical_monitoring",
        evidence_basis_es: "Revisión farmacoterapéutica en consulta · Concomitant Pascal",
        evidence_grade_es: "Seguimiento habitual",
      };
      ddiList.push(fallback);
      combined.push(fallback);
    }

    return {
      hosp4AxisOptions: hosp4List,
      pgxOptions: pgxList,
      ddiOptions: ddiList,
      mechOptions: mechList,
      guideOptions: guideList,
      mbeOptions: mbeList,
      allOptions: combined,
      relevantPgxFindings: relevantPgx,
    };
  }, [data, isHospitalMode]);

  const displayedOptions = useMemo(() => {
    if (categoryTab === "hospital_4axis") return hosp4AxisOptions;
    if (categoryTab === "pgx") return pgxOptions;
    if (categoryTab === "mechanism") return mechOptions;
    if (categoryTab === "guidelines") return guideOptions;
    if (categoryTab === "mbe") return mbeOptions;
    if (categoryTab === "ddi_pgx") return ddiOptions;
    if (showAllInAllTab || allOptions.length <= 8) return allOptions;
    // Balanced preview across all pillars: Hospitalario 4-Ejes + PGx + DDI + Function/Mechanism + Guidelines + MBE!
    const picked: EnrichedPlanCandidate[] = [];
    const seenIds = new Set<string>();
    const addSlice = (list: EnrichedPlanCandidate[], maxN: number) => {
      for (const item of list.slice(0, maxN)) {
        if (!seenIds.has(item.option_id)) {
          seenIds.add(item.option_id);
          picked.push(item);
        }
      }
    };
    const novelMech = mechOptions.filter((m) => !m.is_duplicate_of_ddi);
    addSlice(hosp4AxisOptions, 3);
    addSlice(pgxOptions, 2);
    addSlice(ddiOptions, 2);
    addSlice(novelMech.length > 0 ? novelMech : mechOptions, 2);
    addSlice(guideOptions, 2);
    addSlice(mbeOptions, 2);
    for (const item of allOptions) {
      if (picked.length >= 9) break;
      if (!seenIds.has(item.option_id)) {
        seenIds.add(item.option_id);
        picked.push(item);
      }
    }
    return picked;
  }, [categoryTab, showAllInAllTab, allOptions, hosp4AxisOptions, pgxOptions, ddiOptions, mechOptions, guideOptions, mbeOptions]);

  // Combine DDI monitoring orders + Guideline-linked lab exam references (deduplicated!)
  const availableLabOptions = useMemo(() => {
    const list: Array<{ label: string; sourceHint: string }> = [];
    const seen = new Set<string>();
    for (const ord of data.monitoring_orders || []) {
      const k = ord.test_name_es.trim().toLowerCase();
      if (!k || seen.has(k)) continue;
      seen.add(k);
      list.push({ label: ord.test_name_es.trim(), sourceHint: ord.timing_es || "Cruce / perfil" });
    }
    for (const exam of data.lab_exam_guides || []) {
      const label = exam.title_clinical_es.trim();
      const k = label.toLowerCase();
      if (!k || seen.has(k)) continue;
      seen.add(k);
      list.push({
        label,
        sourceHint: exam.reference_source_label_es || "Guía clínica",
      });
    }
    return list;
  }, [data.monitoring_orders, data.lab_exam_guides]);

  const currentPlan: AgreedActionPlan = useMemo(
    () =>
      agreedPlan || {
        decisions: [],
        posologies: [],
        follow_up_labs: [],
        clinician_note_es: "",
        follow_up_days: 14,
        created_date_iso: new Date().toISOString().slice(0, 10),
        guideline_references_es: [],
        critical_override_fingerprint: null,
      },
    [agreedPlan],
  );
  const latestPlanRef = useRef<AgreedActionPlan>(currentPlan);
  latestPlanRef.current = currentPlan;

  const selectedRefs = currentPlan.guideline_references_es || [];
  const currentPosologies = useMemo(
    () => currentPlan.posologies || [],
    [currentPlan.posologies],
  );
  const currentPgxAdjustments = useMemo(
    () => currentPlan.pgx_adjustments || [],
    [currentPlan.pgx_adjustments],
  );

  const handleRecordPgxConstancia = (pgx: PgxFinding, action: PgxConstancyAction) => {
    const adjId = `pgx_const_${pgx.drug_inn_en.toLowerCase()}_${pgx.gene}`;
    const gradeLabel =
      pgx.cpic_level.includes("FDA") || pgx.cpic_level.includes("AEMPS") || pgx.cpic_level.includes("EMA")
        ? pgx.cpic_level
        : `CPIC Nivel ${pgx.cpic_level}`;
    const isExp = pgx.evidence_status === "exploratory_raw_unconfirmed";
    const genoSummary = isExp
      ? `${pgx.gene}${pgx.known_diplotype ? ` ${pgx.known_diplotype}` : ""}${pgx.known_phenotype ? ` (${pgx.known_phenotype})` : ""} [DATOS CRUDOS SIN CONFIRMAR]`
      : pgx.using_known_genotype
        ? `${pgx.gene}${pgx.known_diplotype ? ` ${pgx.known_diplotype}` : ""} (${pgx.known_phenotype})`
        : `${pgx.gene} (sin test previo)`;
    const firstSwitchAlt = pgx.structured_alternatives.find(
      (a) => a.action_type === "switch_drug" && a.replacement_drug_es,
    );
    const repEs = action === "switch" ? firstSwitchAlt?.replacement_drug_es || null : null;
    const repEn = action === "switch" ? firstSwitchAlt?.replacement_drug_inn_en || null : null;

    const targetedName =
      pgx.confidence_profile?.targeted_test_name_es || `Test farmacogenético clínico dirigido ${pgx.gene}`;
    const targetedTat = pgx.confidence_profile?.typical_tat_es
      ? ` · TAT ${pgx.confidence_profile.typical_tat_es}`
      : "";

    const summaryByAction: Record<PgxConstancyAction, string> = {
      switch: repEs
        ? `Sustituir ${pgx.drug_inn_es} por ${repEs} por ${genoSummary} (${gradeLabel})`
        : `Cambiar ${pgx.drug_inn_es} a alternativa no dependiente de ${pgx.gene} (${genoSummary})`,
      dose_adjust: `Ajustar dosis de ${pgx.drug_inn_es} por ${genoSummary} (${gradeLabel})`,
      avoid: `Evitar / suspender ${pgx.drug_inn_es} por riesgo farmacogenético ${genoSummary} (${gradeLabel})`,
      keep_confirmed: isExp
        ? `Mantener ${pgx.drug_inn_es} bajo vigilancia mientras se confirma ${pgx.gene} en laboratorio clínico (dato crudo sin confirmar)`
        : `Mantener ${pgx.drug_inn_es} sin cambios: ${genoSummary} confirmado compatible (${gradeLabel})`,
      order_test: `Solicitar ${targetedName}${targetedTat} antes/durante ${pgx.drug_inn_es} (${gradeLabel})`,
      confirm_exploratory_lab: `Solicitar ${targetedName}${targetedTat} (señal sin confirmar en datos crudos; mantener sin cambios bruscos en ${pgx.drug_inn_es})`,
    };

    const nextAdj: AgreedPgxAdjustment = {
      id: adjId,
      gene: pgx.gene,
      phenotype: pgx.known_phenotype,
      diplotype: pgx.known_diplotype || null,
      source_context: pgx.genotype_source_context || "clinician_record",
      evidence_status: pgx.evidence_status || "clinical_confirmed",
      assay_modality: pgx.assay_modality || "validated_pgx_report",
      certainty_band: pgx.confidence_profile?.certainty_band || null,
      targeted_test_name_es: pgx.confidence_profile?.targeted_test_name_es || null,
      technique_limitations_es: pgx.technique_limitations_es || null,
      target_drug_en: pgx.drug_inn_en.toLowerCase(),
      target_drug_es: pgx.drug_inn_es,
      action,
      replacement_drug_es: repEs,
      evidence_basis_es: isExp
        ? `Datos crudos SIN CONFIRMAR (${formatPgxSourceLabel(pgx.genotype_source_context, "es")}) · ${gradeLabel}`
        : `${gradeLabel} · ${pgx.guideline_name}`,
      summary_es: summaryByAction[action],
    };

    const nextPgxAdjustments = [
      ...currentPgxAdjustments.filter((a) => a.id !== adjId),
      nextAdj,
    ];

    // Also record as a visible AgreedPlanDecision with evidence_kind: "pgx_adjustment"
    const decisionActionType: TherapeuticOption["action_type"] =
      action === "switch"
        ? "switch_drug"
        : action === "dose_adjust"
          ? "dose_adjust"
          : action === "avoid"
            ? "pause_temporary"
            : "monitor_keep";
    const nextDec: AgreedPlanDecision = {
      option_id: adjId,
      action_type: decisionActionType,
      target_drug_es: pgx.drug_inn_es,
      label_es: summaryByAction[action],
      resume_days: null,
      evidence_basis_es: `PGx ${genoSummary} · ${gradeLabel}`,
      evidence_kind: "pgx_adjustment",
      evidence_grade_es: gradeLabel,
    };
    const nextDecisions = [
      ...currentPlan.decisions.filter((d) => d.option_id !== adjId),
      nextDec,
    ];

    // Synchronize Step 2 Posology automatically!
    let nextPosologies = [...currentPosologies];
    let needsFetchKey: string | null = null;
    let needsFetchDisp: string | null = null;
    const pgxNote = `Ajuste PGx: ${genoSummary}`.slice(0, 68);
    if (action === "switch" || action === "avoid") {
      const syncRes = applySwitchConductaToPosologies({
        optionId: adjId,
        isSelecting: true,
        actionType: "switch_drug",
        targetDrugEs: pgx.drug_inn_es,
        labelEs: summaryByAction[action],
        replacementInnEn: repEn,
        replacementDisplayEs: repEs,
        currentPosologies,
        dataDrugs: data.drugs,
        posologyRefsByInn,
        linkedByOption,
        customNoteEs: pgxNote,
      });
      nextPosologies = syncRes.nextPosologies;
      setLinkedByOption(syncRes.nextLinkedByOption);
      if (syncRes.addedReplacementKey) {
        setAutoExpandInn(syncRes.addedReplacementKey);
        if (syncRes.needsReferenceFetch) {
          needsFetchKey = syncRes.addedReplacementKey;
          needsFetchDisp = syncRes.addedReplacementDisplay || syncRes.addedReplacementKey;
        }
      }
    } else if (action === "dose_adjust") {
      const targetKey = pgx.drug_inn_en.toLowerCase();
      const idx = nextPosologies.findIndex((p) => p.drug_inn_en.toLowerCase() === targetKey);
      const ref = posologyRefsByInn[targetKey];
      if (idx >= 0) {
        nextPosologies[idx] = {
          ...nextPosologies[idx],
          status: "adjust",
          timing_note_es: pgxNote,
        };
      } else {
        const firstTyp = ref?.typical_regimens?.[0] || null;
        nextPosologies.push({
          drug_inn_en: targetKey,
          drug_display_es: pgx.drug_inn_es,
          status: "adjust",
          dose_value: firstTyp?.dose_value ?? null,
          dose_unit: (firstTyp?.unit as PosologyUnit | undefined) || (ref?.canonical_unit as PosologyUnit) || "mg",
          frequency_code: (firstTyp?.frequency_code as PosologyFrequencyCode | undefined) || (ref?.default_frequency_code as PosologyFrequencyCode) || "q24h_am",
          timing_note_es: pgxNote,
        });
      }
      setAutoExpandInn(targetKey);
    }

    let nextLabs = [...currentPlan.follow_up_labs];
    if (action === "order_test") {
      const testLab = pgx.confidence_profile?.targeted_test_name_es
        ? `${pgx.gene}: ${pgx.confidence_profile.targeted_test_name_es}`
        : `Test farmacogenético ${pgx.gene}`;
      if (!nextLabs.includes(testLab)) nextLabs = [...nextLabs, testLab];
    } else if (action === "confirm_exploratory_lab") {
      const confirmLab = pgx.confidence_profile?.targeted_test_name_es
        ? `Confirmatorio ${pgx.gene}: ${pgx.confidence_profile.targeted_test_name_es}`
        : `Test farmacogenético clínico confirmatorio ${pgx.gene}`;
      if (!nextLabs.includes(confirmLab)) nextLabs = [...nextLabs, confirmLab];
    }

    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      pgx_adjustments: nextPgxAdjustments,
      decisions: nextDecisions,
      posologies: nextPosologies,
      follow_up_labs: nextLabs,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    onChangePlan(nextPlan);

    if (needsFetchKey) {
      fetchAndBackfillPosologyRef(needsFetchKey, needsFetchDisp || needsFetchKey);
    }
  };

  const removePgxConstancia = (adjId: string) => {
    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      pgx_adjustments: currentPgxAdjustments.filter((a) => a.id !== adjId),
      decisions: currentPlan.decisions.filter((d) => d.option_id !== adjId),
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    onChangePlan(nextPlan);
  };

  const posologyAlerts = useMemo(
    () => evaluatePosologyAlerts(currentPosologies, data, extraPosologyRefs),
    [currentPosologies, data, extraPosologyRefs],
  );
  const criticalAlerts = useMemo(
    () => posologyAlerts.filter((a) => a.severity === "critical"),
    [posologyAlerts],
  );
  const criticalFingerprint = useMemo(
    () => buildCriticalAlertsFingerprint(criticalAlerts),
    [criticalAlerts],
  );
  const hasUnackedCritical =
    criticalAlerts.length > 0 &&
    currentPlan.critical_override_fingerprint !== criticalFingerprint;

  const hasPlanContent = hasAgreedPlanContent(currentPlan);

  // Live adjusted pillbox projection reflecting 2. Posología acordada in real time (100% WYSIWYG with printed sheet!)
  const adjustedPreviewSchedule = useMemo(
    () => applyAgreedPlanToSchedule(data.daily_schedule ?? null, currentPlan),
    [data.daily_schedule, currentPlan],
  );

  const handleResolveSameClassDuplication = ({
    dup,
    keepCandidate,
    stopCandidates,
  }: {
    dup: DuplicateIngredientAlert;
    keepCandidate: DuplicateResolutionCandidate;
    stopCandidates: DuplicateResolutionCandidate[];
  }) => {
    const classShort = (dup.class_label_es || dup.inn_es).split(" (")[0].trim();
    const stopNames = stopCandidates.map((c) => c.inn_es).join(" y ");
    const optionId = `dup_resolve_${dup.class_id || dup.inn_en.toLowerCase()}`;
    const basisTxt = [
      keepCandidate.guideline_alignment_es ? `Guía: ${keepCandidate.guideline_alignment_es.split(".")[0]}` : null,
      keepCandidate.local_availability_es ? `Local (${data.country_context.country_name_es}): ${keepCandidate.local_availability_es}` : null,
    ]
      .filter(Boolean)
      .join(" · ");

    const decision: AgreedPlanDecision = {
      option_id: optionId,
      action_type: "switch_drug",
      target_drug_es: stopNames || dup.inn_es,
      label_es: `Resolver duplicidad (${classShort}): mantener solo ${keepCandidate.inn_es} y suspender ${stopNames}`,
      resume_days: null,
      evidence_basis_es: basisTxt || `Conciliación de duplicidad (${classShort}) · ${data.country_context.country_name_es}`,
      evidence_kind: "duplication",
      evidence_grade_es: keepCandidate.guideline_grade_es || "Seguridad · Cero duplicados",
    };

    const nextDecisions = [
      ...currentPlan.decisions.filter((d) => d.option_id !== optionId),
      decision,
    ];
    const nextPosologies = applyDuplicationResolutionToPosologies({
      dup,
      keepInnEn: keepCandidate.inn_en,
      keepDisplayEs: keepCandidate.inn_es,
      stopDrugs: stopCandidates.map((c) => ({ inn_en: c.inn_en, inn_es: c.inn_es })),
      currentPosologies,
      dataDrugs: data.drugs,
      posologyRefsByInn,
    });

    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: nextDecisions,
      posologies: nextPosologies,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    setAutoExpandInn(keepCandidate.inn_en.toLowerCase());
    onChangePlan(nextPlan);
  };

  const handleConfirmExactDuplication = (dup: DuplicateIngredientAlert) => {
    const optionId = `dup_exact_${dup.inn_en.toLowerCase()}`;
    const exists = currentPlan.decisions.some((d) => d.option_id === optionId);
    const nextDecisions = exists
      ? currentPlan.decisions.filter((d) => d.option_id !== optionId)
      : [
          ...currentPlan.decisions,
          {
            option_id: optionId,
            action_type: "monitor_keep" as const,
            target_drug_es: dup.inn_es,
            label_es: `Conciliar cajas duplicadas (${dup.source_inputs.join(" + ")}): dejar 1 sola presentación de ${dup.inn_es}`,
            resume_days: null,
            evidence_basis_es: `Conciliación terapéutica · ${dup.title_es}`,
            evidence_kind: "duplication" as const,
            evidence_grade_es: "Seguridad · Cero duplicados",
          },
        ];
    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: nextDecisions,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    onChangePlan(nextPlan);
  };

  const handleReanalyzeWithoutDuplicates = ({
    keepNameEs,
    removeQueries,
    dup,
  }: {
    keepNameEs: string;
    removeQueries: string[];
    dup: DuplicateIngredientAlert;
  }) => {
    if (!onApplyPlanSwapToAnalysis || removeQueries.length === 0) return;
    onApplyPlanSwapToAnalysis({
      addDrugName: keepNameEs,
      replaceDrugName: removeQueries[0],
      nextPlan: latestPlanRef.current,
      sourceLabel: `Resolución duplicidad (${(dup.class_label_es || dup.inn_es).split(" (")[0]})`,
    });
  };

  const unresolvedDupCount = useMemo(
    () =>
      (data.duplicate_alerts || []).filter(
        (d) =>
          (d.severity === "major" || d.duplication_kind === "same_class") &&
          !getDuplicationResolutionState(d, currentPosologies, currentPlan.decisions).isResolved,
      ).length,
    [data.duplicate_alerts, currentPosologies, currentPlan.decisions],
  );

  const openAndScrollToAdjustedPillbox = () => {
    setPillboxPreviewOpen(true);
    if (typeof window !== "undefined") {
      window.setTimeout(() => {
        const el = document.getElementById("pascal-adjusted-pillbox-preview");
        el?.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 45);
    }
  };

  const handlePosologiesChange = (nextPosologies: AgreedDrugPosology[]) => {
    onChangePlan({
      ...currentPlan,
      posologies: nextPosologies,
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const toggleCriticalOverride = (checked: boolean) => {
    onChangePlan({
      ...currentPlan,
      critical_override_fingerprint: checked ? criticalFingerprint : null,
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const toggleGuidelineRef = (shortRef: string) => {
    const exists = selectedRefs.includes(shortRef);
    const nextRefs = exists
      ? selectedRefs.filter((r) => r !== shortRef)
      : [...selectedRefs, shortRef].slice(0, 4);
    onChangePlan({
      ...currentPlan,
      guideline_references_es: nextRefs,
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const fetchAndBackfillPosologyRefsBatch = (items: Array<{ key: string; disp: string }>) => {
    const dedup = new Map<string, string>();
    for (const it of items) {
      const ck = it.key.trim().toLowerCase();
      if (ck && !dedup.has(ck)) dedup.set(ck, it.disp || ck);
    }
    if (dedup.size === 0) return;

    const entries = Array.from(dedup.entries());
    setLoadingRefInns((prev) => {
      const next = { ...prev };
      for (const [ck] of entries) next[ck] = true;
      return next;
    });

    const activeInns = data.drugs
      .filter((d) => d.drug.resolved && !d.drug.is_paused_by_md)
      .map((d) => d.drug.inn_en);

    void Promise.allSettled(
      entries.map(([ck, disp]) =>
        getDrugPosologyReference(ck || disp, {
          ageBand: data.profile_echo.age_band,
          renalStatus: data.profile_echo.renal_status,
          hepaticStatus: data.profile_echo.hepatic_status,
          pregnant: data.profile_echo.pregnant,
          lactating: data.profile_echo.lactating,
          weightKg: data.profile_echo.weight_kg,
          activeInns,
        }).then((fetched) => ({ cleanKey: ck, fetched })),
      ),
    )
      .then((results) => {
        const successes = results
          .filter(
            (r): r is PromiseFulfilledResult<{ cleanKey: string; fetched: DrugPosologyReference }> =>
              r.status === "fulfilled",
          )
          .map((r) => r.value);
        if (successes.length === 0) return;

        for (const { fetched } of successes) {
          handleAddExtraRef(fetched);
        }

        const latest = latestPlanRef.current;
        let updatedPos = [...(latest.posologies || [])];
        let didUpdate = false;
        let lastCanonKey: string | null = null;

        for (const { cleanKey, fetched } of successes) {
          const canonKey = fetched.inn_en.toLowerCase();
          const idx = updatedPos.findIndex(
            (p) => p.drug_inn_en.toLowerCase() === cleanKey || p.drug_inn_en.toLowerCase() === canonKey,
          );
          if (idx >= 0) {
            const cur = updatedPos[idx];
            const firstTyp = fetched.typical_regimens?.[0] || null;
            const isUnauthoredRow = cur.dose_value == null;
            const nextFreq: PosologyFrequencyCode = isUnauthoredRow
              ? ((firstTyp?.frequency_code as PosologyFrequencyCode | undefined) ||
                  (fetched.default_frequency_code as PosologyFrequencyCode) ||
                  (cur.frequency_code as PosologyFrequencyCode | undefined) ||
                  "q24h_am")
              : cur.frequency_code === "q24h_am" && fetched.default_frequency_code === "q24h_fasting"
                ? "q24h_fasting"
                : ((cur.frequency_code as PosologyFrequencyCode | undefined) ||
                    (firstTyp?.frequency_code as PosologyFrequencyCode | undefined) ||
                    (fetched.default_frequency_code as PosologyFrequencyCode) ||
                    "q24h_am");
            updatedPos = updatedPos.map((p, i) =>
              i === idx
                ? {
                    ...p,
                    drug_inn_en: canonKey,
                    drug_display_es: fetched.inn_es.split(" (")[0].trim() || p.drug_display_es,
                    dose_value: p.dose_value ?? firstTyp?.dose_value ?? null,
                    dose_unit:
                      p.dose_value != null
                        ? p.dose_unit
                        : ((firstTyp?.unit as PosologyUnit | undefined) ||
                            (fetched.canonical_unit as PosologyUnit) ||
                            p.dose_unit ||
                            "mg"),
                    frequency_code: nextFreq,
                    duration_days: p.duration_days ?? firstTyp?.duration_days_hint ?? null,
                    weekly_day: nextFreq === "weekly" ? p.weekly_day || "L" : p.weekly_day,
                  }
                : p,
            );
            didUpdate = true;
            lastCanonKey = canonKey;
          }
        }

        if (didUpdate) {
          const committed: AgreedActionPlan = {
            ...latest,
            posologies: updatedPos,
            created_date_iso: new Date().toISOString().slice(0, 10),
          };
          latestPlanRef.current = committed;
          onChangePlan(committed);
          if (lastCanonKey) setAutoExpandInn(lastCanonKey);
        }
      })
      .finally(() => {
        setLoadingRefInns((prev) => {
          const next = { ...prev };
          for (const [ck] of entries) delete next[ck];
          return next;
        });
      });
  };

  const fetchAndBackfillPosologyRef = (repKey: string, repDisplay: string) => {
    fetchAndBackfillPosologyRefsBatch([{ key: repKey, disp: repDisplay }]);
  };

  const toggleOption = (opt: EnrichedPlanCandidate) => {
    const exists = currentPlan.decisions.some((d) => d.option_id === opt.option_id);
    const nextDecisions: AgreedPlanDecision[] = exists
      ? currentPlan.decisions.filter((d) => d.option_id !== opt.option_id)
      : [
          ...currentPlan.decisions,
          {
            option_id: opt.option_id,
            action_type: opt.action_type,
            target_drug_es: opt.target_drug_es,
            label_es: opt.label_es,
            resume_days: opt.action_type === "pause_temporary" ? 14 : null,
            evidence_basis_es: opt.evidence_basis_es,
            evidence_kind: opt.evidence_kind,
            evidence_grade_es: opt.evidence_grade_es,
          },
        ];

    let nextRefs = [...selectedRefs];
    if (!exists && opt.linked_guideline_ref && !nextRefs.includes(opt.linked_guideline_ref)) {
      nextRefs = [...nextRefs, opt.linked_guideline_ref].slice(0, 4);
    }

    // Auto-sync Step 1 switch/pause decisions -> Step 2 Posology (for MBE options, ONLY replace explicit same-class targets!)
    const effectiveTargetForSync =
      opt.category === "mbe" ? opt.mbe_replace_target_es || "" : opt.target_drug_es;
    const effectiveActionForSync: TherapeuticOption["action_type"] =
      opt.category === "mbe" && opt.replacement_drug_es ? "switch_drug" : opt.action_type;
    const syncRes = applySwitchConductaToPosologies({
      optionId: opt.option_id,
      isSelecting: !exists,
      actionType: effectiveActionForSync,
      targetDrugEs: effectiveTargetForSync,
      labelEs: opt.label_es,
      replacementInnEn: opt.replacement_drug_inn_en,
      replacementDisplayEs: opt.replacement_drug_es,
      currentPosologies,
      dataDrugs: data.drugs,
      posologyRefsByInn,
      linkedByOption,
      customNoteEs:
        opt.suggested_timing_note_es ||
        (opt.evidence_kind === "pgx_adjustment" ? opt.evidence_basis_es.slice(0, 68) : null),
    });

    setLinkedByOption(syncRes.nextLinkedByOption);
    if (syncRes.addedReplacementKey || syncRes.adjustedTargetKey) {
      setAutoExpandInn(syncRes.addedReplacementKey || syncRes.adjustedTargetKey || null);
    }

    let nextLabs = [...currentPlan.follow_up_labs];
    if (!exists && opt.evidence_kind === "hospital_4axis" && opt.monitoring_labs?.length) {
      for (const lab of opt.monitoring_labs.slice(0, 2)) {
        const cleanLab = lab.trim();
        if (cleanLab && !nextLabs.some((l) => l.trim().toLowerCase() === cleanLab.toLowerCase())) {
          nextLabs = [...nextLabs, cleanLab];
        }
      }
    }

    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: nextDecisions,
      posologies: syncRes.nextPosologies,
      follow_up_labs: nextLabs,
      guideline_references_es: nextRefs,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    onChangePlan(nextPlan);

    if (syncRes.addedReplacementKey && syncRes.needsReferenceFetch) {
      fetchAndBackfillPosologyRef(
        syncRes.addedReplacementKey,
        syncRes.addedReplacementDisplay || syncRes.addedReplacementKey,
      );
    }
  };

  /** Apply a concrete replacement or MBE drug directly into BOTH Step 2 Posology AND the live Pascal analysis (1 click!). */
  const handleApplySwapIntoAnalysis = (
    opt: EnrichedPlanCandidate,
    drugQuery: string,
    drugInnEn?: string | null,
    sourceLabel = "Plan Acordado",
  ) => {
    const cleanQuery = drugQuery.trim();
    if (!cleanQuery) return;
    const isAlreadyDecision = currentPlan.decisions.some((d) => d.option_id === opt.option_id);
    // CRITICAL SAFETY GUARD: for MBE options, ONLY suspend/replace explicit same-class `mbe_replace_target_es` (NEVER suspend bystander drugs like Clopidogrel!)
    const safeTargetStr = opt.category === "mbe" ? opt.mbe_replace_target_es || "" : opt.target_drug_es;
    const matchedTarget = safeTargetStr ? findTargetDrugInRegimen(safeTargetStr, data.drugs) : null;
    const targetLabelShort = matchedTarget
      ? matchedTarget.drug.inn_es.split(" (")[0].trim()
      : opt.target_drug_es;
    const customDecisionLabel =
      opt.category === "mbe"
        ? matchedTarget
          ? `Cambiar ${targetLabelShort} por ${cleanQuery} (${opt.evidence_basis_es})`
          : `Añadir ${cleanQuery} como complemento/opción (${opt.evidence_basis_es})`
        : opt.label_es;

    const nextDecisions: AgreedPlanDecision[] = isAlreadyDecision
      ? currentPlan.decisions.map((d) =>
          d.option_id === opt.option_id ? { ...d, label_es: customDecisionLabel } : d,
        )
      : [
          ...currentPlan.decisions,
          {
            option_id: opt.option_id,
            action_type: matchedTarget ? "switch_drug" : "dose_adjust",
            target_drug_es: targetLabelShort,
            label_es: customDecisionLabel,
            resume_days: null,
            evidence_basis_es: opt.evidence_basis_es,
            evidence_kind: opt.evidence_kind,
            evidence_grade_es: opt.evidence_grade_es,
          },
        ];

    let nextRefs = [...selectedRefs];
    if (opt.linked_guideline_ref && !nextRefs.includes(opt.linked_guideline_ref)) {
      nextRefs = [...nextRefs, opt.linked_guideline_ref].slice(0, 4);
    }

    const syncRes = applySwitchConductaToPosologies({
      optionId: opt.option_id,
      isSelecting: true,
      actionType: "switch_drug",
      targetDrugEs: safeTargetStr,
      labelEs: opt.label_es,
      replacementInnEn: drugInnEn || cleanQuery.toLowerCase(),
      replacementDisplayEs: cleanQuery,
      currentPosologies,
      dataDrugs: data.drugs,
      posologyRefsByInn,
      linkedByOption,
    });

    setLinkedByOption(syncRes.nextLinkedByOption);
    if (syncRes.addedReplacementKey) {
      setAutoExpandInn(syncRes.addedReplacementKey);
    }

    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: nextDecisions,
      posologies: syncRes.nextPosologies,
      guideline_references_es: nextRefs,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;

    if (onApplyPlanSwapToAnalysis) {
      onApplyPlanSwapToAnalysis({
        addDrugName: cleanQuery,
        replaceDrugName: syncRes.matchedTarget?.drug.input_query || null,
        nextPlan,
        sourceLabel,
      });
    } else {
      onChangePlan(nextPlan);
      if (syncRes.addedReplacementKey && syncRes.needsReferenceFetch) {
        fetchAndBackfillPosologyRef(syncRes.addedReplacementKey, cleanQuery);
      }
    }
  };

  /** Apply a single simulated replacement/adjustment from RegimenOptimizerModal into Step 1 + Step 2 Posology. */
  const handleApplyOptimizerSingleOption = (
    opt: SimulatedReplacementOption,
    reanalyze = false,
  ) => {
    const mappedAction: TherapeuticOption["action_type"] =
      opt.action_type === "formulation_switch"
        ? "dose_adjust"
        : opt.action_type === "add_prophylaxis" || opt.action_type === "add_enabler"
          ? "switch_drug"
          : opt.action_type === "deprescribe"
            ? "pause_temporary"
            : opt.action_type;
    const effectiveResumeDays =
      opt.action_type === "pause_temporary"
        ? opt.suggested_resume_days !== undefined
          ? opt.suggested_resume_days
          : 14
        : null;
    const basisTxt = `${opt.mbe_guideline_basis_es} · Mecanismo: ${opt.mechanism_basis_es}`.slice(0, 180);
    const nextDecision: AgreedPlanDecision = {
      option_id: opt.option_id,
      action_type: mappedAction,
      target_drug_es: opt.source_drug_es,
      label_es: opt.title_es,
      resume_days: effectiveResumeDays,
      evidence_basis_es: basisTxt,
      evidence_kind:
        opt.action_type === "monitor_keep"
          ? "clinical_monitoring"
          : isHospitalMode
            ? "hospital_4axis"
            : "mechanism_function",
      evidence_grade_es: opt.mbe_evidence_grade_es || `Simulado (−${opt.risk_reduction_pct} % riesgo)`,
      ...(opt.monitoring_thresholds_es && opt.monitoring_thresholds_es.length > 0
        ? {
            monitoring_thresholds_es: opt.monitoring_thresholds_es,
            monitoring_cues_es: Array.from(
              new Set([...(opt.monitoring_labs_es || []), ...opt.monitoring_thresholds_es]),
            ),
          }
        : opt.monitoring_labs_es && opt.monitoring_labs_es.length > 0
          ? { monitoring_cues_es: opt.monitoring_labs_es }
          : {}),
      ...(opt.epistemic_layer ? { epistemic_layer: opt.epistemic_layer } : {}),
    };
    const nextDecisions = [
      ...currentPlan.decisions.filter((d) => d.option_id !== opt.option_id),
      nextDecision,
    ];
    let customNote = opt.suggested_timing_note_es || opt.mechanism_basis_es.slice(0, 140);
    if (opt.action_type === "formulation_switch" && opt.source_drug_inn_en.toLowerCase() === "mycophenolate") {
      customNote = /myfortic|ec-?mps/i.test(customNote)
        ? customNote.slice(0, 140)
        : `Micofenolato sódico entérico (Myfortic® / EC-MPS) — ${customNote}`.slice(0, 140);
    }
    const syncRes = applySwitchConductaToPosologies({
      optionId: opt.option_id,
      isSelecting: true,
      actionType: mappedAction,
      targetDrugEs:
        opt.action_type === "add_prophylaxis" || opt.action_type === "add_enabler"
          ? ""
          : opt.source_drug_es,
      labelEs: opt.title_es,
      replacementInnEn: opt.replacement_drug_inn_en,
      replacementDisplayEs: opt.replacement_drug_es,
      currentPosologies,
      dataDrugs: data.drugs,
      posologyRefsByInn,
      linkedByOption,
      customNoteEs: customNote,
      pauseResumeDays: effectiveResumeDays,
    });

    setLinkedByOption(syncRes.nextLinkedByOption);
    if (syncRes.addedReplacementKey || syncRes.adjustedTargetKey) {
      setAutoExpandInn(syncRes.addedReplacementKey || syncRes.adjustedTargetKey || null);
    }

    let nextLabs = [...currentPlan.follow_up_labs];
    for (const lab of [...(opt.monitoring_labs_es || []), ...(opt.monitoring_thresholds_es || [])]) {
      const cl = lab.trim();
      if (cl && !nextLabs.some((l) => l.trim().toLowerCase() === cl.toLowerCase())) {
        nextLabs = [...nextLabs, cl];
      }
    }

    const nextPosologiesWithFormulation = syncRes.nextPosologies.map((p) => {
      const isTarget =
        syncRes.matchedTarget &&
        p.drug_inn_en.toLowerCase() === syncRes.matchedTarget.drug.inn_en.toLowerCase();
      if (isTarget && opt.action_type === "deprescribe") {
        return { ...p, status: "stop" as const, resume_days: null };
      }
      if (isTarget && opt.action_type === "formulation_switch" && opt.confirmed_formulation_code) {
        return { ...p, confirmed_formulation: opt.confirmed_formulation_code };
      }
      return p;
    });

    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: nextDecisions,
      posologies: nextPosologiesWithFormulation,
      follow_up_labs: nextLabs,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;

    if (
      reanalyze &&
      onApplyPlanSwapToAnalysis &&
      (opt.action_type === "switch_drug" ||
        opt.action_type === "add_enabler" ||
        opt.action_type === "deprescribe" ||
        opt.action_type === "formulation_switch")
    ) {
      setOptimizerOpen(false);
      const matchedQuery = syncRes.matchedTarget?.drug.input_query || opt.source_drug_es;
      const targetInnEn = syncRes.matchedTarget?.drug.inn_en || opt.source_drug_inn_en || undefined;
      const singleBatch: PlanBatchRegimenMutation[] = [];
      if (opt.action_type === "switch_drug" && opt.replacement_drug_es) {
        singleBatch.push({
          kind: "swap",
          replaceDrugName: matchedQuery,
          addDrugName: opt.replacement_drug_es,
          targetInnEn,
        });
      } else if (opt.action_type === "add_enabler" && opt.replacement_drug_es) {
        singleBatch.push({
          kind: "add",
          addDrugName: opt.replacement_drug_es,
        });
      } else if (opt.action_type === "deprescribe") {
        singleBatch.push({
          kind: "deprescribe",
          drugName: matchedQuery,
          targetInnEn,
        });
      } else if (opt.action_type === "formulation_switch" && opt.confirmed_formulation_code) {
        singleBatch.push({
          kind: "confirm_formulation",
          drugName: matchedQuery,
          formulation: opt.confirmed_formulation_code,
        });
      }
      onApplyPlanSwapToAnalysis({
        addDrugName:
          opt.action_type === "switch_drug" || opt.action_type === "add_enabler"
            ? opt.replacement_drug_es || ""
            : "",
        replaceDrugName:
          opt.action_type === "switch_drug" || opt.action_type === "deprescribe"
            ? matchedQuery
            : "",
        ...(singleBatch.length > 0 ? { batchMutations: singleBatch } : {}),
        nextPlan,
        sourceLabel: "Simulador de Reemplazo Inteligente",
      });
    } else {
      onChangePlan(nextPlan);
      if (syncRes.addedReplacementKey && syncRes.needsReferenceFetch) {
        fetchAndBackfillPosologyRef(
          syncRes.addedReplacementKey,
          syncRes.addedReplacementDisplay || opt.replacement_drug_es || syncRes.addedReplacementKey,
        );
      }
    }
  };

  /** Apply an entire multi-step Optimal Graph Path into Step 1 Decisions + Step 2 Posologies atomically (honest status, zero fake clean flags). */
  const handleApplyOptimizerGraphPath = (
    path: GraphOptimizationPath,
    reanalyze = false,
  ) => {
    const mitigatedCount = path.mitigated_edge_ids?.length || 0;
    const monitoredCount = path.monitored_anchor_edge_ids?.length || 0;
    const unresolvedCount = path.remaining_edge_ids.length;
    const honestStatus: FullResolutionBundle["verification_status"] =
      unresolvedCount > 0
        ? "incomplete_coverage"
        : monitoredCount > 0 || mitigatedCount > 0
          ? "verified_with_anchor_monitoring"
          : "verified_100pct_clean";
    const honestOrganStatus: FullResolutionBundle["organ_shift_status"] = (path.organ_shifts || []).some(
      (s) => s.direction === "worsened",
    )
      ? "avoid_vulnerable_organ"
      : (path.organ_shifts || []).some((s) => s.direction === "tradeoff_caution")
        ? "caution_monitor"
        : "none";

    const pathBundle: FullResolutionBundle = {
      bundle_id: path.path_id,
      is_custom_selection: false,
      verification_status: honestStatus,
      status_badge_es: `Ruta grafo (−${path.risk_reduction_pct} % riesgo)`,
      summary_es: path.rationale_es,
      total_problems_count:
        path.resolved_edge_ids.length + mitigatedCount + monitoredCount + unresolvedCount,
      problems_actively_resolved_count: path.resolved_edge_ids.length,
      problems_auto_resolved_cascade_count: 0,
      problems_mitigated_count: mitigatedCount,
      problems_anchor_monitoring_count: monitoredCount,
      problems_unresolved_count: unresolvedCount,
      minimal_steps_count: path.steps.length,
      redundant_steps_pruned_count: path.pruned_redundant_steps_count || 0,
      anchors_preserved: path.anchors_preserved,
      organ_shift_status: honestOrganStatus,
      organ_shifts: path.organ_shifts || [],
      alerts_before: path.alerts_before,
      alerts_after: path.alerts_after,
      resolved_edge_ids: path.resolved_edge_ids,
      mitigated_edge_ids: path.mitigated_edge_ids || [],
      monitored_anchor_edge_ids: path.monitored_anchor_edge_ids || [],
      remaining_edge_ids: path.remaining_edge_ids,
      steps: path.steps,
      problem_coverage: [],
      anchor_monitoring_protocols_es: path.residual_notes_es || [],
      cross_candidate_clashes: [],
      redundant_selection_hints: [],
      resulting_regimen_inns_en: [],
      resulting_regimen_display_es: [],
      pathology_coverage_preserved: true,
      abandoned_pathology_warnings_es: [],
    };
    handleApplyOptimizerBundle(
      pathBundle,
      reanalyze,
      {},
      `Ruta Óptima Grafo (${path.changes_count} cambio${path.changes_count === 1 ? "" : "s"})`,
    );
  };

  /** v2.31.0: Apply a verified Integral FullResolutionBundle (all N/N problems) atomically to Plan, Posology & Live Re-analysis. */
  const handleApplyOptimizerBundle = (
    bundle: FullResolutionBundle,
    reanalyze = false,
    resumeDaysOverrides: Record<string, number | null> = {},
    customSourceLabel?: string,
  ) => {
    const res = applyOptimizerBundleToPlan({
      bundle,
      currentPlan,
      dataDrugs: data.drugs,
      posologyRefsByInn,
      linkedByOption,
      isHospitalMode,
      resumeDaysOverrides,
    });

    setLinkedByOption(res.nextLinkedByOption);
    if (res.firstExpandKey) setAutoExpandInn(res.firstExpandKey);
    latestPlanRef.current = res.nextPlan;
    setOptimizerOpen(false);

    if (reanalyze && res.batchMutations.length > 0 && onApplyPlanSwapToAnalysis) {
      const label =
        customSourceLabel ||
        `Resolución Integral (${bundle.total_problems_count - bundle.problems_unresolved_count}/${bundle.total_problems_count} problemas · ${bundle.minimal_steps_count} ajuste${bundle.minimal_steps_count === 1 ? "" : "s"})`;
      onApplyPlanSwapToAnalysis({
        batchMutations: res.batchMutations,
        nextPlan: res.nextPlan,
        sourceLabel: label,
        appliedBundle: bundle,
      });
    } else {
      onChangePlan(res.nextPlan);
      const label =
        customSourceLabel ||
        `Resolución Integral (${bundle.total_problems_count - bundle.problems_unresolved_count}/${bundle.total_problems_count} problemas · ${bundle.minimal_steps_count} ajuste${bundle.minimal_steps_count === 1 ? "" : "s"})`;
      onGraphBundleApplied?.(bundle, label);
      if (res.refsToFetch.length > 0) {
        fetchAndBackfillPosologyRefsBatch(res.refsToFetch);
      }
    }
  };

  const removeDecisionById = (optionId: string) => {
    const existingOpt = allOptions.find((o) => o.option_id === optionId);
    if (existingOpt) {
      toggleOption(existingOpt);
      return;
    }
    // Also cleanly revert linked Step 2 posology row if this decision came from RegimenOptimizerModal!
    let nextPos = currentPosologies;
    if (linkedByOption[optionId]) {
      const rev = applySwitchConductaToPosologies({
        optionId,
        isSelecting: false,
        actionType: "switch_drug",
        targetDrugEs: "",
        labelEs: "",
        currentPosologies,
        dataDrugs: data.drugs,
        posologyRefsByInn,
        linkedByOption,
      });
      nextPos = rev.nextPosologies;
      setLinkedByOption(rev.nextLinkedByOption);
    }
    const nextPlan: AgreedActionPlan = {
      ...currentPlan,
      decisions: currentPlan.decisions.filter((d) => d.option_id !== optionId),
      posologies: nextPos,
      created_date_iso: new Date().toISOString().slice(0, 10),
    };
    latestPlanRef.current = nextPlan;
    onChangePlan(nextPlan);
  };

  const updateResumeDays = (optionId: string, days: number | null) => {
    const linkedStoppedInn = linkedByOption[optionId]?.stoppedTargetInn?.toLowerCase() || null;
    const dec = currentPlan.decisions.find((d) => d.option_id === optionId);
    const targetNorm = dec?.target_drug_es?.trim().toLowerCase() || null;
    onChangePlan({
      ...currentPlan,
      decisions: currentPlan.decisions.map((d) =>
        d.option_id === optionId ? { ...d, resume_days: days } : d,
      ),
      posologies: currentPosologies.map((p) => {
        if (p.status !== "pause") return p;
        const pInn = p.drug_inn_en.toLowerCase();
        const pDisp = p.drug_display_es.split(" (")[0].trim().toLowerCase();
        if (
          (linkedStoppedInn && pInn === linkedStoppedInn) ||
          (targetNorm && (pDisp === targetNorm || pInn === targetNorm))
        ) {
          return { ...p, resume_days: days };
        }
        return p;
      }),
    });
  };

  const toggleLab = (labName: string) => {
    const exists = currentPlan.follow_up_labs.includes(labName);
    onChangePlan({
      ...currentPlan,
      follow_up_labs: exists
        ? currentPlan.follow_up_labs.filter((l) => l !== labName)
        : [...currentPlan.follow_up_labs, labName],
      created_date_iso: new Date().toISOString().slice(0, 10),
    });
  };

  const handleCopyReturn = async () => {
    const ok = await copyTextSafe(returnShareUrl);
    if (ok) {
      setCopiedReturn(true);
      setTimeout(() => setCopiedReturn(false), 2400);
    }
  };

  return (
    <section
      id="pascal-action-plan-builder"
      className="no-print space-y-4 rounded-2xl border border-indigo-300 bg-indigo-50/40 p-5 shadow-xs scroll-mt-6"
    >
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="flex items-center gap-2 text-base font-bold text-indigo-950">
            <ClipboardCheck className="h-5 w-5 text-indigo-800" aria-hidden="true" />
            Constructor de Plan Acordado en Consulta (Cierre de ciclo con casa)
          </h2>
          <p className="mt-0.5 text-xs text-slate-700">
            Marca conductas respaldadas por <strong>guías internacionales, guías locales ({data.country_context.country_name_es}), función y mecanismo de acción (ej. P-CAB, estatinas no CYP3A4), alternativas MBE y cruces</strong>: cada decisión deja explícita su base clínica en el <strong>QR de retorno sin datos personales</strong> y en la hoja de 1 página para casa.
          </p>
        </div>

        {hasPlanContent && (
          <button
            type="button"
            onClick={() => {
              setLinkedByOption({});
              onChangePlan(null);
            }}
            className="rounded-lg px-2.5 py-1 text-xs font-semibold text-slate-600 underline hover:text-rose-800"
          >
            Reiniciar plan
          </button>
        )}
      </div>

      {/* Trainee / Resident Supervision Banner when student_resident is active */}
      {attestedRole === "student_resident" && (
        <div className="flex items-start gap-2 rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs text-amber-950">
          <GraduationCap className="mt-0.5 h-4 w-4 shrink-0 text-amber-800" aria-hidden="true" />
          <div>
            <strong>Perfil Estudiante / Residente (práctica supervisada):</strong> uso estrictamente académico o bajo supervisión clínica directa; no emitir ni entregar como indicación terapéutica autónoma.
          </div>
        </div>
      )}

      {/* MANDATORY HEAD-TO-HEAD THERAPEUTIC DUPLICATION RESOLVER (never let a duplicate slip into Plan/QR/Pillbox!) */}
      {(data.duplicate_alerts?.length || 0) > 0 && (
        <DuplicationResolverCard
          duplicateAlerts={data.duplicate_alerts}
          countryNameEs={data.country_context.country_name_es}
          currentPosologies={currentPosologies}
          currentDecisions={currentPlan.decisions}
          onResolveSameClass={handleResolveSameClassDuplication}
          onConfirmExactReconciliation={handleConfirmExactDuplication}
          onReanalyzeWithoutDuplicates={
            onApplyPlanSwapToAnalysis ? handleReanalyzeWithoutDuplicates : undefined
          }
        />
      )}

      {/* DEDICATED PHARMACOGENOMIC CONSTANCIA MODULE (closes loop between lab report / partial PGx & Consultation Plan!) */}
      {(relevantPgxFindings.length > 0 || (data.profile_echo.known_genotypes?.length || 0) > 0) && (
        <div
          id="pgx-constancia-section"
          className="space-y-3 rounded-xl border-2 border-indigo-300 bg-white p-4 shadow-2xs scroll-mt-6"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-extrabold text-indigo-950">
              <Dna className="h-4 w-4 text-indigo-700 shrink-0" aria-hidden="true" />
              <span>Constancia de Ajuste Farmacogenético (PGx) en este Plan Acordado</span>
              {currentPgxAdjustments.length > 0 && (
                <span className="rounded-full bg-indigo-700 px-2 py-0.5 text-[10px] font-bold text-white">
                  {currentPgxAdjustments.length} registrada{currentPgxAdjustments.length > 1 ? "s" : ""}
                </span>
              )}
            </div>
            {onOpenPgxModal && (
              <button
                type="button"
                onClick={() => onOpenPgxModal("upload")}
                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1 text-[11px] font-bold text-indigo-900 ring-1 ring-indigo-300 hover:bg-indigo-100"
              >
                <Dna className="h-3 w-3" aria-hidden="true" />
                Subir reporte PGx / editar genotipos
              </button>
            )}
          </div>

          <p className="text-[11px] text-slate-600">
            Deja constancia explícita de la decisión tomada con la información genética disponible (cambio de fármaco, ajuste de dosis, evitar, confirmación compatible o solicitud de test previo). Queda registrada en el QR de retorno, la hoja impresa y la nota HCE.
          </p>

          {relevantPgxFindings.length > 0 ? (
            <div className="space-y-2.5">
              {relevantPgxFindings.map((pgx) => {
                const adjId = `pgx_const_${pgx.drug_inn_en.toLowerCase()}_${pgx.gene}`;
                const recorded = currentPgxAdjustments.find((a) => a.id === adjId);
                const isExploratory = pgx.evidence_status === "exploratory_raw_unconfirmed";
                const isCompatible =
                  !isExploratory && pgx.recommended_action_code === "confirmed_standard_compatible";
                const firstSwitch = pgx.structured_alternatives.find(
                  (a) => a.action_type === "switch_drug" && a.replacement_drug_es,
                );
                return (
                  <div
                    key={adjId}
                    className={`rounded-xl border p-3 space-y-2 ${
                      recorded
                        ? "border-emerald-300 bg-emerald-50/40"
                        : isExploratory
                          ? "border-amber-300 bg-amber-50/50"
                          : isCompatible
                            ? "border-emerald-200 bg-emerald-50/20"
                            : "border-indigo-200 bg-indigo-50/30"
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-extrabold text-slate-900">{pgx.drug_inn_es}</span>
                        <span
                          className={`rounded px-1.5 py-0.5 font-mono-code text-[11px] font-bold text-white ${
                            isExploratory ? "bg-amber-700" : "bg-indigo-900"
                          }`}
                        >
                          {pgx.gene}
                        </span>
                        {isExploratory ? (
                          <span className="rounded-full bg-amber-200 px-2 py-0.5 text-[11px] font-extrabold text-amber-950">
                            {pgx.using_known_genotype && pgx.known_phenotype
                              ? `Datos crudos SIN CONFIRMAR · ${pgx.known_diplotype ? `${pgx.known_diplotype} · ` : ""}${pgx.known_phenotype}`
                              : "Datos crudos · NO excluyente"}
                          </span>
                        ) : pgx.using_known_genotype ? (
                          <span className="rounded-full bg-indigo-100 px-2 py-0.5 font-mono-code text-[11px] font-bold text-indigo-950">
                            {pgx.known_diplotype ? `${pgx.known_diplotype} · ` : ""}
                            {pgx.known_phenotype}
                          </span>
                        ) : (
                          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[11px] font-bold text-amber-950">
                            Sin test previo ({pgx.requires_pre_rx_test ? "test recomendado" : "poblacional"})
                          </span>
                        )}
                        {pgx.effective_phenotype && pgx.effective_phenotype !== pgx.known_phenotype && (
                          <span className="rounded-full bg-amber-200 px-2 py-0.5 font-mono-code text-[10px] font-extrabold text-amber-950">
                            Efectivo: {pgx.effective_phenotype} ({pgx.phenoconverted_by_es})
                          </span>
                        )}
                      </div>
                      {recorded && (
                        <button
                          type="button"
                          onClick={() => removePgxConstancia(adjId)}
                          className="text-[11px] font-semibold text-rose-700 hover:underline"
                        >
                          Quitar constancia
                        </button>
                      )}
                    </div>

                    {isExploratory && (pgx.dose_guidance_summary_es || pgx.clinical_detail_es) && (
                      <div className="rounded-lg border border-indigo-200 bg-white px-2.5 py-2 text-[11px] text-slate-900 leading-relaxed">
                        <strong className="text-indigo-950">
                          Qué se espera clínicamente si se confirma ({pgx.gene} {pgx.known_phenotype || ""}):
                        </strong>{" "}
                        {pgx.dose_guidance_summary_es || pgx.clinical_detail_es}
                      </div>
                    )}

                    {pgx.confidence_profile && (
                      <div className="rounded-lg border border-slate-200 bg-white/95 px-2.5 py-2 text-[11px] text-slate-800 space-y-1">
                        <div className="flex flex-wrap items-center justify-between gap-1.5">
                          <span className="font-bold text-slate-900">
                            {pgx.confidence_profile.certainty_label_pro_es}
                          </span>
                          <span className="rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-bold text-indigo-900 ring-1 ring-indigo-200">
                            TAT: {pgx.confidence_profile.typical_tat_es}
                          </span>
                        </div>
                        <p className="leading-snug">
                          <strong>Prueba confirmatoria óptima (sin WGS):</strong>{" "}
                          {pgx.confidence_profile.targeted_test_name_es}.
                        </p>
                        {pgx.confidence_profile.multigene_panel_note_es && (
                          <p className="text-[10.5px] font-medium text-indigo-900 leading-snug">
                            {pgx.confidence_profile.multigene_panel_note_es}
                          </p>
                        )}
                      </div>
                    )}

                    {isExploratory && pgx.technique_limitations_es && (
                      <div className="rounded-lg border border-amber-300 bg-amber-50/70 px-2.5 py-1.5 text-[11px] text-amber-950">
                        <strong>Límite técnico ({formatPgxSourceLabel(pgx.genotype_source_context, "es")}):</strong>{" "}
                        {pgx.technique_limitations_es}
                      </div>
                    )}

                    {!isExploratory && pgx.dose_guidance_summary_es && (
                      <p className="text-[11px] text-slate-700 leading-relaxed">
                        {pgx.dose_guidance_summary_es}
                      </p>
                    )}

                    <div className="flex flex-wrap gap-1.5">
                      {isExploratory ? (
                        <>
                          <button
                            type="button"
                            onClick={() => handleRecordPgxConstancia(pgx, "confirm_exploratory_lab")}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                              recorded?.action === "confirm_exploratory_lab"
                                ? "bg-amber-700 text-white shadow-2xs"
                                : "bg-amber-100 text-amber-950 ring-1 ring-amber-400 hover:bg-amber-200"
                            }`}
                          >
                            {pgx.confidence_profile?.targeted_test_name_es
                              ? `Solicitar ${pgx.confidence_profile.targeted_test_name_es.slice(0, 68)}${pgx.confidence_profile.targeted_test_name_es.length > 68 ? "…" : ""} (${pgx.confidence_profile.typical_tat_es})`
                              : `Solicitar test PGx clínico confirmatorio ${pgx.gene} (recomendado)`}
                          </button>
                          <button
                            type="button"
                            onClick={() => handleRecordPgxConstancia(pgx, "keep_confirmed")}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                              recorded?.action === "keep_confirmed"
                                ? "bg-emerald-700 text-white shadow-2xs"
                                : "bg-white text-emerald-900 ring-1 ring-emerald-300 hover:bg-emerald-50"
                            }`}
                          >
                            Mantener bajo vigilancia clínica mientras se confirma
                          </button>
                        </>
                      ) : (
                        <>
                          {!isCompatible && (
                            <>
                              <button
                                type="button"
                                onClick={() => handleRecordPgxConstancia(pgx, "switch")}
                                className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                  recorded?.action === "switch"
                                    ? "bg-indigo-800 text-white shadow-2xs"
                                    : "bg-white text-indigo-950 ring-1 ring-indigo-300 hover:bg-indigo-100"
                                }`}
                              >
                                {firstSwitch?.replacement_drug_es
                                  ? `Cambiar por ${firstSwitch.replacement_drug_es}`
                                  : "Cambiar por alternativa"}
                              </button>
                              <button
                                type="button"
                                onClick={() => handleRecordPgxConstancia(pgx, "dose_adjust")}
                                className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                  recorded?.action === "dose_adjust"
                                    ? "bg-indigo-800 text-white shadow-2xs"
                                    : "bg-white text-indigo-950 ring-1 ring-indigo-300 hover:bg-indigo-100"
                                }`}
                              >
                                Ajustar dosis por PGx
                              </button>
                              <button
                                type="button"
                                onClick={() => handleRecordPgxConstancia(pgx, "avoid")}
                                className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                  recorded?.action === "avoid"
                                    ? "bg-rose-700 text-white shadow-2xs"
                                    : "bg-white text-rose-900 ring-1 ring-rose-300 hover:bg-rose-50"
                                }`}
                              >
                                Evitar / Suspender
                              </button>
                            </>
                          )}
                          <button
                            type="button"
                            onClick={() => handleRecordPgxConstancia(pgx, "keep_confirmed")}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                              recorded?.action === "keep_confirmed"
                                ? "bg-emerald-700 text-white shadow-2xs"
                                : "bg-white text-emerald-900 ring-1 ring-emerald-300 hover:bg-emerald-50"
                            }`}
                          >
                            {isCompatible
                              ? "Dejar constancia: compatible (mantener)"
                              : "Mantener bajo vigilancia clínica"}
                          </button>
                          {!pgx.using_known_genotype && (
                            <button
                              type="button"
                              onClick={() => handleRecordPgxConstancia(pgx, "order_test")}
                              className={`rounded-lg px-2.5 py-1 text-[11px] font-bold transition ${
                                recorded?.action === "order_test"
                                  ? "bg-amber-700 text-white shadow-2xs"
                                  : "bg-white text-amber-950 ring-1 ring-amber-300 hover:bg-amber-50"
                              }`}
                            >
                              Solicitar test {pgx.gene}
                            </button>
                          )}
                        </>
                      )}
                    </div>

                    {recorded && (
                      <div className="flex items-center gap-1.5 text-[11px] font-semibold text-emerald-900">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-700 shrink-0" aria-hidden="true" />
                        <span>Constancia registrada: {recorded.summary_es}</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="rounded-lg bg-emerald-50 px-3 py-2 text-xs text-emerald-950 ring-1 ring-emerald-200">
              Genotipos declarados ({(data.profile_echo.known_genotypes || []).map((g) => `${g.gene} ${g.phenotype}`).join(", ")}) verificados: sin alertas accionables con los medicamentos activos actuales.
            </div>
          )}
        </div>
      )}

      {/* Pre-entered Initial Dose Alerts (from Step 1 medication chips) */}
      {(data.initial_posology_alerts?.length || 0) > 0 && currentPosologies.length === 0 && (
        <div className="space-y-1.5 rounded-xl border border-rose-300 bg-rose-50/90 p-3 text-xs text-rose-950">
          <div className="flex items-center gap-1.5 font-extrabold">
            <AlertOctagon className="h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
            Alertas detectadas en las dosis ingresadas al inicio ({data.initial_posology_alerts!.length}):
          </div>
          {data.initial_posology_alerts!.map((al) => (
            <div key={al.alert_id} className="rounded-lg bg-white/90 px-2.5 py-1.5 text-[11px] ring-1 ring-rose-200">
              <strong className="text-rose-950">{al.title_es}:</strong> {al.detail_es}
            </div>
          ))}
        </div>
      )}

      {/* Active International + Local Country Guideline Reference Strip */}
      {availableGuidelineRefs.length > 0 && (
        <div className="rounded-xl border border-teal-200 bg-white/95 p-3 shadow-2xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-1.5 text-xs font-extrabold text-teal-950">
              <BookOpenCheck className="h-4 w-4 shrink-0 text-teal-700" aria-hidden="true" />
              Guías disponibles para este caso (Internacional + Local · {data.country_context.country_name_es}):
            </div>
            {onJumpToGuidelines && (
              <button
                type="button"
                onClick={onJumpToGuidelines}
                className="inline-flex items-center gap-1 rounded-lg bg-teal-50 px-2.5 py-1 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200 transition hover:bg-teal-100"
              >
                <Compass className="h-3 w-3 shrink-0" aria-hidden="true" />
                Explorar Guías y MBE completas
              </button>
            )}
          </div>
          <p className="mt-1 text-[11px] text-slate-600">
            Toca cualquier guía para citarla explícitamente como respaldo del plan (también se adjunta automáticamente al marcar una conducta de guía o MBE):
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {availableGuidelineRefs.map((ref) => {
              const active = selectedRefs.includes(ref.shortRef);
              return (
                <button
                  key={ref.guideline_id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => toggleGuidelineRef(ref.shortRef)}
                  className={`inline-flex min-h-[30px] items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-bold transition ${
                    active
                      ? "bg-teal-800 text-white shadow-2xs ring-2 ring-teal-300"
                      : "bg-teal-50/70 text-teal-950 ring-1 ring-teal-200 hover:bg-teal-100"
                  }`}
                >
                  {active ? (
                    <Check className="h-3 w-3 shrink-0 text-amber-300" aria-hidden="true" />
                  ) : ref.localPart ? (
                    <Landmark className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
                  ) : (
                    <Globe className="h-3 w-3 shrink-0 text-indigo-700" aria-hidden="true" />
                  )}
                  <span>{ref.shortRef}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* v2.30.0 Smart Simulated Replacement & Multi-Drug Conflict Graph Launcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-indigo-300 bg-gradient-to-r from-indigo-950 via-indigo-900 to-teal-900 p-3.5 text-white shadow-xs">
        <div className="min-w-0 flex-1 space-y-0.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="inline-flex items-center gap-1 rounded-full bg-white/15 px-2 py-0.5 text-[10px] font-extrabold text-amber-200 ring-1 ring-white/25">
              <GitBranch className="h-3 w-3" aria-hidden="true" />
              {alertGeneratingDrugCount >= 2
                ? `Grafo de Conflictos (${alertGeneratingDrugCount} fármacos con alertas)`
                : alertGeneratingDrugCount === 1
                  ? "Simulador por fármaco (1 con alerta)"
                  : "Simulador de optimización"}
            </span>
            <span className="text-[10px] font-bold text-emerald-200">
              Resolución integral 100 % · Interacciones + MBE + Órganos + Estado
            </span>
          </div>
          <p className="text-xs leading-snug text-indigo-100">
            Explica cada problema y el grafo, verifica en vivo <strong>todas las alternativas en conjunto</strong> (detectando choques cruzados o traspasos orgánicos)
            {alertGeneratingDrugCount >= 2
              ? " y traslada la solución completa al Plan Acordado y Posología."
              : " y traslada el ajuste verificado al Plan Acordado y Posología."}
          </p>
          {data.organ_load_profile && data.organ_load_profile.elevated_count > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <span className="text-[10px] font-semibold text-indigo-200">Convergencia orgánica:</span>
              {data.organ_load_profile.organs
                .filter((o) => o.band !== "habitual")
                .slice(0, 3)
                .map((org) => (
                  <span
                    key={org.organ_id}
                    className={`rounded-full px-2 py-0.5 text-[10px] font-bold ring-1 ${
                      org.band === "atencion"
                        ? "bg-rose-500/25 text-rose-100 ring-rose-300/40"
                        : "bg-amber-400/20 text-amber-100 ring-amber-300/40"
                    }`}
                  >
                    {org.label_clinical_es.split(" y ")[0]}: {org.band_label_clinical_es}
                  </span>
                ))}
            </div>
          )}
        </div>
        <div className="flex flex-col items-end gap-1">
          <button
            type="button"
            onClick={handleRequestOpenOptimizer}
            className="inline-flex min-h-[40px] shrink-0 items-center gap-2 rounded-xl bg-amber-400 px-3.5 py-2 text-xs font-extrabold text-indigo-950 shadow-xs transition hover:bg-amber-300"
          >
            <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
            {alertGeneratingDrugCount >= 2
              ? "Resolver interacciones + Grafo"
              : "Proponer reemplazo / ajuste seguro"}
          </button>
          {!isProActive && !isHospitalMode && !IS_NATIVE_SHELL && (
            <span className="text-[10px] font-semibold text-indigo-200">
              {getRemainingFreeOptimizerRuns(optimizerQuota)}/{FREE_ANON_OPTIMIZER_RUNS} resoluciones complejas gratis este mes · ≤4 fárm. siempre gratis
            </span>
          )}
        </div>
      </div>

      {optimizerQuotaModalOpen && !IS_NATIVE_SHELL && (
        <div
          className="no-print fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-3 backdrop-blur-xs sm:p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="optimizer-quota-title"
        >
          <div className="w-full max-w-md overflow-hidden rounded-2xl border border-indigo-200 bg-white shadow-2xl">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 px-5 py-4">
              <div className="flex items-center gap-2.5">
                <span className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
                  <Sparkles className="h-5 w-5" aria-hidden="true" />
                </span>
                <div>
                  <h3 id="optimizer-quota-title" className="text-base font-bold text-slate-900">
                    Completaste tus {FREE_ANON_OPTIMIZER_RUNS} resoluciones complejas del mes
                  </h3>
                  <p className="text-xs text-slate-600">
                    100 % de las alertas de seguridad siguen abiertas gratis
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setOptimizerQuotaModalOpen(false)}
                aria-label="Cerrar aviso de cuota"
                className="inline-flex h-9 w-9 items-center justify-center rounded-xl text-slate-500 hover:bg-slate-100 hover:text-slate-900"
              >
                <X className="h-5 w-5" aria-hidden="true" />
              </button>
            </div>
            <div className="space-y-3.5 px-5 py-4 text-xs leading-relaxed text-slate-700">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/80 p-3 text-emerald-950">
                <p className="font-bold">Compromiso clínico Concomitant Pascal:</p>
                <p className="mt-0.5">
                  Todas las alertas de interacciones, farmacogenética (PGx), alergias, duplicidades, guías clínicas y el optimizador en casos simples (≤4 fármacos) o ejemplos <strong>nunca se bloquean</strong>.
                </p>
              </div>
              <p>
                Para ejecutar <strong>resoluciones complejas ilimitadas con Grafo de Conflictos</strong>, petitorio institucional en stock y exportación HCE avanzada (RAYEN / TrakCare / Selene / Diraya), activa tu acceso profesional.
              </p>
              {!IS_NATIVE_SHELL && (
                <div className="space-y-2 pt-1">
                  {onOpenProModal && (
                    <button
                      type="button"
                      onClick={() => {
                        setOptimizerQuotaModalOpen(false);
                        onOpenProModal("license");
                      }}
                      className="inline-flex min-h-[42px] w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-800 px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-indigo-900"
                    >
                      <Award className="h-4 w-4" aria-hidden="true" />
                      Ya tengo llave Pro / Prueba 14 días →
                    </button>
                  )}
                  <a
                    href={`mailto:soporte@drugsconcomitant.com?subject=${encodeURIComponent(
                      "Solicitud Prueba Pro 14 días gratis (sin tarjeta) — Concomitant Pascal",
                    )}&body=${encodeURIComponent(
                      "Hola equipo Pascal,\n\nSolicito una llave de Prueba Pro gratuita por 14 días (sin tarjeta) para usar el Optimizador con Grafo ilimitado.\n\n- Especialidad / Rol:\n- Institución / País:\n\nGracias.",
                    )}`}
                    className="inline-flex min-h-[40px] w-full items-center justify-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-4 py-2 text-xs font-bold text-indigo-950 transition hover:bg-indigo-100"
                  >
                    <Mail className="h-4 w-4" aria-hidden="true" />
                    Solicitar Prueba Pro 14 días gratis (sin tarjeta)
                  </a>
                </div>
              )}
              <div className="flex justify-end pt-1">
                <button
                  type="button"
                  onClick={() => setOptimizerQuotaModalOpen(false)}
                  className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Continuar revisando alertas gratis
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <RegimenOptimizerModal
        open={optimizerOpen}
        onClose={() => setOptimizerOpen(false)}
        data={data}
        appliedOptionIds={currentPlan.decisions.map((d) => d.option_id)}
        onApplySingleOption={handleApplyOptimizerSingleOption}
        onApplyGraphPath={handleApplyOptimizerGraphPath}
        onApplyBundle={handleApplyOptimizerBundle}
        externalConditionLines={externalConditionLines}
        pascalDxDiseaseId={pascalDxDiseaseId}
        pascalDxDiseaseNameEs={pascalDxDiseaseNameEs}
      />

      <div className="grid gap-4 lg:grid-cols-3">
        {/* Left 2 columns: structured options (DDI/PGx + Guidelines + MBE) + labs + short note */}
        <div className="space-y-3 lg:col-span-2">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <div className="text-xs font-bold text-slate-800">
                  1. Conductas acordadas (con respaldo explícito de Guía, MBE o Función/Mecanismo):
                </div>
                <button
                  type="button"
                  aria-expanded={conductsExpanded}
                  onClick={() => setConductsExpanded((v) => !v)}
                  className="inline-flex items-center gap-1 rounded-full border border-indigo-300 bg-indigo-50 px-2.5 py-1 text-[11px] font-extrabold text-indigo-900 transition hover:bg-indigo-100"
                >
                  {conductsExpanded ? (
                    <>
                      <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
                      Contraer lista
                    </>
                  ) : (
                    <>
                      <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
                      Explorar ({allOptions.length})
                    </>
                  )}
                </button>
              </div>
              <div className="flex flex-wrap gap-1" role="tablist" aria-label="Filtrar origen de conductas">
                {(
                  [
                    { id: "all", label: `Todas (${allOptions.length})` },
                    ...(hosp4AxisOptions.length > 0
                      ? [{ id: "hospital_4axis" as const, label: `Hospitalario 4-Ejes (${hosp4AxisOptions.length})` }]
                      : []),
                    ...(pgxOptions.length > 0
                      ? [{ id: "pgx" as const, label: `Farmacogenética (${pgxOptions.length})` }]
                      : []),
                    ...(mechOptions.length > 0
                      ? [{ id: "mechanism" as const, label: `Función / Mecanismo (${mechOptions.length})` }]
                      : []),
                    ...(guideOptions.length > 0
                      ? [{ id: "guidelines" as const, label: `Guías Int. + Local (${guideOptions.length})` }]
                      : []),
                    ...(mbeOptions.length > 0
                      ? [{ id: "mbe" as const, label: `Alternativas MBE (${mbeOptions.length})` }]
                      : []),
                    ...(ddiOptions.length > 0
                      ? [{ id: "ddi_pgx" as const, label: `Cruces DDI (${ddiOptions.length})` }]
                      : []),
                  ] as Array<{ id: PlanCategoryTab; label: string }>
                ).map((tab) => {
                  const active = conductsExpanded && categoryTab === tab.id;
                  return (
                    <button
                      key={`plan-cat-${tab.id}`}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      onClick={() => {
                        if (conductsExpanded && categoryTab === tab.id) {
                          setConductsExpanded(false);
                        } else {
                          setCategoryTab(tab.id);
                          setConductsExpanded(true);
                        }
                      }}
                      className={`rounded-full px-2.5 py-1 text-[11px] font-extrabold transition ${
                        active
                          ? tab.id === "mbe"
                            ? "bg-violet-800 text-white"
                            : tab.id === "mechanism"
                              ? "bg-sky-800 text-white"
                              : tab.id === "guidelines"
                                ? "bg-teal-800 text-white"
                                : "bg-indigo-800 text-white"
                          : "bg-white text-slate-700 ring-1 ring-slate-300 hover:bg-indigo-50"
                      }`}
                    >
                      {tab.label}
                    </button>
                  );
                })}
              </div>
            </div>

            {!conductsExpanded && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-dashed border-indigo-200 bg-white/80 px-3 py-2 text-[11.5px] text-slate-600">
                <span>
                  Catálogo de conductas contraído ({allOptions.length} opciones de PGx, Guías y MBE disponibles
                  {currentPlan.decisions.length > 0 ? ` · ${currentPlan.decisions.length} seleccionada(s) abajo` : ""}).
                  Haz clic en cualquier categoría arriba o en <strong>Explorar</strong> si deseas revisar o marcar opciones.
                </span>
              </div>
            )}

            {conductsExpanded && displayedOptions.map((opt) => {
              const selected = currentPlan.decisions.find((d) => d.option_id === opt.option_id);
              const kindBadge = KIND_BADGE[opt.evidence_kind];
              return (
                <div
                  key={opt.option_id}
                  className={`rounded-xl border p-3 transition ${
                    selected
                      ? "border-indigo-500 bg-white ring-1 ring-indigo-300"
                      : "border-slate-200 bg-white/85 hover:bg-white"
                  }`}
                >
                  <label className="flex cursor-pointer items-start gap-2.5 text-xs">
                    <input
                      type="checkbox"
                      checked={Boolean(selected)}
                      onChange={() => toggleOption(opt)}
                      className="mt-0.5 h-4 w-4 rounded border-slate-400 text-indigo-700"
                    />
                    <div className="flex-1 space-y-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span
                          className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-extrabold ring-1 ${kindBadge.style}`}
                        >
                          {opt.evidence_kind === "hospital_4axis" ? (
                            <Building2 className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : opt.evidence_kind === "pgx_adjustment" ? (
                            <Dna className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : opt.evidence_kind === "ebm_exploratory" ? (
                            <Compass className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : opt.evidence_kind === "mechanism_function" ? (
                            <FlaskConical className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : opt.evidence_kind === "local_guideline" ? (
                            <Landmark className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : opt.evidence_kind === "ddi_pgx" ? (
                            <ShieldCheck className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          ) : (
                            <BookOpenCheck className="h-2.5 w-2.5 shrink-0" aria-hidden="true" />
                          )}
                          {kindBadge.label}
                        </span>
                        {opt.evidence_grade_es && (
                          <span className="inline-flex items-center gap-1 rounded-md bg-indigo-900 px-2 py-0.5 text-[10px] font-extrabold text-white">
                            <Award className="h-2.5 w-2.5 text-amber-300" aria-hidden="true" />
                            {opt.evidence_grade_es}
                          </span>
                        )}
                        {opt.public_formulary_friendly && (
                          <span className="rounded bg-emerald-100 px-1.5 py-0.5 text-[10px] font-semibold text-emerald-900">
                            {opt.local_country_badge ? "Adaptación local" : "Formulario público"}
                          </span>
                        )}
                        {opt.mbe_safety_status === "compatible_basic" && (
                          <span className="inline-flex items-center gap-0.5 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-900 ring-1 ring-emerald-200">
                            <CheckCircle2 className="h-2.5 w-2.5 text-emerald-700" aria-hidden="true" />
                            Perfil compatible
                          </span>
                        )}
                        {opt.mbe_safety_status === "caution_in_profile" && (
                          <span className="inline-flex items-center gap-0.5 rounded-full bg-rose-50 px-2 py-0.5 text-[10px] font-bold text-rose-900 ring-1 ring-rose-200">
                            <AlertTriangle className="h-2.5 w-2.5 text-rose-700" aria-hidden="true" />
                            Revisar precaución
                          </span>
                        )}
                      </div>

                      <div className="font-bold text-slate-900">
                        <span className="text-teal-900">[{opt.target_drug_es}]</span> {opt.label_es}
                      </div>

                      <div className="text-[11px] font-semibold text-indigo-950">
                        Basado en: <span className="font-bold">{opt.evidence_basis_es}</span>
                      </div>

                      {opt.rationale_es && (
                        <p className="text-[11px] leading-relaxed text-slate-600">{opt.rationale_es}</p>
                      )}
                    </div>
                  </label>

                  {/* Interactive 1-Click MBE Drug Chips: clicking enters the analysis AND configures Posology (same-class swap or add-on)! */}
                  {opt.category === "mbe" &&
                    opt.selectable_mbe_drugs &&
                    opt.selectable_mbe_drugs.length > 0 && (
                      <div className="mt-2.5 space-y-1.5 border-t border-violet-100 pl-6 pt-2 text-[11px]">
                        <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] font-semibold text-violet-950">
                          <Sparkles className="h-3 w-3 shrink-0 text-violet-700" aria-hidden="true" />
                          <span>
                            {opt.mbe_replace_target_es
                              ? `1 clic incorpora el medicamento MBE al análisis y Posología (suspende ${opt.mbe_replace_target_es}):`
                              : "1 clic añade este medicamento MBE al análisis y Posología (sin suspender tus medicamentos actuales):"}
                          </span>
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {opt.selectable_mbe_drugs.map((chip) => (
                            <button
                              key={`${opt.option_id}-mbe-chip-${chip.query_value}`}
                              type="button"
                              onClick={() =>
                                handleApplySwapIntoAnalysis(
                                  opt,
                                  chip.query_value,
                                  chip.inn_en,
                                  "Alternativa MBE · Plan Acordado",
                                )
                              }
                              className="inline-flex min-h-[30px] items-center gap-1 rounded-full bg-violet-800 px-2.5 py-1 text-[11px] font-bold text-white shadow-2xs transition hover:bg-violet-900"
                            >
                              <ArrowRightLeft className="h-3 w-3 shrink-0 text-amber-300" aria-hidden="true" />
                              {opt.mbe_replace_target_es
                                ? `Usar ${chip.query_value} en lugar de ${opt.mbe_replace_target_es}`
                                : `Añadir ${chip.query_value} al análisis y posología`}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                  {/* Live Step 1 -> Step 2 Switch Confirmation + 1-Click Re-analyze Swap Bar */}
                  {selected &&
                    opt.action_type === "switch_drug" &&
                    (opt.replacement_drug_es || linkedByOption[opt.option_id]?.stoppedTargetInn) && (
                      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-teal-200 bg-teal-50/80 px-2.5 py-1.5 pl-3 text-[11px] text-teal-950">
                        <span className="inline-flex flex-wrap items-center gap-1 font-bold">
                          <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-teal-700" aria-hidden="true" />
                          Posología sincronizada:{" "}
                          {(() => {
                            const mt = findTargetDrugInRegimen(opt.target_drug_es, data.drugs);
                            const tName = mt
                              ? mt.drug.inn_es.split(" (")[0].trim()
                              : opt.target_drug_es;
                            return opt.replacement_drug_es
                              ? `${tName} → Suspender · ${opt.replacement_drug_es} → Iniciar nuevo`
                              : `${tName} → Suspender`;
                          })()}
                        </span>
                        {onApplyPlanSwapToAnalysis &&
                          opt.replacement_drug_es &&
                          !data.drugs.some(
                            (ds) =>
                              ds.drug.resolved &&
                              ds.drug.inn_en.toLowerCase() ===
                                (opt.replacement_drug_inn_en || "").toLowerCase(),
                          ) && (
                            <button
                              type="button"
                              onClick={() =>
                                handleApplySwapIntoAnalysis(
                                  opt,
                                  opt.replacement_drug_es!,
                                  opt.replacement_drug_inn_en,
                                  opt.category === "mechanism"
                                    ? "Función / Mecanismo · Plan Acordado"
                                    : "Cambio DDI/PGx · Plan Acordado",
                                )
                              }
                              className="inline-flex min-h-[28px] items-center gap-1 rounded-lg bg-teal-800 px-2.5 py-1 text-[11px] font-bold text-white transition hover:bg-teal-900"
                            >
                              <RefreshCw className="h-3 w-3 shrink-0" aria-hidden="true" />
                              Aplicar al análisis (dejar {opt.replacement_drug_es}
                              {findTargetDrugInRegimen(opt.target_drug_es, data.drugs)
                                ? ` sin ${findTargetDrugInRegimen(opt.target_drug_es, data.drugs)!.drug.inn_es.split(" (")[0]}`
                                : ""}
                              )
                            </button>
                          )}
                      </div>
                    )}

                  {selected && opt.action_type === "pause_temporary" && (
                    <div className="mt-2 flex flex-wrap items-center gap-2 border-t border-slate-100 pl-6 pt-2 text-[11px] text-indigo-950">
                      <span className="font-semibold">Reanudar tras:</span>
                      {[7, 10, 14].map((d) => (
                        <button
                          key={d}
                          type="button"
                          onClick={() => updateResumeDays(opt.option_id, d)}
                          className={`rounded-md px-2 py-0.5 font-bold ${
                            selected.resume_days === d
                              ? "bg-indigo-700 text-white"
                              : "bg-slate-100 text-slate-800 hover:bg-slate-200"
                          }`}
                        >
                          {d} días
                        </button>
                      ))}
                      {selected.resume_days && (
                        <span className="font-bold text-amber-900">
                          → retomar el{" "}
                          {formatResumeDateEs(currentPlan.created_date_iso, selected.resume_days)}
                        </span>
                      )}
                    </div>
                  )}
                </div>
              );
            })}

            {conductsExpanded && categoryTab === "all" && allOptions.length > displayedOptions.length && (
              <button
                type="button"
                onClick={() => setShowAllInAllTab(true)}
                className="inline-flex items-center gap-1 rounded-xl border border-indigo-200 bg-white px-3 py-1.5 text-xs font-bold text-indigo-900 transition hover:bg-indigo-50"
              >
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                Ver todas las conductas disponibles ({allOptions.length})
              </button>
            )}
          </div>

          {/* Live Preview of Selected Plan with Explicit Guideline / MBE Attribution */}
          {currentPlan.decisions.length > 0 && (
            <div className="rounded-xl border border-indigo-300 bg-white p-3 text-xs shadow-2xs">
              <div className="flex items-center gap-1.5 font-extrabold text-indigo-950">
                <CheckCircle2 className="h-4 w-4 text-emerald-700" aria-hidden="true" />
                Resumen del plan ajustado ({currentPlan.decisions.length}{" "}
                {currentPlan.decisions.length === 1 ? "conducta" : "conductas"} — visible en QR y hoja impresa):
              </div>
              <ul className="mt-2 space-y-1.5">
                {currentPlan.decisions.map((dec) => (
                  <li
                    key={`sel-prev-${dec.option_id}`}
                    className="flex items-start justify-between gap-2 rounded-lg bg-indigo-50/60 px-2.5 py-1.5"
                  >
                    <div>
                      <div className="font-bold text-slate-900">
                        • [{dec.target_drug_es}] {dec.label_es}
                      </div>
                      {(dec.evidence_basis_es || dec.evidence_grade_es) && (
                        <div className="mt-0.5 text-[11px] font-semibold text-indigo-900">
                          Respaldo: <strong>{dec.evidence_basis_es || "Guía clínica"}</strong>
                          {dec.evidence_grade_es ? ` · ${dec.evidence_grade_es}` : ""}
                        </div>
                      )}
                    </div>
                    <button
                      type="button"
                      onClick={() => removeDecisionById(dec.option_id)}
                      aria-label={`Quitar conducta ${dec.label_es}`}
                      className="rounded-md p-1 text-slate-500 hover:bg-rose-100 hover:text-rose-800"
                    >
                      <X className="h-3.5 w-3.5" aria-hidden="true" />
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* STEP 2: Structured Posology & Real-Time Prescribing-Error Alerts */}
          <PosologyPlanEditor
            data={data}
            posologies={currentPosologies}
            alerts={posologyAlerts}
            extraRefs={extraPosologyRefs}
            onAddExtraRef={handleAddExtraRef}
            onChangePosologies={handlePosologiesChange}
            autoExpandInn={autoExpandInn}
            loadingRefInns={loadingRefInns}
          />

          {/* LIVE ADJUSTED PILLBOX CORROBORATION & 1-CLICK PRINT (synced with 2. Posología acordada!) */}
          <AdjustedPillboxPreview
            schedule={adjustedPreviewSchedule}
            scheduleConfig={scheduleConfig}
            agreedPosologies={currentPosologies}
            hasUnackedCritical={hasUnackedCritical}
            isOpen={pillboxPreviewOpen}
            onToggleOpen={() => setPillboxPreviewOpen((prev) => !prev)}
            onPrintAdjustedPillbox={onPrintAdjustedPillbox || onPrintAgreedPlan}
            onJumpToFullPillbox={onJumpToSchedule}
          />

          {availableLabOptions.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-xs font-bold text-slate-800">
                3. Exámenes de control solicitados (según guías y cruces):
              </div>
              <div className="flex flex-wrap gap-1.5">
                {availableLabOptions.map((ord) => {
                  const active = currentPlan.follow_up_labs.includes(ord.label);
                  return (
                    <button
                      key={ord.label}
                      type="button"
                      aria-pressed={active}
                      title={ord.sourceHint}
                      onClick={() => toggleLab(ord.label)}
                      className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition ${
                        active
                          ? "bg-indigo-800 text-white"
                          : "bg-white text-slate-800 ring-1 ring-slate-300 hover:bg-indigo-50"
                      }`}
                    >
                      {ord.label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}

          <div>
            <label htmlFor="clinician-note" className="mb-1 block text-xs font-bold text-slate-800">
              4. Indicación breve para casa (anónima — NO escribir nombre ni RUT/DNI):
            </label>
            <textarea
              id="clinician-note"
              rows={2}
              maxLength={140}
              value={currentPlan.clinician_note_es}
              onChange={(e) =>
                onChangePlan({
                  ...currentPlan,
                  clinician_note_es: e.target.value,
                  created_date_iso: new Date().toISOString().slice(0, 10),
                })
              }
              placeholder="Ej: Ajuste basado en guía ESC/EAS 2025 + cobertura local. Control lipídico en 8 semanas."
              className="w-full rounded-xl border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 sm:text-xs"
            />
          </div>
        </div>

        {/* Mobile unified 1-thumb "Entregar al paciente / HCE" sheet (<1024px) */}
        <MobilePatientHandoffSheet
          returnShareUrl={returnShareUrl}
          drugsCount={data.drugs.length}
          currentPlan={currentPlan}
          currentPosologies={currentPosologies}
          hasUnackedCritical={hasUnackedCritical}
          criticalAlertsCount={criticalAlerts.length}
          unresolvedDupCount={unresolvedDupCount}
          onToggleCriticalOverride={toggleCriticalOverride}
          onPrintAgreedPlan={onPrintAgreedPlan}
          onPrintAdjustedPillbox={onPrintAdjustedPillbox}
          onOpenAdjustedPillbox={openAndScrollToAdjustedPillbox}
          onCopyReturnLink={handleCopyReturn}
          copiedReturn={copiedReturn}
        />

        {/* Right column: Sticky Return QR + Critical Alert Gate + 1-page Print & Copy Link */}
        <div className="flex flex-col items-center justify-between gap-3 rounded-xl border border-indigo-200 bg-white p-4 text-center lg:sticky lg:top-20 lg:self-start">
          <div className="space-y-1">
            <div className="inline-flex items-center gap-1 text-xs font-bold text-indigo-950">
              <QrCode className="h-4 w-4 text-indigo-800" aria-hidden="true" />
              QR de retorno para Paciente / Cuidador
            </div>
            <p className="text-[11px] text-slate-600">
              Al escanearlo en casa, Pascal abre la vista Cuidador con la <strong>posología acordada</strong>, conductas y respaldo de guía destacados arriba.
            </p>
          </div>

          {hasUnackedCritical ? (
            <div className="w-full space-y-2.5 rounded-xl border-2 border-rose-500 bg-rose-50 p-3 text-left text-xs text-rose-950">
              <div className="flex items-start gap-2">
                <Lock className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" aria-hidden="true" />
                <div>
                  <div className="font-extrabold">
                    QR e impresión bloqueados ({criticalAlerts.length} alerta{criticalAlerts.length > 1 ? "s" : ""} crítica{criticalAlerts.length > 1 ? "s" : ""})
                  </div>
                  <p className="mt-0.5 text-[11px] leading-relaxed">
                    {unresolvedDupCount > 0
                      ? `Hay ${unresolvedDupCount} duplicidad${unresolvedDupCount > 1 ? "es" : ""} terapéutica${unresolvedDupCount > 1 ? "s" : ""} sin resolver arriba (elige un único medicamento en el comparador) o corrige las alertas rojas antes de emitir QR/impresión.`
                      : "Corrige la dosis/unidad marcada en rojo (1 clic) o confirma abajo si es una pauta excepcional bajo tu criterio clínico."}
                  </p>
                </div>
              </div>
              <label className="flex cursor-pointer items-start gap-2 rounded-lg bg-white p-2 text-[11px] font-bold text-rose-950 ring-1 ring-rose-300">
                <input
                  type="checkbox"
                  checked={false}
                  onChange={(e) => toggleCriticalOverride(e.target.checked)}
                  className="mt-0.5 h-4 w-4 shrink-0 accent-rose-700"
                />
                <span>Verifiqué esta dosis excepcional bajo criterio clínico</span>
              </label>
            </div>
          ) : (() => {
            const qrCap = assessQrPayloadCapacity(returnShareUrl, data.drugs.length);
            return (
              <>
                {qrCap.status === "too_large_for_qr" ? (
                  <div className="w-full rounded-xl border border-indigo-200 bg-indigo-50/70 p-3 text-left text-[11px] text-indigo-950">
                    <div className="font-extrabold">Enlace extenso ({qrCap.charCount} car.) — usa Enlace o PDF</div>
                    <p className="mt-1 leading-relaxed text-slate-700">{qrCap.message_es}</p>
                  </div>
                ) : (
                  <>
                    <QrCodeSvg value={returnShareUrl} size={148} expandable label="Código QR con el Plan Acordado en Consulta" />
                    {qrCap.status === "dense" && (
                      <p className="text-[10px] font-medium text-indigo-800">{qrCap.message_es}</p>
                    )}
                  </>
                )}
                {criticalAlerts.length > 0 && (
                  <div className="w-full rounded-lg border border-amber-300 bg-amber-50 px-2.5 py-1.5 text-[10px] font-bold text-amber-950">
                    Dosis excepcional verificada por profesional ({criticalAlerts.length} alerta{criticalAlerts.length > 1 ? "s" : ""} confirmada{criticalAlerts.length > 1 ? "s" : ""}).
                  </div>
                )}
              </>
            );
          })()}

          <div className="flex w-full flex-col gap-2">
            <button
              type="button"
              disabled={hasUnackedCritical}
              onClick={onPrintAgreedPlan}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-800 px-3 py-2 text-xs font-bold text-white hover:bg-indigo-900 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <Printer className="h-3.5 w-3.5" aria-hidden="true" />
              Imprimir Plan Acordado (1 pág.)
            </button>
            <button
              type="button"
              onClick={openAndScrollToAdjustedPillbox}
              className="inline-flex min-h-[42px] w-full items-center justify-center gap-1.5 rounded-xl border-2 border-teal-600 bg-teal-50 px-3 py-2 text-xs font-extrabold text-teal-950 transition hover:bg-teal-100"
            >
              <CalendarRange className="h-3.5 w-3.5 text-teal-800" aria-hidden="true" />
              {pillboxPreviewOpen
                ? "Ver Pastillero Ajustado (abierto)"
                : "Abrir Pastillero Ajustado (dosis + franjas)"}
            </button>
            {onPrintAdjustedPillbox && (
              <button
                type="button"
                disabled={hasUnackedCritical}
                onClick={onPrintAdjustedPillbox}
                className="inline-flex min-h-[42px] w-full items-center justify-center gap-1.5 rounded-xl bg-teal-800 px-3 py-2 text-xs font-bold text-white transition hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <Printer className="h-3.5 w-3.5" aria-hidden="true" />
                Imprimir Pastillero Ajustado (franjas + dosis)
              </button>
            )}
            <button
              type="button"
              disabled={hasUnackedCritical}
              onClick={() => void handleCopyReturn()}
              className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-indigo-300 bg-indigo-50 px-3 py-2 text-xs font-semibold text-indigo-950 hover:bg-indigo-100 disabled:cursor-not-allowed disabled:opacity-45"
            >
              {copiedReturn ? <Check className="h-3.5 w-3.5 text-emerald-700" /> : <Link2 className="h-3.5 w-3.5" />}
              {copiedReturn ? "¡Enlace de retorno copiado!" : "Copiar enlace de retorno (#case=)"}
            </button>
            {(currentPlan.decisions.some((d) => Boolean(d.resume_days)) ||
              currentPosologies.some((p) => p.status !== "stop" && p.frequency_code !== "prn") ||
              currentPlan.follow_up_labs.length > 0) && (
              <button
                type="button"
                disabled={hasUnackedCritical}
                onClick={() => downloadPlanIcs(currentPlan)}
                className="inline-flex min-h-[44px] w-full items-center justify-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-45"
              >
                <CalendarPlus className="h-3.5 w-3.5 text-indigo-700" aria-hidden="true" />
                Descargar recordatorio (.ics)
              </button>
            )}
          </div>

          {/* Genetic Privacy Toggle for Return QR (ONLY for Lane 1 confirmed clinical genotypes; Lane 2 raw files NEVER enter QR payload.gn!) */}
          {(data.profile_echo.known_genotypes || []).some(
            (g) =>
              g.evidence_status !== "exploratory_raw_unconfirmed" &&
              (!g.assay_modality || g.assay_modality === "validated_pgx_report"),
          ) && (
            <label className="w-full flex cursor-pointer items-start gap-2 rounded-xl border border-indigo-200 bg-indigo-50/60 p-2.5 text-left text-[11px] text-indigo-950">
              <input
                type="checkbox"
                checked={Boolean(currentPlan.include_genotypes_in_qr)}
                onChange={(e) =>
                  onChangePlan({
                    ...currentPlan,
                    include_genotypes_in_qr: e.target.checked,
                    created_date_iso: new Date().toISOString().slice(0, 10),
                  })
                }
                className="mt-0.5 h-3.5 w-3.5 shrink-0 accent-indigo-700"
              />
              <span>
                <strong>Incluir genotipos clínicos confirmados en QR de retorno</strong> (desactivado por defecto por privacidad genética; las señales de archivos crudos de ADN nunca se incluyen en el QR; la constancia de ajuste PGx sí viaja en el plan).
              </span>
            </label>
          )}

          <p className="flex items-center gap-1 text-[10px] text-slate-500">
            <ShieldCheck className="h-3 w-3 shrink-0 text-teal-700" aria-hidden="true" />
            Enlace en fragmento #hash · Cero PHI en servidor
          </p>
        </div>
      </div>

      {/* Persistent No-SaMD Clinical Authoring Governance Strip */}
      <p className="rounded-xl border border-slate-200 bg-white/80 px-3 py-2 text-[11px] leading-relaxed text-slate-600">
        <strong>Referencia orientativa de ficha técnica (No-SaMD · 0 % PHI):</strong> los rangos posológicos y alertas deterministas provienen de fuentes regulatorias públicas (FDA SPL, AEMPS CIMA, EMA EPAR, OMS) y <strong>no constituyen prescripción automática</strong>. Cada dosis, unidad, frecuencia y duración es definida y verificada exclusivamente por el profesional habilitado según su criterio clínico individual.
      </p>
    </section>
  );
}
