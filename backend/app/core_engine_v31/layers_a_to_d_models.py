"""Layers A-D clinical models for Core Engine v3.1:
- Layer A: Ancestry/geography baselines + coupled competing-risk CIF & TTB gate
- Layer B: Multi/local-ancestry PRS + CalPred 90% CI + ABSTAIN_DEFER_ORTHOGONAL + <45 reflex
- Layer C: Pan-ethnic monogenic + moderate-penetrance pleiotropy buffer + APOL1/N264K + F5xACO + HFE
- Layer D: Dynamic PGx AS_eff = AS_geno x phi_DDI x phi_hepatic x phi_renal x phi_inflam + IWPC/DOAC + G6PD
"""

from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

from .kb_loader import get_kb_bundle
from .schemas_cube import (
    AlertTier,
    AssayInput,
    ClinicianHandoverBlock,
    CredibilityVerdict,
    CubeActionCell,
    CubeCoordinates,
    CubeQueryRequest,
    DailyModifiableActionsBlock,
    GenomicVariantInput,
    MeaningBlock,
    NextExamRecommendation,
    PRSInput,
    PatientContextInput,
)
from .stage0_to_1_credibility import (
    check_established_disease_override,
    check_stage05_blacklist,
    check_stage05_drug_gene_pair,
    evaluate_variant_credibility,
    make_next_exam,
)

# ------------------------- Shared Drug Normalizer (ES / EN / Brands / Accents) -------------------------

_DRUG_CANONICAL_ALIASES: dict[str, str] = {
    "plavix": "clopidogrel",
    "codeine": "codeina",
    "codeina": "codeina",
    "tramadol": "tramadol",
    "ultram": "tramadol",
    "camptosar": "irinotecan",
    "irinotecan": "irinotecan",
    "warfarin": "warfarina",
    "coumadin": "warfarina",
    "acenocumarol": "warfarina",
    "sintrom": "warfarina",
    "simvastatin": "simvastatina",
    "zocor": "simvastatina",
    "rosuvastatin": "rosuvastatina",
    "crestor": "rosuvastatina",
    "capecitabine": "capecitabina",
    "xeloda": "capecitabina",
    "5-fluorouracil": "5-fu",
    "5-fluorouracilo": "5-fu",
    "fluorouracilo": "5-fu",
    "fluorouracil": "5-fu",
    "5fu": "5-fu",
    "azathioprine": "azatioprina",
    "imuran": "azatioprina",
    "mercaptopurine": "6-mp",
    "mercaptopurina": "6-mp",
    "6-mercaptopurina": "6-mp",
    "6-mercaptopurine": "6-mp",
    "thioguanine": "tioguanina",
    "tioguanina": "tioguanina",
    "carbamazepine": "carbamazepina",
    "tegretol": "carbamazepina",
    "oxcarbazepine": "oxcarbazepina",
    "trileptal": "oxcarbazepina",
    "phenytoin": "fenitoina",
    "dilantin": "fenitoina",
    "epamin": "fenitoina",
    "fosphenytoin": "fosfenitoina",
    "lamotrigine": "lamotrigina",
    "lamictal": "lamotrigina",
    "allopurinol": "alopurinol",
    "zyloprim": "alopurinol",
    "abacavir": "abacavir",
    "ziagen": "abacavir",
    "triumeq": "abacavir",
    "tamoxifen": "tamoxifeno",
    "nolvadex": "tamoxifeno",
    "sertraline": "sertralina",
    "zoloft": "sertralina",
    "efavirenz": "efavirenz",
    "sustiva": "efavirenz",
    "hydralazine": "hidralazina",
    "apresoline": "hidralazina",
    "succinylcholine": "succinilcolina",
    "suxamethonium": "succinilcolina",
    "mivacurium": "mivacurio",
    "quetiapine": "quetiapina",
    "seroquel": "quetiapina",
    "ivacaftor": "ivacaftor",
    "kalydeco": "ivacaftor",
    "trikafta": "ivacaftor",
    "kaftrio": "ivacaftor",
    "paxlovid": "paxlovid",
    "nirmatrelvir/ritonavir": "paxlovid",
    "nirmatrelvir-ritonavir": "paxlovid",
    "ritonavir": "ritonavir",
    "brivudine": "brivudina",
    "brivudina": "brivudina",
    "nervinex": "brivudina",
    "febuxostat": "febuxostat",
    "uloric": "febuxostat",
    "ibuprofen": "ibuprofeno",
    "advil": "ibuprofeno",
    "motrin": "ibuprofeno",
    "naproxen": "naproxeno",
    "celebrex": "celecoxib",
    "meloxicam": "meloxicam",
    "omeprazole": "omeprazol",
    "prilosec": "omeprazol",
    "esomeprazole": "esomeprazol",
    "nexium": "esomeprazol",
    "pantoprazole": "pantoprazol",
    "protonix": "pantoprazol",
    "escitalopram": "escitalopram",
    "lexapro": "escitalopram",
    "citalopram": "citalopram",
    "amitriptyline": "amitriptilina",
    "bupropion": "bupropion",
    "wellbutrin": "bupropion",
    "fluoxetine": "fluoxetina",
    "prozac": "fluoxetina",
    "paroxetine": "paroxetina",
    "paxil": "paroxetina",
    "rifampin": "rifampicina",
    "rifampicin": "rifampicina",
    "st john's wort": "hierba_de_san_juan",
    "st johns wort": "hierba_de_san_juan",
    "hierba de san juan": "hierba_de_san_juan",
    "hiperico": "hierba_de_san_juan",
    "oxycodone": "oxicodona",
    "methadone": "metadona",
    "isoniazid": "isoniazida",
    "gentamicin": "gentamicina",
    "amikacin": "amikacina",
    "tobramycin": "tobramicina",
    "amiodarone": "amiodarona",
    "clarithromycin": "claritromicina",
    "itraconazole": "itraconazol",
    "ketoconazole": "ketoconazol",
    "voriconazole": "voriconazol",
    "fluconazole": "fluconazol",
    "fluvoxamine": "fluvoxamina",
    "cyclosporine": "ciclosporina",
    "gemfibrozil": "gemfibrozilo",
    "terbinafine": "terbinafina",
    "diltiazem": "diltiazem",
    "verapamil": "verapamilo",
}


def normalize_drug_token(raw: str) -> str:
    folded = "".join(
        ch for ch in unicodedata.normalize("NFKD", raw.strip().lower()) if not unicodedata.combining(ch)
    )
    return _DRUG_CANONICAL_ALIASES.get(folded, folded)


def normalize_drug_set(drugs: list[str]) -> set[str]:
    out: set[str] = set()
    for d in drugs:
        raw_low = d.strip().lower()
        if raw_low:
            out.add(raw_low)
        norm = normalize_drug_token(d)
        if norm:
            out.add(norm)
    return out

# ------------------------- Pure Math Utilities -------------------------


def percentile_to_z(percentile: float) -> float:
    """Inverse standard normal CDF (Beasley-Springer-Moro / Acklam approximation)."""
    p = min(max(percentile / 100.0, 1e-6), 1.0 - 1e-6)
    a = (
        -3.969683028665376e01,
        2.209460984245205e02,
        -2.759285104469687e02,
        1.383577518672690e02,
        -3.066479806614716e01,
        2.506628277459239e00,
    )
    b = (
        -5.447609879822406e01,
        1.615858368580409e02,
        -1.556989798598866e02,
        6.680131188771972e01,
        -1.328068155288572e01,
    )
    c = (
        -7.784894002430293e-03,
        -3.223964580411365e-01,
        -2.400758277161838e00,
        -2.549732539343734e00,
        4.374664141464968e00,
        2.938163982698783e00,
    )
    d = (
        7.784695709041462e-03,
        3.224671290700398e-01,
        2.445134137142996e00,
        3.754408661907416e00,
    )
    plow = 0.02425
    phigh = 1.0 - plow
    if p < plow:
        q = math.sqrt(-2.0 * math.log(p))
        return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    if p > phigh:
        q = math.sqrt(-2.0 * math.log(1.0 - p))
        return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / (
            (((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0
        )
    q = p - 0.5
    r = q * q
    return (
        (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q
    ) / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0)


def _age_band(age: int) -> str:
    if age < 45:
        return "<45"
    if age < 65:
        return "45-64"
    if age < 80:
        return "65-79"
    return ">=80"


def _breast_age_key(age: int) -> str:
    if age < 45:
        return "lt45"
    if age < 55:
        return "45_54"
    if age < 65:
        return "55_64"
    return "ge65"


def _natural_freq(risk_pct: float, horizon: str) -> str:
    n = max(1, min(99, round(risk_pct)))
    return f"Aproximadamente {n} de cada 100 personas con este perfil ({risk_pct:.1f} % en {horizon})"


def build_daily_actions(domain_key: str) -> DailyModifiableActionsBlock:
    kb = get_kb_bundle()["lifestyle_redflags_v31"]
    item = kb["domains"].get(domain_key, kb["domains"]["GENERAL_PGX"])
    prohibited = [p.lower() for p in kb["anti_hype_prohibited_phrases"]]
    joined = " ".join(item["routine_actions"]).lower()
    anti_hype_ok = not any(phrase in joined for phrase in prohibited)
    return DailyModifiableActionsBlock(
        layer=item["layer"],
        rrr_pct=item.get("rrr_pct"),
        nnt_text=item.get("nnt_text"),
        routine_actions=list(item["routine_actions"]),
        non_substitution_guardrail=item["non_substitution_guardrail"],
        red_flags=list(item["red_flags"]),
        anti_hype_validated=anti_hype_ok,
    )


def _make_coords(
    req: CubeQueryRequest,
    dominant_ancestry: str,
    epistemic_state: str,
    branch: str,
    alert_tier: AlertTier,
) -> CubeCoordinates:
    return CubeCoordinates(
        d1_assay_credibility=f"{req.assay.platform}|{req.assay.lab_grade}|{epistemic_state}",
        d2_patient_context=f"{_age_band(req.patient.age)}|{req.patient.sex}|{dominant_ancestry}|{req.patient.competing_mortality_tier}",
        d3_domain_finding=branch,
        d4_exposure_trigger=f"{req.exposures.trigger_type}|drugs={len(req.exposures.active_drugs) + len(req.exposures.planned_drugs)}",
        d5_horizon_urgency=alert_tier,
        d6_audience=req.audience,
    )


# ------------------------- Layer D: Dynamic Phenoconversion -------------------------


def compute_dynamic_phenoconversion(
    patient: PatientContextInput,
    active_and_planned_drugs: list[str],
    external_ddi_overrides: Optional[dict[str, dict[str, float]]] = None,
) -> dict[str, dict[str, Any]]:
    """Compute isoform-specific AS_eff multipliers: phi_DDI x phi_hepatic x phi_renal x phi_inflam."""
    kb = get_kb_bundle()["phenoconversion_v31"]
    enzymes = ("CYP3A4", "CYP2C19", "CYP2D6", "CYP2C9", "UGT1A1", "OATP1B1", "DPYD", "XO_THIOPURINE")

    hep_map = kb["hepatic_child_pugh"].get(patient.child_pugh, kb["hepatic_child_pugh"]["NONE"])
    crp_elevated = (
        patient.crp_mg_l is not None and patient.crp_mg_l >= kb["inflam_crp"]["threshold_mg_l"]
    )
    inf_map = kb["inflam_crp"]["elevated"] if crp_elevated else kb["inflam_crp"]["normal"]
    if patient.egfr is None or patient.egfr >= 60.0:
        ren_map = kb["renal_egfr"]["normal_ge_60"]
    elif patient.egfr >= 30.0:
        ren_map = kb["renal_egfr"]["ckd3_30_to_59"]
    else:
        ren_map = kb["renal_egfr"]["ckd45_le_30"]

    ddi_kb = kb["ddi_modifiers"]
    es_to_ddi_key = {
        "bupropion": "bupropion",
        "fluoxetina": "fluoxetine",
        "paroxetina": "paroxetine",
        "quinidina": "quinidine",
        "terbinafina": "terbinafine",
        "cinacalcet": "cinacalcet",
        "duloxetina": "duloxetine",
        "mirabegron": "mirabegron",
        "abiraterona": "abiraterone",
        "sertralina": "sertraline",
        "omeprazol": "omeprazole",
        "esomeprazol": "esomeprazole",
        "fluvoxamina": "fluvoxamine",
        "ticlopidina": "ticlopidine",
        "moclobemida": "moclobemide",
        "fluconazol": "fluconazole",
        "voriconazol": "voriconazole",
        "miconazol": "miconazole",
        "amiodarona": "amiodarone",
        "sulfametoxazol": "sulfamethoxazole",
        "cotrimoxazol": "sulfamethoxazole",
        "ritonavir": "ritonavir",
        "paxlovid": "paxlovid",
        "itraconazol": "itraconazole",
        "ketoconazol": "ketoconazole",
        "posaconazol": "posaconazole",
        "claritromicina": "clarithromycin",
        "eritromicina": "erythromycin",
        "diltiazem": "diltiazem",
        "verapamilo": "verapamil",
        "ciclosporina": "cyclosporine",
        "gemfibrozilo": "gemfibrozil",
        "brivudina": "brivudine",
        "alopurinol": "allopurinol",
        "febuxostat": "febuxostat",
        "rifampicina": "rifampin",
        "carbamazepina": "carbamazepine",
        "fenitoina": "phenytoin",
        "hierba_de_san_juan": "st_johns_wort",
    }

    def _norm_ddi_drug(name: str) -> str:
        canon = normalize_drug_token(name)
        return es_to_ddi_key.get(canon, canon)

    drugs_lower = [_norm_ddi_drug(d) for d in active_and_planned_drugs]
    result: dict[str, dict[str, Any]] = {}

    for enz in enzymes:
        phi_ddi = 1.0
        ddi_sources: list[str] = []
        for drug in drugs_lower:
            mod = ddi_kb.get(drug)
            if mod and enz in mod:
                val = float(mod[enz])
                if val < phi_ddi or (val > 1.0 and phi_ddi == 1.0):
                    phi_ddi = val
                ddi_sources.append(f"{drug}({mod.get('strength', 'MOD')}->{val})")
            elif external_ddi_overrides and drug in external_ddi_overrides and enz in external_ddi_overrides[drug]:
                val = float(external_ddi_overrides[drug][enz])
                if val < phi_ddi:
                    phi_ddi = val
                ddi_sources.append(f"{drug}(pascal->{val})")

        phi_hep = float(hep_map.get(enz, 1.0))
        phi_ren = float(ren_map.get(enz, 1.0))
        phi_inf = float(inf_map.get(enz, 1.0))
        combined = round(phi_ddi * phi_hep * phi_ren * phi_inf, 3)

        result[enz] = {
            "phi_ddi": phi_ddi,
            "phi_hepatic": phi_hep,
            "phi_renal": phi_ren,
            "phi_inflam": phi_inf,
            "phi_total": combined,
            "ddi_sources": ddi_sources,
            "hepatic_class": patient.child_pugh,
            "crp_elevated": crp_elevated,
            "egfr": patient.egfr,
        }
    return result


def estimate_iwpc_warfarin_daily_mg(
    patient: PatientContextInput,
    vkorc1_aa: bool = False,
    cyp2c9_dip: str = "*1/*1",
    dominant_ancestry: str = "EUR",
    vkorc1_genotype: Optional[str] = None,
    cyp4f2_star3: bool = False,
    all_drugs_norm: Optional[set[str]] = None,
) -> float:
    """Authentic published IWPC NEJM 2009 quantitative warfarin daily dose estimator (mg/day) + CYP4F2*3."""
    age_decades = patient.age / 10.0
    height_cm = 168.0
    weight_kg = patient.weight_kg or 70.0
    sqrt_weekly = 5.6044 - 0.2614 * age_decades + 0.0087 * height_cm + 0.0128 * weight_kg

    # VKORC1 (-1639G>A): authentic distinction AA vs GA vs GG (never penalize GG as GA!)
    vk = (vkorc1_genotype or "").upper().replace(" ", "")
    if vkorc1_aa or vk in {"AA", "A/A", "TT", "T/T"}:
        sqrt_weekly -= 1.6974
    elif vk in {"GA", "G/A", "AG", "A/G", "CT", "C/T", "TC", "T/C"}:
        sqrt_weekly -= 0.8677
    elif vk in {"GG", "G/G", "CC", "C/C"}:
        pass  # Wild-type VKORC1 G/G -> 0 penalty
    else:
        # Unknown VKORC1 -> neutral IWPC missing term (-0.4854)
        sqrt_weekly -= 0.4854

    # CYP2C9 exact NEJM 2009 coefficients (including *1/*3 = -0.9357, *2/*2 = -1.0616, plus AFR *5/*6/*8/*11)
    dip = (cyp2c9_dip or "*1/*1").upper()
    if "*3/*3" in dip or "*6/*6" in dip:
        sqrt_weekly -= 2.3312
    elif "*2/*3" in dip or "*3/*2" in dip:
        sqrt_weekly -= 1.9206
    elif "*2/*2" in dip:
        sqrt_weekly -= 1.0616
    elif "*1/*3" in dip or "*3/*1" in dip or "*1/*6" in dip or "*6/*1" in dip:
        sqrt_weekly -= 0.9357
    elif any(tok in dip for tok in ("*1/*2", "*2/*1", "*1/*5", "*1/*8", "*1/*11")):
        sqrt_weekly -= 0.5211

    if dominant_ancestry in {"EAS", "SAS"}:
        sqrt_weekly -= 0.1092
    elif dominant_ancestry == "AFR":
        sqrt_weekly -= 0.2760

    drugs = all_drugs_norm or set()
    if {"carbamazepina", "fenitoina", "rifampicina"} & drugs:
        sqrt_weekly += 1.1816
    if "amiodarona" in drugs:
        sqrt_weekly -= 0.5503

    weekly_mg = max(5.25, (max(1.8, sqrt_weekly) ** 2))
    # CPIC Warfarin 2017: CYP4F2*3 increases maintenance dose ~5-10% in non-AFR ancestry
    if cyp4f2_star3 and dominant_ancestry != "AFR":
        weekly_mg *= 1.07
    daily_mg = round(min(10.0, max(0.75, weekly_mg / 7.0)), 1)
    return daily_mg


# ------------------------- Layer A & B: PRS + CalPred -------------------------


def evaluate_prs_cell(
    prs: PRSInput,
    req: CubeQueryRequest,
    anc_norm: dict[str, float],
    dominant_ancestry: str,
    is_admixed: bool,
    prs_engine: str,
) -> tuple[CubeActionCell, list[str]]:
    """Evaluate one PRS input with Stage 0.5, CIF/TTB, multi-ancestry calibration & CalPred abstention."""
    kb_prs = get_kb_bundle()["prs_calpred_v31"]
    domain = prs.domain.strip().upper()
    extra_notes: list[str] = []

    # 1. Stage 0.5 Pre-QC Blacklist (psychiatric / non-APOE AD PRS)
    bl = check_stage05_blacklist(domain)
    if bl:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="No Creíble / Ruido Sin Validez Clínica",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="Sin validez clínica accionable.",
            npv_statement="No aplica.",
            declared_limits=[f"Etapa 0.5 Pre-QC ({bl['reason_code']}): suprimido antes del QC técnico."],
            subcodes=[bl["reason_code"]],
        )
        return (
            CubeActionCell(
                cell_id=f"prs_{domain.lower()}",
                gene_or_domain=domain,
                branch="TRAIT_NOISE",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "TRAIT_NOISE", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Ruido sin validez clínica (Invariante I3): PROHIBIDO confirmar o repetir pruebas de ADN.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="Este puntaje poligénico no se usa para diagnóstico ni para elegir tratamientos.",
                    what_it_does_not_mean_no=bl["patient_what_it_does_not_mean"],
                    relevance_now_vs_future="Relevancia clínica actual y futura: NULA.",
                    evidence_citations=[bl["evidence_ref"]],
                ),
                daily_modifiable_actions=build_daily_actions("BRAIN_DEMENTIA" if "AD" in domain else "GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Suprimir {domain}; no actuar ni solicitar exámenes confirmatorios.",
                    gp_15sec_noise_script=bl["gp_15sec_script"],
                ),
            ),
            extra_notes,
        )

    # 2. WES cannot compute genome-wide PRS (supports per-PRS assay_override!)
    eff_prs_assay = prs.assay_override or req.assay
    if eff_prs_assay.platform == "WES":
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=5,
            label="No Creíble / Punto Ciego del Ensayo",
            epistemic_state="INDETERMINATE_BLIND_SPOT",
            prov_subtype="NONE",
            ppv_statement="WES carece de cobertura intergénica/intrónica para calcular PRS.",
            npv_statement="Imposible imputar PRS confiable desde exoma.",
            declared_limits=["WES captura ~1–2 % del genoma y es punto ciego para PRS."],
            subcodes=["WES_PRS_BLIND_SPOT"],
        )
        return (
            CubeActionCell(
                cell_id=f"prs_{domain.lower()}",
                gene_or_domain=domain,
                branch="PRS_CALIBRATED",
                alert_tier="TIER_3_MONITOR",
                coordinates=_make_coords(req, dominant_ancestry, "INDETERMINATE_BLIND_SPOT", "PRS_CALIBRATED", "TIER_3_MONITOR"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "biochemistry_imaging",
                    "ROUTINE",
                    "Usar biomarcadores clínicos directos (LDL/ApoB, CAC, BI-RADS, OGTT) en lugar de PRS desde WES.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="El exoma (WES) no sirve para calcular puntajes poligénicos.",
                    what_it_does_not_mean_no="No implica riesgo bajo ni alto; simplemente no es medible con esta tecnología.",
                    relevance_now_vs_future="Usar pruebas bioquímicas/imagenológicas clínicas.",
                ),
                daily_modifiable_actions=build_daily_actions(domain if domain in {"CAD", "BREAST", "T2D"} else "CAD"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_3_RISK_CALENDAR_CASCADE",
                    one_line_clinical_action=f"Ignorar PRS {domain} derivado de WES; estratificar con biomarcadores clínicos.",
                ),
            ),
            extra_notes,
        )

    # 3. Fine ESTABLISHED_DISEASE_OVERRIDE(disease_D)
    est_blocked, est_code = check_established_disease_override(domain, req.patient)
    if est_blocked:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Suprimido por Enfermedad Establecida",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="El PRS primario de incidencia no aplica una vez establecida la enfermedad.",
            npv_statement="Un PRS bajo jamás debe usarse para suspender tratamientos de prevención secundaria (ej. estatinas post-ICP).",
            declared_limits=[f"{est_code}: prevalecen guías de prevención secundaria y PGx activa."],
            subcodes=[est_code],
        )
        return (
            CubeActionCell(
                cell_id=f"prs_{domain.lower()}",
                gene_or_domain=domain,
                branch="PRS_CALIBRATED",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Enfermedad ya diagnosticada: no usar PRS primario ni repetir ADN para riesgo poblacional.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes=f"Como ya existe diagnóstico establecido en {domain}, el manejo depende de tus tratamientos y controles actuales, no de un puntaje predictivo inicial.",
                    what_it_does_not_mean_no="Un PRS bajo NO significa que puedas suspender medicamentos (como estatinas o anticoagulantes); un PRS alto no agrega un nuevo diagnóstico.",
                    relevance_now_vs_future="Relevancia del PRS primario: NULA hoy (priorizar farmacogenética de medicación activa).",
                ),
                daily_modifiable_actions=build_daily_actions(domain if domain in {"CAD", "BREAST", "T2D"} else "CAD"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Anular PRS primario {domain} ({est_code}); mantener prevención secundaria plena y priorizar PGx.",
                    gp_15sec_noise_script=f"El puntaje poligénico de {domain} solo predice aparición antes del diagnóstico; ahora nos guiamos por metas clínicas y farmacogenética.",
                ),
            ),
            extra_notes,
        )

    # 4. Competing Mortality / Per-Domain TTB Gate (e.g. EUR-6 & MODERATE_COMORBID >=10y TTB cancer PRS)
    cm_cfg = kb_prs["competing_mortality_tiers"][req.patient.competing_mortality_tier]
    dom_ttb_years = float(kb_prs["domains"].get(domain, {}).get("ttb_years", 5.0))
    suppress_by_ttb = bool(cm_cfg["suppress_prs"]) or (
        bool(cm_cfg.get("suppress_ttb_ge_10y")) and dom_ttb_years >= 10.0
    )
    if suppress_by_ttb:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Suprimido por Futilidad de Mortalidad Competitiva (TTB)",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="La probabilidad de supervivencia más allá del Tiempo al Beneficio (TTB) es <50 %.",
            npv_statement="Evita cascadas diagnósticas fútiles (ej. biopsias prostáticas o estatinas preventivas).",
            declared_limits=[
                "COMPETING_MORTALITY_FUTILITY: PRS preventivo suprimido (PGx aguda/procedimental como RYR1 permanece 100 % exenta)."
            ],
            subcodes=["COMPETING_MORTALITY_FUTILITY"],
        )
        return (
            CubeActionCell(
                cell_id=f"prs_{domain.lower()}",
                gene_or_domain=domain,
                branch="PRS_CALIBRATED",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Compuerta TTB vs. mortalidad competitiva: no solicitar tamizajes ni biopsias preventivas fútiles.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="Priorizamos tu seguridad inmediata, confort y compatibilidad de medicamentos/cirugías por sobre estadísticas a 10 años.",
                    what_it_does_not_mean_no="Suprimir este puntaje evita estudios invasivos innecesarios sin afectar tu cuidado médico ni la seguridad anestésica/farmacológica.",
                    relevance_now_vs_future="Relevancia preventiva a largo plazo: NULA (TTB > horizonte clínico).",
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Suprimir PRS {domain} por compuerta TTB/mortalidad competitiva; evitar sobre-tamizaje.",
                    gp_15sec_noise_script="Este cálculo proyecta riesgos a 10 años y no aporta beneficio frente a las prioridades clínicas actuales.",
                ),
            ),
            extra_notes,
        )

    # 4b. BREAST PRS strict biological sex gate (never emit female breast PRS MRI advice in 46,XY males)
    if domain == "BREAST" and req.patient.sex != "F":
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Suprimido — PRS Mamario No Indicado en Varones",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="Los puntajes poligénicos de cáncer de mama (BOADICEA/PRS313) están validados para tamizaje femenino; en varones la evaluación hereditaria depende de genes monogénicos (BRCA2/BRCA1/PALB2).",
            npv_statement="No aplica.",
            declared_limits=["BREAST_PRS_MALE_NOT_INDICATED: suprimido en sexo masculino (evaluar BRCA2/historia familiar si existe sospecha)."],
            subcodes=["BREAST_PRS_MALE_NOT_INDICATED"],
        )
        return (
            CubeActionCell(
                cell_id="prs_breast",
                gene_or_domain="BREAST",
                branch="PRS_CALIBRATED",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "No usar PRS mamario femenino en varones; en caso de antecedentes familiares importantes, evaluar panel monogénico (BRCA2).",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="El puntaje poligénico mamario está calibrado para tamizaje femenino y no se utiliza en varones.",
                    what_it_does_not_mean_no="No indica riesgo elevado ni justifica mamografía o RMN de rutina; si hubiera antecedentes familiares fuertes de cáncer de mama masculino, el estudio relevante es BRCA2.",
                    relevance_now_vs_future="Relevancia clínica del PRS mamario en varones: NULA.",
                    evidence_citations=["BOADICEA v7 / CanRisk", "NCCN HBOC"],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action="Suprimir PRS mamario en sexo masculino; usar historia familiar/BRCA2 si procede.",
                    gp_15sec_noise_script="Este PRS está calibrado solo para mujeres y no cambia la conducta en varones.",
                ),
            ),
            extra_notes,
        )

    # 5. PROSTATE_BARCODE1 strict age [55, 69] & p_EUR >= 0.80 locks
    if domain == "PROSTATE_BARCODE1":
        dom_cfg = kb_prs["domains"]["PROSTATE_BARCODE1"]
        if req.patient.sex != "M" or req.patient.age < dom_cfg["min_age"] or req.patient.age > dom_cfg["max_age"]:
            verdict = CredibilityVerdict(
                tier=5,
                score_0_100=5,
                label="Suprimido — Fuera de Ventana Etaria BARCODE1",
                epistemic_state="SUPPRESSED_NON_ACTIONABLE",
                prov_subtype="NONE",
                ppv_statement=f"BARCODE1 (NEJM 2025) solo está validado en varones de {dom_cfg['min_age']}–{dom_cfg['max_age']} años (paciente: {req.patient.age} a.).",
                npv_statement="Fuera de ventana etaria genera sobrediagnóstico y biopsias innecesarias.",
                declared_limits=["Etapa 0.5 BARCODE1_AGE_WINDOW_LOCK: edad fuera de [55, 69]."],
                subcodes=["BARCODE1_AGE_WINDOW_SUPPRESSED"],
            )
            return (
                CubeActionCell(
                    cell_id="prs_prostate_barcode1",
                    gene_or_domain="PROSTATE_BARCODE1",
                    branch="PRS_CALIBRATED",
                    alert_tier="TIER_4_SUPPRESSED",
                    coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam(
                        "none",
                        "NONE",
                        "BARCODE1 fuera de ventana etaria [55–69]: NO ordenar biopsia ni RMN prostática por este PRS.",
                    ),
                    meaning_block=MeaningBlock(
                        what_it_means_yes="El estudio BARCODE1 únicamente mostró beneficio en varones entre 55 y 69 años de ancestría europea.",
                        what_it_does_not_mean_no="Un percentil alto fuera de esa edad NO indica cáncer ni justifica biopsias prostáticas innecesarias.",
                        relevance_now_vs_future="Relevancia clínica actual: NULA (fuera de ventana validada).",
                        evidence_citations=["BARCODE1 Trial, NEJM 2025"],
                    ),
                    daily_modifiable_actions=build_daily_actions("PROSTATE"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action="Descartar BARCODE1 por edad fuera de [55–69]; no indicar biopsia prostática.",
                        gp_15sec_noise_script="El protocolo BARCODE1 solo aplica a varones de 55 a 69 años; a tu edad las guías recomiendan evitar sobrediagnóstico.",
                    ),
                ),
                extra_notes,
            )

        if anc_norm.get("EUR", 0.0) < dom_cfg["min_eur_ancestry_fraction"]:
            verdict = CredibilityVerdict(
                tier=5,
                score_0_100=12,
                label="Punto Ciego por Ancestría (BARCODE1 Solo EUR)",
                epistemic_state="INDETERMINATE_BLIND_SPOT",
                prov_subtype="NONE",
                ppv_statement=f"BARCODE1 requiere p_EUR >= 0,80 (paciente: p_EUR={anc_norm.get('EUR', 0.0):.2f}); pierde calibración en ancestría mestiza/AFR/EAS.",
                npv_statement="No usar BARCODE1 eurocéntrico para decidir biopsia en pacientes no-EUR.",
                declared_limits=[
                    "BARCODE1_NON_EUR_ANCESTRY_BLOCK: usar únicamente PRS multi-ancestría (ej. 451 SNPs, Chen Nat Genet 2023) o decisión compartida estándar por PSA."
                ],
                subcodes=["BARCODE1_NON_EUR_ANCESTRY_BLOCK"],
            )
            return (
                CubeActionCell(
                    cell_id="prs_prostate_barcode1",
                    gene_or_domain="PROSTATE_BARCODE1",
                    branch="PRS_CALIBRATED",
                    alert_tier="TIER_3_MONITOR",
                    coordinates=_make_coords(req, dominant_ancestry, "INDETERMINATE_BLIND_SPOT", "PRS_CALIBRATED", "TIER_3_MONITOR"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam(
                        "none",
                        "NONE",
                        "Bloquear BARCODE1 eurocéntrico; no disparar biopsia sesgada. Discutir PSA estándar según clínica.",
                    ),
                    meaning_block=MeaningBlock(
                        what_it_means_yes="El puntaje BARCODE1 fue construido solo en población europea y se descalibra en tu composición genética.",
                        what_it_does_not_mean_no="No justifica biopsias ni alarma; tu médico puede guiar controles prostáticos habituales con PSA.",
                        relevance_now_vs_future="Excluido por límite de ancestría; preferir PRS multi-ancestría validado cuando esté disponible.",
                        evidence_citations=["BARCODE1 NEJM 2025", "Chen et al. Nat Genet 2023 (451-SNP Multi-Ancestry)"],
                    ),
                    daily_modifiable_actions=build_daily_actions("PROSTATE"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action="Bloquear BARCODE1 (p_EUR < 0,80); no indicar biopsia prostática por PRS sesgado.",
                        gp_15sec_noise_script="Este puntaje prostático solo está calibrado en población europea; no debe guiar biopsias en ancestría latinoamericana/africana/asiática.",
                    ),
                ),
                extra_notes,
            )

        # Valid BARCODE1 window (e.g. EUR-3: 58M 100% EUR p94)
        is_high = prs.percentile >= dom_cfg["percentile_action_threshold"]
        is_clia_wgs = req.assay.lab_grade == "CLIA_CAP_CLINICAL" and req.assay.platform == "WGS_30X_SHORT"
        verdict = CredibilityVerdict(
            tier=1 if is_clia_wgs else 2,
            score_0_100=90 if is_clia_wgs else 80,
            label="PRS Calibrado en Ventana BARCODE1 Válida",
            epistemic_state="MODIFIER_CALIBRATED",
            prov_subtype="NONE",
            ppv_statement="Cumple estrictamente ventana BARCODE1 (varón 55–69 a. y p_EUR >= 0,80).",
            npv_statement="No descarta variantes monogénicas BRCA2/HOXB13 en microarray DTC.",
            declared_limits=[
                "Si proviene de chip DTC, BRCA2/LDLR siguen en BLIND_SPOT y se recomienda confirmar con evaluación clínica."
            ] if req.assay.platform == "DTC_ARRAY_RAW" else ["Calibrado en WGS 30x CLIA."],
            subcodes=["BARCODE1_VALID_WINDOW"],
        )
        return (
            CubeActionCell(
                cell_id="prs_prostate_barcode1",
                gene_or_domain="PROSTATE_BARCODE1",
                branch="PRS_CALIBRATED",
                alert_tier="TIER_1_SHORT_TERM" if is_high else "TIER_3_MONITOR",
                coordinates=_make_coords(req, dominant_ancestry, "MODIFIER_CALIBRATED", "PRS_CALIBRATED", "TIER_1_SHORT_TERM" if is_high else "TIER_3_MONITOR"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "biochemistry_imaging" if is_high else "none",
                    "SHORT_TERM_1_4W" if is_high else "NONE",
                    "Percentil >=90 en ventana BARCODE1 válida: iniciar protocolo dirigido de PSA + RMN prostática multiparamétrica (sin repetir ADN)."
                    if is_high
                    else "Percentil <90: seguimiento habitual por edad.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes=(
                        f"Tu perfil poligénico de próstata está en el percentil {prs.percentile:.0f} dentro de la ventana exacta (55–69 años, EUR) donde el ensayo BARCODE1 demostró utilidad de tamizaje dirigido con PSA + RMN."
                        if is_high
                        else f"Tu puntaje prostático (percentil {prs.percentile:.0f}) está por debajo del umbral de tamizaje intensivo BARCODE1."
                    ),
                    what_it_does_not_mean_no="NO es un diagnóstico de cáncer de próstata; la mayoría de varones en este grupo no tienen cáncer agresivo, pero el tamizaje con RMN evita biopsias innecesarias y detecta tumores relevantes a tiempo.",
                    relevance_now_vs_future="Alta relevancia HOY (ventana etaria activa 55–69 años).",
                    evidence_citations=["BARCODE1 Trial, NEJM 2025"],
                ),
                daily_modifiable_actions=build_daily_actions("PROSTATE"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_3_RISK_CALENDAR_CASCADE",
                    one_line_clinical_action=(
                        f"BARCODE1 válido (p{prs.percentile:.0f}, 55–69 a., EUR): solicitar PSA + RMN prostática multiparamétrica."
                        if is_high
                        else "BARCODE1 debajo de p90: cuidado habitual."
                    ),
                ),
            ),
            extra_notes,
        )

    # 5b. PROSTATE_MULTI (Chen Nat Genet 2023 — Multi-Ancestry 451-SNP, ages 45-69 / 40-69 in AFR; NEVER falls into CAD!)
    if domain == "PROSTATE_MULTI":
        dom_cfg = kb_prs["domains"]["PROSTATE_MULTI"]
        min_age = dom_cfg["min_age_afr"] if anc_norm.get("AFR", 0.0) >= 0.25 else dom_cfg["min_age"]
        if req.patient.sex != "M" or req.patient.age < min_age or req.patient.age > dom_cfg["max_age"]:
            verdict = CredibilityVerdict(
                tier=5,
                score_0_100=5,
                label="Suprimido — Fuera de Ventana Etaria de Próstata Multi-Ancestría",
                epistemic_state="SUPPRESSED_NON_ACTIONABLE",
                prov_subtype="NONE",
                ppv_statement=f"PROSTATE_MULTI aplica en varones de {min_age}–{dom_cfg['max_age']} años (paciente: {req.patient.sex}, {req.patient.age} a.).",
                npv_statement="Evita sobrediagnóstico fuera de la ventana clínica.",
                declared_limits=[f"PROSTATE_MULTI_AGE_SEX_LOCK: fuera de ventana ({min_age}–{dom_cfg['max_age']} a., sexo M)."],
                subcodes=["PROSTATE_MULTI_WINDOW_SUPPRESSED"],
            )
            return (
                CubeActionCell(
                    cell_id="prs_prostate_multi",
                    gene_or_domain="PROSTATE_MULTI",
                    branch="PRS_CALIBRATED",
                    alert_tier="TIER_4_SUPPRESSED",
                    coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam("none", "NONE", "Fuera de ventana etaria/sexo para tamizaje prostático."),
                    meaning_block=MeaningBlock(
                        what_it_means_yes=f"El puntaje prostático multi-ancestría solo se utiliza en varones entre {min_age} y {dom_cfg['max_age']} años.",
                        what_it_does_not_mean_no="No indica cáncer ni justifica biopsia prostática fuera de la ventana clínica.",
                        relevance_now_vs_future="Relevancia clínica actual: NULA.",
                        evidence_citations=["Chen et al., Nat Genet 2023 (451-SNP Multi-Ancestry)"],
                    ),
                    daily_modifiable_actions=build_daily_actions("PROSTATE"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action="Suprimir PROSTATE_MULTI por edad/sexo fuera de ventana.",
                        gp_15sec_noise_script="Este puntaje prostático multi-ancestría solo aplica en varones dentro de la ventana etaria validada.",
                    ),
                ),
                extra_notes,
            )

    # 6. Continuous Multi-Ancestry Calibrated PRS + CalPred 90% CI (CAD, BREAST, PROSTATE_MULTI, CRC, T2D, CKD, AF)
    if domain not in kb_prs["domains"]:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Dominio PRS No Validado en Core v3.2",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement=f"El dominio '{domain}' no pertenece a los puntajes calibrados validados del Core v3.2.",
            npv_statement="No sustituye evaluación clínica.",
            declared_limits=["UNRECOGNIZED_PRS_DOMAIN_SUPPRESSED: jamás redirigir un PRS desconocido a CAD."],
            subcodes=["UNRECOGNIZED_PRS_DOMAIN_SUPPRESSED"],
        )
        return (
            CubeActionCell(
                cell_id=f"prs_{domain.lower()}",
                gene_or_domain=domain,
                branch="PRS_CALIBRATED",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "PRS_CALIBRATED", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam("none", "NONE", "Dominio PRS fuera del catálogo clínico validado."),
                meaning_block=MeaningBlock(
                    what_it_means_yes=f"El dominio '{domain}' no tiene validación clínica calibrada en el Cubo.",
                    what_it_does_not_mean_no="No genera alertas clínicas ni requiere pruebas adicionales.",
                    relevance_now_vs_future="Sin uso clínico activo.",
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Suprimir dominio PRS no reconocido ({domain}).",
                ),
            ),
            extra_notes,
        )
    dom_cfg = kb_prs["domains"][domain]
    lam_r2_map = kb_prs["ancestry_retention_lambda_r2"].get(domain, kb_prs["ancestry_retention_lambda_r2"]["CAD"])
    lambda_beta = sum(anc_norm.get(a, 0.0) * math.sqrt(lam_r2_map.get(a, 0.70)) for a in anc_norm)
    if prs.prs_training_ancestry == "EUR_ONLY_LEGACY" and dominant_ancestry != "EUR":
        lambda_beta *= 0.85
    lambda_beta = max(0.50, min(1.0, lambda_beta))

    z_val = prs.z_score if prs.z_score is not None else percentile_to_z(prs.percentile)
    beta_age = max(
        0.12,
        dom_cfg["beta_eur_per_sd_ref45"] - dom_cfg["age_decay_per_year_after_45"] * max(0, req.patient.age - 45),
    )
    eff_beta = beta_age * lambda_beta
    log_hr_prs = eff_beta * z_val - 0.5 * (eff_beta ** 2)
    hr_prs = math.exp(log_hr_prs)

    # CalPred contextual SE
    cp = kb_prs["calpred_uncertainty"]
    se_log_hr = cp["base_log_hr_se"]
    if is_admixed or dominant_ancestry != "EUR":
        se_log_hr += cp["non_eur_admixture_penalty_se"] * (1.0 - anc_norm.get("EUR", 0.0))
        if prs.prs_training_ancestry == "EUR_ONLY_LEGACY":
            se_log_hr += cp.get("eur_only_legacy_extra_se", 0.12)
    if eff_prs_assay.platform == "DTC_ARRAY_RAW":
        se_log_hr += cp["dtc_array_imputation_penalty_se"]
        if anc_norm.get("AFR", 0.0) >= 0.35:
            se_log_hr += cp["afr_dtc_extra_penalty_se"]

    hr_low = math.exp(log_hr_prs - cp["z_90"] * se_log_hr)
    hr_high = math.exp(log_hr_prs + cp["z_90"] * se_log_hr)

    # Domain-specific calibrated absolute risk, threshold tau & horizon
    horizon_label = "10 años"
    tau = 7.5
    p_base = 5.0
    extra_mult = 1.0
    subcodes: list[str] = [f"PRS_ENGINE_{prs_engine.split()[0].upper()}"]
    declared_limits: list[str] = []
    citations = ["Khera NEJM 2016 (observacional)", "CalPred Hou Nat Genet 2024", "PROSPER / GAUDI Nat Commun 2024"]

    if domain == "CAD":
        tau = (
            dom_cfg.get("prevent_action_threshold_10y_pct", 5.0)
            if prs.risk_calculator == "PREVENT"
            else dom_cfg["decision_threshold_10y_pct"]
        )
        base_prevent = prs.p_base_10y_override_pct or req.patient.labs.get("prevent_10y_pct")
        if base_prevent is None:
            if req.patient.age < 45:
                base_prevent = 2.0 if req.patient.sex == "M" else 1.2
            elif req.patient.age < 60:
                base_prevent = 5.0 if req.patient.sex == "M" else 3.2
            else:
                base_prevent = 9.0 if req.patient.sex == "M" else 6.0
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = base_prevent * anc_mult
        if dominant_ancestry == "SAS":
            subcodes.append("SAS_CAD_MULTIPLIER_APPLIED")
            if req.patient.bmi is not None and req.patient.bmi >= dom_cfg["sas_bmi_risk_cutoff"]:
                extra_mult *= dom_cfg["sas_bmi_hr"]
                subcodes.append("SAS_BMI_GE23_RISK_ENHANCER")
        lpa = req.patient.labs.get("lpa_mg_dl")
        if lpa is None and req.patient.labs.get("lpa_nmol_l") is not None:
            lpa = round(float(req.patient.labs["lpa_nmol_l"]) / 2.4, 1)
        if lpa is not None and lpa >= dom_cfg["lpa_mg_dl_threshold"]:
            # Core v3.2 FIX: Subtract reference median (15 mg/dL), NOT 50 mg/dL (which yielded HR=1.0 at 50!)
            ref_med = float(dom_cfg.get("lpa_reference_median_mg_dl", 15.0))
            lpa_hr = dom_cfg["lpa_hr_per_50_mg_dl"] ** (max(0.0, lpa - ref_med) / 50.0)
            extra_mult *= lpa_hr
            subcodes.append("LPA_RISK_ENHANCER_APPLIED")
            citations.append("ESC/ACC-AHA Lp(a) Risk Enhancer (mediana ref 15 mg/dL)")
        if dominant_ancestry == "EAS":
            declared_limits.append(
                "Ancestría EAS: ASCVD basal recalibrado (~0,6x) y separado explícitamente del riesgo de hemorragia intracraneal (HIC 2,6x)."
            )
            subcodes.append("EAS_ASCVD_ICH_SEPARATED")

    elif domain == "BREAST":
        citations.append("BOADICEA v7 / CanRisk (Br J Cancer 2025) / WISDOM 1.0 (JAMA 2025)")
        p_life_base = sum(anc_norm.get(a, 0.0) * dom_cfg["p_base_lifetime_pct"].get(a, 10.0) for a in anc_norm)
        rem_factor = max(0.28, min(1.0, (80.0 - req.patient.age) / 50.0))
        p_rem_base = p_life_base * rem_factor
        # Core v3.2: Support 6q25 allelic dosage (0|1|2) + BI-RADS breast density modifier
        n_6q25 = (
            prs.protective_6q25_allele_count
            if prs.protective_6q25_allele_count is not None
            else (1 if prs.has_6q25_protective else 0)
        )
        if n_6q25 > 0:
            extra_mult *= 0.63 ** n_6q25
            subcodes.append(f"AMR_6Q25_PROTECTIVE_DOSAGE_{n_6q25}")
            citations.append("Fejerman Nat Commun 2014 (6q25 rs140068132)")
        if req.patient.breast_density_birads:
            bd_hr = float(dom_cfg.get("breast_density_hr", {}).get(req.patient.breast_density_birads, 1.0))
            extra_mult *= bd_hr
            subcodes.append(f"BREAST_DENSITY_BIRADS_{req.patient.breast_density_birads}")

        if dominant_ancestry in {"EAS", "SAS"} and 40 <= req.patient.age <= 55:
            age_k = _breast_age_key(req.patient.age)
            p_base = dom_cfg["p_base_10y_by_age_band"][dominant_ancestry][age_k]
            tau = dom_cfg["eas_peak_10y_threshold_pct"]
            horizon_label = "10 años (pico etario EAS/SAS 45–55 a.)"
            subcodes.append("EAS_PEAK_10Y_BREAST_TRIAGE")
            declared_limits.append(
                "Doble paradoja mama EAS: P_base vitalicio ~6,5 % (no 12,5 % EUR); se usa triage a 10 años (>=3 % -> DBT + ecografía, sin sobre-indicar RMN ni tamoxifeno)."
            )
        else:
            p_base = p_rem_base
            tau = dom_cfg["lifetime_mri_threshold_pct"]
            horizon_label = f"riesgo remanente hasta los 80 años (desde {req.patient.age} a.)"
            if req.patient.age >= 65:
                subcodes.append("CONDITIONAL_REMAINING_RISK_OLDER_ADULT")

    elif domain == "PROSTATE_MULTI":
        citations.append("Chen et al., Nat Genet 2023 (451-SNP Multi-Ancestry Prostate PRS)")
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or (3.8 if req.patient.age >= 55 else 1.8)) * anc_mult
        subcodes.append("PROSTATE_MULTI_ANCESTRY_CALIBRATED")

    elif domain == "CRC":
        citations.append("USPSTF Colorectal Screening / Multi-Ancestry CRC PRS")
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or (1.8 if req.patient.age >= 50 else 0.7)) * anc_mult
        declared_limits.append(
            "CANDADO CRC: un puntaje poligénico bajo JAMÁS retrasa la colonoscopía de rutina desde los 45 años ni sustituye el estudio de Síndrome de Lynch ante antecedentes familiares."
        )

    elif domain == "T2D":
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or 7.5) * anc_mult
        bmi_cut = (
            dom_cfg.get("asian_bmi_cutoff", 23.0)
            if dominant_ancestry in {"EAS", "SAS"}
            else dom_cfg.get("standard_bmi_cutoff", 25.0)
        )
        if req.patient.bmi is not None and req.patient.bmi >= bmi_cut:
            extra_mult *= 1.35
            if dominant_ancestry in {"EAS", "SAS"}:
                subcodes.append("ASIAN_BMI_GE23_T2D_MODIFIER")
    elif domain == "CKD":
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or 6.0) * anc_mult
    else:  # AF
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or 5.0) * anc_mult

    # Coupled competing-risk attenuation for MODERATE_COMORBID
    cif_factor = 0.88 if req.patient.competing_mortality_tier == "MODERATE_COMORBID" else 1.0
    p_base_frac = min(0.65, max(0.002, (p_base / 100.0) * cif_factor))

    r_point = round(100.0 * (1.0 - (1.0 - p_base_frac) ** (hr_prs * extra_mult)), 1)
    r_low = round(100.0 * (1.0 - (1.0 - p_base_frac) ** (hr_low * extra_mult)), 1)
    r_high = round(100.0 * (1.0 - (1.0 - p_base_frac) ** (hr_high * extra_mult)), 1)

    # Selective Abstention Gate (CalPred 90% CI straddles tau OR severe DTC admixture bias — uses eff_prs_assay!)
    straddles_tau = (r_low < tau < r_high)
    severe_dtc_afr_bias = (
        eff_prs_assay.platform == "DTC_ARRAY_RAW"
        and anc_norm.get("AFR", 0.0) >= 0.45
        and domain in {"CKD", "CAD"}
    )
    amr_dtc_t2d_uncertain = (
        eff_prs_assay.platform == "DTC_ARRAY_RAW"
        and anc_norm.get("AMR", 0.0) >= 0.50
        and domain == "T2D"
    )
    should_abstain = straddles_tau or severe_dtc_afr_bias or amr_dtc_t2d_uncertain

    # Patch 6: Young <45 extreme PRS or premature FH on DTC -> Monogenic CLIA Panel reflex (uses eff_prs_assay!)
    young_monogenic_reflex = (
        eff_prs_assay.platform == "DTC_ARRAY_RAW"
        and req.patient.age < 45
        and domain in {"CAD", "BREAST"}
        and (prs.percentile >= 95.0 or bool(req.patient.family_history_premature))
    )
    if young_monogenic_reflex:
        subcodes.append("YOUNG_EXTREME_PRS_OR_PREMATURE_FH_REFLEX")
        declared_limits.append(
            "Parche 6 v3.1: en <45 años con chip DTC y PRS >=p95 o historia familiar prematura, el chip NO descarta causa monogénica (BRCA1/2/PALB2 o LDLR/APOB/PCSK9) -> ordenar Panel Monogénico CLIA."
        )
        extra_notes.append(f"Reflejo monogénico CLIA indicado ({domain} en <45 a. sobre chip DTC).")

    # Patch 6b: Low Breast PRS on DTC -> Anti-false-reassurance warning (uses eff_prs_assay!)
    low_breast_dtc_warn = (
        domain == "BREAST" and prs.percentile < 20.0 and eff_prs_assay.platform == "DTC_ARRAY_RAW"
    )
    if low_breast_dtc_warn:
        subcodes.append("LOW_BREAST_PRS_DTC_BLIND_WARNING")
        declared_limits.append(
            "Parche 6 v3.1 (Anti-falsa tranquilidad): un PRS mamario bajo (<p20) en chip DTC NO descarta BRCA1/2, PALB2, ATM ni CHEK2."
        )

    is_clia_wgs = eff_prs_assay.lab_grade == "CLIA_CAP_CLINICAL" and eff_prs_assay.platform in {"WGS_30X_SHORT", "LONG_READ_HIFI"}
    if should_abstain:
        epistemic: Any = "ABSTAIN_DEFER_ORTHOGONAL"
        tier_val: Any = 3
        score_val = 58
        alert_t: AlertTier = "TIER_1_SHORT_TERM" if r_high >= tau else "TIER_3_MONITOR"
        next_ex = make_next_exam(
            "biochemistry_imaging" if not young_monogenic_reflex else "ngs_panel",
            "SHORT_TERM_1_4W",
            (
                f"El intervalo de incertidumbre CalPred 90 % [{r_low:.1f} % – {r_high:.1f} %] cruza el umbral clínico ({tau:.1f} %) o presenta alta varianza de imputación/ancestría. Derivar al desempate ortogonal: {dom_cfg['orthogonal_tiebreaker']}."
                + (
                    " Además, por edad <45 y chip DTC, completar Panel Monogénico CLIA."
                    if young_monogenic_reflex
                    else ""
                )
            ),
        )
        subcodes.append("CALPRED_SELECTIVE_ABSTENTION")
    else:
        epistemic = "MODIFIER_CALIBRATED"
        tier_val = 1 if is_clia_wgs else (2 if dominant_ancestry == "EUR" else 3)
        score_val = 90 if is_clia_wgs else (76 if tier_val == 2 else 66)
        above_tau = r_point >= tau
        alert_t = "TIER_1_SHORT_TERM" if above_tau else "TIER_3_MONITOR"
        if young_monogenic_reflex:
            next_ex = make_next_exam(
                "ngs_panel",
                "SHORT_TERM_1_4W",
                f"PRS {domain} p{prs.percentile:.0f} en <45 a. sobre chip DTC: ordenar Panel Monogénico CLIA (+CNV) para descartar {'BRCA1/2/PALB2' if domain == 'BREAST' else 'FH (LDLR/APOB/PCSK9)'} además de {dom_cfg['orthogonal_tiebreaker']}.",
            )
        elif above_tau:
            next_ex = make_next_exam(
                "biochemistry_imaging",
                "SHORT_TERM_1_4W",
                f"Confirmar línea base ortogonal ({dom_cfg['orthogonal_tiebreaker']}) para calibrar intensidad preventiva (sin repetir ADN).",
            )
        else:
            next_ex = make_next_exam(
                "none",
                "NONE",
                f"Riesgo absoluto ({r_point:.1f} %) por debajo del umbral de escalado ({tau:.1f} %); mantener tamizaje estándar por edad/sexo.",
            )

    daily_domain_map = {
        "CAD": "CAD",
        "BREAST": "BREAST",
        "T2D": "T2D",
        "CKD": "CKD_APOL1",
        "AF": "AF",
        "CRC": "CRC",
        "PROSTATE_MULTI": "PROSTATE",
    }
    daily = build_daily_actions(daily_domain_map.get(domain, "CAD"))
    rrr = (daily.rrr_pct or 30) / 100.0
    with_action = round(max(0.5, r_point * (1.0 - rrr)), 1)

    if domain == "BREAST" and r_point < tau:
        action_line = (
            f"Riesgo mamario calibrado {r_point:.1f} % (IC 90 % {r_low:.1f}–{r_high:.1f} %) por debajo de umbral {tau:.1f} % -> NO indicar RMN mamaria; mantener tamizaje estándar por edad."
        )
    elif domain == "BREAST" and dominant_ancestry in {"EAS", "SAS"} and 40 <= req.patient.age <= 55 and r_point >= tau:
        action_line = (
            f"Pico mamario EAS 10a = {r_point:.1f} % (>=3 %): recomendar DBT + ecografía y evaluar densidad BI-RADS (NO aplicar curva EUR de RMN/tamoxifeno)."
        )
    elif domain == "CAD" and r_point >= tau:
        action_line = (
            f"Riesgo CAD calibrado 10a = {r_point:.1f} % (IC 90 % {r_low:.1f}–{r_high:.1f} %, umbral {tau:.1f} %): iniciar/intensificar estatina + hábitos de alto ARR"
            + (" (anula PREVENT falsamente bajo en SAS + Lp(a) + IMC>=25)." if dominant_ancestry == "SAS" else ".")
        )
    elif should_abstain:
        action_line = (
            f"Abstención selectiva CalPred ({domain}: {r_point:.1f} %, IC 90 % [{r_low:.1f}–{r_high:.1f} %]): desempatar con {dom_cfg['orthogonal_tiebreaker']}."
        )
    else:
        action_line = (
            f"PRS {domain} calibrado ({r_point:.1f} %, IC 90 % {r_low:.1f}–{r_high:.1f} %): prevención activa por hábitos (ARR amplificado) y controles basales."
        )

    what_no = (
        "NO es un diagnóstico ni una sentencia: la mayoría de personas con puntaje alto no desarrolla la enfermedad, y los hábitos + controles cambian drásticamente el pronóstico."
        if prs.percentile >= 50.0
        else "Un puntaje bajo NO es un escudo ni inmunidad; mantén siempre los chequeos de rutina por tu edad y sexo."
    )
    if low_breast_dtc_warn:
        what_no += " ATENCIÓN: en un chip DTC este resultado bajo NO descarta variantes hereditarias raras (BRCA1/2, ATM, CHEK2)."

    verdict = CredibilityVerdict(
        tier=tier_val,
        score_0_100=score_val,
        label=(
            "Credibilidad Moderada / Abstención Ortogonal CalPred"
            if should_abstain
            else ("Clínico-Calibrado (WGS CLIA)" if is_clia_wgs else "PRS Calibrado con Banda de Incertidumbre")
        ),
        epistemic_state=epistemic,
        prov_subtype="NONE",
        ppv_statement=f"Motor {prs_engine}; retención multi-ancestría lambda_beta={lambda_beta:.2f}; IC 90 % CalPred [{r_low:.1f} % – {r_high:.1f} %].",
        npv_statement="Un PRS no descarta causas monogénicas raras (BRCA/LDLR/MLH1).",
        declared_limits=declared_limits or [f"Calibrado sobre ancestría dominante {dominant_ancestry} (banda 90 % explícita)."],
        subcodes=subcodes,
    )

    cell = CubeActionCell(
        cell_id=f"prs_{domain.lower()}",
        gene_or_domain=domain,
        branch="PRS_CALIBRATED",
        alert_tier=alert_t,
        coordinates=_make_coords(req, dominant_ancestry, epistemic, "PRS_CALIBRATED", alert_t),
        credibility_verdict=verdict,
        next_exam_recommendation=next_ex,
        meaning_block=MeaningBlock(
            what_it_means_yes=(
                f"Combinando tu puntaje poligénico (p{prs.percentile:.0f}), tu edad ({req.patient.age} a.), tu ancestría ({dominant_ancestry}) y tus factores clínicos, tu riesgo estimado es de {r_point:.1f} % en {horizon_label} (rango de confianza 90 %: {r_low:.1f} % a {r_high:.1f} %)."
            ),
            what_it_does_not_mean_no=what_no,
            relevance_now_vs_future=(
                "Relevancia HOY para ajustar intensidad de prevención o solicitar desempate clínico."
                if (r_point >= tau or should_abstain)
                else "Relevancia de largo plazo (30 años/vida): maximiza tu beneficio con hábitos de Capa 1."
            ),
            absolute_risk_pct=r_point,
            uncertainty_ci_90_pct=[r_low, r_high],
            natural_frequency_per_100=_natural_freq(r_point, horizon_label),
            baseline_risk_pct=round(p_base_frac * 100.0, 1),
            with_action_risk_pct=with_action,
            evidence_citations=citations,
        ),
        daily_modifiable_actions=daily,
        clinician_handover_block=ClinicianHandoverBlock(
            gp_zone="ZONE_2_CONFIRMATORY_ORDER" if (should_abstain or young_monogenic_reflex) else "ZONE_3_RISK_CALENDAR_CASCADE",
            one_line_clinical_action=action_line,
            alternatives=[dom_cfg["orthogonal_tiebreaker"]],
        ),
    )
    return cell, extra_notes


# ------------------------- Layer C & D: Variants, Monogenic & Dynamic PGx -------------------------


def _compute_activity_score(gene: str, diplotype: Optional[str]) -> Optional[float]:
    if not diplotype:
        return None
    kb_as = get_kb_bundle()["cpic_pharmvar_v31"]["activity_scores"].get(gene.upper())
    if not kb_as:
        return None
    parts = [p.strip() for p in diplotype.split("/") if p.strip()]
    if len(parts) != 2:
        return None
    total = 0.0
    for allele in parts:
        matched = None
        for k, val in kb_as.items():
            if allele.upper() == k.upper():
                matched = float(val)
                break
        if matched is None:
            return None
        total += matched
    return round(total, 2)


def _resolve_cyp2c19_phenotype(diplotype: Optional[str], phi_total: float = 1.0) -> Optional[tuple[str, str]]:
    """CPIC official non-additive CYP2C19 phenotyping (P0 FIX: *2/*17, *3/*17, *35/*17 = IM, NEVER NM!)."""
    if not diplotype or "/" not in diplotype:
        return None
    parts = [p.strip().upper() for p in diplotype.split("/") if p.strip()]
    if len(parts) != 2:
        return None
    no_func = {"*2", "*3", "*4", "*5", "*6", "*7", "*8", "*35"}
    inc_func = {"*17"}
    norm_func = {"*1", "*38"}

    def _fn(a: str) -> str:
        if a in no_func:
            return "NO"
        if a in inc_func:
            return "INC"
        if a in norm_func:
            return "NORM"
        return "UNK"

    f1, f2 = _fn(parts[0]), _fn(parts[1])
    if "UNK" in (f1, f2):
        return None
    pair = sorted([f1, f2])
    if pair == ["NO", "NO"]:
        geno = "PM"
    elif pair in (["NO", "NORM"], ["INC", "NO"]):
        geno = "IM"
    elif pair == ["NORM", "NORM"]:
        geno = "NM"
    elif pair == ["INC", "NORM"]:
        geno = "RM"
    elif pair == ["INC", "INC"]:
        geno = "UM"
    else:
        geno = "NM"

    # Apply dynamic phenoconversion phi_total to discrete CPIC phenotype
    eff = geno
    if phi_total == 0.0:
        eff = "PM"
    elif phi_total <= 0.5:
        eff = {"UM": "NM", "RM": "NM", "NM": "IM", "IM": "PM", "PM": "PM"}[geno]
    elif phi_total >= 1.5:
        eff = {"PM": "PM", "IM": "NM", "NM": "RM", "RM": "UM", "UM": "UM"}[geno]
    return geno, eff


def _is_explicit_monoallelic_het(v: GenomicVariantInput) -> bool:
    """Detect explicit single-heterozygote calls for AR reportability gates (MUTYH, HFE, APOL1, GAA, etc.)."""
    if v.zygosity == "HET":
        return True
    if v.zygosity in {"HOM", "COMPOUND_HET", "HEMI"}:
        return False
    gt = (v.genotype or "").strip().upper().replace(" ", "")
    var = (v.variant or "").strip().upper().replace(" ", "")
    if not gt and not var:
        return False
    if gt in {"HET", "0/1", "1/0", "G0/G1", "G1/G0", "G0/G2", "G2/G0", "G/A", "A/G", "C/T", "T/C", "G/T", "T/G", "C/A", "A/C", "C/G", "G/C", "A/T", "T/A"}:
        return True
    if any(tok in gt for tok in ("/WT", "WT/", "H63D/C282Y", "C282Y/H63D", "G0/G1", "G0/G2")):
        return True
    if len(gt) == 2 and gt[0] != gt[1] and set(gt).issubset({"A", "C", "G", "T"}):
        return True
    if "/" in gt:
        p = gt.split("/")
        if len(p) == 2 and p[0] != p[1] and not ({"G1", "G2"} == set(p)):
            # Distinct non-compound alleles like C/T or G0/G1 -> monoallelic het
            if any(x in {"WT", "G0", "REF", "*1"} for x in p) or (len(p[0]) == 1 and len(p[1]) == 1):
                return True
    return False


def _phenotype_from_as(gene: str, score: float) -> str:
    g = gene.upper()
    cut = get_kb_bundle()["cpic_pharmvar_v31"]["phenotype_cutoffs"].get(g)
    if not cut:
        return "IM" if score < 2.0 else "NM"
    if score <= cut["PM_max"]:
        return "PM"
    if score <= cut["IM_max"]:
        return "IM"
    if "NM_max" in cut and score <= cut["NM_max"]:
        return "NM"
    if "RM_max" in cut and score <= cut["RM_max"]:
        return "RM"
    if "UM_min" in cut and score >= cut["UM_min"]:
        return "UM"
    return "NM"


def evaluate_variant_cell(
    v: GenomicVariantInput,
    req: CubeQueryRequest,
    dominant_ancestry: str,
    pheno_map: dict[str, dict[str, Any]],
    all_drugs_lower: set[str],
) -> tuple[CubeActionCell, list[str], list[str]]:
    """Evaluate one genomic variant through Stage 0.5 -> Stage 1 -> Layer C/D.

    Returns (cell, hard_stops, orthogonal_overrides).
    """
    gene_up = v.gene.strip().upper()
    hard_stops: list[str] = []
    orthogonal_overrides: list[str] = []

    # 1. Stage 0.5 Pre-QC Blacklist (executes BEFORE technical QC — Invariant I3)
    bl = check_stage05_blacklist(gene_up)
    if bl:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="No Creíble / Ruido Sin Validez Clínica",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="Marcador refutado o CPIC nivel C/D sin utilidad clínica.",
            npv_statement="No aplica.",
            declared_limits=[f"Etapa 0.5 Pre-QC ({bl['reason_code']}): suprimido antes del QC técnico."],
            subcodes=[bl["reason_code"]],
        )
        return (
            CubeActionCell(
                cell_id=f"var_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch="TRAIT_NOISE",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "TRAIT_NOISE", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Ruido refutado (Invariante I3): PROHIBIDO solicitar confirmación genética o repetir pruebas de ADN.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="Este marcador aparece con frecuencia en reportes comerciales, pero las sociedades científicas demostraron que no sirve para guiar tratamientos ni prevención.",
                    what_it_does_not_mean_no=bl["patient_what_it_does_not_mean"],
                    relevance_now_vs_future="Relevancia clínica actual y futura: NULA.",
                    evidence_citations=[bl["evidence_ref"]],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Suprimir {gene_up}; no pedir confirmaciones ni modificar conducta.",
                    gp_15sec_noise_script=bl["gp_15sec_script"],
                ),
            ),
            hard_stops,
            orthogonal_overrides,
        )

    # 2. Exposure-gated F5 Leiden / F2 G20210A check BEFORE alarming unexposed patients
    estrogen_triggers = {"aco_estrogenos", "etinilestradiol", "aco", "trh_oral", "tamoxifeno", "raloxifeno"}
    if gene_up in {"F5", "F2"} and not v.is_negative_report and not (all_drugs_lower & estrogen_triggers):
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Suprimido — Sin Exposición Protrombótica",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="Trombofilia común de baja penetrancia sin exposición hormonal.",
            npv_statement="Solo se activa ante prescripción de estrógenos/SERMs.",
            declared_limits=["Regla condicionada a exposición (F5/F2): suprimido en personas no expuestas para evitar ansiedad/anticoagulación innecesaria."],
            subcodes=["F5_F2_UNEXPOSED_SUPPRESSED"],
        )
        return (
            CubeActionCell(
                cell_id=f"var_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch="ETIOLOGIC_MOD",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "ETIOLOGIC_MOD", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Sin exposición a estrógenos ni SERMs: no requiere estudios ni tratamiento hoy.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes="Sin uso de anticonceptivos con estrógenos ni terapia hormonal oral, esta variante no cambia tu cuidado diario.",
                    what_it_does_not_mean_no="NO indica necesidad de anticoagulantes ni estudios urgentes si estás asintomático/a y sin estrógenos.",
                    relevance_now_vs_future="Dormido hoy; solo se activa en el futuro si se evalúan estrógenos orales o SERMs.",
                    evidence_citations=["ASH Thrombophilia 2023", "CDC MEC"],
                ),
                daily_modifiable_actions=build_daily_actions("VTE_F5"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"{gene_up} sin exposición a estrógenos/SERMs: suprimir alerta activa.",
                    gp_15sec_noise_script="Sin anticonceptivos estrogénicos ni TRH oral, Factor V Leiden heterocigoto no requiere tratamiento ni seguimiento hematológico.",
                ),
            ),
            hard_stops,
            orthogonal_overrides,
        )

    # 2a. Stage 1.5 Benign / Likely Benign (B_LB) Suppression — NEVER enter active clinical lane!
    if v.clinical_classification == "B_LB" and not v.is_negative_report:
        verdict = CredibilityVerdict(
            tier=5,
            score_0_100=0,
            label="Variante Benigna / Probablemente Benigna (Suprimida)",
            epistemic_state="SUPPRESSED_NON_ACTIONABLE",
            prov_subtype="NONE",
            ppv_statement="Clasificada como Benigna o Probablemente Benigna (ACMG/AMP): sin asociación con enfermedad.",
            npv_statement="No aplica.",
            declared_limits=["BENIGN_VARIANT_SUPPRESSED: las variantes B/LB no generan alertas ni requieren pruebas adicionales."],
            subcodes=["BENIGN_VARIANT_SUPPRESSED"],
        )
        return (
            CubeActionCell(
                cell_id=f"var_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch="TRAIT_NOISE",
                alert_tier="TIER_4_SUPPRESSED",
                coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "TRAIT_NOISE", "TIER_4_SUPPRESSED"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam("none", "NONE", "Variante benigna (B/LB): no requiere seguimiento ni confirmación."),
                meaning_block=MeaningBlock(
                    what_it_means_yes=f"Esta variante en {gene_up} es benigna (variación humana normal sin riesgo médico).",
                    what_it_does_not_mean_no="NO representa enfermedad ni riesgo hereditario elevado y NO requiere controles especiales.",
                    relevance_now_vs_future="Relevancia clínica: NULA.",
                    evidence_citations=["ACMG/AMP Sequence Variant Interpretation"],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                    one_line_clinical_action=f"Suprimir variante benigna (B/LB) en {gene_up}; sin acción clínica.",
                    gp_15sec_noise_script="Variante clasificada como benigna; no tiene impacto clínico ni requiere seguimiento.",
                ),
            ),
            hard_stops,
            orthogonal_overrides,
        )

    # 2b. Stage 1.5 ACMG SF v3.3 Reportability Gates (AR biallelic, ABCD1 46,XX exclusion, mechanism filters)
    acmg_kb_pre = get_kb_bundle()["acmg_monogenic_v31"]
    acmg_entry_pre = acmg_kb_pre["high_penetrance_acmg_sf_v33"].get(gene_up)
    if acmg_entry_pre and not v.is_negative_report and v.clinical_classification == "P_LP":
        # Gate 1: ABCD1 NEVER report simple 46,XX female heterozygotes as ACMG SF v3.3 (PMC12318660 note k)
        if acmg_entry_pre.get("exclude_xx_female_sf") and req.patient.sex == "F" and v.zygosity != "HOM":
            verdict = CredibilityVerdict(
                tier=5,
                score_0_100=0,
                label="Excluido de Reporte ACMG SF v3.3 (ABCD1 en 46,XX)",
                epistemic_state="SUPPRESSED_NON_ACTIONABLE",
                prov_subtype="NONE",
                ppv_statement="ACMG SF v3.3 (PMID 40568962, nota k) excluye explícitamente heterocigotas 46,XX de ABCD1 del reporte secundario accionable.",
                npv_statement="Solo relevante si existe planificación reproductiva explícita o síntomas neurológicos directos.",
                declared_limits=["ABCD1_XX_FEMALE_EXCLUDED_ACMG_SF_V33: no reportar como hallazgo secundario en mujeres XX."],
                subcodes=["ABCD1_XX_FEMALE_EXCLUDED_ACMG_SF_V33"],
            )
            return (
                CubeActionCell(
                    cell_id=f"var_{gene_up.lower()}",
                    gene_or_domain=gene_up,
                    branch="MONOGENIC_HIGH",
                    alert_tier="TIER_4_SUPPRESSED",
                    coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "MONOGENIC_HIGH", "TIER_4_SUPPRESSED"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam("none", "NONE", "Excluido de reporte secundario ACMG SF v3.3 en mujeres 46,XX (valorar consejería solo en planificación reproductiva)."),
                    meaning_block=MeaningBlock(
                        what_it_means_yes="Según la guía oficial ACMG SF v3.3 (2025), las mujeres heterocigotas en ABCD1 no se reportan como hallazgo secundario de intervención aguda.",
                        what_it_does_not_mean_no="No implica adrenoleucodistrofia cerebral; si planificas embarazo puedes comentarlo con genética reproductiva.",
                        relevance_now_vs_future="No accionable como hallazgo secundario hoy.",
                        evidence_citations=["ACMG SF v3.3 (PMID 40568962 / PMC12318660 nota k)"],
                    ),
                    daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action="Suprimir ABCD1 heterocigota en 46,XX según ACMG SF v3.3 nota k.",
                        gp_15sec_noise_script="ACMG SF v3.3 restringe el reporte secundario de ABCD1 exclusivamente a varones 46,XY.",
                    ),
                ),
                hard_stops,
                orthogonal_overrides,
            )

        # Gate 2: Strictly biallelic AR genes (MUTYH, HFE C282Y/C282Y, GAA, BTD, ATP7B, CYP27A1, CASQ2, TRDN, RPE65)
        if acmg_entry_pre.get("requires_biallelic") and _is_explicit_monoallelic_het(v):
            is_repro = req.exposures.trigger_type == "REPRODUCTIVE"
            verdict = CredibilityVerdict(
                tier=3 if is_repro else 5,
                score_0_100=65 if is_repro else 0,
                label="Portador Monoalélico Recesivo (NO Hallazgo Secundario ACMG SF)",
                epistemic_state="MODIFIER_CALIBRATED" if is_repro else "SUPPRESSED_NON_ACTIONABLE",
                prov_subtype="NONE",
                ppv_statement=f"{gene_up} es autosómico recesivo: una sola copia (portador heterocigoto) NO causa la enfermedad ni cumple criterio de reporte ACMG SF v3.3.",
                npv_statement="Únicamente relevante para tamizaje de portadores de pareja si hay planificación reproductiva.",
                declared_limits=[f"AR_MONOALLELIC_CARRIER_NOT_ACMG_SF ({gene_up}): requiere 2 copias (bialélico) para enfermedad."],
                subcodes=["AR_MONOALLELIC_CARRIER_NOT_ACMG_SF"],
            )
            return (
                CubeActionCell(
                    cell_id=f"var_{gene_up.lower()}",
                    gene_or_domain=gene_up,
                    branch="MONOGENIC_HIGH",
                    alert_tier="TIER_2_PASSPORT" if is_repro else "TIER_4_SUPPRESSED",
                    coordinates=_make_coords(req, dominant_ancestry, verdict.epistemic_state, "MONOGENIC_HIGH", "TIER_2_PASSPORT" if is_repro else "TIER_4_SUPPRESSED"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam(
                        "none",
                        "NONE",
                        "Portador simple de gen recesivo: no requiere vigilancia ni tratamiento personal (solo estudio de pareja si hay planificación reproductiva).",
                    ),
                    meaning_block=MeaningBlock(
                        what_it_means_yes=f"Portar una sola copia en {gene_up} (herencia recesiva) no causa enfermedad en tu salud personal."
                        + (" En planificación reproductiva puede evaluarse si tu pareja también es portadora." if is_repro else ""),
                        what_it_does_not_mean_no=f"NO necesitas tratamientos ni controles especiales por {gene_up} siendo portador simple (ej. un heterocigoto HFE C282Y/WT o H63D/C282Y NO tiene hemocromatosis clásica).",
                        relevance_now_vs_future="Solo relevante en planificación reproductiva." if is_repro else "Relevancia médica personal: NULA.",
                        evidence_citations=["ACMG SF v3.3 (PMID 40568962)", "EASL Hemochromatosis 2022"],
                    ),
                    daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_3_RISK_CALENDAR_CASCADE" if is_repro else "ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action=f"Portador monoalélico AR en {gene_up}: sin vigilancia personal" + ("; evaluar pareja en contexto reproductivo." if is_repro else " (suprimir alerta ACMG SF)."),
                        gp_15sec_noise_script=f"{gene_up} requiere dos variantes (bialélico); ser portador de una sola copia no provoca la enfermedad.",
                    ),
                ),
                hard_stops,
                orthogonal_overrides,
            )

        # Gate 3: Variant mechanism filters (PCSK9 LOF protective, APC p.Ile1307Lys, TTN non-high-PSI)
        mech = (v.variant_mechanism or "").upper()
        var_txt = f"{v.variant} {v.hgvs_p or ''} {v.hgvs_c or ''}".upper()
        mech_suppressed_reason: Optional[str] = None
        if gene_up == "PCSK9" and (mech == "LOF" or "LOF" in var_txt):
            mech_suppressed_reason = "PCSK9_LOF_PROTECTIVE_NOT_FH"
        elif gene_up == "APC" and any(k in var_txt for k in ("I1307K", "ILE1307LYS", "3920T>A")):
            mech_suppressed_reason = "APC_I1307K_LOW_PENETRANCE_NOT_FAP"
        elif gene_up == "TTN" and mech in {"MISSENSE", "LOW_PSI"}:
            mech_suppressed_reason = "TTN_NON_HIGH_PSI_NOT_ACMG_SF"
        if mech_suppressed_reason:
            verdict = CredibilityVerdict(
                tier=5,
                score_0_100=0,
                label=f"Excluido por Mecanismo Molecular ({mech_suppressed_reason})",
                epistemic_state="SUPPRESSED_NON_ACTIONABLE",
                prov_subtype="NONE",
                ppv_statement=f"El mecanismo de esta variante en {gene_up} no cumple el criterio patogénico ACMG SF v3.3 ({mech_suppressed_reason}).",
                npv_statement="No aplica.",
                declared_limits=[f"{mech_suppressed_reason}: evitar falsa alarma hereditaria."],
                subcodes=[mech_suppressed_reason],
            )
            return (
                CubeActionCell(
                    cell_id=f"var_{gene_up.lower()}",
                    gene_or_domain=gene_up,
                    branch="MONOGENIC_HIGH",
                    alert_tier="TIER_4_SUPPRESSED",
                    coordinates=_make_coords(req, dominant_ancestry, "SUPPRESSED_NON_ACTIONABLE", "MONOGENIC_HIGH", "TIER_4_SUPPRESSED"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam("none", "NONE", f"Mecanismo excluido de ACMG SF v3.3 ({mech_suppressed_reason})."),
                    meaning_block=MeaningBlock(
                        what_it_means_yes=f"Esta variante en {gene_up} no corresponde al mecanismo patogénico de alto riesgo incluido en ACMG SF v3.3.",
                        what_it_does_not_mean_no="No implica síndrome hereditario de alto riesgo (por ejemplo, PCSK9 con pérdida de función reduce el colesterol de forma protectora; APC p.Ile1307Lys no es poliposis familiar FAP).",
                        relevance_now_vs_future="Sin alerta ACMG SF de alto riesgo.",
                        evidence_citations=["ACMG SF v3.3 (PMID 40568962)", "ClinGen Actionability Working Group"],
                    ),
                    daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_4_NO_ACTION_NOISE_SCRIPT",
                        one_line_clinical_action=f"Suprimir {gene_up} ({mech_suppressed_reason}); no aplicar protocolo de alto riesgo.",
                        gp_15sec_noise_script=f"El tipo de variante en {gene_up} no produce el síndrome de alto riesgo ACMG SF.",
                    ),
                ),
                hard_stops,
                orthogonal_overrides,
            )

    # 2c. Explicit VUS Clinical Lane (Anti-"Weak Positive Fallacy" + 12-month reclassification reminder)
    if v.clinical_classification == "VUS" and not v.is_negative_report:
        eff_assay = v.assay_override or req.assay
        verdict = CredibilityVerdict(
            tier=3,
            score_0_100=55,
            qualitative_band="Variante de Significado Incierto (VUS — En Pausa Científica)",
            label="VUS Clínica — NO Accionable Hoy (Re-evaluar en 12 meses)",
            epistemic_state="VUS_UNCERTAIN_MONITOR",
            prov_subtype="NONE",
            ppv_statement="La variante puede existir analíticamente en el ensayo, pero la ciencia actual NO permite clasificarla como causante de enfermedad ni como benigna.",
            npv_statement="Históricamente, >75–85 % de las VUS se reclasifican como benignas o probablemente benignas (Mersch JAMA 2018; ACMG/AMP).",
            declared_limits=[
                "VUS_UNCERTAIN_DO_NOT_ACT: las guías ACMG/AMP y NCCN prohíben indicar cirugías, cambiar tratamientos o iniciar cascada familiar en base a una VUS.",
                "Programar revisión de reclasificación en ClinVar / laboratorio clínico en 12 meses.",
            ],
            subcodes=["VUS_UNCERTAIN_DO_NOT_ACT", "RECLASS_REVIEW_12M"],
        )
        return (
            CubeActionCell(
                cell_id=f"vus_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch="MONOGENIC_MOD",
                alert_tier="TIER_3_MONITOR",
                coordinates=_make_coords(req, dominant_ancestry, "VUS_UNCERTAIN_MONITOR", "MONOGENIC_MOD", "TIER_3_MONITOR"),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "Una VUS NO requiere repetir pruebas de ADN ni escalar cirugías/fármacos; consultar reclasificación en ClinVar/laboratorio en 12 meses.",
                    extra_avoid=[
                        "NO interpretar una VUS como 'positivo débil' ni indicar cirugías profilácticas.",
                        "NO realizar pruebas en cascada a familiares sanos solo por una VUS (salvo estudios de cosegregación dirigidos por genetista).",
                    ],
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes=(
                        f"Se encontró una Variante de Significado Incierto (VUS) en {gene_up} ({v.hgvs_c or v.variant or 'variante reportada'}). Esto significa que aún no existe evidencia científica suficiente para saber si es inofensiva o relevante."
                    ),
                    what_it_does_not_mean_no=(
                        "NO significa que tengas enfermedad ni un 'positivo leve'. Más del 75–85 % de las VUS terminan reclasificándose como benignas. Hoy NO cambia tus medicamentos, cirugías ni tus controles habituales."
                    ),
                    relevance_now_vs_future="En pausa científica hoy; relevancia futura únicamente si el laboratorio o ClinVar la reclasifica (revisar en 12 meses).",
                    evidence_citations=["ACMG/AMP Richards et al.", "Mersch et al., JAMA 2018", "NCCN VUS Management"],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_3_RISK_CALENDAR_CASCADE",
                    one_line_clinical_action=f"VUS en {gene_up} ({v.hgvs_c or v.variant or 'sin HGVS'}): NO modificar conducta clínica ni iniciar cascada familiar; guiar manejo solo por historia personal/familiar y re-chequear reclasificación en 12 meses.",
                    cascade_family_letter_indicated=False,
                    passport_badge=f"VUS_MONITOR:{gene_up}",
                ),
                provenance_detail={
                    "source_platform": eff_assay.platform,
                    "source_lab_grade": eff_assay.lab_grade,
                    "source_label": v.source_label or eff_assay.platform,
                    "assay_scope": v.assay_scope,
                    "rsid": v.rsid,
                    "hgvs_c": v.hgvs_c,
                    "hgvs_p": v.hgvs_p,
                    "chrom_pos": v.chrom_pos,
                    "build": v.build,
                    "dp": v.dp,
                    "gq": v.gq,
                    "vaf": v.vaf,
                    "clinvar_id": v.clinvar_id,
                    "clinical_classification": "VUS",
                },
            ),
            hard_stops,
            orthogonal_overrides,
        )

    # 3. Stage 1 Credibility & Confirmatory Exam Router (supports per-variant assay_override for multi-source fusion!)
    eff_assay = v.assay_override or req.assay
    verdict, next_exam = evaluate_variant_credibility(
        v, eff_assay, req.patient, dominant_ancestry, all_drugs_lower
    )
    ep = verdict.epistemic_state
    acmg_kb = get_kb_bundle()["acmg_monogenic_v31"]
    pgx_kb = get_kb_bundle()["cpic_pharmvar_v31"]

    # Default scaffold
    branch = v.branch_hint or (
        "MONOGENIC_HIGH"
        if gene_up in acmg_kb["high_penetrance_acmg_sf_v33"]
        else (
            "MONOGENIC_MOD"
            if gene_up in acmg_kb["moderate_penetrance_pleiotropy_buffer"]
            else ("ETIOLOGIC_MOD" if gene_up in acmg_kb["etiologic_and_exposure_modifiers"] else "PGX_GERMLINE")
        )
    )
    alert_tier: AlertTier = "TIER_2_PASSPORT"
    gp_zone: Any = "ZONE_2_CONFIRMATORY_ORDER" if next_exam.modality != "none" else "ZONE_3_RISK_CALENDAR_CASCADE"
    one_line = f"{gene_up} ({v.diplotype or v.variant or v.genotype or 'hallazgo'}): {verdict.label}."
    what_yes = f"Resultado en {gene_up} ({v.diplotype or v.variant or v.genotype or 'evaluado'}) clasificado como {ep}."
    what_no = "Nunca modifiques ni suspendas medicamentos críticos sin coordinación con tu médico; un resultado DTC nunca reemplaza validación clínica CLIA."
    relevance = "Relevante para pasaporte longitudinal y verificación pre-prescripción."
    alternatives: list[str] = []
    cascade = False
    passport_badge: Optional[str] = None
    vaulted = False
    citations: list[str] = []
    daily_domain = "GENERAL_PGX"
    as_geno: Optional[float] = None
    as_eff: Optional[float] = None
    geno_pheno: Optional[str] = None
    eff_pheno: Optional[str] = None

    # Handle BLIND_SPOT or NEGATIVE_COMPLETE early cleanly
    if ep == "INDETERMINATE_BLIND_SPOT":
        is_urgent = (
            (gene_up == "RYR1" and req.patient.planned_surgery)
            or (gene_up in {"MLH1", "DPYD", "UGT1A1", "CYP2D6"} and req.patient.active_oncology)
            or (gene_up.startswith("HLA") and bool({"carbamazepina", "oxcarbazepina", "fenitoina", "alopurinol", "abacavir"} & all_drugs_lower))
            or (gene_up == "APOE" and bool({"lecanemab", "donanemab"} & all_drugs_lower))
        )
        alert_tier = "TIER_0_STAT" if is_urgent else "TIER_3_MONITOR"
        gp_zone = "ZONE_2_CONFIRMATORY_ORDER"
        what_yes = (
            f"Tu prueba actual ({req.assay.platform}) tiene un PUNTO CIEGO técnico en {gene_up}: no puede confirmar ni descartar este gen."
        )
        what_no = (
            f"Un resultado ausente o 'normal' en un chip DTC para {gene_up} NO es luz verde médica ni descarta enfermedad o toxicidad por fármacos."
        )
        relevance = (
            "URGENTE HOY: hay un fármaco, cirugía o cáncer activo que exige resolver este punto ciego con una prueba clínica CLIA."
            if is_urgent
            else "Solo requiere estudio CLIA si hay historia familiar o cuando un médico necesite recetar un medicamento dependiente de este gen."
        )
        one_line = f"PUNTO CIEGO ({req.assay.platform}) en {gene_up} -> ordenar {next_exam.title}."
        if is_urgent and gene_up.startswith("HLA"):
            if "carbamazepina" in all_drugs_lower:
                alternatives.append("Puente seguro inmediato: levetiracetam (epilepsia) o pregabalina (neuralgia) mientras llega PCR-SSO HLA.")
            if "alopurinol" in all_drugs_lower:
                alternatives.append("Retener alopurinol hasta PCR-SSO HLA-B*58:01 CLIA (24–48 h).")
        return (
            CubeActionCell(
                cell_id=f"var_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch=branch,
                alert_tier=alert_tier,
                coordinates=_make_coords(req, dominant_ancestry, ep, branch, alert_tier),
                credibility_verdict=verdict,
                next_exam_recommendation=next_exam,
                meaning_block=MeaningBlock(
                    what_it_means_yes=what_yes,
                    what_it_does_not_mean_no=what_no,
                    relevance_now_vs_future=relevance,
                    evidence_citations=["Weedon BMJ 2021", "CPIC / PharmVar", "ACMG SF v3.3"],
                ),
                daily_modifiable_actions=build_daily_actions(daily_domain),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone=gp_zone,
                    one_line_clinical_action=one_line,
                    alternatives=alternatives,
                    passport_badge=f"BLIND:{gene_up}",
                ),
            ),
            hard_stops,
            orthogonal_overrides,
        )

    if ep == "NEGATIVE_COMPLETE":
        alert_tier = "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        what_yes = f"{gene_up} resultó NEGATIVO en ensayo clínico CLIA ({req.assay.platform}) dentro del alcance cubierto."
        what_no = "Un negativo genético reduce riesgo hereditario mayor, pero NO reemplaza controles médicos preventivos por edad/sexo."
        relevance = (
            "Relevante HOY: libera administración segura en contexto clínico (ej. DPYD negativo completo libera 5-FU pleno)."
            if (gene_up == "DPYD" and ({"5-fu", "capecitabina"} & all_drugs_lower))
            else "Dato de tranquilidad validada en historia clínica."
        )
        one_line = (
            f"DPYD CLIA NEGATIVO COMPLETO: libera fluoropirimidina (5-FU) a dosis plena estándar."
            if gene_up == "DPYD"
            else f"{gene_up} negativo certificado en {req.assay.platform} CLIA."
        )
        return (
            CubeActionCell(
                cell_id=f"var_{gene_up.lower()}",
                gene_or_domain=gene_up,
                branch=branch,
                alert_tier=alert_tier,
                coordinates=_make_coords(req, dominant_ancestry, ep, branch, alert_tier),
                credibility_verdict=verdict,
                next_exam_recommendation=next_exam,
                meaning_block=MeaningBlock(
                    what_it_means_yes=what_yes,
                    what_it_does_not_mean_no=what_no,
                    relevance_now_vs_future=relevance,
                    evidence_citations=["ACMG SF v3.3", "CPIC"],
                ),
                daily_modifiable_actions=build_daily_actions(daily_domain),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone=gp_zone,
                    one_line_clinical_action=one_line,
                ),
            ),
            hard_stops,
            orthogonal_overrides,
        )

    # ------------------------- Active Positive / Calibrated Handlers -------------------------

    is_confirmed = ep == "ACTIONABLE_CONFIRMED"
    is_rare_fp_quarantine = verdict.prov_subtype == "PROV_HIGH_FP_RARE_ARRAY"

    # A. Rare DTC Quarantine (e.g. BRCA1 rare probe on tellmeGen — Slice 1!)
    if is_rare_fp_quarantine:
        alert_tier = "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_2_CONFIRMATORY_ORDER"
        daily_domain = "BREAST" if gene_up in {"BRCA1", "BRCA2", "PALB2", "ATM", "CHEK2"} else ("CAD" if gene_up in {"LDLR", "APOB", "PCSK9"} else "GENERAL_PGX")
        what_yes = (
            f"Tu chip DTC arrojó una alerta rara en {gene_up}, pero en microarrays comerciales el 84–96 % de estas alertas raras son FALSOS POSITIVOS técnicos (error de lectura de la sonda)."
        )
        what_no = (
            f"NO significa que tengas cáncer ni mutación confirmada en {gene_up}. Está PROHIBIDO tomar decisiones irreversibles (como cirugías preventivas o recortar quimioterapia) hasta confirmar en laboratorio clínico CLIA."
        )
        relevance = "Acción prioritaria a corto plazo (5–14 días): confirmar o descartar con el examen exacto indicado antes de sacar conclusiones."
        one_line = (
            f"CUARENTENA PROV_HIGH_FP_RARE_ARRAY ({gene_up}): bloquear toda cirugía/acción irreversible y ordenar {next_exam.title}."
        )
        passport_badge = f"QUARANTINE_PROV:{gene_up}"
        citations = ["Weedon et al., BMJ 2021 (VPP 4.2–16%)", "Tandy-Connor et al., Genet Med 2018 (40% FP)"]

    # B. APOE ε4/ε4 Vaulted Conditional & Triple Collision Hard-Stop (LAT-6)
    elif gene_up == "APOE":
        anti_amyloid_planned = bool({"lecanemab", "donanemab"} & all_drugs_lower)
        anticoag_active = bool(
            {"warfarina", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "anticoagulante", "acenocumarol"}
            & all_drugs_lower
        ) or ("FA" in {d.upper() for d in req.patient.established_diagnoses}) or ("AF" in {d.upper() for d in req.patient.established_diagnoses})
        daily_domain = "BRAIN_DEMENTIA"
        citations = ["FDA Lecanemab Boxed Warning", "EMA Restriction April 2025", "Lancet Commission 2024"]

        if not anti_amyloid_planned and not req.vault_unlock_context:
            vaulted = True
            verdict.epistemic_state = "VAULTED_CONDITIONAL"
            verdict.subcodes.append("APOE_VAULTED_ASYMPTOMATIC_LOCK")
            alert_tier = "TIER_2_PASSPORT"
            gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
            what_yes = "Este dato permanece protegido en tu Bóveda Condicional: solo se desbloquea con PIN clínico si en el futuro un neurólogo evalúa anticuerpos anti-amiloide."
            what_no = "NO diagnostica enfermedad de Alzheimer; las acciones cerebrales preventivas (Lancet 2024: LDL, PA, audición, ejercicio) funcionan igual sin necesidad de revelar este genotipo."
            relevance = "Protegido (bóveda condicional) hoy; desbloqueable en 1 clic si se evalúa lecanemab/donanemab."
            one_line = "APOE ε4/ε4 protegido en bóveda condicional (desbloquear solo ante evaluación de terapia anti-amiloide)."
            passport_badge = "VAULTED:APOE"
        else:
            alert_tier = "TIER_0_STAT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT"
            if anticoag_active:
                hard_stops.append(
                    "TRIPLE_COLLISION_HARD_SAFETY_STOP: APOE ε4/ε4 x anti-amiloide (lecanemab/donanemab) x anticoagulación activa -> riesgo hemorrágico ARIA-H fatal."
                )
                one_line = (
                    "HARD-STOP TRIPLE COLISIÓN: APOE ε4/ε4 + lecanemab + anticoagulante -> DESACONSEJAR/CONTRAINDICAR terapia anti-amiloide"
                    + (" (confirmar APOE por qPCR CLIA FDA obligatoria)." if not is_confirmed else " (confirmado CLIA FDA).")
                )
            else:
                one_line = (
                    "ALERTA ARIA (APOE ε4/ε4): riesgo ARIA-E 32–41 % con anti-amiloides; evaluar restricción EMA 2025 / consentimiento FDA."
                )
            what_yes = "En personas con Alzheimer confirmado por amiloide que evalúan lecanemab/donanemab, el genotipo APOE ε4/ε4 multiplica el riesgo de inflamación o sangrado cerebral (ARIA), y combinado con anticoagulantes representa un peligro grave."
            what_no = "No impide recibir cuidados cognitivos completos, anticoagulación segura (preferir DOAC) ni manejo integral."
            relevance = "URGENTE HOY (antes de cualquier infusión anti-amiloide)."
            passport_badge = "HARD_STOP:APOE_ARIA"

    # C. RYR1 / CACNA1S Procedural Malignant Hyperthermia (EUR-6 — exempt from TTB!)
    elif gene_up in {"RYR1", "CACNA1S"}:
        cascade = is_confirmed
        alert_tier = "TIER_0_STAT" if req.patient.planned_surgery else "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_1_ACT_TODAY_STAT" if req.patient.planned_surgery else "ZONE_3_RISK_CALENDAR_CASCADE"
        hard_stops.append(
            f"STAT_PROCEDURAL_HARD_STOP ({gene_up}): Prohibir anestésicos volátiles y succinilcolina -> protocolo TIVA + cisatracurio (exento de TTB)."
        )
        one_line = (
            f"HARD-STOP ANESTÉSICO STAT ({gene_up}): PROHIBIR volátiles/succinilcolina -> TIVA + relajante no despolarizante (cisatracurio) + cascada familiar AD 50 %."
        )
        what_yes = f"Variante patogénica en {gene_up}: riesgo de Hipertermia Maligna si recibes ciertos gases anestésicos o succinilcolina en una cirugía. Con anestesia intravenosa (TIVA) la cirugía es completamente segura."
        what_no = "NO impide operarte ni afecta tu vida diaria fuera del quirófano; aplica incluso con otras enfermedades crónicas."
        relevance = "CRÍTICO ANTES DE CUALQUIER CIRUGÍA + avisar a familiares de 1.er grado (herencia 50 %)."
        alternatives = ["Anestesia intravenosa total (TIVA: propofol)", "Cisatracurio (seguro en ERC 4)", "Dantroleno disponible en quirófano"]
        passport_badge = "EMERGENCY:RYR1_TIVA_ONLY"
        citations = ["CPIC RYR1/CACNA1S 2019", "MHAUS", "ACMG SF v3.3"]

    # D. MLH1 / Lynch -> dMMR -> PD-1 Bridge (EUR-4)
    elif gene_up in {"MLH1", "MSH2", "MSH6", "PMS2"}:
        cascade = is_confirmed
        alert_tier = "TIER_0_STAT" if req.patient.active_oncology else "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_1_ACT_TODAY_STAT" if req.patient.active_oncology else "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = (
            f"SÍNDROME DE LYNCH ({gene_up}) + CÁNCER ACTIVO: solicitar IHC dMMR/MSI tumoral URGENTE -> inmunoterapia PD-1 (evita quimio tóxica FOLFIRI) + cascada AD 50 %."
            if req.patient.active_oncology
            else f"Síndrome de Lynch ({gene_up}): protocolo de colonoscopía periódica + consejería genética + cascada familiar AD 50 %."
        )
        what_yes = (
            f"Hallazgo en {gene_up} (Síndrome de Lynch): en cáncer colorrectal activo abre la puerta inmediata a evaluar inmunoterapia dirigida (PD-1), mucho más efectiva y menos tóxica que la quimioterapia clásica."
        )
        what_no = "NO significa fracaso terapéutico: al contrario, los tumores dMMR suelen responder de forma extraordinaria a inmunoterapia."
        relevance = "URGENTE HOY para oncología + prevención familiar en cascada (50 %)."
        alternatives = ["IHC dMMR / MSI tumoral urgente", "Inmunoterapia PD-1 (pembrolizumab/nivolumab) si dMMR confirmado"]
        passport_badge = f"ONCO_BRIDGE:{gene_up}_PD1"
        citations = ["NCCN Lynch Syndrome 2025", "KEYNOTE-177 / NICHE-2", "ACMG SF v3.3"]

    # E. Moderate-Penetrance Pleiotropy Buffer (ATM, CHEK2, BARD1, RAD51C/D — LAT-3)
    elif gene_up in acmg_kb["moderate_penetrance_pleiotropy_buffer"]:
        mod_info = acmg_kb["moderate_penetrance_pleiotropy_buffer"][gene_up]
        cascade = is_confirmed
        alert_tier = "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        daily_domain = "BREAST"
        verdict.subcodes.append("MODERATE_PENETRANCE_PLEIOTROPY_PRESERVED")
        one_line = (
            f"{gene_up} PTV confirmado: conservar estatus accionable de pleiotropía ({'; '.join(mod_info['pleiotropy_risks'])}) aun si el PRS mamario modula la vigilancia de mama."
        )
        what_yes = (
            f"Variante de penetrancia moderada en {gene_up}: aumenta el riesgo mamario (~{mod_info['breast_or']}x, modulable por PRS) y conlleva implicaciones adicionales relevantes (páncreas/colorrectal, portador recesivo y cascada familiar 50 %)."
        )
        what_no = "Un puntaje poligénico mamario bajo puede evitar exámenes excesivos de mama, pero NO borra el hallazgo ni la conveniencia de evaluar a familiares directos."
        relevance = "Relevante HOY para plan personalizado (CanRisk) y consejería familiar."
        citations = ["NCCN Genetic/Familial High-Risk Assessment 2025", "CanRisk / BOADICEA v7"]
        passport_badge = f"PLEIOTROPY:{gene_up}"

    # F. APOL1 Biallelic High-Risk (G1/G1, G1/G2, G2/G2) + p.N264K Rescue (LAT-2)
    elif gene_up == "APOL1":
        daily_domain = "CKD_APOL1"
        citations = ["Hung et al., JASN 2023 (p.N264K rescue)", "GUARDD-US 2026", "Khan et al., Nat Med 2022"]
        # Core v3.2 FIX: Suppress monoallelic heterozygote (G0/G1 or G0/G2) — APOL1 risk is strictly recessive (2 risk alleles)!
        if _is_explicit_monoallelic_het(v):
            verdict.epistemic_state = "SUPPRESSED_NON_ACTIONABLE"
            verdict.subcodes.append("APOL1_MONOALLELIC_CARRIER_LOW_RISK")
            alert_tier = "TIER_4_SUPPRESSED"
            gp_zone = "ZONE_4_NO_ACTION_NOISE_SCRIPT"
            next_exam = make_next_exam("none", "NONE", "Portador de 1 solo alelo APOL1 (G0/G1 o G0/G2): no confiere riesgo renal alto.")
            one_line = "APOL1 monoalélico (1 solo alelo de riesgo): riesgo renal equivalente al basal (se requieren 2 alelos G1/G1, G1/G2 o G2/G2)."
            what_yes = "Tener una sola copia de APOL1 (G0/G1 o G0/G2) NO eleva el riesgo de enfermedad renal crónica; se necesitan dos copias para constituir genotipo de riesgo."
            what_no = "NO requiere etiqueta de nefropatía APOL1 ni estudios genéticos adicionales."
            relevance = "Sin alerta renal especial hoy."
        else:
            rescued = bool(v.cis_rescue_variant and "N264K" in v.cis_rescue_variant.upper())
            if rescued:
                verdict.subcodes.append("APOL1_N264K_CIS_RESCUE_NEUTRALIZED")
                alert_tier = "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = "APOL1 G1/G2 + modificador protector p.N264K en cis: exceso de riesgo de ERCT neutralizado (OR 3,94 -> 0,19); evitar falsa alarma renal."
                what_yes = "Aunque existe un alelo G2 de APOL1, también tienes la variante protectora p.N264K en la misma copia, la cual bloquea casi por completo el riesgo renal adicional."
                what_no = "NO significa inmunidad frente a la hipertensión: mantener PA <120/80 y evitar AINEs sigue protegiendo tus riñones."
                relevance = "Evita sobre-etiquetado de nefropatía APOL1 hoy."
            else:
                alert_tier = "TIER_1_SHORT_TERM"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = "APOL1 alto riesgo bialélico (G1/G1, G1/G2 o G2/G2 sin rescate p.N264K): meta PA <120/80, IECA/ARA-II + iSGLT2 si proteinuria, PROHIBIR AINEs y UACR anual."
                what_yes = "El genotipo APOL1 de alto riesgo explica una mayor vulnerabilidad renal frente a la hipertensión y la inflamación, pero actuar temprano cambia la evolución."
                what_no = "NO significa diálisis inevitable: controlar la presión <120/80, usar nefroprotección (IECA/iSGLT2) y evitar ibuprofeno/AINEs protege la función renal."
                relevance = "Alta relevancia HOY en ERC temprana/proteinuria (exento de override de enfermedad establecida)."
                passport_badge = "NEPHRO:APOL1_NO_NSAIDS"

    # G. Exposure-Gated F5 Leiden / F2 with Active Estrogen/SERM (EUR-1)
    elif gene_up in {"F5", "F2"}:
        daily_domain = "VTE_F5"
        alert_tier = "TIER_0_STAT"
        gp_zone = "ZONE_1_ACT_TODAY_STAT"
        rule = pgx_kb["drug_gene_rules"]["aco_estrogenos"]
        hard_stops.append(f"STAT_VTE_STOP ({gene_up} x estrógenos): suspender ACO/TRH con estrógenos hoy (TEV ~35x) -> método libre de estrógenos.")
        one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
        what_yes = "Combinar Factor V Leiden con anticonceptivos que contienen estrógenos multiplica ~35 veces el riesgo de coágulos (trombosis). Cambiar a un método sin estrógenos elimina ese exceso hoy mismo."
        what_no = "NO es una enfermedad activa ni exige anticoagulantes permanentes; una vez sin estrógenos, tu riesgo cotidiano vuelve a ser muy bajo."
        relevance = "URGENTE HOY (acción reversible de bajo daño: pausar estrógenos y rotar a DIU o progestágeno solo)."
        alternatives = ["DIU hormonal o de cobre", "Progestágeno solo", "Preservativo"]
        passport_badge = "AVOID:ESTROGENS_VTE"
        citations = ["CDC MEC Category 4", "ASH Thrombophilia 2023"]

    # H. HFE p.C282Y/C282Y Stratified by Sex x Menopause x EASL 2022 (TSAT AND Ferritin!)
    elif gene_up == "HFE":
        daily_domain = "HFE_IRON"
        ferritin = req.patient.labs.get("ferritin_ng_ml")
        tsat = req.patient.labs.get("tsat_pct")
        hfe_cfg = acmg_kb["high_penetrance_acmg_sf_v33"]["HFE"]
        if req.patient.sex == "F":
            f_cut = (
                hfe_cfg.get("ferritin_cutoff_female_post", 300.0)
                if req.patient.postmenopausal
                else hfe_cfg.get("ferritin_cutoff_female_pre", 200.0)
            )
            t_cut = hfe_cfg["tsat_cutoff_female"]
        else:
            f_cut = hfe_cfg["ferritin_cutoff_male"]
            t_cut = hfe_cfg["tsat_cutoff_male"]
        # Core v3.2 EASL 2022 FIX: Requires TSAT AND ferritin elevated when both are available (not OR!)
        if ferritin is not None and tsat is not None:
            overload = (ferritin > f_cut) and (tsat > t_cut)
        elif ferritin is not None:
            overload = ferritin > f_cut
        elif tsat is not None:
            overload = tsat > t_cut
        else:
            overload = False
        citations = ["EASL Hemochromatosis 2022", "ACMG SF v3.3"]
        if overload:
            alert_tier = "TIER_1_SHORT_TERM"
            gp_zone = "ZONE_2_CONFIRMATORY_ORDER" if not is_confirmed else "ZONE_3_RISK_CALENDAR_CASCADE"
            one_line = f"HFE C282Y/C282Y con sobrecarga bioquímica (ferritina={ferritin}, TSAT={tsat}, umbrales >{f_cut}/>{t_cut}%): evaluar flebotomía terapéutica" + (" tras confirmación CLIA." if not is_confirmed else ".")
        else:
            alert_tier = "TIER_3_MONITOR"
            gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
            verdict.subcodes.append("HFE_NO_BIOCHEMICAL_OVERLOAD_NO_PHLEBOTOMY")
            one_line = (
                f"HFE C282Y/C282Y SIN sobrecarga conjunta TSAT+ferritina (ferritina={ferritin if ferritin is not None else 'pendiente'}, TSAT={tsat if tsat is not None else 'pendiente'}): NO indicar flebotomía; vigilancia periódica (re-evaluar tras menopausia) y evitar hierro/mariscos crudos."
            )
            if not is_confirmed and ferritin is not None:
                next_exam = make_next_exam(
                    "none",
                    "NONE",
                    "Sin sobrecarga férrica actual (regla EASL TSAT+ferritina): vigilar cada 1–2 años; confirmar CLIA solo si aparece sobrecarga.",
                )
        what_yes = (
            "Tienes predisposición genética a absorber más hierro, pero hoy no cumples criterio de sobrecarga bioquímica (EASL exige TSAT y ferritina elevadas). Basta vigilar periódicamente y evitar suplementos con hierro."
            if not overload
            else "Existe sobrecarga de hierro tratable: la flebotomía antes de daño hepático normaliza por completo la expectativa de vida."
        )
        what_no = "NO significa cirrosis ni necesidad de sangrías hoy si tu ferritina y saturación de transferrina son normales."
        relevance = "Vigilancia preventiva de bajo costo hoy; mayor atención tras la menopausia o en varones adultos."

    # I. ALDH2*2 & ADH1B Alcohol Metabolism Modifiers
    elif gene_up == "ALDH2":
        daily_domain = "ALDH2_ESCC"
        alert_tier = "TIER_1_SHORT_TERM" if req.exposures.alcohol_use != "NONE" else "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = "ALDH2*2 (rs671 GA/AA): consejería firme de cesación/evitación de alcohol (ESCC 3–5x social / >50x pesado) + nota de menor bioactivación de nitroglicerina."
        what_yes = "Tu organismo acumula acetaldehído (sustancia cancerígena) al beber alcohol, multiplicando el riesgo de cáncer de esófago. Evitar el alcohol reduce drásticamente ese riesgo."
        what_no = "NO significa que tengas cáncer; además NUNCA tomes antihistamínicos ni famotidina para tapar el enrojecimiento facial."
        relevance = "Accionable desde hoy mediante hábito de daño cero + nota en pasaporte sobre nitroglicerina."
        passport_badge = "NOTE:ALDH2_NITROGLYCERIN"
        citations = ["China Kadoorie Biobank", "Brooks et al., PLoS Med"]

    elif gene_up == "ADH1B":
        daily_domain = "ALDH2_ESCC"
        alert_tier = "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = "ADH1B*2 (rs1229984): metabolización rápida de alcohol a acetaldehído; efecto protector frente a dependencia alcohólica, pero evitar alcohol si coexiste ALDH2*2."
        what_yes = "Tu cuerpo transforma el alcohol en acetaldehído más rápido de lo habitual, lo que suele generar menor tolerancia al alcohol."
        what_no = "NO es una enfermedad ni requiere medicamentos ni repetir ADN."
        relevance = "Modificador informativo de hábitos cotidianos."
        citations = ["China Kadoorie Biobank", "Millwood Lancet 2019"]

    # J. LCT Pan-Ethnic Benign Lactase Trait (LAT-1)
    elif gene_up == "LCT":
        daily_domain = "LCT_LACTOSE"
        alert_tier = "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = "LCT homocigoto no-persistente (4 alelos pan-étnicos): rasgo fisiológico benigno útil para ajustar dieta en Crohn/SII asegurando 1.000–1.200 mg/d de calcio + Vit D."
        what_yes = "Es una característica digestiva normal muy común en adultos: preferir yogur, quesos curados o lácteos deslactosados puede aliviar molestias intestinales."
        what_no = "NO es una alergia alimentaria ni una enfermedad; no elimines el calcio de tu dieta."
        relevance = "Ayuda práctica dietética sin necesidad de estudios adicionales."
        citations = ["Misselwitz et al., Gut 2019"]

    # J2. HLA-DQ2 / HLA-DQ8 Celiac Disease Rule-Out (NPV >99% ONLY!)
    elif gene_up in {"HLA-DQ2", "HLA-DQ8"}:
        daily_domain = "LCT_LACTOSE"
        alert_tier = "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = (
            f"{gene_up} presente (~30 % de población sana): NO diagnostica celiaquía ni justifica retirar el gluten. Si hay síntomas digestivos, medir anticuerpos tTG-IgA consumiendo gluten."
        )
        what_yes = f"Tener {gene_up} es muy frecuente en personas sanas (~30 %) y solo indica que la celiaquía no queda descartada por genética; su principal valor clínico es descartar celiaquía cuando es negativo (VPN >99 %)."
        what_no = "JAMÁS inicies dieta sin gluten solo por tener HLA-DQ2/DQ8 positivo: retirar el gluten antes del análisis de sangre (tTG-IgA) arruina el diagnóstico."
        relevance = "Uso diagnóstico estrictamente por médico/gastroenterólogo."
        citations = ["ACG Celiac Disease Guidelines 2023", "ESPGHAN"]

    # J3. ALL Remaining Official 84 ACMG SF v3.3 Monogenic Genes + Indication Non-ACMG (CDH1, EPCAM)
    #     Fixes P0 bug where 12 confirmed CLIA ACMG genes (BRCA1/2, PALB2, LDLR, APOB, PCSK9, TP53, MYBPC3, MYH7, KCNQ1, SCN5A) fell into generic PGx!
    elif (
        gene_up in acmg_kb["high_penetrance_acmg_sf_v33"]
        or gene_up in acmg_kb.get("indication_based_non_acmg_cancer", {})
    ):
        is_acmg_sf = gene_up in acmg_kb["high_penetrance_acmg_sf_v33"]
        meta = (
            acmg_kb["high_penetrance_acmg_sf_v33"][gene_up]
            if is_acmg_sf
            else acmg_kb["indication_based_non_acmg_cancer"][gene_up]
        )
        dom = meta.get("domain", "GENERAL")
        inh = meta.get("inheritance", "AD")
        cascade = is_confirmed and inh in {"AD", "XL"}
        alert_tier = "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE" if is_confirmed else "ZONE_2_CONFIRMATORY_ORDER"
        if dom == "BREAST":
            daily_domain = "BREAST"
        elif dom in {"CAD"}:
            daily_domain = "CAD"
        elif dom in {"CRC_POLYPOSIS", "CRC_LYNCH"}:
            daily_domain = "CRC"
        elif dom in {"CARDIOMYOPATHY", "ARRHYTHMIA", "AORTOPATHY"}:
            daily_domain = "CARDIO_HEREDITARY"
        else:
            daily_domain = "GENERAL_PGX"

        one_line = (
            f"{gene_up} ({'ACMG SF v3.3' if is_acmg_sf else 'Indicación clínica fuera de ACMG SF v3.3'}, herencia {inh}): {meta['action_summary']}"
        )
        what_yes = (
            f"Variante confirmada en {gene_up} ({meta['action_summary']}). Conocer esto a tiempo permite vigilancia preventiva específica y avisar a familiares de 1.er grado."
            if is_confirmed
            else f"Señal en {gene_up} pendiente de confirmación en laboratorio médico acreditado. Una vez confirmada, guía prevención especializada."
        )
        what_no = (
            "NO es un diagnóstico de enfermedad activa hoy ni una sentencia inevitable: la vigilancia temprana y los tratamientos preventivos cambian drásticamente el pronóstico."
        )
        relevance = (
            f"Alta relevancia HOY para derivación a genética clínica/especialista y cascada familiar ({meta.get('cascade_pct', 50)} %)."
            if is_confirmed
            else "Prioridad a corto plazo: confirmar en laboratorio médico acreditado antes de tomar decisiones clínicas."
        )
        passport_badge = f"ACMG_SF33:{gene_up}" if is_acmg_sf else f"HEREDITARY:{gene_up}"
        citations = (
            ["ACMG SF v3.3 (PMID 40568962 / PMC12318660)", "ClinGen Actionability Working Group"]
            if is_acmg_sf
            else ["NCCN Genetic/Familial High-Risk Assessment", "CDC Tier 1 / Indicación clínica"]
        )

    # K. G6PD (XY hemizygote / XX 3-way) + Automatic HbA1c Override (LAT-2, ASN-2)
    elif gene_up == "G6PD":
        rule = pgx_kb["drug_gene_rules"]["oxidativos_g6pd"]
        alert_tier = "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_1_ACT_TODAY_STAT" if ({"rasburicasa", "primaquina", "tafenoquina", "dapsona"} & all_drugs_lower) else "ZONE_2_CONFIRMATORY_ORDER"
        if is_confirmed:
            gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        # Patch 7: G6PD x (preDBT / T2D / CKD / HbA1c lab) -> OVERRIDE_HBA1C_USE_OGTT_FRUCTOSAMINE
        glycemic_context = (
            bool({"PREDIABETES", "PREDBT", "CKD_STAGE_1", "CKD_STAGE_2", "PROTEINURIA"} & {s.upper() for s in req.patient.preclinical_early_states})
            or bool({"T2D", "DBT2", "DIABETES_2"} & {d.upper() for d in req.patient.established_diagnoses})
            or ("hba1c_pct" in req.patient.labs)
        )
        if glycemic_context:
            verdict.subcodes.append("OVERRIDE_HBA1C_USE_OGTT_FRUCTOSAMINE")
            orthogonal_overrides.append(
                "OVERRIDE_HBA1C_USE_OGTT_FRUCTOSAMINE: Déficit de G6PD produce HbA1c falsamente baja -> usar OGTT 75 g o fructosamina para tamizaje/control glucémico."
            )
            if next_exam.modality == "none":
                next_exam = make_next_exam(
                    "biochemistry_imaging",
                    "SHORT_TERM_1_4W",
                    "Solicitar OGTT 75 g o fructosamina (G6PD invalida la HbA1c sin necesidad de repetir ADN).",
                )
        one_line = (
            (rule["action_confirmed"] if is_confirmed else rule["action_provisional"])
            + (" [OVERRIDE HOY: reemplazar HbA1c por OGTT 75 g / fructosamina!]" if glycemic_context else "")
        )
        what_yes = (
            f"Déficit de G6PD ({'hemicigoto XY' if req.patient.sex == 'M' else 'XX'}): debes evitar ciertos medicamentos oxidativos (rasburicasa, primaquina, dapsona) y habas para prevenir hemólisis. Además, la prueba HbA1c puede subestimar tu azúcar en sangre."
        )
        what_no = "Llevando una vida normal sin estos disparadores no causa síntomas diarios."
        relevance = "Alerta permanente en pasaporte + cambio inmediato de análisis glucémico (OGTT/fructosamina)."
        passport_badge = "AVOID:G6PD_OXIDATIVES_HBA1C"
        citations = ["CPIC G6PD 2022", "Wheeler et al., PLoS Med 2017 (G6PD x HbA1c)"]

    # L. MT-RNR1 Aminoglycoside Hard-Stop (ASN-3)
    elif gene_up == "MT-RNR1":
        rule = pgx_kb["drug_gene_rules"]["aminoglucosidos"]
        cascade = is_confirmed
        alert_tier = "TIER_0_STAT" if ({"gentamicina", "amikacina", "tobramicina", "aminoglucosidos"} & all_drugs_lower) else "TIER_1_SHORT_TERM"
        gp_zone = "ZONE_1_ACT_TODAY_STAT" if alert_tier == "TIER_0_STAT" else "ZONE_3_RISK_CALENDAR_CASCADE"
        hard_stops.append("EMERGENCY_BANNER (MT-RNR1): Evitar aminoglucósidos por ototoxicidad irreversible (+ cascada por línea materna).")
        one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
        what_yes = "Variante mitocondrial MT-RNR1: una sola dosis de antibióticos aminoglucósidos (como gentamicina o amikacina) puede causar pérdida auditiva permanente. Existen muchos antibióticos alternativos seguros."
        what_no = "NO causa sordera por sí sola ni debe retrasar jamás la primera dosis de un antibiótico alternativo en una infección grave."
        relevance = "Banner de emergencia permanente de por vida + avisar a familiares por línea materna."
        passport_badge = "EMERGENCY:NO_AMINOGLYCOSIDES"
        citations = ["CPIC Aminoglycosides 2021", "PALOH Trial JAMA Pediatr 2022"]

    # M. Pan-Ethnic Dynamic PGx Genes (ALL 24 Level-1 PGx genes!)
    else:
        as_geno = _compute_activity_score(gene_up, v.diplotype)
        pheno_key = "OATP1B1" if gene_up == "SLCO1B1" else gene_up
        pheno_info = pheno_map.get(pheno_key)
        phi_tot = pheno_info["phi_total"] if pheno_info else 1.0
        as_eff = round(as_geno * phi_tot, 2) if (as_geno is not None and pheno_info) else as_geno

        # P0 FIX #1: Official CPIC non-additive CYP2C19 phenotyping (*2/*17 = IM, NEVER NM!)
        if gene_up == "CYP2C19":
            c2c19_res = _resolve_cyp2c19_phenotype(v.diplotype, phi_tot)
            if c2c19_res is not None:
                geno_pheno, eff_pheno = c2c19_res
            else:
                geno_pheno = _phenotype_from_as(gene_up, as_geno) if as_geno is not None else (v.genotype or v.diplotype or "POS")
                eff_pheno = _phenotype_from_as(gene_up, as_eff) if as_eff is not None else geno_pheno
        else:
            geno_pheno = _phenotype_from_as(gene_up, as_geno) if as_geno is not None else (v.genotype or v.diplotype or "POS")
            eff_pheno = _phenotype_from_as(gene_up, as_eff) if as_eff is not None else geno_pheno

        # Dual germline + dynamic phenotype note (+ CRP INR volatility note on CYP2C9)
        if as_geno is not None and as_eff is not None and pheno_info and pheno_info["phi_total"] != 1.0:
            verdict.subcodes.append(f"DYNAMIC_PHENOCONVERSION_{gene_up}_PHI_{pheno_info['phi_total']}")
            verdict.declared_limits.append(
                f"Capa D PGx Dinámica ({gene_up}): AS_geno={as_geno} ({geno_pheno}) x phi_total={pheno_info['phi_total']} -> AS_eff={as_eff} ({eff_pheno})."
            )
        if gene_up == "CYP2C9" and pheno_info and pheno_info.get("crp_elevated"):
            verdict.declared_limits.append(
                "Inflamación aguda (PCR >=50 mg/L): CYP2C9 no se asciende artificialmente (phi=1.0); vigilar volatilidad de INR estrechamente."
            )

        # Check Stage 0.5 CPIC-C drug-gene pair note (e.g. CYP2D6::oxicodona, CYP2B6::metadona, NAT2::isoniazida)
        pair_note = check_stage05_drug_gene_pair(gene_up, all_drugs_lower)
        if pair_note:
            verdict.declared_limits.append(f"Par CPIC Nivel C ({pair_note['pair']}): {pair_note['note']}")

        # Match active/planned drugs across ALL 24 Level-1 PGx genes
        if gene_up in {"NUDT15", "TPMT"}:
            has_thio = bool({"azatioprina", "6-mp", "mercaptopurina", "tioguanina"} & all_drugs_lower)
            is_risk = eff_pheno in {"PM", "IM"} or (as_geno is None and not v.is_negative_report)
            rule = pgx_kb["drug_gene_rules"]["azatioprina"]
            if has_thio and is_risk:
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                sev_txt = "CONTRAINDICAR (PM — riesgo letal de pancitopenia)" if eff_pheno == "PM" else "reducir dosis inicial 30–70 % y monitorear hemograma (IM)"
                hard_stops.append(f"STAT_THIOPURINE_STOP ({gene_up} {v.diplotype or v.variant} {eff_pheno}): {sev_txt}" + (" (TPMT *1/*1 NO protege si NUDT15 alterado!)." if gene_up == "NUDT15" else "."))
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                alternatives = ["Terapia biológica anti-TNF (infliximab/adalimumab)", "Metotrexato"]
            elif is_risk:
                alert_tier = "TIER_2_PASSPORT"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE" if is_confirmed else "ZONE_2_CONFIRMATORY_ORDER"
                one_line = f"Pasaporte PGx {gene_up} {v.diplotype or v.variant} ({eff_pheno}): evitar o reducir dosis de azatioprina/6-MP/tioguanina en futuras recetas."
            else:
                alert_tier = "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = f"{gene_up} {v.diplotype or '*1/*1'} (NM): metabolismo normal de tiopurinas (verificar siempre el gen compañero {'TPMT' if gene_up == 'NUDT15' else 'NUDT15'})."
            passport_badge = f"HARD_STOP:NO_AZATHIOPRINE_{gene_up}" if (has_thio and is_risk) else f"PGX:{gene_up}_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-B*57:01" or (gene_up.startswith("HLA") and "57:01" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["abacavir"]
            is_active = "abacavir" in all_drugs_lower
            alert_tier = "TIER_0_STAT" if is_active else "TIER_1_SHORT_TERM"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_ABACAVIR_CONTRAINDICATED (HLA-B*57:01+): CONTRAINDICACIÓN ABSOLUTA DE POR VIDA para abacavir (reacción de hipersensibilidad fatal).")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Tenofovir alafenamida (TAF) / emtricitabina + dolutegravir o bictegravir"]
            passport_badge = "HARD_STOP:HLA_B5701_NO_ABACAVIR"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-B*15:02" or (gene_up.startswith("HLA") and "15:02" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["carbamazepina"]
            is_active = bool(set(rule["aromatic_class_blocked"]) & all_drugs_lower)
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_AROMATIC_CLASS_BLOCK (HLA-B*15:02): Prohibir carbamazepina, oxcarbazepina, fenitoína, fosfenitoína y evitar lamotrigina (FDA Boxed Warning) -> levetiracetam / lacosamida.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            # P0 FIX #4: NEVER list lamotrigina as a safe alternative for HLA-B*15:02!
            alternatives = ["Levetiracetam (epilepsia)", "Lacosamida o ácido valproico según perfil", "Gabapentina / pregabalina (neuralgia)"]
            passport_badge = "HARD_STOP:HLA_B1502_NO_AROMATICS"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-A*31:01" or (gene_up.startswith("HLA") and "31:01" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["carbamazepina"]
            is_active = bool({"carbamazepina"} & all_drugs_lower)
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_CBZ_STOP (HLA-A*31:01): Prohibir carbamazepina (riesgo DRESS) -> pregabalina/gabapentina.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Pregabalina / gabapentina (neuralgia del trigémino)", "Levetiracetam (epilepsia)"]
            passport_badge = "HARD_STOP:HLA_A3101_NO_CBZ"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-B*58:01" or (gene_up.startswith("HLA") and "58:01" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["alopurinol"]
            has_cad = bool({"CAD", "IAM", "MI", "ICP"} & {d.upper() for d in req.patient.established_diagnoses})
            is_active = "alopurinol" in all_drugs_lower or "GOUT_ACTIVE" in {d.upper() for d in req.patient.established_diagnoses}
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append(
                "STAT_ALLOPURINOL_STOP (HLA-B*58:01): Prohibir alopurinol (SJS/TEN)."
                + (" CONFLICTO CV CAD: precaución CARES con febuxostat -> priorizar losartán + iSGLT2 / control uricosúrico." if has_cad else " Alternativa: febuxostat.")
            )
            one_line = (
                "CONTRAINDICAR alopurinol (HLA-B*58:01+). Por CAD concomitante, advertencia CV con febuxostat -> optimizar con losartán + iSGLT2 / uricosúricos."
                if has_cad
                else (rule["action_confirmed"] if is_confirmed else rule["action_provisional"])
            )
            alternatives = ["Losartán + iSGLT2 (coadyuvante uricosúrico en CAD+DBT2)", "Febuxostat solo bajo balance riesgo-beneficio CV"] if has_cad else ["Febuxostat"]
            passport_badge = "HARD_STOP:NO_ALLOPURINOL"
            citations = [rule["guideline"], "CARES Trial NEJM 2018"]
        elif gene_up == "UGT1A1":
            rule = pgx_kb["drug_gene_rules"]["irinotecan"]
            cirrhosis_bc = req.patient.child_pugh in {"B", "C"}
            is_active = bool({"irinotecan", "folfiri"} & all_drugs_lower) or req.patient.active_oncology
            # P0 FIX #7: Only PM triggers 70% irinotecan reduction (IM *1/*28 uses standard starting dose!)
            if eff_pheno == "PM":
                alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
                if cirrhosis_bc and is_confirmed:
                    hard_stops.append(
                        f"STAT_IRINOTECAN_CONTRAINDICATED (UGT1A1 {v.diplotype} x Cirrosis Child-Pugh {req.patient.child_pugh}, phi_hepatic={pheno_info['phi_hepatic']}): contraindicar irinotecán."
                    )
                    one_line = f"CONTRAINDICAR irinotecán: UGT1A1 {v.diplotype} (PM) agravado por fenoconversión hepática Child-Pugh {req.patient.child_pugh} (phi={pheno_info['phi_hepatic']})."
                else:
                    one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                    if is_active:
                        hard_stops.append(f"STAT_IRINOTECAN_REDUCE_70PCT (UGT1A1 {v.diplotype} PM): iniciar irinotecán al 70 % (DPWG/PMDA).")
            else:
                alert_tier = "TIER_2_PASSPORT"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE" if is_confirmed else "ZONE_2_CONFIRMATORY_ORDER"
                one_line = f"UGT1A1 {v.diplotype or v.variant} ({eff_pheno}): dosis inicial estándar de irinotecán permitida según DPWG (reducción al 70 % solo aplica en PM *28/*28, *6/*6 o *6/*28)."
            passport_badge = f"ONCO_PGX:UGT1A1_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "DPYD":
            drug_hit = "capecitabina" if "capecitabina" in all_drugs_lower else ("5-fu" if "5-fu" in all_drugs_lower else None)
            rule = pgx_kb["drug_gene_rules"][drug_hit or "capecitabina"]
            is_active = drug_hit is not None or req.patient.active_oncology
            is_risk = eff_pheno in {"PM", "IM"} or (as_geno is None and not v.is_negative_report)
            if is_risk:
                alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_2_CONFIRMATORY_ORDER"
                if is_active:
                    hard_stops.append(f"STAT_FLUOROPYRIMIDINE_GUARD (DPYD {v.diplotype or v.variant}, AS_eff={as_eff} {eff_pheno}): {'CONTRAINDICAR fluoropirimidinas (PM)' if eff_pheno == 'PM' else 'reducir dosis inicial al 50 % (IM)'}.")
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            else:
                alert_tier = "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = f"DPYD {v.diplotype or '*1/*1'} (NM, AS_eff={as_eff}): dosis estándar de fluoropirimidinas (verificar siempre ausencia de brivudina <4 semanas)."
            passport_badge = f"HARD_STOP:DPYD_{eff_pheno}" if is_risk else f"PGX:DPYD_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "CYP2D6":
            is_tamox = "tamoxifeno" in all_drugs_lower
            has_opioid = bool({"codeina", "tramadol"} & all_drugs_lower)
            has_meto = "metoprolol" in all_drugs_lower
            # P0 FIX #7: Gate CYP2D6 STAT alerts strictly by eff_pheno (PM/IM for tamox/meto; PM/UM lethal respiratory depression for codeine/tramadol; NEVER fire STAT on NM *1/*1!)
            if is_tamox and eff_pheno in {"PM", "IM"}:
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                rule = pgx_kb["drug_gene_rules"]["tamoxifeno"]
                hard_stops.append(f"STAT_TAMOXIFEN_AVOID (CYP2D6 {v.diplotype}, AS_eff={as_eff} {eff_pheno}): evitar tamoxifeno -> inhibidor de aromatasa.")
                one_line = (
                    f"Evitar tamoxifeno (CYP2D6 {v.diplotype}, AS_eff={as_eff}): "
                    + ("cambiar a inhibidor de aromatasa (posmenopáusica)." if req.patient.postmenopausal else "evaluar IA + supresión ovárica.")
                )
                alternatives = ["Anastrozol / letrozol (inhibidor de aromatasa)"]
            elif has_opioid and eff_pheno == "UM":
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append(f"STAT_OPIOID_UM_TOXICITY_STOP (CYP2D6 {v.diplotype} UM, AS_eff={as_eff}): CONTRAINDICAR codeína y tramadol por conversión ultrarrápida a morfina (riesgo mortal de depresión respiratoria).")
                one_line = f"CONTRAINDICACIÓN STAT (CYP2D6 UM {v.diplotype}): PROHIBIR codeína y tramadol (toxicidad opioide letal por sobreactivación a morfina) -> analgesia no dependiente de CYP2D6."
                alternatives = ["Morfina o hidromorfona tituladas", "Paracetamol / analgésicos no dependientes de CYP2D6"]
            elif has_opioid and eff_pheno == "PM":
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append(f"STAT_OPIOID_PM_FAILURE (CYP2D6 {v.diplotype} PM, AS_eff={as_eff}): evitar codeína y tramadol por falta de activación analgésica -> alternativa no dependiente de CYP2D6.")
                one_line = f"CYP2D6 PM ({v.diplotype}): codeína y tramadol NO se activan (falla analgésica) -> usar analgésico independiente de CYP2D6."
                alternatives = ["Morfina titulada / tapentadol / paracetamol según dolor"]
            elif has_meto and eff_pheno == "PM":
                alert_tier = "TIER_1_SHORT_TERM"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                one_line = f"CYP2D6 PM ({v.diplotype}): mayor exposición a metoprolol (riesgo de bradicardia) -> iniciar dosis menor o preferir bisoprolol/carvedilol según clínica."
                alternatives = ["Bisoprolol", "Nebivolol/titulación lenta"]
            elif eff_pheno == "NM":
                alert_tier = "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = f"CYP2D6 {v.diplotype} (AS_geno={as_geno}, AS_eff={as_eff} -> NM): actividad enzimática normal (vigilar siempre fármacos inhibidores como bupropión/fluoxetina/paroxetina)."
            else:
                alert_tier = "TIER_2_PASSPORT"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE" if is_confirmed else "ZONE_2_CONFIRMATORY_ORDER"
                one_line = f"CYP2D6 {v.diplotype} (AS_geno={as_geno}, AS_eff={as_eff} -> {eff_pheno}): evitar codeína/tramadol y ajustar sustratos CYP2D6 (metoprolol, tamoxifeno, TCAs)."
            passport_badge = f"PGX:CYP2D6_{eff_pheno}"
            citations = ["CPIC CYP2D6 (AS(*10)=0.25, IM <1.25)", "PharmVar *36+*10 / *17 / *29"]
        elif gene_up == "CYP2C19":
            if "clopidogrel" in all_drugs_lower and eff_pheno in {"PM", "IM"}:
                rule = pgx_kb["drug_gene_rules"]["clopidogrel"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                pras_block_reasons = []
                if req.patient.weight_kg is not None and req.patient.weight_kg < 60.0:
                    pras_block_reasons.append("peso <60 kg")
                if req.patient.age >= 75:
                    pras_block_reasons.append("edad >=75 a.")
                if req.patient.prior_stroke:
                    pras_block_reasons.append("ACV previo")
                tica_warn = req.patient.heart_rate_bpm is not None and req.patient.heart_rate_bpm < 55
                alt_msg = "Ticagrelor" + (" (vigilar bradicardia FC <55)" if tica_warn else "")
                if pras_block_reasons:
                    alt_msg += f" — EVITAR/ajustar prasugrel ({', '.join(pras_block_reasons)})"
                else:
                    alt_msg += " o prasugrel (verificar peso >=60 kg, <75 a., sin ACV)"
                hard_stops.append(f"STAT_CLOPIDOGREL_SWITCH (CYP2C19 {v.diplotype} {eff_pheno}): suspender clopidogrel -> {alt_msg}.")
                one_line = (rule["action_confirmed"] if is_confirmed else rule["action_provisional"]) + f" [{alt_msg}]"
                alternatives = [alt_msg]
                citations = [rule["guideline"]]
            elif "escitalopram" in all_drugs_lower and eff_pheno in {"UM", "RM", "PM"}:
                rule = pgx_kb["drug_gene_rules"]["escitalopram"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                alternatives = ["Desvenlafaxina (independiente de CYP2C19 y CYP2D6)"]
                citations = [rule["guideline"]]
            elif "pantoprazol" in all_drugs_lower and eff_pheno == "PM":
                rule = pgx_kb["drug_gene_rules"]["pantoprazol"]
                alert_tier = "TIER_1_SHORT_TERM"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                citations = [rule["guideline"]]
            else:
                alert_tier = "TIER_2_PASSPORT"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE" if is_confirmed else "ZONE_2_CONFIRMATORY_ORDER"
                one_line = f"Pasaporte PGx CYP2C19 {v.diplotype} ({eff_pheno}): evitar clopidogrel en futura ICP/SCA y ajustar IBP/ISRS."
                citations = ["CPIC CYP2C19 2022 (*2/*17 = IM)"]
            passport_badge = f"PGX:CYP2C19_{eff_pheno}"
        elif gene_up in {"VKORC1", "CYP2C9", "CYP4F2"}:
            daily_domain = "STROKE_ICH_AF" if "warfarina" in all_drugs_lower else "GENERAL_PGX"
            if gene_up == "CYP4F2":
                alert_tier = "TIER_1_SHORT_TERM" if "warfarina" in all_drugs_lower else "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = f"CYP4F2 {v.diplotype or v.variant}: modificador de warfarina (+5–10 % de dosis de mantenimiento en ancestría no africana; integrar con VKORC1 + CYP2C9)."
                citations = ["CPIC Warfarin 2017", "AMP Tier 1"]
            elif "warfarina" in all_drugs_lower:
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                non_valvular = not req.patient.valvular_af
                iwpc_mg = estimate_iwpc_warfarin_daily_mg(
                    req.patient,
                    vkorc1_aa=(gene_up == "VKORC1" and any(k in (v.genotype or v.variant or "").upper() for k in ("A/A", "AA", "T/T", "TT"))),
                    vkorc1_genotype=(v.genotype or v.variant) if gene_up == "VKORC1" else None,
                    cyp2c9_dip=v.diplotype or "*1/*1",
                    dominant_ancestry=dominant_ancestry,
                    all_drugs_norm=all_drugs_lower,
                )
                if non_valvular:
                    hard_stops.append(
                        f"STAT_WARFARIN_TO_DOAC_GATE ({gene_up} + FA no valvular): PREFERIR DOAC hoy (reduce HIC ~50 % en {dominant_ancestry}); si warfarina inevitable: IWPC ~{iwpc_mg} mg/d (jamás 5 mg/d)."
                    )
                    one_line = (
                        f"COMPUERTA FA NO VALVULAR -> PREFERIR DOAC HOY (apixabán/edoxabán tras creatinina/eGFR; reduce HIC ~50 %). Si warfarina obligatoria: dosis IWPC ~{iwpc_mg} mg/d."
                    )
                    if eff_assay.platform == "DTC_ARRAY_RAW":
                        next_exam = make_next_exam(
                            "biochemistry_imaging",
                            "STAT_24_72H",
                            "Solicitar creatinina/eGFR hoy para iniciar DOAC de inmediato (~95 % del impacto sin esperar qPCR CLIA); pedir qPCR CLIA solo si warfarina fuera inevitable.",
                        )
                else:
                    hard_stops.append(
                        f"STAT_WARFARIN_IWPC_LOW_DOSE ({gene_up} + FA valvular): iniciar warfarina cuantitativa IWPC ~{iwpc_mg} mg/d (jamás 5 mg/d) + INR día 3."
                    )
                    one_line = f"FA valvular (warfarina obligatoria) + {gene_up} alta sensibilidad: iniciar dosis IWPC ~{iwpc_mg} mg/d + INR estricto día 3."
                citations = ["CPIC Warfarin 2017", "IWPC Algorithm NEJM 2009", "ARISTOTLE/RE-LY EAS ICH"]
            elif ({"celecoxib", "ibuprofeno", "naproxeno", "meloxicam"} & all_drugs_lower) and gene_up == "CYP2C9" and eff_pheno in {"PM", "IM"}:
                rule = pgx_kb["drug_gene_rules"]["celecoxib"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append(f"STAT_NSAID_STOP (CYP2C9 {v.diplotype} {eff_pheno} x AINE): suspender o reducir 50–75 % AINE oral por riesgo hemorrágico/renal.")
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                citations = [rule["guideline"]]
            else:
                alert_tier = "TIER_2_PASSPORT"
                one_line = f"Pasaporte PGx {gene_up} ({v.diplotype or v.genotype}, {eff_pheno}): precaución con warfarina, AINEs (celecoxib/ibuprofeno) y sulfonilureas."
                citations = ["CPIC CYP2C9 2020"]
            passport_badge = f"PGX:{gene_up}_{eff_pheno}"
        elif gene_up in {"SLCO1B1", "ABCG2"}:
            daily_domain = "CAD"
            if gene_up == "ABCG2" and "rosuvastatina" in all_drugs_lower:
                rule = pgx_kb["drug_gene_rules"]["rosuvastatina"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append("STAT_ROSUVASTATIN_SWITCH (ABCG2 Poor): suspender rosuvastatina 40 mg -> atorvastatina o rosu <=10 mg + ezetimibe.")
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                alternatives = ["Atorvastatina dosis equivalente", "Rosuvastatina <=10 mg + ezetimibe"]
                citations = [rule["guideline"]]
            elif gene_up == "SLCO1B1" and "simvastatina" in all_drugs_lower:
                rule = pgx_kb["drug_gene_rules"]["simvastatina"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append("STAT_SIMVASTATIN_STOP (SLCO1B1): suspender simvastatina 40 mg -> atorvastatina.")
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                alternatives = ["Atorvastatina"]
                citations = [rule["guideline"]]
            else:
                alert_tier = "TIER_2_PASSPORT"
                one_line = f"Pasaporte PGx {gene_up}: ajustar selección de estatina según guías CPIC 2022."
                citations = ["CPIC Statins 2022"]
            passport_badge = f"PGX:{gene_up}_STATIN"
        elif gene_up == "CYP3A5":
            # P0 FIX #3: Check expresser (*1/*1 or *1/*3, AS > 0) vs non-expresser (*3/*3, AS = 0)! NEVER double tacrolimus in *3/*3!
            rule = pgx_kb["drug_gene_rules"]["tacrolimus"]
            is_expresser = (as_geno is not None and as_geno > 0.0) or ("*1" in (v.diplotype or v.variant or ""))
            eff_pheno = "EXPRESSER" if is_expresser else "NON_EXPRESSER"
            if is_expresser:
                alert_tier = "TIER_0_STAT" if "tacrolimus" in all_drugs_lower else "TIER_2_PASSPORT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT" if "tacrolimus" in all_drugs_lower else "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                passport_badge = "PGX:CYP3A5_EXPRESSER"
            else:
                alert_tier = "TIER_3_MONITOR"
                gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
                one_line = f"CYP3A5 no-expresor ({v.diplotype or '*3/*3'}, PM): utilizar dosis inicial ESTÁNDAR de tacrolimus (NUNCA duplicar dosis -> riesgo de nefrotoxicidad)."
                passport_badge = "PGX:CYP3A5_NON_EXPRESSER"
            citations = [rule["guideline"]]
        elif gene_up == "CYP2B6":
            rule = pgx_kb["drug_gene_rules"]["sertralina_efavirenz"]
            has_drug = bool({"sertralina", "efavirenz"} & all_drugs_lower)
            is_risk = eff_pheno in {"PM", "IM"} or as_geno is None
            alert_tier = "TIER_0_STAT" if (has_drug and eff_pheno == "PM") else ("TIER_1_SHORT_TERM" if (has_drug and is_risk) else "TIER_2_PASSPORT")
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if (has_drug and is_risk) else "ZONE_3_RISK_CALENDAR_CASCADE"
            if has_drug and eff_pheno == "PM":
                hard_stops.append(f"STAT_CYP2B6_ADJUST (CYP2B6 {v.diplotype} PM): ajustar efavirenz (200 mg/d o dolutegravir) / iniciar sertralina a dosis reducida.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Dolutegravir / bictegravir (en VIH)", "Titulación baja de sertralina o ISRS/IRSN alternativo"]
            passport_badge = f"PGX:CYP2B6_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "NAT2":
            rule = pgx_kb["drug_gene_rules"]["hidralazina"]
            has_hydra = "hidralazina" in all_drugs_lower
            is_slow = eff_pheno == "PM"
            alert_tier = "TIER_0_STAT" if (has_hydra and is_slow) else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if (has_hydra and is_slow) else "ZONE_3_RISK_CALENDAR_CASCADE"
            if has_hydra and is_slow:
                hard_stops.append(f"STAT_HYDRALAZINE_NAT2_SLOW (NAT2 {v.diplotype} acetilador lento): reducir dosis (<200 mg/d) o rotar antihipertensivo para evitar lupus inducido por fármacos.")
            one_line = (rule["action_confirmed"] if is_confirmed else rule["action_provisional"]) if is_slow else f"NAT2 {v.diplotype or '*4/*4'} ({eff_pheno}): acetilación rápida/intermedia (dosis estándar de hidralazina)."
            passport_badge = f"PGX:NAT2_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "BCHE":
            rule = pgx_kb["drug_gene_rules"]["succinilcolina_mivacurio"]
            is_active = req.patient.planned_surgery or bool({"succinilcolina", "mivacurio"} & all_drugs_lower)
            alert_tier = "TIER_0_STAT" if is_active else "TIER_1_SHORT_TERM"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_BCHE_APNEA_GUARD (BCHE deficiente): EVITAR succinilcolina y mivacurio en cirugía (apnea prolongada 2–8+ h) -> usar rocuronio o cisatracurio.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Rocuronio", "Cisatracurio"]
            passport_badge = "EMERGENCY:BCHE_NO_SUCCINYLCHOLINE"
            citations = [rule["guideline"]]
        elif gene_up == "CYP3A4":
            rule = pgx_kb["drug_gene_rules"]["quetiapina"]
            has_quet = "quetiapina" in all_drugs_lower
            is_pm = eff_pheno == "PM"
            alert_tier = "TIER_0_STAT" if (has_quet and is_pm) else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if (has_quet and is_pm) else "ZONE_3_RISK_CALENDAR_CASCADE"
            if has_quet and is_pm:
                hard_stops.append(f"STAT_QUETIAPINE_CYP3A4_PM (CYP3A4 {v.diplotype}): reducir dosis inicial de quetiapina al 30 % (DPWG) o elegir alternativa.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            passport_badge = f"PGX:CYP3A4_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "CFTR":
            rule = pgx_kb["drug_gene_rules"]["ivacaftor_trikafta"]
            alert_tier = "TIER_1_SHORT_TERM" if "ivacaftor" in all_drugs_lower else "TIER_2_PASSPORT"
            gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            passport_badge = "PGX:CFTR_MODULATORS"
            citations = [rule["guideline"]]
        else:
            one_line = f"{gene_up} ({v.diplotype or v.variant or v.genotype}): revisar compatibilidad en pasaporte."
            citations = ["CPIC / ACMG"]

        what_yes = one_line
        what_no = (
            "NO es una alergia universal ni impide tratarte: significa que existen dosis ajustadas o medicamentos alternativos mucho más seguros y eficaces para tu biología."
        )
        relevance = (
            "URGENTE HOY (conflicto con medicación o procedimiento activo/planificado)."
            if alert_tier == "TIER_0_STAT"
            else "Útil como alerta permanente en tu Pasaporte Genómico para futuras recetas."
        )

    cell = CubeActionCell(
        cell_id=f"var_{gene_up.lower()}",
        gene_or_domain=gene_up,
        branch=branch,
        alert_tier=alert_tier,
        coordinates=_make_coords(req, dominant_ancestry, verdict.epistemic_state, branch, alert_tier),
        credibility_verdict=verdict,
        next_exam_recommendation=next_exam,
        meaning_block=MeaningBlock(
            what_it_means_yes=what_yes,
            what_it_does_not_mean_no=what_no,
            relevance_now_vs_future=relevance,
            evidence_citations=citations,
        ),
        daily_modifiable_actions=build_daily_actions(daily_domain),
        clinician_handover_block=ClinicianHandoverBlock(
            gp_zone=gp_zone,
            one_line_clinical_action=one_line,
            alternatives=alternatives,
            cascade_family_letter_indicated=cascade,
            passport_badge=passport_badge,
            vaulted_conditional=vaulted,
        ),
        provenance_detail={
            "source_platform": eff_assay.platform,
            "source_lab_grade": eff_assay.lab_grade,
            "source_label": v.source_label or eff_assay.platform,
            "assay_scope": v.assay_scope,
            "rsid": v.rsid,
            "hgvs_c": v.hgvs_c,
            "hgvs_p": v.hgvs_p,
            "chrom_pos": v.chrom_pos,
            "build": v.build,
            "dp": v.dp,
            "gq": v.gq,
            "vaf": v.vaf,
            "af_pop_matched": v.af_pop_matched,
            "format_ps_phased": v.format_ps_phased,
            "probed_directly": v.probed_directly,
            "clinical_classification": v.clinical_classification,
            "variant": v.variant,
            "diplotype": v.diplotype,
            "genotype": v.genotype,
            "geno_pheno": geno_pheno,
            "eff_pheno": eff_pheno,
            "as_geno": as_geno,
            "as_eff": as_eff,
        },
    )
    return cell, hard_stops, orthogonal_overrides


def build_pure_ddi_phenoconversion_cells(
    req: CubeQueryRequest,
    dominant_ancestry: str,
    pheno_map: dict[str, dict[str, Any]],
) -> tuple[list[CubeActionCell], list[str]]:
    """Generate Tier 1 ACTIONABLE_CONFIRMED cells for pure DDI inhibition, non-CYP lethal blockers & strong induction (DNA-independent!)."""
    cells: list[CubeActionCell] = []
    hard_stops: list[str] = []
    active_drugs_norm = normalize_drug_set(list(req.exposures.active_drugs))
    all_drugs_norm = normalize_drug_set(list(req.exposures.active_drugs) + list(req.exposures.planned_drugs))
    distinct_canonical_drugs = {
        normalize_drug_token(d) for d in (list(req.exposures.active_drugs) + list(req.exposures.planned_drugs)) if d.strip()
    }
    has_thiopurine = bool({"azatioprina", "6-mp", "mercaptopurina", "tioguanina"} & all_drugs_norm)

    inducer_enzymes: list[str] = []
    inducer_sources: list[str] = []
    max_inducer_phi = 1.0

    for enz, info in pheno_map.items():
        if not info["ddi_sources"]:
            continue
        phi = float(info["phi_ddi"])
        # Gate XO_THIOPURINE strictly to concomitant thiopurine exposure
        if enz == "XO_THIOPURINE" and not has_thiopurine:
            continue

        is_inhibitor = phi <= 0.5
        is_strong_inducer = phi >= 1.8
        if is_strong_inducer:
            # Strong induction is actionable when the inducer is an ACTIVE drug OR paired with >=1 concomitant victim drug
            if active_drugs_norm or len(distinct_canonical_drugs) >= 2:
                inducer_enzymes.append(enz)
                max_inducer_phi = max(max_inducer_phi, phi)
                for src in info["ddi_sources"]:
                    if src not in inducer_sources:
                        inducer_sources.append(src)
            continue
        if not is_inhibitor:
            continue

        is_strong_pm = phi == 0.0 or (enz == "XO_THIOPURINE" and has_thiopurine)
        verdict = CredibilityVerdict(
            tier=1,
            score_0_100=98,
            label="Clínico-Definitivo (Fenoconversión Farmacológica DDI — Independiente de ADN)",
            epistemic_state="ACTIONABLE_CONFIRMED",
            prov_subtype="NONE",
            ppv_statement="Interacción farmacológica directa validada (no depende de la plataforma genética ni de confirmación CLIA de ADN).",
            npv_statement="Se revierte únicamente al suspender el fármaco precipitante (tras su período de lavado; >=4 semanas en brivudina).",
            declared_limits=[
                f"El genotipo germinal de {enz} sigue siendo relevante cuando se suspenda el medicamento interactuante."
            ],
            subcodes=["PURE_DDI_PHENOCONVERSION_CONFIRMED"],
        )

        if enz == "DPYD":
            action = (
                f"CONTRAINDICACIÓN LETAL NO-CYP (brivudina -> DPYD=0.0): bloqueo irreversible de DPD por {', '.join(info['ddi_sources'])}. PROHIBIR 5-FU, capecitabina y flucitosina durante >=4 semanas aun con genotipo DPYD *1/*1."
            )
            hard_stops.append("STAT_LETHAL_NON_CYP_DDI (brivudina bloquea DPYD irreversiblemente -> contraindicar 5-FU/capecitabina >=4 sem)")
        elif enz == "XO_THIOPURINE":
            action = (
                f"COLISIÓN LETAL XANTINA OXIDASA ({', '.join(info['ddi_sources'])} x tiopurina): riesgo grave de pancitopenia con azatioprina/6-MP. Reducir tiopurina al 25–33 % (si alopurinol) o CONTRAINDICAR combinación (si febuxostat)."
            )
            hard_stops.append(f"STAT_LETHAL_XO_THIOPURINE_DDI ({', '.join(info['ddi_sources'])} x azatioprina/6-MP -> riesgo de pancitopenia severa)")
        elif is_strong_pm:
            action = (
                f"FENOCONVERSIÓN ACTIVA {enz} -> PM efectiva (phi_DDI={phi}) por {', '.join(info['ddi_sources'])}: bloquear sustratos críticos de {enz}."
            )
            hard_stops.append(f"STAT_DDI_PHENOCONVERSION ({enz} PM por {', '.join(info['ddi_sources'])})")
        else:
            action = (
                f"Inhibición DDI moderada de {enz} (phi_DDI={phi}) por {', '.join(info['ddi_sources'])}: revisar eficacia/toxicidad de sustratos."
            )

        tier_alert: AlertTier = "TIER_0_STAT" if is_strong_pm else "TIER_1_SHORT_TERM"
        cells.append(
            CubeActionCell(
                cell_id=f"ddi_pheno_{enz.lower()}",
                gene_or_domain=f"{enz}_DDI_PHENOCONVERSION",
                branch="PGX_DDI_ORGAN",
                alert_tier=tier_alert,
                coordinates=_make_coords(req, dominant_ancestry, "ACTIONABLE_CONFIRMED", "PGX_DDI_ORGAN", tier_alert),
                credibility_verdict=verdict,
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "La fenoconversión DDI depende de los medicamentos actuales; no requiere repetir ADN para actuar hoy.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes=action,
                    what_it_does_not_mean_no="No es una mutación permanente: ocurre mientras tomas el medicamento precipitante (y durante su período de lavado tras suspenderlo).",
                    relevance_now_vs_future="URGENTE HOY mientras continúe la medicación concomitante.",
                    evidence_citations=["CPIC Phenoconversion Guidance", "FDA Table of Clinical CYP Inhibitors & Inducers", "EMA Brivudine-5FU Warning"],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_1_ACT_TODAY_STAT" if is_strong_pm else "ZONE_3_RISK_CALENDAR_CASCADE",
                    one_line_clinical_action=action,
                    alternatives=["Revisar alternativas no dependientes de esta enzima en Concomitant Pascal"],
                    passport_badge=f"DDI_ACTIVE:{enz}_PM" if is_strong_pm else f"DDI_ACTIVE:{enz}_MOD",
                ),
                provenance_detail={
                    "enzyme": enz,
                    "ddi_sources": info["ddi_sources"],
                    "phi_ddi": phi,
                    "eff_pheno": "PM" if is_strong_pm else "IM",
                },
            )
        )

    # Emit one consolidated Strong Inducer cell when an active or multi-drug inducer is present
    if inducer_enzymes:
        enz_list = ", ".join(inducer_enzymes)
        src_list = ", ".join(inducer_sources)
        action_ind = (
            f"INDUCCIÓN ENZIMÁTICA POTENTE ({enz_list}; phi_DDI={max_inducer_phi}) por {src_list}: riesgo de falla terapéutica por aclaramiento acelerado de sustratos dependientes (DOACs, warfarina, anticonceptivos hormonales, tacrolimus, estatinas)."
        )
        cells.append(
            CubeActionCell(
                cell_id="ddi_pheno_strong_inducer",
                gene_or_domain="CYP_STRONG_INDUCER_PHENOCONVERSION",
                branch="PGX_DDI_ORGAN",
                alert_tier="TIER_1_SHORT_TERM",
                coordinates=_make_coords(req, dominant_ancestry, "ACTIONABLE_CONFIRMED", "PGX_DDI_ORGAN", "TIER_1_SHORT_TERM"),
                credibility_verdict=CredibilityVerdict(
                    tier=1,
                    score_0_100=98,
                    label="Clínico-Definitivo (Inducción Enzimática DDI — Independiente de ADN)",
                    epistemic_state="ACTIONABLE_CONFIRMED",
                    prov_subtype="NONE",
                    ppv_statement="Inducción enzimática clínica validada (FDA Clinical Inducers; independiente de ADN).",
                    npv_statement="La inducción tarda 1–2 semanas en revertir tras suspender el fármaco inductor.",
                    declared_limits=[f"Vías enzimáticas aceleradas: {enz_list}."],
                    subcodes=["PURE_DDI_STRONG_INDUCTION_CONFIRMED"],
                ),
                next_exam_recommendation=make_next_exam(
                    "none",
                    "NONE",
                    "La inducción DDI depende de los medicamentos actuales; no requiere repetir ADN.",
                ),
                meaning_block=MeaningBlock(
                    what_it_means_yes=action_ind,
                    what_it_does_not_mean_no="No es una mutación permanente: ocurre mientras tomas el medicamento inductor y durante 1–2 semanas tras suspenderlo.",
                    relevance_now_vs_future="REVISAR HOY frente a toda la medicación concomitante.",
                    evidence_citations=["FDA Table of Clinical CYP Inducers", "CPIC Phenoconversion Guidance"],
                ),
                daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                clinician_handover_block=ClinicianHandoverBlock(
                    gp_zone="ZONE_3_RISK_CALENDAR_CASCADE",
                    one_line_clinical_action=action_ind,
                    alternatives=["Revisar interacciones con inductores potentes en Concomitant Pascal"],
                    passport_badge="DDI_INDUCER:STRONG",
                ),
                provenance_detail={
                    "enzymes": inducer_enzymes,
                    "ddi_sources": inducer_sources,
                    "phi_ddi": max_inducer_phi,
                    "eff_pheno": "UM_INDUCED",
                },
            )
        )
    return cells, hard_stops
