"""Unified 34-Country Health Systems, Formulary & Guideline Authority Registry (Fase G0 · v2.17.0).

Single source of truth consumed by:
- `guidelines_catalog.py` (Layer 1 fallback synthesis across all 34 countries without wrong disease URL leaks)
- `national_portals.py` (fills all 13 previously unmapped countries)
- `duplication_resolver.py` (live country formulary labels across all 34 countries)
- `ClinicalGuidelinesPanel.tsx` (exposes all 34 countries dynamically via `/api/v1/guidelines`)

GOVERNANCE:
- 100% Clean-Room (`citation_only_original_synthesis`, `verbatim_text_allowed=False`).
- Every `guideline_portal_url` points strictly to a general institutional authority/ministry portal
  (never a single disease guideline URL).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RegionalBlock = Literal[
    "LATAM_HEARTS",
    "EU_EMA",
    "UK_NICE",
    "US_FDA",
    "CANADA_CADTH",
    "AU_PBS",
    "APAC_EAST",
    "SOUTH_ASIA",
    "AFRICA_EML",
]

AccessTier = Literal[
    "universal_public",
    "criteria_prior_auth",
    "specialist_program",
    "private_variable",
]


@dataclass(frozen=True)
class CountryHealthSystemSpec:
    iso2: str
    country_name_es: str
    country_name_en: str
    country_name_pt: str
    regional_block: RegionalBlock
    regulatory_agency: str
    guideline_authority_es: str
    guideline_authority_en: str
    guideline_authority_pt: str
    formulary_short: str
    guideline_portal_url: str
    adr_portal_name_es: str
    adr_portal_url: str
    registry_name_es: str
    registry_base_url: str
    formulary_note_es: str
    formulary_access_overrides: dict[str, AccessTier] | None = None


# Regional default access tiers by therapeutic formulary class key
REGIONAL_CLASS_ACCESS_DEFAULTS: dict[RegionalBlock, dict[str, AccessTier]] = {
    "LATAM_HEARTS": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "criteria_prior_auth",
        "glp1_gip": "private_variable",
        "doac": "criteria_prior_auth",
        "vka_generic": "universal_public",
        "ics_laba": "criteria_prior_auth",
        "lama_triple": "criteria_prior_auth",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "criteria_prior_auth",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "EU_EMA": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "universal_public",
        "glp1_gip": "criteria_prior_auth",
        "doac": "criteria_prior_auth",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "universal_public",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "UK_NICE": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "universal_public",
        "glp1_gip": "criteria_prior_auth",
        "doac": "universal_public",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "universal_public",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "US_FDA": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "criteria_prior_auth",
        "glp1_gip": "criteria_prior_auth",
        "doac": "criteria_prior_auth",
        "vka_generic": "universal_public",
        "ics_laba": "criteria_prior_auth",
        "lama_triple": "criteria_prior_auth",
        "biologics_targeted": "criteria_prior_auth",
        "ppi_generic": "universal_public",
        "pcab": "criteria_prior_auth",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "CANADA_CADTH": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "criteria_prior_auth",
        "glp1_gip": "criteria_prior_auth",
        "doac": "universal_public",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "criteria_prior_auth",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "AU_PBS": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "universal_public",
        "glp1_gip": "criteria_prior_auth",
        "doac": "universal_public",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "universal_public",
        "biologics_targeted": "criteria_prior_auth",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "APAC_EAST": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "universal_public",
        "glp1_gip": "criteria_prior_auth",
        "doac": "universal_public",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "universal_public",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "universal_public",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "SOUTH_ASIA": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "universal_public",
        "glp1_gip": "private_variable",
        "doac": "private_variable",
        "vka_generic": "universal_public",
        "ics_laba": "universal_public",
        "lama_triple": "private_variable",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "universal_public",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
    "AFRICA_EML": {
        "acei_arb_generic": "universal_public",
        "ccb_thiazide_generic": "universal_public",
        "beta_blocker_generic": "universal_public",
        "statin_generic": "universal_public",
        "metformin_generic": "universal_public",
        "sglt2i": "private_variable",
        "glp1_gip": "private_variable",
        "doac": "private_variable",
        "vka_generic": "universal_public",
        "ics_laba": "criteria_prior_auth",
        "lama_triple": "private_variable",
        "biologics_targeted": "specialist_program",
        "ppi_generic": "universal_public",
        "pcab": "private_variable",
        "antidepressant_ssri": "universal_public",
        "antipsychotic_atypical": "criteria_prior_auth",
        "asm_core": "universal_public",
        "hiv_tb_program": "universal_public",
    },
}

CLASS_LABELS_ES: dict[str, str] = {
    "acei_arb_generic": "IECA / ARA-II genéricos",
    "ccb_thiazide_generic": "Calcioantagonistas / Tiazidas",
    "beta_blocker_generic": "Betabloqueadores",
    "statin_generic": "Estatinas genéricas",
    "metformin_generic": "Metformina",
    "sglt2i": "iSGLT2 (Empa/Dapagliflozina)",
    "glp1_gip": "Agonistas GLP-1 / GIP",
    "doac": "Anticoagulantes directos (ACOD)",
    "vka_generic": "Antivitamina K (Warfarina/Acenocumarol)",
    "ics_laba": "Inhaladores CI + LABA",
    "lama_triple": "LAMA / Triple terapia EPOC",
    "biologics_targeted": "Biológicos / Terapia dirigida",
    "ppi_generic": "IBP genéricos (Omeprazol/Pantoprazol)",
    "pcab": "P-CAB (Vonoprazán/Fexuprazán)",
    "antidepressant_ssri": "ISRS / IRSN 1.ª línea",
    "antipsychotic_atypical": "Antipsicóticos atípicos",
    "asm_core": "Antiepilépticos esenciales",
    "hiv_tb_program": "Esquemas VIH / TB (programa público)",
}

DOMAIN_FORMULARY_CLASSES: dict[str, tuple[str, ...]] = {
    "hypertension": ("acei_arb_generic", "ccb_thiazide_generic", "beta_blocker_generic"),
    "heart_failure_af": ("acei_arb_generic", "beta_blocker_generic", "sglt2i", "doac", "vka_generic"),
    "dyslipidemia": ("statin_generic", "biologics_targeted"),
    "diabetes_t2": ("metformin_generic", "sglt2i", "glp1_gip"),
    "ckd_renal": ("acei_arb_generic", "sglt2i"),
    "asthma": ("ics_laba", "biologics_targeted"),
    "copd": ("lama_triple", "ics_laba"),
    "allergy_rhinitis": ("ics_laba",),
    "h_pylori": ("ppi_generic", "pcab"),
    "common_infections": ("ppi_generic",),
    "hiv_tb": ("hiv_tb_program",),
    "pgx_precision": ("statin_generic", "vka_generic", "antidepressant_ssri"),
    "ambulatory_core": ("ppi_generic", "antidepressant_ssri"),
    "depression_anxiety": ("antidepressant_ssri",),
    "bipolar_psychosis": ("antipsychotic_atypical",),
    "epilepsy": ("asm_core",),
    "migraine": ("beta_blocker_generic", "biologics_targeted"),
    "coronary_syndromes": ("statin_generic", "beta_blocker_generic", "ppi_generic"),
    "vte_anticoagulation": ("doac", "vka_generic"),
    "pain_oa_neuropathic": ("antidepressant_ssri",),
    "osteoporosis": ("biologics_targeted",),
    "autoimmune_rheum_ms": ("biologics_targeted",),
    "gi_gerd_ibd_mash": ("ppi_generic", "pcab", "biologics_targeted"),
    "parkinson_dementia": ("antipsychotic_atypical",),
    "womens_health": ("acei_arb_generic",),
    "urology_bph_oab": ("beta_blocker_generic",),
    "viral_hepatitis": ("hiv_tb_program",),
    "tb_mdr_tropical": ("hiv_tb_program",),
    "oral_oncology": ("biologics_targeted",),
    "dermatology": ("biologics_targeted",),
    "ophthalmology": ("beta_blocker_generic",),
    "pediatrics_stewardship": ("ics_laba",),
}

ACCESS_TIER_TAG_ES: dict[AccessTier, str] = {
    "universal_public": "Acceso público amplio",
    "criteria_prior_auth": "Criterio / visado / programa",
    "specialist_program": "Programa especialista / alto costo",
    "private_variable": "Cobertura variable / privado",
}


def _c(
    iso2: str,
    es: str,
    en: str,
    pt: str,
    block: RegionalBlock,
    agency: str,
    auth_es: str,
    auth_en: str,
    auth_pt: str,
    form_short: str,
    guide_url: str,
    adr_name: str,
    adr_url: str,
    reg_name: str,
    reg_url: str,
    form_note: str,
    overrides: dict[str, AccessTier] | None = None,
) -> CountryHealthSystemSpec:
    return CountryHealthSystemSpec(
        iso2=iso2,
        country_name_es=es,
        country_name_en=en,
        country_name_pt=pt,
        regional_block=block,
        regulatory_agency=agency,
        guideline_authority_es=auth_es,
        guideline_authority_en=auth_en,
        guideline_authority_pt=auth_pt,
        formulary_short=form_short,
        guideline_portal_url=guide_url,
        adr_portal_name_es=adr_name,
        adr_portal_url=adr_url,
        registry_name_es=reg_name,
        registry_base_url=reg_url,
        formulary_note_es=form_note,
        formulary_access_overrides=overrides,
    )


COUNTRY_HEALTH_SYSTEMS: dict[str, CountryHealthSystemSpec] = {
    spec.iso2: spec
    for spec in (
        # ===== TIER-1 PRIORITY COUNTRIES (10) =====
        _c(
            "CL", "Chile", "Chile", "Chile", "LATAM_HEARTS", "ISP Chile",
            "MINSAL Chile · DIPRECE / GES / PSCV", "MINSAL Chile · DIPRECE / GES / PSCV", "MINSAL Chile · DIPRECE / GES / PSCV",
            "MINSAL / GES / Canasta APS / CENABAST",
            "https://diprece.minsal.cl/",
            "SVI Farmacovigilancia (ISP Chile)", "https://svi.ispch.gob.cl/",
            "TuFarmacia MINSAL / Registro ISP Chile", "https://www.tufarmacia.gob.cl/",
            "Verificar bioequivalentes y precios Ley Cenabast en TuFarmacia.gob.cl o farmacia CESFAM.",
            {"sglt2i": "criteria_prior_auth", "doac": "criteria_prior_auth", "ics_laba": "universal_public"},
        ),
        _c(
            "CO", "Colombia", "Colombia", "Colômbia", "LATAM_HEARTS", "INVIMA",
            "MinSalud Colombia · IETS / RIAS / PBS", "MinSalud Colombia · IETS / RIAS / PBS", "MinSalud Colômbia · IETS / RIAS / PBS",
            "PBS / MinSalud Colombia / MIPRES",
            "https://www.minsalud.gov.co/",
            "e-Reporting Farmacovigilancia (INVIMA · WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=CO",
            "Consulta de Registros Sanitarios INVIMA", "https://www.invima.gov.co",
            "Verificar cobertura en Plan de Beneficios en Salud (PBS / EPS) o MIPRES por principio activo DCI.",
            {"sglt2i": "universal_public", "doac": "universal_public", "glp1_gip": "criteria_prior_auth"},
        ),
        _c(
            "MX", "México", "Mexico", "México", "LATAM_HEARTS", "COFEPRIS",
            "CENETEC / Secretaría de Salud · IMSS / CNIS", "CENETEC / Ministry of Health · IMSS / CNIS", "CENETEC / Secretaria de Saúde · IMSS / CNIS",
            "CNIS / IMSS / ISSSTE México",
            "https://www.gob.mx/salud/cenetec",
            "e-Reporting Farmacovigilancia (COFEPRIS · WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=MX",
            "Registros Sanitarios COFEPRIS / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Compendio Nacional de Insumos para la Salud (CNIS) / IMSS o genérico intercambiable.",
            {"sglt2i": "universal_public", "pcab": "private_variable"},
        ),
        _c(
            "AR", "Argentina", "Argentina", "Argentina", "LATAM_HEARTS", "ANMAT",
            "Ministerio de Salud Argentina · Remediar / PAMI", "Ministry of Health Argentina · Remediar / PAMI", "Ministério da Saúde Argentina · Remediar / PAMI",
            "PMO / Remediar / PAMI Argentina",
            "https://www.argentina.gob.ar/salud",
            "Sistema Nacional de Farmacovigilancia (ANMAT)", "https://www.argentina.gob.ar/anmat/vigilancias",
            "Vademécum Nacional de Medicamentos (ANMAT)", "https://www.argentina.gob.ar/anmat/vademecum",
            "Verificar cobertura PAMI / PMO / obra social y prescripción por nombre genérico (Ley 25.649).",
            {"sglt2i": "criteria_prior_auth", "doac": "criteria_prior_auth"},
        ),
        _c(
            "PE", "Perú", "Peru", "Peru", "LATAM_HEARTS", "DIGEMID",
            "MINSA Perú · IETSI EsSalud / PNUME", "MINSA Peru · IETSI EsSalud / PNUME", "MINSA Peru · IETSI EsSalud / PNUME",
            "PNUME / SIS / EsSalud Perú",
            "https://www.gob.pe/minsa",
            "e-Reporting CENAFyT (DIGEMID · WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=PE",
            "Observatorio de Precios y Registros DIGEMID", "https://www.digemid.minsa.gob.pe",
            "Comparar genéricos esenciales (PNUME / SIS / EsSalud) en el Observatorio DIGEMID.",
            {"sglt2i": "criteria_prior_auth"},
        ),
        _c(
            "BR", "Brasil", "Brazil", "Brasil", "LATAM_HEARTS", "ANVISA",
            "Ministério da Saúde / CONITEC · PCDT / SUS", "Ministry of Health Brazil / CONITEC · PCDT / SUS", "Ministério da Saúde / CONITEC · PCDT / SUS",
            "RENAME / SUS / Farmácia Popular / CEAF",
            "https://www.gov.br/conitec/pt-br/assuntos/avaliacao-de-tecnologias-em-saude/protocolos-clinicos-e-diretrizes-terapeuticas",
            "VigiMed (ANVISA Brasil)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=BR",
            "Bulário Eletrônico ANVISA", "https://consultas.anvisa.gov.br/#/bulario/",
            "Verificar disponibilidade no SUS / Farmácia Popular (RENAME) e CEAF.",
            {"sglt2i": "universal_public", "ics_laba": "universal_public", "doac": "criteria_prior_auth"},
        ),
        _c(
            "ES", "España", "Spain", "Espanha", "EU_EMA", "AEMPS",
            "GuíaSalud · SNS · AEMPS IPT / PRAN", "GuíaSalud · Spanish NHS (SNS) · AEMPS", "GuíaSalud · SNS Espanha · AEMPS",
            "SNS España / CIMA AEMPS",
            "https://portal.guiasalud.es/",
            "NotificaRAM (AEMPS · SEFV-H)", "https://www.notificaram.es",
            "CIMA AEMPS (Prospectos y Suministro)", "https://cima.aemps.es/cima/publico/lista.html?nombre=",
            "Consultar financiación SNS, visados IPT y suministro en CIMA AEMPS / farmacia comunitaria.",
            {"sglt2i": "universal_public", "glp1_gip": "criteria_prior_auth", "doac": "criteria_prior_auth"},
        ),
        _c(
            "PT", "Portugal", "Portugal", "Portugal", "EU_EMA", "INFARMED",
            "DGS Portugal · INFARMED / SNS", "DGS Portugal · INFARMED / SNS", "DGS Portugal · INFARMED / SNS",
            "SNS Portugal / INFARMED",
            "https://www.dgs.pt/",
            "Portal RAM (INFARMED Portugal)", "https://www.infarmed.pt/web/infarmed/submissaoram",
            "Infomed (INFARMED)", "https://extranet.infarmed.pt/INFOMED-fo/",
            "Verificar cobertura pública SNS y genéricos DCI en Infomed (INFARMED).",
        ),
        _c(
            "GB", "Reino Unido", "United Kingdom", "Reino Unido", "UK_NICE", "MHRA",
            "NICE · NHS Reino Unido", "NICE · NHS United Kingdom", "NICE · NHS Reino Unido",
            "NHS Formulary / NICE",
            "https://www.nice.org.uk/guidance",
            "MHRA Yellow Card (Reino Unido)", "https://yellowcard.mhra.gov.uk/",
            "emc / NHS Medicines A–Z", "https://www.medicines.org.uk/emc/search?q=",
            "Confirmar guías clínicas NICE y disponibilidad en formulario NHS local.",
        ),
        _c(
            "US", "Estados Unidos", "United States", "Estados Unidos", "US_FDA", "FDA",
            "Sociedades Clínicas EE. UU. · USPSTF · FDA", "U.S. Clinical Societies · USPSTF · FDA", "Sociedades Clínicas EUA · USPSTF · FDA",
            "FDA DailyMed / Seguro / Formularios EE. UU.",
            "https://dailymed.nlm.nih.gov/dailymed/",
            "FDA MedWatch (EE. UU.)", "https://www.accessdata.fda.gov/scripts/medwatch/",
            "MedlinePlus / DailyMed (NLM)", "https://dailymed.nlm.nih.gov/dailymed/search.cfm?query=",
            "Verificar cobertura de formulario con farmacia o aseguradora y ficha FDA DailyMed.",
        ),
        # ===== REMAINING 24 COUNTRIES (ZERO MISSING!) =====
        _c(
            "EC", "Ecuador", "Ecuador", "Equador", "LATAM_HEARTS", "ARCSA",
            "MSP Ecuador · CNMB / OPS HEARTS", "MoH Ecuador · CNMB / PAHO HEARTS", "MSP Equador · CNMB / OPAS HEARTS",
            "CNMB / MSP Ecuador",
            "https://www.salud.gob.ec/",
            "Farmacovigilancia ARCSA (e-Reporting WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=EC",
            "ARCSA / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Consultar Cuadro Nacional de Medicamentos Básicos (CNMB) y genéricos locales.",
        ),
        _c(
            "UY", "Uruguay", "Uruguay", "Uruguai", "LATAM_HEARTS", "MSP Uruguay",
            "MSP Uruguay · FTM / FNR / SNIS", "MoH Uruguay · FTM / FNR / SNIS", "MSP Uruguai · FTM / FNR / SNIS",
            "FTM / SNIS / FNR Uruguay",
            "https://www.gub.uy/ministerio-salud-publica/",
            "Unidad de Farmacovigilancia MSP Uruguay", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=UY",
            "MSP Uruguay / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar cobertura en Formulario Terapéutico de Medicamentos (FTM / SNIS) o Fondo Nacional de Recursos (FNR).",
        ),
        _c(
            "CR", "Costa Rica", "Costa Rica", "Costa Rica", "LATAM_HEARTS", "Ministerio de Salud CR",
            "CCSS / Ministerio de Salud Costa Rica · LOM", "CCSS / MoH Costa Rica · LOM", "CCSS / Ministério da Saúde Costa Rica · LOM",
            "LOM / CCSS Costa Rica",
            "https://www.ccss.sa.cr/",
            "Centro Nacional de Farmacovigilancia (Ministerio de Salud CR)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=CR",
            "MedlinePlus ES / CCSS", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Lista Oficial de Medicamentos (LOM) de la CCSS.",
        ),
        _c(
            "BO", "Bolivia", "Bolivia", "Bolívia", "LATAM_HEARTS", "AGEMED",
            "Ministerio de Salud Bolivia · LINAME / OPS HEARTS", "MoH Bolivia · LINAME / PAHO HEARTS", "Ministério da Saúde Bolívia · LINAME",
            "LINAME / SUS Bolivia",
            "https://www.minsalud.gob.bo/",
            "Farmacovigilancia AGEMED (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=BO",
            "AGEMED / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Lista Nacional de Medicamentos Esenciales (LINAME / SUS).",
        ),
        _c(
            "PY", "Paraguay", "Paraguay", "Paraguai", "LATAM_HEARTS", "DINAVISA",
            "MSPBS Paraguay · LIME / OPS HEARTS", "MSPBS Paraguay · LIME / PAHO HEARTS", "MSPBS Paraguai · LIME",
            "LIME / MSPBS / IPS Paraguay",
            "https://www.mspbs.gov.py/",
            "Farmacovigilancia DINAVISA (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=PY",
            "DINAVISA / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Verificar disponibilidad en Lista de Medicamentos Esenciales (LIME / MSPBS / IPS).",
        ),
        _c(
            "PA", "Panamá", "Panama", "Panamá", "LATAM_HEARTS", "MINSA DNFD",
            "MINSA / CSS Panamá · LOM / OPS HEARTS", "MINSA / CSS Panama · LOM / PAHO HEARTS", "MINSA / CSS Panamá · LOM",
            "LOM / MINSA / CSS Panamá",
            "https://www.minsa.gob.pa/",
            "Centro Nacional de Farmacovigilancia MINSA Panamá", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=PA",
            "MINSA Panamá / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar cobertura en Lista Oficial de Medicamentos de MINSA y Caja de Seguro Social (CSS).",
        ),
        _c(
            "DO", "República Dominicana", "Dominican Republic", "República Dominicana", "LATAM_HEARTS", "DIGEMAPS",
            "MSP República Dominicana · CNMB / OPS HEARTS", "MoH Dominican Republic · CNMB / PAHO HEARTS", "MSP República Dominicana · CNMB",
            "CNMB / PROMESE-CAL / PDSS",
            "https://www.msp.gob.do/",
            "Farmacovigilancia DIGEMAPS (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=DO",
            "DIGEMAPS / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Verificar cobertura en Cuadro Básico de Medicamentos Esenciales (PROMESE/CAL · PDSS).",
        ),
        _c(
            "GT", "Guatemala", "Guatemala", "Guatemala", "LATAM_HEARTS", "DRCA MSPAS",
            "MSPAS / IGSS Guatemala · OPS HEARTS", "MSPAS / IGSS Guatemala · PAHO HEARTS", "MSPAS / IGSS Guatemala",
            "Lista Básica MSPAS / IGSS Guatemala",
            "https://www.mspas.gob.gt/",
            "Programa Nacional de Farmacovigilancia MSPAS (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=GT",
            "MSPAS Guatemala / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Lista Básica de Medicamentos MSPAS / IGSS.",
        ),
        _c(
            "HN", "Honduras", "Honduras", "Honduras", "LATAM_HEARTS", "ARSA",
            "SESAL / IHSS Honduras · LNME / OPS HEARTS", "SESAL / IHSS Honduras · LNME / PAHO HEARTS", "SESAL / IHSS Honduras · LNME",
            "LNME / SESAL / IHSS Honduras",
            "https://www.salud.gob.hn/",
            "Farmacovigilancia ARSA Honduras (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=HN",
            "ARSA / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Verificar disponibilidad en Listado Nacional de Medicamentos Esenciales (LNME / SESAL / IHSS).",
        ),
        _c(
            "SV", "El Salvador", "El Salvador", "El Salvador", "LATAM_HEARTS", "DNM",
            "MINSAL / ISSS El Salvador · LIME / OPS HEARTS", "MINSAL / ISSS El Salvador · LIME / PAHO HEARTS", "MINSAL / ISSS El Salvador · LIME",
            "LIME / MINSAL / ISSS El Salvador",
            "https://www.salud.gob.sv/",
            "Centro Nacional de Farmacovigilancia DNM (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=SV",
            "DNM El Salvador / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Listado Institucional de Medicamentos Esenciales (LIME / MINSAL / ISSS).",
        ),
        _c(
            "NI", "Nicaragua", "Nicaragua", "Nicarágua", "LATAM_HEARTS", "MINSA ANRS",
            "MINSA Nicaragua · LBM / OPS HEARTS", "MINSA Nicaragua · LBM / PAHO HEARTS", "MINSA Nicarágua · LBM",
            "Lista Básica MINSA Nicaragua",
            "https://www.minsa.gob.ni/",
            "Farmacovigilancia MINSA Nicaragua (WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=NI",
            "MINSA Nicaragua / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Confirmar disponibilidad en Lista Básica de Medicamentos del MINSA.",
        ),
        _c(
            "CU", "Cuba", "Cuba", "Cuba", "LATAM_HEARTS", "CECMED",
            "MINSAP Cuba · Cuadro Básico de Medicamentos", "MINSAP Cuba · National Essential Medicines List", "MINSAP Cuba · Quadro Básico",
            "Cuadro Básico MINSAP / CECMED Cuba",
            "https://www.cecmed.cu/",
            "Unidad Coordinadora Nacional de Farmacovigilancia (CECMED/MINSAP)", "https://www.cecmed.cu/",
            "CECMED Registro Sanitario Cuba", "https://www.cecmed.cu/",
            "Verificar disponibilidad en el Cuadro Básico de Medicamentos (MINSAP) y fichas CECMED.",
        ),
        _c(
            "VE", "Venezuela", "Venezuela", "Venezuela", "LATAM_HEARTS", "INHRR",
            "MPPS Venezuela · OPS HEARTS / OMS EML", "MPPS Venezuela · PAHO HEARTS / WHO EML", "MPPS Venezuela · OPAS HEARTS / OMS EML",
            "Formulario Terapéutico Nacional / OMS EML",
            "https://www.paho.org/es/hearts-americas",
            "CENAVIF (INHRR Venezuela · WHO-UMC)", "https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=VE",
            "INHRR / MedlinePlus ES", "https://medlineplus.gov/spanish/druginformation.html",
            "Contrastar disponibilidad real en farmacia local con la Lista Modelo OMS de Medicamentos Esenciales.",
        ),
        _c(
            "PR", "Puerto Rico", "Puerto Rico", "Porto Rico", "US_FDA", "FDA",
            "FDA / Sociedades EE. UU. · Dept. de Salud PR", "FDA / U.S. Clinical Societies · PR Dept. of Health", "FDA / Sociedades EUA · Dept. Saúde PR",
            "FDA DailyMed / Plan Vital / Seguros PR",
            "https://dailymed.nlm.nih.gov/dailymed/",
            "FDA MedWatch (Puerto Rico / EE. UU.)", "https://www.accessdata.fda.gov/scripts/medwatch/",
            "MedlinePlus ES / DailyMed (NLM)", "https://dailymed.nlm.nih.gov/dailymed/search.cfm?query=",
            "Confirmar formulario de Plan Vital o aseguradora local y ficha oficial FDA DailyMed.",
        ),
        _c(
            "CA", "Canadá", "Canada", "Canadá", "CANADA_CADTH", "Health Canada",
            "Canada's Drug Agency (CDA-AMC) · Sociedades Canadienses", "Canada's Drug Agency (CDA-AMC) · Canadian Societies", "Canada's Drug Agency (CDA-AMC) · Sociedades Canadenses",
            "Formularios Provinciales / Health Canada",
            "https://www.canada.ca/en/health-canada.html",
            "MedEffect Canada (Health Canada)", "https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada.html",
            "Health Canada Drug Product Database (DPD)", "https://health-products.canada.ca/dpd-bdpp/",
            "Verificar cobertura provincial del formulario farmacéutico canadiense.",
        ),
        _c(
            "AU", "Australia", "Australia", "Austrália", "AU_PBS", "TGA",
            "PBS Australia · TGA / Guías Nacionales", "Australian PBS · TGA / National Clinical Bodies", "PBS Austrália · TGA",
            "PBS Australia / TGA",
            "https://www.pbs.gov.au/",
            "TGA Adverse Event Reporting (Australia)", "https://www.tga.gov.au/safety/reporting-problems",
            "TGA ARTG / Pharmaceutical Benefits Scheme (PBS)", "https://www.pbs.gov.au/pbs/search?term=",
            "Confirmar cobertura PBS y ficha oficial en TGA Australia.",
        ),
        _c(
            "FR", "Francia", "France", "França", "EU_EMA", "ANSM",
            "HAS · ANSM Francia / EMA", "HAS · ANSM France / EMA", "HAS · ANSM França / EMA",
            "Assurance Maladie / HAS / BDPM",
            "https://www.has-sante.fr/",
            "Signalement Santé (ANSM Francia)", "https://signalement.social-sante.gouv.fr/",
            "Base de Données Publique des Médicaments (BDPM)", "https://base-donnees-publique.medicaments.gouv.fr/",
            "Consultar reembolso Assurance Maladie y ficha oficial ANSM/HAS.",
        ),
        _c(
            "DE", "Alemania", "Germany", "Alemanha", "EU_EMA", "BfArM",
            "AWMF · G-BA / BfArM Alemania / EMA", "AWMF · G-BA / BfArM Germany / EMA", "AWMF · G-BA / BfArM Alemanha / EMA",
            "GKV / BfArM Alemania",
            "https://register.awmf.org/",
            "Nebenwirkungen Melden (BfArM / PEI Alemania)", "https://nebenwirkungen.bund.de/",
            "BfArM / PharmNet.Bund", "https://www.pharmnet-bund.de/",
            "Confirmar cobertura GKV y ficha oficial Fachinformation (BfArM).",
        ),
        _c(
            "IT", "Italia", "Italy", "Itália", "EU_EMA", "AIFA",
            "ISS SNLG · AIFA Italia / EMA", "ISS SNLG · AIFA Italy / EMA", "ISS SNLG · AIFA Itália / EMA",
            "SSN Classe A / Piani Terapeutici AIFA",
            "https://www.aifa.gov.it/",
            "VigiFarmaco (AIFA Italia)", "https://servizionline.aifa.gov.it/schedasegnalazioni/",
            "Banca Dati Farmaci AIFA", "https://medicinali.aifa.gov.it/",
            "Verificar clase SSN (Classe A/C), Note AIFA y ficha oficial en Banca Dati AIFA.",
        ),
        _c(
            "JP", "Japón", "Japan", "Japão", "APAC_EAST", "PMDA",
            "MHLW · PMDA Japón / Sociedades Médicas", "MHLW · PMDA Japan / Medical Societies", "MHLW · PMDA Japão",
            "NHI Japón / PMDA",
            "https://www.pmda.go.jp/english/",
            "PMDA Adverse Drug Reaction Reporting (Japón)", "https://www.pmda.go.jp/english/",
            "PMDA Approved Drug Database", "https://www.pmda.go.jp/english/",
            "Verificar ficha técnica PMDA (dosis locales japonesas pueden diferir de EE. UU./UE) y cobertura NHI.",
        ),
        _c(
            "CN", "China", "China", "China", "APAC_EAST", "NMPA",
            "NHC · NMPA China / NRDL", "NHC · NMPA China / NRDL", "NHC · NMPA China / NRDL",
            "NRDL / NMPA China",
            "https://english.nmpa.gov.cn/",
            "National Center for ADR Monitoring (NMPA China)", "https://english.nmpa.gov.cn/",
            "NMPA Drug Registry", "https://english.nmpa.gov.cn/",
            "Confirmar disponibilidad en National Reimbursement Drug List (NRDL) y ficha NMPA.",
        ),
        _c(
            "IN", "India", "India", "Índia", "SOUTH_ASIA", "CDSCO",
            "ICMR · MoHFW India / NLEM", "ICMR · MoHFW India / NLEM", "ICMR · MoHFW Índia / NLEM",
            "NLEM / Jan Aushadhi India",
            "https://www.icmr.gov.in/",
            "PvPI Pharmacovigilance (IPC India)", "https://www.ipc.gov.in/",
            "CDSCO / NLEM India", "https://cdsco.gov.in/",
            "Verificar disponibilidad en National List of Essential Medicines (NLEM).",
        ),
        _c(
            "PH", "Filipinas", "Philippines", "Filipinas", "SOUTH_ASIA", "FDA Philippines",
            "DOH Philippines · PNF / CPGs", "DOH Philippines · PNF / Clinical Practice Guidelines", "DOH Filipinas · PNF",
            "PNF / PhilHealth Filipinas",
            "https://doh.gov.ph/",
            "FDA Philippines Pharmacovigilance", "https://www.fda.gov.ph/pharmacovigilance/",
            "FDA Philippines Verification Portal / PNF", "https://verification.fda.gov.ph/",
            "Verificar disponibilidad en Philippine National Formulary (PNF).",
        ),
        _c(
            "ZA", "Sudáfrica", "South Africa", "África do Sul", "AFRICA_EML", "SAHPRA",
            "NDoH South Africa · STG / EML", "NDoH South Africa · Standard Treatment Guidelines / EML", "NDoH África do Sul · STG / EML",
            "STG / EML Sudáfrica",
            "https://www.health.gov.za/",
            "SAHPRA Med Safety (Sudáfrica)", "https://www.sahpra.org.za/health-products-vigilance/",
            "SAHPRA Registered Health Products", "https://www.sahpra.org.za/",
            "Confirmar disponibilidad en Standard Treatment Guidelines / EML Sudáfrica.",
        ),
    )
}


def get_country_health_system(iso2: str) -> CountryHealthSystemSpec | None:
    return COUNTRY_HEALTH_SYSTEMS.get((iso2 or "").strip().upper())


def get_country_formulary_short(iso2: str, fallback_country_name: str = "") -> str:
    spec = get_country_health_system(iso2)
    if spec:
        return spec.formulary_short
    return f"Red pública / formulario local ({fallback_country_name or iso2})"


def build_formulary_badges_for_domain(iso2: str, domain_code: str) -> list[dict[str, str]]:
    """Synthesize non-hallucinated class-level formulary access badges for any of the 34 countries."""
    spec = get_country_health_system(iso2)
    if not spec:
        return []
    class_keys = DOMAIN_FORMULARY_CLASSES.get(domain_code, ())
    if not class_keys:
        return []
    block_defaults = REGIONAL_CLASS_ACCESS_DEFAULTS.get(spec.regional_block, {})
    overrides = spec.formulary_access_overrides or {}
    badges: list[dict[str, str]] = []
    for ck in class_keys[:4]:
        tier: AccessTier = overrides.get(ck) or block_defaults.get(ck, "criteria_prior_auth")
        badges.append(
            {
                "drug_or_class_label": CLASS_LABELS_ES.get(ck, ck),
                "access_tier": tier,
                "program_tag": f"{ACCESS_TIER_TAG_ES[tier]} · {spec.formulary_short.split('/')[0].strip()}",
            }
        )
    return badges


ALL_34_SUPPORTED_COUNTRY_TUPLES: tuple[tuple[str, str, str], ...] = tuple(
    (
        s.iso2,
        s.country_name_es,
        s.formulary_short,
    )
    for s in (
        # Priority 10 first for clinical ergonomics, followed by remaining 24 alphabetically
        *(COUNTRY_HEALTH_SYSTEMS[k] for k in ("CL", "CO", "ES", "MX", "AR", "PE", "BR", "PT", "GB", "US")),
        *(
            COUNTRY_HEALTH_SYSTEMS[k]
            for k in sorted(COUNTRY_HEALTH_SYSTEMS.keys())
            if k not in {"CL", "CO", "ES", "MX", "AR", "PE", "BR", "PT", "GB", "US"}
        ),
    )
)
