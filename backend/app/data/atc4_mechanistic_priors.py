"""ATC-L4 Homogeneous Mechanistic Prior Templates & INN-Stem Zero-Shot Inference (v2.32.0).

Clean-Room pharmacological priors (WHO ATC taxonomy · FDA SPL / EMA EPAR class pharmacology · IUPHAR targets).
- Covers homogeneous non-*X ATC-L4 classes so newly added or partially curated drugs inherit calibrated
  PK/PD/target priors with explicit intra-class epistemic uncertainty (sigma_pk, sigma_pd).
- Provides INN-stem zero-shot mapping for drugs not yet registered in DRUG_BY_INN_EN (e.g. '-gliflozin',
  '-prazan', '-sartan', '-xaban'), always stamped E2_MECHANISTIC / E3_EXPLORATORY.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Atc4MechanisticPrior:
    """Class-level pharmacological template for a homogeneous ATC-L4 bucket."""

    atc4: str
    class_label_es: str
    targets: dict[str, float] = field(default_factory=dict)
    physiological_goals: tuple[str, ...] = ()
    phi_pd: dict[str, float] = field(default_factory=dict)
    # Default PK medians (None = not fixed at class level; hydrated from drug/subclass)
    f_e_act: float | None = None
    f_h: float | None = None
    e_h: float | None = None
    f_b: float | None = None
    d_ph: float = 0.0
    q_cat: float = 0.0
    c_donor: float = 0.0
    nti_score: float = 0.0
    sigma_pk: float = 0.28
    sigma_pd: float = 0.14


# Curated templates for major homogeneous ATC-L4 classes across the 1,170-INN cube
ATC4_MECHANISTIC_PRIORS: dict[str, Atc4MechanisticPrior] = {
    # --- Alimentary / Gastric / Metabolic ---
    "A02AD": Atc4MechanisticPrior(
        "A02AD", "Antiácidos Al/Mg",
        targets={"GASTRIC_HCL": -0.35},
        physiological_goals=("gastric_acid_suppression",),
        phi_pd={"gastric_ph": 0.25, "magnesium": 0.35},
        f_e_act=0.10, c_donor=0.90, sigma_pd=0.10,
    ),
    "A02BA": Atc4MechanisticPrior(
        "A02BA", "Antagonistas H2",
        targets={"HRH2": -0.85},
        physiological_goals=("gastric_acid_suppression",),
        phi_pd={"gastric_ph": 0.45},
        f_e_act=0.70, f_h=0.30, sigma_pd=0.10,
    ),
    "A02BC": Atc4MechanisticPrior(
        "A02BC", "IBP / P-CAB (inhibidores bomba de protones)",
        targets={"ATP4A": -0.95},
        physiological_goals=("gastric_acid_suppression",),
        phi_pd={"gastric_ph": 0.95, "magnesium": -0.45, "sodium": -0.25},
        f_e_act=0.05, f_h=0.95, f_b=0.95, sigma_pd=0.08,
    ),
    "A03FA": Atc4MechanisticPrior(
        "A03FA", "Procinéticos GI",
        targets={"DRD2": -0.75, "HTR4": 0.50},
        physiological_goals=("gi_motility_antiemetic",),
        phi_pd={"qtc": 0.35, "cns_sed": 0.30},
        f_e_act=0.25, f_h=0.75, sigma_pd=0.22,
    ),
    "A04AA": Atc4MechanisticPrior(
        "A04AA", "Antieméticos antagonistas 5-HT3",
        targets={"HTR3A": -0.95},
        physiological_goals=("antiemetic_5ht3",),
        phi_pd={"qtc": 0.50, "serotonin": 0.30},
        f_e_act=0.15, f_h=0.85, sigma_pd=0.15,
    ),
    "A10AB": Atc4MechanisticPrior(
        "A10AB", "Insulinas prandiales/rápidas",
        targets={"INSR": 0.95},
        physiological_goals=("glycemic_control_prandial",),
        phi_pd={"glycemic": -0.95, "potassium": -0.60},
        f_e_act=0.35, nti_score=0.90, sigma_pd=0.06,
    ),
    "A10AE": Atc4MechanisticPrior(
        "A10AE", "Insulinas basales",
        targets={"INSR": 0.95},
        physiological_goals=("glycemic_control_basal",),
        phi_pd={"glycemic": -0.85, "potassium": -0.45},
        f_e_act=0.35, nti_score=0.85, sigma_pd=0.06,
    ),
    "A10BA": Atc4MechanisticPrior(
        "A10BA", "Biguanidas",
        targets={"AMPK": 0.85},
        physiological_goals=("glycemic_control_dm2",),
        phi_pd={"glycemic": -0.15},
        f_e_act=0.95, f_h=0.05, f_b=0.02, sigma_pd=0.06,
    ),
    "A10BB": Atc4MechanisticPrior(
        "A10BB", "Sulfonilureas",
        targets={"ABCC8_SUR1": -0.90},
        physiological_goals=("glycemic_control_dm2",),
        phi_pd={"glycemic": -0.75},
        f_e_act=0.45, f_h=0.55, f_b=0.95, sigma_pd=0.12,
    ),
    "A10BH": Atc4MechanisticPrior(
        "A10BH", "Inhibidores DPP-4",
        targets={"DPP4": -0.95},
        physiological_goals=("glycemic_control_dm2", "incretin_axis"),
        phi_pd={"glycemic": -0.10},
        f_e_act=0.70, f_h=0.30, sigma_pk=0.32, sigma_pd=0.08,
    ),
    "A10BJ": Atc4MechanisticPrior(
        "A10BJ", "Agonistas GLP-1 / GIP-GLP-1",
        targets={"GLP1R": 0.95},
        physiological_goals=("glycemic_control_dm2", "incretin_axis", "cardiorenal_protection"),
        phi_pd={"glycemic": -0.20, "nephro_direct": 0.45, "bp": -0.20},
        f_e_act=0.05, f_h=0.10, sigma_pd=0.08,
    ),
    "A10BK": Atc4MechanisticPrior(
        "A10BK", "Inhibidores SGLT2",
        targets={"SLC5A2": -0.95},
        physiological_goals=("glycemic_control_dm2", "cardiorenal_protection", "hfref_mortality_pillar"),
        phi_pd={"glycemic": -0.20, "gfr_hemo": -0.20, "nephro_direct": 0.85, "bp": -0.30, "potassium": -0.15},
        f_e_act=0.30, f_h=0.70, f_b=0.88, sigma_pd=0.08,
    ),
    # --- Blood / Antithrombotics ---
    "B01AA": Atc4MechanisticPrior(
        "B01AA", "Antagonistas vitamina K (AVK)",
        targets={"VKORC1": -0.95},
        physiological_goals=("anticoagulation_systemic",),
        phi_pd={"bleeding": 0.95},
        f_e_act=0.05, f_h=0.95, f_b=0.99, nti_score=0.95, sigma_pd=0.05,
    ),
    "B01AB": Atc4MechanisticPrior(
        "B01AB", "Heparinas (HNF / HBPM)",
        targets={"SERPINC1_AT3": 0.95},
        physiological_goals=("anticoagulation_systemic",),
        phi_pd={"bleeding": 0.90, "potassium": 0.25},
        f_e_act=0.55, nti_score=0.80, sigma_pk=0.30, sigma_pd=0.08,
    ),
    "B01AC": Atc4MechanisticPrior(
        "B01AC", "Antiagregantes plaquetarios",
        targets={"PLATELET_AGG": -0.85},
        physiological_goals=("antiplatelet_cv",),
        phi_pd={"bleeding": 0.65},
        f_e_act=0.20, f_h=0.80, sigma_pk=0.30, sigma_pd=0.15,
    ),
    "B01AE": Atc4MechanisticPrior(
        "B01AE", "Inhibidores directos de trombina (FIIa)",
        targets={"F2": -0.95},
        physiological_goals=("anticoagulation_systemic",),
        phi_pd={"bleeding": 0.92},
        f_e_act=0.80, f_h=0.20, nti_score=0.80, sigma_pd=0.08,
    ),
    "B01AF": Atc4MechanisticPrior(
        "B01AF", "Inhibidores directos Factor Xa (ACOD)",
        targets={"F10": -0.95},
        physiological_goals=("anticoagulation_systemic",),
        phi_pd={"bleeding": 0.90},
        f_e_act=0.35, f_h=0.65, nti_score=0.75, sigma_pk=0.22, sigma_pd=0.08,
    ),
    # --- Cardiovascular ---
    "C01AA": Atc4MechanisticPrior(
        "C01AA", "Glucósidos cardíacos",
        targets={"ATP1A1": -0.90},
        physiological_goals=("rate_control_af", "hf_inotropic"),
        phi_pd={"hr": -0.80, "qtc": -0.15},
        f_e_act=0.75, f_h=0.25, f_b=0.25, nti_score=0.95, sigma_pd=0.06,
    ),
    "C01BD": Atc4MechanisticPrior(
        "C01BD", "Antiarrítmicos Clase III",
        targets={"KCNH2_HERG": -0.90},
        physiological_goals=("rhythm_control_af",),
        phi_pd={"hr": -0.75, "qtc": 0.90},
        f_e_act=0.10, f_h=0.90, nti_score=0.90, sigma_pk=0.30, sigma_pd=0.12,
    ),
    "C01DA": Atc4MechanisticPrior(
        "C01DA", "Nitratos orgánicos",
        targets={"GUCY1_NO": 0.95},
        physiological_goals=("antianginal_vasodilator",),
        phi_pd={"bp": -0.80},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.08,
    ),
    "C02AC": Atc4MechanisticPrior(
        "C02AC", "Agonistas alfa-2 centrales",
        targets={"ADRA2A": 0.90},
        physiological_goals=("hta_bp_control",),
        phi_pd={"bp": -0.65, "hr": -0.45, "cns_sed": 0.50},
        f_e_act=0.60, f_h=0.40, sigma_pd=0.12,
    ),
    "C02CA": Atc4MechanisticPrior(
        "C02CA", "Bloqueadores alfa-1 adrenérgicos",
        targets={"ADRA1A": -0.90},
        physiological_goals=("hta_bp_control", "bph_luts"),
        phi_pd={"bp": -0.70},
        f_e_act=0.05, f_h=0.95, f_b=0.98, sigma_pd=0.10,
    ),
    "C02DB": Atc4MechanisticPrior(
        "C02DB", "Vasodilatadores arteriolares (hidralazina)",
        targets={"VSMC_DIRECT": -0.85},
        physiological_goals=("hta_bp_control", "hf_afterload"),
        phi_pd={"bp": -0.70, "hr": 0.30},
        f_e_act=0.15, f_h=0.85, sigma_pd=0.12,
    ),
    "C03AA": Atc4MechanisticPrior(
        "C03AA", "Diuréticos tiazídicos",
        targets={"SLC12A3_NCC": -0.90},
        physiological_goals=("hta_bp_control", "diuretic_natriuresis"),
        phi_pd={"bp": -0.60, "potassium": -0.70, "sodium": -0.80, "magnesium": -0.55, "glycemic": 0.30},
        f_e_act=0.90, f_h=0.10, sigma_pd=0.08,
    ),
    "C03BA": Atc4MechanisticPrior(
        "C03BA", "Diuréticos afines a tiazidas",
        targets={"SLC12A3_NCC": -0.90},
        physiological_goals=("hta_bp_control", "diuretic_natriuresis"),
        phi_pd={"bp": -0.65, "potassium": -0.70, "sodium": -0.75, "magnesium": -0.55, "glycemic": 0.25},
        f_e_act=0.65, f_h=0.35, sigma_pd=0.10,
    ),
    "C03CA": Atc4MechanisticPrior(
        "C03CA", "Diuréticos de asa",
        targets={"SLC12A1_NKCC2": -0.95},
        physiological_goals=("decongestion_loop", "hta_bp_control"),
        phi_pd={"bp": -0.50, "potassium": -0.80, "magnesium": -0.70, "sodium": -0.45},
        f_e_act=0.55, f_b=0.96, sigma_pd=0.08,
    ),
    "C03DA": Atc4MechanisticPrior(
        "C03DA", "Antagonistas de receptores de mineralocorticoides (ARM)",
        targets={"NR3C2_MR": -0.95},
        physiological_goals=("hfref_mortality_pillar", "hta_resistant", "cardiorenal_protection"),
        phi_pd={"bp": -0.55, "potassium": 0.90, "nephro_direct": 0.55},
        f_e_act=0.20, f_h=0.80, sigma_pd=0.08,
    ),
    "C07AA": Atc4MechanisticPrior(
        "C07AA", "Betabloqueadores no selectivos (β1+β2)",
        targets={"ADRB1": -0.90, "ADRB2": -0.85},
        physiological_goals=("portal_variceal", "rate_control_af", "hta_bp_control"),
        phi_pd={"hr": -0.75, "bp": -0.60, "potassium": 0.45, "glycemic": -0.35},
        f_e_act=0.25, f_h=0.75, e_h=0.65, sigma_pk=0.30, sigma_pd=0.10,
    ),
    "C07AB": Atc4MechanisticPrior(
        "C07AB", "Betabloqueadores cardioselectivos (β1)",
        targets={"ADRB1": -0.95, "ADRB2": -0.15},
        physiological_goals=("hfref_mortality_pillar", "rate_control_af", "hta_bp_control"),
        phi_pd={"hr": -0.75, "bp": -0.60, "potassium": 0.15, "glycemic": -0.20},
        f_e_act=0.45, f_h=0.55, sigma_pk=0.30, sigma_pd=0.10,
    ),
    "C07AG": Atc4MechanisticPrior(
        "C07AG", "Alfa y betabloqueadores mixtos",
        targets={"ADRB1": -0.90, "ADRB2": -0.80, "ADRA1A": -0.65},
        physiological_goals=("hfref_mortality_pillar", "portal_variceal", "hta_bp_control"),
        phi_pd={"hr": -0.70, "bp": -0.80, "potassium": 0.50, "glycemic": -0.30},
        f_e_act=0.05, f_h=0.95, e_h=0.70, f_b=0.95, sigma_pd=0.10,
    ),
    "C08CA": Atc4MechanisticPrior(
        "C08CA", "Calcioantagonistas dihidropiridínicos (BCC-DHP)",
        targets={"CACNA1C": -0.95},
        physiological_goals=("hta_bp_control", "antianginal_vasodilator"),
        phi_pd={"bp": -0.75, "hr": 0.15},
        f_e_act=0.05, f_h=0.95, f_b=0.96, sigma_pd=0.08,
    ),
    "C08DA": Atc4MechanisticPrior(
        "C08DA", "Calcioantagonistas fenilalquilaminas (verapamilo)",
        targets={"CACNA1C_NODAL": -0.95},
        physiological_goals=("rate_control_af", "hta_bp_control"),
        phi_pd={"bp": -0.65, "hr": -0.80},
        f_e_act=0.05, f_h=0.95, e_h=0.75, sigma_pd=0.08,
    ),
    "C08DB": Atc4MechanisticPrior(
        "C08DB", "Calcioantagonistas benzotiazepinas (diltiazem)",
        targets={"CACNA1C_NODAL": -0.90},
        physiological_goals=("rate_control_af", "hta_bp_control"),
        phi_pd={"bp": -0.65, "hr": -0.75},
        f_e_act=0.05, f_h=0.95, e_h=0.65, sigma_pd=0.08,
    ),
    "C09AA": Atc4MechanisticPrior(
        "C09AA", "IECA (inhibidores ECA)",
        targets={"ACE": -0.95},
        physiological_goals=("raas_blockade", "hta_bp_control", "cardiorenal_protection", "hfref_mortality_pillar"),
        phi_pd={"bp": -0.70, "potassium": 0.65, "gfr_hemo": -0.35, "nephro_direct": 0.85},
        f_e_act=0.70, f_h=0.30, sigma_pk=0.22, sigma_pd=0.06,
    ),
    "C09CA": Atc4MechanisticPrior(
        "C09CA", "ARA-II (antagonistas AT1)",
        targets={"AGTR1": -0.95},
        physiological_goals=("raas_blockade", "hta_bp_control", "cardiorenal_protection", "hfref_mortality_pillar"),
        phi_pd={"bp": -0.70, "potassium": 0.60, "gfr_hemo": -0.35, "nephro_direct": 0.85},
        f_e_act=0.15, f_h=0.85, f_b=0.98, sigma_pk=0.18, sigma_pd=0.06,
    ),
    "C09DX": Atc4MechanisticPrior(
        "C09DX", "ARNI (inhibidor neprilisina + ARA-II)",
        targets={"AGTR1": -0.95, "MME_NEP": -0.95},
        physiological_goals=("raas_blockade", "hfref_mortality_pillar", "cardiorenal_protection"),
        phi_pd={"bp": -0.85, "potassium": 0.60, "gfr_hemo": -0.35, "nephro_direct": 0.85},
        f_e_act=0.55, f_h=0.45, sigma_pd=0.06,
    ),
    "C10AA": Atc4MechanisticPrior(
        "C10AA", "Estatinas (inhibidores HMG-CoA reductasa)",
        targets={"HMGCR": -0.95},
        physiological_goals=("lipid_lowering_cv",),
        phi_pd={"glycemic": 0.15},
        f_e_act=0.10, f_h=0.90, f_b=0.95, sigma_pk=0.22, sigma_pd=0.08,
    ),
    "C10AB": Atc4MechanisticPrior(
        "C10AB", "Fibratos",
        targets={"PPARA": 0.90},
        physiological_goals=("triglyceride_lowering",),
        phi_pd={"gfr_hemo": -0.25},
        f_e_act=0.65, f_h=0.35, f_b=0.98, sigma_pd=0.12,
    ),
    # --- Genitourinary / Endocrine ---
    "G04BD": Atc4MechanisticPrior(
        "G04BD", "Antiespasmódicos urinarios (OAB)",
        targets={"CHRM3": -0.85},
        physiological_goals=("oab_bladder_control",),
        phi_pd={"acb": 0.85, "cns_sed": 0.35},
        f_e_act=0.25, f_h=0.75, sigma_pd=0.30,
    ),
    "G04BE": Atc4MechanisticPrior(
        "G04BE", "Inhibidores PDE5",
        targets={"PDE5A": -0.95},
        physiological_goals=("ed_pah_vasodilation",),
        phi_pd={"bp": -0.45},
        f_e_act=0.10, f_h=0.90, f_b=0.95, sigma_pd=0.10,
    ),
    "G04CA": Atc4MechanisticPrior(
        "G04CA", "Alfabloqueadores urológicos (HPB)",
        targets={"ADRA1A": -0.95},
        physiological_goals=("bph_luts",),
        phi_pd={"bp": -0.40},
        f_e_act=0.10, f_h=0.90, f_b=0.98, sigma_pd=0.12,
    ),
    "H02AB": Atc4MechanisticPrior(
        "H02AB", "Glucocorticoides sistémicos",
        targets={"NR3C1_GR": 0.95},
        physiological_goals=("antiinflammatory_steroid", "immunosuppression_systemic"),
        phi_pd={"glycemic": 0.70, "bp": 0.35, "potassium": -0.35, "bleeding": 0.35, "immuno": 0.65},
        f_e_act=0.15, f_h=0.85, sigma_pd=0.10,
    ),
    "H03AA": Atc4MechanisticPrior(
        "H03AA", "Hormonas tiroideas",
        targets={"THRA_THRB": 0.95},
        physiological_goals=("thyroid_replacement",),
        phi_pd={"hr": 0.35},
        f_e_act=0.15, f_h=0.85, f_b=0.99, q_cat=0.90, nti_score=0.85, sigma_pd=0.06,
    ),
    # --- Anti-infectives ---
    "J01AA": Atc4MechanisticPrior(
        "J01AA", "Tetraciclinas",
        targets={"RIBO_30S": -0.90},
        physiological_goals=("antibacterial_atypical",),
        phi_pd={},
        f_e_act=0.35, q_cat=0.85, sigma_pk=0.25, sigma_pd=0.12,
    ),
    "J01CA": Atc4MechanisticPrior(
        "J01CA", "Penicilinas de amplio espectro",
        targets={"PBP_CELLWALL": -0.95},
        physiological_goals=("antibacterial_betalactam",),
        phi_pd={},
        f_e_act=0.75, f_h=0.25, sigma_pd=0.08,
    ),
    "J01DD": Atc4MechanisticPrior(
        "J01DD", "Cefalosporinas 3.ª generación",
        targets={"PBP_CELLWALL": -0.95},
        physiological_goals=("antibacterial_betalactam",),
        phi_pd={},
        f_e_act=0.65, sigma_pk=0.25, sigma_pd=0.10,
    ),
    "J01DE": Atc4MechanisticPrior(
        "J01DE", "Cefalosporinas 4.ª generación",
        targets={"PBP_CELLWALL": -0.95},
        physiological_goals=("antibacterial_antipseudomonal",),
        phi_pd={"cns_sed": 0.25},
        f_e_act=0.85, f_h=0.15, sigma_pd=0.10,
    ),
    "J01DH": Atc4MechanisticPrior(
        "J01DH", "Carbapenémicos",
        targets={"PBP_CELLWALL": -0.95},
        physiological_goals=("antibacterial_antipseudomonal",),
        phi_pd={},
        f_e_act=0.75, f_h=0.25, sigma_pd=0.10,
    ),
    "J01FA": Atc4MechanisticPrior(
        "J01FA", "Macrólidos",
        targets={"RIBO_50S": -0.90},
        physiological_goals=("antibacterial_atypical",),
        phi_pd={"qtc": 0.55},
        f_e_act=0.20, f_h=0.80, sigma_pd=0.14,
    ),
    "J01GB": Atc4MechanisticPrior(
        "J01GB", "Aminoglucósidos",
        targets={"RIBO_30S": -0.95},
        physiological_goals=("antibacterial_gram_neg",),
        phi_pd={"nephro_direct": -0.90},
        f_e_act=0.95, f_h=0.05, nti_score=0.90, sigma_pd=0.06,
    ),
    "J01MA": Atc4MechanisticPrior(
        "J01MA", "Fluoroquinolonas",
        targets={"GYRA_TOPO": -0.95},
        physiological_goals=("antibacterial_broad",),
        phi_pd={"qtc": 0.55, "glycemic": -0.35},
        f_e_act=0.65, f_h=0.35, q_cat=0.90, sigma_pk=0.25, sigma_pd=0.12,
    ),
    "J02AC": Atc4MechanisticPrior(
        "J02AC", "Antifúngicos triazoles",
        targets={"CYP51A1": -0.95},
        physiological_goals=("antifungal_systemic",),
        phi_pd={"qtc": 0.55},
        f_e_act=0.25, f_h=0.75, sigma_pk=0.30, sigma_pd=0.14,
    ),
    # --- Immunosuppressants ---
    "L04AA": Atc4MechanisticPrior(
        "L04AA", "Inmunosupresores selectivos",
        targets={"IMMUNE_SELECTIVE": -0.90},
        physiological_goals=("immunosuppression_systemic",),
        phi_pd={"immuno": 0.90, "myelo": -0.50},
        f_e_act=0.20, f_h=0.80, nti_score=0.80, sigma_pk=0.30, sigma_pd=0.20,
    ),
    "L04AB": Atc4MechanisticPrior(
        "L04AB", "Inhibidores TNF-alfa",
        targets={"TNF": -0.95},
        physiological_goals=("immunosuppression_targeted",),
        phi_pd={"immuno": 0.80},
        f_e_act=0.02, f_h=0.05, sigma_pd=0.08,
    ),
    "L04AD": Atc4MechanisticPrior(
        "L04AD", "Inhibidores de calcineurina (CNI)",
        targets={"PPP3CA_CN": -0.95},
        physiological_goals=("immunosuppression_transplant",),
        phi_pd={"immuno": 0.95, "nephro_direct": -0.75, "potassium": 0.65, "magnesium": -0.60, "bp": 0.55, "glycemic": 0.50},
        f_e_act=0.05, f_h=0.95, f_b=0.98, nti_score=0.95, sigma_pd=0.08,
    ),
    "L04AE": Atc4MechanisticPrior(
        "L04AE", "Moduladores receptores S1P",
        targets={"S1PR1": -0.95},
        physiological_goals=("ms_dmt", "immunosuppression_targeted"),
        phi_pd={"immuno": 0.85, "hr": -0.60},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.10,
    ),
    "L04AF": Atc4MechanisticPrior(
        "L04AF", "Inhibidores JAK (iJAK)",
        targets={"JAK1_3": -0.95},
        physiological_goals=("immunosuppression_targeted",),
        phi_pd={"immuno": 0.85, "myelo": -0.45},
        f_e_act=0.35, f_h=0.65, sigma_pd=0.12,
    ),
    # --- Musculoskeletal / Pain ---
    "M01AB": Atc4MechanisticPrior(
        "M01AB", "AINEs derivados ácido acético",
        targets={"PTGS1": -0.85, "PTGS2": -0.90},
        physiological_goals=("analgesia_antiinflammatory",),
        phi_pd={"gfr_hemo": -0.65, "nephro_direct": -0.45, "bleeding": 0.55, "bp": 0.35, "potassium": 0.45},
        f_e_act=0.15, f_h=0.85, f_b=0.99, sigma_pd=0.08,
    ),
    "M01AE": Atc4MechanisticPrior(
        "M01AE", "AINEs derivados ácido propiónico",
        targets={"PTGS1": -0.85, "PTGS2": -0.85},
        physiological_goals=("analgesia_antiinflammatory",),
        phi_pd={"gfr_hemo": -0.65, "nephro_direct": -0.45, "bleeding": 0.55, "bp": 0.35, "potassium": 0.45},
        f_e_act=0.15, f_h=0.85, f_b=0.99, sigma_pd=0.08,
    ),
    "M01AH": Atc4MechanisticPrior(
        "M01AH", "Coxibs (inhibidores selectivos COX-2)",
        targets={"PTGS2": -0.95, "PTGS1": -0.10},
        physiological_goals=("analgesia_antiinflammatory",),
        phi_pd={"gfr_hemo": -0.60, "nephro_direct": -0.35, "bleeding": 0.25, "bp": 0.40, "potassium": 0.40},
        f_e_act=0.10, f_h=0.90, f_b=0.97, sigma_pd=0.08,
    ),
    "M04AA": Atc4MechanisticPrior(
        "M04AA", "Inhibidores xantina oxidasa (gota)",
        targets={"XDH": -0.95},
        physiological_goals=("urate_lowering_gout",),
        phi_pd={},
        f_e_act=0.45, f_h=0.55, sigma_pk=0.35, sigma_pd=0.10,
    ),
    "M05BA": Atc4MechanisticPrior(
        "M05BA", "Bifosfonatos",
        targets={"FDPS_OSTEO": -0.95},
        physiological_goals=("bone_antiresorptive",),
        phi_pd={"nephro_direct": -0.30},
        f_e_act=0.95, f_h=0.05, q_cat=0.95, sigma_pd=0.10,
    ),
    # --- Nervous System ---
    "N02AA": Atc4MechanisticPrior(
        "N02AA", "Opioides alcaloides naturales",
        targets={"OPRM1": 0.95},
        physiological_goals=("analgesia_opioid",),
        phi_pd={"cns_sed": 0.85, "acb": 0.25},
        f_e_act=0.50, f_h=0.50, nti_score=0.70, sigma_pk=0.25, sigma_pd=0.10,
    ),
    "N02AX": Atc4MechanisticPrior(
        "N02AX", "Otros opioides atípicos (tramadol/tapentadol)",
        targets={"OPRM1": 0.70, "SLC6A4": -0.50, "SLC6A2": -0.50},
        physiological_goals=("analgesia_opioid",),
        phi_pd={"cns_sed": 0.70, "serotonin": 0.70, "qtc": 0.25, "sodium": -0.30},
        f_e_act=0.35, f_h=0.65, sigma_pd=0.12,
    ),
    "N02BF": Atc4MechanisticPrior(
        "N02BF", "Gabapentinoides (α2δ)",
        targets={"CACNA2D1": -0.95},
        physiological_goals=("neuropathic_pain", "antiepileptic"),
        phi_pd={"cns_sed": 0.55},
        f_e_act=0.95, f_h=0.05, f_b=0.02, sigma_pd=0.06,
    ),
    "N02CC": Atc4MechanisticPrior(
        "N02CC", "Triptanes (agonistas 5-HT1B/1D)",
        targets={"HTR1B_1D": 0.95},
        physiological_goals=("migraine_acute",),
        phi_pd={"serotonin": 0.55, "bp": 0.25},
        f_e_act=0.25, f_h=0.75, sigma_pd=0.12,
    ),
    "N03AF": Atc4MechanisticPrior(
        "N03AF", "Antiepilépticos carboxamidas",
        targets={"SCN_NAV": -0.90},
        physiological_goals=("antiepileptic", "neuropathic_pain"),
        phi_pd={"sodium": -0.75, "cns_sed": 0.45, "myelo": -0.30},
        f_e_act=0.20, f_h=0.80, nti_score=0.75, sigma_pd=0.12,
    ),
    "N04BA": Atc4MechanisticPrior(
        "N04BA", "Dopa y derivados (levodopa)",
        targets={"DRD2": 0.95},
        physiological_goals=("parkinson_motor",),
        phi_pd={"bp": -0.35},
        f_e_act=0.15, f_h=0.85, q_cat=0.65, sigma_pd=0.10,
    ),
    "N04BB": Atc4MechanisticPrior(
        "N04BB", "Derivados adamantano (amantadina)",
        targets={"GRIN_NMDA": -0.80, "DRD2": 0.40},
        physiological_goals=("parkinson_motor", "ms_fatigue"),
        phi_pd={"acb": 0.65, "qtc": 0.35, "cns_sed": 0.30},
        f_e_act=0.90, f_h=0.10, nti_score=0.65, sigma_pd=0.10,
    ),
    "N04BC": Atc4MechanisticPrior(
        "N04BC", "Agonistas dopaminérgicos",
        targets={"DRD2": 0.90},
        physiological_goals=("parkinson_motor",),
        phi_pd={"bp": -0.40, "cns_sed": 0.45},
        f_e_act=0.35, f_h=0.65, sigma_pk=0.35, sigma_pd=0.12,
    ),
    "N04BD": Atc4MechanisticPrior(
        "N04BD", "Inhibidores MAO-B",
        targets={"MAOB": -0.95},
        physiological_goals=("parkinson_motor",),
        phi_pd={"serotonin": 0.65},
        f_e_act=0.15, f_h=0.85, sigma_pd=0.12,
    ),
    "N04BX": Atc4MechanisticPrior(
        "N04BX", "Inhibidores COMT",
        targets={"COMT": -0.95},
        physiological_goals=("parkinson_motor",),
        phi_pd={},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.12,
    ),
    "N05AH": Atc4MechanisticPrior(
        "N05AH", "Antipsicóticos atípicos (diazepinas/oxazepinas)",
        targets={"DRD2": -0.75, "HTR2A": -0.85, "HRH1": -0.80, "CHRM1": -0.70},
        physiological_goals=("antipsychotic_mood",),
        phi_pd={"cns_sed": 0.70, "acb": 0.75, "qtc": 0.45, "glycemic": 0.60, "bp": -0.45},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.18,
    ),
    "N05BA": Atc4MechanisticPrior(
        "N05BA", "Benzodiacepinas ansiolíticas",
        targets={"GABRA": 0.95},
        physiological_goals=("anxiolytic_sedative",),
        phi_pd={"cns_sed": 0.85, "acb": 0.25},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.08,
    ),
    "N05CF": Atc4MechanisticPrior(
        "N05CF", "Hipnóticos Z (análogos BZD)",
        targets={"GABRA1": 0.90},
        physiological_goals=("insomnia_hypnotic",),
        phi_pd={"cns_sed": 0.80},
        f_e_act=0.10, f_h=0.90, sigma_pd=0.08,
    ),
    "N06AA": Atc4MechanisticPrior(
        "N06AA", "Antidepresivos tricíclicos (ATC)",
        targets={"SLC6A4": -0.85, "SLC6A2": -0.80, "CHRM1": -0.95, "HRH1": -0.90, "ADRA1A": -0.75},
        physiological_goals=("neuropathic_pain", "depression_anxiety"),
        phi_pd={"acb": 1.00, "cns_sed": 0.70, "qtc": 0.65, "bp": -0.50, "serotonin": 0.60, "sodium": -0.35},
        f_e_act=0.10, f_h=0.90, f_b=0.95, nti_score=0.75, sigma_pd=0.10,
    ),
    "N06AB": Atc4MechanisticPrior(
        "N06AB", "ISRS (inhibidores selectivos recaptación serotonina)",
        targets={"SLC6A4": -0.95},
        physiological_goals=("depression_anxiety",),
        phi_pd={"serotonin": 0.85, "bleeding": 0.25, "sodium": -0.50, "qtc": 0.25},
        f_e_act=0.15, f_h=0.85, f_b=0.92, sigma_pd=0.15,
    ),
    "N06DA": Atc4MechanisticPrior(
        "N06DA", "Inhibidores acetilcolinesterasa (demencia)",
        targets={"ACHE": -0.95},
        physiological_goals=("dementia_cognitive",),
        phi_pd={"acb": -0.80, "hr": -0.55, "qtc": 0.35},
        f_e_act=0.20, f_h=0.80, sigma_pd=0.10,
    ),
    # --- Respiratory & Allergy ---
    "R03AC": Atc4MechanisticPrior(
        "R03AC", "Agonistas β2 inhalados (SABA/LABA)",
        targets={"ADRB2": 0.90},
        physiological_goals=("bronchodilation_beta2",),
        phi_pd={"hr": 0.35, "potassium": -0.35},
        f_e_act=0.20, sigma_pd=0.12,
    ),
    "R03BB": Atc4MechanisticPrior(
        "R03BB", "Anticolinérgicos inhalados (SAMA/LAMA)",
        targets={"CHRM3_LUNG": -0.95},
        physiological_goals=("bronchodilation_lama",),
        phi_pd={"acb": 0.05},
        f_e_act=0.10, sigma_pd=0.06,
    ),
    "R06AE": Atc4MechanisticPrior(
        "R06AE", "Antihistamínicos piperazínicos",
        targets={"HRH1": -0.90},
        physiological_goals=("antihistamine_allergy",),
        phi_pd={"cns_sed": 0.25},
        f_e_act=0.65, f_h=0.35, sigma_pd=0.22,
    ),
    # --- Electrolytes / Enablers ---
    "V03AE": Atc4MechanisticPrior(
        "V03AE", "Quelantes gastrointestinales (K+ / fósforo)",
        targets={"GI_ION_EXCHANGE": 0.95},
        physiological_goals=("hyperkalemia_enabler",),
        phi_pd={"potassium": -0.75},
        f_e_act=0.0, f_h=0.0, q_cat=0.80, sigma_pd=0.20,
    ),
}


# INN suffix / stem zero-shot classifier for newly marketed or uncatalogued molecules (WHO INN Stems)
INN_STEM_TO_ATC4: tuple[tuple[str, str, str], ...] = (
    ("gliflozin", "A10BK", "Inhibidor SGLT2 (inferido por raíz INN -gliflozin)"),
    ("gliptin", "A10BH", "Inhibidor DPP-4 (inferido por raíz INN -gliptin)"),
    ("glutide", "A10BJ", "Agonista GLP-1 (inferido por raíz INN -glutide)"),
    ("tirzepatide", "A10BJ", "Agonista dual GIP/GLP-1 (inferido por clase incretina)"),
    ("prazan", "A02BC", "Bloqueador ácido P-CAB (inferido por raíz INN -prazan)"),
    ("prazole", "A02BC", "Inhibidor bomba de protones IBP (inferido por raíz INN -prazole)"),
    ("tidine", "A02BA", "Antagonista H2 (inferido por raíz INN -tidine)"),
    ("sartan", "C09CA", "Antagonista ARA-II (inferido por raíz INN -sartan)"),
    ("pril", "C09AA", "Inhibidor ECA (inferido por raíz INN -pril)"),
    ("statin", "C10AA", "Estatina inhibidora HMG-CoA (inferido por raíz INN -statin)"),
    ("dipine", "C08CA", "Calcioantagonista DHP (inferido por raíz INN -dipine)"),
    ("olol", "C07AB", "Betabloqueador (inferido por raíz INN -olol)"),
    ("xaban", "B01AF", "Anticoagulante directo anti-Xa (inferido por raíz INN -xaban)"),
    ("gatran", "B01AE", "Anticoagulante directo anti-IIa (inferido por raíz INN -gatran)"),
    ("floxacin", "J01MA", "Fluoroquinolona (inferido por raíz INN -floxacin)"),
    ("conazole", "J02AC", "Antifúngico triazol (inferido por raíz INN -conazole)"),
    ("penem", "J01DH", "Carbapenémico (inferido por raíz INN -penem)"),
    ("coxib", "M01AH", "Inhibidor selectivo COX-2 (inferido por raíz INN -coxib)"),
    ("triptan", "N02CC", "Agonista 5-HT1B/1D triptán (inferido por raíz INN -triptan)"),
    ("setron", "A04AA", "Antiemético 5-HT3 (inferido por raíz INN -setron)"),
    ("dronate", "M05BA", "Bifosfonato (inferido por raíz INN -dronate)"),
    ("fibrate", "C10AB", "Fibrato (inferido por raíz INN -fibrate)"),
    ("parin", "B01AB", "Heparina de bajo peso molecular (inferido por raíz INN -parin)"),
    ("caine", "N01BB", "Anestésico local (inferido por raíz INN -caine)"),
    ("citinib", "L04AF", "Inhibidor JAK (inferido por raíz INN -citinib)"),
    ("mod", "L04AE", "Modulador S1P (inferido por raíz INN -mod)"),
)


def infer_atc4_from_inn_stem(raw_name: str) -> tuple[str, str] | None:
    """Zero-shot WHO INN stem recognizer for drugs not yet present in DRUG_BY_INN_EN."""
    low = (raw_name or "").strip().lower()
    if len(low) < 5:
        return None
    # Handle Spanish/Portuguese endings (-ina/-ina/-ol/-án/-ato) cleanly
    norm = (
        low.replace("á", "a")
        .replace("é", "e")
        .replace("í", "i")
        .replace("ó", "o")
        .replace("ú", "u")
    )
    variants = [norm]
    if norm.endswith("a") and len(norm) > 6:
        variants.append(norm[:-1])  # sotagliflozina -> sotagliflozin, fimasartán -> fimasartan
    if norm.endswith("o") and len(norm) > 6:
        variants.append(norm[:-1])  # losartano -> losartan, omeprazolo -> omeprazol
    if norm.endswith("ol") and not norm.endswith("olol"):
        variants.append(norm + "e")  # omeprazol -> omeprazole, fluconazol -> fluconazole
    for v in variants:
        for stem, atc4, reason in INN_STEM_TO_ATC4:
            if v.endswith(stem) or (stem in v and len(stem) >= 7):
                return atc4, reason
    return None
