import re
from typing import Annotated, Literal
from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator


AgeBand = Literal["0-17", "18-39", "40-64", "65-79", "80+"]
SupportedLang = Literal["es", "en", "pt"]
PediatricSubBand = Literal["0-2", "3-5", "6-11", "12-17"]
SexOption = Literal["unspecified", "female", "male"]
PregnancyTrimester = Literal["unspecified", "t1", "t2", "t3"]
VigilanceLevel = Literal["priority", "moderate", "standard", "incomplete"]
SeverityLevel = Literal["major", "moderate", "minor"]
PhenotypeCode = Literal["PM", "IM", "NM", "RM", "UM", "POS", "NEG", "HIGH"]
RenalStatus = Literal["normal", "moderate_ckd", "severe_ckd", "unspecified"]
HepaticStatus = Literal["normal", "impaired", "unspecified"]
CareSetting = Literal["outpatient", "outpatient_complex", "emergency_ed", "hospital_ward", "icu"]
CareGoal = Literal["standard", "comfort_palliative_let"]
RenalContext = Literal[
    "none",
    "aki_unstable",
    "hemodialysis",
    "peritoneal_dialysis",
    "crrt",
    "arc_hyperfiltration",
]
HepaticChildPugh = Literal[
    "none",
    "child_a",
    "child_b",
    "child_c",
    "acute_cholestatic",
]
MetabolicFlag = Literal[
    "hypokalemia",
    "hyperkalemia",
    "hyponatremia",
    "hypomagnesemia",
    "hyperglycemia_dka",
    "hypoglycemia_risk",
    "metabolic_acidosis",
    "baseline_qtc_prolonged",
    "obesity_severe",
]
NutritionalFlag = Literal[
    "hypoalbuminemia_malnutrition",
    "enteral_tube_sng_peg",
    "parenteral_nutrition_tpn",
    "npo_fasting",
    "refeeding_risk",
    "dysphagia",
]
TreatmentDuration = Literal["short_course", "chronic"]
ExposureTag = Literal[
    "alcohol",
    "grapefruit",
    "st_johns_wort",
    "dairy_supplements",
    "sedative_herbs",
    "bleeding_supplements",
    "potassium_salt",
    "cbd",
    "smoking",
    "energy_drinks_caffeine",
    "vaping_nicotine",
]
ViewRole = Literal["patient", "caregiver", "professional"]
DiscontinuationClass = Literal[
    "never_stop_abruptly",
    "complete_full_course",
    "md_guided_pause_possible",
    "symptom_driven_prn",
]
ActionabilityTier = Literal[
    "avoid_modify",
    "adjust_monitor",
    "pgx_population_context",
    "reference_only",
]
ResolutionOwner = Literal["prescriber", "pharmacist", "shared"]
InteractionContext = Literal["new_vs_chronic", "new_vs_new", "chronic_vs_chronic", "unspecified"]
SymptomTriageTier = Literal["urgent_er", "call_clinic_48h", "expected_home"]
ScheduleSlotId = Literal[
    "fasting_early",
    "before_breakfast",
    "with_breakfast",
    "midday",
    "with_dinner",
    "bedtime",
    "weekly_fixed",
    "single_dose",
    "prn_as_needed",
    "hold_confirm",
]
TreatmentStage = Literal["to_start", "starting_weeks", "chronic_months", "prn_otc", "paused_md"]
TherapeuticGoal = Literal[
    "cure",
    "control_symptoms",
    "prevent_silent",
    "protect_other_drug",
    "replace_regulate",
]
HorizonClass = Literal[
    "short_course_fixed",
    "review_after_weeks",
    "chronic_maintenance",
    "prn_minimal",
]
OrderPurpose = Literal["safety", "efficacy"]
PrmCategory = Literal["need", "effectiveness", "safety"]
AllergyTag = Literal[
    "penicillin_betalactam",
    "sulfonamide",
    "nsaid_aspirin",
    "macrolides",
    "fluoroquinolones",
    "opioids",
    "ace_inhibitors",
    "statins",
    "iodine_contrast",
    "latex",
]
ExcipientTag = Literal["lactose", "gluten", "sulfites"]
PrescriptionSource = Literal["prescribed_md", "pharmacy_suggested", "self_or_other"]
CompanionMood = Literal["calm", "attentive", "guardian"]
ProductCategory = Literal["medication", "supplement"]
SupplementSubtype = Literal["vitamin", "mineral", "herbal", "nutraceutical"]

SafeMedicationStr = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=2,
        max_length=140,
        pattern=r"^[\w\s\-–—·./+(),;:'’%&µ\[\]áéíóúüñçãõâêôÁÉÍÓÚÜÑÇÃÕÂÊÔ]+$",
    ),
]

GENE_PATTERN = re.compile(r"^[A-Z0-9*_:-]{2,20}$")
DIPLOTYPE_PATTERN = re.compile(r"^[A-Za-z0-9*:/+\->. ]{2,32}$")
OBSERVED_MARKERS_PATTERN = re.compile(r"^[A-Za-z0-9:;,/|+_.\- ()\[\]=<>]{1,120}$")
PgxSourceContext = Literal[
    "lab_report",
    "lab_report_uploaded",
    "lab_report_manual",
    "clinician_entered",
    "clinician_record",
    "patient_recalled",
    "patient_verbal",
    "pending_test",
    "dtc_raw_array",
    "vcf_wes_local",
    "vcf_wgs_local",
    "vcf_gvcf_local",
    "unknown",
]
PgxAssayModality = Literal[
    "validated_pgx_report",
    "dtc_genotyping_array",
    "clinical_wes_vcf",
    "clinical_wgs_vcf",
    "clinical_gvcf",
    "verbal_or_unknown",
]
PgxEvidenceStatus = Literal[
    "clinical_confirmed",
    "exploratory_raw_unconfirmed",
]
PgxCoverageCompleteness = Literal[
    "complete_panel",
    "partial_markers_only",
    "unverified_reference_sites",
]

_RAW_GENOMIC_MODALITIES = {
    "dtc_genotyping_array",
    "clinical_wes_vcf",
    "clinical_wgs_vcf",
    "clinical_gvcf",
}
_RAW_SOURCE_TO_MODALITY: dict[str, PgxAssayModality] = {
    "dtc_raw_array": "dtc_genotyping_array",
    "vcf_wes_local": "clinical_wes_vcf",
    "vcf_wgs_local": "clinical_wgs_vcf",
    "vcf_gvcf_local": "clinical_gvcf",
}
_VERBAL_OR_UNKNOWN_SOURCES: set[str] = {
    "patient_verbal",
    "patient_recalled",
    "pending_test",
    "unknown",
}

PgxCertaintyBand = Literal[
    "high_clinical_validated",
    "moderate_technical_unconfirmed",
    "low_exploratory_marker",
    "not_evaluable_for_gene",
    "population_baseline_only",
]
PgxTestingGuidanceCode = Literal[
    "current_data_sufficient",
    "targeted_clinical_test_preferred",
    "multigene_pgx_panel_option",
    "wgs_only_if_broader_indication",
]
GlobalConfidenceBand = Literal[
    "high_complete",
    "moderate_context_gaps",
    "limited_unconfirmed_inputs",
    "incomplete_blocking",
]
GlobalPgxProfileStatus = Literal[
    "clinical_confirmed_present",
    "exploratory_raw_present",
    "mixed_confirmed_and_raw",
    "verbal_unverified_present",
    "population_only",
]


class KnownGenotypeInput(BaseModel):
    gene: str = Field(..., min_length=2, max_length=24, examples=["CYP2C19"])
    phenotype: PhenotypeCode | None = Field(default=None, examples=["RM"])
    diplotype: str | None = Field(default=None, max_length=32, examples=["*1/*17"])
    activity_score: float | None = Field(default=None, ge=0.0, le=6.0)
    source_context: PgxSourceContext = "clinician_entered"
    assay_modality: PgxAssayModality = "validated_pgx_report"
    evidence_status: PgxEvidenceStatus = "clinical_confirmed"
    coverage_completeness: PgxCoverageCompleteness = "complete_panel"
    phasing_ambiguous: bool = False
    observed_markers_summary: str | None = Field(default=None, max_length=120)
    # Safe categorical/boolean local QC flags (ZERO raw numeric DP/GQ/VAF metrics in OpenAPI · Non-IVDR)
    qc_borderline_depth_or_gq: bool = False
    unfiltered_vcf: bool = False
    skewed_vaf: bool = False
    used_proxy_tag: bool = False
    rare_or_indel_dtc: bool = False

    @field_validator("gene", mode="before")
    @classmethod
    def validate_gene(cls, v: object) -> str:
        from app.data.pgx_diplotype_tables import normalize_pgx_gene

        clean = normalize_pgx_gene(str(v or ""))
        if not GENE_PATTERN.match(clean):
            raise ValueError("Nombre de gen farmacogenómico inválido")
        return clean

    @field_validator("diplotype", mode="before")
    @classmethod
    def validate_diplotype(cls, v: object) -> str | None:
        if v is None:
            return None
        s = str(v).strip()
        if not s:
            return None
        if not DIPLOTYPE_PATTERN.match(s):
            raise ValueError("Formato de diplotipo farmacogenómico inválido")
        return s

    @field_validator("observed_markers_summary", mode="before")
    @classmethod
    def validate_observed_markers_summary(cls, v: object) -> str | None:
        if v is None:
            return None
        s = str(v).strip()
        if not s:
            return None
        if not OBSERVED_MARKERS_PATTERN.match(s):
            raise ValueError("Resumen de marcadores observados contiene caracteres no permitidos")
        return s

    @field_validator("phenotype", mode="before")
    @classmethod
    def normalize_phenotype_input(cls, v: object, info) -> object:
        if v is None or str(v).strip() == "":
            return None
        from app.data.pgx_diplotype_tables import normalize_pgx_phenotype

        gene_val = str((info.data or {}).get("gene") or "")
        norm = normalize_pgx_phenotype(gene_val, str(v))
        return norm or str(v).strip().upper()

    @model_validator(mode="after")
    def resolve_diplotype_if_needed(self) -> "KnownGenotypeInput":
        from app.data.pgx_diplotype_tables import normalize_pgx_phenotype, resolve_diplotype_to_phenotype

        # Infer assay_modality from raw or verbal source_context when caller did not set assay_modality explicitly.
        if self.source_context in _RAW_SOURCE_TO_MODALITY and self.assay_modality == "validated_pgx_report":
            self.assay_modality = _RAW_SOURCE_TO_MODALITY[self.source_context]
        if self.source_context in _VERBAL_OR_UNKNOWN_SOURCES:
            self.assay_modality = "verbal_or_unknown"

        # Strict Option A (No-SaMD / Non-IVDR Class C): ALL raw genomic files (DTC arrays & WES/WGS VCF/gVCF)
        # AND unverified verbal recalls MUST remain strictly in Lane 2 (exploratory_raw_unconfirmed) and can
        # NEVER spoof clinical_confirmed or falsely exculpate fatal Pre-Rx gates.
        if (
            self.assay_modality in _RAW_GENOMIC_MODALITIES
            or self.source_context in _RAW_SOURCE_TO_MODALITY
            or self.source_context in _VERBAL_OR_UNKNOWN_SOURCES
            or self.assay_modality == "verbal_or_unknown"
        ):
            self.evidence_status = "exploratory_raw_unconfirmed"
            if self.coverage_completeness == "complete_panel":
                if self.assay_modality in ("clinical_wes_vcf", "clinical_wgs_vcf"):
                    self.coverage_completeness = "unverified_reference_sites"
                else:
                    self.coverage_completeness = "partial_markers_only"

        if self.diplotype:
            res = resolve_diplotype_to_phenotype(self.gene, self.diplotype)
            if res is not None:
                if self.phenotype is None:
                    self.phenotype = res.phenotype  # type: ignore[assignment]
                if self.activity_score is None and res.activity_score is not None:
                    self.activity_score = res.activity_score
        if self.phenotype is None:
            raise ValueError("Se requiere fenotipo o un diplotipo CPIC reconocido para este gen")
        norm = normalize_pgx_phenotype(self.gene, self.phenotype)
        if norm:
            self.phenotype = norm  # type: ignore[assignment]
        return self


ConfirmedFormulationCode = Literal["mycophenolate_ec_mps"]
EpistemicLayerCode = Literal["E1_DIRECT", "E2_MECHANISTIC", "E3_EXPLORATORY"]
EvidencePyramidLevel = Literal[
    "nivel_1_mbe_direct",
    "nivel_2_protocol_pgx",
    "nivel_3_mechanistic_bridge",
    "nivel_4_exploratory_anchor",
]
PrimaryRiskBenefitAxis = Literal[
    "D1_acute_critical",
    "D2_organ_convergence",
    "D3_therapeutic_coverage",
    "D4_chronic_tolerability",
    "monitoring_only",
]
ClinicalLensId = Literal[
    "bap_mbe_balanced",
    "acute_organ_safety",
    "minimal_mechanistic_friction",
    "pk_stability_washout",
    "low_ram_tolerability",
]
DecisionGeometryKind = Literal[
    "robust_consensus",
    "explicit_tradeoff",
    "constrained_viability",
]
MinimaxRegretBand = Literal[
    "consensus_leader",
    "minimax_compromise",
    "lens_specialist",
    "standard_viable",
    "dominated",
]


class ClinicalLensDescriptor(BaseModel):
    """Metadata for a closed, audited clinical prioritization lens inside BAP-Rx (No-SaMD)."""

    lens_id: ClinicalLensId
    label_es: str
    short_label_es: str
    clinical_focus_es: str


class AdrClusterBandItem(BaseModel):
    """Single additive mechanistic adverse-reaction cluster band (strictly categorical · No-SaMD)."""

    cluster_id: str
    label_es: str
    band: Literal["bajo", "moderado", "elevado"] = "bajo"
    contributing_drugs_es: list[str] = Field(default_factory=list)


class AdrTolerabilityClusterProfile(BaseModel):
    """7-Cluster additive RAM & tolerability profile across all 1,171 INNs (never uses raw FAERS counts)."""

    clusters: list[AdrClusterBandItem] = Field(default_factory=list)
    elevated_cluster_count: int = 0
    moderate_cluster_count: int = 0
    overall_tolerability_band_es: str = ""
    regulatory_flags_es: list[str] = Field(default_factory=list)


class TransitionPkProtocol(BaseModel):
    """Published SmPC/FDA SPL §12.3 washout, steady-state & accumulation transition guard (No-SaMD · 0% PHI)."""

    headline_es: str
    washout_window_es: str | None = None
    washout_driver_label_es: str | None = None
    steady_state_recheck_es: str | None = None
    accumulation_caution_es: str | None = None
    agility_note_es: str | None = None
    source_citation_es: str = "FDA SPL §12.3 · EMA EPAR §5.2"


class ClinicalRiskProfileDelta(BaseModel):
    """Explicit 4-dimension clinical benefit breakdown replacing opaque '-% riesgo' (No-SaMD · 0% PHI)."""

    primary_benefit_axis: PrimaryRiskBenefitAxis = "D1_acute_critical"
    headline_es: str
    d1_acute_before: int = 0
    d1_acute_after: int = 0
    d1_summary_es: str
    d2_organ_status: Literal["relieved", "neutral", "tradeoff_caution", "worsened_vulnerable"] = "neutral"
    d2_summary_es: str
    d3_coverage_status: Literal["preserved_or_restored", "needs_protocol_adjustment", "underexposure_or_gap"] = (
        "preserved_or_restored"
    )
    d3_summary_es: str
    d4_chronic_status: Literal["reduced", "neutral", "increased"] = "neutral"
    d4_summary_es: str
ClinicalConditionCode = Literal[
    # 20 P0 Core Clinical Conditions (Ola 1 · v2.34.0)
    "mechanical_heart_valve",
    "af_nonvalvular",
    "af_recent_pci",
    "hfref_four_pillars",
    "hta_resistant_ckd",
    "cirrhosis_ascites",
    "portal_htn_variceal_prophylaxis",
    "esophagitis_la_cd_barrett_ugib",
    "gerd_mild_functional",
    "septic_shock_esbl",
    "hiv_art_chronic",
    "hbv_chronic_coinfection",
    "covid19_high_risk_outpatient",
    "solid_organ_transplant_cni",
    "solid_organ_transplant_mmf",
    "oncology_fluoropyrimidine",
    "bipolar_lithium",
    "autoimmune_dmard_mtx",
    "obstetric_vte_pregnancy",
    "dka_euglycemic_sglt2i",
    # 20 P1 Declarative JSON Pack Clinical Conditions (Ola 4 · v2.36.0 — 40 total!)
    "acs_recent_dapt_lt12m",
    "vte_active_acute_lt3m",
    "vte_cancer_associated",
    "chronic_kidney_disease_g4_g5",
    "epilepsy_status_or_refractory",
    "parkinson_motor_fluctuations",
    "myasthenia_gravis",
    "long_qt_congenital_or_tdp",
    "asthma_persistent_controller",
    "copd_exacerbation_or_severe",
    "h_pylori_active_eradication",
    "tuberculosis_active_rize",
    "fungal_invasive_mold_azole",
    "mrsa_bacteremia_endocarditis",
    "c_difficile_colitis",
    "gout_chronic_tophaceous_ckd",
    "thyroid_hypo_replacement",
    "psychosis_clozapine_anchor",
    "severe_osteoporosis_antiresorptive",
    "breast_cancer_tamoxifen_cyp2d6",
]
ConditionTimePhase = Literal["acute_le_30d", "subacute_1_12m", "chronic_gt_12m", "unspecified"]
ConditionContextSource = Literal["clinician_selected", "pascal_clinico", "patient_selected"]


class DeclaredConditionContext(BaseModel):
    """Closed categorical clinical condition context (0% PHI · No-SaMD)."""

    condition_id: ClinicalConditionCode
    source: ConditionContextSource = "clinician_selected"
    time_phase: ConditionTimePhase = "unspecified"


RescueKindCode = Literal[
    "deprescribe",
    "formulation_switch",
    "add_enabler",
    "guideline_escalation",
    "monitoring_protocol",
]
DeadEndReasonCode = Literal[
    "D1_SAME_CLASS_EXHAUSTED",
    "D2_PATIENT_STATE_CONTRA",
    "D3_PROTECTED_ANCHOR",
    "D4_LOCAL_SCARCITY",
]


class MedicationCaseItem(BaseModel):
    name: SafeMedicationStr
    status: Literal["chronic", "new_rx", "otc_supplement"] = "new_rx"
    treatment_stage: TreatmentStage | None = None
    prescription_source: PrescriptionSource = "prescribed_md"
    purpose_code: str | None = Field(default=None, max_length=40)
    purpose_free_es: str | None = Field(default=None, max_length=70)
    condition_id: ClinicalConditionCode | None = None
    dose_text: str | None = Field(default=None, max_length=32)
    prescriber_tag: str | None = Field(default=None, max_length=40)
    confirmed_formulation: ConfirmedFormulationCode | None = None


class ObservedSymptomInput(BaseModel):
    code: str = Field(..., min_length=2, max_length=40)
    onset: Literal["new_after_med", "ongoing", "unclear"] = "new_after_med"
    onset_days: int | None = Field(default=None, ge=0, le=365)


class CareContextInput(BaseModel):
    observed_symptoms: list[ObservedSymptomInput] = Field(default_factory=list, max_length=10)
    adherence_barriers: list[str] = Field(default_factory=list, max_length=6)
    dinner_style: Literal["latam", "spain"] = "latam"
    passive_symptom_text: str | None = Field(default=None, max_length=320)
    passive_symptom_timing: Literal["new_after_med", "ongoing", "unclear"] = "new_after_med"


class PatientProfileInput(BaseModel):
    age_band: AgeBand = "40-64"
    pediatric_sub_band: PediatricSubBand | None = None
    weight_kg: float | None = Field(default=None, ge=2.0, le=250.0)
    country_iso2: str = Field(default="CL", min_length=2, max_length=2, pattern=r"^[A-Za-z]{2}$")
    biogeographical_group: str | None = Field(
        default=None,
        max_length=60,
        description="Optional override among CPIC biogeographical reference groups",
    )
    sex: SexOption = "unspecified"
    pregnant: bool = False
    pregnancy_trimester: PregnancyTrimester = "unspecified"
    lactating: bool = False
    pregnant_or_lactating: bool = False
    renal_status: RenalStatus = "normal"
    hepatic_status: HepaticStatus = "normal"
    care_setting: CareSetting = "outpatient"
    care_goal: CareGoal = "standard"
    renal_context: RenalContext = "none"
    hepatic_child_pugh: HepaticChildPugh = "none"
    metabolic_flags: list[MetabolicFlag] = Field(default_factory=list, max_length=9)
    nutritional_flags: list[NutritionalFlag] = Field(default_factory=list, max_length=6)
    treatment_duration: TreatmentDuration = "short_course"
    exposures: list[ExposureTag] = Field(default_factory=list, max_length=11)
    allergies: list[AllergyTag] = Field(default_factory=list, max_length=10)
    excipient_intolerances: list[ExcipientTag] = Field(default_factory=list, max_length=6)
    is_frail_older_adult: bool = False
    known_genotypes: list[KnownGenotypeInput] = Field(default_factory=list, max_length=20)

    @property
    def has_known_ckd(self) -> bool:
        return self.renal_status in ("moderate_ckd", "severe_ckd")

    @property
    def has_known_hepatic_impairment(self) -> bool:
        return self.hepatic_status == "impaired"

    @property
    def is_hospital_setting(self) -> bool:
        return self.care_setting in ("emergency_ed", "hospital_ward", "icu")

    @property
    def is_complex_polypharmacy_setting(self) -> bool:
        return self.care_setting in ("outpatient_complex", "emergency_ed", "hospital_ward", "icu")

    @property
    def is_dialysis_or_crrt(self) -> bool:
        return self.renal_context in ("hemodialysis", "peritoneal_dialysis", "crrt")

    @property
    def has_hospital_safety_context(self) -> bool:
        return (
            self.is_hospital_setting
            or self.has_known_ckd
            or self.renal_context != "none"
            or self.has_known_hepatic_impairment
            or self.hepatic_child_pugh != "none"
            or bool(self.metabolic_flags)
            or bool(self.nutritional_flags)
        )

    @model_validator(mode="after")
    def sync_pregnancy_and_sex(self) -> "PatientProfileInput":
        self.country_iso2 = self.country_iso2.upper()
        self.metabolic_flags = list(dict.fromkeys(self.metabolic_flags))
        self.nutritional_flags = list(dict.fromkeys(self.nutritional_flags))
        # Unidirectional retrocompatible sync: dialysis/CRRT implies severe baseline renal dysfunction if unset;
        # AKI unstable & ARC preserve caller renal_status (chronic eGFR formulas are unreliable in AKI; ARC has high GFR).
        if self.renal_context in ("hemodialysis", "peritoneal_dialysis", "crrt") and self.renal_status in ("normal", "unspecified"):
            self.renal_status = "severe_ckd"
        if self.hepatic_child_pugh != "none":
            self.hepatic_status = "impaired"
        if self.pregnant_or_lactating and not (self.pregnant or self.lactating):
            self.pregnant = True
            self.lactating = True
        if self.sex == "male" or self.age_band in ("65-79", "80+") or (
            self.age_band == "0-17" and self.pediatric_sub_band in ("0-2", "3-5", "6-11")
        ):
            self.pregnant = False
            self.lactating = False
            self.pregnant_or_lactating = False
        else:
            self.pregnant_or_lactating = bool(self.pregnant or self.lactating)
        return self


class PreviousRoundContextInput(BaseModel):
    """Stateless, 0% PHI snapshot of the immediately preceding clinical shift (e.g., 8h ICU round).

    Carries ONLY anonymous canonical alert IDs/severities and paused chronic medication names —
    ZERO patient identifiers, timestamps, room numbers, or laboratory numbers.
    """

    previous_round_label: str | None = Field(default=None, max_length=48)
    previous_alert_ids: list[str] = Field(default_factory=list, max_length=250)
    previous_alert_severities: dict[str, str] = Field(default_factory=dict)
    previous_risk_score: int | None = Field(default=None, ge=0, le=50000)
    held_home_medications: list[SafeMedicationStr] = Field(default_factory=list, max_length=25)
    was_aki_or_npo_previously: bool = False


class AnalyzeRequest(BaseModel):
    medications: list[SafeMedicationStr] = Field(..., min_length=1, max_length=40)
    chronic_medications: list[SafeMedicationStr] = Field(default_factory=list, max_length=40)
    medication_entries: list[MedicationCaseItem] = Field(default_factory=list, max_length=40)
    care_context: CareContextInput = Field(default_factory=CareContextInput)
    profile: PatientProfileInput = Field(default_factory=PatientProfileInput)
    declared_conditions: list[DeclaredConditionContext] = Field(default_factory=list, max_length=12)
    confirmed_protocol_ids: list[str] = Field(default_factory=list, max_length=25)
    previous_round_context: PreviousRoundContextInput | None = None
    lang: SupportedLang = "es"
    use_live_apis: bool | None = Field(
        default=None,
        description="Optional client hint to disable live API calls (cannot enable if server disabled them)",
    )

    @model_validator(mode="after")
    def enforce_setting_medication_cap(self) -> "AnalyzeRequest":
        if self.profile.is_hospital_setting:
            cap = 40
        elif self.profile.care_setting == "outpatient_complex":
            cap = 28
        else:
            cap = 18
        if len(self.medications) > cap:
            raise ValueError(
                f"El entorno ambulatorio admite hasta {cap} medicamentos; activa el modo Polifarmacia Compleja (hasta 28) o Hospitalario (Sala/UCI/Guardia, hasta 40)."
            )
        return self


class NormalizedDrug(BaseModel):
    input_query: str
    inn_en: str
    inn_es: str
    rxcui: str | None = None
    atc_code: str | None = None
    product_category: ProductCategory = "medication"
    supplement_subtype: SupplementSubtype | None = None
    dual_regulatory_status: bool = False
    regulatory_status_note_es: str | None = None
    therapeutic_class_es: str = "Medicamento"
    patient_role_es: str = "Medicamento"
    matched_brand_or_synonym: str | None = None
    source_combo_brand: str | None = None
    parsed_dose_mg: float | None = None
    raw_dose_text: str | None = None
    purpose_code: str | None = None
    purpose_user_declared: bool = False
    condition_id: ClinicalConditionCode | None = None
    purpose_plain_es: str | None = None
    purpose_clinical_es: str | None = None
    prescriber_tag: str | None = None
    default_indications: list[str] = Field(default_factory=list)
    discontinuation_class: DiscontinuationClass = "md_guided_pause_possible"
    discontinuation_label_es: str = "Conversable con tu médico (posible ajuste o pausa temporal)"
    discontinuation_note_es: str = ""
    expected_harmless_es: list[str] = Field(default_factory=list)
    treatment_stage: TreatmentStage = "to_start"
    prescription_source: PrescriptionSource = "prescribed_md"
    is_paused_by_md: bool = False
    therapeutic_goal: TherapeuticGoal = "control_symptoms"
    therapeutic_goal_label_es: str = "Alivio de síntomas"
    onset_short_es: str = ""
    how_to_know_works_es: str = ""
    horizon_class: HorizonClass = "chronic_maintenance"
    reassessment_note_es: str | None = None
    washout_note_es: str | None = None
    narrow_therapeutic_index_note_es: str | None = None
    is_chronic: bool = False
    clinical_domain_id: str | None = None
    clinical_domain_label_es: str | None = None
    clinical_domain_color: str | None = None
    is_multi_indication: bool = False
    multi_indication_hint_es: str | None = None
    confirmed_formulation: ConfirmedFormulationCode | None = None
    confirmed_formulation_label_es: str | None = None
    resolution_source: Literal["local_catalog", "rxnorm_live", "hybrid", "unresolved"] = "local_catalog"
    resolved: bool = True


class DuplicateResolutionCandidate(BaseModel):
    """Head-to-head comparative card for a single drug involved in a therapeutic duplication (No-SaMD · 0% PHI)."""

    inn_en: str
    inn_es: str
    input_query: str = ""
    is_chronic: bool = False
    profile_fit_status: Literal["preferred", "acceptable", "caution", "avoid"] = "acceptable"
    preference_badge_es: str = "Opción valorable"
    fit_score: int = 0
    active_ddi_count: int = 0
    major_ddi_count: int = 0
    ddi_summary_es: str = "Sin cruces mayores con el resto del esquema"
    guideline_alignment_es: str = ""
    guideline_grade_es: str | None = None
    guideline_id: str | None = None
    official_source_url: str | None = None
    local_availability_es: str = ""
    public_formulary_friendly: bool = True
    mechanism_note_es: str = ""
    renal_hepatic_note_es: str = ""
    pgx_note_es: str | None = None
    pros_es: list[str] = Field(default_factory=list)
    cons_es: list[str] = Field(default_factory=list)


class DuplicateIngredientAlert(BaseModel):
    inn_en: str
    inn_es: str
    source_inputs: list[str]
    severity: SeverityLevel = "major"
    duplication_kind: Literal["exact_ingredient", "same_class"] = "exact_ingredient"
    class_id: str | None = None
    class_label_es: str | None = None
    involved_inns_en: list[str] = Field(default_factory=list)
    involved_inns_es: list[str] = Field(default_factory=list)
    title_es: str
    patient_summary_es: str
    caregiver_action_es: str
    clinical_detail_es: str
    resolution_summary_es: str = ""
    head_to_head_candidates: list[DuplicateResolutionCandidate] = Field(default_factory=list)


class TherapeuticOption(BaseModel):
    option_id: str
    action_type: Literal["pause_temporary", "switch_drug", "dose_adjust", "schedule_space", "monitor_keep"]
    target_drug_es: str
    label_es: str
    rationale_es: str
    public_formulary_friendly: bool = True
    monitoring_labs: list[str] = Field(default_factory=list)
    replacement_drug_inn_en: str | None = None
    replacement_drug_es: str | None = None
    applicable_phenotypes: list[PhenotypeCode] = Field(default_factory=list)
    evidence_grade_label_es: str | None = None
    suggested_timing_note_es: str | None = None


class MonitoringOrder(BaseModel):
    test_name_es: str
    timing_es: str
    rationale_es: str
    order_purpose: OrderPurpose = "safety"
    linked_drugs_es: list[str] = Field(default_factory=list)


class TherapeuticGoalGroup(BaseModel):
    goal_key: str
    therapeutic_goal: TherapeuticGoal
    goal_title_patient_es: str
    goal_title_clinical_es: str
    is_short_course: bool = False
    drugs_es: list[str] = Field(default_factory=list)
    teamwork_summary_es: str | None = None
    time_to_effect_es: str = ""
    how_to_know_it_works_es: str = ""
    expected_duration_review_es: str | None = None


class SynergyExplanation(BaseModel):
    synergy_id: str
    title_es: str
    drugs_es: list[str]
    patient_explanation_es: str
    clinical_rationale_es: str


class RegimenOptimizationPrompt(BaseModel):
    prompt_id: str
    prompt_type: Literal["prescribing_cascade", "protective_gap_start", "incomplete_regimen", "legacy_review"]
    prm_category: PrmCategory = "need"
    title_es: str
    drugs_es: list[str] = Field(default_factory=list)
    patient_explanation_es: str
    when_intentional_es: str
    shared_decision_question_es: str
    clinical_rationale_es: str
    tapering_guide_steps_es: list[str] = Field(default_factory=list)
    evidence_url: str | None = None


class TimelineMilestone(BaseModel):
    window_label_es: str
    summary_es: str


class RegimenCoherenceSummary(BaseModel):
    regime_headline_es: str = ""
    goal_groups: list[TherapeuticGoalGroup] = Field(default_factory=list)
    synergy_explanations: list[SynergyExplanation] = Field(default_factory=list)
    optimization_prompts: list[RegimenOptimizationPrompt] = Field(default_factory=list)
    sick_day_rules_es: list[str] = Field(default_factory=list)
    timeline_milestones: list[TimelineMilestone] = Field(default_factory=list)


class EnzymeRoleItem(BaseModel):
    enzyme: str
    role: Literal["substrate", "inhibitor", "inducer"]
    role_es: str = "Sustrato"
    strength: Literal["strong", "moderate", "weak", "sensitive", "major", "minor"]
    strength_es: str = "Principal"
    is_prodrug_activation: bool = False
    note_es: str | None = None
    source: str = "FDA Table of Substrates, Inhibitors and Inducers"


class PhenotypeFrequency(BaseModel):
    phenotype: PhenotypeCode
    label_es: str
    patient_label_es: str = ""
    frequency_pct: float
    clinical_risk_type: Literal["efficacy_loss", "increased_exposure", "normal", "variable"] = "normal"


class CrossPopulationComparison(BaseModel):
    biogeographical_group: str
    label_es: str
    phenotypes: list[PhenotypeFrequency]


class PgxPatientThreeQuestions(BaseModel):
    """Calm 3-question patient/caregiver certainty guide (green/amber/slate — never panic red, zero probabilities)."""
    traffic_tone: Literal["green", "amber", "slate"] = "slate"
    q1_certainty_today_es: str
    q2_enough_or_confirm_es: str
    q3_targeted_vs_wgs_es: str


class PgxConfidenceProfile(BaseModel):
    """Qualitative origin certainty & gold-standard confirmatory pathway (No-SaMD / Non-IVDR Class C)."""
    certainty_band: PgxCertaintyBand
    source_origin_kind: PgxAssayModality | Literal["population_reference"] = "population_reference"
    testing_guidance_code: PgxTestingGuidanceCode
    certainty_label_pro_es: str
    certainty_label_lay_es: str
    certainty_modifiers_es: list[str] = Field(default_factory=list)
    is_current_data_adequate: bool = False
    adequacy_summary_pro_es: str
    targeted_test_name_es: str
    targeted_test_rationale_es: str
    typical_tat_es: str
    multigene_panel_note_es: str | None = None
    wgs_comparison_verdict_es: str
    patient_three_questions: PgxPatientThreeQuestions


class MissingContextCue(BaseModel):
    cue_id: str
    field_hint: Literal[
        "weight_kg",
        "renal_status",
        "hepatic_status",
        "treatment_stage",
        "dose_text",
        "pgx_confirmation",
        "unresolved_drugs",
        "epistemic_coverage",
    ]
    impact_level: Literal["priority", "moderate", "info"] = "moderate"
    label_pro_es: str
    label_lay_es: str
    why_it_matters_es: str


class DataConfidenceAssessment(BaseModel):
    """Global case data-completeness & source-certainty assessment (qualitative bands only, zero numerical scores)."""
    overall_band: GlobalConfidenceBand
    headline_pro_es: str
    headline_lay_es: str
    cube_curated_count: int = 0
    cube_partial_live_count: int = 0
    cube_unresolved_count: int = 0
    evidence_e1_count: int = 0
    evidence_e2_mechanistic_count: int = 0
    evidence_e3_exploratory_count: int = 0
    exploratory_extrapolation_active: bool = False
    posology_tier1_count: int = 0
    posology_class_ref_count: int = 0
    pgx_profile_status: GlobalPgxProfileStatus = "population_only"
    pgx_status_summary_pro_es: str
    pgx_status_summary_lay_es: str
    missing_context_cues: list[MissingContextCue] = Field(default_factory=list)
    global_testing_strategy_es: str | None = None
    official_sources_summary_es: str
    knowledge_last_reviewed_iso: str = "2026-12-18"
    no_samd_certainty_note_es: str = (
        "Bandas cualitativas de trazabilidad y cobertura técnica (No-SaMD / No-IVDR). "
        "No representan probabilidades diagnósticas individuales ni sustituyen validación de laboratorio clínico."
    )


class PgxFinding(BaseModel):
    finding_id: str = ""
    drug_inn_es: str
    drug_inn_en: str
    gene: str
    cpic_level: str
    actionability_tier: ActionabilityTier = "pgx_population_context"
    clinical_severity: Literal["fatal_toxicity", "high_impact", "moderate"] = "moderate"
    guideline_name: str
    guideline_url: str | None = None
    reference_population: str
    reference_population_es: str
    using_known_genotype: bool = False
    known_phenotype: PhenotypeCode | None = None
    known_diplotype: str | None = None
    known_activity_score: float | None = None
    genotype_source_context: PgxSourceContext | None = None
    evidence_status: PgxEvidenceStatus | None = None
    assay_modality: PgxAssayModality | None = None
    coverage_completeness: PgxCoverageCompleteness | None = None
    phasing_ambiguous: bool = False
    observed_markers_summary: str | None = None
    technique_limitations_es: str | None = None
    effective_phenotype: PhenotypeCode | None = None
    phenoconverted_by_es: str | None = None
    requires_pre_rx_test: bool = False
    cpic_recommendation_strength: Literal["strong", "moderate", "optional", "informational"] | None = None
    recommended_action_code: Literal[
        "avoid_drug",
        "use_alternative",
        "reduce_dose",
        "increase_dose",
        "standard_dose_monitor",
        "confirmed_standard_compatible",
        "exploratory_confirm_in_clinical_lab",
        "pre_rx_test_recommended",
        "population_context_only",
    ] = "population_context_only"
    dose_guidance_summary_es: str | None = None
    linked_lab_exam_ids: list[str] = Field(default_factory=list)
    constancy_note_es: str | None = None
    actionable_population_pct: float = 0.0
    dominant_risk_type: Literal["efficacy_loss", "increased_exposure", "both", "low"] = "low"
    phenotype_distribution: list[PhenotypeFrequency] = Field(default_factory=list)
    population_comparison: list[CrossPopulationComparison] = Field(default_factory=list)
    patient_summary_es: str
    caregiver_summary_es: str = ""
    how_to_monitor_without_test_es: str = ""
    sns_spain_note_es: str | None = None
    clinical_detail_es: str
    structured_alternatives: list[TherapeuticOption] = Field(default_factory=list)
    cpic_recommendations_raw: list[str] = Field(default_factory=list)
    data_source: Literal["cpic_live", "curated_population", "hybrid"] = "curated_population"
    confidence_profile: PgxConfidenceProfile | None = None


class PhenoconversionEvent(BaseModel):
    finding_id: str = ""
    perpetrator_es: str
    perpetrator_en: str
    victim_es: str
    victim_en: str
    enzyme: str
    mechanism: Literal["strong_inhibition", "moderate_inhibition", "strong_induction", "moderate_induction"]
    baseline_source: Literal["known_genotype", "population_distribution"] = "population_distribution"
    baseline_phenotype_example: str = "NM (Metabolizador Normal)"
    effective_phenotype_shift: str
    shifted_population_note_es: str | None = None
    clinical_effect: Literal["increased_exposure", "efficacy_loss", "no_change_genetic_floor"]
    severity: SeverityLevel
    patient_summary_es: str
    caregiver_summary_es: str = ""
    clinical_detail_es: str
    source: str


class InteractionFinding(BaseModel):
    finding_id: str = ""
    drug_a_es: str
    drug_b_es: str
    drug_a_en: str
    drug_b_en: str
    involved_drugs_en: list[str] = Field(default_factory=list)
    severity: SeverityLevel
    actionability_tier: ActionabilityTier = "adjust_monitor"
    resolution_owner: ResolutionOwner = "prescriber"
    interaction_context: InteractionContext = "unspecified"
    spacing_solvable: bool = False
    spacing_note_es: str | None = None
    is_often_intentional: bool = False
    dose_note_es: str | None = None
    mechanism_type: Literal["PK", "PD", "PK+PD"]
    shared_pathways: list[str] = Field(default_factory=list)
    title_es: str
    patient_title_es: str = ""
    patient_summary_es: str
    caregiver_summary_es: str = ""
    clinical_detail_es: str
    red_flag_symptoms_es: list[str] = Field(default_factory=list)
    symptoms_to_watch_es: list[str] = Field(default_factory=list)
    management_es: str
    alternative_discussion_es: str | None = None
    structured_alternatives: list[TherapeuticOption] = Field(default_factory=list)
    monitoring_labs_es: list[str] = Field(default_factory=list)
    source: str
    source_section: str | None = None
    last_reviewed_iso: str = "2026-12-13"
    evidence_url: str | None = None


class AllergyAlert(BaseModel):
    alert_kind: Literal["drug_allergy", "excipient_intolerance"] = "drug_allergy"
    tag: str
    label_es: str
    drug_inn_es: str
    drug_inn_en: str
    severity: SeverityLevel = "major"
    patient_summary_es: str
    clinical_detail_es: str


class AnticholinergicBurdenItem(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    acb_score: int = 0
    is_sedative: bool = False


class AnticholinergicBurdenSummary(BaseModel):
    total_acb_score: int = 0
    sedative_count: int = 0
    risk_level: Literal["low", "moderate", "high"] = "low"
    items: list[AnticholinergicBurdenItem] = Field(default_factory=list)
    patient_summary_es: str = ""
    clinical_detail_es: str = ""


class DrivingSafetySummary(BaseModel):
    level: Literal["low", "moderate", "high"] = "low"
    flagged_drugs_es: list[str] = Field(default_factory=list)
    contributing_factors_es: list[str] = Field(default_factory=list)
    patient_summary_es: str = ""
    caregiver_summary_es: str = ""
    clinical_detail_es: str = ""
    safer_discussion_es: str | None = None
    no_samd_note_es: str = (
        "Orientación farmacológica basada en pictogramas AEMPS/FDA/DRUID; no certifica aptitud legal para conducir ni operar maquinaria."
    )


class PediatricLiquidAlert(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    has_concentration_entered: bool = False
    detected_concentration_text: str | None = None
    common_concentrations_es: list[str] = Field(default_factory=list)
    verification_stamp_es: str
    storage_reconstitution_es: str
    warning_es: str


class FamilyAlternativeOption(BaseModel):
    inn_es: str
    inn_en: str
    is_current_in_regimen: bool = False
    has_cyp_clash: bool = False
    cyp_note_es: str
    acb_score: int = 0
    qt_risk_es: str = "Bajo"
    renal_note_es: str = "Habitual"
    public_formulary_es: str = "Disponible genérico"
    selectable_query_values: list[str] = Field(default_factory=list)
    therapeutic_function_es: str = ""
    mechanism_of_action_es: str = ""
    is_graph_derived: bool = False
    regimen_major_clashes: int | None = None
    regimen_moderate_clashes: int | None = None
    structural_similarity_pct: int | None = None


class FamilyAlternativeComparison(BaseModel):
    family_id: str
    family_label_es: str
    therapeutic_function_es: str = ""
    trigger_drug_es: str
    trigger_drug_en: str = ""
    trigger_reason_es: str
    options: list[FamilyAlternativeOption] = Field(default_factory=list)
    shared_decision_note_es: str
    is_graph_derived: bool = False
    clash_reduction_badge_es: str | None = None


class GraphAtlasCommunity(BaseModel):
    community_id: str
    label_es: str
    primary_atc1: str
    atc1_codes: list[str] = Field(default_factory=list)
    member_count: int
    medications_count: int
    supplements_count: int
    internal_ddi_edges: int
    external_bridge_edges: int
    avg_ddi_degree: float
    top_hubs_es: list[str] = Field(default_factory=list)
    top_guidelines_es: list[str] = Field(default_factory=list)
    members_sample: list[dict] = Field(default_factory=list)


class GraphBridgeDrugItem(BaseModel):
    inn_en: str
    inn_es: str
    atc_code: str = ""
    home_community_id: str
    home_community_label_es: str
    ddi_degree: int
    participation_coeff: float
    betweenness_norm: float
    communities_bridged_count: int
    communities_bridged_labels_es: list[str] = Field(default_factory=list)
    guidelines_bridged_count: int = 0
    guidelines_bridged_es: list[str] = Field(default_factory=list)
    bridge_score: float
    bridge_role_es: str


class GraphCrossAtcSiblingItem(BaseModel):
    drug_a_en: str
    drug_a_es: str
    atc4_a: str
    drug_b_en: str
    drug_b_es: str
    atc4_b: str
    jaccard_similarity: float
    shared_ddi_neighbors_count: int
    shared_ddi_neighbors_sample_es: list[str] = Field(default_factory=list)


class GraphCoverageGapAudit(BaseModel):
    total_inns: int
    connected_clinical_inns: int
    connected_clinical_pct: float
    ddi_covered_inns: int
    cyp_covered_inns: int
    pgx_covered_inns: int
    guideline_covered_inns: int
    isolated_count: int
    isolated_by_atc1: dict[str, int] = Field(default_factory=dict)
    isolated_sample: list[dict] = Field(default_factory=list)


class GraphAtlasResponse(BaseModel):
    total_inns: int
    medications_count: int
    supplements_count: int
    ddi_edges: int
    ddi_connected_components: int
    giant_component_nodes: int
    giant_component_pct: float
    modularity_q: float
    atc1_count: int
    atc3_count: int
    atc4_count: int
    communities_count: int
    atc1_distribution: list[dict] = Field(default_factory=list)
    communities: list[GraphAtlasCommunity] = Field(default_factory=list)
    top_bridge_drugs: list[GraphBridgeDrugItem] = Field(default_factory=list)
    cross_atc_siblings: list[GraphCrossAtcSiblingItem] = Field(default_factory=list)
    coverage_audit: GraphCoverageGapAudit


class RegimenCommunityTouch(BaseModel):
    community_id: str
    label_es: str
    drugs_es: list[str] = Field(default_factory=list)


class RegimenBridgeDrugAlert(BaseModel):
    inn_en: str
    inn_es: str
    home_community_label_es: str
    ddi_degree: int
    participation_coeff: float
    betweenness_norm: float
    communities_bridged_count: int
    communities_bridged_labels_es: list[str] = Field(default_factory=list)
    guidelines_bridged_es: list[str] = Field(default_factory=list)
    bridge_score: float
    bridge_role_es: str
    patient_tip_es: str


class RegimenGraphInsights(BaseModel):
    cross_specialty_span_count: int = 0
    communities_touched: list[RegimenCommunityTouch] = Field(default_factory=list)
    bridge_drugs: list[RegimenBridgeDrugAlert] = Field(default_factory=list)
    graph_substitutes_generated: int = 0
    modularity_q_reference: float = 0.0


class ExposureAlert(BaseModel):
    exposure: ExposureTag
    exposure_label_es: str
    drug_inn_es: str
    drug_inn_en: str
    severity: SeverityLevel
    resolution_owner: ResolutionOwner = "pharmacist"
    spacing_solvable: bool = False
    title_es: str
    patient_summary_es: str
    caregiver_summary_es: str = ""
    clinical_detail_es: str
    practical_advice_es: str


class BeforeFirstDoseSummary(BaseModel):
    verdict: Literal["hold_and_confirm", "caution_adjust_schedule", "no_major_new_clash", "incomplete_check"]
    headline_patient_es: str = ""
    headline_caregiver_es: str
    clashing_pairs_es: list[str] = Field(default_factory=list)
    patient_quick_questions_es: list[str] = Field(default_factory=list)
    pharmacist_quick_questions_es: list[str] = Field(default_factory=list)


class ScheduleSlotItem(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    product_category: ProductCategory = "medication"
    supplement_subtype: SupplementSubtype | None = None
    is_chronic: bool = False
    dose_text: str | None = None
    food_rule_code: Literal[
        "empty_stomach", "before_meal_30_60m", "with_food_required", "with_food_preferred", "either"
    ] = "either"
    food_instruction_es: str
    frequency_label_es: str = "1 vez al día"
    suggested_times_es: list[str] = Field(default_factory=list)
    duration_days_default: int | None = None
    duration_label_es: str = "Según indicación médica"
    interaction_note_es: str | None = None
    recommendation_es: str | None = None
    badges_es: list[str] = Field(default_factory=list)
    do_not_crush: bool = False
    swallowing_note_es: str | None = None
    liquid_verify_stamp_es: str | None = None


class ScheduleSlotGroup(BaseModel):
    slot_id: ScheduleSlotId
    label_es: str
    suggested_time_es: str
    items: list[ScheduleSlotItem] = Field(default_factory=list)


class DailySchedulePlan(BaseModel):
    slots: list[ScheduleSlotGroup] = Field(default_factory=list)
    spacing_conflicts_resolved_es: list[str] = Field(default_factory=list)
    pillbox_warnings_es: list[str] = Field(default_factory=list)
    cannot_fix_by_spacing_es: list[str] = Field(default_factory=list)
    preloaded_interactions_es: list[str] = Field(default_factory=list)
    preloaded_recommendations_es: list[str] = Field(default_factory=list)


class SymptomCorrelation(BaseModel):
    symptom_code: str
    symptom_label_es: str
    onset: Literal["new_after_med", "ongoing", "unclear"]
    urgency_tier: SymptomTriageTier
    suspected_drugs_es: list[str] = Field(default_factory=list)
    linked_findings_es: list[str] = Field(default_factory=list)
    patient_guidance_es: str
    caregiver_guidance_es: str
    clinical_note_es: str


class SymptomTriageItem(BaseModel):
    tier: SymptomTriageTier
    symptom_code: str
    title_es: str
    linked_drugs_es: list[str] = Field(default_factory=list)
    what_to_do_es: str
    do_not_stop_drugs_es: list[str] = Field(default_factory=list)
    differentiation_tip_es: str | None = None


class ClinicalBrief30s(BaseModel):
    reconciliation_summary_es: str
    tier1_count: int = 0
    tier2_count: int = 0
    tier3_pgx_count: int = 0
    pharmacist_resolvable_count: int = 0
    prescriber_required_count: int = 0
    prm_need_bullets_es: list[str] = Field(default_factory=list)
    prm_effectiveness_bullets_es: list[str] = Field(default_factory=list)
    prm_safety_bullets_es: list[str] = Field(default_factory=list)
    key_bullets_es: list[str] = Field(default_factory=list)
    ehr_copy_text_es: str = ""
    pharmacist_referral_sbar_es: str = ""


class FaersReactionSignal(BaseModel):
    term_meddra: str
    term_es: str
    count: int
    share_pct: float
    ror_age: float | None = None
    ror_ci95_low: float | None = None
    ror_ci95_high: float | None = None
    age_disproportionality_ratio: float | None = None
    elevated_in_age_band: bool = False
    patient_safe_display: bool = True


class FaersPairSignal(BaseModel):
    drug_a_es: str
    drug_b_es: str
    co_reported_count: int
    top_co_reactions_es: list[str] = Field(default_factory=list)
    scope_label_es: str


class DrugPharmacovigilance(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    scope_used: Literal["country", "region", "global", "unavailable"]
    scope_label_es: str
    local_country_reports: int | None = None
    total_reports_in_scope: int = 0
    serious_reports_pct: float | None = None
    foreign_reporting_bias_note_es: str | None = None
    methodology_note_es: str | None = None
    cima_prospecto_url: str | None = None
    cima_ficha_tecnica_url: str | None = None
    cima_supply_shortage: bool = False
    cima_driving_warning: bool = False
    official_portal_label_es: str | None = None
    official_portal_url: str | None = None
    top_reactions: list[FaersReactionSignal] = Field(default_factory=list)
    age_alerts_es: list[str] = Field(default_factory=list)
    pregnancy_alert_es: str | None = None
    lactation_alert_es: str | None = None
    organ_function_alerts_es: list[str] = Field(default_factory=list)
    regulatory_english_notes: list[str] = Field(default_factory=list)
    boxed_warning_present: bool = False
    boxed_warning_excerpt: str | None = None
    label_interactions_excerpt: str | None = None
    adverse_reactions_excerpt: str | None = None
    additional_monitoring_triangle: bool = False
    regulatory_signal_source: Literal["cube_live_spl_cima", "curated_offline_smpc", "none"] = "none"
    data_source: Literal["openfda_live", "openfda_cached", "curated_fallback"] = "curated_fallback"


class PathwayNode(BaseModel):
    enzyme: str
    substrates: list[str] = Field(default_factory=list)
    inhibitors: list[str] = Field(default_factory=list)
    inducers: list[str] = Field(default_factory=list)
    has_bottleneck: bool = False
    bottleneck_summary_es: str | None = None
    patient_summary_es: str | None = None
    pgx_variable_gene: bool = False


class DrugVigilanceSummary(BaseModel):
    drug: NormalizedDrug
    vigilance_level: VigilanceLevel
    actionability_tier: ActionabilityTier = "reference_only"
    data_coverage: Literal["full_curated", "partial_live_only"] = "full_curated"
    score: int
    reasons_patient_es: list[str] = Field(default_factory=list)
    reasons_caregiver_es: list[str] = Field(default_factory=list)
    reasons_clinical_es: list[str] = Field(default_factory=list)
    enzyme_roles: list[EnzymeRoleItem] = Field(default_factory=list)
    red_flag_symptoms_es: list[str] = Field(default_factory=list)
    common_effects_es: list[str] = Field(default_factory=list)
    symptoms_to_watch_es: list[str] = Field(default_factory=list)
    practical_tips_es: list[str] = Field(default_factory=list)
    pgx_findings: list[PgxFinding] = Field(default_factory=list)
    pharmacovigilance: DrugPharmacovigilance | None = None


class CountryContext(BaseModel):
    iso2: str
    country_name_es: str
    locale: str = "es-ES"
    region: str
    emergency_number_es: str = "112 / 911"
    primary_biogeographical_group: str
    primary_biogeographical_group_es: str
    secondary_groups: list[str] = Field(default_factory=list)
    admixture_note_es: str
    ribef_subregion_note_es: str | None = None
    adr_portal_name_es: str = ""
    adr_portal_url: str = ""
    registry_name_es: str = ""
    registry_base_url: str = ""
    formulary_note_es: str = ""


class ConsultationQuestion(BaseModel):
    category: Literal["interaction", "pgx", "monitoring", "age_safety", "organ_exposure"]
    question_es: str
    question_caregiver_es: str = ""
    rationale_es: str
    resolution_owner: ResolutionOwner = "prescriber"


class SourceHealthItem(BaseModel):
    source: str
    status: Literal["live", "cached", "curated_only", "degraded", "offline"]
    detail_es: str


class DurationExpectationItem(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    current_stage_label_es: str
    expected_window_es: str
    status: Literal["expected", "review_duration", "clarify_duration"] = "expected"
    friendly_note_es: str


class LifestyleDrugNote(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    level: Literal["avoid", "caution", "important", "ok"] = "caution"
    advice_es: str


class LifestyleRuleSummary(BaseModel):
    status: Literal["avoid", "caution", "flexible"] = "flexible"
    headline_es: str
    general_tip_es: str
    user_reported_exposure: bool = False
    items: list[LifestyleDrugNote] = Field(default_factory=list)


class LifestyleGuidanceSummary(BaseModel):
    food: LifestyleRuleSummary
    alcohol: LifestyleRuleSummary
    smoking: LifestyleRuleSummary
    other_daily_notes_es: list[str] = Field(default_factory=list)


class NonPrescriptionDrugAdvice(BaseModel):
    drug_inn_es: str
    drug_inn_en: str
    source_origin: Literal["pharmacy_suggested", "self_or_other"]
    source_label_es: str
    risk_tier: Literal["high_risk_needs_md", "moderate_caution", "otc_verify_safe"]
    why_needs_medical_review_es: str
    scientific_guidance_es: str
    safer_options_es: list[str] = Field(default_factory=list)
    safe_next_steps_es: list[str] = Field(default_factory=list)


class NonPrescriptionGuidance(BaseModel):
    has_non_rx_items: bool = True
    highest_risk_level: Literal["high_risk_needs_md", "moderate_caution", "otc_verify_safe"]
    empathy_intro_es: str
    keep_chronic_drugs_es: list[str] = Field(default_factory=list)
    pause_non_rx_drugs_es: list[str] = Field(default_factory=list)
    general_risks_of_unsupervised_use_es: list[str] = Field(default_factory=list)
    items: list[NonPrescriptionDrugAdvice] = Field(default_factory=list)
    evidence_summary_es: str


class PatientFriendlyGuide(BaseModel):
    companion_mood: CompanionMood = "calm"
    companion_greeting_es: str
    combination_status: Literal[
        "expected_well_known",
        "expected_with_follow_up",
        "needs_doctor_review",
        "priority_pause_and_ask",
        "incomplete_review",
    ]
    combination_headline_es: str
    combination_explanation_es: str
    ask_doctor_level: Literal["routine_next_visit", "ask_more_info", "confirm_before_next_dose"]
    ask_doctor_summary_es: str
    ask_doctor_questions_es: list[str] = Field(default_factory=list)
    pregnancy_banner_es: str | None = None
    pediatric_note_es: str | None = None
    duration_assessments: list[DurationExpectationItem] = Field(default_factory=list)
    lifestyle_guidance: LifestyleGuidanceSummary
    non_prescription_guidance: NonPrescriptionGuidance | None = None


class PassiveAdrCauseItem(BaseModel):
    source_label_es: str
    inn_en: str | None = None
    likelihood: Literal["high_known", "interaction_driven", "possible_cube"]
    is_expected_harmless: bool = False
    never_stop_abruptly: bool = False
    explanation_es: str


class PassiveAdrAssessment(BaseModel):
    has_input: bool = True
    detected_symptoms_es: list[str] = Field(default_factory=list)
    triage_level: Literal["urgent_er", "consult_24_48h", "expected_monitor", "unmatched_general"]
    headline_es: str
    explanation_es: str
    plausible_causes: list[PassiveAdrCauseItem] = Field(default_factory=list)
    do_not_stop_drugs_es: list[str] = Field(default_factory=list)
    next_steps_es: list[str] = Field(default_factory=list)
    anonymous_report_summary_es: str = ""


class PassiveAdrCheckRequest(BaseModel):
    medications: list[SafeMedicationStr] = Field(..., min_length=1, max_length=40)
    symptom_text: str = Field(..., min_length=2, max_length=320)
    timing: Literal["new_after_med", "ongoing", "unclear"] = "new_after_med"
    profile: PatientProfileInput = Field(default_factory=PatientProfileInput)
    confirmed_protocol_ids: list[str] = Field(default_factory=list, max_length=25)
    lang: SupportedLang = "es"


class SuggestTermRequest(BaseModel):
    term: str = Field(..., min_length=2, max_length=60)


class BoxTextMatchRequest(BaseModel):
    """Ephemeral on-device OCR text lines (NEVER images, NEVER persisted/logged, 0% PHI)."""
    raw_text: str = Field(..., min_length=2, max_length=12000)
    country_iso2: str = Field(default="CL", min_length=2, max_length=2, pattern=r"^[A-Za-z]{2}$")
    lang: SupportedLang = "es"
    document_kind: Literal["auto", "box", "prescription", "receipt"] = "auto"


class BoxTextMatchItem(BaseModel):
    display_name: str
    inn_en: str
    product_category: ProductCategory = "medication"
    supplement_subtype: SupplementSubtype | None = None
    is_combo: bool = False
    ingredients_display: list[str] = Field(default_factory=list)
    matched_text_token: str
    detected_dose_text: str | None = None
    detected_frequency_text: str | None = None
    therapeutic_class: str = ""
    confidence: Literal["high", "medium"] = "high"


class BoxTextMatchResponse(BaseModel):
    lang: SupportedLang = "es"
    document_kind_detected: Literal["box", "prescription", "receipt"] = "box"
    detected_dose_text: str | None = None
    matches: list[BoxTextMatchItem] = Field(default_factory=list)
    note_es: str = ""


GuidelineLicenseClass = Literal[
    "public_domain_cc0",
    "public_domain_spl_cc0",
    "risp_public_smpc",
    "citation_only_original_synthesis",
]


class FormularyBadgeItem(BaseModel):
    drug_or_class_label: str
    access_tier: Literal["universal_public", "criteria_prior_auth", "specialist_program", "private_variable"]
    program_tag: str


class ClinicalGuidelineLocalDelta(BaseModel):
    country_iso2: str
    country_name_es: str
    authority_name_es: str
    program_label_es: str
    formulary_alignment_es: str
    key_local_nuances_es: list[str] = Field(default_factory=list)
    official_portal_url: str
    last_reviewed_iso: str = "2026-12-17"
    license_class: GuidelineLicenseClass = "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False] = False
    delta_specificity: Literal["domain_curated", "country_system_synthesized", "regional_fallback"] = "domain_curated"
    divergence_summary_es: str | None = None
    formulary_badges: list[FormularyBadgeItem] = Field(default_factory=list)


class TreatmentLineStep(BaseModel):
    line_code: Literal[
        "first_line",
        "second_line",
        "third_line_special",
        "rescue_symptomatic",
        "avoid_caution",
    ]
    line_label_es: str
    summary_es: str
    example_agents_es: list[str] = Field(default_factory=list)
    evidence_grade_es: str = ""
    matched_user_drugs_es: list[str] = Field(default_factory=list)


class DrugGuidelineMatchItem(BaseModel):
    """Exact bibliographic association between a queried drug and international guideline/line/grade."""
    drug_inn_en: str
    drug_display_es: str
    product_category: ProductCategory = "medication"
    matched: bool = True
    guideline_id: str | None = None
    condition_label_es: str
    treatment_line_code: Literal[
        "first_line",
        "first_line_comorbidity",
        "second_line",
        "third_line_special",
        "rescue_symptomatic",
        "avoid_caution",
        "no_guideline_match",
    ] = "no_guideline_match"
    treatment_line_label_es: str
    guideline_short_es: str
    recommendation_grade_es: str = ""
    grade_system_note_es: str = ""
    clinical_rationale_es: str = ""
    patient_plain_es: str = ""
    official_source_url: str | None = None
    secondary_matches_es: list[str] = Field(default_factory=list)
    multi_indication_ambiguity: bool = False
    indication_uncertainty_note_es: str | None = None


class ExploratorySelectableDrug(BaseModel):
    label_es: str
    query_value: str
    inn_en: str = ""
    already_in_regimen: bool = False
    chip_safety_status: Literal["compatible", "caution", "avoid", "already_active", "not_evaluated"] = "not_evaluated"
    chip_safety_reasons_es: list[str] = Field(default_factory=list)
    public_formulary_friendly: bool | None = None


class ExploratoryAlternativeItem(BaseModel):
    """Evidence-Based Medicine (MBE) exploratory alternative when primary 1st-line drug is unavailable/not tolerated."""
    option_id: str
    scenario_codes: list[Literal["unavailable", "intolerance", "contraindication", "add_on_control"]] = Field(
        default_factory=list
    )
    when_absent_or_needed_es: str
    drug_or_class_es: str
    example_inns_en: list[str] = Field(default_factory=list)
    example_drugs_es: list[str] = Field(default_factory=list)
    selectable_drugs: list[ExploratorySelectableDrug] = Field(default_factory=list)
    evidence_grade_es: str
    evidence_certainty_tier: Literal["high", "moderate", "conditional", "limited"] = "high"
    evidence_scale_note_es: str = ""
    benefit_vs_first_line_es: str
    usage_recommendations_es: list[str] = Field(default_factory=list)
    cautions_and_monitoring_es: list[str] = Field(default_factory=list)
    patient_plain_es: str
    official_source_url: str
    already_in_regimen: bool = False
    linked_active_drugs_en: list[str] = Field(default_factory=list)
    linked_active_drugs_es: list[str] = Field(default_factory=list)
    replaces_active_drugs_en: list[str] = Field(default_factory=list)
    replaces_active_drugs_es: list[str] = Field(default_factory=list)
    profile_safety_status: Literal[
        "compatible_basic",
        "caution_in_profile",
        "already_active",
        "not_evaluated",
    ] = "not_evaluated"
    profile_safety_notes_es: list[str] = Field(default_factory=list)


class ClinicalGuidelineRef(BaseModel):
    guideline_id: str
    domain_code: str
    domain_label_es: str
    title_es: str
    organization: str
    evidence_year: int
    official_source_url: str
    license_class: GuidelineLicenseClass = "citation_only_original_synthesis"
    verbatim_text_allowed: Literal[False] = False
    last_clinical_review_iso: str = "2026-12-17"
    is_umbrella: bool = False
    update_cadence_tier: Literal["annual_living", "biennial", "major_revision"] = "biennial"
    matched_drugs_es: list[str] = Field(default_factory=list)
    first_line_summary_es: str
    key_decision_anchors_es: list[str] = Field(default_factory=list)
    avoid_or_caution_es: list[str] = Field(default_factory=list)
    monitoring_anchors_es: list[str] = Field(default_factory=list)
    related_exam_ids: list[str] = Field(default_factory=list)
    local_delta: ClinicalGuidelineLocalDelta | None = None
    match_reason_es: str = ""
    treatment_lines: list[TreatmentLineStep] = Field(default_factory=list)
    preferred_combinations_es: list[str] = Field(default_factory=list)
    avoid_combinations_es: list[str] = Field(default_factory=list)
    reference_goals_es: list[str] = Field(default_factory=list)
    patient_plain_summary_es: str = ""
    patient_questions_es: list[str] = Field(default_factory=list)
    exploratory_alternatives: list[ExploratoryAlternativeItem] = Field(default_factory=list)


class LabThresholdBracket(BaseModel):
    bracket_id: str
    bracket_label_es: str
    severity_tone: Literal["normal", "caution", "warning", "critical"] = "normal"
    clinical_meaning_es: str
    drug_considerations_es: str
    source_citation_es: str


class LabExamReferenceItem(BaseModel):
    """Strictly No-SaMD dual-lens laboratory guide (zero patient numeric inputs)."""
    exam_id: str
    category_code: Literal["organ_safety", "therapeutic_monitoring", "efficacy_control", "micronutrients"]
    category_label_es: str
    title_clinical_es: str
    title_patient_es: str
    short_code: str
    typical_timing_es: str
    linked_drugs_es: list[str] = Field(default_factory=list)
    linked_reason_es: str = ""
    one_sentence_es: str
    what_it_is_es: str
    what_it_is_not_es: str
    hold_pill_until_after_draw: bool = False
    hold_pill_instruction_es: str | None = None
    fasting_required_es: str = ""
    exam_day_prep_steps_es: list[str] = Field(default_factory=list)
    expected_timeline_es: str = ""
    do_not_stop_reminder_es: str = ""
    doctor_questions_es: list[str] = Field(default_factory=list)
    reference_brackets: list[LabThresholdBracket] = Field(default_factory=list)
    reference_source_label_es: str = ""
    reference_source_url: str = ""
    evidence_year: int = 2024
    no_samd_note_es: str = (
        "Referencia bibliográfica de guías y fichas técnicas (No-SaMD). "
        "Concomitant Pascal no recibe ni interpreta cifras numéricas personales de laboratorio."
    )


class GuidelineCatalogResponse(BaseModel):
    lang: SupportedLang = "es"
    country_iso2: str
    country_name_es: str
    include_local_delta: bool = False
    supported_local_countries: list[dict[str, str]] = Field(default_factory=list)
    guidelines: list[ClinicalGuidelineRef] = Field(default_factory=list)


class LabReferenceCatalogResponse(BaseModel):
    lang: SupportedLang = "es"
    no_samd_notice_es: str
    matched_only: bool = False
    exams: list[LabExamReferenceItem] = Field(default_factory=list)


class VaccineSafetyAlert(BaseModel):
    alert_id: str
    severity: Literal["priority", "moderate", "info"]
    category: Literal[
        "live_vaccine_block",
        "timing_optimization",
        "injection_safety",
        "pediatric_safety",
        "pregnancy",
        "allergy",
        "preventive_myth",
    ]
    trigger_drugs_es: list[str] = Field(default_factory=list)
    headline_es: str
    patient_message_es: str
    clinical_message_es: str
    action_es: str
    evidence_basis_es: str


class VaccineCatalogItem(BaseModel):
    vaccine_id: str
    name_es: str
    short_label_es: str
    vaccine_type: Literal["inactivated_recombinant_mrna", "live_attenuated"]
    platform_label_es: str
    target_diseases_es: str
    relevance_tier: Literal["priority", "avoid_live", "routine_stage", "optional_travel"]
    match_reasons_es: list[str] = Field(default_factory=list)
    pregnancy_status: Literal["recommended", "contraindicated", "case_by_case"]
    pregnancy_note_es: str
    schedule_summary_es: str
    patient_summary_es: str
    clinical_notes_es: str
    allergy_guidance_es: str
    expected_side_effects_es: list[str] = Field(default_factory=list)
    red_flag_side_effects_es: list[str] = Field(default_factory=list)
    local_country_note_es: str | None = None
    evidence_basis_es: str
    official_source_url: str


class VaccineAllergyItem(BaseModel):
    allergy_id: str
    title_es: str
    is_myth: bool
    matches_user_profile: bool = False
    badge_es: str
    summary_patient_es: str
    summary_clinical_es: str
    affected_vaccines_es: str
    action_es: str


class VaccineSideEffectTier(BaseModel):
    tier: Literal["expected_24_48h", "urgent_immediate_or_delayed"]
    title_es: str
    timeframe_es: str
    items_es: list[str] = Field(default_factory=list)
    guidance_patient_es: str
    guidance_clinical_es: str


class LocalVaccineProgramOverlay(BaseModel):
    country_iso2: str
    country_name_es: str
    authority_name_es: str
    program_label_es: str
    overview_es: str
    highlights_es: list[str] = Field(default_factory=list)
    official_portal_url: str
    last_reviewed_iso: str = "2026-12-14"


class VaccineGuidancePayload(BaseModel):
    lang: SupportedLang = "es"
    disclaimer_es: str
    stage_label_es: str
    inferred_risk_labels_es: list[str] = Field(default_factory=list)
    has_summary_banner_alert: bool = False
    summary_banner_headline_es: str | None = None
    summary_banner_detail_es: str | None = None
    summary_banner_severity: Literal["priority", "moderate", "info"] = "info"
    local_program: LocalVaccineProgramOverlay
    supported_countries: list[dict[str, str]] = Field(default_factory=list)
    safety_alerts: list[VaccineSafetyAlert] = Field(default_factory=list)
    vaccines: list[VaccineCatalogItem] = Field(default_factory=list)
    allergy_matrix: list[VaccineAllergyItem] = Field(default_factory=list)
    side_effects_guide: list[VaccineSideEffectTier] = Field(default_factory=list)
    questions_for_clinic_es: list[str] = Field(default_factory=list)
    emergency_number_es: str = "112 / 911"
    adr_portal_name_es: str = ""
    adr_portal_url: str = ""
    last_reviewed_iso: str = "2026-12-14"


class TypicalRegimenItem(BaseModel):
    regimen_id: str
    label_es: str
    indication_es: str
    dose_value: float
    unit: str
    frequency_code: str
    duration_days_hint: int | None = None
    population: Literal[
        "adult",
        "older_adult",
        "pediatric",
        "renal_ckd",
        "renal_hd_crrt",
        "hepatic_child",
        "nutrition_route",
        "icu_arc",
    ] = "adult"
    note_es: str | None = None


class LiquidConcentrationItem(BaseModel):
    conc_id: str
    label_es: str
    conc_mg: float
    conc_ml: float
    mg_per_ml: float
    is_concentrated_drops: bool = False
    storage_note_es: str = ""


class PosologyCapBreakdown(BaseModel):
    source_kind: Literal[
        "adult_label",
        "renal",
        "hepatic",
        "older_adult",
        "pediatric",
        "ddi",
        "exposure",
        "pgx",
        "nutrition",
        "metabolic",
    ]
    max_daily_dose: float
    unit: str
    reason_es: str
    source: str


class DrugPosologyReference(BaseModel):
    inn_en: str
    inn_es: str
    coverage_tier: Literal["curated_v1", "class_reference"]
    coverage_badge_es: str
    canonical_unit: str
    allowed_units: list[str]
    confusable_units: list[str] = Field(default_factory=list)
    default_frequency_code: str
    allowed_frequencies: list[str]
    forbidden_frequencies: list[str] = Field(default_factory=list)
    typical_regimens: list[TypicalRegimenItem] = Field(default_factory=list)
    min_plausible_single_dose: float | None = None
    max_single_dose: float | None = None
    max_daily_dose: float | None = None
    max_weekly_dose: float | None = None
    max_course_days: int | None = None
    effective_max_daily_dose: float | None = None
    effective_cap_reason_es: str | None = None
    is_contraindicated_in_profile: bool = False
    contraindication_reason_es: str | None = None
    cap_breakdown: list[PosologyCapBreakdown] = Field(default_factory=list)
    requires_concentration_for_ml: bool = False
    liquid_concentrations: list[LiquidConcentrationItem] = Field(default_factory=list)
    pediatric_mg_kg_day_range: list[float] | None = None
    pediatric_mg_kg_day_max: float | None = None
    pediatric_max_single_mg_kg: float | None = None
    pediatric_absolute_max_daily_mg: float | None = None
    pediatric_contra_note_es: str | None = None
    allow_tablet_split: bool = True
    is_narrow_ti: bool = False
    high_alert_note_es: str | None = None
    organ_and_age_cues_es: list[str] = Field(default_factory=list)
    fdc_known_acetaminophen_mg: float | None = None
    official_source: str
    official_reference_url: str | None = None
    last_reviewed_iso: str = "2026-12-14"


class PosologyAlert(BaseModel):
    alert_id: str
    rule_id: Literal[
        "WEEKLY_AS_DAILY_TRAP",
        "TENFOLD_DECIMAL_OUTLIER",
        "UNIT_SCALE_MISMATCH",
        "CEILING_OR_DURATION_EXCEEDED",
        "ORGAN_OR_AGE_CAP_EXCEEDED",
        "PEDIATRIC_MG_KG_AND_LIQUID_TRAP",
        "DUPLICATE_INGREDIENT_DAILY_SUM",
        "DDI_DEPENDENT_MAX_DOSE",
        "FORMULATION_SPLIT_OR_TIMING_TRAP",
        "SAME_CLASS_DUPLICATE_POSOLOGY",
        "ALLERGY_OR_CONTRAINDICATION",
        "ISMP_NOTATION_OR_HIGH_ALERT",
        "PGX_DOSE_OR_CONTRAINDICATION",
        "PGX_EXPLORATORY_CONFIRM_REQUIRED",
        "HOSPITAL_4AXIS_SAFETY",
    ]
    severity: Literal["critical", "major", "caution"]
    drug_inn_en: str
    drug_inn_es: str
    title_es: str
    detail_es: str
    suggested_check_es: str
    source: str


HospitalAxisId = Literal["renal", "hepatic", "metabolic_electrolyte", "nutritional_route"]
HospitalAxisStatus = Literal["critical", "caution", "monitor", "clear", "not_triggered"]
HospitalFindingSeverity = Literal["critical", "major", "moderate", "info"]
RouteTubeCompatibility = Literal[
    "not_applicable",
    "compatible_with_precaution",
    "hold_feed_or_separate",
    "do_not_crush_seek_alt",
    "avoid_enteral_needs_iv_bridge",
    "y_site_or_tpn_incompatibility",
]


class HospitalSafetyFinding(BaseModel):
    finding_id: str
    axis: HospitalAxisId
    severity: HospitalFindingSeverity
    trigger_flags: list[str] = Field(default_factory=list)
    drug_inn_en: str | None = None
    drug_inn_es: str | None = None
    involved_drugs_es: list[str] = Field(default_factory=list)
    involved_drugs_en: list[str] = Field(default_factory=list)
    mechanism_code: str
    route_tube_status: RouteTubeCompatibility = "not_applicable"
    title_es: str
    clinical_detail_es: str
    patient_summary_es: str
    action_cue_es: str
    monitoring_cues_es: list[str] = Field(default_factory=list)
    linked_lab_exam_ids: list[str] = Field(default_factory=list)
    source_citation: str
    official_reference_url: str | None = None
    structured_options: list[TherapeuticOption] = Field(default_factory=list)
    attenuated_by_care_goal: bool = False


class HospitalAxisSummaryCard(BaseModel):
    axis: HospitalAxisId
    axis_label_es: str
    status: HospitalAxisStatus
    active_triggers: list[str] = Field(default_factory=list)
    active_trigger_labels_es: list[str] = Field(default_factory=list)
    critical_count: int = 0
    major_count: int = 0
    moderate_count: int = 0
    headline_es: str
    key_monitoring_es: list[str] = Field(default_factory=list)
    affected_drugs_es: list[str] = Field(default_factory=list)


class HospitalSafetyAssessment(BaseModel):
    """4-Axis Categorical Inpatient/Complex-Care Safety Reference (0% PHI · No-SaMD · Clean-Room)."""

    care_setting: CareSetting = "outpatient"
    care_goal: CareGoal = "standard"
    care_goal_banner_es: str | None = None
    attenuated_findings_count: int = 0
    overall_status: HospitalAxisStatus = "clear"
    total_findings: int = 0
    critical_count: int = 0
    major_count: int = 0
    moderate_count: int = 0
    summary_headline_clinical_es: str
    summary_headline_patient_es: str
    axis_cards: list[HospitalAxisSummaryCard] = Field(default_factory=list)
    findings: list[HospitalSafetyFinding] = Field(default_factory=list)
    priority_monitoring_cues_es: list[str] = Field(default_factory=list)
    npo_or_route_bridge_drugs_es: list[str] = Field(default_factory=list)
    do_not_crush_drugs_es: list[str] = Field(default_factory=list)
    current_alert_ids: list[str] = Field(default_factory=list)
    current_alert_severities: dict[str, str] = Field(default_factory=dict)
    no_samd_notice_es: str
    last_reviewed_iso: str = "2026-12-22"


class HeldPillarRestartItem(BaseModel):
    """Non-prescriptive structured restart review item for chronic therapies paused during acute crisis (SADMANS)."""

    medication_input: str
    inn_en: str | None = None
    display_es: str
    pillar_group_es: str
    restart_readiness: Literal["ready_for_clinician_review", "defer_acute_barrier_active"]
    blocking_barriers_es: list[str] = Field(default_factory=list)
    review_guidance_es: str
    prerequisite_checks_es: list[str] = Field(default_factory=list)
    source_citation_es: str = "KDIGO AKI · ADA Standards · ESC HF · Conciliación Terapéutica"


class LongitudinalRoundDelta(BaseModel):
    """Stateless shift-to-shift diff (`finding_delta`) & SADMANS restart checklist (0% PHI · No-SaMD)."""

    previous_round_label: str = "Ronda previa"
    total_current_alerts: int = 0
    new_alert_ids: list[str] = Field(default_factory=list)
    escalated_alert_ids: list[str] = Field(default_factory=list)
    persistent_alert_ids: list[str] = Field(default_factory=list)
    resolved_alert_ids: list[str] = Field(default_factory=list)
    current_alert_ids: list[str] = Field(default_factory=list)
    current_alert_severities: dict[str, str] = Field(default_factory=dict)
    new_alert_titles_es: list[str] = Field(default_factory=list)
    escalated_alert_titles_es: list[str] = Field(default_factory=list)
    fatigue_reduction_pct: float = 0.0
    headline_es: str
    held_pillar_restart_checklist: list[HeldPillarRestartItem] = Field(default_factory=list)
    privacy_notice_es: str = (
        "Comparación longitudinal 100 % sin estado en servidor (0 % PHI): "
        "procesa únicamente IDs anónimos de alertas de la ronda previa enviados desde la sesión local."
    )


class AnalyzeResponse(BaseModel):
    app_name: str = "Concomitant Pascal"
    lang: SupportedLang = "es"
    disclaimer_es: str
    overall_vigilance_level: VigilanceLevel
    overall_headline_patient_es: str
    overall_headline_caregiver_es: str = ""
    overall_headline_clinical_es: str
    incomplete_coverage_warning_es: str | None = None
    friendly_guide: PatientFriendlyGuide | None = None
    profile_echo: PatientProfileInput
    declared_conditions_echo: list[DeclaredConditionContext] = Field(default_factory=list)
    country_context: CountryContext
    drugs: list[DrugVigilanceSummary]
    duplicate_alerts: list[DuplicateIngredientAlert] = Field(default_factory=list)
    allergy_alerts: list[AllergyAlert] = Field(default_factory=list)
    anticholinergic_burden: AnticholinergicBurdenSummary | None = None
    driving_safety: DrivingSafetySummary | None = None
    pediatric_liquid_alerts: list[PediatricLiquidAlert] = Field(default_factory=list)
    family_comparisons: list[FamilyAlternativeComparison] = Field(default_factory=list)
    before_first_dose: BeforeFirstDoseSummary | None = None
    interactions: list[InteractionFinding]
    phenoconversions: list[PhenoconversionEvent]
    exposure_alerts: list[ExposureAlert] = Field(default_factory=list)
    faers_co_reported_pairs: list[FaersPairSignal] = Field(default_factory=list)
    pathway_map: list[PathwayNode]
    regimen_coherence: RegimenCoherenceSummary | None = None
    daily_schedule: DailySchedulePlan | None = None
    symptom_correlations: list[SymptomCorrelation] = Field(default_factory=list)
    symptom_triage: list[SymptomTriageItem] = Field(default_factory=list)
    passive_adr_assessment: PassiveAdrAssessment | None = None
    monitoring_orders: list[MonitoringOrder] = Field(default_factory=list)
    lab_exam_guides: list[LabExamReferenceItem] = Field(default_factory=list)
    vaccine_guidance: VaccineGuidancePayload | None = None
    posology_references: list[DrugPosologyReference] = Field(default_factory=list)
    initial_posology_alerts: list[PosologyAlert] = Field(default_factory=list)
    clinical_guidelines: list[ClinicalGuidelineRef] = Field(default_factory=list)
    drug_guideline_matches: list[DrugGuidelineMatchItem] = Field(default_factory=list)
    clinical_brief_30s: ClinicalBrief30s | None = None
    teach_back_points_es: list[str] = Field(default_factory=list)
    combo_expansions_es: list[str] = Field(default_factory=list)
    red_flag_checklist_es: list[str] = Field(default_factory=list)
    symptoms_checklist_es: list[str] = Field(default_factory=list)
    practical_tips_summary_es: list[str] = Field(default_factory=list)
    consultation_questions: list[ConsultationQuestion]
    data_sources_used: list[str]
    source_health: list[SourceHealthItem] = Field(default_factory=list)
    unresolved_inputs: list[str] = Field(default_factory=list)
    knowledge_last_reviewed_iso: str = "2026-12-03"
    data_confidence: DataConfidenceAssessment | None = None
    graph_insights: RegimenGraphInsights | None = None
    hospital_safety: HospitalSafetyAssessment | None = None
    organ_load_profile: "OrganLoadProfile | None" = None
    longitudinal_delta: LongitudinalRoundDelta | None = None


class DrugSearchItem(BaseModel):
    inn_en: str
    inn_es: str
    rxcui: str | None = None
    product_category: ProductCategory = "medication"
    supplement_subtype: SupplementSubtype | None = None
    dual_regulatory_status: bool = False
    regulatory_status_note_es: str | None = None
    preferred_add_value: str | None = None
    therapeutic_class_es: str
    patient_role_es: str = ""
    default_indications: list[str] = Field(default_factory=list)
    matched_alias: str | None = None
    is_combo: bool = False
    combo_ingredients_es: list[str] = Field(default_factory=list)
    has_cpic_guideline: bool = False
    source: Literal["local", "rxnorm_live"] = "local"


class PresetRegimen(BaseModel):
    id: str
    title_es: str
    subtitle_es: str
    medications: list[str]
    chronic_medications: list[str] = Field(default_factory=list)
    default_purposes: dict[str, str] = Field(default_factory=dict)
    default_sources: dict[str, PrescriptionSource] = Field(default_factory=dict)
    suggested_age_band: AgeBand
    suggested_country_iso2: str
    patient_focus_es: str = ""
    caregiver_focus_es: str = ""
    clinical_focus_es: str


class PilotFeedbackRequest(BaseModel):
    """Strictly 0%-PHI structured pilot feedback (enums + rating only, zero free text)."""
    role: Literal["patient", "caregiver", "clinician", "pharmacist"] = "patient"
    country_iso2: str = Field(default="ES", min_length=2, max_length=2)
    helpfulness: int = Field(ge=1, le=5)
    category: Literal[
        "very_clear",
        "missing_brand",
        "interaction_helpful",
        "schedule_helpful",
        "confusing_ui",
        "other",
    ] = "very_clear"


class OrganBracketRow(BaseModel):
    bracket_label: str
    status: Literal["standard", "adjust_caution", "avoid_contraindicated", "specialist_dialysis"] = "standard"
    guidance_text: str


class PregnancyTrimesterGuide(BaseModel):
    overall_status: Literal["compatible_preferred", "caution_benefit_risk", "avoid_contraindicated", "limited_data"] = "limited_data"
    overall_label: str
    trimester_1: str
    trimester_2: str
    trimester_3: str
    clinical_summary: str


class LactationGuide(BaseModel):
    status: Literal["compatible", "caution", "avoid", "limited_data"] = "limited_data"
    status_label: str
    summary: str
    practical_tip: str


class QuickMonographResponse(BaseModel):
    """Bibliographic 1-drug or 1-supplement quick reference card (100% No-SaMD, 0% PHI)."""
    lang: SupportedLang = "es"
    inn_en: str
    display_name: str
    atc_code: str | None = None
    rxcui: str | None = None
    product_category: ProductCategory = "medication"
    supplement_subtype: SupplementSubtype | None = None
    dual_regulatory_status: bool = False
    regulatory_status_note_es: str | None = None
    rx_brand_examples: list[str] = Field(default_factory=list)
    supplement_examples: list[str] = Field(default_factory=list)
    category_label: str = "Medicamento"
    supplement_disclaimer: str | None = None
    therapeutic_class: str
    patient_role: str
    practical_tips: list[str] = Field(default_factory=list)
    red_flag_symptoms: list[str] = Field(default_factory=list)
    common_effects: list[str] = Field(default_factory=list)
    renal_brackets: list[OrganBracketRow] = Field(default_factory=list)
    renal_note: str
    hepatic_brackets: list[OrganBracketRow] = Field(default_factory=list)
    hepatic_note: str
    pregnancy: PregnancyTrimesterGuide
    lactation: LactationGuide
    guideline_matches: list[DrugGuidelineMatchItem] = Field(default_factory=list)
    official_links: list[dict[str, str]] = Field(default_factory=list)
    last_reviewed_iso: str = "2026-12-13"


class ProLicenseVerifyRequest(BaseModel):
    token: str = Field(..., min_length=16, max_length=600)


ProPlanTier = Literal[
    "pro_trial",
    "residente",
    "pro_clinico",
    "farmacia",
    "campus",
    "hospital_pilot",
    "hospital_servicio",
    "hospital_institucional",
]


class ProLicenseVerifyResponse(BaseModel):
    valid: bool
    plan: ProPlanTier | None = None
    holder_hint: str | None = None
    seats: int = 1
    issued_at_iso: str | None = None
    expires_at_iso: str | None = None
    days_remaining: int | None = None
    is_trial: bool = False
    hospital_enabled: bool = False
    features: list[str] = Field(default_factory=list)
    daily_quota: int | None = None
    jti: str | None = None
    key_id: str | None = None
    detail_es: str = ""


class HospitalUnlockRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=1200)


class HospitalUnlockResponse(BaseModel):
    unlocked: bool
    detail_es: str = ""


AnchorProtectionTier = Literal["protected_anchor", "caution_specialist", "modifiable"]
AnchorSourceKind = Literal["none", "pascal_guideline", "clinician_locked", "both"]
ConflictEdgeKind = Literal[
    "ddi_major",
    "ddi_moderate",
    "phenoconversion",
    "duplication",
    "organ_4axis",
    "pgx",
    "allergy",
]
OptimizerActionKind = Literal[
    "switch_drug",
    "dose_adjust",
    "schedule_space",
    "pause_temporary",
    "formulation_switch",
    "monitor_keep",
    "add_prophylaxis",
    "add_enabler",
    "deprescribe",
]


class OptionAuditProof(BaseModel):
    """FDA Criterion 4 / EU MDR transparent 4-pillar audit strip (strictly qualitative, zero opaque scores)."""

    epistemic_layer: EpistemicLayerCode = "E1_DIRECT"
    epistemic_label_es: str = "E1 · Evidencia directa"
    mechanism_summary_es: str = ""
    guideline_line_es: str = ""
    organ_state_summary_es: str = ""
    local_access_summary_es: str = ""
    evidence_caveat_es: str | None = None


class TargetMechanisticProfile(BaseModel):
    """Mechanistic target specification emitted under local scarcity or multi-organ dead-end (E3 · No-SaMD)."""

    therapeutic_goal_es: str
    required_mechanisms_es: list[str] = Field(default_factory=list)
    excluded_pathways_es: list[str] = Field(default_factory=list)
    example_reference_inns_es: list[str] = Field(default_factory=list)
    guideline_basis_es: str = ""
    epistemic_layer: EpistemicLayerCode = "E3_EXPLORATORY"
    no_samd_disclaimer_es: str = (
        "Perfil mecanístico orientativo de referencia profesional (Capa E3 · No-SaMD) ante restricciones múltiples o escasez local."
    )

OrganSystemId = Literal[
    "renal",
    "hepatic",
    "cardiac_qtc",
    "gi_bleeding",
    "cns_acb",
    "hematologic_immune",
]
OrganConvergenceBand = Literal["habitual", "vigilar", "atencion"]
OrganDrugRoleKind = Literal["protective_routine_check", "clearance_pathway", "additive_caution"]
OrganShiftStatus = Literal["none", "caution_monitor", "avoid_vulnerable_organ"]


class OrganContributorDrug(BaseModel):
    inn_en: str
    inn_es: str
    role_kind: OrganDrugRoleKind
    role_label_es: str
    is_never_stop: bool = False


class OrganSystemConvergenceItem(BaseModel):
    """Strictly categorical, bibliographic organ-convergence overview (No-SaMD · zero 0-100 scores)."""

    organ_id: OrganSystemId
    label_patient_es: str
    label_clinical_es: str
    band: OrganConvergenceBand = "habitual"
    band_label_patient_es: str = "Trabajo habitual"
    band_label_clinical_es: str = "Habitual"
    profile_vulnerability_active: bool = False
    vulnerability_label_es: str | None = None
    protective_count: int = 0
    clearance_count: int = 0
    caution_count: int = 0
    contributors: list[OrganContributorDrug] = Field(default_factory=list)
    patient_care_habits_es: list[str] = Field(default_factory=list)
    caregiver_watch_signs_es: list[str] = Field(default_factory=list)
    clinical_note_es: str = ""
    linked_lab_exam_id: str | None = None
    has_never_stop_drug: bool = False


class OrganLoadProfile(BaseModel):
    organs: list[OrganSystemConvergenceItem] = Field(default_factory=list)
    elevated_count: int = 0
    patient_headline_es: str = ""
    caregiver_headline_es: str = ""
    clinical_headline_es: str = ""
    no_samd_notice_es: str = (
        "Referencia bibliográfica de vías de procesamiento y vigilancia por órgano según fichas técnicas oficiales "
        "(No-SaMD · 0 % PHI). No evalúa daño orgánico ni sustituye exámenes ni criterio médico."
    )


class OrganConvergenceShift(BaseModel):
    organ_id: OrganSystemId
    label_es: str
    band_before: OrganConvergenceBand
    band_after: OrganConvergenceBand
    direction: Literal["improved", "unchanged", "worsened", "tradeoff_caution"] = "unchanged"
    clearance_count_before: int = 0
    clearance_count_after: int = 0
    caution_count_before: int = 0
    caution_count_after: int = 0
    added_drugs_es: list[str] = Field(default_factory=list)
    removed_drugs_es: list[str] = Field(default_factory=list)
    summary_es: str = ""


ConfidenceTierLevel = Literal[
    "level_1_guideline_mbe",
    "level_2_family_local",
    "level_3_irreducible_mus",
]

LocalAvailabilityLevelCode = Literal[
    "public_formulary_universal",
    "public_formulary_prior_auth",
    "hospital_restricted",
    "market_retail_private",
    "high_cost_special_program",
    "supply_shortage_active",
    "not_available",
]


class LocalFormularyOverlayInput(BaseModel):
    """Browser/IndexedDB-persisted local center or institutional stock formulary overlay (0% PHI · No-SaMD)."""

    unavailable_inns: list[str] = Field(default_factory=list, max_length=1500)
    preferred_inns: list[str] = Field(default_factory=list, max_length=1500)
    stocked_inns: list[str] = Field(default_factory=list, max_length=1500)
    stock_mode: Literal["open_overlay", "preferred_overlay", "strict_arsenal_whitelist"] = "open_overlay"
    institution_label_es: str | None = Field(default=None, max_length=100)
    formulary_version: str | None = Field(default=None, max_length=48)
    stock_snapshot_iso: str | None = Field(default=None, max_length=32)


class ExternalConditionAlternativeLineInput(BaseModel):
    """Bidirectional v2.3 Pascal Clínico therapeutic line handoff (0% PHI · closed INN names & bibliographic citations only)."""

    line_id: str = Field(..., min_length=2, max_length=64)
    line_tier: Literal["1L", "1L_alt", "2L", "enabler", "3L", "bridge_monitor"] = "2L"
    line_label_es: str = Field(..., min_length=2, max_length=160)
    required_inns_en: list[str] = Field(..., min_length=1, max_length=6)
    replaces_inns_en: list[str] = Field(default_factory=list, max_length=8)
    guideline_citation_es: str = Field(default="Pascal Clínico · Guía clínica de referencia", max_length=160)
    evidence_grade_es: str = Field(default="Línea externa Pascal Clínico v2.3", max_length=80)
    is_enabler_addon: bool = False
    monitoring_thresholds_es: list[str] = Field(default_factory=list, max_length=4)


class RegimenOptimizeRequest(AnalyzeRequest):
    """On-demand deterministic regimen replacement & conflict-graph simulation request (0% PHI · No-SaMD)."""

    active_disease_codes: list[str] = Field(default_factory=list, max_length=16)
    excluded_candidate_inns: list[str] = Field(default_factory=list, max_length=30)
    selected_problem_options: dict[str, str] = Field(default_factory=dict, max_length=250)
    local_formulary_overlay: LocalFormularyOverlayInput | None = None
    cima_shortage_inns: list[str] = Field(default_factory=list, max_length=40)
    external_condition_lines: list[ExternalConditionAlternativeLineInput] = Field(default_factory=list, max_length=12)
    drug_combo_origins: dict[str, str] = Field(default_factory=dict, max_length=40)
    decision_lens: ClinicalLensId = "bap_mbe_balanced"
    clinician_anchor_inns: list[str] = Field(default_factory=list, max_length=25)


class ExcludedCandidateItem(BaseModel):
    inn_en: str
    display_es: str


class SimulatedAlertCounts(BaseModel):
    total_risk_score: int = 0
    major_ddi: int = 0
    moderate_ddi: int = 0
    phenoconversions: int = 0
    pgx_actionable: int = 0
    allergies: int = 0
    duplications: int = 0
    organ_contra: int = 0
    hospital_4axis_critical: int = 0
    hospital_4axis_major: int = 0
    hospital_4axis_moderate: int = 0
    acb_total: int = 0


MbeEscalationSourceKind = Literal[
    "pascal_clinico_bridge",
    "internal_mbe_guideline",
    "curated_domain_ladder",
]
MbeEscalationItemStatus = Literal[
    "promoted_to_graph",
    "available_in_portfolio",
    "vetoed_by_safety_gate",
]


class SimulatedReplacementOption(BaseModel):
    option_id: str
    action_type: OptimizerActionKind
    source_drug_inn_en: str
    source_drug_es: str
    replacement_drug_inn_en: str | None = None
    replacement_drug_es: str | None = None
    title_es: str
    suitability_tier: Literal["optimal", "good_with_monitoring", "partial_improvement", "not_recommended"] = (
        "good_with_monitoring"
    )
    suitability_badge_es: str
    resolution_rung: int = 1
    resolution_status: Literal["eliminated", "mitigated_by_protocol", "monitored_anchor"] = "eliminated"
    rescue_kind: RescueKindCode | None = None
    epistemic_layer: EpistemicLayerCode = "E1_DIRECT"
    confirmed_formulation_code: ConfirmedFormulationCode | None = None
    monitoring_thresholds_es: list[str] = Field(default_factory=list)
    organ_shift_status: OrganShiftStatus = "none"
    organ_shift_warnings_es: list[str] = Field(default_factory=list)
    organ_shifts: list[OrganConvergenceShift] = Field(default_factory=list)
    suggested_resume_days: int | None = None
    risk_reduction_pct: int = 0
    alerts_before: SimulatedAlertCounts
    alerts_after: SimulatedAlertCounts
    resolves_alerts_es: list[str] = Field(default_factory=list)
    remaining_or_new_alerts_es: list[str] = Field(default_factory=list)
    mechanism_basis_es: str
    mbe_guideline_basis_es: str
    mbe_evidence_grade_es: str | None = None
    pgx_basis_es: str | None = None
    support_pillar_tags: list[str] = Field(default_factory=list)
    patient_state_fit_es: str
    local_formulary_note_es: str = ""
    suggested_timing_note_es: str | None = None
    monitoring_labs_es: list[str] = Field(default_factory=list)
    official_sources_es: str = ""
    evidence_pyramid_level: EvidencePyramidLevel = "nivel_2_protocol_pgx"
    evidence_pyramid_rank: Literal[1, 2, 3, 4] = 2
    evidence_pyramid_label_es: str = ""
    bap_evidence_weight_label_es: str = ""
    bap_viability_band_es: str = ""
    is_bap_recommended: bool = False
    bap_rationale_es: str = ""
    risk_profile_delta: ClinicalRiskProfileDelta | None = None
    is_mbe_standard_reference: bool = False
    pareto_frontier_rank: int = 0
    winning_lens_ids: list[ClinicalLensId] = Field(default_factory=list)
    minimax_regret_band: MinimaxRegretBand = "standard_viable"
    lens_advantage_tags_es: list[str] = Field(default_factory=list)
    mechanistic_footprint_es: str = ""
    smpc_tolerability_badge_es: str | None = None
    transition_pk_protocol: TransitionPkProtocol | None = None
    escalation_source: MbeEscalationSourceKind | None = None
    escalation_line_tier: str | None = None


class AlertDrugOptimizationGroup(BaseModel):
    drug_inn_en: str
    drug_inn_es: str
    input_query: str = ""
    therapeutic_function_es: str = ""
    declared_indication_es: str | None = None
    anchor_protection_tier: AnchorProtectionTier = "modifiable"
    anchor_protection_note_es: str = ""
    anchor_source: AnchorSourceKind = "none"
    anchor_evidence_rationale_es: str = ""
    anchor_evidence_citation_es: str = ""
    anchor_evidence_level: EvidencePyramidLevel | None = None
    conflict_score: int = 0
    conflict_degree: int = 0
    is_conflict_hub: bool = False
    active_alert_summaries_es: list[str] = Field(default_factory=list)
    options: list[SimulatedReplacementOption] = Field(default_factory=list)
    extended_viable_options: list[SimulatedReplacementOption] = Field(default_factory=list)
    total_viable_count: int = 0


class TherapeuticDomainCluster(BaseModel):
    domain_id: str
    label_es: str
    color_token: str = "slate"
    drug_inns_en: list[str] = Field(default_factory=list)


class ConflictGraphNode(BaseModel):
    node_id: str
    node_kind: Literal["drug", "patient_state", "disease_context", "syndrome_hyperedge"]
    label_es: str
    sublabel_es: str = ""
    inn_en: str | None = None
    severity: Literal["critical", "major", "moderate", "clear"] = "clear"
    conflict_score: int = 0
    conflict_degree: int = 0
    anchor_protection_tier: AnchorProtectionTier | None = None
    anchor_source: AnchorSourceKind = "none"
    anchor_evidence_rationale_es: str = ""
    anchor_evidence_citation_es: str = ""
    anchor_evidence_level: EvidencePyramidLevel | None = None
    is_conflict_hub: bool = False
    domain_id: str | None = None
    domain_label_es: str | None = None
    domain_color: str | None = None
    organ_roles: dict[str, str] = Field(default_factory=dict)


class ConflictGraphEdge(BaseModel):
    edge_id: str
    source_id: str
    target_id: str
    edge_kind: ConflictEdgeKind
    severity: Literal["critical", "major", "moderate"]
    label_es: str
    mechanism_es: str = ""
    problem_id: str | None = None


class GraphResolutionStep(BaseModel):
    option_id: str
    action_type: OptimizerActionKind
    source_drug_inn_en: str
    source_drug_es: str
    replacement_drug_inn_en: str | None = None
    replacement_drug_es: str | None = None
    summary_es: str
    mechanism_basis_es: str = ""
    mbe_basis_es: str = ""
    pgx_basis_es: str | None = None
    support_pillar_tags: list[str] = Field(default_factory=list)
    suggested_timing_note_es: str | None = None
    monitoring_labs_es: list[str] = Field(default_factory=list)
    suggested_resume_days: int | None = None
    resolution_rung: int = 1
    resolution_status: Literal["eliminated", "mitigated_by_protocol", "monitored_anchor"] = "eliminated"
    rescue_kind: RescueKindCode | None = None
    epistemic_layer: EpistemicLayerCode = "E1_DIRECT"
    confirmed_formulation_code: ConfirmedFormulationCode | None = None
    monitoring_thresholds_es: list[str] = Field(default_factory=list)
    organ_shift_status: OrganShiftStatus = "none"
    organ_shift_warnings_es: list[str] = Field(default_factory=list)
    evidence_pyramid_level: EvidencePyramidLevel = "nivel_2_protocol_pgx"
    evidence_pyramid_rank: Literal[1, 2, 3, 4] = 2
    evidence_pyramid_label_es: str = ""
    is_bap_recommended: bool = False
    transition_pk_protocol: TransitionPkProtocol | None = None


class GraphOptimizationPath(BaseModel):
    path_id: str
    strategy_kind: Literal["minimal_hub_change", "combined_optimal", "conservative_adjust"]
    title_es: str
    rationale_es: str
    changes_count: int = 0
    anchors_preserved: bool = True
    alerts_before: SimulatedAlertCounts
    alerts_after: SimulatedAlertCounts
    risk_reduction_pct: int = 0
    resolved_edge_ids: list[str] = Field(default_factory=list)
    mitigated_edge_ids: list[str] = Field(default_factory=list)
    monitored_anchor_edge_ids: list[str] = Field(default_factory=list)
    remaining_edge_ids: list[str] = Field(default_factory=list)
    steps: list[GraphResolutionStep] = Field(default_factory=list)
    residual_notes_es: list[str] = Field(default_factory=list)
    organ_shifts: list[OrganConvergenceShift] = Field(default_factory=list)
    pruned_redundant_steps_count: int = 0


class ConflictGraphPayload(BaseModel):
    active_alert_drug_count: int = 0
    hub_drug_inns_en: list[str] = Field(default_factory=list)
    nodes: list[ConflictGraphNode] = Field(default_factory=list)
    edges: list[ConflictGraphEdge] = Field(default_factory=list)
    optimal_paths: list[GraphOptimizationPath] = Field(default_factory=list)
    therapeutic_domains: list[TherapeuticDomainCluster] = Field(default_factory=list)
    graph_summary_es: str = ""


class ProblemResolutionOption(BaseModel):
    """Actionable or monitoring option evaluated for a single ConflictProblemItem (No-SaMD · 0% PHI)."""

    option_id: str
    action_type: OptimizerActionKind
    resolution_rung: int = 1
    resolution_status: Literal["eliminated", "mitigated_by_protocol", "monitored_anchor"] = "eliminated"
    source_drug_inn_en: str = ""
    source_drug_es: str = ""
    replacement_drug_inn_en: str | None = None
    replacement_drug_es: str | None = None
    title_es: str
    suitability_tier: Literal["optimal", "good_with_monitoring", "partial_improvement", "not_recommended"] = (
        "good_with_monitoring"
    )
    suitability_badge_es: str
    preserves_protected_anchors: bool = True
    is_default_selected: bool = False
    resolves_problem_ids: list[str] = Field(default_factory=list)
    auto_resolves_sibling_problem_ids: list[str] = Field(default_factory=list)
    persisting_or_new_conflict_titles_es: list[str] = Field(default_factory=list)
    organ_shift_status: OrganShiftStatus = "none"
    organ_shift_warnings_es: list[str] = Field(default_factory=list)
    organ_shifts: list[OrganConvergenceShift] = Field(default_factory=list)
    mechanism_basis_es: str
    mbe_guideline_basis_es: str
    mbe_evidence_grade_es: str | None = None
    pgx_basis_es: str | None = None
    support_pillar_tags: list[str] = Field(default_factory=list)
    patient_state_fit_es: str = ""
    suggested_timing_note_es: str | None = None
    suggested_resume_days: int | None = None
    monitoring_labs_es: list[str] = Field(default_factory=list)
    official_sources_es: str = ""
    rescue_kind: RescueKindCode | None = None
    epistemic_layer: EpistemicLayerCode = "E1_DIRECT"
    audit_proof: OptionAuditProof | None = None
    local_access_badge_es: str | None = None
    monitoring_role: Literal["primary_plan", "bridge_monitoring", "anchor_surveillance"] | None = None
    monitoring_thresholds_es: list[str] = Field(default_factory=list)
    confirmed_formulation_code: ConfirmedFormulationCode | None = None
    preserves_pathology_coverage: bool = True
    pathology_coverage_warning_es: str | None = None
    confidence_level: ConfidenceTierLevel = "level_1_guideline_mbe"
    local_availability_level: LocalAvailabilityLevelCode | None = None
    evidence_pyramid_level: EvidencePyramidLevel = "nivel_2_protocol_pgx"
    evidence_pyramid_rank: Literal[1, 2, 3, 4] = 2
    evidence_pyramid_label_es: str = ""
    bap_evidence_weight_label_es: str = ""
    bap_viability_band_es: str = ""
    is_bap_recommended: bool = False
    bap_rationale_es: str = ""
    risk_profile_delta: ClinicalRiskProfileDelta | None = None
    is_mbe_standard_reference: bool = False
    pareto_frontier_rank: int = 0
    winning_lens_ids: list[ClinicalLensId] = Field(default_factory=list)
    minimax_regret_band: MinimaxRegretBand = "standard_viable"
    lens_advantage_tags_es: list[str] = Field(default_factory=list)
    mechanistic_footprint_es: str = ""
    smpc_tolerability_badge_es: str | None = None
    transition_pk_protocol: TransitionPkProtocol | None = None
    escalation_source: MbeEscalationSourceKind | None = None
    escalation_line_tier: str | None = None


class MusConstraintItem(BaseModel):
    """Single minimal conflicting constraint inside a QuickXplain MUS certificate (No-SaMD · 0% PHI)."""

    constraint_id: str
    category_code: Literal["H1", "H2", "H3", "H4", "H5", "H6", "H7"]
    label_es: str
    explanation_es: str
    involved_drugs_es: list[str] = Field(default_factory=list)


class McsRepairLever(BaseModel):
    """Single Minimal Correction Subset (MCS) lever explaining what would restore feasibility."""

    lever_id: str
    relaxes_constraint_id: str
    action_label_es: str
    unlocks_hint_es: str
    requires_specialist: bool = False


class QuickXplainMusCertificate(BaseModel):
    """Deterministic QuickXplain Minimal Unsatisfiable Subset (MUS) + MCS repair levers (3-8 ms)."""

    problem_id: str
    is_unsatisfiable: bool = True
    mus_constraints: list[MusConstraintItem] = Field(default_factory=list)
    mcs_levers: list[McsRepairLever] = Field(default_factory=list)
    headline_es: str
    solver_runtime_ms: float = 0.0


class Level2FamilyLocalCandidate(BaseModel):
    """Level-2 Validated Functional Family x Local Availability candidate (strictly <= E2_MECHANISTIC · No-SaMD)."""

    inn_en: str
    display_es: str
    family_id: str
    family_label_es: str
    is_cross_family_bridge: bool = False
    bridge_rationale_es: str | None = None
    conservation_band_es: str
    availability_level: LocalAvailabilityLevelCode
    availability_badge_es: str
    route_class_es: str
    setting_compatible: bool = True
    formulation_note_es: str | None = None
    is_cima_shortage: bool = False
    alerts_after: SimulatedAlertCounts
    risk_reduction_pct: int = 0
    resolves_alerts_es: list[str] = Field(default_factory=list)
    remaining_or_new_alerts_es: list[str] = Field(default_factory=list)
    non_guideline_notice_es: str = (
        "Aproximación farmacológica Nivel 2 (Familia Funcional Validada × Disponibilidad Local): "
        "no equivale a una línea de guía clínica MBE curada."
    )
    smpc_verification_note_es: str = (
        "Verificar indicación aprobada, titulación y ficha técnica oficial (AEMPS/FDA/INVIMA/ISP) antes de conciliar."
    )
    epistemic_layer: Literal["E2_MECHANISTIC"] = "E2_MECHANISTIC"


class ThreeCornerParetoResolution(BaseModel):
    """3-Corner Dead-End Pareto Frontier: (A) Ideal MBE + access path, (B) Best local Level-2, (C) Level-3 MUS + monitoring."""

    corner_a_ideal_guideline_es: str
    corner_a_management_path_es: str
    corner_b_local_family_candidate: Level2FamilyLocalCandidate | None = None
    corner_b_summary_es: str
    corner_c_irreducible_protocol_es: str
    corner_c_specialist_referral_es: str


class ConflictProblemItem(BaseModel):
    """Canonical representation of ONE active interaction/conflict problem with explanation & ranked resolutions."""

    problem_id: str
    problem_number: int
    edge_kind: ConflictEdgeKind
    severity: Literal["critical", "major", "moderate"]
    affected_organ_axis: str = "general"
    affected_axis_label_es: str = "Seguridad farmacológica"
    is_hyperedge: bool = False
    graph_edge_ids: list[str] = Field(default_factory=list)
    involved_drug_inns_en: list[str] = Field(default_factory=list)
    involved_drugs_es: list[str] = Field(default_factory=list)
    patient_state_node_id: str | None = None
    patient_state_label_es: str | None = None
    title_es: str
    mechanism_short_es: str
    clinical_explanation_es: str
    touches_protected_anchor: bool = False
    protected_anchor_inns_en: list[str] = Field(default_factory=list)
    resolvability: Literal[
        "resolvable_modifiable",
        "resolvable_non_swap_preferred",
        "resolvable_specialist_caution",
        "irreducible_anchor_monitoring",
        "guideline_rescue_recommended",
        "monitoring_alternatives_exhausted",
    ] = "resolvable_modifiable"
    resolvability_note_es: str = ""
    is_dead_end_rescued: bool = False
    dead_end_reason_code: DeadEndReasonCode | None = None
    dead_end_banner_es: str | None = None
    target_mechanistic_profile: TargetMechanisticProfile | None = None
    linked_hub_drug_inn_en: str | None = None
    sibling_problem_ids: list[str] = Field(default_factory=list)
    recommended_option_id: str | None = None
    confidence_level: ConfidenceTierLevel = "level_1_guideline_mbe"
    mus_certificate: QuickXplainMusCertificate | None = None
    level2_family_fallback: list[Level2FamilyLocalCandidate] = Field(default_factory=list)
    three_corner_pareto: ThreeCornerParetoResolution | None = None
    options: list[ProblemResolutionOption] = Field(default_factory=list)
    extended_viable_options: list[ProblemResolutionOption] = Field(default_factory=list)
    total_viable_count: int = 0
    active_lens_id: ClinicalLensId = "bap_mbe_balanced"
    decision_geometry: DecisionGeometryKind = "robust_consensus"
    lens_consensus_summary_es: str = ""
    lens_winners_by_id: dict[str, str] = Field(default_factory=dict)


class GraphExplanationHighlight(BaseModel):
    highlight_kind: Literal["hub_leverage", "protected_anchor", "patient_state_constraint", "syndrome_hyperedge"]
    node_id: str
    label_es: str
    linked_problem_count: int = 0
    explanation_es: str


class GraphExplanationBlock(BaseModel):
    headline_es: str
    topology_summary_es: str
    hub_leverage_explanation_es: str | None = None
    anchor_protection_explanation_es: str | None = None
    organ_vulnerability_guardrail_es: str | None = None
    highlights: list[GraphExplanationHighlight] = Field(default_factory=list)
    reading_guide_es: str = (
        "Los nodos con borde punteado azul son hubs (concentran varios conflictos y suelen limpiar múltiples aristas con 1 ajuste); "
        "los nodos con candado son fármacos ancla protegidos; las aristas verdes punteadas muestran lo que queda resuelto por tu selección."
    )


class ProblemCoverageEntry(BaseModel):
    problem_id: str
    problem_title_es: str
    coverage_kind: Literal[
        "resolved_by_direct_action",
        "auto_resolved_by_sibling_action",
        "mitigated_by_protocol",
        "irreducible_anchor_monitoring",
        "unassigned",
    ]
    resolved_by_option_id: str | None = None
    resolved_by_problem_id: str | None = None
    action_summary_es: str
    monitoring_protocol_es: list[str] = Field(default_factory=list)


class CrossCandidateClash(BaseModel):
    clash_id: str
    severity: Literal["critical", "major", "moderate"]
    clash_kind: Literal[
        "new_ddi_between_candidates",
        "same_class_or_exact_duplication",
        "same_source_drug_conflicting_actions",
        "vulnerable_organ_stack_shift",
    ]
    source_problem_ids: list[str] = Field(default_factory=list)
    clashing_option_ids: list[str] = Field(default_factory=list)
    involved_drugs_es: list[str] = Field(default_factory=list)
    title_es: str
    explanation_es: str
    suggested_repair_problem_id: str | None = None
    suggested_repair_option_ids: list[str] = Field(default_factory=list)
    suggested_repair_summary_es: str | None = None


class RedundantSelectionHint(BaseModel):
    redundant_option_id: str
    problem_id: str
    covered_by_option_id: str
    message_es: str


class FullResolutionBundle(BaseModel):
    bundle_id: str
    is_custom_selection: bool = False
    verification_status: Literal[
        "verified_100pct_clean",
        "verified_with_anchor_monitoring",
        "pathology_abandonment_risk",
        "cross_candidate_conflict",
        "incomplete_coverage",
    ] = "verified_100pct_clean"
    status_badge_es: str
    summary_es: str
    total_problems_count: int = 0
    problems_actively_resolved_count: int = 0
    problems_auto_resolved_cascade_count: int = 0
    problems_mitigated_count: int = 0
    problems_anchor_monitoring_count: int = 0
    problems_unresolved_count: int = 0
    minimal_steps_count: int = 0
    redundant_steps_pruned_count: int = 0
    anchors_preserved: bool = True
    organ_shift_status: OrganShiftStatus = "none"
    organ_shift_summary_es: str | None = None
    organ_shifts: list[OrganConvergenceShift] = Field(default_factory=list)
    organ_load_after: OrganLoadProfile | None = None
    alerts_before: SimulatedAlertCounts
    alerts_after: SimulatedAlertCounts
    resolved_edge_ids: list[str] = Field(default_factory=list)
    mitigated_edge_ids: list[str] = Field(default_factory=list)
    monitored_anchor_edge_ids: list[str] = Field(default_factory=list)
    remaining_edge_ids: list[str] = Field(default_factory=list)
    steps: list[GraphResolutionStep] = Field(default_factory=list)
    problem_coverage: list[ProblemCoverageEntry] = Field(default_factory=list)
    anchor_monitoring_protocols_es: list[str] = Field(default_factory=list)
    cross_candidate_clashes: list[CrossCandidateClash] = Field(default_factory=list)
    redundant_selection_hints: list[RedundantSelectionHint] = Field(default_factory=list)
    resulting_regimen_inns_en: list[str] = Field(default_factory=list)
    resulting_regimen_display_es: list[str] = Field(default_factory=list)
    pathology_coverage_preserved: bool = True
    abandoned_pathology_warnings_es: list[str] = Field(default_factory=list)
    evidence_pyramid_counts: dict[str, int] = Field(default_factory=dict)
    bap_pyramid_summary_es: str = ""
    risk_profile_delta: ClinicalRiskProfileDelta | None = None
    active_lens_id: ClinicalLensId = "bap_mbe_balanced"
    active_lens_label_es: str = ""
    pyramid_shift_vs_mbe_es: str | None = None
    adr_tolerability_after: AdrTolerabilityClusterProfile | None = None


class DisambiguationChoiceChip(BaseModel):
    """Single neutral clinician-confirmation choice chip for high-VoI ambiguous drugs (0% PHI · No-SaMD)."""

    choice_id: str
    label_es: str
    impact_hint_es: str
    condition_id: ClinicalConditionCode
    time_phase: ConditionTimePhase = "unspecified"


class DisambiguationPromptItem(BaseModel):
    """Active VoI clarification prompt emitted ONLY when an undeclared drug in conflict changes hard constraints."""

    prompt_id: str
    pivot_drug_inn_en: str
    pivot_drug_es: str
    question_es: str
    has_hard_constraint_divergence: bool = False
    minimax_default_note_es: str
    choices: list[DisambiguationChoiceChip] = Field(default_factory=list)


class PortfolioLineTransitionItem(BaseModel):
    """Single condition-scoped mono or atomic multi-drug therapeutic line transition."""

    condition_id: str
    condition_label_es: str
    line_id: str
    line_tier: Literal["1L", "1L_alt", "2L", "enabler", "3L", "bridge_monitor"]
    line_label_es: str
    transition_kind: Literal[
        "keep_line",
        "atomic_multi_drug_switch",
        "single_drug_switch",
        "deescalate_regimen",
        "add_enabler",
    ]
    from_inns_en: list[str] = Field(default_factory=list)
    to_inns_en: list[str] = Field(default_factory=list)
    from_display_es: list[str] = Field(default_factory=list)
    to_display_es: list[str] = Field(default_factory=list)
    guideline_citation_es: str
    evidence_grade_es: str
    local_access_tier_es: str
    monitoring_thresholds_es: list[str] = Field(default_factory=list)


class PortfolioLineCandidate(BaseModel):
    """Pareto-verified joint therapeutic-line portfolio across all coupled clinical problems."""

    portfolio_id: str
    rank_label_es: str
    pareto_frontier_rank: int = 1
    evidence_tier_summary_es: str
    local_access_summary_es: str
    pleiotropic_shared_inns_en: list[str] = Field(default_factory=list)
    transitions: list[PortfolioLineTransitionItem] = Field(default_factory=list)
    resulting_regimen_inns_en: list[str] = Field(default_factory=list)
    resulting_regimen_display_es: list[str] = Field(default_factory=list)
    alerts_before: SimulatedAlertCounts
    alerts_after: SimulatedAlertCounts
    risk_reduction_pct: int = 0
    epistemic_layer: EpistemicLayerCode = "E1_DIRECT"


class PortfolioOptimizationSummary(BaseModel):
    """Level-1 Joint Disease-Line Portfolio Solver summary (34-country availability + 5D Pareto · No-SaMD)."""

    evaluated_problems_count: int = 0
    connected_components_count: int = 0
    solver_strategy: Literal["branch_and_bound_exact", "beam_search_deterministic"] = "branch_and_bound_exact"
    solver_runtime_ms: float = 0.0
    country_iso2: str = "CL"
    country_formulary_short: str = ""
    minimax_safe_note_es: str | None = None
    external_lines_evaluated_count: int = 0
    portfolios: list[PortfolioLineCandidate] = Field(default_factory=list)


class MbeEscalationSummaryItem(BaseModel):
    """Single 2nd/3rd-line MBE or Pascal Clínico escalation line evaluated for the current regimen (0% PHI · No-SaMD)."""

    escalation_id: str
    source_kind: MbeEscalationSourceKind
    status: MbeEscalationItemStatus
    line_tier: str = "2L"
    title_es: str
    from_inns_en: list[str] = Field(default_factory=list)
    from_display_es: list[str] = Field(default_factory=list)
    to_inns_en: list[str] = Field(default_factory=list)
    to_display_es: list[str] = Field(default_factory=list)
    guideline_citation_es: str = ""
    evidence_grade_es: str = ""
    safety_note_es: str = ""


class MbeEscalationLayerSummary(BaseModel):
    """Orthogonal MBE / Pascal Clínico Escalation Layer summary attached to RegimenOptimizeResponse (0% PHI · No-SaMD)."""

    activated: bool = False
    external_bridge_lines_received: int = 0
    external_bridge_lines_promoted_to_graph: int = 0
    internal_mbe_escalations_promoted: int = 0
    matched_guideline_ids: list[str] = Field(default_factory=list)
    available_escalation_items: list[MbeEscalationSummaryItem] = Field(default_factory=list)
    headline_es: str = ""


class SuppressedCandidateTraceItem(BaseModel):
    """FDA Non-Device CDS Criterion-4 audit trace explaining WHY a candidate was vetoed by the Single Admissibility Gate."""

    source_inn_en: str
    candidate_inn_en: str
    candidate_display_es: str
    origin_lane: Literal[
        "level_0_direct",
        "pgx_cpic_switch",
        "level_1_rescue",
        "level_1_portfolio",
        "level_2_family_local",
    ]
    veto_gate_codes: list[str] = Field(default_factory=list)
    rule_id: str | None = None
    reason_es: str
    source_citation_es: str = ""


class RegimenOptimizeResponse(BaseModel):
    lang: SupportedLang = "es"
    alert_drug_count: int = 0
    show_conflict_graph: bool = False
    inferred_disease_codes: list[str] = Field(default_factory=list)
    active_disease_labels_es: list[str] = Field(default_factory=list)
    resolved_condition_codes: list[ClinicalConditionCode] = Field(default_factory=list)
    active_condition_labels_es: list[str] = Field(default_factory=list)
    excluded_candidates: list[ExcludedCandidateItem] = Field(default_factory=list)
    suppressed_candidates_trace: list[SuppressedCandidateTraceItem] = Field(default_factory=list)
    patient_state_tags_es: list[str] = Field(default_factory=list)
    baseline_alerts: SimulatedAlertCounts
    headline_es: str
    drug_groups: list[AlertDrugOptimizationGroup] = Field(default_factory=list)
    conflict_graph: ConflictGraphPayload | None = None
    organ_load_before: OrganLoadProfile | None = None
    conflict_problems: list[ConflictProblemItem] = Field(default_factory=list)
    graph_explanation: GraphExplanationBlock | None = None
    default_full_bundle: FullResolutionBundle | None = None
    custom_verified_bundle: FullResolutionBundle | None = None
    disambiguation_prompts: list[DisambiguationPromptItem] = Field(default_factory=list)
    portfolio_optimization: PortfolioOptimizationSummary | None = None
    cima_shortage_warnings_es: list[str] = Field(default_factory=list)
    local_formulary_overlay_active: bool = False
    mus_dead_end_count: int = 0
    external_condition_lines_count: int = 0
    active_lens_id: ClinicalLensId = "bap_mbe_balanced"
    available_lenses: list[ClinicalLensDescriptor] = Field(default_factory=list)
    adr_tolerability_before: AdrTolerabilityClusterProfile | None = None
    clinician_anchor_inns: list[str] = Field(default_factory=list)
    mbe_escalation_layer: MbeEscalationLayerSummary | None = None
    no_samd_notice_es: str = (
        "Simulación farmacológica comparativa basada en fichas técnicas oficiales, guías MBE y grafo multicapa "
        "(No-SaMD · 0 % PHI). No sustituye el criterio del médico tratante ni la conciliación clínica individual."
    )


AnalyzeResponse.model_rebuild()
