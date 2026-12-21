"""Isolated Hospital Supportive & Procedural Contract Layer — EXCLUSIVELY for Pascal Clínico Bridge (v2.27.0).

ARCHITECTURE & ISOLATION INVARIANT:
- This module is STRICTLY SEPARATE from `DRUG_CATALOG` / `COMBO_CATALOG`.
- None of these 11 hospital supportive/procedural entities (medical oxygen, non-invasive ventilation,
  bulk IV crystalloids, dextrose IV, blood products, therapeutic plasma exchange) are EVER exposed in
  Concomitant Pascal's consumer search (`/api/v1/drugs/search`), autocomplete, pillbox, alarms, SEO
  catalog, or pharmacological DDI graph.
- They are exported ONLY inside the `PASCAL-Rx` contract (`GET /api/v1/rx-contract/snapshot` and
  `export_pascal_rx_contract.py`) with `clinical_bridge_only: True` and
  `monograph_tier: "hospital_supportive_protocol"` so Pascal Clínico reaches 730/730 (100.0%) linked
  coverage across all 1,213 diseases without showing false "Monografía PK pendiente" alerts.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ClinicoSupportiveEntry:
    drug_id: str
    name_es: str
    inn_en: str
    rxcui: str | None
    atc: tuple[str, ...]
    tags: tuple[str, ...]
    available_routes: tuple[str, ...]
    route: str
    aliases: tuple[str, ...]
    clinical_note_es: str


CLINICO_SUPPORTIVE_CATALOG: tuple[ClinicoSupportiveEntry, ...] = (
    ClinicoSupportiveEntry(
        drug_id="medical_oxygen",
        name_es="Oxígeno medicinal (suplementario / hiperbárico)",
        inn_en="medical oxygen",
        rxcui="7806",
        atc=("V03AN01",),
        tags=("MEDICAL_OXYGEN_THERAPY",),
        available_routes=("inhaled",),
        route="inhaled",
        aliases=(
            "medical_oxygen",
            "medical oxygen",
            "oxygen",
            "oxygen_medical",
            "hyperbaric_oxygen",
            "warmed humidified oxygen",
            "warmed_humidified_oxygen",
        ),
        clinical_note_es="Soporte hospitalario de oxigenoterapia (meta SpO2 según patología). Precaución crítica en pacientes tratados con bleomicina o intoxicación por paraquat.",
    ),
    ClinicoSupportiveEntry(
        drug_id="cpap_positive_airway_pressure",
        name_es="Soporte ventilatorio CPAP / Auto-PAP",
        inn_en="cpap positive airway pressure",
        rxcui=None,
        atc=("V03AN05",),
        tags=("MEDICAL_OXYGEN_THERAPY",),
        available_routes=("inhaled",),
        route="inhaled",
        aliases=("cpap_positive_airway_pressure",),
        clinical_note_es="Dispositivo de presión positiva continua en vía aérea (soporte no farmacológico; exclusivo puente Pascal Clínico).",
    ),
    ClinicoSupportiveEntry(
        drug_id="bipap_noninvasive_ventilation",
        name_es="Ventilación mecánica no invasiva BiPAP",
        inn_en="bipap noninvasive ventilation",
        rxcui=None,
        atc=("V03AN05",),
        tags=("MEDICAL_OXYGEN_THERAPY",),
        available_routes=("inhaled",),
        route="inhaled",
        aliases=("bipap_noninvasive_ventilation",),
        clinical_note_es="Soporte ventilatorio no invasivo binivel (exclusivo puente Pascal Clínico).",
    ),
    ClinicoSupportiveEntry(
        drug_id="balanced_crystalloid",
        name_es="Cristaloide balanceado isotónico IV (Ringer Lactato / Plasma-Lyte)",
        inn_en="balanced crystalloid",
        rxcui="3591",
        atc=("B05BB01",),
        tags=("IV_CRYSTALLOID_FLUID",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "balanced_crystalloid",
            "balanced crystalloid",
            "balanced_crystalloids",
            "balanced_crystalloid_iv",
            "balanced_crystalloids_iv",
            "balanced_crystalloid_ringer_lactate",
            "balanced_isotonic_crystalloid",
            "balanced isotonic crystalloid",
            "balanced_crystalloid_irrigation",
            "balanced_crystalloid_rl",
            "balanced_crystalloid_ssc",
            "lactated ringers",
            "lactated_ringers",
            "lactated ringer",
            "lactated ringers solution",
            "ringer_lactate",
            "warmed balanced crystalloid",
            "warmed_balanced_crystalloid",
            "alkalinized_iv_crystalloid_bicarbonate",
        ),
        clinical_note_es="Fluidoterapia IV balanceada (protocolo hospitalario). Ringer Lactato contiene calcio: nunca mezclar en la misma vía con ceftriaxona ni concentrados eritrocitarios citratados.",
    ),
    ClinicoSupportiveEntry(
        drug_id="sodium_chloride_0_9",
        name_es="Solución salina isotónica NaCl 0,9 % IV",
        inn_en="sodium chloride 0.9% iv",
        rxcui="9863",
        atc=("B05BB01",),
        tags=("IV_CRYSTALLOID_FLUID",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "sodium_chloride_0_9",
            "sodium_chloride_0_9_iv",
            "sodium_chloride_09_iv",
            "sodium_chloride_isotonic",
            "sodium_chloride_cold_iv",
            "normal_saline_09",
            "normal_saline_09_iv",
            "normal saline 0.9%",
            "isotonic_crystalloid",
            "isotonic_crystalloid_dextrose",
            "isotonic_crystalloid_hus",
            "isotonic_crystalloid_ped_dka",
            "isotonic_saline",
            "isotonic_saline_dextrose_iv",
            "isotonic_saline_iv",
            "dextrose_saline_iv_neonatal",
        ),
        clinical_note_es="Cristaloide isotónico IV libre de potasio (protocolo hospitalario). Vigilar acidosis hiperclorémica y sobrecarga de volumen en infusiones masivas.",
    ),
    ClinicoSupportiveEntry(
        drug_id="hypertonic_saline_3pct",
        name_es="Solución salina hipertónica NaCl 3 % IV",
        inn_en="hypertonic saline 3% iv",
        rxcui=None,
        atc=("B05XA03", "B05BB01"),
        tags=("IV_CRYSTALLOID_FLUID",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "hypertonic_saline_3pct",
            "hypertonic saline 3%",
            "sodium_chloride_3_percent",
            "sodium_chloride_3pct",
            "sodium_chloride_3pct_iv",
        ),
        clinical_note_es="Solución hiperosmolar IV de alto riesgo (hiponatremia grave / hipertensión intracraneal). Respetar límites de corrección de Na+ (≤6–8 mEq/L en 24 h) por riesgo de desmielinización osmótica.",
    ),
    ClinicoSupportiveEntry(
        drug_id="dextrose_iv",
        name_es="Dextrosa (Glucosa) IV 5 % / 10 % / 50 %",
        inn_en="dextrose iv",
        rxcui="4850",
        atc=("B05BA03",),
        tags=("DEXTROSE_IV_RESCUE",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "dextrose_iv",
            "dextrose iv",
            "dextrose",
            "dextrose_10_iv",
            "dextrose_10_iv_neonatal",
            "dextrose 5% in water",
            "dextrose_5_percent_water",
            "dextrose_5_water",
            "dextrose_balanced_crystalloid",
            "dextrose_in_normal_saline",
        ),
        clinical_note_es="Soporte parenteral de glucosa IV. En malnutrición o consumo crónico de alcohol administrar Tiamina IV antes de cargas de dextrosa para prevenir encefalopatía de Wernicke.",
    ),
    ClinicoSupportiveEntry(
        drug_id="packed_red_blood_cells",
        name_es="Concentrado de glóbulos rojos (hematíes) leucorreducidos",
        inn_en="packed red blood cells",
        rxcui=None,
        atc=("B05AX01",),
        tags=("BLOOD_PRODUCT_PLASMA_EXCHANGE",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "packed_red_blood_cells",
            "packed_red_blood_cells_massive_transfusion",
            "red_blood_cell_exchange",
        ),
        clinical_note_es="Hemoterapia hospitalaria (compatibilidad ABO/Rh y protocolo transfusional). No infundir en la misma línea que Ringer Lactato ni soluciones hipotónicas.",
    ),
    ClinicoSupportiveEntry(
        drug_id="balanced_blood_products",
        name_es="Hemoderivados balanceados 1:1:1 (GR : PFC : Plaquetas)",
        inn_en="balanced blood products",
        rxcui=None,
        atc=("B05AX01",),
        tags=("BLOOD_PRODUCT_PLASMA_EXCHANGE",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "balanced_blood_products",
            "balanced_blood_products_1_1_1",
            "balanced blood products",
        ),
        clinical_note_es="Protocolo hospitalario de transfusión masiva balanceada (vigilar calcio ionizado por toxicidad de citrato, hipotermia y coagulopatía).",
    ),
    ClinicoSupportiveEntry(
        drug_id="fresh_frozen_plasma",
        name_es="Plasma fresco congelado (PFC) / Crioprecipitado",
        inn_en="fresh frozen plasma",
        rxcui=None,
        atc=("B05AX03",),
        tags=("BLOOD_PRODUCT_PLASMA_EXCHANGE",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "fresh_frozen_plasma",
            "fresh_frozen_plasma_cryoprecipitate",
            "fresh_frozen_plasma_pex",
        ),
        clinical_note_es="Hemoderivado hospitalario rico en factores de coagulación/fibrinógeno (vigilar sobrecarga TACO y TRALI).",
    ),
    ClinicoSupportiveEntry(
        drug_id="therapeutic_plasma_exchange",
        name_es="Plasmaféresis terapéutica (Recambio plasmático — PLEX)",
        inn_en="therapeutic plasma exchange",
        rxcui=None,
        atc=("B05AX03",),
        tags=("BLOOD_PRODUCT_PLASMA_EXCHANGE",),
        available_routes=("iv",),
        route="iv",
        aliases=(
            "therapeutic_plasma_exchange",
            "therapeutic plasma exchange",
            "plasma_exchange_albumin",
            "plasma_exchange_ffp",
        ),
        clinical_note_es="Procedimiento de aféresis terapéutica: depura fármacos con alta unión proteica y anticuerpos monoclonales (rituximab, IVIG, eculizumab) — administrar después de la sesión de PLEX; vigilar IECA por reacciones bradicinérgicas.",
    ),
)

CLINICO_SUPPORTIVE_BY_ID: dict[str, ClinicoSupportiveEntry] = {
    item.drug_id: item for item in CLINICO_SUPPORTIVE_CATALOG
}

CLINICO_SUPPORTIVE_ALIAS_TO_ID: dict[str, str] = {}
for _item in CLINICO_SUPPORTIVE_CATALOG:
    CLINICO_SUPPORTIVE_ALIAS_TO_ID[_item.drug_id] = _item.drug_id
    for _al in _item.aliases:
        CLINICO_SUPPORTIVE_ALIAS_TO_ID[_al.strip().lower()] = _item.drug_id
        CLINICO_SUPPORTIVE_ALIAS_TO_ID[_al.strip().lower().replace(" ", "_")] = _item.drug_id
# Additional explicit bridge alias: oral_rehydration_water_bolus -> oral_rehydration_salts (pharmacological INN)
CLINICO_SUPPORTIVE_EXTRA_DRUG_ALIASES: dict[str, str] = {
    "oral_rehydration_water_bolus": "oral_rehydration_salts",
}
