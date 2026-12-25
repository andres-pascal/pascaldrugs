"""Layer 3: Stratified Pharmacovigilance (OpenFDA FAERS + Rx Labels + AEMPS CIMA + Age/Pregnancy/Lactation/Organ Clinical Rules)."""

import asyncio

from app.clients.cima import fetch_cima_drug_reference
from app.clients.http_cache import FetchStatus
from app.clients.openfda import (
    fetch_faers_profile,
    fetch_openfda_label,
    is_indication_confounded_meddra_pt,
)
from app.data.smpc_regulatory_and_tolerability import get_offline_regulatory_baseline
from app.data.cyp_phenoconversion import (
    GERIATRIC_ALERTS_ES,
    HEPATIC_ALERTS_ES,
    LACTATION_ALERTS_ES,
    PEDIATRIC_ALERTS_ES,
    PREGNANCY_ADJUSTMENT_NOTES_ES,
    PREGNANCY_ALERTS_ES,
    RENAL_ALERTS_ES,
)
from app.db import async_cube_get_cima, async_cube_get_faers

# Curated offline driving-impairment pictogram list (mirrors AEMPS CIMA driving triangle!)
_DRIVING_WARNING_INNS = {
    "diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam",
    "lormetazepam", "clorazepate", "clotiazepam", "clobazam",
    "zolpidem", "zopiclone", "tramadol", "codeine", "morphine", "oxycodone",
    "fentanyl", "tapentadol", "buprenorphine", "hydrocodone",
    "pregabalin", "gabapentin", "amitriptyline",
    "quetiapine", "olanzapine", "clozapine", "haloperidol", "risperidone",
    "levomepromazine", "chlorpromazine", "brexpiprazole",
    "chlorpheniramine", "dexchlorpheniramine", "doxylamine", "diphenhydramine",
    "cyclobenzaprine", "pridinol", "methocarbamol", "thiocolchicoside",
    "mirtazapine", "trazodone", "hydroxyzine", "tizanidine",
    "baclofen", "oxybutynin",
}

# Reassuring lactation compatibility notes (e-lactancia / LactMed) so breastfeeding mothers
# get calm clarity on safe drugs alongside explicit contraindications!
_LACTATION_COMPATIBLE_NOTES_ES: dict[str, str] = {
    "sertraline": "Compatible con la lactancia (e-lactancia / LactMed: antidepresivo ISRS de elección durante la lactancia materna, paso a leche mínimo).",
    "amoxicillin": "Compatible con la lactancia materna (e-lactancia / LactMed: riesgo muy bajo; vigilar ocasionalmente deposiciones blandas en el bebé).",
    "clavulanic acid": "Compatible con la lactancia materna junto a amoxicilina (e-lactancia / LactMed: riesgo muy bajo).",
    "acetaminophen": "Compatible con la lactancia materna (analgésico/antipirético de elección a dosis habituales).",
    "ibuprofen": "Compatible con la lactancia materna (AINE de elección en lactancia por paso mínimo a la leche).",
    "levothyroxine": "Compatible y necesaria durante la lactancia materna (mantener controles de TSH posparto).",
    "labetalol": "Compatible con la lactancia materna (betabloqueante de primera línea en hipertensión posparto).",
    "omeprazole": "Compatible con la lactancia materna (paso mínimo a la leche; riesgo muy bajo).",
    "pantoprazole": "Compatible con la lactancia materna (paso mínimo a la leche; riesgo muy bajo).",
    "loratadine": "Compatible con la lactancia materna (antihistamínico no sedante de elección).",
    "cetirizine": "Compatible con la lactancia materna (antihistamínico no sedante compatible).",
    "salbutamol": "Compatible con la lactancia materna (absorción sistémica inhalada mínima).",
}

_PEDIATRIC_SAFE_GUIDANCE_ES: dict[str, str] = {
    "acetaminophen": "Antipirético/analgésico pediátrico de primera línea: calcular SIEMPRE la dosis en mg/kg (10–15 mg/kg/dosis c/6–8 h) y medir con jeringa en mL según la concentración exacta del frasco.",
    "ibuprofen": "Apto solo en mayores de 6 meses y bien hidratados: calcular SIEMPRE en mg/kg (5–10 mg/kg/dosis c/6–8 h) con jeringa en mL; evitar si hay deshidratación, vómitos intensos o varicela.",
}
from app.data.national_portals import build_official_drug_lookup_url
from app.schemas import (
    DrugPharmacovigilance,
    FaersReactionSignal,
    NormalizedDrug,
    PatientProfileInput,
)

# High-frequency ES/LATAM active ingredients absent from US FDA labels -> query AEMPS CIMA Spanish official data
_NON_FDA_HISPANIC_DRUGS = {
    "acenocoumarol", "metamizole", "dexketoprofen", "gliclazide", "domperidone",
    "pargeverine", "lysine clonixinate", "bilastine", "zopiclone", "bromazepam",
    "vildagliptin", "nimesulide",
}


async def analyze_drug_pharmacovigilance(
    drug: NormalizedDrug,
    profile: PatientProfileInput,
    use_live: bool = True,
    prefetched_cube: tuple[dict | None, dict | None, dict | None] | None = None,
) -> tuple[DrugPharmacovigilance, FetchStatus, FetchStatus]:
    """Return (pv_model, faers_status, label_status). Offline-first: reads Curated Knowledge Cube before any live API."""
    is_pediatric = profile.age_band == "0-17"
    # 1. Instant offline lookup from Curated Knowledge Cube (0 network blocking, <5 ms!)
    # NEVER leak adult-only global_adult FAERS snapshots into pediatric (<18) patients!
    if prefetched_cube is not None:
        cube_faers, cube_label, cube_cima = prefetched_cube
        if is_pediatric:
            cube_faers = None
    else:
        cube_faers_task = (
            asyncio.sleep(0, result=None)
            if is_pediatric
            else async_cube_get_faers(drug.inn_en, "global_adult")
        )
        cube_faers, cube_label, cube_cima = await asyncio.gather(
            cube_faers_task,
            async_cube_get_faers(drug.inn_en, "label"),
            async_cube_get_cima(drug.inn_en),
        )

    should_query_cima = use_live and not cube_cima and (
        profile.country_iso2.upper() == "ES" or drug.inn_en in _NON_FDA_HISPANIC_DRUGS
    )

    def _sanitize_cube_faers(raw_cube: dict) -> dict:
        copied = dict(raw_cube)
        copied["data_source"] = "openfda_cached"
        # Ensure offline Cube snapshots NEVER display a stale country label (e.g., "Chile") to another country!
        copied["scope_used"] = "global"
        copied["local_country_reports"] = None
        copied["foreign_reporting_bias_note_es"] = None
        lbl = str(copied.get("scope_label_es") or "")
        if "global" not in lbl.lower() or "chile" in lbl.lower():
            copied["scope_label_es"] = "OpenFDA FAERS global (adultos · Cubo Curado)"
        return copied

    async def _resolve_faers():
        if not use_live and cube_faers:
            return _sanitize_cube_faers(cube_faers), "offline"
        if use_live:
            live_f, st = await fetch_faers_profile(
                inn_en=drug.inn_en,
                age_band=profile.age_band,
                country_iso2=profile.country_iso2,
                sex=profile.sex,
                use_live=True,
            )
            if live_f:
                return live_f, st
            if cube_faers:
                return _sanitize_cube_faers(cube_faers), "cache"
            return None, st
        return None, "offline"

    async def _resolve_label():
        if cube_label and not use_live:
            return cube_label, "offline"
        if use_live:
            live_l, st = await fetch_openfda_label(drug.inn_en, use_live=True)
            if live_l:
                return live_l, st
            if cube_label:
                return cube_label, "cache"
            return None, st
        return None, "offline"

    async def _resolve_cima():
        if cube_cima:
            return cube_cima, "offline" if not use_live else "cache"
        if not should_query_cima:
            return None, "offline"
        return await fetch_cima_drug_reference(drug.inn_es, use_live=use_live)

    (faers_data, faers_status), (label_data, label_status), (cima_data, _cima_status) = await asyncio.gather(
        _resolve_faers(),
        _resolve_label(),
        _resolve_cima(),
    )

    age_alerts: list[str] = []
    regulatory_english_notes: list[str] = []

    if profile.age_band in ("65-79", "80+"):
        curated_ger = GERIATRIC_ALERTS_ES.get(drug.inn_en)
        if curated_ger:
            age_alerts.append(curated_ger)
        elif label_data and label_data.get("geriatric_use_excerpt"):
            regulatory_english_notes.append(
                f"Geriatric Use (FDA SPL — texto en inglés): {label_data['geriatric_use_excerpt']}"
            )
    elif profile.age_band == "0-17":
        curated_ped = PEDIATRIC_ALERTS_ES.get(drug.inn_en)
        if curated_ped:
            if profile.pediatric_sub_band in ("0-2", "3-5") and drug.inn_en in (
                "chlorpheniramine", "dexchlorpheniramine", "diphenhydramine",
                "phenylephrine", "pseudoephedrine", "dextromethorphan", "doxylamine", "codeine",
            ):
                age_alerts.append(
                    f"ALERTA LACTANTE/PREESCOLAR ({profile.pediatric_sub_band} años): CONTRAINDICADO — {curated_ped}"
                )
            else:
                age_alerts.append(curated_ped)
        elif drug.inn_en in _PEDIATRIC_SAFE_GUIDANCE_ES:
            age_alerts.append(_PEDIATRIC_SAFE_GUIDANCE_ES[drug.inn_en])
        elif label_data and label_data.get("pediatric_use_excerpt"):
            regulatory_english_notes.append(
                f"Pediatric Use (FDA SPL — texto en inglés): {label_data['pediatric_use_excerpt']}"
            )

    # Separated Pregnancy vs Lactation — defensively unwrap tuple values if any & include compatible notes!
    def _unwrap_alert(val: object) -> str | None:
        if isinstance(val, tuple) and len(val) >= 2:
            return str(val[1])
        return str(val) if isinstance(val, str) and val.strip() else None

    _T3_CONTRA_NSAIDS = {
        "ibuprofen", "naproxen", "diclofenac", "ketorolac", "celecoxib",
        "meloxicam", "etoricoxib", "dexketoprofen", "ketoprofen",
        "metamizole", "indomethacin", "piroxicam",
    }
    _T2_T3_TETRACYCLINES = {"doxycycline", "tetracycline", "minocycline"}
    _T2_T3_RAAS = {
        "enalapril", "lisinopril", "ramipril", "perindopril", "captopril",
        "losartan", "valsartan", "telmisartan", "candesartan", "olmesartan",
        "irbesartan", "sacubitril/valsartan",
    }
    _T1_TERATOGEN_HIGH = {
        "valproic acid", "isotretinoin", "methotrexate", "mycophenolate",
        "warfarin", "acenocoumarol", "carbamazepine", "phenytoin",
        "fluconazole", "trimethoprim", "paroxetine", "topiramate",
    }

    pregnancy_alert: str | None = None
    if profile.pregnant:
        base_preg = _unwrap_alert(
            PREGNANCY_ALERTS_ES.get(drug.inn_en) or PREGNANCY_ADJUSTMENT_NOTES_ES.get(drug.inn_en)
        )
        tri = getattr(profile, "pregnancy_trimester", "unspecified") or "unspecified"
        inn_low = drug.inn_en.lower()
        tri_prefix: str | None = None
        if tri == "t3" and inn_low in _T3_CONTRA_NSAIDS:
            tri_prefix = (
                "CONTRAINDICADO EN 3.er TRIMESTRE (T3 · ≥28–30 sem): alto riesgo de cierre prematuro del "
                "conducto arterioso fetal, hipertensión pulmonar neonatal y oligohidramnios (FDA/EMA)."
            )
        elif tri in ("t2", "t3") and inn_low in _T2_T3_TETRACYCLINES:
            tri_prefix = (
                "CONTRAINDICADO EN 2.º–3.er TRIMESTRE (T2–T3 · ≥16 sem): riesgo de tinción dental permanente "
                "y alteración del depósito óseo fetal."
            )
        elif tri == "t1" and inn_low in ("methimazole", "carbimazole"):
            tri_prefix = (
                "1.er TRIMESTRE (T1 · organogénesis): evitar metimazol/carbimazol por riesgo de embriopatía "
                "tiroidea; guías ATA/ACOG prefieren propiltiouracilo (PTU) en T1 y cambio a metimazol en T2–T3."
            )
        elif tri in ("t2", "t3") and inn_low == "propylthiouracil":
            tri_prefix = (
                "2.º–3.er TRIMESTRE (T2–T3): completado T1, las guías ATA/ACOG recomiendan valorar transición "
                "de PTU a metimazol para reducir el riesgo de hepatotoxicidad materna grave."
            )
        elif tri in ("t2", "t3") and inn_low in _T2_T3_RAAS:
            tri_prefix = (
                "CONTRAINDICADO EN 2.º–3.er TRIMESTRE (T2–T3 · FDA Boxed Warning): fetotoxicidad renal grave, "
                "oligohidramnios, anuria neonatal e hipoplasia pulmonar."
            )
        elif tri == "t1" and inn_low in _T1_TERATOGEN_HIGH:
            tri_prefix = (
                "1.er TRIMESTRE (T1 · periodo crítico de organogénesis): riesgo teratogénico máximo; "
                "requiere valoración obstétrica/especialista urgente."
            )
        if tri_prefix:
            pregnancy_alert = f"{tri_prefix} — {base_preg}" if base_preg else tri_prefix
        else:
            pregnancy_alert = base_preg
        if not pregnancy_alert and label_data and label_data.get("pregnancy_excerpt"):
            regulatory_english_notes.append(
                f"Pregnancy (FDA SPL — texto en inglés): {label_data['pregnancy_excerpt']}"
            )

    lactation_alert: str | None = None
    if profile.lactating:
        lactation_alert = _unwrap_alert(
            LACTATION_ALERTS_ES.get(drug.inn_en) or _LACTATION_COMPATIBLE_NOTES_ES.get(drug.inn_en)
        )

    # Organ function (Renal / Hepatic) alerts
    organ_alerts: list[str] = []
    if profile.has_known_ckd:
        r_dict = RENAL_ALERTS_ES.get(drug.inn_en, {})
        renal_msg = r_dict.get(profile.renal_status) or (
            r_dict.get("moderate_ckd") if profile.renal_status == "severe_ckd" else None
        )
        if renal_msg:
            organ_alerts.append(f"Función renal: {renal_msg}")
    if profile.hepatic_status == "impaired":
        hep_msg = HEPATIC_ALERTS_ES.get(drug.inn_en)
        if hep_msg:
            organ_alerts.append(f"Función hepática: {hep_msg}")

    top_reactions: list[FaersReactionSignal] = []
    scope_used = "unavailable"
    scope_label = (
        "OpenFDA FAERS no disponible temporalmente (límite de cuota o tiempo agotado)"
        if faers_status in ("rate_limited", "timeout", "error")
        else "Datos FAERS en vivo no consultados (modo offline o sin reportes suficientes)"
    )
    local_country_reports: int | None = None
    total_reports = 0
    serious_pct = None
    foreign_bias_note = None
    data_source = "curated_fallback"

    if faers_data:
        scope_used = faers_data["scope_used"]
        scope_label = faers_data["scope_label_es"]
        local_country_reports = faers_data.get("local_country_reports")
        total_reports = int(faers_data["total_reports_in_scope"])
        serious_pct = faers_data.get("serious_reports_pct")
        foreign_bias_note = faers_data.get("foreign_reporting_bias_note_es")
        data_source = faers_data.get("data_source", "openfda_live")
        top_reactions = [
            FaersReactionSignal(**item)
            for item in faers_data.get("top_reactions", [])
            if not is_indication_confounded_meddra_pt(drug.inn_en, str(item.get("term_meddra", "")))
        ]

    offline_reg = get_offline_regulatory_baseline(drug.inn_en)
    cube_boxed = bool(label_data and label_data.get("boxed_warning_present"))
    boxed_present = cube_boxed or offline_reg.boxed_warning_present
    boxed_excerpt = (
        (label_data.get("boxed_warning_excerpt") if label_data else None)
        or offline_reg.boxed_warning_summary_es
    )
    label_inter_excerpt = label_data.get("drug_interactions_excerpt") if label_data else None
    adverse_rx_excerpt = label_data.get("adverse_reactions_excerpt") if label_data else None

    is_spain = profile.country_iso2.upper() == "ES"
    official_label_es, official_url = build_official_drug_lookup_url(
        profile.country_iso2, drug.inn_es, drug.inn_en
    )
    cima_prospecto_url = cima_data.get("prospecto_url") if isinstance(cima_data, dict) else None
    cima_ficha_url = cima_data.get("ficha_tecnica_url") if isinstance(cima_data, dict) else None
    # Spanish AEMPS supply shortages apply ONLY inside Spain — never alarm LATAM users with Spain-only shortages!
    cima_shortage = bool(cima_data.get("has_supply_shortage")) if (is_spain and isinstance(cima_data, dict)) else False
    cima_driving = (
        bool(cima_data.get("driving_warning")) if isinstance(cima_data, dict) else False
    ) or (drug.inn_en in _DRIVING_WARNING_INNS)
    cube_triangle = bool(cima_data.get("additional_monitoring_triangle")) if isinstance(cima_data, dict) else False
    additional_monitoring = cube_triangle or offline_reg.ema_additional_monitoring
    reg_source: str = (
        "cube_live_spl_cima"
        if (label_data is not None or isinstance(cima_data, dict))
        else ("curated_offline_smpc" if (boxed_present or additional_monitoring or cima_driving) else "none")
    )

    methodology_note: str | None = None
    if faers_data:
        methodology_note = (
            "ROR 2×2 disjunto calculado dentro del mismo ámbito geográfico (sin mezclar países). "
            "Limitación OpenFDA: los conteos pueden incluir versiones no deduplicadas (primaryid) y el filtro "
            "drugcharacterization:1 opera a nivel de reporte; usar solo como señal exploratoria, nunca como incidencia."
        )

    return (
        DrugPharmacovigilance(
            drug_inn_es=drug.inn_es,
            drug_inn_en=drug.inn_en,
            scope_used=scope_used,  # type: ignore[arg-type]
            scope_label_es=scope_label,
            local_country_reports=local_country_reports,
            total_reports_in_scope=total_reports,
            serious_reports_pct=serious_pct,
            foreign_reporting_bias_note_es=foreign_bias_note,
            methodology_note_es=methodology_note,
            cima_prospecto_url=cima_prospecto_url,
            cima_ficha_tecnica_url=cima_ficha_url,
            cima_supply_shortage=cima_shortage,
            cima_driving_warning=cima_driving,
            official_portal_label_es=official_label_es,
            official_portal_url=official_url,
            top_reactions=top_reactions,
            age_alerts_es=age_alerts,
            pregnancy_alert_es=pregnancy_alert,
            lactation_alert_es=lactation_alert,
            organ_function_alerts_es=organ_alerts,
            regulatory_english_notes=regulatory_english_notes,
            boxed_warning_present=boxed_present,
            boxed_warning_excerpt=boxed_excerpt,
            label_interactions_excerpt=label_inter_excerpt,
            adverse_reactions_excerpt=adverse_rx_excerpt,
            additional_monitoring_triangle=additional_monitoring,
            regulatory_signal_source=reg_source,  # type: ignore[arg-type]
            data_source=data_source,  # type: ignore[arg-type]
        ),
        faers_status,
        label_status,
    )
