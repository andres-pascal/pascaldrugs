export type AgeBand = "0-17" | "18-39" | "40-64" | "65-79" | "80+";
export type PediatricSubBand = "0-2" | "3-5" | "6-11" | "12-17";
export type SexOption = "unspecified" | "female" | "male";
export type PregnancyTrimester = "unspecified" | "t1" | "t2" | "t3";
export type VigilanceLevel = "priority" | "moderate" | "standard" | "incomplete";
export type SeverityLevel = "major" | "moderate" | "minor";
export type PhenotypeCode = "PM" | "IM" | "NM" | "RM" | "UM" | "POS" | "NEG" | "HIGH";
export type RenalStatus = "normal" | "moderate_ckd" | "severe_ckd" | "unspecified";
export type HepaticStatus = "normal" | "impaired" | "unspecified";
export type CareSetting =
  | "outpatient"
  | "outpatient_complex"
  | "emergency_ed"
  | "hospital_ward"
  | "icu";
export type CareGoal = "standard" | "comfort_palliative_let";
export type RenalContext =
  | "none"
  | "aki_unstable"
  | "hemodialysis"
  | "peritoneal_dialysis"
  | "crrt"
  | "arc_hyperfiltration";
export type HepaticChildPugh = "none" | "child_a" | "child_b" | "child_c" | "acute_cholestatic";
export type MetabolicFlag =
  | "hypokalemia"
  | "hyperkalemia"
  | "hyponatremia"
  | "hypomagnesemia"
  | "hyperglycemia_dka"
  | "hypoglycemia_risk"
  | "metabolic_acidosis"
  | "baseline_qtc_prolonged"
  | "obesity_severe";
export type NutritionalFlag =
  | "hypoalbuminemia_malnutrition"
  | "enteral_tube_sng_peg"
  | "parenteral_nutrition_tpn"
  | "npo_fasting"
  | "refeeding_risk"
  | "dysphagia";
export type HospitalAxisId = "renal" | "hepatic" | "metabolic_electrolyte" | "nutritional_route";
export type HospitalAxisStatus = "critical" | "caution" | "monitor" | "clear" | "not_triggered";
export type HospitalFindingSeverity = "critical" | "major" | "moderate" | "info";
export type RouteTubeCompatibility =
  | "not_applicable"
  | "compatible_with_precaution"
  | "hold_feed_or_separate"
  | "do_not_crush_seek_alt"
  | "avoid_enteral_needs_iv_bridge"
  | "y_site_or_tpn_incompatibility";

export interface HospitalSafetyFinding {
  finding_id: string;
  axis: HospitalAxisId;
  severity: HospitalFindingSeverity;
  trigger_flags: string[];
  drug_inn_en?: string | null;
  drug_inn_es?: string | null;
  involved_drugs_es: string[];
  involved_drugs_en?: string[];
  mechanism_code: string;
  route_tube_status?: RouteTubeCompatibility;
  title_es: string;
  clinical_detail_es: string;
  patient_summary_es: string;
  action_cue_es: string;
  monitoring_cues_es: string[];
  linked_lab_exam_ids: string[];
  source_citation: string;
  official_reference_url?: string | null;
  structured_options?: TherapeuticOption[];
  attenuated_by_care_goal?: boolean;
}

export interface HospitalAxisSummaryCard {
  axis: HospitalAxisId;
  axis_label_es: string;
  status: HospitalAxisStatus;
  active_triggers: string[];
  active_trigger_labels_es: string[];
  critical_count: number;
  major_count: number;
  moderate_count: number;
  headline_es: string;
  key_monitoring_es: string[];
  affected_drugs_es: string[];
}

export interface HospitalSafetyAssessment {
  care_setting: CareSetting;
  care_goal?: CareGoal;
  care_goal_banner_es?: string | null;
  attenuated_findings_count?: number;
  overall_status: HospitalAxisStatus;
  total_findings: number;
  critical_count: number;
  major_count: number;
  moderate_count: number;
  summary_headline_clinical_es: string;
  summary_headline_patient_es: string;
  axis_cards: HospitalAxisSummaryCard[];
  findings: HospitalSafetyFinding[];
  priority_monitoring_cues_es: string[];
  npo_or_route_bridge_drugs_es: string[];
  do_not_crush_drugs_es: string[];
  current_alert_ids?: string[];
  current_alert_severities?: Record<string, string>;
  no_samd_notice_es: string;
  last_reviewed_iso: string;
}
export type TreatmentDuration = "short_course" | "chronic";
export type ExposureTag =
  | "alcohol"
  | "grapefruit"
  | "st_johns_wort"
  | "dairy_supplements"
  | "sedative_herbs"
  | "bleeding_supplements"
  | "potassium_salt"
  | "cbd"
  | "smoking"
  | "energy_drinks_caffeine"
  | "vaping_nicotine";

export type ViewMode = "patient" | "caregiver" | "professional";

export type TreatmentStage =
  | "to_start"
  | "starting_weeks"
  | "chronic_months"
  | "prn_otc"
  | "paused_md";

export type TherapeuticGoal =
  | "cure"
  | "control_symptoms"
  | "prevent_silent"
  | "protect_other_drug"
  | "replace_regulate";

export type HorizonClass =
  | "short_course_fixed"
  | "review_after_weeks"
  | "chronic_maintenance"
  | "prn_minimal";

export type OrderPurpose = "safety" | "efficacy";
export type PrmCategory = "need" | "effectiveness" | "safety";
export type AllergyTag =
  | "penicillin_betalactam"
  | "sulfonamide"
  | "nsaid_aspirin"
  | "macrolides"
  | "fluoroquinolones"
  | "opioids"
  | "ace_inhibitors"
  | "statins"
  | "iodine_contrast"
  | "latex";
export type ExcipientTag = "lactose" | "gluten" | "sulfites";
export type PrescriptionSource = "prescribed_md" | "pharmacy_suggested" | "self_or_other";
export type CompanionMood = "calm" | "attentive" | "guardian";
export type ProductCategory = "medication" | "supplement";
export type SupplementSubtype = "vitamin" | "mineral" | "herbal" | "nutraceutical";

export interface OrganBracketRow {
  bracket_label: string;
  status: "standard" | "adjust_caution" | "avoid_contraindicated" | "specialist_dialysis";
  guidance_text: string;
}

export interface PregnancyTrimesterGuide {
  overall_status: "compatible_preferred" | "caution_benefit_risk" | "avoid_contraindicated" | "limited_data";
  overall_label: string;
  trimester_1: string;
  trimester_2: string;
  trimester_3: string;
  clinical_summary: string;
}

export interface LactationGuide {
  status: "compatible" | "caution" | "avoid" | "limited_data";
  status_label: string;
  summary: string;
  practical_tip: string;
}

export interface QuickMonographResponse {
  lang: "es" | "en" | "pt";
  inn_en: string;
  display_name: string;
  atc_code?: string | null;
  rxcui?: string | null;
  product_category: ProductCategory;
  supplement_subtype?: SupplementSubtype | null;
  dual_regulatory_status?: boolean;
  regulatory_status_note_es?: string | null;
  rx_brand_examples?: string[];
  supplement_examples?: string[];
  category_label: string;
  supplement_disclaimer?: string | null;
  therapeutic_class: string;
  patient_role: string;
  practical_tips: string[];
  red_flag_symptoms: string[];
  common_effects: string[];
  renal_brackets: OrganBracketRow[];
  renal_note: string;
  hepatic_brackets: OrganBracketRow[];
  hepatic_note: string;
  pregnancy: PregnancyTrimesterGuide;
  lactation: LactationGuide;
  guideline_matches?: DrugGuidelineMatchItem[];
  official_links: Array<{ label: string; url: string }>;
  last_reviewed_iso: string;
}

export interface SupplementCatalogItem {
  inn_en: string;
  display_name: string;
  supplement_subtype: SupplementSubtype;
  category_label: string;
  therapeutic_class: string;
  practical_tip: string;
}

export interface SupplementsCatalogResponse {
  lang: "es" | "en" | "pt";
  total: number;
  disclaimer: string;
  items: SupplementCatalogItem[];
}

export interface CimaBarcodeResult {
  found: boolean;
  cn: string | null;
  nregistro?: string | null;
  product_name?: string;
  active_ingredients_es?: string[];
  dose_text?: string | null;
  prospecto_url?: string | null;
  ficha_tecnica_url?: string | null;
  has_supply_shortage?: boolean;
  detail_es?: string;
}

export interface BoxTextMatchItem {
  display_name: string;
  inn_en: string;
  product_category?: ProductCategory;
  supplement_subtype?: SupplementSubtype | null;
  is_combo: boolean;
  ingredients_display: string[];
  matched_text_token: string;
  detected_dose_text?: string | null;
  detected_frequency_text?: string | null;
  therapeutic_class: string;
  confidence: "high" | "medium";
}

export interface BoxTextMatchResponse {
  lang?: "es" | "en" | "pt";
  document_kind_detected?: "box" | "prescription" | "receipt";
  detected_dose_text?: string | null;
  matches: BoxTextMatchItem[];
  note_es: string;
}

export interface SymptomJournalEntry {
  id: string;
  dateIso: string;
  note: string;
  tag: string;
}

export type DiscontinuationClass =
  | "never_stop_abruptly"
  | "complete_full_course"
  | "md_guided_pause_possible"
  | "symptom_driven_prn";

export type ActionabilityTier =
  | "avoid_modify"
  | "adjust_monitor"
  | "pgx_population_context"
  | "reference_only";

export type ResolutionOwner = "prescriber" | "pharmacist" | "shared";
export type InteractionContext = "new_vs_chronic" | "new_vs_new" | "chronic_vs_chronic" | "unspecified";
export type SymptomTriageTier = "urgent_er" | "call_clinic_48h" | "expected_home";
export type ScheduleSlotId =
  | "hold_confirm"
  | "fasting_early"
  | "before_breakfast"
  | "with_breakfast"
  | "midday"
  | "with_dinner"
  | "bedtime"
  | "weekly_fixed"
  | "single_dose"
  | "prn_as_needed";

export type PgxSourceContext =
  | "lab_report"
  | "lab_report_uploaded"
  | "lab_report_manual"
  | "clinician_entered"
  | "clinician_record"
  | "patient_recalled"
  | "patient_verbal"
  | "pending_test"
  | "dtc_raw_array"
  | "vcf_wes_local"
  | "vcf_wgs_local"
  | "vcf_gvcf_local"
  | "unknown";

export type PgxAssayModality =
  | "validated_pgx_report"
  | "dtc_genotyping_array"
  | "clinical_wes_vcf"
  | "clinical_wgs_vcf"
  | "clinical_gvcf"
  | "verbal_or_unknown";

export type PgxEvidenceStatus =
  | "clinical_confirmed"
  | "exploratory_raw_unconfirmed";

export type PgxCoverageCompleteness =
  | "complete_panel"
  | "partial_markers_only"
  | "unverified_reference_sites";

export type PgxRecommendedActionCode =
  | "avoid_drug"
  | "use_alternative"
  | "reduce_dose"
  | "increase_dose"
  | "standard_dose_monitor"
  | "confirmed_standard_compatible"
  | "exploratory_confirm_in_clinical_lab"
  | "pre_rx_test_recommended"
  | "population_context_only";

export type PgxConstancyAction =
  | "switch"
  | "dose_adjust"
  | "avoid"
  | "keep_confirmed"
  | "order_test"
  | "confirm_exploratory_lab";

export type PgxCertaintyBand =
  | "high_clinical_validated"
  | "moderate_technical_unconfirmed"
  | "low_exploratory_marker"
  | "not_evaluable_for_gene"
  | "population_baseline_only";

export type PgxTestingGuidanceCode =
  | "current_data_sufficient"
  | "targeted_clinical_test_preferred"
  | "multigene_pgx_panel_option"
  | "wgs_only_if_broader_indication";

export type GlobalConfidenceBand =
  | "high_complete"
  | "moderate_context_gaps"
  | "limited_unconfirmed_inputs"
  | "incomplete_blocking";

export type GlobalPgxProfileStatus =
  | "clinical_confirmed_present"
  | "exploratory_raw_present"
  | "mixed_confirmed_and_raw"
  | "verbal_unverified_present"
  | "population_only";

export interface PgxPatientThreeQuestions {
  traffic_tone: "green" | "amber" | "slate";
  q1_certainty_today_es: string;
  q2_enough_or_confirm_es: string;
  q3_targeted_vs_wgs_es: string;
}

export interface PgxConfidenceProfile {
  certainty_band: PgxCertaintyBand;
  source_origin_kind: PgxAssayModality | "population_reference";
  testing_guidance_code: PgxTestingGuidanceCode;
  certainty_label_pro_es: string;
  certainty_label_lay_es: string;
  certainty_modifiers_es: string[];
  is_current_data_adequate: boolean;
  adequacy_summary_pro_es: string;
  targeted_test_name_es: string;
  targeted_test_rationale_es: string;
  typical_tat_es: string;
  multigene_panel_note_es?: string | null;
  wgs_comparison_verdict_es: string;
  patient_three_questions: PgxPatientThreeQuestions;
}

export interface MissingContextCue {
  cue_id: string;
  field_hint:
    | "weight_kg"
    | "renal_status"
    | "hepatic_status"
    | "treatment_stage"
    | "dose_text"
    | "pgx_confirmation"
    | "unresolved_drugs"
    | "epistemic_coverage";
  impact_level: "priority" | "moderate" | "info";
  label_pro_es: string;
  label_lay_es: string;
  why_it_matters_es: string;
}

export type ConfirmedFormulationCode = "mycophenolate_ec_mps";
export type EpistemicLayerCode = "E1_DIRECT" | "E2_MECHANISTIC" | "E3_EXPLORATORY";

export type EvidencePyramidLevel =
  | "nivel_1_mbe_direct"
  | "nivel_2_protocol_pgx"
  | "nivel_3_mechanistic_bridge"
  | "nivel_4_exploratory_anchor";

export type PrimaryRiskBenefitAxis =
  | "D1_acute_critical"
  | "D2_organ_convergence"
  | "D3_therapeutic_coverage"
  | "D4_chronic_tolerability"
  | "monitoring_only";

export type ClinicalLensId =
  | "bap_mbe_balanced"
  | "acute_organ_safety"
  | "minimal_mechanistic_friction"
  | "pk_stability_washout"
  | "low_ram_tolerability";

export type DecisionGeometryKind =
  | "robust_consensus"
  | "explicit_tradeoff"
  | "constrained_viability";

export type MinimaxRegretBand =
  | "consensus_leader"
  | "minimax_compromise"
  | "lens_specialist"
  | "standard_viable"
  | "dominated";

export interface ClinicalLensDescriptor {
  lens_id: ClinicalLensId;
  label_es: string;
  short_label_es: string;
  clinical_focus_es: string;
}

export interface AdrClusterBandItem {
  cluster_id: string;
  label_es: string;
  band: "bajo" | "moderado" | "elevado";
  contributing_drugs_es: string[];
}

export interface AdrTolerabilityClusterProfile {
  clusters: AdrClusterBandItem[];
  elevated_cluster_count: number;
  moderate_cluster_count: number;
  overall_tolerability_band_es: string;
  regulatory_flags_es: string[];
}

export interface TransitionPkProtocol {
  headline_es: string;
  washout_window_es?: string | null;
  washout_driver_label_es?: string | null;
  steady_state_recheck_es?: string | null;
  accumulation_caution_es?: string | null;
  agility_note_es?: string | null;
  source_citation_es?: string;
}

export interface ClinicalRiskProfileDelta {
  primary_benefit_axis: PrimaryRiskBenefitAxis;
  headline_es: string;
  d1_acute_before: number;
  d1_acute_after: number;
  d1_summary_es: string;
  d2_organ_status: "relieved" | "neutral" | "tradeoff_caution" | "worsened_vulnerable";
  d2_summary_es: string;
  d3_coverage_status: "preserved_or_restored" | "needs_protocol_adjustment" | "underexposure_or_gap";
  d3_summary_es: string;
  d4_chronic_status: "reduced" | "neutral" | "increased";
  d4_summary_es: string;
}
export type RescueKindCode =
  | "deprescribe"
  | "formulation_switch"
  | "add_enabler"
  | "guideline_escalation"
  | "monitoring_protocol";
export type DeadEndReasonCode =
  | "D1_SAME_CLASS_EXHAUSTED"
  | "D2_PATIENT_STATE_CONTRA"
  | "D3_PROTECTED_ANCHOR"
  | "D4_LOCAL_SCARCITY";

export interface DataConfidenceAssessment {
  overall_band: GlobalConfidenceBand;
  headline_pro_es: string;
  headline_lay_es: string;
  cube_curated_count: number;
  cube_partial_live_count: number;
  cube_unresolved_count: number;
  evidence_e1_count?: number;
  evidence_e2_mechanistic_count?: number;
  evidence_e3_exploratory_count?: number;
  exploratory_extrapolation_active?: boolean;
  posology_tier1_count: number;
  posology_class_ref_count: number;
  pgx_profile_status: GlobalPgxProfileStatus;
  pgx_status_summary_pro_es: string;
  pgx_status_summary_lay_es: string;
  missing_context_cues: MissingContextCue[];
  global_testing_strategy_es?: string | null;
  official_sources_summary_es: string;
  knowledge_last_reviewed_iso: string;
  no_samd_certainty_note_es: string;
}

export interface KnownGenotypeInput {
  gene: string;
  phenotype: PhenotypeCode;
  diplotype?: string | null;
  activity_score?: number | null;
  source_context?: PgxSourceContext | null;
  assay_modality?: PgxAssayModality | null;
  evidence_status?: PgxEvidenceStatus | null;
  coverage_completeness?: PgxCoverageCompleteness | null;
  phasing_ambiguous?: boolean;
  observed_markers_summary?: string | null;
  qc_borderline_depth_or_gq?: boolean;
  unfiltered_vcf?: boolean;
  skewed_vaf?: boolean;
  used_proxy_tag?: boolean;
  rare_or_indel_dtc?: boolean;
}

export type ClinicalConditionCode =
  // 20 P0 Core Clinical Conditions (Ola 1 · v2.34.0)
  | "mechanical_heart_valve"
  | "af_nonvalvular"
  | "af_recent_pci"
  | "hfref_four_pillars"
  | "hta_resistant_ckd"
  | "cirrhosis_ascites"
  | "portal_htn_variceal_prophylaxis"
  | "esophagitis_la_cd_barrett_ugib"
  | "gerd_mild_functional"
  | "septic_shock_esbl"
  | "hiv_art_chronic"
  | "hbv_chronic_coinfection"
  | "covid19_high_risk_outpatient"
  | "solid_organ_transplant_cni"
  | "solid_organ_transplant_mmf"
  | "oncology_fluoropyrimidine"
  | "bipolar_lithium"
  | "autoimmune_dmard_mtx"
  | "obstetric_vte_pregnancy"
  | "dka_euglycemic_sglt2i"
  // 20 P1 Declarative JSON Pack Clinical Conditions (Ola 4 · v2.36.0 — 40 total!)
  | "acs_recent_dapt_lt12m"
  | "vte_active_acute_lt3m"
  | "vte_cancer_associated"
  | "chronic_kidney_disease_g4_g5"
  | "epilepsy_status_or_refractory"
  | "parkinson_motor_fluctuations"
  | "myasthenia_gravis"
  | "long_qt_congenital_or_tdp"
  | "asthma_persistent_controller"
  | "copd_exacerbation_or_severe"
  | "h_pylori_active_eradication"
  | "tuberculosis_active_rize"
  | "fungal_invasive_mold_azole"
  | "mrsa_bacteremia_endocarditis"
  | "c_difficile_colitis"
  | "gout_chronic_tophaceous_ckd"
  | "thyroid_hypo_replacement"
  | "psychosis_clozapine_anchor"
  | "severe_osteoporosis_antiresorptive"
  | "breast_cancer_tamoxifen_cyp2d6";

export type ConditionTimePhase = "acute_le_30d" | "subacute_1_12m" | "chronic_gt_12m" | "unspecified";
export type ConditionContextSource = "clinician_selected" | "pascal_clinico" | "patient_selected";

export interface DeclaredConditionContext {
  condition_id: ClinicalConditionCode;
  source?: ConditionContextSource;
  time_phase?: ConditionTimePhase;
}

export interface MedicationCaseItem {
  name: string;
  status: "chronic" | "new_rx" | "otc_supplement";
  treatment_stage?: TreatmentStage;
  prescription_source?: PrescriptionSource;
  purpose_code?: string | null;
  purpose_free_es?: string | null;
  condition_id?: ClinicalConditionCode | null;
  dose_text?: string | null;
  prescriber_tag?: string | null;
  confirmed_formulation?: ConfirmedFormulationCode | null;
}

export interface ObservedSymptomInput {
  code: string;
  onset: "new_after_med" | "ongoing" | "unclear";
  onset_days?: number | null;
}

export interface CareContextInput {
  observed_symptoms: ObservedSymptomInput[];
  adherence_barriers: string[];
  dinner_style: "latam" | "spain";
  passive_symptom_text?: string | null;
  passive_symptom_timing?: "new_after_med" | "ongoing" | "unclear";
}

export interface PatientProfileInput {
  age_band: AgeBand;
  pediatric_sub_band?: PediatricSubBand | null;
  weight_kg?: number | null;
  country_iso2: string;
  biogeographical_group?: string | null;
  sex: SexOption;
  pregnant: boolean;
  pregnancy_trimester?: PregnancyTrimester;
  lactating: boolean;
  pregnant_or_lactating?: boolean;
  renal_status: RenalStatus;
  hepatic_status: HepaticStatus;
  care_setting?: CareSetting;
  care_goal?: CareGoal;
  renal_context?: RenalContext;
  hepatic_child_pugh?: HepaticChildPugh;
  metabolic_flags?: MetabolicFlag[];
  nutritional_flags?: NutritionalFlag[];
  treatment_duration: TreatmentDuration;
  exposures: ExposureTag[];
  allergies?: AllergyTag[];
  excipient_intolerances?: ExcipientTag[];
  is_frail_older_adult?: boolean;
  known_genotypes: KnownGenotypeInput[];
}

export interface PreviousRoundContextInput {
  previous_round_label?: string | null;
  previous_alert_ids: string[];
  previous_alert_severities?: Record<string, string>;
  previous_risk_score?: number | null;
  held_home_medications?: string[];
  was_aki_or_npo_previously?: boolean;
}

export interface HeldPillarRestartItem {
  medication_input: string;
  inn_en?: string | null;
  display_es: string;
  pillar_group_es: string;
  restart_readiness: "ready_for_clinician_review" | "defer_acute_barrier_active";
  blocking_barriers_es: string[];
  review_guidance_es: string;
  prerequisite_checks_es: string[];
  source_citation_es: string;
}

export interface LongitudinalRoundDelta {
  previous_round_label: string;
  total_current_alerts: number;
  new_alert_ids: string[];
  escalated_alert_ids: string[];
  persistent_alert_ids: string[];
  resolved_alert_ids: string[];
  current_alert_ids?: string[];
  current_alert_severities?: Record<string, string>;
  new_alert_titles_es: string[];
  escalated_alert_titles_es: string[];
  fatigue_reduction_pct: number;
  headline_es: string;
  held_pillar_restart_checklist: HeldPillarRestartItem[];
  privacy_notice_es: string;
}

export interface AnalyzeRequest {
  medications: string[];
  chronic_medications?: string[];
  medication_entries?: MedicationCaseItem[];
  care_context?: CareContextInput;
  profile: PatientProfileInput;
  declared_conditions?: DeclaredConditionContext[];
  confirmed_protocol_ids?: string[];
  previous_round_context?: PreviousRoundContextInput | null;
  lang?: "es" | "en" | "pt";
  use_live_apis?: boolean;
}

export interface NormalizedDrug {
  input_query: string;
  inn_en: string;
  inn_es: string;
  rxcui: string | null;
  atc_code: string | null;
  product_category?: ProductCategory;
  supplement_subtype?: SupplementSubtype | null;
  dual_regulatory_status?: boolean;
  regulatory_status_note_es?: string | null;
  therapeutic_class_es: string;
  patient_role_es: string;
  matched_brand_or_synonym: string | null;
  source_combo_brand: string | null;
  parsed_dose_mg: number | null;
  raw_dose_text: string | null;
  purpose_code: string | null;
  purpose_user_declared?: boolean;
  condition_id?: ClinicalConditionCode | null;
  purpose_plain_es: string | null;
  purpose_clinical_es: string | null;
  prescriber_tag: string | null;
  prescription_source?: PrescriptionSource;
  default_indications: string[];
  discontinuation_class: DiscontinuationClass;
  discontinuation_label_es: string;
  discontinuation_note_es: string;
  expected_harmless_es: string[];
  is_chronic: boolean;
  treatment_stage?: TreatmentStage;
  is_paused_by_md?: boolean;
  therapeutic_goal?: TherapeuticGoal;
  therapeutic_goal_label_es?: string;
  onset_short_es?: string;
  how_to_know_works_es?: string;
  horizon_class?: HorizonClass;
  reassessment_note_es?: string | null;
  washout_note_es?: string | null;
  narrow_therapeutic_index_note_es?: string | null;
  clinical_domain_id?: string | null;
  clinical_domain_label_es?: string | null;
  clinical_domain_short_es?: string | null;
  clinical_domain_color?: string | null;
  is_multi_indication?: boolean;
  multi_indication_hint_es?: string | null;
  confirmed_formulation?: ConfirmedFormulationCode | null;
  confirmed_formulation_label_es?: string | null;
  resolution_source: "local_catalog" | "rxnorm_live" | "hybrid" | "unresolved";
  resolved: boolean;
}

export interface DuplicateResolutionCandidate {
  inn_en: string;
  inn_es: string;
  input_query?: string;
  is_chronic?: boolean;
  profile_fit_status: "preferred" | "acceptable" | "caution" | "avoid";
  preference_badge_es: string;
  fit_score: number;
  active_ddi_count: number;
  major_ddi_count: number;
  ddi_summary_es: string;
  guideline_alignment_es: string;
  guideline_grade_es?: string | null;
  guideline_id?: string | null;
  official_source_url?: string | null;
  local_availability_es: string;
  public_formulary_friendly: boolean;
  mechanism_note_es: string;
  renal_hepatic_note_es: string;
  pgx_note_es?: string | null;
  pros_es: string[];
  cons_es: string[];
}

export interface DuplicateIngredientAlert {
  inn_en: string;
  inn_es: string;
  source_inputs: string[];
  severity: SeverityLevel;
  duplication_kind?: "exact_ingredient" | "same_class";
  class_id?: string | null;
  class_label_es?: string | null;
  involved_inns_en?: string[];
  involved_inns_es?: string[];
  title_es: string;
  patient_summary_es: string;
  caregiver_action_es: string;
  clinical_detail_es: string;
  resolution_summary_es?: string;
  head_to_head_candidates?: DuplicateResolutionCandidate[];
}

export interface TherapeuticOption {
  option_id: string;
  action_type: "pause_temporary" | "switch_drug" | "dose_adjust" | "schedule_space" | "monitor_keep";
  target_drug_es: string;
  label_es: string;
  rationale_es: string;
  public_formulary_friendly: boolean;
  monitoring_labs: string[];
  replacement_drug_inn_en?: string | null;
  replacement_drug_es?: string | null;
  applicable_phenotypes?: PhenotypeCode[];
  evidence_grade_label_es?: string | null;
  suggested_timing_note_es?: string | null;
}

export interface MonitoringOrder {
  test_name_es: string;
  timing_es: string;
  rationale_es: string;
  linked_drugs_es: string[];
  order_purpose?: OrderPurpose;
}

export interface TherapeuticGoalGroup {
  goal_key: string;
  therapeutic_goal: TherapeuticGoal;
  goal_title_patient_es: string;
  goal_title_clinical_es: string;
  is_short_course?: boolean;
  drugs_es: string[];
  teamwork_summary_es: string | null;
  time_to_effect_es: string;
  how_to_know_it_works_es: string;
  expected_duration_review_es: string | null;
}

export interface SynergyExplanation {
  synergy_id: string;
  title_es: string;
  drugs_es: string[];
  patient_explanation_es: string;
  clinical_rationale_es: string;
}

export interface RegimenOptimizationPrompt {
  prompt_id: string;
  prompt_type:
    | "prescribing_cascade"
    | "protective_gap_start"
    | "incomplete_regimen"
    | "legacy_review";
  prm_category: PrmCategory;
  title_es: string;
  drugs_es: string[];
  patient_explanation_es: string;
  when_intentional_es: string;
  shared_decision_question_es: string;
  clinical_rationale_es: string;
  tapering_guide_steps_es?: string[];
  evidence_url?: string | null;
}

export interface TimelineMilestone {
  window_label_es: string;
  summary_es: string;
}

export interface RegimenCoherenceSummary {
  regime_headline_es: string;
  goal_groups: TherapeuticGoalGroup[];
  synergy_explanations: SynergyExplanation[];
  optimization_prompts: RegimenOptimizationPrompt[];
  sick_day_rules_es: string[];
  timeline_milestones: TimelineMilestone[];
}

export interface EnzymeRoleItem {
  enzyme: string;
  role: "substrate" | "inhibitor" | "inducer";
  role_es: string;
  strength: string;
  strength_es: string;
  is_prodrug_activation: boolean;
  note_es: string | null;
  source: string;
}

export interface PhenotypeFrequency {
  phenotype: PhenotypeCode;
  label_es: string;
  patient_label_es: string;
  frequency_pct: number;
  clinical_risk_type: "efficacy_loss" | "increased_exposure" | "normal" | "variable";
}

export interface CrossPopulationComparison {
  biogeographical_group: string;
  label_es: string;
  phenotypes: PhenotypeFrequency[];
}

export interface PgxFinding {
  finding_id: string;
  drug_inn_es: string;
  drug_inn_en: string;
  gene: string;
  cpic_level: string;
  actionability_tier: ActionabilityTier;
  clinical_severity: "fatal_toxicity" | "high_impact" | "moderate";
  guideline_name: string;
  guideline_url: string | null;
  reference_population: string;
  reference_population_es: string;
  using_known_genotype: boolean;
  known_phenotype: PhenotypeCode | null;
  known_diplotype?: string | null;
  known_activity_score?: number | null;
  genotype_source_context?: PgxSourceContext | null;
  evidence_status?: PgxEvidenceStatus | null;
  assay_modality?: PgxAssayModality | null;
  coverage_completeness?: PgxCoverageCompleteness | null;
  phasing_ambiguous?: boolean;
  observed_markers_summary?: string | null;
  technique_limitations_es?: string | null;
  effective_phenotype?: PhenotypeCode | null;
  phenoconverted_by_es?: string | null;
  requires_pre_rx_test?: boolean;
  cpic_recommendation_strength?: "strong" | "moderate" | "optional" | "informational" | null;
  recommended_action_code?: PgxRecommendedActionCode;
  dose_guidance_summary_es?: string | null;
  linked_lab_exam_ids?: string[];
  constancy_note_es?: string | null;
  actionable_population_pct: number;
  dominant_risk_type: "efficacy_loss" | "increased_exposure" | "both" | "low";
  phenotype_distribution: PhenotypeFrequency[];
  population_comparison: CrossPopulationComparison[];
  patient_summary_es: string;
  caregiver_summary_es: string;
  how_to_monitor_without_test_es: string;
  sns_spain_note_es: string | null;
  clinical_detail_es: string;
  structured_alternatives: TherapeuticOption[];
  cpic_recommendations_raw: string[];
  data_source: "cpic_live" | "curated_population" | "hybrid";
  confidence_profile?: PgxConfidenceProfile | null;
}

export interface PhenoconversionEvent {
  finding_id: string;
  perpetrator_es: string;
  perpetrator_en: string;
  victim_es: string;
  victim_en: string;
  enzyme: string;
  mechanism: "strong_inhibition" | "moderate_inhibition" | "strong_induction" | "moderate_induction";
  baseline_source: "known_genotype" | "population_distribution";
  baseline_phenotype_example: string;
  effective_phenotype_shift: string;
  shifted_population_note_es: string | null;
  clinical_effect: "increased_exposure" | "efficacy_loss" | "no_change_genetic_floor";
  severity: SeverityLevel;
  patient_summary_es: string;
  caregiver_summary_es: string;
  clinical_detail_es: string;
  source: string;
}

export interface InteractionFinding {
  finding_id: string;
  drug_a_es: string;
  drug_b_es: string;
  drug_a_en: string;
  drug_b_en: string;
  involved_drugs_en: string[];
  severity: SeverityLevel;
  actionability_tier: ActionabilityTier;
  resolution_owner: ResolutionOwner;
  interaction_context: InteractionContext;
  spacing_solvable: boolean;
  spacing_note_es: string | null;
  is_often_intentional: boolean;
  dose_note_es: string | null;
  mechanism_type: "PK" | "PD" | "PK+PD";
  shared_pathways: string[];
  title_es: string;
  patient_title_es: string;
  patient_summary_es: string;
  caregiver_summary_es: string;
  clinical_detail_es: string;
  red_flag_symptoms_es: string[];
  symptoms_to_watch_es: string[];
  management_es: string;
  alternative_discussion_es: string | null;
  structured_alternatives: TherapeuticOption[];
  monitoring_labs_es: string[];
  source: string;
  source_section?: string | null;
  last_reviewed_iso?: string;
  evidence_url?: string | null;
}

export interface AllergyAlert {
  alert_kind: "drug_allergy" | "excipient_intolerance";
  tag: string;
  label_es: string;
  drug_inn_es: string;
  drug_inn_en: string;
  severity: SeverityLevel;
  patient_summary_es: string;
  clinical_detail_es: string;
}

export interface AnticholinergicBurdenItem {
  drug_inn_es: string;
  drug_inn_en: string;
  acb_score: number;
  is_sedative: boolean;
}

export interface AnticholinergicBurdenSummary {
  total_acb_score: number;
  sedative_count: number;
  risk_level: "low" | "moderate" | "high";
  items: AnticholinergicBurdenItem[];
  patient_summary_es: string;
  clinical_detail_es: string;
}

export interface DrivingSafetySummary {
  level: "low" | "moderate" | "high";
  flagged_drugs_es: string[];
  contributing_factors_es: string[];
  patient_summary_es: string;
  caregiver_summary_es: string;
  clinical_detail_es: string;
  safer_discussion_es?: string | null;
  no_samd_note_es: string;
}

export interface PediatricLiquidAlert {
  drug_inn_es: string;
  drug_inn_en: string;
  has_concentration_entered: boolean;
  detected_concentration_text?: string | null;
  common_concentrations_es: string[];
  verification_stamp_es: string;
  storage_reconstitution_es: string;
  warning_es: string;
}

export interface FamilyAlternativeOption {
  inn_es: string;
  inn_en: string;
  is_current_in_regimen: boolean;
  has_cyp_clash: boolean;
  cyp_note_es: string;
  acb_score: number;
  qt_risk_es: string;
  renal_note_es: string;
  public_formulary_es: string;
  selectable_query_values?: string[];
  therapeutic_function_es?: string;
  mechanism_of_action_es?: string;
  is_graph_derived?: boolean;
  regimen_major_clashes?: number | null;
  regimen_moderate_clashes?: number | null;
  structural_similarity_pct?: number | null;
}

export interface FamilyAlternativeComparison {
  family_id: string;
  family_label_es: string;
  therapeutic_function_es?: string;
  trigger_drug_es: string;
  trigger_drug_en?: string;
  trigger_reason_es: string;
  options: FamilyAlternativeOption[];
  shared_decision_note_es: string;
  is_graph_derived?: boolean;
  clash_reduction_badge_es?: string | null;
}

export interface GraphAtlasCommunityMember {
  inn_en: string;
  inn_es: string;
  atc_code: string;
  ddi_degree: number;
  is_supplement: boolean;
}

export interface GraphAtlasCommunity {
  community_id: string;
  label_es: string;
  primary_atc1: string;
  atc1_codes: string[];
  member_count: number;
  medications_count: number;
  supplements_count: number;
  internal_ddi_edges: number;
  external_bridge_edges: number;
  avg_ddi_degree: number;
  top_hubs_es: string[];
  top_guidelines_es: string[];
  members_sample: GraphAtlasCommunityMember[];
}

export interface GraphBridgeDrugItem {
  inn_en: string;
  inn_es: string;
  atc_code: string;
  home_community_id: string;
  home_community_label_es: string;
  ddi_degree: number;
  participation_coeff: number;
  betweenness_norm: number;
  communities_bridged_count: number;
  communities_bridged_labels_es: string[];
  guidelines_bridged_count: number;
  guidelines_bridged_es: string[];
  bridge_score: number;
  bridge_role_es: string;
}

export interface GraphCrossAtcSiblingItem {
  drug_a_en: string;
  drug_a_es: string;
  atc4_a: string;
  drug_b_en: string;
  drug_b_es: string;
  atc4_b: string;
  jaccard_similarity: number;
  shared_ddi_neighbors_count: number;
  shared_ddi_neighbors_sample_es: string[];
}

export interface GraphCoverageGapAudit {
  total_inns: number;
  connected_clinical_inns: number;
  connected_clinical_pct: number;
  ddi_covered_inns: number;
  cyp_covered_inns: number;
  pgx_covered_inns: number;
  guideline_covered_inns: number;
  isolated_count: number;
  isolated_by_atc1: Record<string, number>;
  isolated_sample: Array<{
    inn_en: string;
    inn_es: string;
    atc_code: string;
    is_supplement: boolean;
  }>;
}

export interface GraphAtlasResponse {
  total_inns: number;
  medications_count: number;
  supplements_count: number;
  ddi_edges: number;
  ddi_connected_components: number;
  giant_component_nodes: number;
  giant_component_pct: number;
  modularity_q: number;
  atc1_count: number;
  atc3_count: number;
  atc4_count: number;
  communities_count: number;
  atc1_distribution: Array<{ code: string; label_es: string; count: number }>;
  communities: GraphAtlasCommunity[];
  top_bridge_drugs: GraphBridgeDrugItem[];
  cross_atc_siblings: GraphCrossAtcSiblingItem[];
  coverage_audit: GraphCoverageGapAudit;
}

export interface RegimenCommunityTouch {
  community_id: string;
  label_es: string;
  drugs_es: string[];
}

export interface RegimenBridgeDrugAlert {
  inn_en: string;
  inn_es: string;
  home_community_label_es: string;
  ddi_degree: number;
  participation_coeff: number;
  betweenness_norm: number;
  communities_bridged_count: number;
  communities_bridged_labels_es: string[];
  guidelines_bridged_es: string[];
  bridge_score: number;
  bridge_role_es: string;
  patient_tip_es: string;
}

export interface RegimenGraphInsights {
  cross_specialty_span_count: number;
  communities_touched: RegimenCommunityTouch[];
  bridge_drugs: RegimenBridgeDrugAlert[];
  graph_substitutes_generated: number;
  modularity_q_reference: number;
}

export interface ExposureAlert {
  exposure: ExposureTag;
  exposure_label_es: string;
  drug_inn_es: string;
  drug_inn_en: string;
  severity: SeverityLevel;
  resolution_owner: ResolutionOwner;
  spacing_solvable: boolean;
  title_es: string;
  patient_summary_es: string;
  caregiver_summary_es: string;
  clinical_detail_es: string;
  practical_advice_es: string;
}

export interface BeforeFirstDoseSummary {
  verdict: "hold_and_confirm" | "caution_adjust_schedule" | "no_major_new_clash" | "incomplete_check";
  headline_caregiver_es: string;
  headline_patient_es?: string | null;
  clashing_pairs_es: string[];
  pharmacist_quick_questions_es: string[];
  patient_quick_questions_es?: string[];
}

export type FoodRuleCode =
  | "empty_stomach"
  | "before_meal_30_60m"
  | "with_food_required"
  | "with_food_preferred"
  | "either";

export interface ScheduleSlotItem {
  drug_inn_es: string;
  drug_inn_en: string;
  product_category?: ProductCategory;
  supplement_subtype?: SupplementSubtype | null;
  is_chronic: boolean;
  dose_text: string | null;
  food_rule_code?: FoodRuleCode;
  food_instruction_es: string;
  frequency_label_es?: string;
  suggested_times_es?: string[];
  duration_days_default?: number | null;
  duration_label_es?: string;
  interaction_note_es?: string | null;
  recommendation_es?: string | null;
  badges_es: string[];
  do_not_crush: boolean;
  swallowing_note_es: string | null;
  liquid_verify_stamp_es?: string | null;
}

export interface ScheduleSlotGroup {
  slot_id: ScheduleSlotId;
  label_es: string;
  suggested_time_es: string;
  items: ScheduleSlotItem[];
}

export interface DailySchedulePlan {
  slots: ScheduleSlotGroup[];
  spacing_conflicts_resolved_es: string[];
  pillbox_warnings_es: string[];
  cannot_fix_by_spacing_es: string[];
  preloaded_interactions_es?: string[];
  preloaded_recommendations_es?: string[];
}

export interface PrintableScheduleRowOverride {
  drug_inn_en: string;
  dose_text: string;
  frequency_label_es: string;
  times_text: string;
  duration_days: number | null;
  duration_label_es: string;
  food_instruction_es: string;
  interaction_note_es: string;
  recommendation_es: string;
  slot_override?: ScheduleSlotId;
  weekly_day_es?: string;
  weekly_time_hhmm?: string;
  user_edited_times?: boolean;
  cadence_mode?:
    | "daily"
    | "alternate_days"
    | "every_3_days"
    | "every_14_days"
    | "monthly"
    | "every_6_months"
    | "specific_weekdays"
    | "tapering";
  weekdays?: string[];
  taper_note_es?: string;
  stock_days_left?: number | null;
  stock_updated_at_iso?: string | null;
}

export interface PrintableScheduleConfig {
  startDateIso: string;
  checklistMode: "weekdays" | "days_grid" | "none";
  includeInteractions: boolean;
  includeRecommendations: boolean;
  includeUrgentAlarms: boolean;
  customFooterNote: string;
  rowOverrides: Record<string, PrintableScheduleRowOverride>;
}

export interface SymptomCorrelation {
  symptom_code: string;
  symptom_label_es: string;
  onset: "new_after_med" | "ongoing" | "unclear";
  urgency_tier: SymptomTriageTier;
  suspected_drugs_es: string[];
  linked_findings_es: string[];
  patient_guidance_es: string;
  caregiver_guidance_es: string;
  clinical_note_es: string;
}

export interface SymptomTriageItem {
  tier: SymptomTriageTier;
  symptom_code: string;
  title_es: string;
  linked_drugs_es: string[];
  what_to_do_es: string;
  do_not_stop_drugs_es: string[];
  differentiation_tip_es: string | null;
}

export interface ClinicalBrief30s {
  reconciliation_summary_es: string;
  tier1_count: number;
  tier2_count: number;
  tier3_pgx_count: number;
  pharmacist_resolvable_count: number;
  prescriber_required_count: number;
  key_bullets_es: string[];
  prm_need_bullets_es?: string[];
  prm_effectiveness_bullets_es?: string[];
  prm_safety_bullets_es?: string[];
  ehr_copy_text_es: string;
  pharmacist_referral_sbar_es: string;
}

export interface FaersReactionSignal {
  term_meddra: string;
  term_es: string;
  count: number;
  share_pct: number;
  ror_age: number | null;
  ror_ci95_low: number | null;
  ror_ci95_high: number | null;
  age_disproportionality_ratio: number | null;
  elevated_in_age_band: boolean;
  patient_safe_display: boolean;
}

export interface FaersPairSignal {
  drug_a_es: string;
  drug_b_es: string;
  co_reported_count: number;
  top_co_reactions_es: string[];
  scope_label_es: string;
}

export interface DrugPharmacovigilance {
  drug_inn_es: string;
  drug_inn_en: string;
  scope_used: "country" | "region" | "global" | "unavailable";
  scope_label_es: string;
  local_country_reports: number | null;
  total_reports_in_scope: number;
  serious_reports_pct: number | null;
  foreign_reporting_bias_note_es: string | null;
  methodology_note_es?: string | null;
  cima_prospecto_url?: string | null;
  cima_ficha_tecnica_url?: string | null;
  cima_supply_shortage?: boolean;
  cima_driving_warning?: boolean;
  official_portal_label_es?: string | null;
  official_portal_url?: string | null;
  top_reactions: FaersReactionSignal[];
  age_alerts_es: string[];
  pregnancy_alert_es: string | null;
  lactation_alert_es: string | null;
  organ_function_alerts_es: string[];
  regulatory_english_notes: string[];
  boxed_warning_present: boolean;
  boxed_warning_excerpt: string | null;
  label_interactions_excerpt: string | null;
  adverse_reactions_excerpt?: string | null;
  additional_monitoring_triangle?: boolean;
  regulatory_signal_source?: "cube_live_spl_cima" | "curated_offline_smpc" | "none";
  data_source: "openfda_live" | "openfda_cached" | "curated_fallback";
}

export interface PathwayNode {
  enzyme: string;
  substrates: string[];
  inhibitors: string[];
  inducers: string[];
  has_bottleneck: boolean;
  bottleneck_summary_es: string | null;
  patient_summary_es: string | null;
  pgx_variable_gene: boolean;
}

export interface DrugVigilanceSummary {
  drug: NormalizedDrug;
  vigilance_level: VigilanceLevel;
  actionability_tier: ActionabilityTier;
  data_coverage: "full_curated" | "partial_live_only";
  score: number;
  reasons_patient_es: string[];
  reasons_caregiver_es: string[];
  reasons_clinical_es: string[];
  enzyme_roles: EnzymeRoleItem[];
  red_flag_symptoms_es: string[];
  common_effects_es: string[];
  symptoms_to_watch_es: string[];
  practical_tips_es: string[];
  pgx_findings: PgxFinding[];
  pharmacovigilance: DrugPharmacovigilance | null;
}

export interface CountryContext {
  iso2: string;
  country_name_es: string;
  locale: string;
  region: string;
  emergency_number_es: string;
  primary_biogeographical_group: string;
  primary_biogeographical_group_es: string;
  secondary_groups: string[];
  admixture_note_es: string;
  ribef_subregion_note_es?: string | null;
  adr_portal_name_es?: string;
  adr_portal_url?: string;
  registry_name_es?: string;
  registry_base_url?: string;
  formulary_note_es?: string;
}

export interface ConsultationQuestion {
  category: "interaction" | "pgx" | "monitoring" | "age_safety" | "organ_exposure";
  question_es: string;
  question_caregiver_es: string;
  rationale_es: string;
  resolution_owner: ResolutionOwner;
}

export interface SourceHealthItem {
  source: string;
  status: "live" | "cached" | "curated_only" | "degraded" | "offline";
  detail_es: string;
}

export interface DurationExpectationItem {
  drug_inn_es: string;
  drug_inn_en: string;
  current_stage_label_es: string;
  expected_window_es: string;
  status: "expected" | "review_duration" | "clarify_duration";
  friendly_note_es: string;
}

export interface LifestyleDrugNote {
  drug_inn_es: string;
  drug_inn_en: string;
  level: "avoid" | "caution" | "important" | "ok";
  advice_es: string;
}

export interface LifestyleRuleSummary {
  status: "avoid" | "caution" | "flexible";
  headline_es: string;
  general_tip_es: string;
  user_reported_exposure: boolean;
  items: LifestyleDrugNote[];
}

export interface LifestyleGuidanceSummary {
  food: LifestyleRuleSummary;
  alcohol: LifestyleRuleSummary;
  smoking: LifestyleRuleSummary;
  other_daily_notes_es: string[];
}

export interface NonPrescriptionDrugAdvice {
  drug_inn_es: string;
  drug_inn_en: string;
  source_origin: "pharmacy_suggested" | "self_or_other";
  source_label_es: string;
  risk_tier: "high_risk_needs_md" | "moderate_caution" | "otc_verify_safe";
  why_needs_medical_review_es: string;
  scientific_guidance_es: string;
  safe_next_steps_es: string[];
  safer_options_es?: string[];
}

export interface NonPrescriptionGuidance {
  has_non_rx_items: boolean;
  highest_risk_level: "high_risk_needs_md" | "moderate_caution" | "otc_verify_safe";
  empathy_intro_es: string;
  general_risks_of_unsupervised_use_es: string[];
  items: NonPrescriptionDrugAdvice[];
  evidence_summary_es: string;
  keep_chronic_drugs_es?: string[];
  pause_non_rx_drugs_es?: string[];
}

export interface PatientFriendlyGuide {
  companion_mood: CompanionMood;
  companion_greeting_es: string;
  combination_status:
    | "expected_well_known"
    | "expected_with_follow_up"
    | "needs_doctor_review"
    | "priority_pause_and_ask"
    | "incomplete_review";
  combination_headline_es: string;
  combination_explanation_es: string;
  ask_doctor_level: "routine_next_visit" | "ask_more_info" | "confirm_before_next_dose";
  ask_doctor_summary_es: string;
  ask_doctor_questions_es: string[];
  duration_assessments: DurationExpectationItem[];
  lifestyle_guidance: LifestyleGuidanceSummary;
  non_prescription_guidance?: NonPrescriptionGuidance | null;
  pregnancy_banner_es?: string | null;
  pediatric_note_es?: string | null;
}

export interface PassiveAdrCauseItem {
  source_label_es: string;
  inn_en: string | null;
  likelihood: "high_known" | "interaction_driven" | "possible_cube";
  is_expected_harmless: boolean;
  never_stop_abruptly: boolean;
  explanation_es: string;
}

export interface PassiveAdrAssessment {
  has_input: boolean;
  detected_symptoms_es: string[];
  triage_level: "urgent_er" | "consult_24_48h" | "expected_monitor" | "unmatched_general";
  headline_es: string;
  explanation_es: string;
  plausible_causes: PassiveAdrCauseItem[];
  do_not_stop_drugs_es: string[];
  next_steps_es: string[];
  anonymous_report_summary_es: string;
}

export interface PassiveAdrCheckRequest {
  medications: string[];
  symptom_text: string;
  timing: "new_after_med" | "ongoing" | "unclear";
  profile: PatientProfileInput;
  confirmed_protocol_ids?: string[];
  lang?: "es" | "en" | "pt";
}

export interface FormularyBadgeItem {
  drug_or_class_label: string;
  access_tier: "universal_public" | "criteria_prior_auth" | "specialist_program" | "private_variable";
  program_tag: string;
}

export interface ClinicalGuidelineLocalDelta {
  country_iso2: string;
  country_name_es: string;
  authority_name_es: string;
  program_label_es: string;
  formulary_alignment_es: string;
  key_local_nuances_es: string[];
  official_portal_url: string;
  last_reviewed_iso: string;
  license_class?: "public_domain_cc0" | "public_domain_spl_cc0" | "risp_public_smpc" | "citation_only_original_synthesis";
  verbatim_text_allowed?: false;
  delta_specificity?: "domain_curated" | "country_system_synthesized" | "regional_fallback";
  divergence_summary_es?: string | null;
  formulary_badges?: FormularyBadgeItem[];
}

export interface TreatmentLineStep {
  line_code:
    | "first_line"
    | "second_line"
    | "third_line_special"
    | "rescue_symptomatic"
    | "avoid_caution";
  line_label_es: string;
  summary_es: string;
  example_agents_es: string[];
  evidence_grade_es: string;
  matched_user_drugs_es: string[];
}

export interface DrugGuidelineMatchItem {
  drug_inn_en: string;
  drug_display_es: string;
  product_category: ProductCategory;
  matched: boolean;
  guideline_id?: string | null;
  condition_label_es: string;
  treatment_line_code:
    | "first_line"
    | "first_line_comorbidity"
    | "second_line"
    | "third_line_special"
    | "rescue_symptomatic"
    | "avoid_caution"
    | "no_guideline_match";
  treatment_line_label_es: string;
  guideline_short_es: string;
  recommendation_grade_es: string;
  grade_system_note_es: string;
  clinical_rationale_es: string;
  patient_plain_es: string;
  official_source_url?: string | null;
  secondary_matches_es: string[];
  multi_indication_ambiguity?: boolean;
  indication_uncertainty_note_es?: string | null;
}

export interface ExploratorySelectableDrug {
  label_es: string;
  query_value: string;
  inn_en: string;
  already_in_regimen: boolean;
  chip_safety_status?: "compatible" | "caution" | "avoid" | "already_active" | "not_evaluated";
  chip_safety_reasons_es?: string[];
  public_formulary_friendly?: boolean | null;
}

export interface ExploratoryAlternativeItem {
  option_id: string;
  scenario_codes: Array<"unavailable" | "intolerance" | "contraindication" | "add_on_control">;
  when_absent_or_needed_es: string;
  drug_or_class_es: string;
  example_inns_en: string[];
  example_drugs_es: string[];
  selectable_drugs?: ExploratorySelectableDrug[];
  evidence_grade_es: string;
  evidence_certainty_tier: "high" | "moderate" | "conditional" | "limited";
  evidence_scale_note_es: string;
  benefit_vs_first_line_es: string;
  usage_recommendations_es: string[];
  cautions_and_monitoring_es: string[];
  patient_plain_es: string;
  official_source_url: string;
  already_in_regimen: boolean;
  profile_safety_status: "compatible_basic" | "caution_in_profile" | "already_active" | "not_evaluated";
  profile_safety_notes_es: string[];
  linked_active_drugs_en?: string[];
  linked_active_drugs_es?: string[];
  replaces_active_drugs_en?: string[];
  replaces_active_drugs_es?: string[];
}

export interface ClinicalGuidelineRef {
  guideline_id: string;
  domain_code: string;
  domain_label_es: string;
  title_es: string;
  organization: string;
  evidence_year: number;
  official_source_url: string;
  license_class: "public_domain_cc0" | "public_domain_spl_cc0" | "risp_public_smpc" | "citation_only_original_synthesis";
  verbatim_text_allowed: boolean;
  last_clinical_review_iso: string;
  is_umbrella?: boolean;
  update_cadence_tier?: "annual_living" | "biennial" | "major_revision";
  matched_drugs_es: string[];
  first_line_summary_es: string;
  key_decision_anchors_es: string[];
  avoid_or_caution_es: string[];
  monitoring_anchors_es: string[];
  related_exam_ids: string[];
  local_delta?: ClinicalGuidelineLocalDelta | null;
  match_reason_es?: string;
  treatment_lines?: TreatmentLineStep[];
  preferred_combinations_es?: string[];
  avoid_combinations_es?: string[];
  reference_goals_es?: string[];
  patient_plain_summary_es?: string;
  patient_questions_es?: string[];
  exploratory_alternatives?: ExploratoryAlternativeItem[];
}

export interface LabThresholdBracket {
  bracket_id: string;
  bracket_label_es: string;
  severity_tone: "normal" | "caution" | "warning" | "critical";
  clinical_meaning_es: string;
  drug_considerations_es: string;
  source_citation_es: string;
}

export interface LabExamReferenceItem {
  exam_id: string;
  category_code: "organ_safety" | "therapeutic_monitoring" | "efficacy_control" | "micronutrients";
  category_label_es: string;
  title_clinical_es: string;
  title_patient_es: string;
  short_code: string;
  typical_timing_es: string;
  linked_drugs_es: string[];
  linked_reason_es: string;
  one_sentence_es: string;
  what_it_is_es: string;
  what_it_is_not_es: string;
  hold_pill_until_after_draw: boolean;
  hold_pill_instruction_es?: string | null;
  fasting_required_es: string;
  exam_day_prep_steps_es: string[];
  expected_timeline_es: string;
  do_not_stop_reminder_es: string;
  doctor_questions_es: string[];
  reference_brackets: LabThresholdBracket[];
  reference_source_label_es: string;
  reference_source_url: string;
  evidence_year: number;
  no_samd_note_es: string;
}

export interface GuidelineCatalogResponse {
  lang?: "es" | "en" | "pt";
  country_iso2: string;
  country_name_es: string;
  include_local_delta: boolean;
  supported_local_countries: Array<{
    iso2: string;
    name_es: string;
    authority_short_es: string;
  }>;
  guidelines: ClinicalGuidelineRef[];
}

export interface LabReferenceCatalogResponse {
  lang?: "es" | "en" | "pt";
  no_samd_notice_es: string;
  matched_only: boolean;
  exams: LabExamReferenceItem[];
}

export interface VaccineSafetyAlert {
  alert_id: string;
  severity: "priority" | "moderate" | "info";
  category:
    | "live_vaccine_block"
    | "timing_optimization"
    | "injection_safety"
    | "pediatric_safety"
    | "pregnancy"
    | "allergy"
    | "preventive_myth";
  trigger_drugs_es: string[];
  headline_es: string;
  patient_message_es: string;
  clinical_message_es: string;
  action_es: string;
  evidence_basis_es: string;
}

export interface VaccineCatalogItem {
  vaccine_id: string;
  name_es: string;
  short_label_es: string;
  vaccine_type: "inactivated_recombinant_mrna" | "live_attenuated";
  platform_label_es: string;
  target_diseases_es: string;
  relevance_tier: "priority" | "avoid_live" | "routine_stage" | "optional_travel";
  match_reasons_es: string[];
  pregnancy_status: "recommended" | "contraindicated" | "case_by_case";
  pregnancy_note_es: string;
  schedule_summary_es: string;
  patient_summary_es: string;
  clinical_notes_es: string;
  allergy_guidance_es: string;
  expected_side_effects_es: string[];
  red_flag_side_effects_es: string[];
  local_country_note_es?: string | null;
  evidence_basis_es: string;
  official_source_url: string;
}

export interface VaccineAllergyItem {
  allergy_id: string;
  title_es: string;
  is_myth: boolean;
  matches_user_profile: boolean;
  badge_es: string;
  summary_patient_es: string;
  summary_clinical_es: string;
  affected_vaccines_es: string;
  action_es: string;
}

export interface VaccineSideEffectTier {
  tier: "expected_24_48h" | "urgent_immediate_or_delayed";
  title_es: string;
  timeframe_es: string;
  items_es: string[];
  guidance_patient_es: string;
  guidance_clinical_es: string;
}

export interface LocalVaccineProgramOverlay {
  country_iso2: string;
  country_name_es: string;
  authority_name_es: string;
  program_label_es: string;
  overview_es: string;
  highlights_es: string[];
  official_portal_url: string;
  last_reviewed_iso: string;
}

export interface VaccineGuidancePayload {
  lang?: "es" | "en" | "pt";
  disclaimer_es: string;
  stage_label_es: string;
  inferred_risk_labels_es: string[];
  has_summary_banner_alert: boolean;
  summary_banner_headline_es?: string | null;
  summary_banner_detail_es?: string | null;
  summary_banner_severity: "priority" | "moderate" | "info";
  local_program: LocalVaccineProgramOverlay;
  supported_countries: Array<{ iso2: string; name_es: string; program_es: string }>;
  safety_alerts: VaccineSafetyAlert[];
  vaccines: VaccineCatalogItem[];
  allergy_matrix: VaccineAllergyItem[];
  side_effects_guide: VaccineSideEffectTier[];
  questions_for_clinic_es: string[];
  emergency_number_es: string;
  adr_portal_name_es: string;
  adr_portal_url: string;
  last_reviewed_iso: string;
}

export interface TypicalRegimenItem {
  regimen_id: string;
  label_es: string;
  indication_es: string;
  dose_value: number;
  unit: string;
  frequency_code: string;
  duration_days_hint?: number | null;
  population:
    | "adult"
    | "older_adult"
    | "pediatric"
    | "renal_ckd"
    | "renal_hd_crrt"
    | "hepatic_child"
    | "nutrition_route"
    | "icu_arc";
  note_es?: string | null;
}

export interface LiquidConcentrationItem {
  conc_id: string;
  label_es: string;
  conc_mg: number;
  conc_ml: number;
  mg_per_ml: number;
  is_concentrated_drops: boolean;
  storage_note_es: string;
}

export interface PosologyCapBreakdown {
  source_kind:
    | "adult_label"
    | "renal"
    | "hepatic"
    | "older_adult"
    | "pediatric"
    | "ddi"
    | "exposure"
    | "pgx"
    | "nutrition"
    | "metabolic";
  max_daily_dose: number;
  unit: string;
  reason_es: string;
  source: string;
}

export interface DrugPosologyReference {
  inn_en: string;
  inn_es: string;
  coverage_tier: "curated_v1" | "class_reference";
  coverage_badge_es: string;
  canonical_unit: string;
  allowed_units: string[];
  confusable_units: string[];
  default_frequency_code: string;
  allowed_frequencies: string[];
  forbidden_frequencies: string[];
  typical_regimens: TypicalRegimenItem[];
  min_plausible_single_dose?: number | null;
  max_single_dose?: number | null;
  max_daily_dose?: number | null;
  max_weekly_dose?: number | null;
  max_course_days?: number | null;
  effective_max_daily_dose?: number | null;
  effective_cap_reason_es?: string | null;
  is_contraindicated_in_profile: boolean;
  contraindication_reason_es?: string | null;
  cap_breakdown: PosologyCapBreakdown[];
  requires_concentration_for_ml: boolean;
  liquid_concentrations: LiquidConcentrationItem[];
  pediatric_mg_kg_day_range?: number[] | null;
  pediatric_mg_kg_day_max?: number | null;
  pediatric_max_single_mg_kg?: number | null;
  pediatric_absolute_max_daily_mg?: number | null;
  pediatric_contra_note_es?: string | null;
  allow_tablet_split: boolean;
  is_narrow_ti: boolean;
  high_alert_note_es?: string | null;
  organ_and_age_cues_es: string[];
  fdc_known_acetaminophen_mg?: number | null;
  official_source: string;
  official_reference_url?: string | null;
  last_reviewed_iso: string;
}

export interface PosologyAlert {
  alert_id: string;
  rule_id:
    | "WEEKLY_AS_DAILY_TRAP"
    | "TENFOLD_DECIMAL_OUTLIER"
    | "UNIT_SCALE_MISMATCH"
    | "CEILING_OR_DURATION_EXCEEDED"
    | "ORGAN_OR_AGE_CAP_EXCEEDED"
    | "PEDIATRIC_MG_KG_AND_LIQUID_TRAP"
    | "DUPLICATE_INGREDIENT_DAILY_SUM"
    | "DDI_DEPENDENT_MAX_DOSE"
    | "FORMULATION_SPLIT_OR_TIMING_TRAP"
    | "SAME_CLASS_DUPLICATE_POSOLOGY"
    | "ALLERGY_OR_CONTRAINDICATION"
    | "PGX_DOSE_OR_CONTRAINDICATION"
    | "PGX_EXPLORATORY_CONFIRM_REQUIRED"
    | "HOSPITAL_4AXIS_SAFETY"
    | "ISMP_NOTATION_OR_HIGH_ALERT";
  severity: "critical" | "major" | "caution";
  drug_inn_en: string;
  drug_inn_es: string;
  title_es: string;
  detail_es: string;
  suggested_check_es: string;
  source: string;
  quick_fix_label_es?: string;
  quick_fix_patch?: Partial<AgreedDrugPosology>;
}

export type PosologyStatus = "keep" | "adjust" | "start" | "pause" | "stop";

export type PosologyUnit =
  | "mg"
  | "mcg"
  | "g"
  | "mL"
  | "unidades"
  | "UI"
  | "gotas"
  | "puff"
  | "gota_oft"
  | "mcg/h"
  | "comp."
  | "cáps."
  | "sobre"
  | "parche"
  | "aplicación";

export type PosologyWeekdayCode = "L" | "M" | "X" | "J" | "V" | "S" | "D";
export type PosologyTimeOfDay = "am" | "midday" | "pm" | "fasting";

export type PosologyFrequencyCode =
  | "q24h_am"
  | "q24h_pm"
  | "q24h_fasting"
  | "q12h"
  | "q8h"
  | "q6h"
  | "q48h"
  | "q72h"
  | "specific_weekdays"
  | "weekly"
  | "q14d"
  | "monthly"
  | "q6m"
  | "patch_q72h"
  | "patch_q7d"
  | "single_dose"
  | "prn"
  | "non_mtx_days";

export interface AgreedDrugPosology {
  drug_inn_en: string;
  drug_display_es: string;
  status: PosologyStatus;
  dose_value?: number | null;
  dose_unit?: PosologyUnit | string | null;
  frequency_code?: PosologyFrequencyCode | string | null;
  duration_days?: number | null;
  conc_mg?: number | null;
  conc_ml?: number | null;
  weekly_day?: PosologyWeekdayCode | null;
  weekdays?: PosologyWeekdayCode[] | null;
  time_of_day?: PosologyTimeOfDay | null;
  resume_days?: number | null;
  timing_note_es?: string | null;
  raw_dose_input_str?: string | null;
  confirmed_formulation?: ConfirmedFormulationCode | null;
}

export interface AnalyzeResponse {
  app_name: string;
  lang?: "es" | "en" | "pt";
  disclaimer_es: string;
  overall_vigilance_level: VigilanceLevel;
  overall_headline_patient_es: string;
  overall_headline_caregiver_es: string;
  overall_headline_clinical_es: string;
  incomplete_coverage_warning_es: string | null;
  friendly_guide?: PatientFriendlyGuide | null;
  profile_echo: PatientProfileInput;
  declared_conditions_echo?: DeclaredConditionContext[];
  country_context: CountryContext;
  drugs: DrugVigilanceSummary[];
  duplicate_alerts: DuplicateIngredientAlert[];
  allergy_alerts?: AllergyAlert[];
  anticholinergic_burden?: AnticholinergicBurdenSummary | null;
  driving_safety?: DrivingSafetySummary | null;
  pediatric_liquid_alerts?: PediatricLiquidAlert[];
  family_comparisons?: FamilyAlternativeComparison[];
  before_first_dose: BeforeFirstDoseSummary | null;
  interactions: InteractionFinding[];
  phenoconversions: PhenoconversionEvent[];
  exposure_alerts: ExposureAlert[];
  faers_co_reported_pairs: FaersPairSignal[];
  pathway_map: PathwayNode[];
  daily_schedule: DailySchedulePlan | null;
  symptom_correlations: SymptomCorrelation[];
  symptom_triage: SymptomTriageItem[];
  passive_adr_assessment?: PassiveAdrAssessment | null;
  monitoring_orders: MonitoringOrder[];
  lab_exam_guides?: LabExamReferenceItem[];
  vaccine_guidance?: VaccineGuidancePayload | null;
  posology_references?: DrugPosologyReference[];
  initial_posology_alerts?: PosologyAlert[];
  clinical_guidelines?: ClinicalGuidelineRef[];
  drug_guideline_matches?: DrugGuidelineMatchItem[];
  regimen_coherence?: RegimenCoherenceSummary | null;
  clinical_brief_30s: ClinicalBrief30s | null;
  teach_back_points_es: string[];
  combo_expansions_es: string[];
  red_flag_checklist_es: string[];
  symptoms_checklist_es: string[];
  practical_tips_summary_es: string[];
  consultation_questions: ConsultationQuestion[];
  data_sources_used: string[];
  source_health: SourceHealthItem[];
  unresolved_inputs: string[];
  knowledge_last_reviewed_iso?: string;
  data_confidence?: DataConfidenceAssessment | null;
  graph_insights?: RegimenGraphInsights | null;
  hospital_safety?: HospitalSafetyAssessment | null;
  organ_load_profile?: OrganLoadProfile | null;
  longitudinal_delta?: LongitudinalRoundDelta | null;
}

export interface DrugSearchItem {
  inn_en: string;
  inn_es: string;
  rxcui: string | null;
  product_category?: ProductCategory;
  supplement_subtype?: SupplementSubtype | null;
  dual_regulatory_status?: boolean;
  regulatory_status_note_es?: string | null;
  preferred_add_value?: string | null;
  therapeutic_class_es: string;
  patient_role_es: string;
  default_indications: string[];
  matched_alias: string | null;
  is_combo: boolean;
  combo_ingredients_es: string[];
  has_cpic_guideline: boolean;
  source: "local" | "rxnorm_live";
}

export interface CountryOption {
  iso2: string;
  name_es: string;
  locale: string;
  region: string;
  emergency_number_es?: string;
  primary_biogeographical_group: string;
  primary_biogeographical_group_es: string;
  secondary_groups: string[];
  admixture_note_es: string;
  ribef_subregion_note_es?: string | null;
  adr_portal_name_es?: string;
  adr_portal_url?: string;
  registry_name_es?: string;
  registry_base_url?: string;
  formulary_note_es?: string;
}

export interface BiogeogGroupOption {
  id: string;
  label_es: string;
}

export interface SupportedGeneOption {
  gene: string;
  valid_phenotypes: { code: PhenotypeCode; label_es: string }[];
}

export interface IndicationOption {
  code: string;
  plain_es: string;
  clinical_es: string;
  implies_duration: string | null;
}

export interface ObservedSymptomOption {
  code: string;
  label_es: string;
  caregiver_cue_es: string;
  default_urgency: SymptomTriageTier;
}

export interface CatalogContextResponse {
  indications: IndicationOption[];
  observed_symptoms: ObservedSymptomOption[];
  adherence_barriers: { code: string; label_es: string }[];
  emergency_numbers: Record<string, string>;
}

export interface PresetRegimen {
  id: string;
  title_es: string;
  subtitle_es: string;
  medications: string[];
  chronic_medications: string[];
  default_purposes?: Record<string, string>;
  default_sources?: Record<string, PrescriptionSource>;
  suggested_age_band: AgeBand;
  suggested_country_iso2: string;
  patient_focus_es: string;
  caregiver_focus_es?: string;
  clinical_focus_es: string;
}

export type PlanEvidenceBasisKind =
  | "duplication"
  | "hospital_4axis"
  | "pgx_adjustment"
  | "ddi_pgx"
  | "mechanism_function"
  | "international_guideline"
  | "local_guideline"
  | "ebm_exploratory"
  | "clinical_monitoring";

export interface AgreedPgxAdjustment {
  id: string;
  gene: string;
  phenotype?: PhenotypeCode | null;
  diplotype?: string | null;
  source_context?: PgxSourceContext;
  evidence_status?: PgxEvidenceStatus | null;
  assay_modality?: PgxAssayModality | null;
  certainty_band?: PgxCertaintyBand | null;
  targeted_test_name_es?: string | null;
  technique_limitations_es?: string | null;
  target_drug_en: string;
  target_drug_es: string;
  action: PgxConstancyAction;
  replacement_drug_es?: string | null;
  evidence_basis_es: string;
  summary_es: string;
}

/** Clinician-built closed-loop plan encoded in `#case=` Return QR (zero PII) */
export interface AgreedPlanDecision {
  option_id: string;
  action_type: TherapeuticOption["action_type"];
  target_drug_es: string;
  label_es: string;
  resume_days?: number | null;
  evidence_basis_es?: string;
  evidence_kind?: PlanEvidenceBasisKind;
  evidence_grade_es?: string;
  /** Exact problem_id / finding_id strings acknowledged via Peldaño 5 anchor monitoring or protocol mitigation */
  acknowledged_finding_ids?: string[];
  /** Specific monitoring labs/cues attached to this decision */
  monitoring_cues_es?: string[];
  /** Explicit quantitative/qualitative stop/action thresholds propagated 100% from optimizer steps */
  monitoring_thresholds_es?: string[];
  /** Epistemic layer tag (E1_DIRECT / E2_MECHANISTIC / E3_EXPLORATORY) preserved in Agreed Plan */
  epistemic_layer?: EpistemicLayerCode;
}

export interface AgreedActionPlan {
  decisions: AgreedPlanDecision[];
  posologies?: AgreedDrugPosology[];
  pgx_adjustments?: AgreedPgxAdjustment[];
  include_genotypes_in_qr?: boolean;
  follow_up_labs: string[];
  clinician_note_es: string;
  follow_up_days?: number | null;
  created_date_iso: string;
  guideline_references_es?: string[];
  critical_override_fingerprint?: string | null;
  pathology_abandonment_warnings_es?: string[];
}

export interface LocalFamilyProfile {
  id: string;
  label: string;
  medications: string[];
  chronic_medications: string[];
  stages?: Record<string, TreatmentStage>;
  prescription_sources?: Record<string, PrescriptionSource>;
  purposes: Record<string, string>;
  doses: Record<string, string>;
  prescribers?: Record<string, string>;
  profile: PatientProfileInput;
  dinner_style: "latam" | "spain";
  schedule_config?: PrintableScheduleConfig | null;
  updated_at: string;
}

export type PrintTemplateMode =
  | "consultation"
  | "fridge_pillbox"
  | "agreed_plan"
  | "clinical_dossier";

export type HceFormatMode = "standard" | "rayen_trakcare" | "selene_diraya" | "sbar_sefac";

export type ProPlanTier =
  | "pro_trial"
  | "residente"
  | "pro_clinico"
  | "farmacia"
  | "campus"
  | "hospital_pilot"
  | "hospital_servicio"
  | "hospital_institucional";

export interface ProLicenseVerifyResponse {
  valid: boolean;
  plan: ProPlanTier | null;
  holder_hint: string | null;
  seats: number;
  issued_at_iso: string | null;
  expires_at_iso: string | null;
  days_remaining: number | null;
  is_trial?: boolean;
  hospital_enabled?: boolean;
  features?: string[];
  daily_quota?: number | null;
  jti?: string | null;
  key_id?: string | null;
  detail_es: string;
}

export interface StoredProLicense {
  token: string;
  verified: ProLicenseVerifyResponse;
  verified_at_iso: string;
}

export interface ProClinicBranding {
  clinician_name: string;
  specialty_or_role: string;
  registration_number: string;
  clinic_or_pharmacy: string;
  contact_line: string;
  footer_signature: string;
  logo_data_url: string | null;
}

export interface CustomClinicalProtocol {
  id: string;
  name: string;
  medications: string[];
  chronic_medications: string[];
  doses?: Record<string, string>;
  purposes?: Record<string, string>;
  age_band?: AgeBand;
  created_at_iso: string;
}

export interface QuickEverydayScenario {
  id: string;
  label_es: string;
  subtitle_es: string;
  medications: string[];
  chronic_medications: string[];
  stages?: Record<string, TreatmentStage>;
  sources?: Record<string, PrescriptionSource>;
  age_band: AgeBand;
  pediatric_sub_band?: PediatricSubBand | null;
  weight_kg?: number | null;
  country_iso2: string;
  exposures?: ExposureTag[];
}

export type AnchorProtectionTier = "protected_anchor" | "caution_specialist" | "modifiable";
export type AnchorSourceKind = "none" | "pascal_guideline" | "clinician_locked" | "both";
export type ConflictEdgeKind =
  | "ddi_major"
  | "ddi_moderate"
  | "phenoconversion"
  | "duplication"
  | "organ_4axis"
  | "pgx"
  | "allergy";
export type OptimizerActionKind =
  | "switch_drug"
  | "dose_adjust"
  | "schedule_space"
  | "pause_temporary"
  | "formulation_switch"
  | "monitor_keep"
  | "add_prophylaxis"
  | "add_enabler"
  | "deprescribe";

export interface OptionAuditProof {
  epistemic_layer: EpistemicLayerCode;
  epistemic_label_es: string;
  mechanism_summary_es: string;
  guideline_line_es: string;
  organ_state_summary_es: string;
  local_access_summary_es: string;
  evidence_caveat_es?: string | null;
}

export interface TargetMechanisticProfile {
  therapeutic_goal_es: string;
  required_mechanisms_es: string[];
  excluded_pathways_es: string[];
  example_reference_inns_es: string[];
  guideline_basis_es: string;
  epistemic_layer: EpistemicLayerCode;
  no_samd_disclaimer_es: string;
}

export type OrganSystemId =
  | "renal"
  | "hepatic"
  | "cardiac_qtc"
  | "gi_bleeding"
  | "cns_acb"
  | "hematologic_immune";
export type OrganConvergenceBand = "habitual" | "vigilar" | "atencion";
export type OrganDrugRoleKind =
  | "protective_routine_check"
  | "clearance_pathway"
  | "additive_caution";
export type OrganShiftStatus = "none" | "caution_monitor" | "avoid_vulnerable_organ";

export interface OrganContributorDrug {
  inn_en: string;
  inn_es: string;
  role_kind: OrganDrugRoleKind;
  role_label_es: string;
  is_never_stop: boolean;
}

export interface OrganSystemConvergenceItem {
  organ_id: OrganSystemId;
  label_patient_es: string;
  label_clinical_es: string;
  band: OrganConvergenceBand;
  band_label_patient_es: string;
  band_label_clinical_es: string;
  profile_vulnerability_active: boolean;
  vulnerability_label_es?: string | null;
  protective_count: number;
  clearance_count: number;
  caution_count: number;
  contributors: OrganContributorDrug[];
  patient_care_habits_es: string[];
  caregiver_watch_signs_es: string[];
  clinical_note_es: string;
  linked_lab_exam_id?: string | null;
  has_never_stop_drug: boolean;
}

export interface OrganLoadProfile {
  organs: OrganSystemConvergenceItem[];
  elevated_count: number;
  patient_headline_es: string;
  caregiver_headline_es: string;
  clinical_headline_es: string;
  no_samd_notice_es: string;
}

export interface OrganConvergenceShift {
  organ_id: OrganSystemId;
  label_es: string;
  band_before: OrganConvergenceBand;
  band_after: OrganConvergenceBand;
  direction: "improved" | "unchanged" | "worsened" | "tradeoff_caution";
  clearance_count_before: number;
  clearance_count_after: number;
  caution_count_before: number;
  caution_count_after: number;
  added_drugs_es: string[];
  removed_drugs_es: string[];
  summary_es: string;
}

export interface ExternalConditionAlternativeLineInput {
  line_id: string;
  line_tier: "1L" | "1L_alt" | "2L" | "enabler" | "3L" | "bridge_monitor";
  line_label_es: string;
  required_inns_en: string[];
  replaces_inns_en?: string[];
  guideline_citation_es?: string;
  evidence_grade_es?: string;
  is_enabler_addon?: boolean;
  monitoring_thresholds_es?: string[];
}

export interface RegimenOptimizeRequest extends AnalyzeRequest {
  active_disease_codes?: string[];
  excluded_candidate_inns?: string[];
  selected_problem_options?: Record<string, string>;
  local_formulary_overlay?: LocalFormularyOverlayInput | null;
  cima_shortage_inns?: string[];
  external_condition_lines?: ExternalConditionAlternativeLineInput[];
  drug_combo_origins?: Record<string, string>;
  decision_lens?: ClinicalLensId;
  clinician_anchor_inns?: string[];
}

export interface ExcludedCandidateItem {
  inn_en: string;
  display_es: string;
}

export interface SimulatedAlertCounts {
  total_risk_score: number;
  major_ddi: number;
  moderate_ddi: number;
  phenoconversions: number;
  pgx_actionable: number;
  allergies: number;
  duplications: number;
  organ_contra: number;
  hospital_4axis_critical: number;
  hospital_4axis_major: number;
  hospital_4axis_moderate?: number;
  acb_total: number;
}

export interface SimulatedReplacementOption {
  option_id: string;
  action_type: OptimizerActionKind;
  source_drug_inn_en: string;
  source_drug_es: string;
  replacement_drug_inn_en?: string | null;
  replacement_drug_es?: string | null;
  title_es: string;
  suitability_tier: "optimal" | "good_with_monitoring" | "partial_improvement" | "not_recommended";
  suitability_badge_es: string;
  resolution_rung?: number;
  resolution_status?: "eliminated" | "mitigated_by_protocol" | "monitored_anchor";
  rescue_kind?: RescueKindCode | null;
  epistemic_layer?: EpistemicLayerCode;
  confirmed_formulation_code?: ConfirmedFormulationCode | null;
  monitoring_thresholds_es?: string[];
  organ_shift_status?: OrganShiftStatus;
  organ_shift_warnings_es?: string[];
  organ_shifts?: OrganConvergenceShift[];
  suggested_resume_days?: number | null;
  risk_reduction_pct: number;
  alerts_before: SimulatedAlertCounts;
  alerts_after: SimulatedAlertCounts;
  resolves_alerts_es: string[];
  remaining_or_new_alerts_es: string[];
  mechanism_basis_es: string;
  mbe_guideline_basis_es: string;
  mbe_evidence_grade_es?: string | null;
  pgx_basis_es?: string | null;
  support_pillar_tags?: string[];
  patient_state_fit_es: string;
  local_formulary_note_es: string;
  suggested_timing_note_es?: string | null;
  monitoring_labs_es: string[];
  official_sources_es: string;
  evidence_pyramid_level?: EvidencePyramidLevel;
  evidence_pyramid_rank?: 1 | 2 | 3 | 4;
  evidence_pyramid_label_es?: string;
  bap_evidence_weight_label_es?: string;
  bap_viability_band_es?: string;
  is_bap_recommended?: boolean;
  bap_rationale_es?: string;
  risk_profile_delta?: ClinicalRiskProfileDelta | null;
  is_mbe_standard_reference?: boolean;
  pareto_frontier_rank?: number;
  winning_lens_ids?: ClinicalLensId[];
  minimax_regret_band?: MinimaxRegretBand;
  lens_advantage_tags_es?: string[];
  mechanistic_footprint_es?: string;
  smpc_tolerability_badge_es?: string | null;
  transition_pk_protocol?: TransitionPkProtocol | null;
  escalation_source?: MbeEscalationSourceKind | null;
  escalation_line_tier?: string | null;
}

export interface AlertDrugOptimizationGroup {
  drug_inn_en: string;
  drug_inn_es: string;
  input_query: string;
  therapeutic_function_es: string;
  declared_indication_es?: string | null;
  anchor_protection_tier: AnchorProtectionTier;
  anchor_protection_note_es: string;
  anchor_source?: AnchorSourceKind;
  anchor_evidence_rationale_es?: string;
  anchor_evidence_citation_es?: string;
  anchor_evidence_level?: EvidencePyramidLevel | null;
  conflict_score: number;
  conflict_degree: number;
  is_conflict_hub: boolean;
  active_alert_summaries_es: string[];
  options: SimulatedReplacementOption[];
  extended_viable_options?: SimulatedReplacementOption[];
  total_viable_count?: number;
}

export interface TherapeuticDomainCluster {
  domain_id: string;
  label_es: string;
  color_token: string;
  drug_inns_en: string[];
}

export interface ConflictGraphNode {
  node_id: string;
  node_kind: "drug" | "patient_state" | "disease_context" | "syndrome_hyperedge";
  label_es: string;
  sublabel_es: string;
  inn_en?: string | null;
  severity: "critical" | "major" | "moderate" | "clear";
  conflict_score: number;
  conflict_degree: number;
  anchor_protection_tier?: AnchorProtectionTier | null;
  anchor_source?: AnchorSourceKind;
  anchor_evidence_rationale_es?: string;
  anchor_evidence_citation_es?: string;
  anchor_evidence_level?: EvidencePyramidLevel | null;
  is_conflict_hub: boolean;
  domain_id?: string | null;
  domain_label_es?: string | null;
  domain_color?: string | null;
  organ_roles?: Record<string, OrganDrugRoleKind>;
}

export interface ConflictGraphEdge {
  edge_id: string;
  source_id: string;
  target_id: string;
  edge_kind: ConflictEdgeKind;
  severity: "critical" | "major" | "moderate";
  label_es: string;
  mechanism_es: string;
  problem_id?: string | null;
}

export interface GraphResolutionStep {
  option_id: string;
  action_type: OptimizerActionKind;
  source_drug_inn_en: string;
  source_drug_es: string;
  replacement_drug_inn_en?: string | null;
  replacement_drug_es?: string | null;
  summary_es: string;
  mechanism_basis_es: string;
  mbe_basis_es: string;
  pgx_basis_es?: string | null;
  support_pillar_tags?: string[];
  suggested_timing_note_es?: string | null;
  monitoring_labs_es?: string[];
  suggested_resume_days?: number | null;
  resolution_rung?: number;
  resolution_status?: "eliminated" | "mitigated_by_protocol" | "monitored_anchor";
  rescue_kind?: RescueKindCode | null;
  epistemic_layer?: EpistemicLayerCode;
  confirmed_formulation_code?: ConfirmedFormulationCode | null;
  monitoring_thresholds_es?: string[];
  organ_shift_status?: OrganShiftStatus;
  organ_shift_warnings_es?: string[];
  evidence_pyramid_level?: EvidencePyramidLevel;
  evidence_pyramid_rank?: 1 | 2 | 3 | 4;
  evidence_pyramid_label_es?: string;
  is_bap_recommended?: boolean;
  transition_pk_protocol?: TransitionPkProtocol | null;
}

export interface GraphOptimizationPath {
  path_id: string;
  strategy_kind: "minimal_hub_change" | "combined_optimal" | "conservative_adjust";
  title_es: string;
  rationale_es: string;
  changes_count: number;
  anchors_preserved: boolean;
  alerts_before: SimulatedAlertCounts;
  alerts_after: SimulatedAlertCounts;
  risk_reduction_pct: number;
  resolved_edge_ids: string[];
  mitigated_edge_ids?: string[];
  monitored_anchor_edge_ids?: string[];
  remaining_edge_ids: string[];
  steps: GraphResolutionStep[];
  residual_notes_es: string[];
  organ_shifts?: OrganConvergenceShift[];
  pruned_redundant_steps_count?: number;
}

export interface ConflictGraphPayload {
  active_alert_drug_count: number;
  hub_drug_inns_en: string[];
  nodes: ConflictGraphNode[];
  edges: ConflictGraphEdge[];
  optimal_paths: GraphOptimizationPath[];
  therapeutic_domains?: TherapeuticDomainCluster[];
  graph_summary_es: string;
}

export type ConfidenceTierLevel =
  | "level_1_guideline_mbe"
  | "level_2_family_local"
  | "level_3_irreducible_mus";

export type LocalAvailabilityLevelCode =
  | "public_formulary_universal"
  | "public_formulary_prior_auth"
  | "hospital_restricted"
  | "market_retail_private"
  | "high_cost_special_program"
  | "supply_shortage_active"
  | "not_available";

export interface LocalFormularyOverlayInput {
  unavailable_inns: string[];
  preferred_inns: string[];
  stocked_inns?: string[];
  stock_mode?: "open_overlay" | "preferred_overlay" | "strict_arsenal_whitelist";
  institution_label_es?: string | null;
  formulary_version?: string | null;
  stock_snapshot_iso?: string | null;
}

export interface MusConstraintItem {
  constraint_id: string;
  category_code: "H1" | "H2" | "H3" | "H4" | "H5" | "H6" | "H7";
  label_es: string;
  explanation_es: string;
  involved_drugs_es: string[];
}

export interface McsRepairLever {
  lever_id: string;
  relaxes_constraint_id: string;
  action_label_es: string;
  unlocks_hint_es: string;
  requires_specialist: boolean;
}

export interface QuickXplainMusCertificate {
  problem_id: string;
  is_unsatisfiable: boolean;
  mus_constraints: MusConstraintItem[];
  mcs_levers: McsRepairLever[];
  headline_es: string;
  solver_runtime_ms: number;
}

export interface Level2FamilyLocalCandidate {
  inn_en: string;
  display_es: string;
  family_id: string;
  family_label_es: string;
  is_cross_family_bridge: boolean;
  bridge_rationale_es?: string | null;
  conservation_band_es: string;
  availability_level: LocalAvailabilityLevelCode;
  availability_badge_es: string;
  route_class_es: string;
  setting_compatible: boolean;
  formulation_note_es?: string | null;
  is_cima_shortage: boolean;
  alerts_after: SimulatedAlertCounts;
  risk_reduction_pct: number;
  resolves_alerts_es: string[];
  remaining_or_new_alerts_es: string[];
  non_guideline_notice_es: string;
  smpc_verification_note_es: string;
  epistemic_layer: "E2_MECHANISTIC";
}

export interface ThreeCornerParetoResolution {
  corner_a_ideal_guideline_es: string;
  corner_a_management_path_es: string;
  corner_b_local_family_candidate?: Level2FamilyLocalCandidate | null;
  corner_b_summary_es: string;
  corner_c_irreducible_protocol_es: string;
  corner_c_specialist_referral_es: string;
}

export interface ProblemResolutionOption {
  option_id: string;
  action_type: OptimizerActionKind;
  resolution_rung: number;
  resolution_status: "eliminated" | "mitigated_by_protocol" | "monitored_anchor";
  source_drug_inn_en: string;
  source_drug_es: string;
  replacement_drug_inn_en?: string | null;
  replacement_drug_es?: string | null;
  title_es: string;
  suitability_tier: "optimal" | "good_with_monitoring" | "partial_improvement" | "not_recommended";
  suitability_badge_es: string;
  preserves_protected_anchors: boolean;
  is_default_selected: boolean;
  resolves_problem_ids: string[];
  auto_resolves_sibling_problem_ids: string[];
  persisting_or_new_conflict_titles_es: string[];
  organ_shift_status: OrganShiftStatus;
  organ_shift_warnings_es: string[];
  organ_shifts: OrganConvergenceShift[];
  mechanism_basis_es: string;
  mbe_guideline_basis_es: string;
  mbe_evidence_grade_es?: string | null;
  pgx_basis_es?: string | null;
  support_pillar_tags: string[];
  patient_state_fit_es: string;
  suggested_timing_note_es?: string | null;
  suggested_resume_days?: number | null;
  monitoring_labs_es: string[];
  official_sources_es: string;
  rescue_kind?: RescueKindCode | null;
  epistemic_layer?: EpistemicLayerCode;
  audit_proof?: OptionAuditProof | null;
  local_access_badge_es?: string | null;
  monitoring_role?: "primary_plan" | "bridge_monitoring" | "anchor_surveillance" | null;
  monitoring_thresholds_es?: string[];
  confirmed_formulation_code?: ConfirmedFormulationCode | null;
  preserves_pathology_coverage?: boolean;
  pathology_coverage_warning_es?: string | null;
  confidence_level?: ConfidenceTierLevel;
  local_availability_level?: LocalAvailabilityLevelCode | null;
  evidence_pyramid_level?: EvidencePyramidLevel;
  evidence_pyramid_rank?: 1 | 2 | 3 | 4;
  evidence_pyramid_label_es?: string;
  bap_evidence_weight_label_es?: string;
  bap_viability_band_es?: string;
  is_bap_recommended?: boolean;
  bap_rationale_es?: string;
  risk_profile_delta?: ClinicalRiskProfileDelta | null;
  is_mbe_standard_reference?: boolean;
  pareto_frontier_rank?: number;
  winning_lens_ids?: ClinicalLensId[];
  minimax_regret_band?: MinimaxRegretBand;
  lens_advantage_tags_es?: string[];
  mechanistic_footprint_es?: string;
  smpc_tolerability_badge_es?: string | null;
  transition_pk_protocol?: TransitionPkProtocol | null;
  escalation_source?: MbeEscalationSourceKind | null;
  escalation_line_tier?: string | null;
}

export interface ConflictProblemItem {
  problem_id: string;
  problem_number: number;
  edge_kind: ConflictEdgeKind;
  severity: "critical" | "major" | "moderate";
  affected_organ_axis: string;
  affected_axis_label_es: string;
  is_hyperedge: boolean;
  graph_edge_ids: string[];
  involved_drug_inns_en: string[];
  involved_drugs_es: string[];
  patient_state_node_id?: string | null;
  patient_state_label_es?: string | null;
  title_es: string;
  mechanism_short_es: string;
  clinical_explanation_es: string;
  touches_protected_anchor: boolean;
  protected_anchor_inns_en: string[];
  resolvability:
    | "resolvable_modifiable"
    | "resolvable_non_swap_preferred"
    | "resolvable_specialist_caution"
    | "irreducible_anchor_monitoring"
    | "guideline_rescue_recommended"
    | "monitoring_alternatives_exhausted";
  resolvability_note_es: string;
  is_dead_end_rescued?: boolean;
  dead_end_reason_code?: DeadEndReasonCode | null;
  dead_end_banner_es?: string | null;
  target_mechanistic_profile?: TargetMechanisticProfile | null;
  linked_hub_drug_inn_en?: string | null;
  sibling_problem_ids: string[];
  recommended_option_id?: string | null;
  confidence_level?: ConfidenceTierLevel;
  mus_certificate?: QuickXplainMusCertificate | null;
  level2_family_fallback?: Level2FamilyLocalCandidate[];
  three_corner_pareto?: ThreeCornerParetoResolution | null;
  options: ProblemResolutionOption[];
  extended_viable_options?: ProblemResolutionOption[];
  total_viable_count?: number;
  active_lens_id?: ClinicalLensId;
  decision_geometry?: DecisionGeometryKind;
  lens_consensus_summary_es?: string;
  lens_winners_by_id?: Record<string, string>;
}

export interface GraphExplanationHighlight {
  highlight_kind:
    | "hub_leverage"
    | "protected_anchor"
    | "patient_state_constraint"
    | "syndrome_hyperedge";
  node_id: string;
  label_es: string;
  linked_problem_count: number;
  explanation_es: string;
}

export interface GraphExplanationBlock {
  headline_es: string;
  topology_summary_es: string;
  hub_leverage_explanation_es?: string | null;
  anchor_protection_explanation_es?: string | null;
  organ_vulnerability_guardrail_es?: string | null;
  highlights: GraphExplanationHighlight[];
  reading_guide_es: string;
}

export interface ProblemCoverageEntry {
  problem_id: string;
  problem_title_es: string;
  coverage_kind:
    | "resolved_by_direct_action"
    | "auto_resolved_by_sibling_action"
    | "mitigated_by_protocol"
    | "irreducible_anchor_monitoring"
    | "unassigned";
  resolved_by_option_id?: string | null;
  resolved_by_problem_id?: string | null;
  action_summary_es: string;
  monitoring_protocol_es: string[];
}

export interface CrossCandidateClash {
  clash_id: string;
  severity: "critical" | "major" | "moderate";
  clash_kind:
    | "new_ddi_between_candidates"
    | "same_class_or_exact_duplication"
    | "same_source_drug_conflicting_actions"
    | "vulnerable_organ_stack_shift";
  source_problem_ids: string[];
  clashing_option_ids: string[];
  involved_drugs_es: string[];
  title_es: string;
  explanation_es: string;
  suggested_repair_problem_id?: string | null;
  suggested_repair_option_ids: string[];
  suggested_repair_summary_es?: string | null;
}

export interface RedundantSelectionHint {
  redundant_option_id: string;
  problem_id: string;
  covered_by_option_id: string;
  message_es: string;
}

export interface FullResolutionBundle {
  bundle_id: string;
  is_custom_selection: boolean;
  verification_status:
    | "verified_100pct_clean"
    | "verified_with_anchor_monitoring"
    | "pathology_abandonment_risk"
    | "cross_candidate_conflict"
    | "incomplete_coverage";
  status_badge_es: string;
  summary_es: string;
  total_problems_count: number;
  problems_actively_resolved_count: number;
  problems_auto_resolved_cascade_count: number;
  problems_mitigated_count: number;
  problems_anchor_monitoring_count: number;
  problems_unresolved_count: number;
  minimal_steps_count: number;
  redundant_steps_pruned_count: number;
  anchors_preserved: boolean;
  organ_shift_status: OrganShiftStatus;
  organ_shift_summary_es?: string | null;
  organ_shifts: OrganConvergenceShift[];
  organ_load_after?: OrganLoadProfile | null;
  alerts_before: SimulatedAlertCounts;
  alerts_after: SimulatedAlertCounts;
  resolved_edge_ids: string[];
  mitigated_edge_ids: string[];
  monitored_anchor_edge_ids: string[];
  remaining_edge_ids: string[];
  steps: GraphResolutionStep[];
  problem_coverage: ProblemCoverageEntry[];
  anchor_monitoring_protocols_es: string[];
  cross_candidate_clashes: CrossCandidateClash[];
  redundant_selection_hints: RedundantSelectionHint[];
  resulting_regimen_inns_en: string[];
  resulting_regimen_display_es: string[];
  pathology_coverage_preserved?: boolean;
  abandoned_pathology_warnings_es?: string[];
  evidence_pyramid_counts?: Record<string, number>;
  bap_pyramid_summary_es?: string;
  risk_profile_delta?: ClinicalRiskProfileDelta | null;
  active_lens_id?: ClinicalLensId;
  active_lens_label_es?: string;
  pyramid_shift_vs_mbe_es?: string | null;
  adr_tolerability_after?: AdrTolerabilityClusterProfile | null;
}

export interface DisambiguationChoiceChip {
  choice_id: string;
  label_es: string;
  impact_hint_es: string;
  condition_id: ClinicalConditionCode;
  time_phase?: ConditionTimePhase;
}

export interface DisambiguationPromptItem {
  prompt_id: string;
  pivot_drug_inn_en: string;
  pivot_drug_es: string;
  question_es: string;
  has_hard_constraint_divergence: boolean;
  minimax_default_note_es: string;
  choices: DisambiguationChoiceChip[];
}

export interface PortfolioLineTransitionItem {
  condition_id: string;
  condition_label_es: string;
  line_id: string;
  line_tier: "1L" | "1L_alt" | "2L" | "enabler" | "3L" | "bridge_monitor";
  line_label_es: string;
  transition_kind:
    | "keep_line"
    | "atomic_multi_drug_switch"
    | "single_drug_switch"
    | "deescalate_regimen"
    | "add_enabler";
  from_inns_en: string[];
  to_inns_en: string[];
  from_display_es: string[];
  to_display_es: string[];
  guideline_citation_es: string;
  evidence_grade_es: string;
  local_access_tier_es: string;
  monitoring_thresholds_es: string[];
}

export interface PortfolioLineCandidate {
  portfolio_id: string;
  rank_label_es: string;
  pareto_frontier_rank: number;
  evidence_tier_summary_es: string;
  local_access_summary_es: string;
  pleiotropic_shared_inns_en: string[];
  transitions: PortfolioLineTransitionItem[];
  resulting_regimen_inns_en: string[];
  resulting_regimen_display_es: string[];
  alerts_before: SimulatedAlertCounts;
  alerts_after: SimulatedAlertCounts;
  risk_reduction_pct: number;
  epistemic_layer: EpistemicLayerCode;
}

export interface PortfolioOptimizationSummary {
  evaluated_problems_count: number;
  connected_components_count: number;
  solver_strategy: "branch_and_bound_exact" | "beam_search_deterministic";
  solver_runtime_ms: number;
  country_iso2: string;
  country_formulary_short: string;
  minimax_safe_note_es?: string | null;
  external_lines_evaluated_count?: number;
  portfolios: PortfolioLineCandidate[];
}

export type MbeEscalationSourceKind =
  | "pascal_clinico_bridge"
  | "internal_mbe_guideline"
  | "curated_domain_ladder";

export type MbeEscalationItemStatus =
  | "promoted_to_graph"
  | "available_in_portfolio"
  | "vetoed_by_safety_gate";

export interface MbeEscalationSummaryItem {
  escalation_id: string;
  source_kind: MbeEscalationSourceKind;
  status: MbeEscalationItemStatus;
  line_tier: string;
  title_es: string;
  from_inns_en: string[];
  from_display_es: string[];
  to_inns_en: string[];
  to_display_es: string[];
  guideline_citation_es: string;
  evidence_grade_es: string;
  safety_note_es: string;
}

export interface MbeEscalationLayerSummary {
  activated: boolean;
  external_bridge_lines_received: number;
  external_bridge_lines_promoted_to_graph: number;
  internal_mbe_escalations_promoted: number;
  matched_guideline_ids: string[];
  available_escalation_items: MbeEscalationSummaryItem[];
  headline_es: string;
}

export interface SuppressedCandidateTraceItem {
  source_inn_en: string;
  candidate_inn_en: string;
  candidate_display_es: string;
  origin_lane:
    | "level_0_direct"
    | "pgx_cpic_switch"
    | "level_1_rescue"
    | "level_1_portfolio"
    | "level_2_family_local";
  veto_gate_codes: string[];
  rule_id?: string | null;
  reason_es: string;
  source_citation_es: string;
}

export interface RegimenOptimizeResponse {
  lang: "es" | "en" | "pt";
  alert_drug_count: number;
  show_conflict_graph: boolean;
  inferred_disease_codes: string[];
  active_disease_labels_es: string[];
  resolved_condition_codes?: ClinicalConditionCode[];
  active_condition_labels_es?: string[];
  excluded_candidates?: ExcludedCandidateItem[];
  suppressed_candidates_trace?: SuppressedCandidateTraceItem[];
  patient_state_tags_es: string[];
  baseline_alerts: SimulatedAlertCounts;
  headline_es: string;
  drug_groups: AlertDrugOptimizationGroup[];
  conflict_graph?: ConflictGraphPayload | null;
  organ_load_before?: OrganLoadProfile | null;
  conflict_problems?: ConflictProblemItem[];
  graph_explanation?: GraphExplanationBlock | null;
  default_full_bundle?: FullResolutionBundle | null;
  custom_verified_bundle?: FullResolutionBundle | null;
  disambiguation_prompts?: DisambiguationPromptItem[];
  portfolio_optimization?: PortfolioOptimizationSummary | null;
  cima_shortage_warnings_es?: string[];
  local_formulary_overlay_active?: boolean;
  mus_dead_end_count?: number;
  external_condition_lines_count?: number;
  active_lens_id?: ClinicalLensId;
  available_lenses?: ClinicalLensDescriptor[];
  adr_tolerability_before?: AdrTolerabilityClusterProfile | null;
  clinician_anchor_inns?: string[];
  mbe_escalation_layer?: MbeEscalationLayerSummary | null;
  no_samd_notice_es: string;
}

export type PlanBatchRegimenMutation =
  | { kind: "swap"; replaceDrugName: string; addDrugName: string; targetInnEn?: string }
  | { kind: "pause"; drugName: string; resumeDays?: number | null; targetInnEn?: string }
  | { kind: "deprescribe"; drugName: string; targetInnEn?: string }
  | { kind: "add"; addDrugName: string }
  | { kind: "confirm_formulation"; drugName: string; formulation: ConfirmedFormulationCode };

export type PrintSafetyAuditStatus =
  | "passed_clean"
  | "passed_with_documented_monitoring"
  | "passed_with_cautions"
  | "persisting_alerts";

export interface PrintAuditAlertItem {
  id: string;
  severity: "critical" | "major" | "moderate";
  category_label_es: string;
  drugs_label_es: string;
  title_es: string;
  action_note_es: string;
  documented_decision_label_es?: string;
  documented_decision_grade_es?: string;
  documented_monitoring_cues_es?: string[];
}

export interface PrintSafetyAudit {
  status: PrintSafetyAuditStatus;
  audit_source: "live_final_reanalysis" | "local_snapshot_fallback";
  verified_at_es: string;
  template_mode: PrintTemplateMode;
  evaluated_active_drugs_es: string[];
  stopped_or_paused_drugs_es: string[];
  headline_es: string;
  summary_es: string;
  blocking_items: PrintAuditAlertItem[];
  documented_anchor_items: PrintAuditAlertItem[];
  caution_items: PrintAuditAlertItem[];
  clinician_ack_note_es?: string;
  no_samd_footer_es: string;
}
