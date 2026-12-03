"""Verified official national ADR reporting portals (Farmacovigilancia) & official drug registries for Spain + LATAM."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote_plus


@dataclass(frozen=True)
class NationalPortals:
    adr_portal_name_es: str
    adr_portal_url: str
    registry_name_es: str
    registry_base_url: str
    formulary_note_es: str


NATIONAL_PORTALS_BY_ISO2: dict[str, NationalPortals] = {
    "ES": NationalPortals(
        adr_portal_name_es="NotificaRAM (AEMPS · SEFV-H)",
        adr_portal_url="https://www.notificaram.es",
        registry_name_es="CIMA AEMPS (Prospectos y Suministro)",
        registry_base_url="https://cima.aemps.es/cima/publico/lista.html?nombre=",
        formulary_note_es="Consultar financiación SNS y bioequivalentes en CIMA AEMPS / farmacia comunitaria.",
    ),
    "CL": NationalPortals(
        adr_portal_name_es="SVI Farmacovigilancia (ISP Chile)",
        adr_portal_url="https://svi.ispch.gob.cl/",
        registry_name_es="TuFarmacia MINSAL / Registro ISP Chile",
        registry_base_url="https://www.tufarmacia.gob.cl/",
        formulary_note_es="Verificar bioequivalentes y precios Ley Cenabast en TuFarmacia.gob.cl o farmacia CESFAM.",
    ),
    "MX": NationalPortals(
        adr_portal_name_es="e-Reporting Farmacovigilancia (COFEPRIS · WHO-UMC)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=MX",
        registry_name_es="Registros Sanitarios COFEPRIS / MedlinePlus ES",
        registry_base_url="https://medlineplus.gov/spanish/druginformation.html",
        formulary_note_es="Confirmar disponibilidad en cuadro básico IMSS / ISSSTE / IMSS-Bienestar o genérico intercambiable.",
    ),
    "AR": NationalPortals(
        adr_portal_name_es="Sistema Nacional de Farmacovigilancia (ANMAT)",
        adr_portal_url="https://www.argentina.gob.ar/anmat/vigilancias",
        registry_name_es="Vademécum Nacional de Medicamentos (ANMAT)",
        registry_base_url="https://www.argentina.gob.ar/anmat/vademecum",
        formulary_note_es="Verificar cobertura PAMI / obra social y prescripción por nombre genérico (Ley 25.649).",
    ),
    "CO": NationalPortals(
        adr_portal_name_es="e-Reporting Farmacovigilancia (INVIMA · WHO-UMC)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=CO",
        registry_name_es="Consulta de Registros Sanitarios INVIMA",
        registry_base_url="https://www.invima.gov.co",
        formulary_note_es="Verificar cobertura en Plan de Beneficios en Salud (PBS / EPS) por principio activo DCI.",
    ),
    "PE": NationalPortals(
        adr_portal_name_es="e-Reporting CENAFyT (DIGEMID · WHO-UMC)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=PE",
        registry_name_es="Observatorio de Precios y Registros DIGEMID",
        registry_base_url="https://www.digemid.minsa.gob.pe",
        formulary_note_es="Comparar genéricos esenciales (PNUME / SIS / EsSalud) en el Observatorio DIGEMID.",
    ),
    "EC": NationalPortals(
        adr_portal_name_es="Farmacovigilancia ARCSA (e-Reporting WHO-UMC)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=EC",
        registry_name_es="ARCSA / MedlinePlus ES",
        registry_base_url="https://medlineplus.gov/spanish/druginformation.html",
        formulary_note_es="Consultar Cuadro Nacional de Medicamentos Básicos (CNMB) y genéricos locales.",
    ),
    "UY": NationalPortals(
        adr_portal_name_es="Unidad de Farmacovigilancia MSP Uruguay",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=UY",
        registry_name_es="MSP Uruguay / MedlinePlus ES",
        registry_base_url="https://medlineplus.gov/spanish/druginformation.html",
        formulary_note_es="Confirmar cobertura en Formulario Terapéutico de Medicamentos (FTM / SNIS).",
    ),
    "BR": NationalPortals(
        adr_portal_name_es="VigiMed (ANVISA Brasil)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=BR",
        registry_name_es="Bulário Eletrônico ANVISA",
        registry_base_url="https://consultas.anvisa.gov.br/#/bulario/",
        formulary_note_es="Verificar disponibilidade no SUS / Farmácia Popular (RENAME).",
    ),
    "CR": NationalPortals(
        adr_portal_name_es="Centro Nacional de Farmacovigilancia (Ministerio de Salud CR)",
        adr_portal_url="https://primaryreporting.who-umc.org/Reporting/Reporter?OrganizationID=CR",
        registry_name_es="MedlinePlus ES / CCSS",
        registry_base_url="https://medlineplus.gov/spanish/druginformation.html",
        formulary_note_es="Confirmar disponibilidad en Lista Oficial de Medicamentos (LOM) de la CCSS.",
    ),
    "US": NationalPortals(
        adr_portal_name_es="FDA MedWatch (EE. UU.)",
        adr_portal_url="https://www.accessdata.fda.gov/scripts/medwatch/",
        registry_name_es="MedlinePlus / DailyMed (NLM)",
        registry_base_url="https://dailymed.nlm.nih.gov/dailymed/search.cfm?query=",
        formulary_note_es="Verificar cobertura de formulario con farmacia o aseguradora.",
    ),
}

_DEFAULT_PORTAL = NationalPortals(
    adr_portal_name_es="Notificación oficial de RAM (WHO-UMC / Autoridad Nacional)",
    adr_portal_url="https://www.vigiaccess.org/",
    registry_name_es="MedlinePlus Información de Medicamentos (NIH)",
    registry_base_url="https://medlineplus.gov/spanish/druginformation.html",
    formulary_note_es="Confirmar disponibilidad en genérico o formulario público local con tu médico o farmacéutico.",
)


def get_national_portals(country_iso2: str) -> NationalPortals:
    return NATIONAL_PORTALS_BY_ISO2.get(country_iso2.strip().upper(), _DEFAULT_PORTAL)


def build_official_drug_lookup_url(country_iso2: str, inn_es: str, inn_en: str) -> tuple[str, str]:
    """Return (label_es, official_url) for a drug based on user country."""
    iso = country_iso2.strip().upper()
    if iso == "ES":
        return (
            "Prospecto oficial en CIMA AEMPS",
            f"https://cima.aemps.es/cima/publico/lista.html?nombre={quote_plus(inn_es)}",
        )
    if iso == "CL":
        return (
            "Bioequivalentes y precios (TuFarmacia / ISP)",
            f"https://www.tufarmacia.gob.cl/?s={quote_plus(inn_es)}",
        )
    if iso == "AR":
        return (
            "Vademécum Nacional ANMAT",
            "https://www.argentina.gob.ar/anmat/vademecum",
        )
    if iso == "US":
        return (
            "Ficha oficial DailyMed (NLM/FDA)",
            f"https://dailymed.nlm.nih.gov/dailymed/search.cfm?query={quote_plus(inn_en)}",
        )
    portal = get_national_portals(iso)
    return (portal.registry_name_es, portal.registry_base_url)
