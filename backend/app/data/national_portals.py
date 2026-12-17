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
        formulary_note_es="Verificar disponibilidad en SUS / Farmácia Popular (RENAME).",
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
    "PT": NationalPortals(
        adr_portal_name_es="Portal RAM (INFARMED Portugal)",
        adr_portal_url="https://www.infarmed.pt/web/infarmed/submissaoram",
        registry_name_es="Infomed (INFARMED)",
        registry_base_url="https://extranet.infarmed.pt/INFOMED-fo/",
        formulary_note_es="Verificar cobertura pública SNS y genéricos DCI en Infomed (INFARMED).",
    ),
    "GB": NationalPortals(
        adr_portal_name_es="MHRA Yellow Card (Reino Unido)",
        adr_portal_url="https://yellowcard.mhra.gov.uk/",
        registry_name_es="emc / NHS Medicines A–Z",
        registry_base_url="https://www.medicines.org.uk/emc/search?q=",
        formulary_note_es="Confirmar guías clínicas NICE y disponibilidad en formulario NHS local.",
    ),
    "CA": NationalPortals(
        adr_portal_name_es="MedEffect Canada (Health Canada)",
        adr_portal_url="https://www.canada.ca/en/health-canada/services/drugs-health-products/medeffect-canada.html",
        registry_name_es="Health Canada Drug Product Database (DPD)",
        registry_base_url="https://health-products.canada.ca/dpd-bdpp/",
        formulary_note_es="Verificar cobertura provincial del formulario farmacéutico canadiense.",
    ),
    "AU": NationalPortals(
        adr_portal_name_es="TGA Adverse Event Reporting (Australia)",
        adr_portal_url="https://www.tga.gov.au/safety/reporting-problems",
        registry_name_es="TGA ARTG / Pharmaceutical Benefits Scheme (PBS)",
        registry_base_url="https://www.pbs.gov.au/pbs/search?term=",
        formulary_note_es="Confirmar cobertura PBS y ficha oficial en TGA Australia.",
    ),
    "FR": NationalPortals(
        adr_portal_name_es="Signalement Santé (ANSM Francia)",
        adr_portal_url="https://signalement.social-sante.gouv.fr/",
        registry_name_es="Base de Données Publique des Médicaments (BDPM)",
        registry_base_url="https://base-donnees-publique.medicaments.gouv.fr/",
        formulary_note_es="Consultar reembolso Assurance Maladie y ficha oficial ANSM/HAS.",
    ),
    "DE": NationalPortals(
        adr_portal_name_es="Nebenwirkungen Melden (BfArM / PEI Alemania)",
        adr_portal_url="https://nebenwirkungen.bund.de/",
        registry_name_es="BfArM / PharmNet.Bund",
        registry_base_url="https://www.pharmnet-bund.de/",
        formulary_note_es="Confirmar cobertura GKV y ficha oficial Fachinformation (BfArM).",
    ),
    "IT": NationalPortals(
        adr_portal_name_es="VigiFarmaco (AIFA Italia)",
        adr_portal_url="https://servizionline.aifa.gov.it/schedasegnalazioni/",
        registry_name_es="Banca Dati Farmaci AIFA",
        registry_base_url="https://medicinali.aifa.gov.it/",
        formulary_note_es="Verificar clase SSN (Classe A/C) y ficha oficial en Banca Dati AIFA.",
    ),
    "IN": NationalPortals(
        adr_portal_name_es="PvPI Pharmacovigilance (IPC India)",
        adr_portal_url="https://www.ipc.gov.in/",
        registry_name_es="CDSCO / NLEM India",
        registry_base_url="https://cdsco.gov.in/",
        formulary_note_es="Verificar disponibilidad en National List of Essential Medicines (NLEM).",
    ),
    "PH": NationalPortals(
        adr_portal_name_es="FDA Philippines Pharmacovigilance",
        adr_portal_url="https://www.fda.gov.ph/pharmacovigilance/",
        registry_name_es="FDA Philippines Verification Portal / PNF",
        registry_base_url="https://verification.fda.gov.ph/",
        formulary_note_es="Verificar disponibilidad en Philippine National Formulary (PNF).",
    ),
    "ZA": NationalPortals(
        adr_portal_name_es="SAHPRA Med Safety (Sudáfrica)",
        adr_portal_url="https://www.sahpra.org.za/health-products-vigilance/",
        registry_name_es="SAHPRA Registered Health Products",
        registry_base_url="https://www.sahpra.org.za/",
        formulary_note_es="Confirmar disponibilidad en Standard Treatment Guidelines / EML Sudáfrica.",
    ),
}


def _hydrate_missing_portals_from_health_systems() -> None:
    """Ensure all 34 supported countries have verified official ADR/registry portals (Fase G0 · v2.17.0)."""
    from app.data.country_health_systems import COUNTRY_HEALTH_SYSTEMS

    for iso2, spec in COUNTRY_HEALTH_SYSTEMS.items():
        if iso2 not in NATIONAL_PORTALS_BY_ISO2:
            NATIONAL_PORTALS_BY_ISO2[iso2] = NationalPortals(
                adr_portal_name_es=spec.adr_portal_name_es,
                adr_portal_url=spec.adr_portal_url,
                registry_name_es=spec.registry_name_es,
                registry_base_url=spec.registry_base_url,
                formulary_note_es=spec.formulary_note_es,
            )


_hydrate_missing_portals_from_health_systems()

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
