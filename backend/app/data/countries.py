"""Country to CPIC (CC0) biogeographical reference group mapping with admixture transparency."""

from dataclasses import dataclass


BIOGEOGRAPHICAL_GROUP_LABELS_ES: dict[str, str] = {
    "Latino": "Latino / Mestizo Americano",
    "European": "Europeo",
    "East Asian": "Asiático Oriental",
    "Central/South Asian": "Asiático Central / del Sur",
    "African American/Afro-Caribbean": "Afroamericano / Afrocaribeño",
    "Sub-Saharan African": "Africano Subsahariano",
    "Near Eastern": "Medio Oriente / Norte de África",
    "American": "Indígena Americano",
    "Oceanian": "Oceanía",
}


@dataclass(frozen=True)
class CountryInfo:
    iso2: str
    name_es: str
    locale: str
    region: str
    primary_group: str
    secondary_groups: tuple[str, ...]
    admixture_note_es: str


COUNTRIES: dict[str, CountryInfo] = {
    "CL": CountryInfo(
        iso2="CL",
        name_es="Chile",
        locale="es-CL",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "American"),
        admixture_note_es=(
            "La población chilena presenta mestizaje principalmente europeo e indígena americano "
            "(con menor aporte africano). Se usa el grupo biogeográfico de referencia 'Latino' (CPIC CC0) y se "
            "muestra la comparación con 'Europeo' e 'Indígena Americano' en la vista profesional."
        ),
    ),
    "MX": CountryInfo(
        iso2="MX",
        name_es="México",
        locale="es-MX",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "La población mexicana combina ancestría indígena americana, europea y africana en "
            "proporciones variables según la región. Los porcentajes reflejan estimaciones poblacionales "
            "del grupo biogeográfico 'Latino' (CPIC CC0), no un genotipo individual."
        ),
    ),
    "ES": CountryInfo(
        iso2="ES",
        name_es="España",
        locale="es-ES",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Near Eastern", "Latino"),
        admixture_note_es=(
            "Se utiliza el grupo de referencia biogeográfico 'Europeo' (CPIC CC0). Debido a diversidad "
            "regional y migratoria, el riesgo individual solo puede confirmarse mediante un examen farmacogenético."
        ),
    ),
    "AR": CountryInfo(
        iso2="AR",
        name_es="Argentina",
        locale="es-AR",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "American"),
        admixture_note_es=(
            "Argentina presenta una fuerte mezcla europea e indígena americana (con variaciones regionales "
            "marcadas). Se toma 'Latino' como referencia base junto a 'Europeo' en el comparador técnico."
        ),
    ),
    "CO": CountryInfo(
        iso2="CO",
        name_es="Colombia",
        locale="es-CO",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "American", "African American/Afro-Caribbean"),
        admixture_note_es=(
            "Colombia posee un mestizaje tri-ancestral (europeo, indígena americano y afrodescendiente) "
            "con amplia variabilidad entre regiones. Las frecuencias corresponden al grupo biogeográfico 'Latino' (CPIC CC0)."
        ),
    ),
    "PE": CountryInfo(
        iso2="PE",
        name_es="Perú",
        locale="es-PE",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "La población peruana tiene un alto componente indígena americano mezclado con ancestría europea "
            "y menor aporte africano/asiático. Se usa 'Latino' como referencia y se contrasta con 'Indígena Americano'."
        ),
    ),
    "UY": CountryInfo(
        iso2="UY",
        name_es="Uruguay",
        locale="es-UY",
        region="LATAM",
        primary_group="European",
        secondary_groups=("Latino", "American"),
        admixture_note_es=(
            "Uruguay presenta predominio de ancestría europea con aportes indígenas americanos y africanos. "
            "Puedes alternar entre 'Europeo' y 'Latino' en la vista técnica para ver ambos rangos."
        ),
    ),
    "BR": CountryInfo(
        iso2="BR",
        name_es="Brasil",
        locale="pt-BR",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "African American/Afro-Caribbean", "American"),
        admixture_note_es=(
            "Brasil es altamente diverso y tri-ancestral (europeo, africano e indígena americano). "
            "Las frecuencias del grupo 'Latino' sirven como referencia inicial; revisa el comparador poblacional."
        ),
    ),
    "EC": CountryInfo(
        iso2="EC",
        name_es="Ecuador",
        locale="es-EC",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "Ecuador presenta mestizaje predominante indígena americano y europeo, además de comunidades "
            "afroecuatorianas. Las cifras son probabilidades poblacionales de referencia ('Latino')."
        ),
    ),
    "BO": CountryInfo(
        iso2="BO",
        name_es="Bolivia",
        locale="es-BO",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "Bolivia tiene una proporción muy elevada de ancestría indígena americana junto a mestizaje europeo. "
            "Se muestra 'Latino' como referencia principal y 'Indígena Americano' en la comparación poblacional."
        ),
    ),
    "PY": CountryInfo(
        iso2="PY",
        name_es="Paraguay",
        locale="es-PY",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "Paraguay refleja un mestizaje estrecho entre ancestría indígena guaraní y europea. "
            "Las estimaciones corresponden al grupo biogeográfico 'Latino' (CPIC CC0)."
        ),
    ),
    "VE": CountryInfo(
        iso2="VE",
        name_es="Venezuela",
        locale="es-VE",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "African American/Afro-Caribbean", "American"),
        admixture_note_es=(
            "Venezuela combina ancestría europea, indígena americana y africana. Los datos reflejan "
            "frecuencias poblacionales del grupo biogeográfico 'Latino' (CPIC CC0)."
        ),
    ),
    "CR": CountryInfo(
        iso2="CR",
        name_es="Costa Rica",
        locale="es-CR",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "American"),
        admixture_note_es=(
            "Costa Rica presenta mestizaje europeo, indígena americano y afrocaribeño. "
            "Se emplea el grupo biogeográfico 'Latino' (CPIC CC0) como referencia poblacional."
        ),
    ),
    "PA": CountryInfo(
        iso2="PA",
        name_es="Panamá",
        locale="es-PA",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("African American/Afro-Caribbean", "American", "European"),
        admixture_note_es=(
            "Panamá presenta importante diversidad tri-ancestral (indígena americana, afrodescendiente y europea). "
            "Las cifras son referencias poblacionales y no sustituyen un test genético."
        ),
    ),
    "DO": CountryInfo(
        iso2="DO",
        name_es="República Dominicana",
        locale="es-DO",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("African American/Afro-Caribbean", "European"),
        admixture_note_es=(
            "República Dominicana presenta un alto mestizaje afrocaribeño y europeo con componente taíno. "
            "Revisa tanto 'Latino' como 'Afroamericano / Afrocaribeño' en el comparador técnico."
        ),
    ),
    "GT": CountryInfo(
        iso2="GT",
        name_es="Guatemala",
        locale="es-GT",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "Guatemala tiene una alta proporción de ancestría indígena americana junto a mestizaje europeo. "
            "Se muestra 'Latino' como referencia y 'Indígena Americano' en la vista técnica."
        ),
    ),
    "CU": CountryInfo(
        iso2="CU",
        name_es="Cuba",
        locale="es-CU",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "African American/Afro-Caribbean"),
        admixture_note_es=(
            "Cuba combina ancestría europea y africana con menor componente indígena caribeño. "
            "Se usa 'Latino' como referencia base junto a 'Europeo' y 'Afroamericano / Afrocaribeño'."
        ),
    ),
    "HN": CountryInfo(
        iso2="HN",
        name_es="Honduras",
        locale="es-HN",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European", "African American/Afro-Caribbean"),
        admixture_note_es=(
            "Honduras combina ancestría indígena americana, europea y afrocaribeña. "
            "Las estimaciones corresponden al grupo biogeográfico 'Latino' (CPIC CC0)."
        ),
    ),
    "SV": CountryInfo(
        iso2="SV",
        name_es="El Salvador",
        locale="es-SV",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European"),
        admixture_note_es=(
            "El Salvador presenta mestizaje predominante indígena americano y europeo. "
            "Se usa 'Latino' como grupo de referencia poblacional."
        ),
    ),
    "NI": CountryInfo(
        iso2="NI",
        name_es="Nicaragua",
        locale="es-NI",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("American", "European", "African American/Afro-Caribbean"),
        admixture_note_es=(
            "Nicaragua presenta mestizaje indígena americano, europeo y afrocaribeño. "
            "Las cifras corresponden al grupo biogeográfico de referencia 'Latino' (CPIC CC0)."
        ),
    ),
    "PR": CountryInfo(
        iso2="PR",
        name_es="Puerto Rico",
        locale="es-PR",
        region="LATAM",
        primary_group="Latino",
        secondary_groups=("European", "African American/Afro-Caribbean", "American"),
        admixture_note_es=(
            "Puerto Rico posee mestizaje tri-ancestral (europeo, africano e indígena taíno). "
            "Las cifras son estimaciones del grupo biogeográfico 'Latino' (CPIC CC0)."
        ),
    ),
    "US": CountryInfo(
        iso2="US",
        name_es="Estados Unidos",
        locale="en-US",
        region="NORTH_AMERICA",
        primary_group="European",
        secondary_groups=("Latino", "African American/Afro-Caribbean", "East Asian"),
        admixture_note_es=(
            "Estados Unidos es altamente multiétnico. Puedes seleccionar manualmente un grupo biogeográfico "
            "más cercano a tu ancestría en las opciones avanzadas."
        ),
    ),
    "JP": CountryInfo(
        iso2="JP",
        name_es="Japón",
        locale="ja-JP",
        region="EAST_ASIA",
        primary_group="East Asian",
        secondary_groups=("Central/South Asian",),
        admixture_note_es=(
            "Se utiliza el grupo de referencia biogeográfico 'Asia Oriental' (CPIC CC0), que presenta diferencias marcadas "
            "respecto a poblaciones europeas/latinoamericanas en genes como CYP2C19 y HLA-B."
        ),
    ),
    "CN": CountryInfo(
        iso2="CN",
        name_es="China",
        locale="zh-CN",
        region="EAST_ASIA",
        primary_group="East Asian",
        secondary_groups=("Central/South Asian",),
        admixture_note_es=(
            "Se utiliza el grupo de referencia biogeográfico 'Asia Oriental' (CPIC CC0). La variación regional interna existe, "
            "pero ofrece una referencia robusta para variantes frecuentes como CYP2C19*2/*3 y HLA-B*15:02."
        ),
    ),
    "IN": CountryInfo(
        iso2="IN",
        name_es="India",
        locale="en-IN",
        region="SOUTH_ASIA",
        primary_group="Central/South Asian",
        secondary_groups=("East Asian", "Near Eastern"),
        admixture_note_es=(
            "Se utiliza el grupo de referencia biogeográfico 'Asia Central y del Sur' (CPIC CC0), que refleja altas frecuencias "
            "intermedias de variantes en CYP2C19 y CYP2C9."
        ),
    ),
    "PT": CountryInfo(
        iso2="PT",
        name_es="Portugal",
        locale="pt-PT",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Near Eastern", "Sub-Saharan African", "Latino"),
        admixture_note_es=(
            "Se utiliza el grupo biogeográfico 'Europeo' (CPIC CC0) como referencia poblacional base para Portugal."
        ),
    ),
    "GB": CountryInfo(
        iso2="GB",
        name_es="Reino Unido",
        locale="en-GB",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Central/South Asian", "Sub-Saharan African", "East Asian"),
        admixture_note_es=(
            "Reino Unido es altamente multiétnico; se toma 'Europeo' (CPIC CC0) como referencia base y puedes contrastar otros grupos en el comparador técnico."
        ),
    ),
    "CA": CountryInfo(
        iso2="CA",
        name_es="Canadá",
        locale="en-CA",
        region="NORTH_AMERICA",
        primary_group="European",
        secondary_groups=("East Asian", "Central/South Asian", "American"),
        admixture_note_es=(
            "Canadá presenta alta diversidad ancestral; se usa 'Europeo' (CPIC CC0) como referencia inicial con comparador multiétnico."
        ),
    ),
    "AU": CountryInfo(
        iso2="AU",
        name_es="Australia",
        locale="en-AU",
        region="OCEANIA",
        primary_group="European",
        secondary_groups=("East Asian", "Oceanian", "Central/South Asian"),
        admixture_note_es=(
            "Australia combina ancestría europea, asiática y de Oceanía; puedes ajustar el grupo biogeográfico CPIC manualmente si corresponde."
        ),
    ),
    "FR": CountryInfo(
        iso2="FR",
        name_es="Francia",
        locale="fr-FR",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Near Eastern", "Sub-Saharan African"),
        admixture_note_es=(
            "Se utiliza el grupo de referencia biogeográfico 'Europeo' (CPIC CC0) con comparador regional en la vista profesional."
        ),
    ),
    "DE": CountryInfo(
        iso2="DE",
        name_es="Alemania",
        locale="de-DE",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Near Eastern",),
        admixture_note_es=(
            "Se utiliza el grupo biogeográfico 'Europeo' (CPIC CC0) como referencia poblacional."
        ),
    ),
    "IT": CountryInfo(
        iso2="IT",
        name_es="Italia",
        locale="it-IT",
        region="EUROPE",
        primary_group="European",
        secondary_groups=("Near Eastern",),
        admixture_note_es=(
            "Se utiliza el grupo biogeográfico 'Europeo' (CPIC CC0) como referencia poblacional."
        ),
    ),
    "PH": CountryInfo(
        iso2="PH",
        name_es="Filipinas",
        locale="en-PH",
        region="SOUTHEAST_ASIA",
        primary_group="East Asian",
        secondary_groups=("Oceanian", "Central/South Asian"),
        admixture_note_es=(
            "Se utiliza el grupo 'Asia Oriental' (CPIC CC0) como referencia poblacional (alta relevancia en CYP2C19 y HLA-B*15:02)."
        ),
    ),
    "ZA": CountryInfo(
        iso2="ZA",
        name_es="Sudáfrica",
        locale="en-ZA",
        region="AFRICA",
        primary_group="Sub-Saharan African",
        secondary_groups=("European", "Central/South Asian"),
        admixture_note_es=(
            "Sudáfrica es altamente diversa; se usa 'África Subsahariana' (CPIC CC0) como referencia base con comparador multiétnico."
        ),
    ),
}

REGION_COUNTRY_CODES: dict[str, list[str]] = {
    "LATAM": [
        "CL", "MX", "AR", "CO", "PE", "UY", "BR", "EC", "BO", "PY",
        "VE", "CR", "PA", "DO", "GT", "CU", "HN", "SV", "NI", "PR",
    ],
    "EUROPE": ["ES", "PT", "GB", "FR", "DE", "IT", "NL", "BE", "SE", "PL", "CH", "AT"],
    "NORTH_AMERICA": ["US", "CA"],
    "OCEANIA": ["AU", "NZ"],
    "EAST_ASIA": ["JP", "CN", "KR", "TW"],
    "SOUTHEAST_ASIA": ["PH", "SG", "MY", "TH"],
    "SOUTH_ASIA": ["IN", "PK", "BD"],
    "AFRICA": ["ZA", "NG", "KE", "GH"],
}

REGION_LABELS_ES: dict[str, str] = {
    "LATAM": "Latinoamérica",
    "EUROPE": "Europa",
    "NORTH_AMERICA": "Norteamérica",
    "OCEANIA": "Oceanía",
    "EAST_ASIA": "Asia Oriental",
    "SOUTHEAST_ASIA": "Sudeste Asiático",
    "SOUTH_ASIA": "Asia del Sur",
    "AFRICA": "África",
}


# Regional Iberoamerican pharmacogenomics context (RIBEF-CEIBA / MESTIFAR / INMEGEN / RELIVAF / Refargen / SEFF)
# Supplements CPIC's aggregated "Latino" bucket with documented tri-ancestral heterogeneity.
_RIBEF_ANDINO_MESO = (
    "Evidencia RIBEF-CEIBA / INMEGEN (Mesoamérica y Región Andina): en poblaciones con alta ancestría indígena americana "
    "el alelo NUDT15*3 (tiopurinas) alcanza 10–19% (vs <1% en Europa) y CYP2C19*17 (RM/UM) es menos frecuente que en el promedio "
    "poblacional 'Latino' (CPIC CC0); contrastar siempre el comparador con 'Indígena Americano'."
)
_RIBEF_CONO_SUR = (
    "Evidencia RIBEF / RELIVAF (Cono Sur): gradiente europeo-amerindio relevante según región; alta sensibilidad poblacional "
    "a acenocumarol/warfarina (CYP2C9 + VKORC1) y presencia relevante de NUDT15 en población con mayor componente indígena."
)
_RIBEF_CARIBE_TRI = (
    "Evidencia RIBEF-CEIBA / Refargen (Caribe y zonas tri-ancestrales afrodescendientes): mayor frecuencia de variantes "
    "de origen africano como CYP2D6*17/*29, CYP3A5*1 (expresor), HLA-B*58:01 (~6–7,5%) y deficiencia de G6PD (~8–11%); "
    "revisar comparador 'Afroamericano / Afrocaribeño'."
)
_RIBEF_ESPANA = (
    "Referencia España (SEFF / AEMPS MUH 16/2024): alineado con la Base de Datos de Biomarcadores Farmacogenómicos AEMPS "
    "y la Cartera Común de Farmacogenómica del SNS (cgen.sanidad.gob.es)."
)

RIBEF_SUBREGION_NOTES_ES: dict[str, str] = {
    "MX": _RIBEF_ANDINO_MESO,
    "PE": _RIBEF_ANDINO_MESO,
    "BO": _RIBEF_ANDINO_MESO,
    "EC": _RIBEF_ANDINO_MESO,
    "GT": _RIBEF_ANDINO_MESO,
    "SV": _RIBEF_ANDINO_MESO,
    "HN": _RIBEF_ANDINO_MESO,
    "NI": _RIBEF_ANDINO_MESO,
    "CL": _RIBEF_CONO_SUR,
    "AR": _RIBEF_CONO_SUR,
    "UY": _RIBEF_CONO_SUR,
    "PY": _RIBEF_CONO_SUR,
    "DO": _RIBEF_CARIBE_TRI,
    "CU": _RIBEF_CARIBE_TRI,
    "PR": _RIBEF_CARIBE_TRI,
    "CO": _RIBEF_CARIBE_TRI,
    "VE": _RIBEF_CARIBE_TRI,
    "PA": _RIBEF_CARIBE_TRI,
    "BR": _RIBEF_CARIBE_TRI,
    "CR": _RIBEF_CARIBE_TRI,
    "ES": _RIBEF_ESPANA,
}


def get_ribef_subregion_note(iso2: str) -> str | None:
    return RIBEF_SUBREGION_NOTES_ES.get((iso2 or "").upper())


def get_country(iso2: str) -> CountryInfo:
    code = (iso2 or "CL").upper()
    return COUNTRIES.get(code, COUNTRIES["CL"])
