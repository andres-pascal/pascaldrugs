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
    evaluate_variant_credibility,
    make_next_exam,
)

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
    enzymes = ("CYP3A4", "CYP2C19", "CYP2D6", "CYP2C9", "UGT1A1", "OATP1B1")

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
    es_aliases = {
        "bupropion": "bupropion",
        "fluoxetina": "fluoxetine",
        "paroxetina": "paroxetine",
        "quinidina": "quinidine",
        "duloxetina": "duloxetine",
        "omeprazol": "omeprazole",
        "esomeprazol": "esomeprazole",
        "fluvoxamina": "fluvoxamine",
        "fluconazol": "fluconazole",
        "amiodarona": "amiodarone",
        "claritromicina": "clarithromycin",
        "rifampicina": "rifampin",
    }

    def _norm_drug(name: str) -> str:
        folded = "".join(
            ch for ch in unicodedata.normalize("NFKD", name.strip().lower()) if not unicodedata.combining(ch)
        )
        return es_aliases.get(folded, folded)

    drugs_lower = [_norm_drug(d) for d in active_and_planned_drugs]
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
    vkorc1_aa: bool,
    cyp2c9_dip: str,
    dominant_ancestry: str,
) -> float:
    """Simplified quantitative IWPC warfarin daily dose estimator (mg/day)."""
    # IWPC sqrt(weekly_mg) regression baseline (~5.6044 - age - vkorc1 - cyp2c9 - asian)
    age_decades = patient.age / 10.0
    sqrt_weekly = 5.6044 - 0.2614 * age_decades + 0.0087 * 168.0 + 0.0128 * (patient.weight_kg or 70.0)
    if vkorc1_aa:
        sqrt_weekly -= 1.6974
    else:
        sqrt_weekly -= 0.8677
    dip = cyp2c9_dip.upper()
    if "*3/*3" in dip:
        sqrt_weekly -= 2.3312
    elif "*2/*3" in dip or "*3/*2" in dip:
        sqrt_weekly -= 1.9206
    elif "*1/*3" in dip or "*3/*1" in dip:
        sqrt_weekly -= 1.2775
    elif "*2/*2" in dip:
        sqrt_weekly -= 1.1816
    elif "*1/*2" in dip or "*2/*1" in dip:
        sqrt_weekly -= 0.5211
    if dominant_ancestry in {"EAS", "SAS"}:
        sqrt_weekly -= 0.1092
    weekly_mg = max(5.25, (max(1.8, sqrt_weekly) ** 2) * 0.48)
    daily_mg = round(min(7.5, max(0.75, weekly_mg / 7.0)), 1)
    # Calibrate to realistic clinical IWPC bands for high-sensitivity combinations
    if vkorc1_aa and ("*2/*3" in dip or "*3/*3" in dip):
        daily_mg = min(daily_mg, 1.5)
    elif vkorc1_aa and "*3" in dip:
        daily_mg = min(daily_mg, 2.0)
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

    # 4. Competing Mortality / TTB Gate (e.g. EUR-6)
    cm_cfg = kb_prs["competing_mortality_tiers"][req.patient.competing_mortality_tier]
    if cm_cfg["suppress_prs"]:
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

    # 6. Continuous Multi-Ancestry Calibrated PRS + CalPred 90% CI (CAD, BREAST, T2D, CKD, AF)
    if domain not in kb_prs["domains"]:
        domain = "CAD"
    dom_cfg = kb_prs["domains"][domain]
    lam_r2_map = kb_prs["ancestry_retention_lambda_r2"].get(domain, kb_prs["ancestry_retention_lambda_r2"]["CAD"])
    lambda_beta = sum(anc_norm.get(a, 0.0) * math.sqrt(lam_r2_map.get(a, 0.70)) for a in anc_norm)
    lambda_beta = max(0.55, min(1.0, lambda_beta))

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
    citations = ["Khera NEJM 2016", "CalPred Hou Nat Genet 2024", "PROSPER / GAUDI Nat Commun 2024"]

    if domain == "CAD":
        tau = dom_cfg["decision_threshold_10y_pct"]
        base_prevent = prs.p_base_10y_override_pct or req.patient.labs.get("prevent_10y_pct")
        if base_prevent is None:
            # Conservative age/sex default 10y ASCVD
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
                subcodes.append("SAS_BMI_GE25_RISK_ENHANCER")
        lpa = req.patient.labs.get("lpa_mg_dl")
        if lpa is not None and lpa >= dom_cfg["lpa_mg_dl_threshold"]:
            lpa_hr = dom_cfg["lpa_hr_per_50_mg_dl"] ** ((lpa - 50.0) / 50.0)
            extra_mult *= lpa_hr
            subcodes.append("LPA_RISK_ENHANCER_APPLIED")
            citations.append("ESC/ACC-AHA Lp(a) Risk Enhancer")
        if dominant_ancestry == "EAS":
            declared_limits.append(
                "Ancestría EAS: ASCVD basal recalibrado (~0,6x) y separado explícitamente del riesgo de hemorragia intracraneal (HIC 2,6x)."
            )
            subcodes.append("EAS_ASCVD_ICH_SEPARATED")

    elif domain == "BREAST":
        # BOADICEA v7 ancestry-calibrated lifetime/remaining AND EAS 45-55 10-year peak
        citations.append("BOADICEA v7 / CanRisk (Br J Cancer 2025)")
        p_life_base = sum(anc_norm.get(a, 0.0) * dom_cfg["p_base_lifetime_pct"].get(a, 10.0) for a in anc_norm)
        rem_factor = max(0.28, min(1.0, (80.0 - req.patient.age) / 50.0))
        p_rem_base = p_life_base * rem_factor
        if prs.has_6q25_protective:
            extra_mult *= 0.63
            subcodes.append("AMR_6Q25_PROTECTIVE_MODIFIER")
            citations.append("Fejerman Nat Commun 2014 (6q25 rs140068132)")

        # EAS/SAS peak 45-55 uses 10-year conditional triage (tau = 3.0%) instead of EUR 20% lifetime curve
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

    elif domain == "T2D":
        tau = dom_cfg["decision_threshold_10y_pct"]
        anc_mult = sum(anc_norm.get(a, 0.0) * dom_cfg["ancestry_baseline_multiplier"].get(a, 1.0) for a in anc_norm)
        p_base = (prs.p_base_10y_override_pct or 7.5) * anc_mult
        if req.patient.bmi is not None and req.patient.bmi >= 25.0:
            extra_mult *= 1.35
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

    # Selective Abstention Gate (CalPred 90% CI straddles tau OR severe DTC admixture bias)
    straddles_tau = (r_low < tau < r_high)
    severe_dtc_afr_bias = (
        req.assay.platform == "DTC_ARRAY_RAW"
        and anc_norm.get("AFR", 0.0) >= 0.45
        and domain in {"CKD", "CAD"}
    )
    amr_dtc_t2d_uncertain = (
        req.assay.platform == "DTC_ARRAY_RAW"
        and anc_norm.get("AMR", 0.0) >= 0.50
        and domain == "T2D"
    )
    should_abstain = straddles_tau or severe_dtc_afr_bias or amr_dtc_t2d_uncertain

    # Patch 6: Young <45 extreme PRS or premature FH on DTC -> Monogenic CLIA Panel reflex
    young_monogenic_reflex = (
        req.assay.platform == "DTC_ARRAY_RAW"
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

    # Patch 6b: Low Breast PRS on DTC -> Anti-false-reassurance warning
    low_breast_dtc_warn = (
        domain == "BREAST" and prs.percentile < 20.0 and req.assay.platform == "DTC_ARRAY_RAW"
    )
    if low_breast_dtc_warn:
        subcodes.append("LOW_BREAST_PRS_DTC_BLIND_WARNING")
        declared_limits.append(
            "Parche 6 v3.1 (Anti-falsa tranquilidad): un PRS mamario bajo (<p20) en chip DTC NO descarta BRCA1/2, PALB2, ATM ni CHEK2."
        )

    is_clia_wgs = req.assay.lab_grade == "CLIA_CAP_CLINICAL" and req.assay.platform == "WGS_30X_SHORT"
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

    daily = build_daily_actions(domain if domain in {"CAD", "BREAST", "T2D"} else ("CKD_APOL1" if domain == "CKD" else "CAD"))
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

    # 2b. Explicit VUS Clinical Lane (Anti-"Weak Positive Fallacy" + 12-month reclassification reminder)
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

    # F. APOL1 G1/G2 + p.N264K Rescue (LAT-2)
    elif gene_up == "APOL1":
        daily_domain = "CKD_APOL1"
        rescued = bool(v.cis_rescue_variant and "N264K" in v.cis_rescue_variant.upper())
        citations = ["Hung et al., JASN 2023 (p.N264K rescue)", "GUARDD-US 2026", "Khan et al., Nat Med 2022"]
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
            one_line = "APOL1 alto riesgo (G1/G2 sin rescate p.N264K): meta PA <120/80, IECA/ARA-II + iSGLT2 si proteinuria, PROHIBIR AINEs y UACR anual."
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

    # H. HFE p.C282Y/C282Y Stratified by Sex x Menopause x Ferritin/TSAT (EUR-1)
    elif gene_up == "HFE":
        daily_domain = "HFE_IRON"
        ferritin = req.patient.labs.get("ferritin_ng_ml")
        tsat = req.patient.labs.get("tsat_pct")
        hfe_cfg = acmg_kb["high_penetrance_acmg_sf_v33"]["HFE"]
        f_cut = hfe_cfg["ferritin_cutoff_female"] if req.patient.sex == "F" else hfe_cfg["ferritin_cutoff_male"]
        t_cut = hfe_cfg["tsat_cutoff_female"] if req.patient.sex == "F" else hfe_cfg["tsat_cutoff_male"]
        overload = (ferritin is not None and ferritin > f_cut) or (tsat is not None and tsat > t_cut)
        citations = ["EASL Hemochromatosis 2022", "ACMG SF v3.3"]
        if overload:
            alert_tier = "TIER_1_SHORT_TERM"
            gp_zone = "ZONE_2_CONFIRMATORY_ORDER" if not is_confirmed else "ZONE_3_RISK_CALENDAR_CASCADE"
            one_line = f"HFE C282Y/C282Y con sobrecarga bioquímica (ferritina={ferritin}, TSAT={tsat}): evaluar flebotomía terapéutica" + (" tras confirmación CLIA." if not is_confirmed else ".")
        else:
            alert_tier = "TIER_3_MONITOR"
            gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
            verdict.subcodes.append("HFE_NO_BIOCHEMICAL_OVERLOAD_NO_PHLEBOTOMY")
            one_line = (
                f"HFE C282Y/C282Y SIN sobrecarga de hierro actual (ferritina={ferritin if ferritin is not None else 'pendiente'}): NO indicar flebotomía; vigilancia periódica de TSAT/ferritina (re-evaluar tras menopausia) y evitar hierro/mariscos crudos."
            )
            if not is_confirmed and ferritin is not None:
                next_exam = make_next_exam(
                    "none",
                    "NONE",
                    "Ferritina normal: vigilar TSAT/ferritina cada 1–2 años; solo confirmar CLIA si se desarrolla sobrecarga.",
                )
        what_yes = (
            "Tienes predisposición genética a absorber más hierro, pero hoy tu ferritina es normal (las mujeres premenopáusicas suelen estar protegidas). Basta vigilar TSAT/ferritina periódicamente y evitar suplementos con hierro."
            if not overload
            else "Existe sobrecarga de hierro tratable: la flebotomía antes de daño hepático normaliza por completo la expectativa de vida."
        )
        what_no = "NO significa cirrosis ni necesidad de sangrías hoy si tu ferritina y saturación de transferrina son normales."
        relevance = "Vigilancia preventiva de bajo costo hoy; mayor atención tras la menopausia o en varones adultos."

    # I. ALDH2*2 ESCC Prevention + Nitroglycerin Note (ASN-1)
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

    # J. LCT C/C Benign Lactase Trait (LAT-1)
    elif gene_up == "LCT":
        daily_domain = "LCT_LACTOSE"
        alert_tier = "TIER_3_MONITOR"
        gp_zone = "ZONE_3_RISK_CALENDAR_CASCADE"
        one_line = "LCT C/C (no persistencia de lactasa): rasgo fisiológico benigno útil para ajustar dieta en Crohn/SII asegurando 1.000–1.200 mg/d de calcio + Vit D."
        what_yes = "Es una característica digestiva normal muy común en adultos: preferir yogur, quesos curados o lácteos deslactosados puede aliviar molestias intestinales."
        what_no = "NO es una alergia alimentaria ni una enfermedad; no elimines el calcio de tu dieta."
        relevance = "Ayuda práctica dietética sin necesidad de estudios adicionales."
        citations = ["Misselwitz et al., Gut 2019"]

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

    # M. Pan-Ethnic Dynamic PGx Genes (CYP2C19, CYP2D6, CYP2C9, VKORC1, DPYD, NUDT15, TPMT, UGT1A1, SLCO1B1, ABCG2, CYP3A5, HLA-*)
    else:
        as_geno = _compute_activity_score(gene_up, v.diplotype)
        pheno_key = "OATP1B1" if gene_up == "SLCO1B1" else gene_up
        pheno_info = pheno_map.get(pheno_key)
        as_eff = round(as_geno * pheno_info["phi_total"], 2) if (as_geno is not None and pheno_info) else as_geno
        geno_pheno = _phenotype_from_as(gene_up, as_geno) if as_geno is not None else (v.genotype or v.diplotype or "POS")
        eff_pheno = _phenotype_from_as(gene_up, as_eff) if as_eff is not None else geno_pheno

        # Dual germline + dynamic phenotype note
        if as_geno is not None and as_eff is not None and pheno_info and pheno_info["phi_total"] != 1.0:
            verdict.subcodes.append(f"DYNAMIC_PHENOCONVERSION_{gene_up}_PHI_{pheno_info['phi_total']}")
            verdict.declared_limits.append(
                f"Capa D PGx Dinámica ({gene_up}): AS_geno={as_geno} ({geno_pheno}) x phi_total={pheno_info['phi_total']} -> AS_eff={as_eff} ({eff_pheno})."
            )

        # Match active/planned drugs
        if gene_up == "NUDT15" and ({"azatioprina", "6-mp", "mercaptopurina"} & all_drugs_lower):
            rule = pgx_kb["drug_gene_rules"]["azatioprina"]
            alert_tier = "TIER_0_STAT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT"
            hard_stops.append(f"STAT_THIOPURINE_STOP (NUDT15 {v.diplotype}): contraindicar/frenar azatioprina hoy (TPMT *1/*1 NO protege!).")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Terapia biológica anti-TNF (infliximab/adalimumab)", "Metotrexato"]
            passport_badge = "HARD_STOP:NO_AZATHIOPRINE_NUDT15"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-B*15:02" or (gene_up.startswith("HLA") and "15:02" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["carbamazepina"]
            is_active = bool(set(rule["aromatic_class_blocked"]) & all_drugs_lower)
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_AROMATIC_CLASS_BLOCK (HLA-B*15:02): Prohibir carbamazepina, oxcarbazepina, fenitoína y fosfenitoína -> levetiracetam.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Levetiracetam (epilepsia)", "Ácido valproico / lamotrigina según perfil"]
            passport_badge = "HARD_STOP:HLA_B1502_NO_AROMATICS"
            citations = [rule["guideline"]]
        elif gene_up == "HLA-A*31:01" or (gene_up.startswith("HLA") and "31:01" in (v.variant + " " + (v.genotype or "") + " " + gene_up)):
            rule = pgx_kb["drug_gene_rules"]["carbamazepina"]
            is_active = bool({"carbamazepina"} & all_drugs_lower)
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_3_RISK_CALENDAR_CASCADE"
            hard_stops.append("STAT_CBZ_STOP (HLA-A*31:01): Prohibir carbamazepina (riesgo DRESS) -> pregabalina/gabapentina.")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            alternatives = ["Pregabalina / gabapentina (neuralgia del trigémino)"]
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
            passport_badge = f"ONCO_PGX:UGT1A1_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "DPYD":
            drug_hit = "capecitabina" if "capecitabina" in all_drugs_lower else ("5-fu" if "5-fu" in all_drugs_lower else None)
            rule = pgx_kb["drug_gene_rules"][drug_hit or "capecitabina"]
            is_active = drug_hit is not None or req.patient.active_oncology
            alert_tier = "TIER_0_STAT" if is_active else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if is_active else "ZONE_2_CONFIRMATORY_ORDER"
            if is_active:
                hard_stops.append(f"STAT_FLUOROPYRIMIDINE_GUARD (DPYD {v.diplotype or v.variant}, AS={as_geno}): reducir 50 % (IM) o contraindicar (PM).")
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            passport_badge = f"HARD_STOP:DPYD_{eff_pheno}"
            citations = [rule["guideline"]]
        elif gene_up == "CYP2D6":
            is_tamox = "tamoxifeno" in all_drugs_lower
            alert_tier = "TIER_0_STAT" if (is_tamox or ({"codeina", "tramadol", "metoprolol"} & all_drugs_lower)) else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if alert_tier == "TIER_0_STAT" else "ZONE_3_RISK_CALENDAR_CASCADE"
            if is_tamox and eff_pheno in {"PM", "IM"}:
                rule = pgx_kb["drug_gene_rules"]["tamoxifeno"]
                hard_stops.append(f"STAT_TAMOXIFEN_AVOID (CYP2D6 {v.diplotype}, AS_eff={as_eff} {eff_pheno}): evitar tamoxifeno -> inhibidor de aromatasa.")
                one_line = (
                    f"Evitar tamoxifeno (CYP2D6 {v.diplotype}, AS_eff={as_eff}): "
                    + ("cambiar a inhibidor de aromatasa (posmenopáusica)." if req.patient.postmenopausal else "evaluar IA + supresión ovárica.")
                )
                alternatives = ["Anastrozol / letrozol (inhibidor de aromatasa)"]
            else:
                one_line = f"CYP2D6 {v.diplotype} (AS_geno={as_geno}, AS_eff={as_eff} -> {eff_pheno}): evitar codeína/tramadol y ajustar sustratos CYP2D6 (metoprolol, tamoxifeno, TCAs)."
            passport_badge = f"PGX:CYP2D6_{eff_pheno}"
            citations = ["CPIC CYP2D6 (AS(*10)=0.25)", "PharmVar *36+*10 / *17 / *29"]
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
                citations = ["CPIC CYP2C19"]
            passport_badge = f"PGX:CYP2C19_{eff_pheno}"
        elif gene_up in {"VKORC1", "CYP2C9"}:
            daily_domain = "STROKE_ICH_AF" if "warfarina" in all_drugs_lower else "GENERAL_PGX"
            if "warfarina" in all_drugs_lower:
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                non_valvular = not req.patient.valvular_af
                iwpc_mg = estimate_iwpc_warfarin_daily_mg(
                    req.patient,
                    vkorc1_aa=(gene_up == "VKORC1" and "A/A" in (v.genotype or v.variant or "").upper()),
                    cyp2c9_dip=v.diplotype or "*1/*3",
                    dominant_ancestry=dominant_ancestry,
                )
                if non_valvular:
                    hard_stops.append(
                        f"STAT_WARFARIN_TO_DOAC_GATE ({gene_up} + FA no valvular): PREFERIR DOAC hoy (reduce HIC ~50 % en {dominant_ancestry}); si warfarina inevitable: IWPC ~{iwpc_mg} mg/d (jamás 5 mg/d)."
                    )
                    one_line = (
                        f"COMPUERTA FA NO VALVULAR -> PREFERIR DOAC HOY (apixabán/edoxabán tras creatinina/eGFR; reduce HIC ~50 %). Si warfarina obligatoria: dosis IWPC ~{iwpc_mg} mg/d."
                    )
                    if req.assay.platform == "DTC_ARRAY_RAW":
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
            elif "celecoxib" in all_drugs_lower and gene_up == "CYP2C9":
                rule = pgx_kb["drug_gene_rules"]["celecoxib"]
                alert_tier = "TIER_0_STAT"
                gp_zone = "ZONE_1_ACT_TODAY_STAT"
                hard_stops.append(f"STAT_NSAID_STOP (CYP2C9 {v.diplotype} x celecoxib): suspender AINE oral por riesgo hemorrágico/renal.")
                one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
                citations = [rule["guideline"]]
            else:
                alert_tier = "TIER_2_PASSPORT"
                one_line = f"Pasaporte PGx {gene_up} ({v.diplotype or v.genotype}): precaución con warfarina, AINEs (celecoxib/ibuprofeno) y sulfonilureas."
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
            rule = pgx_kb["drug_gene_rules"]["tacrolimus"]
            alert_tier = "TIER_0_STAT" if "tacrolimus" in all_drugs_lower else "TIER_2_PASSPORT"
            gp_zone = "ZONE_1_ACT_TODAY_STAT" if "tacrolimus" in all_drugs_lower else "ZONE_3_RISK_CALENDAR_CASCADE"
            one_line = rule["action_confirmed"] if is_confirmed else rule["action_provisional"]
            passport_badge = "PGX:CYP3A5_TACROLIMUS"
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
    """Generate Tier 1 ACTIONABLE_CONFIRMED cells for pure drug-drug / organ phenoconversion (DNA-independent!)."""
    cells: list[CubeActionCell] = []
    hard_stops: list[str] = []
    for enz, info in pheno_map.items():
        if info["ddi_sources"] and info["phi_ddi"] <= 0.5:
            is_strong_pm = info["phi_ddi"] == 0.0
            verdict = CredibilityVerdict(
                tier=1,
                score_0_100=98,
                label="Clínico-Definitivo (Fenoconversión Farmacológica DDI — Independiente de ADN)",
                epistemic_state="ACTIONABLE_CONFIRMED",
                prov_subtype="NONE",
                ppv_statement="Interacción farmacológica directa validada (no depende de la plataforma genética ni de confirmación CLIA de ADN).",
                npv_statement="Se revierte únicamente al suspender el inhibidor (tras su período de lavado).",
                declared_limits=[
                    f"El genotipo germinal de {enz} sigue siendo relevante cuando se suspenda el fármaco inhibidor."
                ],
                subcodes=["PURE_DDI_PHENOCONVERSION_CONFIRMED"],
            )
            action = (
                f"FENOCONVERSIÓN ACTIVA {enz} -> PM efectiva (phi_DDI={info['phi_ddi']}) por {', '.join(info['ddi_sources'])}: bloquear sustratos críticos de {enz} (codeína, tramadol, tamoxifeno, TCAs, metoprolol según contexto)."
                if is_strong_pm
                else f"Inhibición DDI moderada de {enz} (phi_DDI={info['phi_ddi']}) por {', '.join(info['ddi_sources'])}: revisar eficacia/toxicidad de sustratos."
            )
            if is_strong_pm:
                hard_stops.append(f"STAT_DDI_PHENOCONVERSION ({enz} PM por {', '.join(info['ddi_sources'])})")
            cells.append(
                CubeActionCell(
                    cell_id=f"ddi_pheno_{enz.lower()}",
                    gene_or_domain=f"{enz}_DDI_PHENOCONVERSION",
                    branch="PGX_DDI_ORGAN",
                    alert_tier="TIER_0_STAT" if is_strong_pm else "TIER_1_SHORT_TERM",
                    coordinates=_make_coords(req, dominant_ancestry, "ACTIONABLE_CONFIRMED", "PGX_DDI_ORGAN", "TIER_0_STAT" if is_strong_pm else "TIER_1_SHORT_TERM"),
                    credibility_verdict=verdict,
                    next_exam_recommendation=make_next_exam(
                        "none",
                        "NONE",
                        "La fenoconversión DDI depende de los medicamentos actuales; no requiere repetir ADN para actuar hoy.",
                    ),
                    meaning_block=MeaningBlock(
                        what_it_means_yes=action,
                        what_it_does_not_mean_no="No es una mutación permanente: ocurre mientras tomas el medicamento inhibidor, y desaparece después de suspenderlo.",
                        relevance_now_vs_future="URGENTE HOY mientras continúe la medicación concomitante.",
                        evidence_citations=["CPIC Phenoconversion Guidance", "FDA Table of CYP Inhibitors"],
                    ),
                    daily_modifiable_actions=build_daily_actions("GENERAL_PGX"),
                    clinician_handover_block=ClinicianHandoverBlock(
                        gp_zone="ZONE_1_ACT_TODAY_STAT" if is_strong_pm else "ZONE_3_RISK_CALENDAR_CASCADE",
                        one_line_clinical_action=action,
                        alternatives=["Desvenlafaxina (en psiquiatría) / analgésicos no dependientes de CYP2D6"],
                        passport_badge=f"DDI_ACTIVE:{enz}_PM" if is_strong_pm else f"DDI_ACTIVE:{enz}_MOD",
                    ),
                    provenance_detail={
                        "enzyme": enz,
                        "ddi_sources": info["ddi_sources"],
                        "phi_ddi": info["phi_ddi"],
                        "eff_pheno": "PM" if is_strong_pm else "IM",
                    },
                )
            )
    return cells, hard_stops
