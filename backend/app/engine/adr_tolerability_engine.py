"""7-Cluster Additive RAM & Clinical Tolerability Engine (v2.50.0 · Clean-Room · No-SaMD · 0% PHI).

Evaluates 100% of the 1,171-INN catalog completely offline (<1 ms) across 7 additive mechanistic
adverse-reaction clusters using curated pharmacological sources (`PD_RISK_TAGS`, `ACB_SCORE_BY_INN`,
`SEDATIVE_BURDEN_INNS`, `GERIATRIC_ALERTS_ES`, `DrugMechanisticTensor`) — strictly NEVER using raw
FAERS report totals or `serious_reports_pct` (immune to prescription-volume & Weber biases!).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Sequence

from app.data.cyp_phenoconversion import GERIATRIC_ALERTS_ES, PD_RISK_TAGS
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS
from app.data.mechanistic_tensor import get_mechanistic_tensor_index
from app.data.smpc_regulatory_and_tolerability import get_smpc_tolerability_profile
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN, SEDATIVE_BURDEN_INNS
from app.schemas import AdrClusterBandItem, AdrTolerabilityClusterProfile, PatientProfileInput

AdrClusterId = Literal[
    "anticholinergic_cognitive_falls",
    "sedation_driving",
    "gi_mucosal_intolerance",
    "bleeding_bruising",
    "orthostasis_hypotension",
    "myopathy_neuropathy_tendon",
    "myelosuppression_scar",
]

_GI_INTOLERANCE_INNS: frozenset[str] = frozenset(
    {
        "metformin", "alendronate", "risedronate", "ibandronate", "ferrous sulfate",
        "potassium chloride", "doxycycline", "erythromycin", "azithromycin",
        "amoxicillin", "colchicine", "mycophenolate", "semaglutide", "liraglutide", "tirzepatide",
    }
)
_ORTHOSTASIS_INNS: frozenset[str] = frozenset(
    {
        "doxazosin", "prazosin", "terazosin", "tamsulosin", "alfuzosin", "silodosin",
        "trazodone", "quetiapine", "chlorpromazine", "amitriptyline", "nortriptyline",
        "clomipramine", "imipramine", "isosorbide mononitrate", "isosorbide dinitrate",
        "nitroglycerin", "hydralazine", "carvedilol", "labetalol", "clonidine", "levodopa",
    }
)
_MYOPATHY_NEURO_TENDON_INNS: frozenset[str] = frozenset(
    {
        "simvastatin", "atorvastatin", "rosuvastatin", "pravastatin", "fluvastatin", "lovastatin", "pitavastatin",
        "gemfibrozil", "fenofibrate", "bezafibrate", "colchicine", "daptomycin",
        "ciprofloxacin", "levofloxacin", "moxifloxacin", "ofloxacin", "norfloxacin",
        "linezolid", "isoniazid", "metronidazole", "nitrofurantoin", "amiodarone", "vincristine", "paclitaxel",
    }
)
_SCAR_HIGH_ALERT_INNS: frozenset[str] = frozenset(
    {
        "allopurinol", "carbamazepine", "oxcarbazepine", "phenytoin", "lamotrigine",
        "phenobarbital", "sulfamethoxazole", "nevirapine", "abacavir", "clozapine",
        "methotrexate", "azathioprine", "mercaptopurine", "metamizole",
    }
)

_CLUSTER_LABELS_ES: dict[AdrClusterId, str] = {
    "anticholinergic_cognitive_falls": "Anticolinérgico, cognición y caídas",
    "sedation_driving": "Sedación, somnolencia y conducción",
    "gi_mucosal_intolerance": "Intolerancia GI y mucosa gástrica",
    "bleeding_bruising": "Sangrado y equimosis",
    "orthostasis_hypotension": "Ortostasis, mareo e hipotensión",
    "myopathy_neuropathy_tendon": "Miopatía, neuropatía y tendón",
    "myelosuppression_scar": "Mielosupresión y reacciones cutáneas graves (SCAR)",
}


@dataclass(frozen=True)
class _DrugClusterContributions:
    weights: dict[AdrClusterId, float]
    is_beers_geriatric: bool
    is_nti: bool
    acb_score: int
    is_sedative: bool


def _drug_cluster_profile(inn_en: str) -> _DrugClusterContributions:
    inn = (inn_en or "").strip().lower()
    tags = PD_RISK_TAGS.get(inn, set())
    t = get_mechanistic_tensor_index().get(inn)
    acb = int(ACB_SCORE_BY_INN.get(inn, 0))
    sed = bool(inn in SEDATIVE_BURDEN_INNS or "cns_depression" in tags)
    beers = bool(inn in GERIATRIC_ALERTS_ES)
    nti = bool(t and t.nti_score >= 0.70)

    w: dict[AdrClusterId, float] = {}

    # 1. Anticholinergic / cognitive / falls
    ac_w = 0.0
    if acb >= 3:
        ac_w += 1.0
    elif acb == 2:
        ac_w += 0.7
    elif acb == 1 or "anticholinergic" in tags:
        ac_w += 0.35
    if "fall_risk" in tags:
        ac_w += 0.35
    if ac_w > 0:
        w["anticholinergic_cognitive_falls"] = min(1.2, ac_w)

    # 2. Sedation / driving
    if sed:
        w["sedation_driving"] = 0.75 if inn in SEDATIVE_BURDEN_INNS else 0.50

    # 3. GI mucosal / intolerance
    gi_w = 0.0
    if inn in SYSTEMIC_NSAIDS or "gi_bleed" in tags:
        gi_w += 0.80
    elif inn in _GI_INTOLERANCE_INNS:
        gi_w += 0.40
    if gi_w > 0:
        w["gi_mucosal_intolerance"] = min(1.0, gi_w)

    # 4. Bleeding / bruising
    bl_w = 0.0
    if "anticoagulant" in tags:
        bl_w += 0.85
    elif "bleeding_risk" in tags or "antiplatelet" in tags:
        bl_w += 0.55
    elif t and t.phi_pd.get("bleeding", 0.0) >= 0.45:
        bl_w += 0.45
    if bl_w > 0:
        w["bleeding_bruising"] = min(1.0, bl_w)

    # 5. Orthostasis / hypotension
    ort_w = 0.0
    if inn in _ORTHOSTASIS_INNS:
        ort_w += 0.65
    elif "hypotension" in tags or (t and t.phi_pd.get("bp", 0.0) <= -0.55):
        ort_w += 0.40
    if ort_w > 0:
        w["orthostasis_hypotension"] = min(1.0, ort_w)

    # 6. Myopathy / neuropathy / tendon
    if "myopathy_risk" in tags or inn in _MYOPATHY_NEURO_TENDON_INNS:
        w["myopathy_neuropathy_tendon"] = 0.65 if "myopathy_risk" in tags else 0.45

    # 7. Myelosuppression / SCAR
    ms_w = 0.0
    if "myelosuppression" in tags or "agranulocytosis_risk" in tags:
        ms_w += 0.85
    if inn in _SCAR_HIGH_ALERT_INNS:
        ms_w = max(ms_w, 0.55)
    if ms_w > 0:
        w["myelosuppression_scar"] = min(1.0, ms_w)

    return _DrugClusterContributions(
        weights=w,
        is_beers_geriatric=beers,
        is_nti=nti,
        acb_score=acb,
        is_sedative=sed,
    )


def evaluate_adr_tolerability_clusters(
    inns: Sequence[str],
    profile: PatientProfileInput | None = None,
) -> AdrTolerabilityClusterProfile:
    """Evaluate 7 additive mechanistic RAM clusters across any regimen (strictly categorical · No-SaMD)."""
    is_older = bool(profile and profile.age_band in ("65-79", "80+"))
    clean_inns = list(dict.fromkeys((i or "").strip().lower() for i in inns if (i or "").strip()))

    totals: dict[AdrClusterId, float] = {cid: 0.0 for cid in _CLUSTER_LABELS_ES}
    drugs_by_cid: dict[AdrClusterId, list[str]] = {cid: [] for cid in _CLUSTER_LABELS_ES}
    reg_flags: list[str] = []
    beers_count = 0
    nti_count = 0

    for inn in clean_inns:
        c = _drug_cluster_profile(inn)
        entry = DRUG_BY_INN_EN.get(inn)
        disp = entry.inn_es.split(" (")[0].strip() if entry else inn.title()
        if c.is_beers_geriatric and is_older:
            beers_count += 1
        if c.is_nti:
            nti_count += 1
        for cid, wt in c.weights.items():
            eff_wt = wt * (1.25 if (is_older and cid in ("anticholinergic_cognitive_falls", "sedation_driving", "orthostasis_hypotension")) else 1.0)
            totals[cid] += eff_wt
            drugs_by_cid[cid].append(disp)

    items: list[AdrClusterBandItem] = []
    elevated_n = 0
    moderate_n = 0
    for cid, label in _CLUSTER_LABELS_ES.items():
        val = totals[cid]
        contribs = drugs_by_cid[cid]
        if val >= 1.25 or len(contribs) >= 3:
            band: Literal["bajo", "moderado", "elevado"] = "elevado"
            elevated_n += 1
        elif val >= 0.65 or len(contribs) == 2:
            band = "moderado"
            moderate_n += 1
        else:
            band = "bajo"
        items.append(
            AdrClusterBandItem(
                cluster_id=cid,
                label_es=label,
                band=band,
                contributing_drugs_es=contribs[:6],
            )
        )

    if nti_count > 0:
        reg_flags.append(f"{nti_count} fármaco(s) de margen terapéutico estrecho (NTI)")
    if beers_count > 0:
        reg_flags.append(f"{beers_count} fármaco(s) con cautela geriátrica Beers/STOPP")

    if elevated_n > 0:
        overall = f"Tolerabilidad RAM: {elevated_n} clúster(es) elevado(s) · revisar carga acumulativa"
    elif moderate_n > 0:
        overall = f"Tolerabilidad RAM: {moderate_n} clúster(es) moderado(s) · perfil manejable con seguimiento"
    else:
        overall = "Tolerabilidad RAM: carga baja en los 7 clústeres mecanísticos"

    return AdrTolerabilityClusterProfile(
        clusters=items,
        elevated_cluster_count=elevated_n,
        moderate_cluster_count=moderate_n,
        overall_tolerability_band_es=overall,
        regulatory_flags_es=reg_flags,
    )


def compute_candidate_ram_hazard(
    candidate_inn: str | None,
    *,
    is_older: bool = False,
    acb_after: int = 0,
    acb_before: int = 0,
) -> tuple[float, list[str]]:
    """Internal normalized RAM burden for `BapHazardVector.h_ram` + transparent No-SaMD advantage tags."""
    if not candidate_inn:
        return (0.08, [])
    c = _drug_cluster_profile(candidate_inn)
    tags: list[str] = []

    raw_sum = sum(c.weights.values())
    h_ram = min(0.85, raw_sum * 0.22)
    if c.acb_score >= 2:
        h_ram += 0.24 if is_older else 0.14
    elif c.acb_score == 1:
        h_ram += 0.08 if is_older else 0.04
    if c.is_sedative:
        h_ram += 0.16 if is_older else 0.08
    if c.is_beers_geriatric and is_older:
        h_ram += 0.22
    if acb_after < acb_before:
        h_ram = max(0.0, h_ram - 0.10 * min(3, acb_before - acb_after))

    # Bounded SmPC §4.8 / FDA SPL §6 intra-family tolerability D4 tie-breaker (NEVER overrides Aubin G1–G5 or D1–D3!)
    smpc_tol = get_smpc_tolerability_profile(candidate_inn)
    if smpc_tol is not None:
        if smpc_tol.tier == "favorable":
            h_ram = max(0.0, h_ram - 0.04)
        elif smpc_tol.tier == "caution":
            h_ram += 0.05

    if c.acb_score == 0 and not c.is_sedative:
        tags.append("ACB 0 · sin sedación")
    elif acb_after < acb_before:
        tags.append(f"Reduce carga ACB ({acb_before}→{acb_after})")
    if is_older and not c.is_beers_geriatric:
        tags.append("Sin alerta Beers geriátrica")
    if not c.weights.get("gi_mucosal_intolerance") and not c.weights.get("bleeding_bruising"):
        tags.append("Baja carga GI/sangrado")

    return (round(max(0.0, min(1.2, h_ram)), 4), tags[:2])
