"""Pydantic v2 schemas for the 6-Dimension Query & Action Cube (Engine v3.1)."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field

PlatformType = Literal[
    "DTC_ARRAY_RAW",
    "NGS_PANEL",
    "WES",
    "WGS_30X_SHORT",
    "LONG_READ_HIFI",
    "NO_TEST",
]

LabGrade = Literal["CLIA_CAP_CLINICAL", "DTC_OR_RESEARCH"]
AcquisitionMode = Literal["PREEXISTING_IN_HAND", "DE_NOVO_ORDER"]

EpistemicState = Literal[
    "ACTIONABLE_CONFIRMED",
    "ACTIONABLE_PROVISIONAL_CONFIRM",
    "MODIFIER_CALIBRATED",
    "ABSTAIN_DEFER_ORTHOGONAL",
    "NEGATIVE_COMPLETE",
    "INDETERMINATE_BLIND_SPOT",
    "SUPPRESSED_NON_ACTIONABLE",
    "VAULTED_CONDITIONAL",
    "VUS_UNCERTAIN_MONITOR",
]

ProvSubtype = Literal[
    "NONE",
    "PROV_PRECAUTIONARY_HOLD_ALLOWED",
    "PROV_NO_IRREVERSIBLE_ACTION",
    "PROV_HIGH_FP_RARE_ARRAY",
]

NextExamModality = Literal[
    "none",
    "sanger",
    "ngs_panel",
    "qpcr_pgx",
    "hla_typing",
    "mlpa_ddpcr",
    "tp_pcr",
    "long_read",
    "wes",
    "wgs_30x",
    "biochemistry_imaging",
]

AlertTier = Literal[
    "TIER_0_STAT",
    "TIER_1_SHORT_TERM",
    "TIER_2_PASSPORT",
    "TIER_3_MONITOR",
    "TIER_4_SUPPRESSED",
]

AudienceLens = Literal[
    "PATIENT_PLAIN",
    "CAREGIVER_PROXY",
    "GP_PRIMARY_CARE_1PAGE",
    "SPECIALIST_LONGITUDINAL_PASSPORT",
]

CompetingMortalityTier = Literal[
    "STANDARD",
    "MODERATE_COMORBID",
    "LIMITED_OS_P_LT50_TTB",
    "PALLIATIVE_EOL",
]

ChildPughClass = Literal["NONE", "A", "B", "C"]

TriggerType = Literal[
    "PREEMPTIVE",
    "NEW_RX",
    "CHRONIC_RX",
    "PLANNED_SURGERY_CHEMO",
    "ACUTE_DX",
    "REPRODUCTIVE",
    "CASCADE",
]

ClinicalUtilityGrade = Literal[
    "UTIL_OPTIMO",
    "UTIL",
    "PARCIAL_TRIAGE",
    "NO_UTIL",
]


# ------------------------- Input Schemas -------------------------


class AssayInput(BaseModel):
    platform: PlatformType = "DTC_ARRAY_RAW"
    lab_grade: LabGrade = "DTC_OR_RESEARCH"
    acquisition_mode: AcquisitionMode = "PREEXISTING_IN_HAND"
    manifest_custom_probes: list[str] = Field(
        default_factory=list,
        description="Custom probes verified present in assay manifest (e.g. APOE_rs429358, NUDT15*3, MT-RNR1_m1555AG).",
    )
    has_idat: bool = False
    has_physical_phasing: bool = False
    specialized_callers: list[str] = Field(
        default_factory=list,
        description="Validated specialized bioinformatics callers declared on WGS short-read (e.g. CYP2D6_CALLER, HLA_CALLER, STR_EXPANSION_CALLER, SMN1_CALLER, MTDNA_CALLER, CNV_SV_CALLER).",
    )


class PatientContextInput(BaseModel):
    age: int = Field(ge=0, le=120)
    sex: Literal["F", "M"]
    postmenopausal: Optional[bool] = None
    ancestry_weights: dict[str, float] = Field(
        default_factory=lambda: {"EUR": 1.0},
        description="Proportions across {EUR, AMR, AFR, EAS, SAS, MENA}.",
    )
    bmi: Optional[float] = Field(default=None, ge=10.0, le=80.0)
    weight_kg: Optional[float] = Field(default=None, ge=15.0, le=300.0)
    heart_rate_bpm: Optional[int] = Field(default=None, ge=25, le=220)
    prior_stroke: bool = False
    family_history_premature: list[str] = Field(
        default_factory=list,
        description="Premature family history tags (e.g. CAD_PREMATURE, BREAST_FH, HBOC, LYNCH).",
    )
    established_diagnoses: list[str] = Field(
        default_factory=list,
        description="Established diagnoses (e.g. CAD, T2D, BREAST_CANCER, CRC, AF, FA_VALVULAR, FA_NO_VALVULAR, AD_AMYLOID_POS, CKD_STAGE_4, LUNG_CANCER_MET, GOUT_ACTIVE, EPILEPSY, CROHN, MDD).",
    )
    preclinical_early_states: list[str] = Field(
        default_factory=list,
        description="Preclinical/early states exempt from ESTABLISHED_DISEASE_OVERRIDE (e.g. PREDIABETES, CKD_STAGE_1, CKD_STAGE_2, PROTEINURIA).",
    )
    competing_mortality_tier: CompetingMortalityTier = "STANDARD"
    child_pugh: ChildPughClass = "NONE"
    egfr: Optional[float] = Field(default=None, ge=1.0, le=160.0)
    crp_mg_l: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    labs: dict[str, float] = Field(
        default_factory=dict,
        description="Orthogonal clinical labs (lpa_mg_dl, ldl_mg_dl, ferritin_ng_ml, tsat_pct, prevent_10y_pct, hba1c_pct, uacr_mg_g).",
    )
    breast_density_birads: Optional[Literal["A", "B", "C", "D"]] = None
    planned_surgery: bool = False
    active_oncology: bool = False
    valvular_af: bool = False


class ExposureInput(BaseModel):
    trigger_type: TriggerType = "PREEMPTIVE"
    active_drugs: list[str] = Field(default_factory=list)
    planned_drugs: list[str] = Field(default_factory=list)
    chronic_tolerated_drugs: list[str] = Field(default_factory=list)
    alcohol_use: Literal["NONE", "SOCIAL", "HEAVY"] = "NONE"


class GenomicVariantInput(BaseModel):
    gene: str
    variant: str = ""
    diplotype: Optional[str] = None
    genotype: Optional[str] = None
    branch_hint: Optional[
        Literal[
            "MONOGENIC_HIGH",
            "MONOGENIC_MOD",
            "PGX_GERMLINE",
            "ETIOLOGIC_MOD",
            "TRAIT_NOISE",
        ]
    ] = None
    is_negative_report: bool = False
    dp: Optional[int] = None
    gq: Optional[int] = None
    vaf: Optional[float] = None
    mq: Optional[float] = None
    filter_pass: Optional[bool] = None
    qc_flags: list[str] = Field(default_factory=list)
    strand_status: Optional[str] = None
    af_global: Optional[float] = None
    af_pop_matched: Optional[float] = None
    format_ps_phased: Optional[bool] = None
    phase_block_id: Optional[str] = None
    imputation_r2: Optional[float] = None
    hla_posterior_prob: Optional[float] = None
    homoplasmic_alt: Optional[bool] = None
    probed_directly: Optional[bool] = None
    cis_rescue_variant: Optional[str] = None
    rs887829_tt_cue: bool = False
    clinical_classification: Literal["P_LP", "VUS", "B_LB"] = "P_LP"
    zygosity: Optional[Literal["HET", "HOM", "HEMI", "COMPOUND_HET", "UNKNOWN"]] = None
    variant_mechanism: Optional[str] = None
    assay_override: Optional[AssayInput] = None
    assay_scope: Literal["full_gene", "single_site_sanger", "targeted_panel", "dtc_probe"] = "full_gene"
    rsid: Optional[str] = None
    hgvs_c: Optional[str] = None
    hgvs_p: Optional[str] = None
    chrom_pos: Optional[str] = None
    build: Optional[str] = None
    clinvar_id: Optional[str] = None
    source_label: Optional[str] = None


class PRSInput(BaseModel):
    domain: str = Field(
        description="CAD, BREAST, PROSTATE_BARCODE1, PROSTATE_MULTI, CRC, T2D, CKD, AF, PRS_MDD, PRS_SCZ, PRS_AD_NON_APOE"
    )
    percentile: float = Field(ge=0.1, le=99.9)
    z_score: Optional[float] = None
    p_base_10y_override_pct: Optional[float] = None
    has_6q25_protective: bool = False
    protective_6q25_allele_count: Optional[int] = Field(default=None, ge=0, le=2)
    prs_training_ancestry: Literal["MULTI_ANCESTRY", "EUR_ONLY_LEGACY"] = "MULTI_ANCESTRY"
    risk_calculator: Literal["PCE", "PREVENT", "SCORE2"] = "PCE"
    assay_override: Optional[AssayInput] = None


class CubeQueryRequest(BaseModel):
    case_id: Optional[str] = Field(
        default=None,
        description="Opaque non-PHI synthetic identifier (never store PII).",
    )
    assay: AssayInput = Field(default_factory=AssayInput)
    patient: PatientContextInput
    exposures: ExposureInput = Field(default_factory=ExposureInput)
    variants: list[GenomicVariantInput] = Field(default_factory=list)
    prs_inputs: list[PRSInput] = Field(default_factory=list)
    audience: AudienceLens = "PATIENT_PLAIN"
    vault_unlock_context: bool = False


# ------------------------- Canonical Cube Cell Outputs -------------------------


class CubeCoordinates(BaseModel):
    d1_assay_credibility: str
    d2_patient_context: str
    d3_domain_finding: str
    d4_exposure_trigger: str
    d5_horizon_urgency: str
    d6_audience: AudienceLens


class CredibilityVerdict(BaseModel):
    tier: Literal[1, 2, 3, 4, 5]
    score_0_100: int = Field(ge=0, le=100)
    qualitative_band: str = ""
    label: str
    epistemic_state: EpistemicState
    prov_subtype: ProvSubtype = "NONE"
    ppv_statement: str
    npv_statement: str
    declared_limits: list[str] = Field(default_factory=list)
    subcodes: list[str] = Field(default_factory=list)


class NextExamRecommendation(BaseModel):
    modality: NextExamModality
    title: str
    urgency: Literal["STAT_24_72H", "SHORT_TERM_1_4W", "ROUTINE", "NONE"]
    cost_usd: str
    tat: str
    rationale: str
    what_not_to_order: list[str] = Field(default_factory=list)


class MeaningBlock(BaseModel):
    what_it_means_yes: str
    what_it_does_not_mean_no: str
    relevance_now_vs_future: str
    absolute_risk_pct: Optional[float] = None
    uncertainty_ci_90_pct: Optional[list[float]] = None
    natural_frequency_per_100: Optional[str] = None
    baseline_risk_pct: Optional[float] = None
    with_action_risk_pct: Optional[float] = None
    evidence_citations: list[str] = Field(default_factory=list)


class DailyModifiableActionsBlock(BaseModel):
    layer: str
    rrr_pct: Optional[int] = None
    nnt_text: Optional[str] = None
    routine_actions: list[str] = Field(default_factory=list)
    non_substitution_guardrail: str
    red_flags: list[str] = Field(default_factory=list)
    anti_hype_validated: bool = True


class ClinicianHandoverBlock(BaseModel):
    gp_zone: Literal[
        "ZONE_1_ACT_TODAY_STAT",
        "ZONE_2_CONFIRMATORY_ORDER",
        "ZONE_3_RISK_CALENDAR_CASCADE",
        "ZONE_4_NO_ACTION_NOISE_SCRIPT",
    ]
    one_line_clinical_action: str
    alternatives: list[str] = Field(default_factory=list)
    cascade_family_letter_indicated: bool = False
    gp_15sec_noise_script: Optional[str] = None
    passport_badge: Optional[str] = None
    vaulted_conditional: bool = False


class CubeActionCell(BaseModel):
    cell_id: str
    gene_or_domain: str
    branch: str
    alert_tier: AlertTier
    coordinates: CubeCoordinates
    credibility_verdict: CredibilityVerdict
    next_exam_recommendation: NextExamRecommendation
    meaning_block: MeaningBlock
    daily_modifiable_actions: DailyModifiableActionsBlock
    clinician_handover_block: ClinicianHandoverBlock
    provenance_detail: dict[str, Any] = Field(default_factory=dict)


class ConsolidatedCliaOrder(BaseModel):
    recommended: bool
    urgency: Literal["STAT_24_72H", "SHORT_TERM_1_4W", "ROUTINE", "NONE"]
    modalities: list[NextExamModality] = Field(default_factory=list)
    targets: list[str] = Field(default_factory=list)
    empirical_safe_bridge: list[str] = Field(default_factory=list)
    what_not_to_order: list[str] = Field(default_factory=list)
    rationale: str


class CubeSliceResponse(BaseModel):
    engine_version: str = "3.2.0"
    kb_version: str
    kb_bundle_sha256: str
    phi_storage_policy: str = "0_PERCENT_PHI_STATELESS_RAM"
    no_samd_disclaimer: str = (
        "Herramienta informativa de apoyo clínico y educación basada en guías públicas "
        "(CPIC/DPWG/ACMG/ESC/ACC-AHA/CanRisk/EASL/KDIGO). No constituye diagnóstico autónomo "
        "ni sustituye la indicación de un profesional de la salud."
    )
    dominant_ancestry: str
    ancestry_weights_normalized: dict[str, float]
    prs_engine_selected: str
    overall_utility_grade: ClinicalUtilityGrade
    top_alert_tier: AlertTier
    cells: list[CubeActionCell] = Field(default_factory=list)
    active_hard_stops: list[str] = Field(default_factory=list)
    consolidated_clia_order: ConsolidatedCliaOrder
    blind_spots_summary: list[str] = Field(default_factory=list)
    suppressed_noise_summary: list[str] = Field(default_factory=list)
    orthogonal_overrides: list[str] = Field(default_factory=list)
    phenoconversion_matrix: list[dict[str, Any]] = Field(default_factory=list)
    vus_reclassification_items: list[dict[str, Any]] = Field(default_factory=list)
    rendered_view: dict[str, Any] = Field(default_factory=dict)


# ------------------------- Capa 0 Triage Decision -------------------------


class TriageDecisionRequest(BaseModel):
    acquisition_mode: AcquisitionMode
    has_preexisting_dtc_file: bool = False
    age: int = Field(ge=0, le=120)
    ancestry_weights: dict[str, float] = Field(default_factory=lambda: {"EUR": 1.0})
    urgent_rx_or_surgery_lt14d: bool = False
    active_oncology: bool = False
    multimorbid_elderly: bool = False
    wants_comprehensive_prevention: bool = False
    suspected_monogenic_or_premature_fh: bool = False
    budget_constrained_eur: bool = False


class TriageDecisionResponse(BaseModel):
    recommended_strategy: str
    allow_dtc_ingestion: bool
    prohibit_de_novo_dtc: bool
    recommended_modalities: list[NextExamModality]
    empirical_bridge_advice: str
    rationale: str
    what_not_to_order: list[str]


# ------------------------- Passport Export -------------------------


class PassportExportRequest(BaseModel):
    cube_query: CubeQueryRequest
    include_fhir_bundle: bool = True
    unlock_vault_with_clinician_pin: bool = False
    patient_pseudonym: str = Field(
        default="ANON-PATIENT",
        description="Opaque non-PHI pseudonym for offline card label (never full name/DNI).",
    )


class PassportExportResponse(BaseModel):
    engine_version: str = "3.2.0"
    kb_version: str
    qr_payload_encoded: str
    qr_payload_bytes: int
    qr_within_1800_byte_limit: bool
    emergency_banners: list[str] = Field(default_factory=list)
    vaulted_findings_locked: list[str] = Field(default_factory=list)
    compact_payload_preview: dict[str, Any] = Field(default_factory=dict)
    fhir_r4_ips_lac_bundle: Optional[dict[str, Any]] = None
