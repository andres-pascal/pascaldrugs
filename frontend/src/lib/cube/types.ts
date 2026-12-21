/**
 * Portable TypeScript contracts for Query & Action Cube v3.1 (0% PHI · DOM-free).
 * Designed to run identically in Next.js Web/PWA (Fase 1), Vitest, and React Native Expo (Fase 2).
 */

export type PlatformType =
  | "DTC_ARRAY_RAW"
  | "NGS_PANEL"
  | "WES"
  | "WGS_30X_SHORT"
  | "LONG_READ_HIFI"
  | "NO_TEST";

export type LabGrade = "CLIA_CAP_CLINICAL" | "DTC_OR_RESEARCH";
export type AcquisitionMode = "PREEXISTING_IN_HAND" | "DE_NOVO_ORDER";

export type EpistemicState =
  | "ACTIONABLE_CONFIRMED"
  | "ACTIONABLE_PROVISIONAL_CONFIRM"
  | "MODIFIER_CALIBRATED"
  | "ABSTAIN_DEFER_ORTHOGONAL"
  | "NEGATIVE_COMPLETE"
  | "INDETERMINATE_BLIND_SPOT"
  | "SUPPRESSED_NON_ACTIONABLE"
  | "VAULTED_CONDITIONAL"
  | "VUS_UNCERTAIN_MONITOR";

export type ProvSubtype =
  | "NONE"
  | "PROV_PRECAUTIONARY_HOLD_ALLOWED"
  | "PROV_NO_IRREVERSIBLE_ACTION"
  | "PROV_HIGH_FP_RARE_ARRAY";

export type NextExamModality =
  | "none"
  | "sanger"
  | "ngs_panel"
  | "qpcr_pgx"
  | "hla_typing"
  | "mlpa_ddpcr"
  | "tp_pcr"
  | "long_read"
  | "wes"
  | "wgs_30x"
  | "biochemistry_imaging";

export type AlertTier =
  | "TIER_0_STAT"
  | "TIER_1_SHORT_TERM"
  | "TIER_2_PASSPORT"
  | "TIER_3_MONITOR"
  | "TIER_4_SUPPRESSED";

export type AudienceLens =
  | "PATIENT_PLAIN"
  | "CAREGIVER_PROXY"
  | "GP_PRIMARY_CARE_1PAGE"
  | "SPECIALIST_LONGITUDINAL_PASSPORT";

export type CompetingMortalityTier =
  | "STANDARD"
  | "MODERATE_COMORBID"
  | "LIMITED_OS_P_LT50_TTB"
  | "PALLIATIVE_EOL";

export type ChildPughClass = "NONE" | "A" | "B" | "C";

export type TriggerType =
  | "PREEMPTIVE"
  | "NEW_RX"
  | "CHRONIC_RX"
  | "PLANNED_SURGERY_CHEMO"
  | "ACUTE_DX"
  | "REPRODUCTIVE"
  | "CASCADE";

export type ClinicalUtilityGrade =
  | "UTIL_OPTIMO"
  | "UTIL"
  | "PARCIAL_TRIAGE"
  | "NO_UTIL";

export type AssayScope =
  | "full_gene"
  | "single_site_sanger"
  | "targeted_panel"
  | "dtc_probe";

export type ClinicalClassification = "P_LP" | "VUS" | "B_LB";

export type GenomeBuild = "GRCh37" | "GRCh38" | "NCBI36" | "CHM13" | "UNKNOWN";

export interface AssayInput {
  platform: PlatformType;
  lab_grade: LabGrade;
  acquisition_mode: AcquisitionMode;
  manifest_custom_probes: string[];
  has_idat?: boolean;
  has_physical_phasing?: boolean;
  specialized_callers?: string[];
}

export interface PatientContextInput {
  age: number;
  sex: "F" | "M";
  postmenopausal?: boolean | null;
  ancestry_weights: Record<string, number>;
  bmi?: number | null;
  weight_kg?: number | null;
  heart_rate_bpm?: number | null;
  prior_stroke: boolean;
  family_history_premature: string[];
  established_diagnoses: string[];
  preclinical_early_states: string[];
  competing_mortality_tier: CompetingMortalityTier;
  child_pugh: ChildPughClass;
  egfr?: number | null;
  crp_mg_l?: number | null;
  labs: Record<string, number>;
  breast_density_birads?: "A" | "B" | "C" | "D" | null;
  planned_surgery: boolean;
  active_oncology: boolean;
  valvular_af: boolean;
}

export interface ExposureInput {
  trigger_type: TriggerType;
  active_drugs: string[];
  planned_drugs: string[];
  chronic_tolerated_drugs: string[];
  alcohol_use: "NONE" | "SOCIAL" | "HEAVY";
}

export interface GenomicVariantInput {
  gene: string;
  variant?: string;
  diplotype?: string | null;
  genotype?: string | null;
  branch_hint?:
    | "MONOGENIC_HIGH"
    | "MONOGENIC_MOD"
    | "PGX_GERMLINE"
    | "ETIOLOGIC_MOD"
    | "TRAIT_NOISE"
    | null;
  is_negative_report?: boolean;
  dp?: number | null;
  gq?: number | null;
  vaf?: number | null;
  mq?: number | null;
  filter_pass?: boolean | null;
  qc_flags?: string[];
  strand_status?: string | null;
  af_global?: number | null;
  af_pop_matched?: number | null;
  format_ps_phased?: boolean | null;
  phase_block_id?: string | null;
  imputation_r2?: number | null;
  hla_posterior_prob?: number | null;
  homoplasmic_alt?: boolean | null;
  probed_directly?: boolean | null;
  cis_rescue_variant?: string | null;
  rs887829_tt_cue?: boolean;
  clinical_classification?: ClinicalClassification;
  assay_override?: AssayInput | null;
  assay_scope?: AssayScope;
  rsid?: string | null;
  hgvs_c?: string | null;
  hgvs_p?: string | null;
  chrom_pos?: string | null;
  build?: string | null;
  clinvar_id?: string | null;
  source_label?: string | null;
}

export interface PRSInput {
  domain: string;
  percentile: number;
  z_score?: number | null;
  p_base_10y_override_pct?: number | null;
  has_6q25_protective?: boolean;
  assay_override?: AssayInput | null;
}

export interface CubeQueryRequest {
  case_id?: string | null;
  assay: AssayInput;
  patient: PatientContextInput;
  exposures: ExposureInput;
  variants: GenomicVariantInput[];
  prs_inputs: PRSInput[];
  audience: AudienceLens;
  vault_unlock_context?: boolean;
}

export interface CredibilityVerdict {
  tier: 1 | 2 | 3 | 4 | 5;
  score_0_100: number;
  qualitative_band: string;
  label: string;
  epistemic_state: EpistemicState;
  prov_subtype: ProvSubtype;
  ppv_statement: string;
  npv_statement: string;
  declared_limits: string[];
  subcodes: string[];
}

export interface NextExamRecommendation {
  modality: NextExamModality;
  title: string;
  urgency: "STAT_24_72H" | "SHORT_TERM_1_4W" | "ROUTINE" | "NONE";
  cost_usd: string;
  tat: string;
  rationale: string;
  what_not_to_order: string[];
}

export interface MeaningBlock {
  what_it_means_yes: string;
  what_it_does_not_mean_no: string;
  relevance_now_vs_future: string;
  absolute_risk_pct?: number | null;
  uncertainty_ci_90_pct?: number[] | null;
  natural_frequency_per_100?: string | null;
  baseline_risk_pct?: number | null;
  with_action_risk_pct?: number | null;
  evidence_citations: string[];
}

export interface DailyModifiableActionsBlock {
  layer: string;
  rrr_pct?: number | null;
  nnt_text?: string | null;
  routine_actions: string[];
  non_substitution_guardrail: string;
  red_flags: string[];
  anti_hype_validated: boolean;
}

export interface ClinicianHandoverBlock {
  gp_zone:
    | "ZONE_1_ACT_TODAY_STAT"
    | "ZONE_2_CONFIRMATORY_ORDER"
    | "ZONE_3_RISK_CALENDAR_CASCADE"
    | "ZONE_4_NO_ACTION_NOISE_SCRIPT";
  one_line_clinical_action: string;
  alternatives: string[];
  cascade_family_letter_indicated: boolean;
  gp_15sec_noise_script?: string | null;
  passport_badge?: string | null;
  vaulted_conditional: boolean;
}

export interface CubeActionCell {
  cell_id: string;
  gene_or_domain: string;
  branch: string;
  alert_tier: AlertTier;
  coordinates: {
    d1_assay_credibility: string;
    d2_patient_context: string;
    d3_domain_finding: string;
    d4_exposure_trigger: string;
    d5_horizon_urgency: string;
    d6_audience: AudienceLens;
  };
  credibility_verdict: CredibilityVerdict;
  next_exam_recommendation: NextExamRecommendation;
  meaning_block: MeaningBlock;
  daily_modifiable_actions: DailyModifiableActionsBlock;
  clinician_handover_block: ClinicianHandoverBlock;
  provenance_detail: Record<string, unknown>;
}

export interface ConsolidatedCliaOrder {
  recommended: boolean;
  urgency: "STAT_24_72H" | "SHORT_TERM_1_4W" | "ROUTINE" | "NONE";
  modalities: NextExamModality[];
  targets: string[];
  empirical_safe_bridge: string[];
  what_not_to_order: string[];
  rationale: string;
}

export interface PhenoconversionRow {
  enzyme: string;
  phi_ddi: number;
  phi_hepatic: number;
  phi_renal: number;
  phi_inflam: number;
  phi_total: number;
  ddi_sources: string[];
  hepatic_class: ChildPughClass;
  crp_elevated: boolean;
  egfr?: number | null;
}

export interface CubeSliceResponse {
  engine_version: string;
  kb_version: string;
  kb_bundle_sha256: string;
  phi_storage_policy: string;
  no_samd_disclaimer: string;
  dominant_ancestry: string;
  ancestry_weights_normalized: Record<string, number>;
  prs_engine_selected: string;
  overall_utility_grade: ClinicalUtilityGrade;
  top_alert_tier: AlertTier;
  cells: CubeActionCell[];
  active_hard_stops: string[];
  consolidated_clia_order: ConsolidatedCliaOrder;
  blind_spots_summary: string[];
  suppressed_noise_summary: string[];
  orthogonal_overrides: string[];
  phenoconversion_matrix: PhenoconversionRow[];
  vus_reclassification_items: Array<{
    gene: string;
    hgvs_c?: string | null;
    clinvar_id?: string | null;
    source_label?: string | null;
    recheck_months: number;
    rule: string;
  }>;
  rendered_view: Record<string, unknown>;
}

export interface TriageDecisionRequest {
  acquisition_mode: AcquisitionMode;
  has_preexisting_dtc_file?: boolean;
  age: number;
  ancestry_weights: Record<string, number>;
  urgent_rx_or_surgery_lt14d?: boolean;
  active_oncology?: boolean;
  multimorbid_elderly?: boolean;
  wants_comprehensive_prevention?: boolean;
  suspected_monogenic_or_premature_fh?: boolean;
  budget_constrained_eur?: boolean;
}

export interface TriageDecisionResponse {
  recommended_strategy: string;
  allow_dtc_ingestion: boolean;
  prohibit_de_novo_dtc: boolean;
  recommended_modalities: NextExamModality[];
  empirical_bridge_advice: string;
  rationale: string;
  what_not_to_order: string[];
}

export interface PassportExportRequest {
  cube_query: CubeQueryRequest;
  include_fhir_bundle?: boolean;
  unlock_vault_with_clinician_pin?: boolean;
  patient_pseudonym?: string;
}

export interface CompactQrPayload {
  v: string;
  kb: string;
  id: string;
  anc: string;
  emg: string[];
  pgx: Array<{
    g: string;
    st: string;
    t: number;
    pv: string;
    b: string;
    act: string;
  }>;
  bld: string[];
  vlt: string[];
  ovr: string[];
}

export interface PassportExportResponse {
  engine_version: string;
  kb_version: string;
  qr_payload_encoded: string;
  qr_payload_bytes: number;
  qr_within_1800_byte_limit: boolean;
  emergency_banners: string[];
  vaulted_findings_locked: string[];
  compact_payload_preview: CompactQrPayload;
  fhir_r4_ips_lac_bundle?: Record<string, unknown> | null;
}

export interface KbManifestStatus {
  kb_version: string;
  engine_compatibility: string;
  phi_policy: string;
  bundle_sha256: string;
  table_count: number;
  verified: boolean;
  mismatches: string[];
  tables: Record<string, { sha256: string; bytes: number; schema_version: string; table_name: string }>;
}

// ------------------------- Local Ingestion & Multi-Source Reconciliation -------------------------

export interface LocusObservation {
  canonicalKey: string;
  gene: string;
  siteLabel: string;
  rsid?: string;
  hgvs_c?: string;
  hgvs_p?: string;
  chrom?: string;
  pos?: number;
  build?: GenomeBuild;
  diplotype?: string;
  genotype?: string;
  isNegativeReport: boolean;
  clinicalClassification: ClinicalClassification;
  assayScope: AssayScope;
  probedDirectly?: boolean;
  dp?: number | null;
  gq?: number | null;
  vaf?: number | null;
  mq?: number | null;
  imputationR2?: number | null;
  formatPsPhased?: boolean | null;
  phaseMethod?: "PS" | "GATK_PID_PGT" | "STATISTICAL_PIPE" | "UNPHASED";
  phaseBlockId?: string | null;
  filterPass?: boolean | null;
  homoplasmicAlt?: boolean | null;
  cisRescueVariant?: string | null;
  rs887829TtCue?: boolean;
  qcFlags: string[];
  strandStatus?: "OK" | "COMPLEMENTED" | "STRAND_AMBIGUOUS_BLOCKED" | "STRAND_FLIP_SUSPECTED_RARE_HOM";
}

export interface InferredAncestryResult {
  weights: Record<string, number>;
  dominant: string;
  markersUsed: number;
  markersTotal: number;
  confidence: "ALTA" | "MEDIA" | "BAJA" | "INSUFICIENTE";
  methodLabel: string;
  plainSummary: string;
}

export interface InferredSexResult {
  inferredSex: "F" | "M" | "INDETERMINATE";
  chromosomalLabel: "46,XX (Femenino)" | "46,XY (Masculino)" | "Indeterminado";
  xCalled: number;
  xHetCount: number;
  xHetRate: number;
  yCalled: number;
  confidence: "ALTA" | "MEDIA" | "INSUFICIENTE";
  plainSummary: string;
}

export interface EvidenceSource {
  sourceId: string;
  label: string;
  assay: AssayInput;
  detectedBuild: GenomeBuild;
  buildBlockedReason?: string | null;
  mtGenomeKind?: "rCRS_16569" | "LEGACY_YORUBAN_16571_BLOCKED" | "UNKNOWN_UNVERIFIED";
  observations: LocusObservation[];
  warnings: string[];
  rawLinesScanned?: number;
  inferredAncestry?: InferredAncestryResult | null;
  inferredSex?: InferredSexResult | null;
}

export interface ReconciliationConflict {
  canonicalKey: string;
  gene: string;
  kind: "REFUTED_DTC_FP" | "COMPOUND_MERGED" | "CLINICAL_CONFLICT_REVIEW_REQUIRED";
  detail: string;
}

export interface ReconciledEvidenceBundle {
  primaryAssay: AssayInput;
  variants: GenomicVariantInput[];
  conflicts: ReconciliationConflict[];
  warnings: string[];
  totalRawLinesScanned?: number;
  sourceCount?: number;
  sourceLabels?: string[];
  inferredAncestry?: InferredAncestryResult | null;
  inferredSex?: InferredSexResult | null;
}
