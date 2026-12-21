"""Canonical PASCAL-Rx Contract Exporter (v2.27.0) — Single Source of Truth for Pascal Clínico Sync.

Exports Concomitant Pascal's full Clean-Room Knowledge Cube (1,169 INNs + canonical FDCs +
vaccines + optional isolated `clinical_bridge_only` hospital supportive entries) in the exact
contract format expected by Pascal Clínico (`clinico.drugsconcomitant.com`, `core/rx_contract_v21.js`
/ `core/concomitant_bridge.js` / `core/validator.js`).

INVARIANTS:
- Zero fabricated quantitative PK parameters (AUCR, fm_h, CL, Vd) or invented numeric doses.
- 100% bit-for-bit retention of all 30 v2.1.0-seed pinned drugs (zero tag/route/guardrail regressions).
- Every drug key matches `SNAKE_ID_RE = /^[a-z][a-z0-9_]{2,63}$/`.
- Every `route` and `available_routes` entry is inside Pascal Clínico's closed `VALID_ROUTES_RX`.
- Every emitted tag belongs to the closed `VALID_RX_TAGS` taxonomy (seed ∪ `atc_class_matrix`).
- `snapshot_sha256` matches `core/sha256.js:canonicalJson` (`sort_keys=True, ensure_ascii=True`).
- `clinical_bridge_only` entries come exclusively from `clinico_supportive_contract.py` and NEVER
  enter `DRUG_CATALOG` or Concomitant Pascal's consumer UX.
"""

from __future__ import annotations

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from app.config import settings
from app.data.clinico_supportive_contract import (
    CLINICO_SUPPORTIVE_ALIAS_TO_ID,
    CLINICO_SUPPORTIVE_CATALOG,
    CLINICO_SUPPORTIVE_EXTRA_DRUG_ALIASES,
)
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import (
    ENZYME_ROLES_BY_DRUG,
    HEPATIC_ALERTS_ES,
    PD_RISK_TAGS,
    RENAL_ALERTS_ES,
)
from app.data.ddi_curated import CURATED_DDIS
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, DrugEntry, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import FREQUENCY_DOSES_PER_DAY, POSOLOGY_CURATED_TIER1
from app.data.transversal_meta import NARROW_THERAPEUTIC_INDEX_NOTES_ES, TRANSVERSAL_META_BY_INN


SNAKE_ID_RE = re.compile(r"^[a-z][a-z0-9_]{2,63}$")
VALID_ROUTES_RX = frozenset({"oral", "enteral_tube", "iv", "sc", "im", "transdermal", "inhaled", "sublingual"})

BASELINE_PATH = Path(__file__).resolve().parent.parent / "data" / "rx_contract_v21_baseline.json"

# Primary key pins to guarantee 100% compatibility with v2.1 seed IDs and SNAKE_ID_RE
_INN_TO_PINNED_ID: dict[str, str] = {
    "valproic acid": "valproate",
    "5-htp": "five_htp",
}

# Canonical FDC keys heavily referenced in Pascal Clínico treatment lines
_CLINICO_CANONICAL_FDC_SPECS: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...], str, tuple[str, ...], tuple[str, ...]], ...] = (
    ("amoxicillin_clavulanate", "Amoxicilina / Ácido clavulánico", ("amoxicillin", "clavulanate"), ("J01CR02",), "oral", ("oral", "iv", "enteral_tube"), ("amoxicillin_clavulanate", "amoxicillin-clavulanate", "amoxicilina_clavulanico")),
    ("ampicillin_sulbactam", "Ampicilina / Sulbactam", ("ampicillin", "sulbactam"), ("J01CR01",), "iv", ("iv", "im"), ("ampicillin_sulbactam", "ampicillin-sulbactam")),
    ("sulfamethoxazole_trimethoprim", "Trimetoprim / Sulfametoxazol (Cotrimoxazol)", ("sulfamethoxazole", "trimethoprim"), ("J01EE01",), "oral", ("oral", "iv", "enteral_tube"), ("sulfamethoxazole_trimethoprim", "trimethoprim_sulfamethoxazole", "trimethoprim-sulfamethoxazole")),
    ("budesonide_formoterol", "Budesonida / Formoterol", ("budesonide", "formoterol"), ("R03AK07",), "inhaled", ("inhaled",), ("budesonide_formoterol",)),
    ("salbutamol_ipratropium", "Salbutamol / Bromuro de ipratropio", ("salbutamol", "ipratropium"), ("R03AL02",), "inhaled", ("inhaled",), ("salbutamol_ipratropium",)),
    ("tiotropium_olodaterol", "Tiotropio / Olodaterol", ("tiotropium", "olodaterol"), ("R03AL06",), "inhaled", ("inhaled",), ("tiotropium_olodaterol",)),
    ("tenofovir_disoproxil_emtricitabine", "Tenofovir disoproxilo / Emtricitabina", ("tenofovir disoproxil", "emtricitabine"), ("J05AR03",), "oral", ("oral",), ("tenofovir_disoproxil_emtricitabine", "tenofovir_emtricitabine")),
    ("dolutegravir_tenofovir_emtricitabine", "Dolutegravir / Tenofovir disoproxilo / Emtricitabina (TLD)", ("dolutegravir", "tenofovir disoproxil", "emtricitabine"), ("J05AR27",), "oral", ("oral",), ("dolutegravir_tenofovir_emtricitabine",)),
    ("bictegravir_emtricitabine_taf", "Bictegravir / Emtricitabina / Tenofovir alafenamida", ("bictegravir", "emtricitabine", "tenofovir alafenamide"), ("J05AR20",), "oral", ("oral",), ("bictegravir_emtricitabine_taf",)),
    ("artemether_lumefantrine", "Arteméter / Lumefantrina", ("artemether", "lumefantrine"), ("P01BF01",), "oral", ("oral",), ("artemether_lumefantrine", "artemether-lumefantrine")),
    ("atovaquone_proguanil", "Atovacuona / Proguanil", ("atovaquone", "proguanil"), ("P01BB51",), "oral", ("oral",), ("atovaquone_proguanil",)),
    ("buprenorphine_naloxone", "Buprenorfina / Naloxona", ("buprenorphine", "naloxone"), ("N07BC51",), "sublingual", ("sublingual",), ("buprenorphine_naloxone",)),
    ("sofosbuvir_velpatasvir", "Sofosbuvir / Velpatasvir", ("sofosbuvir", "velpatasvir"), ("J05AP55",), "oral", ("oral",), ("sofosbuvir_velpatasvir",)),
    ("glecaprevir_pibrentasvir", "Glecaprevir / Pibrentasvir", ("glecaprevir", "pibrentasvir"), ("J05AP57",), "oral", ("oral",), ("glecaprevir_pibrentasvir",)),
    ("elexacaftor_tezacaftor_ivacaftor", "Elexacaftor / Tezacaftor / Ivacaftor", ("elexacaftor", "tezacaftor", "ivacaftor"), ("R07AX32",), "oral", ("oral",), ("elexacaftor_tezacaftor_ivacaftor",)),
    ("doxylamine_pyridoxine", "Doxilamina / Piridoxina", ("doxylamine", "pyridoxine"), ("R06AA59",), "oral", ("oral",), ("doxylamine_pyridoxine",)),
    ("ethinylestradiol_levonorgestrel", "Etinilestradiol / Levonorgestrel", ("ethinyl estradiol", "levonorgestrel"), ("G03AA07",), "oral", ("oral",), ("ethinylestradiol_levonorgestrel", "anticonceptivos_orales")),
    ("drospirenone_ethinylestradiol", "Drospirenona / Etinilestradiol", ("drospirenone", "ethinyl estradiol"), ("G03AA12",), "oral", ("oral",), ("drospirenone_ethinylestradiol",)),
    ("adapalene_benzoyl_peroxide", "Adapaleno / Peróxido de benzoilo", ("adapalene", "benzoyl peroxide"), ("D10AD53",), "transdermal", ("transdermal",), ("adapalene_benzoyl_peroxide",)),
    ("calcipotriol_betamethasone", "Calcipotriol / Betametasona tópico", ("calcipotriol", "betamethasone"), ("D05AX52",), "transdermal", ("transdermal",), ("calcipotriol_betamethasone",)),
    ("ciprofloxacin_dexamethasone_otic", "Ciprofloxacino / Dexametasona ótico", ("ciprofloxacin", "dexamethasone"), ("S02CA06",), "transdermal", ("transdermal",), ("ciprofloxacin_dexamethasone_otic",)),
    ("lidocaine_prilocaine", "Lidocaína / Prilocaína tópico (EMLA)", ("lidocaine", "prilocaine"), ("N01BB20",), "transdermal", ("transdermal",), ("lidocaine_prilocaine",)),
    ("insulin_nph_lispro", "Insulina NPH / Lispro", ("insulin isophane", "insulin lispro"), ("A10AD04", "A10AC01", "A10AB04"), "sc", ("sc",), ("insulin_nph_lispro",)),
)

# Vaccine bridge stubs referenced in Pascal Clínico treatment lines
_CLINICO_VACCINE_STUBS: tuple[tuple[str, str, str, tuple[str, ...], str, tuple[str, ...]], ...] = (
    ("meningococcal_conjugate_vaccine_acwy", "Vacuna antimeningocócica conjugada MenACWY", "meningococcal conjugate vaccine acwy", ("J07AH08",), "im", ("im",)),
    ("pneumococcal_conjugate_vaccine_pcv20", "Vacuna antineumocócica conjugada PCV20", "pneumococcal conjugate vaccine pcv20", ("J07AL02",), "im", ("im",)),
    ("rabies_vaccine", "Vacuna antirrábica inactivada", "rabies vaccine", ("J07BG01",), "im", ("im", "sc")),
)

# Explicit CP PD tag -> PASCAL-Rx VALID_RX_TAGS mapping (strictly vetted)
_PD_TO_RX_TAGS: dict[str, tuple[str, ...]] = {
    "qt_shortening": ("QT_SHORTENING",),
    "serotonergic": ("SEROTONERGIC",),
    "serotonin_syndrome": ("SEROTONERGIC",),
    "nsaid": ("NSAID",),
    "gi_bleed": ("BLEED_GI",),
    "nephrotoxic": ("NEPHROTOXIC",),
    "nephrotox_nsaid": ("NEPHROTOXIC",),
    "nephrotox_cni": ("NEPHROTOXIC",),
    "nephrotoxic_triple_whammy": ("NEPHROTOXIC",),
    "anticoagulant": ("ANTICOAGULANT",),
    "antiplatelet": ("ANTIPLATELET",),
    "raas_blocker": ("RAAS_BLOCKER",),
    "raasi": ("RAAS_BLOCKER",),
    "ace_inhibitor": ("ACE_INHIBITOR", "RAAS_BLOCKER"),
    "arb": ("ARB", "RAAS_BLOCKER"),
    "arni": ("ARNI", "RAAS_BLOCKER"),
    "beta_blocker": ("BETA_BLOCKER",),
    "nonselective_beta_blocker": ("NONSELECTIVE_BETA_BLOCKER",),
    "bradycardia_av_block": ("BRADYCARDIC_AV_BLOCK",),
    "negative_inotrope": ("NEGATIVE_INOTROPE",),
    "k_depleting_diuretic": ("K_DEPLETING",),
    "potassium_sparing_diuretic": ("K_SPARING_DIURETIC",),
    "hyperkalemia": ("HYPERKALEMIC",),
    "opioid": ("OPIOID", "CNS_RESP_DEPRESSANT"),
    "benzo": ("BENZODIAZEPINE", "CNS_RESP_DEPRESSANT"),
    "benzodiazepine": ("BENZODIAZEPINE", "CNS_RESP_DEPRESSANT"),
    "cns_depression": ("SEDATIVE_FRID",),
    "cns_depressant": ("SEDATIVE_FRID",),
    "anticholinergic": ("ANTICHOLINERGIC",),
    "antipsychotic": ("ANTIPSYCHOTIC",),
    "myelosuppression": ("MYELOSUPPRESSIVE",),
    "statin": ("STATIN",),
    "ppi": ("PPI",),
    "corticosteroid": ("SYSTEMIC_CORTICOSTEROID",),
    "fluoroquinolone": ("FLUOROQUINOLONE",),
    "aminoglycoside": ("AMINOGLYCOSIDE",),
    "beta2_agonist": ("BRONCHODILATOR_BETA2",),
    "nitrate": ("NITRATE_VASODILATOR",),
    "pde5_inhibitor": ("PDE5_INHIBITOR",),
    "lithium": ("LITHIUM_NTI", "NTI_TDM"),
    "methotrexate": ("METHOTREXATE_NTI", "NTI_TDM"),
    "gastric_ph_dependent": ("PH_DEPENDENT_ABSORPTION",),
    "sglt2": ("SGLT2_INHIBITOR",),
    "teratogen": ("TERATOGEN_PREGNANCY",),
    "antihypertensive": ("ANTIHYPERTENSIVE",),
}

# Drugs with conditional-only QT (avoid over-firing QT_KNOWN stacking)
_QT_CONDITIONAL_INNS = frozenset({"quetiapine", "posaconazole", "octreotide", "fluoxetine", "sertraline", "venlafaxine", "metoclopramide", "trazodone", "diphenhydramine"})
_CYP3A4_MBI_INNS = frozenset({"clarithromycin", "erythromycin", "ritonavir", "cobicistat", "nirmatrelvir/ritonavir"})
_CYP2D6_MBI_INNS = frozenset({"paroxetine", "fluoxetine"})
_MAOI_REVERSIBLE_INNS = frozenset({"linezolid", "methylthioninium chloride", "moclobemide"})

_DUAL_PO_IV_INNS = frozenset({
    "acetaminophen", "acyclovir", "amiodarone", "amoxicillin", "azithromycin", "ciprofloxacin",
    "clarithromycin", "clindamycin", "dexamethasone", "diazepam", "digoxin", "doxycycline",
    "erythromycin", "esomeprazole", "fluconazole", "furosemide", "haloperidol", "hydrocortisone",
    "ibuprofen", "isavuconazole", "labetalol", "levetiracetam", "levofloxacin", "linezolid",
    "lorazepam", "methylprednisolone", "metoclopramide", "metronidazole", "morphine", "moxifloxacin",
    "omeprazole", "ondansetron", "pantoprazole", "phenytoin", "prednisolone", "propranolol",
    "rifampin", "thiamine", "tranexamic acid", "valproic acid", "vancomycin", "voriconazole",
})


@lru_cache(maxsize=1)
def _load_v21_baseline() -> dict[str, Any]:
    return json.loads(BASELINE_PATH.read_text(encoding="utf-8"))


def slugify_inn_to_rx_id(inn_en: str) -> str:
    clean = inn_en.strip().lower()
    if clean in _INN_TO_PINNED_ID:
        return _INN_TO_PINNED_ID[clean]
    slug = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")
    if not slug or not slug[0].isalpha():
        slug = f"rx_{slug}"
    slug = slug[:64]
    if not SNAKE_ID_RE.match(slug):
        raise ValueError(f"Generated invalid SNAKE_ID_RE key {slug!r} for INN {inn_en!r}")
    return slug


def canonical_json_ascii(val: Any) -> str:
    """Bit-for-bit identical to Pascal Clínico `core/sha256.js:canonicalJson`."""
    return json.dumps(val, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def compute_snapshot_sha256(snapshot: dict[str, Any]) -> str:
    without_hash = {k: v for k, v in snapshot.items() if k != "snapshot_sha256"}
    return hashlib.sha256(canonical_json_ascii(without_hash).encode("utf-8")).hexdigest()[:16]


def _infer_atc_matrix_tags(atc_codes: list[str], atc_rules: list[dict[str, Any]]) -> set[str]:
    tags: set[str] = set()
    for rule in atc_rules:
        pref = rule.get("atc_prefix", "")
        excludes = set(rule.get("exclude_atc_codes") or ())
        for code in atc_codes:
            if code.startswith(pref) and code not in excludes:
                tags.update(rule.get("inferred_tags") or ())
    return tags


def _infer_routes(entry: DrugEntry, atc_codes: list[str]) -> tuple[str, list[str]]:
    if entry.available_routes:
        valid = [r for r in entry.available_routes if r in VALID_ROUTES_RX]
        if valid:
            return valid[0], valid

    inn = entry.inn_en.lower()
    spec = POSOLOGY_CURATED_TIER1.get(inn)
    tm = TRANSVERSAL_META_BY_INN.get(inn)
    atc0 = (atc_codes[0] if atc_codes else "").upper()
    routes: list[str] = []

    if inn in _DUAL_PO_IV_INNS:
        routes.extend(["oral", "iv"])
    elif spec and spec.canonical_unit in ("puff",):
        routes.append("inhaled")
    elif atc0.startswith("R03") and inn not in ("montelukast", "theophylline", "roflumilast", "zafirlukast", "doxofylline", "ketotifen"):
        routes.append("inhaled")
    elif atc0.startswith("A10A"):
        routes.append("sc")
        if "regular" in inn:
            routes.append("iv")
    elif atc0.startswith(("B01AB04", "B01AB05", "B01AB06", "B01AB07", "B01AB08", "B01AB09", "B01AB10", "H05AA", "M05BX04")):
        routes.append("sc")
    elif atc0.startswith(("D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D10", "D11", "S01", "S02", "M02")) or (
        spec and spec.canonical_unit in ("aplicación", "gota_oft", "parche", "mcg/h")
    ):
        routes.append("transdermal")
    elif atc0.startswith((
        "J01DH", "J01GB", "J01DD", "J01DE", "J01CR05", "J01XA01", "J02AA", "J02AX",
        "B01AD", "B02BD", "C01CA", "J06AA", "J06BA", "J06BB", "B05AA", "B05XA", "B05BC", "B05BA",
        "L01AA", "L01CA", "L01CD", "L01DA", "L01DB", "L01FF", "L01XA", "L01FA", "L01FX",
        "A16AB", "V03AB", "V03AF",
    )):
        routes.append("iv")
    elif atc0.startswith(("L04AB", "L04AC")):
        routes.extend(["sc", "iv"])
    else:
        routes.append("oral")

    if "oral" in routes and not (tm and tm.schedule.do_not_crush) and "enteral_tube" not in routes:
        # Keep enteral_tube only for crushable oral agents when helpful
        if spec and spec.allow_tablet_split:
            routes.append("enteral_tube")

    dedup = [r for r in dict.fromkeys(routes) if r in VALID_ROUTES_RX] or ["oral"]
    return dedup[0], dedup


def _derive_daily_dose_mg(inn_en: str) -> float | None:
    spec = POSOLOGY_CURATED_TIER1.get(inn_en)
    if not spec or not spec.typical_regimens:
        return None
    adult_regs = [r for r in spec.typical_regimens if r.population == "adult"]
    reg = adult_regs[0] if adult_regs else spec.typical_regimens[0]
    unit = reg.unit
    if unit not in ("mg", "g", "mcg"):
        return None
    per_day = FREQUENCY_DOSES_PER_DAY.get(reg.frequency_code)
    if per_day is None or per_day <= 0:
        return None
    # Do not invent fractional daily averages for weekly/monthly/single-dose hospital infusions
    if per_day < 0.5:
        return None
    val_mg = reg.dose_value * (1000.0 if unit == "g" else (0.001 if unit == "mcg" else 1.0))
    return round(val_mg * per_day, 4)


def _derive_tags(
    entry: DrugEntry,
    atc_codes: list[str],
    valid_rx_tags: set[str],
    atc_rules: list[dict[str, Any]],
) -> list[str]:
    inn = entry.inn_en.lower()
    tags: set[str] = set()

    # 1. Fold ATC_CLASS_SAFETY_MATRIX rules
    tags |= _infer_atc_matrix_tags(atc_codes, atc_rules)

    # 2. Fold ENZYME_ROLES_BY_DRUG
    enz_roles = ENZYME_ROLES_BY_DRUG.get(inn, ())
    is_3a4_sub = False
    is_pgp_sub = False
    for er in enz_roles:
        enz = er.enzyme.upper()
        if enz == "CYP3A4":
            if er.role == "inhibitor" and er.strength == "strong":
                tags.add("CYP3A4_STRONG_INH")
                if inn in _CYP3A4_MBI_INNS:
                    tags.add("CYP3A4_STRONG_MBI")
            elif er.role == "inhibitor" and er.strength == "moderate":
                tags.add("CYP3A4_MOD_INH")
            elif er.role == "inducer" and er.strength == "strong":
                tags.add("CYP3A4_STRONG_IND")
            elif er.role == "inducer" and er.strength == "moderate":
                tags.add("CYP3A4_IND_MODERATE")
            elif er.role == "substrate" and er.strength in ("sensitive", "major"):
                tags.add("CYP3A4_SUBSTRATE")
                is_3a4_sub = True
        elif enz == "CYP1A2" and er.role == "inhibitor" and er.strength == "strong":
            tags.add("CYP1A2_STRONG_INH")
        elif enz == "CYP2C9":
            if er.role == "inhibitor" and er.strength in ("strong", "moderate"):
                tags.add("CYP2C9_INH")
            elif er.role == "substrate" and er.strength in ("sensitive", "major"):
                tags.add("CYP2C9_SUBSTRATE")
        elif enz == "CYP2C19" and er.role == "inhibitor" and er.strength in ("strong", "moderate") and inn in ("omeprazole", "esomeprazole"):
            tags.add("CYP2C19_MBI")
        elif enz == "CYP2D6":
            if er.role == "inhibitor" and er.strength == "strong" and inn in _CYP2D6_MBI_INNS:
                tags.add("CYP2D6_STRONG_MBI")
            elif er.role == "substrate" and er.is_prodrug_activation:
                tags.add("PRODRUG_CYP2D6")
        elif enz == "P-GP":
            if er.role == "inhibitor" and er.strength in ("strong", "moderate"):
                tags.add("PGP_INH")
            elif er.role == "substrate" and er.strength in ("sensitive", "major"):
                tags.add("PGP_SUBSTRATE")
                is_pgp_sub = True
        elif "SLCO1B1" in enz or "OATP1B1" in enz:
            if er.role == "inhibitor" and er.strength in ("strong", "moderate"):
                tags.add("OATP1B1_INH")
            elif er.role == "substrate" and er.strength in ("sensitive", "major"):
                tags.add("OATP1B1_SUBSTRATE")
        elif enz in ("ABCG2", "BCRP") and er.role == "substrate" and er.strength in ("sensitive", "major"):
            tags.add("BCRP_SUBSTRATE")

    if is_3a4_sub and is_pgp_sub:
        tags.add("CYP3A4_PGP_DUAL_SUBSTRATE")

    # 3. Fold PD_RISK_TAGS
    for pd_tag in PD_RISK_TAGS.get(inn, ()):
        if pd_tag == "qt_prolongation":
            tags.add("QT_CONDITIONAL" if inn in _QT_CONDITIONAL_INNS else "QT_KNOWN")
        elif pd_tag == "ssri":
            if any(c.startswith("N06AB") for c in atc_codes):
                tags.update(("SSRI", "SSRI_OR_SNRI", "SEROTONERGIC", "ANTIDEPRESSANT"))
            elif any(c.startswith(("N06AX16", "N06AX21", "N06AX23")) for c in atc_codes):
                tags.update(("SNRI", "SSRI_OR_SNRI", "SEROTONERGIC", "ANTIDEPRESSANT"))
        elif pd_tag.lower() in ("maoi", "maoi_activity") and inn in _MAOI_REVERSIBLE_INNS:
            tags.add("MAOI_REVERSIBLE")
        elif pd_tag == "diuretic" and any(c.startswith("C03CA") for c in atc_codes):
            tags.add("LOOP_DIURETIC")
        elif pd_tag == "cation_chelator":
            if any(c.startswith(("A12A", "B03A", "A02A")) for c in atc_codes):
                tags.add("POLYVALENT_CATION")
            else:
                tags.add("CHELATABLE_CATION")
        elif pd_tag in _PD_TO_RX_TAGS:
            tags.update(_PD_TO_RX_TAGS[pd_tag])

    # 4. NTI & chelation schedule metadata
    if inn in NARROW_THERAPEUTIC_INDEX_NOTES_ES:
        tags.add("NTI_TDM")
    tm = TRANSVERSAL_META_BY_INN.get(inn)
    if tm and tm.schedule.separate_cations_h:
        tags.add("CHELATABLE_CATION")
    if inn == "simvastatin":
        tags.add("SIMVASTATIN_SENSITIVE_3A4")
    if inn == "valproic acid":
        tags.add("VALPROATE")

    # Restrict strictly to closed VALID_RX_TAGS taxonomy for 100% Pascal Clínico validator compliance
    return sorted(t for t in tags if t in valid_rx_tags)


@lru_cache(maxsize=16)
def build_pascal_rx_contract(
    include_supplements: bool = True,
    include_combos: bool = True,
    include_supportive: bool = True,
    include_atc_matrix: bool = True,
) -> dict[str, Any]:
    """Build deterministic canonical PASCAL-Rx contract snapshot compatible with Pascal Clínico v12+."""
    baseline = _load_v21_baseline()
    seed_drugs: dict[str, dict[str, Any]] = baseline["snapshot"]["drugs"]
    hard_guardrails: list[dict[str, Any]] = baseline["snapshot"]["hard_guardrails"]
    atc_matrix: dict[str, Any] = baseline["atc_class_matrix"]
    atc_rules: list[dict[str, Any]] = atc_matrix.get("atc_tag_rules", [])

    # Build closed VALID_RX_TAGS set from seed drugs + atc_class_matrix
    valid_rx_tags: set[str] = set()
    for sd in seed_drugs.values():
        valid_rx_tags.update(sd.get("tags") or ())
    for rule in atc_rules:
        valid_rx_tags.update(rule.get("inferred_tags") or ())

    # Count curated DDIs per INN for honest richness metadata
    ddi_counts: dict[str, int] = {}
    for rule in CURATED_DDIS:
        ddi_counts[rule.drug_a] = ddi_counts.get(rule.drug_a, 0) + 1
        ddi_counts[rule.drug_b] = ddi_counts.get(rule.drug_b, 0) + 1

    drugs_out: dict[str, dict[str, Any]] = {}
    id_aliases: dict[str, str] = {}

    # 1. Emit all 1,169 INNs from DRUG_CATALOG
    for entry in sorted(DRUG_CATALOG, key=lambda d: d.inn_en):
        if not include_supplements and entry.product_category == "supplement":
            continue
        inn = entry.inn_en.lower()
        rx_id = slugify_inn_to_rx_id(inn)
        atc_list = list(dict.fromkeys([entry.atc_code, *getattr(entry, "secondary_atc_codes", ())]))
        in_pos = inn in POSOLOGY_CURATED_TIER1
        has_clinical_rules = bool(
            ddi_counts.get(inn, 0) > 0
            or ENZYME_ROLES_BY_DRUG.get(inn)
            or PD_RISK_TAGS.get(inn)
            or CURATED_CPIC_BY_DRUG.get(inn)
        )

        # Preserve pinned v2.1 seed fields cleanly so 0 regressions occur on the 30 seed drugs
        seed = seed_drugs.get(rx_id)
        if seed:
            merged_atc = list(dict.fromkeys([*(seed.get("atc") or ()), *atc_list]))
            merged_tags = sorted(set(seed.get("tags") or ()) | set(_derive_tags(entry, merged_atc, valid_rx_tags, atc_rules)))
            monograph_tier = "tier1_curated"
            drugs_out[rx_id] = {
                "name_es": seed["name_es"],
                "inn_en": inn,
                "rxcui": seed.get("rxcui") or entry.rxcui or "",
                "atc": merged_atc,
                "tags": merged_tags,
                "available_routes": list(seed["available_routes"]),
                "route": seed["route"],
                "daily_dose_mg": seed["daily_dose_mg"],
                "monograph_tier": monograph_tier,
                "product_category": entry.product_category,
                "clinical_bridge_only": False,
                "ddi_count": ddi_counts.get(inn, 0),
                "has_cpic": inn in CURATED_CPIC_BY_DRUG,
                "has_renal_alert": inn in RENAL_ALERTS_ES,
                "has_hepatic_alert": inn in HEPATIC_ALERTS_ES,
            }
        else:
            default_route, avail_routes = _infer_routes(entry, atc_list)
            monograph_tier = (
                "tier1_curated"
                if in_pos
                else ("tier1_hospital_protocol" if has_clinical_rules else "tier2_atc_class")
            )
            drugs_out[rx_id] = {
                "name_es": entry.inn_es,
                "inn_en": inn,
                "rxcui": entry.rxcui or "",
                "atc": atc_list,
                "tags": _derive_tags(entry, atc_list, valid_rx_tags, atc_rules),
                "available_routes": avail_routes,
                "route": default_route,
                "daily_dose_mg": _derive_daily_dose_mg(inn) if in_pos else None,
                "monograph_tier": monograph_tier,
                "product_category": entry.product_category,
                "clinical_bridge_only": False,
                "ddi_count": ddi_counts.get(inn, 0),
                "has_cpic": inn in CURATED_CPIC_BY_DRUG,
                "has_renal_alert": inn in RENAL_ALERTS_ES,
                "has_hepatic_alert": inn in HEPATIC_ALERTS_ES,
            }

        # Populate deterministic id_aliases (snake_case & clean aliases -> rx_id)
        if inn != rx_id:
            id_aliases[inn] = rx_id
            id_aliases[re.sub(r"[^a-z0-9]+", "_", inn).strip("_")] = rx_id
        for al in entry.aliases:
            al_l = al.strip().lower()
            al_sn = re.sub(r"[^a-z0-9]+", "_", al_l).strip("_")
            if al_sn and al_sn != rx_id and al_sn not in drugs_out and al_sn not in id_aliases:
                # Register English/snake_case bridge aliases concisely (skip purely localized brand bloat >48 chars)
                if len(al_sn) <= 48 and ("_" in al_l or " " in al_l or al_sn in ("albuterol", "mesalamine", "ursodiol", "sennosides", "silibinin", "pancrelipase", "phytomenadione", "phytonadione", "cholecalciferol", "cyanocobalamin", "glycopyrrolate", "isoprenaline", "levocarnitine", "retinol", "ivig", "valproate")):
                    id_aliases[al_sn] = rx_id

    # Keep `posaconazole_susp` pinned seed key alongside canonical `posaconazole`
    if "posaconazole_susp" in seed_drugs and "posaconazole_susp" not in drugs_out:
        ps = seed_drugs["posaconazole_susp"]
        drugs_out["posaconazole_susp"] = {
            "name_es": ps["name_es"],
            "inn_en": "posaconazole",
            "rxcui": ps["rxcui"],
            "atc": list(ps["atc"]),
            "tags": sorted(ps["tags"]),
            "available_routes": list(ps["available_routes"]),
            "route": ps["route"],
            "daily_dose_mg": ps["daily_dose_mg"],
            "monograph_tier": "tier1_curated",
            "product_category": "medication",
            "clinical_bridge_only": False,
            "ddi_count": ddi_counts.get("posaconazole", 0),
            "has_cpic": False,
            "has_renal_alert": "posaconazole" in RENAL_ALERTS_ES,
            "has_hepatic_alert": "posaconazole" in HEPATIC_ALERTS_ES,
        }

    # 2. Emit canonical FDC entries heavily used in Pascal Clínico
    if include_combos:
        for fdc_id, name_es, comp_inns, fdc_atc, route, avail_routes, aliases in _CLINICO_CANONICAL_FDC_SPECS:
            comp_ids = [slugify_inn_to_rx_id(c) for c in comp_inns if c in DRUG_BY_INN_EN]
            merged_tags: set[str] = _infer_atc_matrix_tags(list(fdc_atc), atc_rules)
            for cid in comp_ids:
                if cid in drugs_out:
                    merged_tags.update(drugs_out[cid]["tags"])
            drugs_out[fdc_id] = {
                "name_es": name_es,
                "inn_en": " + ".join(comp_inns),
                "rxcui": "",
                "atc": list(fdc_atc),
                "tags": sorted(t for t in merged_tags if t in valid_rx_tags),
                "available_routes": list(avail_routes),
                "route": route,
                "daily_dose_mg": None,
                "monograph_tier": "tier1_curated",
                "product_category": "combination_fdc",
                "component_drug_ids": comp_ids,
                "clinical_bridge_only": False,
                "ddi_count": sum(ddi_counts.get(c, 0) for c in comp_inns),
                "has_cpic": any(c in CURATED_CPIC_BY_DRUG for c in comp_inns),
                "has_renal_alert": any(c in RENAL_ALERTS_ES for c in comp_inns),
                "has_hepatic_alert": any(c in HEPATIC_ALERTS_ES for c in comp_inns),
            }
            for al in aliases:
                if al != fdc_id:
                    id_aliases[al] = fdc_id

    # 3. Emit the 3 vaccine bridge stubs linked from Pascal Clínico
    for vid, name_es, inn_en, vatc, route, avail_routes in _CLINICO_VACCINE_STUBS:
        drugs_out[vid] = {
            "name_es": name_es,
            "inn_en": inn_en,
            "rxcui": "",
            "atc": list(vatc),
            "tags": sorted(t for t in _infer_atc_matrix_tags(list(vatc), atc_rules) if t in valid_rx_tags),
            "available_routes": list(avail_routes),
            "route": route,
            "daily_dose_mg": None,
            "monograph_tier": "vaccine_schedule",
            "product_category": "vaccine",
            "clinical_bridge_only": False,
            "ddi_count": 0,
            "has_cpic": False,
            "has_renal_alert": False,
            "has_hepatic_alert": False,
        }

    # 4. Emit the 11 isolated `clinical_bridge_only` supportive hospital entities (0% visible to consumer UX!)
    if include_supportive:
        for sup in CLINICO_SUPPORTIVE_CATALOG:
            drugs_out[sup.drug_id] = {
                "name_es": sup.name_es,
                "inn_en": sup.inn_en,
                "rxcui": sup.rxcui or "",
                "atc": list(sup.atc),
                "tags": sorted(t for t in sup.tags if t in valid_rx_tags),
                "available_routes": list(sup.available_routes),
                "route": sup.route,
                "daily_dose_mg": None,
                "monograph_tier": "hospital_supportive_protocol",
                "product_category": "hospital_supportive",
                "clinical_bridge_only": True,
                "clinical_note_es": sup.clinical_note_es,
                "ddi_count": 0,
                "has_cpic": False,
                "has_renal_alert": False,
                "has_hepatic_alert": False,
            }
        for al_key, target_id in CLINICO_SUPPORTIVE_ALIAS_TO_ID.items():
            if al_key != target_id:
                id_aliases[al_key] = target_id
        for al_key, target_id in CLINICO_SUPPORTIVE_EXTRA_DRUG_ALIASES.items():
            if target_id in drugs_out:
                id_aliases[al_key] = target_id

    # Sort deterministically
    sorted_drugs = {k: drugs_out[k] for k in sorted(drugs_out)}
    # Clean aliases pointing to keys present in sorted_drugs (and not shadowing a primary key)
    clean_aliases = {
        k: v
        for k, v in sorted(id_aliases.items())
        if v in sorted_drugs and k not in sorted_drugs
    }

    # Self-validate invariants before returning
    for k, d in sorted_drugs.items():
        assert SNAKE_ID_RE.match(k), f"Invalid snake_case drug_id: {k}"
        assert d["route"] in VALID_ROUTES_RX, f"Invalid route {d['route']} on {k}"
        assert d["route"] in d["available_routes"], f"route {d['route']} not in available_routes on {k}"
        for r in d["available_routes"]:
            assert r in VALID_ROUTES_RX, f"Invalid available_route {r} on {k}"
    for seed_k in seed_drugs:
        assert seed_k in sorted_drugs, f"Missing v2.1 pinned seed drug: {seed_k}"

    snapshot: dict[str, Any] = {
        "contract_version": "2.2.0",
        "compatible_with_contract_versions": ["2.1.0", "2.2.0"],
        "source_kb_version": f"{settings.app_version}-clean-room",
        "source_cube_version": settings.cube_version,
        "source_last_reviewed_at": settings.knowledge_last_reviewed_iso,
        "drug_count": len(sorted_drugs),
        "tier_counts": {
            tier: sum(1 for d in sorted_drugs.values() if d["monograph_tier"] == tier)
            for tier in (
                "tier1_curated",
                "tier1_hospital_protocol",
                "tier2_atc_class",
                "vaccine_schedule",
                "hospital_supportive_protocol",
            )
        },
        "drugs": sorted_drugs,
        "hard_guardrails": hard_guardrails,
        "id_aliases": clean_aliases,
    }
    snapshot["snapshot_sha256"] = compute_snapshot_sha256(snapshot)

    out: dict[str, Any] = {"snapshot": snapshot}
    if include_atc_matrix:
        out["atc_class_matrix"] = atc_matrix
    return out


def resolve_clinico_key_in_contract(raw_key: str, contract: dict[str, Any]) -> str | None:
    """Resolve any raw Pascal Clínico `inn_en` key to a canonical `snapshot.drugs` key."""
    snap = contract["snapshot"]
    drugs = snap["drugs"]
    aliases = snap.get("id_aliases", {})
    clean = raw_key.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "_", clean).strip("_")

    for cand in (clean, slug):
        if cand in drugs:
            return cand
        if cand in aliases:
            return aliases[cand]

    # Fallback via Concomitant Pascal's live combo / drug normalizer
    combo = find_local_combo(raw_key)
    if combo:
        # Match FDC in contract by component set
        target_set = frozenset(slugify_inn_to_rx_id(i) for i in combo.ingredients_en if i in DRUG_BY_INN_EN)
        for did, d in drugs.items():
            if d.get("component_drug_ids") and frozenset(d["component_drug_ids"]) == target_set:
                return did
    entry, _ = find_local_drug(raw_key)
    if entry:
        cid = slugify_inn_to_rx_id(entry.inn_en)
        if cid in drugs:
            return cid
    return None
