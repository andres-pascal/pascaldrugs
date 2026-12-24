"""Layer 2: Concomitant DDI, Shared Metabolic Pathways, Layer 1x2 Phenoconversion (DDGI), PD Rules & Exposure Alerts."""

from itertools import combinations

from app.data.cpic_fallback import GENE_PHENOTYPE_FREQUENCIES, phenotype_label_es
from app.data.cyp_phenoconversion import (
    ENZYME_ROLES_BY_DRUG,
    EXPOSURE_LABELS_ES,
    EXPOSURE_RULES,
    PD_RISK_TAGS,
    ROLE_LABELS_ES,
    SLCO1B1_CANONICAL,
    STRENGTH_LABELS_ES,
    EnzymeRoleSpec,
)
from app.config import settings
from app.data.ddi_class_rules import find_class_product_ddi
from app.data.ddi_curated import find_curated_ddi
from app.data.drugs_es import DRUG_BY_INN_EN
from app.db import lookup_openfda_spl_interaction_pairs_batch
from app.schemas import (
    ActionabilityTier,
    EnzymeRoleItem,
    ExposureAlert,
    InteractionContext,
    InteractionFinding,
    NormalizedDrug,
    PathwayNode,
    PatientProfileInput,
    PhenoconversionEvent,
    PhenotypeCode,
    ResolutionOwner,
    TherapeuticOption,
)


_PPI_AND_PCAB_CLASS_INNS: frozenset[str] = frozenset(
    {
        "omeprazole",
        "esomeprazole",
        "pantoprazole",
        "rabeprazole",
        "lansoprazole",
        "dexlansoprazole",
        "ilaprazole",
        "fexuprazan",
        "vonoprazan",
        "tegoprazan",
    }
)
_PCAB_CLASS_INNS: frozenset[str] = frozenset({"fexuprazan", "vonoprazan", "tegoprazan"})
_ACID_DEPENDENT_CRITICAL_INNS: frozenset[str] = frozenset(
    {
        "dasatinib",
        "erlotinib",
        "gefitinib",
        "ketoconazole",
        "itraconazole",
        "atazanavir",
        "rilpivirine",
        "pazopanib",
        "posaconazole",
        "bosutinib",
        "neratinib",
        "nilotinib",
        "acalabrutinib",
        "ledipasvir",
        "velpatasvir",
        "sotorasib",
    }
)

# ---------------------------------------------------------------------------
# v2.31.2 Class-Level DDI Safety Nets (Clean-Room: FDA SPL / EMA EPAR / AEMPS)
# ---------------------------------------------------------------------------
# Domain 1: Myelosuppressive / Agranulocytosis Stacking
_AGRANULOCYTOSIS_HIGH_RISK_INNS: frozenset[str] = frozenset(
    {
        "metamizole",       # N02BB02 — AEMPS MUH (FV) 15/2018 & EMA PRAC 2024
        "clozapine",        # N05AH02 — FDA Boxed REMS / EMA SmPC §4.3
        "deferiprone",      # V03AC02 — FDA Boxed / EMA SmPC §4.4–4.5
        "carbimazole",      # H03BB01 — AEMPS CIMA §4.4–4.5
        "methimazole",      # H03BB02 — FDA SPL / AEMPS CIMA §4.4
        "propylthiouracil", # H03BA02 — FDA SPL §5
        "chloramphenicol",  # J01BA01 — aplastic anemia / marrow suppression
    }
)

_MYELOTOXIC_ANTIINFECTIVE_INNS: frozenset[str] = frozenset(
    {
        "linezolid",        # J01XX08 — reversible myelosuppression (>14 d)
        "ganciclovir",      # J05AB06 — FDA Boxed severe neutropenia/pancytopenia
        "valganciclovir",   # J05AB14 — FDA Boxed prodrug of ganciclovir
        "sulfamethoxazole", # J01EE01 — folate antagonism / marrow suppression
        "trimethoprim",     # J01EE01 — DHFR inhibition / pancytopenia
        "flucytosine",      # J02AX01 — dose-dependent marrow suppression
        "zidovudine",       # J05AF01 — anemia / neutropenia
        "pyrimethamine",    # P01BD01 — DHFR inhibitor
        "dapsone",          # J04BA02 — agranulocytosis / methemoglobinemia
    }
)

_SYSTEMIC_MYELOTOXIC_IMMUNO_INNS: frozenset[str] = frozenset(
    {
        "mycophenolate", "azathioprine", "mercaptopurine", "thioguanine",
        "methotrexate", "leflunomide", "teriflunomide", "cyclophosphamide",
        "cladribine", "hydroxyurea", "sulfasalazine",
        "ocrelizumab", "rituximab", "ofatumumab", "obinutuzumab", "inebilizumab",
        "fingolimod", "siponimod", "ozanimod",
        "capecitabine", "fluorouracil", "lenalidomide", "pomalidomide", "thalidomide",
        "chlorambucil", "melphalan", "temozolomide", "palbociclib", "ribociclib",
        "abemaciclib", "venetoclax", "olaparib", "niraparib", "rucaparib", "talazoparib",
        "ruxolitinib", "fedratinib",
    }
)

_MYELOTOXIC_CHEMO_ATC_PREFIXES: tuple[str, ...] = (
    "L01AA", "L01AD", "L01AX", "L01BA", "L01BB", "L01BC", "L01CA",
    "L01CB", "L01CD", "L01CE", "L01DB", "L01EF", "L01FA", "L01XA", "L01XK",
)

# Domain 2: Dual Systemic Immunosuppression & Targeted Biologic / S1P / JAKi Stacking
_BCELL_DEPLETOR_INNS: frozenset[str] = frozenset(
    {
        "ocrelizumab", "rituximab", "ofatumumab", "obinutuzumab", "inebilizumab",
        "natalizumab", "ublituximab", "alemtuzumab",
    }
)
_S1P_MODULATOR_INNS: frozenset[str] = frozenset({"fingolimod", "siponimod", "ozanimod", "ponesimod"})
_JAK_TYK2_INHIBITOR_INNS: frozenset[str] = frozenset(
    {
        "tofacitinib", "baricitinib", "upadacitinib", "filgotinib",
        "abrocitinib", "deucravacitinib", "ruxolitinib", "fedratinib",
    }
)
_TNF_INHIBITOR_INNS: frozenset[str] = frozenset(
    {"adalimumab", "infliximab", "etanercept", "golimumab", "certolizumab pegol"}
)
_OTHER_BIOLOGIC_DMARD_INNS: frozenset[str] = frozenset(
    {
        "tocilizumab", "sarilumab", "siltuximab", "secukinumab", "ixekizumab",
        "ustekinumab", "guselkumab", "risankizumab", "anakinra", "abatacept",
        "vedolizumab", "belimumab",
    }
)
_CLASSICAL_CNI_INNS: frozenset[str] = frozenset({"tacrolimus", "cyclosporine", "voclosporin"})
_CLASSICAL_MTOR_INNS: frozenset[str] = frozenset({"sirolimus", "everolimus"})
_CLASSICAL_IMMUNO_INNS: frozenset[str] = (
    _CLASSICAL_CNI_INNS
    | _CLASSICAL_MTOR_INNS
    | frozenset(
        {
            "mycophenolate", "azathioprine", "mercaptopurine", "thioguanine",
            "methotrexate", "leflunomide", "teriflunomide",
            "cyclophosphamide", "cladribine", "dimethyl fumarate",
        }
    )
)

# Domain 3: Oral Polyvalent Cation / Antacid Chelation Safety Net (STRICTLY ORAL)
_ORAL_AL_MG_ANTACID_INNS: frozenset[str] = frozenset({"almagate", "sucralfate", "magnesium"})
_ORAL_IRON_INNS: frozenset[str] = frozenset({"ferrous sulfate", "sucroferric oxyhydroxide", "multivitamin"})
_ORAL_POLYVALENT_CATION_INNS: frozenset[str] = (
    _ORAL_AL_MG_ANTACID_INNS
    | _ORAL_IRON_INNS
    | frozenset(
        {
            "calcium carbonate", "calcium acetate",
            "zinc", "zinc acetate",
            "sevelamer", "lanthanum carbonate",
            "bismuth subsalicylate", "bismuth subcitrate",
            "sodium alginate",
        }
    )
)
_INSTI_SPACING_INNS: frozenset[str] = frozenset({"dolutegravir", "bictegravir", "elvitegravir"})
_ORAL_FQ_INNS: frozenset[str] = frozenset({"ciprofloxacin", "levofloxacin", "moxifloxacin", "norfloxacin"})
_ORAL_TETRACYCLINE_INNS: frozenset[str] = frozenset({"doxycycline", "minocycline", "tetracycline", "lymecycline"})
_ORAL_BISPHOSPHONATE_INNS: frozenset[str] = frozenset({"alendronate", "risedronate", "ibandronate"})
_THYROID_HORMONE_INNS: frozenset[str] = frozenset({"levothyroxine", "liothyronine"})
_WILSON_CHELATOR_INNS: frozenset[str] = frozenset({"trientine", "penicillamine"})
_DOPA_IRON_VICTIM_INNS: frozenset[str] = frozenset({"levodopa", "methyldopa"})


def _is_myelotoxic_immuno_or_chemo(drug: NormalizedDrug) -> bool:
    if drug.inn_en in _SYSTEMIC_MYELOTOXIC_IMMUNO_INNS:
        return True
    if "myelosuppression" in PD_RISK_TAGS.get(drug.inn_en, set()):
        return True
    atc = _drug_atc(drug)
    if atc.startswith(_MYELOTOXIC_CHEMO_ATC_PREFIXES) and drug.inn_en != "chlormethine":
        return True
    return False


def _is_bcell_depletor(drug: NormalizedDrug) -> bool:
    return drug.inn_en in _BCELL_DEPLETOR_INNS or _drug_atc(drug).startswith(("L01FA", "L04AG03", "L04AG06", "L04AG14"))


def _is_s1p_modulator(drug: NormalizedDrug) -> bool:
    return drug.inn_en in _S1P_MODULATOR_INNS or _drug_atc(drug).startswith("L04AE")


def _is_jak_tyk2(drug: NormalizedDrug) -> bool:
    return drug.inn_en in _JAK_TYK2_INHIBITOR_INNS or _drug_atc(drug).startswith("L04AF")


def _is_tnf_inhibitor(drug: NormalizedDrug) -> bool:
    return drug.inn_en in _TNF_INHIBITOR_INNS or _drug_atc(drug).startswith("L04AB")


def _is_targeted_immuno(drug: NormalizedDrug) -> bool:
    return (
        _is_bcell_depletor(drug)
        or _is_s1p_modulator(drug)
        or _is_jak_tyk2(drug)
        or _is_tnf_inhibitor(drug)
        or drug.inn_en in _OTHER_BIOLOGIC_DMARD_INNS
    )


def _pair_already_covers_topic(
    interactions: list[InteractionFinding],
    pair_key: tuple[str, str],
    keywords: tuple[str, ...],
) -> bool:
    for ex in interactions:
        if len(ex.involved_drugs_en) == 2 and tuple(sorted(ex.involved_drugs_en)) == pair_key:
            blob = f"{ex.title_es} {' '.join(ex.shared_pathways)} {ex.clinical_detail_es}".lower()
            if any(kw in blob for kw in keywords):
                return True
    return False


def _is_ppi_or_pcab_drug(drug: NormalizedDrug) -> bool:
    if drug.inn_en in _PPI_AND_PCAB_CLASS_INNS:
        return True
    return _drug_atc(drug).startswith("A02BC")


def _drug_atc(drug: NormalizedDrug) -> str:
    code = (drug.atc_code or "").strip().upper()
    if not code and drug.inn_en:
        entry = DRUG_BY_INN_EN.get(drug.inn_en.strip().lower())
        if entry and entry.atc_code:
            code = entry.atc_code.strip().upper()
    return code


def _has_enzyme_role(inn_en: str, enzyme: str, role: str, strengths: tuple[str, ...]) -> bool:
    return any(
        r.enzyme.upper() == enzyme.upper() and r.role == role and r.strength in strengths
        for r in ENZYME_ROLES_BY_DRUG.get(inn_en, ())
    )


def _compute_interaction_context(
    involved_drugs: list[NormalizedDrug],
    any_chronic_in_regimen: bool,
) -> InteractionContext:
    if not any_chronic_in_regimen:
        return "unspecified"
    flags = [d.is_chronic for d in involved_drugs]
    if any(flags) and not all(flags):
        return "new_vs_chronic"
    if all(flags):
        return "chronic_vs_chronic"
    return "new_vs_new"


def _tier_from_severity(severity: str) -> ActionabilityTier:
    if severity == "major":
        return "avoid_modify"
    if severity == "moderate":
        return "adjust_monitor"
    return "reference_only"


def _caregiver_note_for_interaction(
    drug_a_es: str,
    drug_b_es: str,
    spacing_solvable: bool,
    management_es: str,
    is_often_intentional: bool = False,
) -> str:
    if spacing_solvable:
        return f"Se resuelve ordenando el pastillero (separar tomas de {drug_a_es} y {drug_b_es}). {management_es}"
    if is_often_intentional:
        return f"Esta combinación suele indicarse a propósito por el especialista, pero requiere vigilancia en casa. {management_es}"
    return f"Separar los horarios NO evita el cruce entre {drug_a_es} y {drug_b_es}. {management_es}"


def get_enzyme_roles_for_drug(inn_en: str) -> list[EnzymeRoleItem]:
    specs = ENZYME_ROLES_BY_DRUG.get(inn_en.lower(), [])
    return [
        EnzymeRoleItem(
            enzyme=s.enzyme,
            role=s.role,  # type: ignore[arg-type]
            role_es=ROLE_LABELS_ES.get(s.role, s.role),
            strength=s.strength,  # type: ignore[arg-type]
            strength_es=STRENGTH_LABELS_ES.get(s.strength, s.strength),
            is_prodrug_activation=s.is_prodrug_activation,
            note_es=s.note_es,
        )
        for s in specs
    ]


def _gene_key_from_enzyme(enzyme: str) -> str:
    up = enzyme.strip().upper()
    if enzyme == SLCO1B1_CANONICAL or up in ("SLCO1B1", "OATP1B1", "OATP1B1/SLCO1B1"):
        return "SLCO1B1"
    if up in ("BCRP", "ABCG2", "ABCG2/BCRP"):
        return "ABCG2"
    return up


def _activity_score_shift(
    baseline: PhenotypeCode,
    mechanism: str,
) -> tuple[str, bool]:
    """Return (effective_phenotype_shift_es, hit_genetic_floor).

    Aligned with Cicali et al. (2021) activity-score phenoconversion model:
    - Strong inhibitor: activity x 0 -> PM funcional (PM baseline hits genetic floor!)
    - Moderate inhibitor: activity x 0.5 -> IM -> PM funcional; NM -> IM funcional; RM/UM -> NM/IM funcional
    - Strong/moderate inducer: cannot induce null PM alleles (PM floor!); shifts non-PM -> UM/RM funcional
    """
    if mechanism == "strong_inhibition":
        if baseline == "PM":
            return "PM genético sin cambio adicional (actividad basal ya ausente)", True
        return "PM funcional (Metabolizador Lento inducido por fármaco)", False

    if mechanism == "moderate_inhibition":
        if baseline == "PM":
            return "PM genético sin cambio adicional (actividad basal ya ausente)", True
        if baseline == "IM":
            return "PM funcional (IM genético desplazado a actividad pobre por inhibidor moderado)", False
        if baseline in ("RM", "UM"):
            return "NM / IM funcional (actividad acelerada frenada a rango normal/intermedio)", False
        return "IM funcional (actividad enzimática reducida ~50%)", False

    # Induction (strong or moderate)
    if baseline == "PM":
        return "PM genético (alelos sin función no pueden ser inducidos a UM)", True
    if mechanism == "strong_induction":
        return "UM funcional (Metabolizador Ultrarrápido inducido)", False
    return "RM / UM funcional (metabolismo acelerado por inducción moderada)", False


def _population_shift_note(
    enzyme: str,
    mechanism: str,
    biogeog_group: str,
) -> str | None:
    gene = _gene_key_from_enzyme(enzyme)
    gene_dist = GENE_PHENOTYPE_FREQUENCIES.get(gene, {}).get(biogeog_group)
    if not gene_dist:
        return None
    pm_base = gene_dist.get("PM", 0.0)
    im_base = gene_dist.get("IM", 0.0)
    if mechanism == "strong_inhibition":
        return (
            f"Impacto poblacional ({gene}): el porcentaje con comportamiento de metabolizador lento (PM) "
            f"pasa de ~{pm_base:.1f}% basal a casi 100% mientras dura el inhibidor fuerte."
        )
    if mechanism == "moderate_inhibition":
        pm_eff = round(pm_base + im_base, 1)
        return (
            f"Impacto poblacional ({gene}): los IM genéticos (~{im_base:.1f}%) caen a PM funcional, "
            f"elevando el comportamiento PM efectivo de ~{pm_base:.1f}% a ~{pm_eff:.1f}%."
        )
    if mechanism in ("strong_induction", "moderate_induction"):
        non_pm = round(100.0 - pm_base, 1)
        return (
            f"Impacto poblacional ({gene}): ~{non_pm:.1f}% (todos salvo PM genéticos) experimenta aceleración "
            f"metabólica hacia comportamiento RM/UM funcional."
        )
    return None


def _evaluate_phenoconversion_pair(
    perp: NormalizedDrug,
    victim: NormalizedDrug,
    perp_spec: EnzymeRoleSpec,
    victim_spec: EnzymeRoleSpec,
    known_map: dict[str, PhenotypeCode],
    biogeog_group: str,
) -> PhenoconversionEvent | None:
    if _gene_key_from_enzyme(perp_spec.enzyme) != _gene_key_from_enzyme(victim_spec.enzyme):
        return None
    if victim_spec.role != "substrate" or victim_spec.strength not in ("sensitive", "major"):
        return None

    enzyme = victim_spec.enzyme
    gene_key = _gene_key_from_enzyme(enzyme)
    from app.data.pgx_diplotype_tables import normalize_pgx_phenotype

    raw_known = known_map.get(gene_key)
    known_pheno: PhenotypeCode | None = normalize_pgx_phenotype(gene_key, raw_known) if raw_known else None  # type: ignore[assignment]
    baseline_code: PhenotypeCode = known_pheno or "NM"
    baseline_source = "known_genotype" if known_pheno else "population_distribution"
    baseline_label = (
        f"{known_pheno} ({phenotype_label_es(gene_key, known_pheno)} — ingresado)"
        if known_pheno
        else "NM (Metabolizador Normal — referencia poblacional)"
    )

    mechanism: str | None = None
    if perp_spec.role == "inhibitor" and perp_spec.strength in ("strong", "moderate"):
        mechanism = "strong_inhibition" if perp_spec.strength == "strong" else "moderate_inhibition"
    elif perp_spec.role == "inducer" and (
        perp_spec.strength == "strong"
        or (perp_spec.strength == "moderate" and victim_spec.strength == "sensitive")
    ):
        mechanism = "strong_induction" if perp_spec.strength == "strong" else "moderate_induction"

    if not mechanism:
        return None

    shift_label, hit_floor = _activity_score_shift(baseline_code, mechanism)
    pop_note = None if known_pheno else _population_shift_note(enzyme, mechanism, biogeog_group)

    # 1. Genetic PM Floor Effect (Layer 1 x Layer 2 coupling!)
    if hit_floor:
        if victim_spec.is_prodrug_activation and "inhibition" in mechanism:
            patient_txt = (
                f"Como ya ingresaste un fenotipo lento (PM) en {gene_key}, {victim.inn_es} ya tiene muy baja activación "
                f"incluso sin {perp.inn_es}: cambiar solo {perp.inn_es} NO basta para recuperar el efecto de {victim.inn_es}; "
                f"conviene conversar con tu médico un fármaco alternativo a {victim.inn_es}."
            )
            clinical_txt = (
                f"Efecto suelo genético ({gene_key} PM): {victim.inn_es} (profármaco) ya carece de activación por genotipo basal; "
                f"sustituir {perp.inn_es} no corrige el fallo de bioactivación (evaluar alternativa directa al profármaco)."
            )
            return PhenoconversionEvent(
                finding_id=f"pheno:{perp.inn_en}:{victim.inn_en}:{enzyme}",
                perpetrator_es=perp.inn_es,
                perpetrator_en=perp.inn_en,
                victim_es=victim.inn_es,
                victim_en=victim.inn_en,
                enzyme=enzyme,
                mechanism=mechanism,  # type: ignore[arg-type]
                baseline_source=baseline_source,  # type: ignore[arg-type]
                baseline_phenotype_example=baseline_label,
                effective_phenotype_shift=shift_label,
                shifted_population_note_es=pop_note,
                clinical_effect="no_change_genetic_floor",
                severity="major",
                patient_summary_es=patient_txt,
                caregiver_summary_es=(
                    f"Cambiar solo {perp.inn_es} no alcanza para que {victim.inn_es} funcione por el resultado genético previo; consultar al médico."
                ),
                clinical_detail_es=clinical_txt,
                source="FDA CYP/Transporter Table + Fenoconversión Capa 1×2 (Cicali et al.)",
            )
        if not victim_spec.is_prodrug_activation and "inhibition" in mechanism:
            patient_txt = (
                f"Como ya ingresaste un fenotipo lento (PM) en {gene_key}, {victim.inn_es} ya tiene exposición "
                f"elevada por tu perfil genético basal: retirar solo {perp.inn_es} no elimina el riesgo por {gene_key} PM; "
                f"conviene revisar dosis o alternativa de {victim.inn_es} con tu médico."
            )
            clinical_txt = (
                f"Efecto suelo genético ({gene_key} PM en sustrato activo): la actividad basal ya está ausente; "
                f"{perp.inn_es} no añade inhibición adicional sobre {gene_key}, pero {victim.inn_es} mantiene sobreexposición basal PM."
            )
            return PhenoconversionEvent(
                finding_id=f"pheno:{perp.inn_en}:{victim.inn_en}:{enzyme}",
                perpetrator_es=perp.inn_es,
                perpetrator_en=perp.inn_en,
                victim_es=victim.inn_es,
                victim_en=victim.inn_en,
                enzyme=enzyme,
                mechanism=mechanism,  # type: ignore[arg-type]
                baseline_source=baseline_source,  # type: ignore[arg-type]
                baseline_phenotype_example=baseline_label,
                effective_phenotype_shift=shift_label,
                shifted_population_note_es=pop_note,
                clinical_effect="no_change_genetic_floor",
                severity="major",
                patient_summary_es=patient_txt,
                caregiver_summary_es=(
                    f"El riesgo de acumulación de {victim.inn_es} proviene del resultado genético {gene_key} PM; revisar pauta de {victim.inn_es} con el médico."
                ),
                clinical_detail_es=clinical_txt,
                source="FDA CYP/Transporter Table + Fenoconversión Capa 1×2 (Cicali et al.)",
            )
        if "induction" in mechanism:
            return PhenoconversionEvent(
                finding_id=f"pheno:{perp.inn_en}:{victim.inn_en}:{enzyme}",
                perpetrator_es=perp.inn_es,
                perpetrator_en=perp.inn_en,
                victim_es=victim.inn_es,
                victim_en=victim.inn_en,
                enzyme=enzyme,
                mechanism=mechanism,  # type: ignore[arg-type]
                baseline_source=baseline_source,  # type: ignore[arg-type]
                baseline_phenotype_example=baseline_label,
                effective_phenotype_shift=shift_label,
                shifted_population_note_es=pop_note,
                clinical_effect="no_change_genetic_floor",
                severity="moderate",
                patient_summary_es=(
                    f"Con tu fenotipo lento (PM) en {gene_key}, la vía enzimática no se acelera como en otras personas "
                    f"al tomar {perp.inn_es}; sigue requiriendo vigilancia médica por otras vías."
                ),
                caregiver_summary_es=f"Comentar al médico el resultado genético {gene_key} al combinar {perp.inn_es} y {victim.inn_es}.",
                clinical_detail_es=(
                    f"Efecto suelo genético ({gene_key} PM): alelos nulos no son inducibles transcripcionalmente por {perp.inn_es}."
                ),
                source="FDA CYP/Transporter Table + Fenoconversión Capa 1×2",
            )

    _strength_es = {
        "strong": "fuerte",
        "moderate": "moderado",
        "weak": "débil",
        "sensitive": "sensible",
        "major": "principal",
        "minor": "menor",
    }
    perp_strength_es = _strength_es.get(perp_spec.strength, perp_spec.strength)
    victim_strength_es = _strength_es.get(victim_spec.strength, victim_spec.strength)

    # 2. Inhibition branch
    if "inhibition" in mechanism:
        is_strong = mechanism == "strong_inhibition" or (mechanism == "moderate_inhibition" and baseline_code == "IM")
        if victim_spec.is_prodrug_activation:
            effect = "efficacy_loss"
            sev = "major" if (is_strong or victim_spec.strength == "sensitive") else "moderate"
            patient_txt = (
                f"{perp.inn_es} bloquea temporalmente la vía {enzyme} que {victim.inn_es} necesita para activarse, "
                f"reduciendo de forma importante el efecto de {victim.inn_es}."
            )
            clinical_txt = (
                f"Fenoconversión DDGI ({enzyme}): {perp.inn_es} (inhibidor {perp_strength_es}) desplaza desde {baseline_label} "
                f"hacia {shift_label}, disminuyendo la bioactivación del profármaco {victim.inn_es}."
            )
        else:
            effect = "increased_exposure"
            sev = "major" if (is_strong and victim_spec.strength in ("sensitive", "major")) else "moderate"
            patient_txt = (
                f"{perp.inn_es} frena la vía {enzyme} que elimina {victim.inn_es}, haciendo que {victim.inn_es} "
                f"se acumule más de lo habitual y eleve el riesgo de efectos adversos."
            )
            clinical_txt = (
                f"Fenoconversión DDGI ({enzyme}): {perp.inn_es} (inhibidor {perp_strength_es}) desplaza desde {baseline_label} "
                f"hacia {shift_label}, elevando el AUC de {victim.inn_es} (sustrato {victim_strength_es})."
            )
    else:
        # 3. Induction branch — respect is_prodrug_activation polarity AND tamoxifen endoxifen clearance!
        if victim_spec.is_prodrug_activation and victim.inn_en != "tamoxifen":
            effect = "increased_exposure"
            sev = "major" if mechanism == "strong_induction" else "moderate"
            patient_txt = (
                f"{perp.inn_es} acelera mucho la enzima {enzyme} que activa a {victim.inn_es}, pudiendo generar "
                f"más metabolito activo de lo habitual y elevar el riesgo de efectos adversos (como sangrado o sedación)."
            )
            clinical_txt = (
                f"Fenoconversión por inducción en profármaco ({enzyme}): {perp.inn_es} (inductor {perp_strength_es}) "
                f"acelera la bioactivación de {victim.inn_es} hacia {shift_label}, incrementando exposición al metabolito activo."
            )
        else:
            effect = "efficacy_loss"
            sev = "major" if (mechanism == "strong_induction" and victim_spec.strength in ("sensitive", "major")) else "moderate"
            patient_txt = (
                f"{perp.inn_es} acelera la vía {enzyme}, haciendo que {victim.inn_es} se elimine más rápido "
                f"y pueda perder eficacia terapéutica."
            )
            clinical_txt = (
                f"Fenoconversión por inducción ({enzyme}): {perp.inn_es} (inductor {perp_strength_es}) desplaza desde {baseline_label} "
                f"hacia {shift_label}, reduciendo concentraciones plasmáticas activas de {victim.inn_es}."
            )

    return PhenoconversionEvent(
        finding_id=f"pheno:{perp.inn_en}:{victim.inn_en}:{enzyme}",
        perpetrator_es=perp.inn_es,
        perpetrator_en=perp.inn_en,
        victim_es=victim.inn_es,
        victim_en=victim.inn_en,
        enzyme=enzyme,
        mechanism=mechanism,  # type: ignore[arg-type]
        baseline_source=baseline_source,  # type: ignore[arg-type]
        baseline_phenotype_example=baseline_label,
        effective_phenotype_shift=shift_label,
        shifted_population_note_es=pop_note,
        clinical_effect=effect,  # type: ignore[arg-type]
        severity=sev,  # type: ignore[arg-type]
        patient_summary_es=patient_txt,
        caregiver_summary_es=(
            f"Separar horarios no evita este bloqueo: {perp.inn_es} cambia cómo el cuerpo procesa {victim.inn_es}."
        ),
        clinical_detail_es=clinical_txt,
        source="FDA CYP/Transporter Table + Fenoconversión Capa 1×2",
    )


import contextvars

_PD_PAIR_INDEX: contextvars.ContextVar[dict[tuple[str, str], InteractionFinding] | None] = contextvars.ContextVar(
    "_PD_PAIR_INDEX", default=None
)


def _merge_or_append_pd(
    interactions: list[InteractionFinding],
    finding: InteractionFinding,
) -> None:
    """Merge PD risks into an existing PK interaction on the same drug pair (O(1) via pair_index, turning O(N^4)->O(N^2)!)."""
    sev_order = {"major": 0, "moderate": 1, "minor": 2}
    pair_key = (
        (finding.drug_a_en, finding.drug_b_en)
        if finding.drug_a_en <= finding.drug_b_en
        else (finding.drug_b_en, finding.drug_a_en)
    )
    pair_idx = _PD_PAIR_INDEX.get()
    existing: InteractionFinding | None = None
    if pair_idx is not None:
        existing = pair_idx.get(pair_key)
    else:
        for cand in interactions:
            if len(cand.involved_drugs_en) == 2 and tuple(sorted(cand.involved_drugs_en)) == pair_key:
                existing = cand
                break
    if existing is not None:
        # Skip only if the exact same pathway is already documented
        if any(p in existing.shared_pathways for p in finding.shared_pathways):
            return
        existing.mechanism_type = "PK+PD" if existing.mechanism_type == "PK" else existing.mechanism_type
        if sev_order[finding.severity] < sev_order[existing.severity]:
            existing.severity = finding.severity
            existing.actionability_tier = _tier_from_severity(finding.severity)
        for pw in finding.shared_pathways:
            if pw not in existing.shared_pathways:
                existing.shared_pathways.append(pw)
        for lab in finding.monitoring_labs_es:
            if lab not in existing.monitoring_labs_es:
                existing.monitoring_labs_es.append(lab)
        existing.title_es = f"{existing.title_es} + {finding.title_es}"
        if finding.patient_title_es:
            if not existing.patient_title_es:
                existing.patient_title_es = finding.patient_title_es
            elif finding.patient_title_es.lower() not in existing.patient_title_es.lower():
                if sev_order[finding.severity] <= sev_order[existing.severity] or "corazón" in finding.patient_title_es.lower():
                    existing.patient_title_es = f"{existing.patient_title_es} · {finding.patient_title_es}"
        existing.patient_summary_es = f"{existing.patient_summary_es} Además: {finding.patient_summary_es}"
        existing.clinical_detail_es = f"{existing.clinical_detail_es} | PD adicional: {finding.clinical_detail_es}"
        for s in finding.red_flag_symptoms_es:
            if s not in existing.red_flag_symptoms_es:
                existing.red_flag_symptoms_es.append(s)
        for s in finding.symptoms_to_watch_es:
            if s not in existing.symptoms_to_watch_es:
                existing.symptoms_to_watch_es.append(s)
        return
    interactions.append(finding)
    if pair_idx is not None and len(finding.involved_drugs_en) == 2:
        pair_idx[pair_key] = finding


def _detect_pharmacodynamic_interactions(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    interactions: list[InteractionFinding],
) -> None:
    pair_idx: dict[tuple[str, str], InteractionFinding] = {}
    for ex in interactions:
        if len(ex.involved_drugs_en) == 2:
            a_e, b_e = ex.involved_drugs_en[0], ex.involved_drugs_en[1]
            pk = (a_e, b_e) if a_e <= b_e else (b_e, a_e)
            pair_idx.setdefault(pk, ex)
    tok = _PD_PAIR_INDEX.set(pair_idx)
    try:
        _detect_pharmacodynamic_interactions_impl(drugs, profile, interactions)
    finally:
        _PD_PAIR_INDEX.reset(tok)


def _detect_pharmacodynamic_interactions_impl(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    interactions: list[InteractionFinding],
) -> None:
    is_older = profile.age_band in ("65-79", "80+")

    # 1. QT Prolongation additive risk (NEVER suppressed by PK!)
    qt_drugs = [d for d in drugs if "qt_prolongation" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(qt_drugs, 2):
        sev_qt = "major" if is_older else "moderate"
        dose_note_qt: str | None = None
        for d_qt in (a, b):
            if d_qt.inn_en == "citalopram" and is_older and d_qt.parsed_dose_mg is not None:
                dose_note_qt = (
                    f"Citalopram en {d_qt.raw_dose_text} está dentro del tope FDA ≤20 mg/día para mayores de 60 años."
                    if d_qt.parsed_dose_mg <= 20
                    else f"Atención: Citalopram ({d_qt.raw_dose_text}) excede el máximo FDA de 20 mg/día en mayores de 60 años."
                )
            elif d_qt.inn_en == "escitalopram" and is_older and d_qt.parsed_dose_mg is not None:
                dose_note_qt = (
                    f"Escitalopram en {d_qt.raw_dose_text} está dentro del tope habitual ≤10 mg/día en mayores de 65 años."
                    if d_qt.parsed_dose_mg <= 10
                    else f"Atención: Escitalopram ({d_qt.raw_dose_text}) supera el límite habitual de 10 mg/día en mayores de 65 años."
                )
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_qt,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev_qt),
                resolution_owner="prescriber",
                dose_note_es=dose_note_qt,
                mechanism_type="PD",
                shared_pathways=["Repolarización cardíaca (intervalo QT)"],
                title_es="Riesgo aditivo de prolongación del intervalo QT cardíaco",
                patient_title_es="Dos remedios que pueden alterar el ritmo eléctrico del corazón",
                patient_summary_es=(
                    f"Tanto {a.inn_es} como {b.inn_es} pueden prolongar el intervalo eléctrico del corazón (QT). "
                    f"Usados juntos aumentan el riesgo de palpitaciones, mareos o arritmias"
                    + (" (riesgo mayor a partir de los 65 años)." if is_older else ".")
                ),
                clinical_detail_es=(
                    f"Interacción PD aditiva sobre canal hERG/QT entre {a.inn_es} y {b.inn_es}. "
                    f"Vigilar electrolitos (K+, Mg2+) y ECG basal si existen factores de riesgo."
                ),
                red_flag_symptoms_es=["palpitaciones rápidas o irregulares", "mareo súbito o sensación de desmayo"],
                symptoms_to_watch_es=["palpitaciones rápidas o irregulares", "mareo súbito o sensación de desmayo"],
                management_es="Consultar con el médico si se requiere control de electrolitos/ECG o elegir alternativa sin efecto QT.",
                monitoring_labs_es=["ECG (intervalo QTc) y electrolitos (K+, Mg2+)"],
                source="FDA Drug Labels / AEMPS SmPC (Riesgo QT)",
            ),
        )

    # 2. Potassium-depleting diuretic + QT-prolonging drug
    # Contextualized for active baseline hyperkalemia (v2.32.0): when K+ >5.0 mEq/L is active and neither
    # QTc prolongation nor hypomagnesemia is present, reframe PD hypokalemia-QT as longitudinal K+/Mg2+
    # monitoring (reference_only) while preserving the PK renal-secretion alert (e.g. Amantadine + HCTZ) intact!
    m_flags = set(profile.metabolic_flags or [])
    active_hyperk_only = (
        "hyperkalemia" in m_flags
        and "baseline_qtc_prolonged" not in m_flags
        and "hypomagnesemia" not in m_flags
        and "hypokalemia" not in m_flags
    )
    k_dep = [d for d in drugs if "k_depleting_diuretic" in PD_RISK_TAGS.get(d.inn_en, set())]
    for diur in k_dep:
        for qtd in qt_drugs:
            if diur.inn_en == qtd.inn_en:
                continue
            if active_hyperk_only:
                _merge_or_append_pd(
                    interactions,
                    InteractionFinding(
                        drug_a_es=diur.inn_es,
                        drug_b_es=qtd.inn_es,
                        drug_a_en=diur.inn_en,
                        drug_b_en=qtd.inn_en,
                        involved_drugs_en=[diur.inn_en, qtd.inn_en],
                        severity="minor",
                        actionability_tier="reference_only",
                        mechanism_type="PD",
                        shared_pathways=["Vigilancia longitudinal de electrolitos (K+/Mg2+) → intervalo QT"],
                        title_es="Vigilancia longitudinal de K+/Mg2+ al corregir hiperkalemia con fármaco QT",
                        patient_title_es="Control de potasio y magnesio para proteger el ritmo del corazón",
                        patient_summary_es=(
                            f"Aunque actualmente existe potasio elevado, {diur.inn_es} puede hacerlo bajar progresivamente "
                            f"junto con el magnesio; conviene controlar electrolitos si se mantiene con {qtd.inn_es}."
                        ),
                        clinical_detail_es=(
                            f"Con hiperkalemia basal activa, {diur.inn_es} no induce hipokalemia aguda inmediata, "
                            f"pero vigilar sobrecorrección de K+ e hipomagnesemia longitudinal como cofactores QT con {qtd.inn_es}."
                        ),
                        red_flag_symptoms_es=["palpitaciones o mareo súbito", "calambres musculares intensos"],
                        symptoms_to_watch_es=["palpitaciones o mareo súbito", "calambres musculares intensos"],
                        management_es="Controlar K+ y Mg2+ séricos de forma seriada al ajustar la hiperkalemia (ECG si desciende K+ o Mg2+).",
                        source="FDA Drug Labels / Farmacología Clínica (Riesgo QT contextualizado)",
                    ),
                )
            else:
                _merge_or_append_pd(
                    interactions,
                    InteractionFinding(
                        drug_a_es=diur.inn_es,
                        drug_b_es=qtd.inn_es,
                        drug_a_en=diur.inn_en,
                        drug_b_en=qtd.inn_en,
                        involved_drugs_en=[diur.inn_en, qtd.inn_en],
                        severity="moderate",
                        mechanism_type="PD",
                        shared_pathways=["Electrolitos (K+/Mg2+) → intervalo QT"],
                        title_es="Potasio bajo por diurético aumenta riesgo de prolongación QT",
                        patient_title_es="Potasio bajo puede alterar el ritmo eléctrico del corazón",
                        patient_summary_es=(
                            f"{diur.inn_es} puede bajar el potasio y magnesio en sangre, lo cual potencia el riesgo de "
                            f"alteraciones del ritmo cardíaco al tomar {qtd.inn_es}."
                        ),
                        clinical_detail_es=f"Hipokalemia/hipomagnesemia por {diur.inn_es} actúa como cofactor mayor de Torsades de Pointes con {qtd.inn_es}.",
                        red_flag_symptoms_es=["palpitaciones o mareo súbito", "calambres musculares intensos"],
                        symptoms_to_watch_es=["palpitaciones o mareo súbito", "calambres musculares intensos"],
                        management_es="Vigilar electrolitos (K+, Mg2+) especialmente ante diarrea o deshidratación.",
                        source="FDA Drug Labels / Farmacología Clínica (Riesgo QT)",
                    ),
                )

    # 3. Serotonergic additive risk (v2.32.0: ANY MAOI + serotonergic pair is major!)
    sero_drugs = [d for d in drugs if "serotonergic" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(sero_drugs, 2):
        has_maoi = "maoi" in PD_RISK_TAGS.get(a.inn_en, set()) or "maoi" in PD_RISK_TAGS.get(b.inn_en, set())
        sev = "major" if ("tramadol" in (a.inn_en, b.inn_en) or has_maoi) else "moderate"
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev),
                mechanism_type="PD",
                shared_pathways=["Vía serotoninérgica (SNC)"],
                title_es="Riesgo aditivo de exceso de serotonina",
                patient_title_es="Dos remedios que pueden sobreestimular el sistema nervioso (agitación, temblor o fiebre)",
                patient_summary_es=(
                    f"{a.inn_es} y {b.inn_es} elevan serotonina; juntos requieren vigilar agitación, temblores, "
                    f"sudoración profusa o latidos acelerados."
                ),
                clinical_detail_es=f"Potenciación serotoninérgica aditiva entre {a.inn_es} y {b.inn_es}.",
                red_flag_symptoms_es=["agitación, confusión o temblor intenso", "sudoración profusa o rigidez muscular"],
                symptoms_to_watch_es=["agitación, confusión o temblor intenso", "sudoración profusa o rigidez muscular"],
                management_es="No suspender abruptamente; consultar al médico ante síntomas compatibles o al iniciar dosis.",
                source="FDA Drug Safety / Farmacología Clínica",
            ),
        )

    # 4. Seizure threshold additive risk (e.g. bupropion + tramadol, fluoroquinolone + NSAID)
    seiz_drugs = [d for d in drugs if "seizure_threshold" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(seiz_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major" if ("bupropion" in (a.inn_en, b.inn_en) and "tramadol" in (a.inn_en, b.inn_en)) else "moderate",
                mechanism_type="PD",
                shared_pathways=["Umbral convulsivo (SNC)"],
                title_es="Descenso aditivo del umbral convulsivo",
                patient_summary_es=(
                    f"Combinar {a.inn_es} con {b.inn_es} aumenta la probabilidad de convulsiones (riesgo mayor con dosis altas o antecedentes)."
                ),
                clinical_detail_es=f"Reducción sinérgica del umbral convulsivo entre {a.inn_es} y {b.inn_es}.",
                red_flag_symptoms_es=["sacudidas involuntarias, confusión súbita o convulsiones"],
                symptoms_to_watch_es=["sacudidas involuntarias, confusión súbita o convulsiones"],
                management_es="Consultar con el médico alternativas más seguras, especialmente si hay antecedentes neurológicos.",
                source="FDA Drug Labels / Farmacología Clínica",
            ),
        )

    # Fluoroquinolone + NSAID seizure risk (dynamic WHO ATC J01MA prefix + legacy INNs)
    fq_drugs = [
        d
        for d in drugs
        if d.inn_en in ("levofloxacin", "ciprofloxacin", "moxifloxacin", "norfloxacin", "ofloxacin")
        or _drug_atc(d).startswith("J01MA")
    ]
    nsaid_drugs = [d for d in drugs if "nsaid" in PD_RISK_TAGS.get(d.inn_en, set())]
    for fq in fq_drugs:
        for ns in nsaid_drugs:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=fq.inn_es,
                    drug_b_es=ns.inn_es,
                    drug_a_en=fq.inn_en,
                    drug_b_en=ns.inn_en,
                    involved_drugs_en=[fq.inn_en, ns.inn_en],
                    severity="moderate",
                    mechanism_type="PD",
                    shared_pathways=["Receptores GABA / SNC"],
                    title_es="Mayor riesgo de estimulación del SNC / convulsiones",
                    patient_summary_es=f"Combinar {fq.inn_es} con {ns.inn_es} puede favorecer agitación, temblores o convulsiones en personas susceptibles.",
                    clinical_detail_es="Antagonismo GABA-A potenciado entre fluoroquinolonas y AINEs.",
                    red_flag_symptoms_es=["temblor, agitación marcada o convulsiones"],
                    symptoms_to_watch_es=["temblor, agitación marcada o convulsiones"],
                    management_es="Preferir paracetamol como analgésico durante el tratamiento con fluoroquinolonas si tu médico está de acuerdo.",
                    source="FDA Drug Labels",
                ),
            )

    # 5. Additive bleeding risk — dual anticoagulants and anticoagulant + antiplatelet/NSAID are MAJOR;
    # DAPT (aspirin + clopidogrel) is marked is_often_intentional so patients don't panic!
    bleed_drugs = [d for d in drugs if "bleeding_risk" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(bleed_drugs, 2):
        ta = PD_RISK_TAGS.get(a.inn_en, set())
        tb = PD_RISK_TAGS.get(b.inn_en, set())
        both_anticoag = ("anticoagulant" in ta and "anticoagulant" in tb)
        anticoag_plus_high = (
            ("anticoagulant" in ta and bool(tb & {"antiplatelet", "gi_bleed", "nsaid"}))
            or ("anticoagulant" in tb and bool(ta & {"antiplatelet", "gi_bleed", "nsaid"}))
        )
        antiplatelet_plus_nsaid = (
            ("antiplatelet" in ta and "nsaid" in tb) or ("antiplatelet" in tb and "nsaid" in ta)
        )
        is_dapt = {a.inn_en, b.inn_en} == {"aspirin", "clopidogrel"}
        is_major = both_anticoag or anticoag_plus_high or antiplatelet_plus_nsaid
        sev_bl = "major" if is_major else "moderate"
        owner_bl: ResolutionOwner = "shared" if ("nsaid" in ta or "nsaid" in tb) else "prescriber"
        title = (
            "Duplicación anticoagulante: riesgo muy alto de hemorragia"
            if both_anticoag
            else (
                "Doble antiagregación plaquetaria: vigilar sangrados"
                if is_dapt
                else "Riesgo aumentado de sangrado por combinación concomitante"
            )
        )
        pat_title = (
            "Dos anticoagulantes juntos: confirmar hoy con el médico"
            if both_anticoag
            else (
                "Combinación frecuente para proteger el corazón (vigilar sangrados)"
                if is_dapt
                else "Mayor riesgo de sangrado al combinar estos remedios"
            )
        )
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_bl,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev_bl),
                resolution_owner=owner_bl,
                is_often_intentional=is_dapt,
                mechanism_type="PD",
                shared_pathways=["Hemostasia / Coagulación"],
                title_es=title,
                patient_title_es=pat_title,
                patient_summary_es=(
                    f"{a.inn_es} y {b.inn_es} suelen indicarse juntos a propósito tras eventos cardíacos o stent, pero aumentan la facilidad de moretones o sangrado digestivo."
                    if is_dapt
                    else f"Usar {a.inn_es} junto con {b.inn_es} incrementa de forma importante la facilidad para presentar moretones o sangrados (especialmente digestivos)."
                ),
                clinical_detail_es=f"Sinergia antihemostática {'crítica (duplicidad anticoagulante)' if both_anticoag else 'clínicamente relevante'} entre {a.inn_es} y {b.inn_es}.",
                red_flag_symptoms_es=["heces negras o con sangre", "moretones grandes sin golpe", "sangrado prolongado de encías o nariz"],
                symptoms_to_watch_es=["heces negras o con sangre", "moretones grandes sin golpe", "sangrado prolongado de encías o nariz"],
                management_es=(
                    (
                        "No suspender ninguno por cuenta propia; confirmar duración prevista con cardiología (ya cuenta con gastroprotección compatible en el esquema)."
                        if any(x.inn_en in ("pantoprazole", "rabeprazole") for x in drugs)
                        else "No suspender ninguno por cuenta propia; confirmar con el médico duración prevista y si corresponde gastroprotección (pantoprazol o rabeprazol)."
                    )
                    if is_dapt
                    else "Confirmar con tu médico que ambos estén indicados simultáneamente y valorar gastroprotección o evitar AINE."
                ),
                source="FDA Drug Labels / Farmacovigilancia Clínica",
            ),
        )

    # 6. Therapeutic duplication of NSAIDs
    for a, b in combinations(nsaid_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="shared",
                mechanism_type="PD",
                shared_pathways=["Duplicidad terapéutica (AINEs)"],
                title_es="Duplicación de antiinflamatorios (AINEs): alto riesgo gástrico y renal",
                patient_title_es="Dos antiinflamatorios de la misma familia al mismo tiempo",
                patient_summary_es=f"Tanto {a.inn_es} como {b.inn_es} son antiinflamatorios de la misma familia; tomarlos juntos no duplica el alivio pero sí multiplica el riesgo de úlcera, sangrado y daño renal.",
                clinical_detail_es="Duplicidad terapéutica AINE + AINE contraindicada en guías de seguridad farmacológica.",
                red_flag_symptoms_es=["dolor gástrico intenso", "heces negras", "disminución de orina"],
                symptoms_to_watch_es=["dolor gástrico intenso", "heces negras", "disminución de orina"],
                management_es="Consultar al médico o farmacéutico para utilizar solo un antiinflamatorio a la vez.",
                source="Guías de Seguridad Farmacológica / AEMPS SmPC",
            ),
        )

    # 7. Myopathy additive risk (Colchicine + Statins)
    myo_drugs = [d for d in drugs if "myopathy_risk" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(myo_drugs, 2):
        pair_set = {a.inn_en, b.inn_en}
        if "colchicine" in pair_set:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=a.inn_es,
                    drug_b_es=b.inn_es,
                    drug_a_en=a.inn_en,
                    drug_b_en=b.inn_en,
                    involved_drugs_en=[a.inn_en, b.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PK+PD",
                    shared_pathways=["Toxicidad muscular aditiva (miopatía)", "CYP3A4 / P-gp"],
                    title_es="Riesgo aumentado de daño muscular (miopatía / rabdomiólisis)",
                    patient_title_es="Mayor riesgo de dolor o desgaste muscular al juntar estos dos remedios",
                    patient_summary_es=f"Combinar {a.inn_es} con {b.inn_es} suma riesgo de dolor, calambres o lesión muscular severa (especialmente en mayores de 65 años o con deterioro renal).",
                    clinical_detail_es=f"Sinergia miotóxica entre colchicina y estatina ({a.inn_es} + {b.inn_es}); vigilar CPK y síntomas musculares.",
                    red_flag_symptoms_es=["dolor o debilidad muscular intensa", "orina marrón u oscura"],
                    symptoms_to_watch_es=["dolor o debilidad muscular intensa", "orina marrón u oscura"],
                    management_es="Consultar con el médico si se requiere ajuste de dosis o monitoreo de síntomas musculares.",
                    monitoring_labs_es=["CPK si aparece dolor o debilidad muscular"],
                    source="FDA Drug Labels / Farmacología Clínica",
                ),
            )

    # 8. CNS Depression additive risk (dynamic PD tags + WHO ATC N05BA/N05CD/N02A + legacy sets)
    cns_drugs = [d for d in drugs if "cns_depression" in PD_RISK_TAGS.get(d.inn_en, set())]
    _legacy_benzos = {"diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "lormetazepam", "clorazepate", "clotiazepam", "midazolam", "clobazam"}
    _legacy_opioids = {"tramadol", "codeine", "morphine", "oxycodone", "fentanyl", "tapentadol", "hydrocodone", "hydromorphone", "meperidine", "buprenorphine", "methadone"}
    benzos = {
        d.inn_en
        for d in cns_drugs
        if d.inn_en in _legacy_benzos
        or "benzo" in PD_RISK_TAGS.get(d.inn_en, set())
        or _drug_atc(d).startswith(("N05BA", "N05CD"))
    }
    opioids = {
        d.inn_en
        for d in cns_drugs
        if d.inn_en in _legacy_opioids
        or "opioid" in PD_RISK_TAGS.get(d.inn_en, set())
        or _drug_atc(d).startswith("N02A")
    }
    for a, b in combinations(cns_drugs, 2):
        pair_set = {a.inn_en, b.inn_en}
        is_opioid_benzo = (a.inn_en in opioids and b.inn_en in benzos) or (b.inn_en in opioids and a.inn_en in benzos)
        is_cloz_benzo = "clozapine" in pair_set and bool(pair_set & benzos)
        has_high_resp_risk = is_opioid_benzo or is_cloz_benzo or bool(pair_set & opioids)
        sev_cns = "major" if (is_opioid_benzo or is_cloz_benzo) else "moderate"

        # Proportionate anti-nocebo copy for non-opioid/non-benzo mild CNS pairs in younger/pregnant adults (e.g. Methyldopa + Cariban/Doxylamine!)
        if not has_high_resp_risk and not is_older:
            title_cns = "Somnolencia aditiva leve-moderada (vigilar reflejos al conducir)"
            pat_title_cns = "Ambos remedios pueden dar algo más de sueño juntos"
            pat_sum_cns = (
                f"Combinar {a.inn_es} con {b.inn_es} puede sumar somnolencia o mareo leve al levantarse. "
                f"Evita alcohol y ten precaución al conducir hasta ver cómo te sientes."
            )
            clin_det_cns = f"Efecto sedante aditivo leve-moderado del SNC entre {a.inn_es} y {b.inn_es}."
            rf_cns = ["somnolencia intensa que impida tus actividades", "mareo marcado al ponerte de pie"]
            src_cns = "Farmacología Clínica / Fichas Técnicas"
        else:
            title_cns = (
                "Riesgo grave de colapso cardiorrespiratorio / depresión respiratoria"
                if is_cloz_benzo
                else "Sedación excesiva y riesgo de caídas / depresión respiratoria"
            )
            pat_title_cns = "Dos remedios que suman sueño, reflejos lentos y riesgo de caídas"
            pat_sum_cns = (
                f"Combinar {a.inn_es} con {b.inn_es} potencia la somnolencia, enlentece los reflejos"
                + (" y aumenta el riesgo de respiración lenta." if has_high_resp_risk else " y aumenta el riesgo de caídas.")
            )
            clin_det_cns = (
                f"Depresión aditiva del SNC entre {a.inn_es} y {b.inn_es}"
                + (" (FDA Boxed Warning: opioide + benzodiazepina)." if is_opioid_benzo else " (riesgo cardiorrespiratorio clozapina + BZD)." if is_cloz_benzo else ".")
            )
            rf_cns = (
                ["somnolencia extrema", "respiración lenta o superficial", "caídas o confusión"]
                if has_high_resp_risk
                else ["somnolencia extrema", "mareo o caídas", "confusión nueva"]
            )
            src_cns = (
                "FDA Boxed Warning"
                if is_opioid_benzo
                else ("AEMPS / FDA Clozapine SmPC" if is_cloz_benzo else ("Farmacología Clínica Geriátrica / AEMPS SmPC" if is_older else "Farmacología Clínica"))
            )

        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_cns,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev_cns),
                resolution_owner="prescriber",
                mechanism_type="PD",
                shared_pathways=["Sistema Nervioso Central (sedación)"],
                title_es=title_cns,
                patient_title_es=pat_title_cns,
                patient_summary_es=pat_sum_cns,
                clinical_detail_es=clin_det_cns,
                red_flag_symptoms_es=rf_cns,
                symptoms_to_watch_es=rf_cns,
                management_es=(
                    "Evitar alcohol, no conducir si hay sueño y conversar con tu médico si puede simplificarse el esquema (no suspender benzodiazepinas de golpe)."
                    if ("benzo" in PD_RISK_TAGS.get(a.inn_en, set()) or "benzo" in PD_RISK_TAGS.get(b.inn_en, set()))
                    else "Evitar alcohol y vigilar somnolencia o mareo al levantarte (no suspender tu medicación indicada sin consultar)."
                ),
                source=src_cns,
            ),
        )

    # 9. Hyperkalemia & Dual RAAS blockade (IECA+ARA-II, RAAS+Spironolactone/Finerenone/Eplerenone, RAAS/MRA+Trimethoprim)
    k_drugs = [d for d in drugs if "hyperkalemia" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(k_drugs, 2):
        ta = PD_RISK_TAGS.get(a.inn_en, set())
        tb = PD_RISK_TAGS.get(b.inn_en, set())
        dual_raas = ("raas_blocker" in ta and "raas_blocker" in tb)
        _mra_set = {"spironolactone", "eplerenone", "finerenone"}
        raas_plus_mra = (
            ("raas_blocker" in ta and b.inn_en in _mra_set)
            or ("raas_blocker" in tb and a.inn_en in _mra_set)
        )
        is_finerenone_kdigo = (
            raas_plus_mra
            and ("finerenone" in (a.inn_en, b.inn_en))
            and not dual_raas
            and profile.renal_status != "severe_ckd"
        )
        # Standard KDIGO DM2+CKD nephron-protection (RAAS + Finerenone in mild/moderate CKD) is intentional with K+/Cr monitoring!
        has_kcl = "potassium chloride" in (a.inn_en, b.inn_en)
        has_renal_or_k_risk = (
            profile.has_known_ckd
            or profile.renal_context in ("aki_unstable", "hemodialysis", "peritoneal_dialysis", "crrt")
            or "hyperkalemia" in profile.metabolic_flags
        )
        sev_k = "moderate" if is_finerenone_kdigo else ("major" if (dual_raas or has_renal_or_k_risk or has_kcl) else "moderate")
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_k,  # type: ignore[arg-type]
                actionability_tier="adjust_monitor" if is_finerenone_kdigo else _tier_from_severity(sev_k),
                resolution_owner="prescriber",
                is_often_intentional=raas_plus_mra and not dual_raas and not has_kcl,
                mechanism_type="PD",
                shared_pathways=["Balance renal de potasio" + (" / Doble bloqueo SRAA" if dual_raas else "")],
                title_es=(
                    "Doble bloqueo antihipertensivo (IECA + ARA-II): riesgo renal y de potasio alto"
                    if dual_raas
                    else (
                        "Asociación nefroprotectora habitual (vigilar potasio sérico y creatinina)"
                        if is_finerenone_kdigo
                        else "Riesgo de elevación de potasio en sangre (hiperkalemia)"
                    )
                ),
                patient_title_es=(
                    "Dos remedios de la presión muy parecidos que exigen mucho al riñón"
                    if dual_raas
                    else (
                        "Combinación habitual para proteger riñón y corazón (solo requiere control de potasio)"
                        if is_finerenone_kdigo
                        else "Ambos remedios suben el potasio (evitar sales de potasio y controlar exámenes)"
                    )
                ),
                patient_summary_es=(
                    f"Finerenona suele indicarse a propósito junto a {a.inn_es if b.inn_en == 'finerenone' else b.inn_es} para proteger riñón y corazón (guías KDIGO); "
                    "no suspendas ninguno: solo cumple los controles de potasio (K+) a las 4 semanas y evita sales de potasio o jugo de pomelo."
                    if is_finerenone_kdigo
                    else f"Tanto {a.inn_es} como {b.inn_es} retienen potasio en el riñón; usados juntos requieren controles periódicos de potasio y función renal."
                ),
                clinical_detail_es=(
                    f"Combinación estándar KDIGO (IECA/ARA-II + finerenona en ERC/DM2): vigilar K+ sérico a las 4 semanas y TFG (suspender/ajustar si K+ >5,5 mEq/L)."
                    if is_finerenone_kdigo
                    else f"{'Doble bloqueo del sistema renina-angiotensina (desaconsejado por EMA/FDA/KDIGO)' if dual_raas else 'Efecto hiperkalémico aditivo'} entre {a.inn_es} y {b.inn_es}."
                ),
                red_flag_symptoms_es=["debilidad muscular progresiva", "palpitaciones o pulso irregular"],
                symptoms_to_watch_es=["debilidad muscular progresiva", "palpitaciones o pulso irregular"],
                management_es=(
                    "Mantener la asociación nefroprotectora sin suspenderla por cuenta propia; controlar potasio sérico a las 4 semanas y evitar sales con potasio (Biosal/Sal Light) y pomelo."
                    if is_finerenone_kdigo
                    else "Mantener controles de laboratorio (potasio y creatinina) y evitar suplementos o sales bajas en sodio con potasio (Biosal/Sal Light) sin orden médica."
                ),
                monitoring_labs_es=["Potasio sérico y creatinina (función renal)"],
                source="FDA Drug Labels / Guías KDIGO",
            ),
        )

    # 10. Tacrolimus + NSAIDs acute nephrotoxicity
    cni_drugs = [d for d in drugs if "nephrotox_cni" in PD_RISK_TAGS.get(d.inn_en, set())]
    for cni in cni_drugs:
        for ns in nsaid_drugs:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=cni.inn_es,
                    drug_b_es=ns.inn_es,
                    drug_a_en=cni.inn_en,
                    drug_b_en=ns.inn_en,
                    involved_drugs_en=[cni.inn_en, ns.inn_en],
                    severity="major",
                    mechanism_type="PD",
                    shared_pathways=["Hemodinamia renal (nefrotoxicidad aditiva)"],
                    title_es="Alto riesgo de lesión renal aguda (tacrolimus + AINE)",
                    patient_summary_es=f"Los antiinflamatorios como {ns.inn_es} pueden dañar rápidamente el riñón cuando se combinan con {cni.inn_es}.",
                    clinical_detail_es="Vasoconstricción arteriolar aferente sinérgica (inhibidor de calcineurina + inhibición de prostaglandinas renales).",
                    red_flag_symptoms_es=["disminución de orina", "hinchazón rápida de piernas", "subida de creatinina/presión"],
                    symptoms_to_watch_es=["disminución de orina", "hinchazón rápida de piernas"],
                    management_es="Evitar AINEs y consultar siempre con el equipo de trasplante antes de tomar analgésicos.",
                    source="FDA Drug Labels / Guías KDIGO Trasplante",
                ),
            )

    # 11. Triple Whammy nephrotoxicity (RAAS + Diuretic + NSAID) — records ALL RAAS + ALL diuretics + NSAID in involved_drugs_en!
    raas = [d for d in drugs if "raas_blocker" in PD_RISK_TAGS.get(d.inn_en, set())]
    diuretics = [d for d in drugs if "diuretic" in PD_RISK_TAGS.get(d.inn_en, set())]
    if raas and diuretics and nsaid_drugs:
        r0, d0, n0 = raas[0], diuretics[0], nsaid_drugs[0]
        diur_label = " / ".join(d.inn_es for d in diuretics[:2])
        all_tw_inns = list(dict.fromkeys([d.inn_en for d in raas] + [d.inn_en for d in diuretics] + [d.inn_en for d in nsaid_drugs]))
        n0_box = n0.source_combo_brand.split(" (")[0].strip() if n0.source_combo_brand else None
        n0_siblings = (
            [x.inn_es for x in drugs if x.source_combo_brand == n0.source_combo_brand and x.inn_en != n0.inn_en]
            if n0.source_combo_brand
            else []
        )
        tw_alt_label = (
            f"Suspender la caja combinada {n0_box} ({n0.inn_es} + {', '.join(n0_siblings)}) y usar Paracetamol como analgésico (si no hay contraindicación hepática)"
            if n0_box and n0_siblings
            else f"Suspender {n0.inn_es} y usar Paracetamol como analgésico (si no hay contraindicación hepática)"
        )
        interactions.append(
            InteractionFinding(
                drug_a_es=f"{r0.inn_es} + {diur_label}",
                drug_b_es=n0.inn_es,
                drug_a_en=r0.inn_en,
                drug_b_en=n0.inn_en,
                involved_drugs_en=all_tw_inns,
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="shared",
                mechanism_type="PD",
                shared_pathways=["Autorregulación hemodinámica renal (Triple Whammy)"],
                title_es="Alerta renal 'Triple Whammy' (antihipertensivo + diurético + AINE)",
                patient_title_es="Combinación de 3 remedios que exige mucho a tus riñones",
                patient_summary_es=(
                    f"La combinación de {r0.inn_es}, {diur_label} y {n0.inn_es} reduce el flujo sanguíneo del riñón "
                    f"y aumenta significativamente el riesgo de lesión renal aguda."
                ),
                clinical_detail_es=(
                    "Interacción hemodinámica renal clásica ('Triple Whammy'): IECA/ARA-II + diurético + AINE "
                    "elevan el riesgo de AKI, especialmente en mayores de 65 años o ante deshidratación."
                ),
                red_flag_symptoms_es=["disminución notable de la cantidad de orina", "hinchazón de piernas", "fatiga o náuseas intensas"],
                symptoms_to_watch_es=["disminución notable de la cantidad de orina", "hinchazón de piernas"],
                management_es="Evitar automedicarse con AINEs y consultar con el médico o farmacéutico un analgésico alternativo (ej. paracetamol).",
                monitoring_labs_es=["Creatinina sérica y potasio si hubo uso de AINE"],
                structured_alternatives=[
                    TherapeuticOption(
                        option_id="triple_whammy_paracetamol",
                        action_type="switch_drug",
                        target_drug_es=n0_box or n0.inn_es,
                        label_es=tw_alt_label,
                        rationale_es="Protege la perfusión glomerular manteniendo el tratamiento antihipertensivo"
                        + (f" y retira también {', '.join(n0_siblings)} de la misma caja." if n0_siblings else "."),
                        public_formulary_friendly=True,
                    )
                ],
                source="Farmacología Clínica / Guías de Seguridad Renal",
            )
        )
    elif raas and nsaid_drugs:
        # 11b. Curated ACEi/ARB + NSAID interaction (even without diuretic: BP elevation + renal vigilance!)
        for r0 in raas:
            for n0 in nsaid_drugs:
                is_ckd_or_old = is_older or profile.has_known_ckd
                sev_rn = "major" if is_ckd_or_old else "moderate"
                _merge_or_append_pd(
                    interactions,
                    InteractionFinding(
                        drug_a_es=r0.inn_es,
                        drug_b_es=n0.inn_es,
                        drug_a_en=r0.inn_en,
                        drug_b_en=n0.inn_en,
                        involved_drugs_en=[r0.inn_en, n0.inn_en],
                        severity=sev_rn,  # type: ignore[arg-type]
                        actionability_tier=_tier_from_severity(sev_rn),
                        resolution_owner="shared",
                        mechanism_type="PD",
                        shared_pathways=["Presión arterial y perfusión renal (IECA/ARA-II + AINE)"],
                        title_es=f"Los antiinflamatorios ({n0.inn_es}) pueden subir la presión y exigir al riñón junto a {r0.inn_es}",
                        patient_title_es=f"{n0.inn_es} puede restar efecto a tu pastilla de la presión ({r0.inn_es}) y cargar el riñón",
                        patient_summary_es=(
                            f"{n0.inn_es} retiene algo de sal y agua y reduce el flujo sanguíneo renal, por lo que puede subir la presión arterial "
                            f"y restar eficacia a {r0.inn_es}. Úsalo solo los pocos días indicados (o consulta si te sirve paracetamol) y controla tu presión."
                        ),
                        clinical_detail_es=(
                            f"Antagonismo antihipertensivo (+3–6 mmHg PAS) y riesgo de LRA/hiperkalemia por inhibición de prostaglandinas renales ({r0.inn_es} + {n0.inn_es})."
                        ),
                        red_flag_symptoms_es=["subida de presión arterial", "hinchazón de tobillos", "disminución de orina"],
                        symptoms_to_watch_es=["presión arterial más alta de lo habitual", "hinchazón de tobillos"],
                        management_es="Limitar el antiinflamatorio a la menor dosis y duración posibles, medir la presión arterial y valorar paracetamol como alternativa si el dolor lo permite.",
                        source="Guías ESC/ESH & KDIGO / Farmacología Clínica",
                    ),
                )

    # 12. Older adult (>=65) anticholinergic burden OR antibiotic + PPI C. difficile vigilance
    if is_older:
        antichol = [d for d in drugs if "anticholinergic" in PD_RISK_TAGS.get(d.inn_en, set())]
        for a, b in combinations(antichol, 2):
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=a.inn_es,
                    drug_b_es=b.inn_es,
                    drug_a_en=a.inn_en,
                    drug_b_en=b.inn_en,
                    involved_drugs_en=[a.inn_en, b.inn_en],
                    severity="moderate",
                    actionability_tier="adjust_monitor",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Carga anticolinérgica en adulto mayor (≥65 años)"],
                    title_es="Carga anticolinérgica acumulada en adulto mayor",
                    patient_title_es="Dos remedios que pueden sumar confusión, boca seca o caídas",
                    patient_summary_es=f"Usar {a.inn_es} junto a {b.inn_es} después de los 65 años aumenta el riesgo de confusión, estreñimiento, retención urinaria y caídas.",
                    clinical_detail_es="Seguridad geriátrica (AEMPS / FDA Geriatric Use): evitar la combinación de fármacos con fuerte actividad anticolinérgica en mayores de 65 años.",
                    red_flag_symptoms_es=["confusión o desorientación nueva", "dificultad para orinar", "mareo con caídas"],
                    symptoms_to_watch_es=["boca muy seca o estreñimiento", "confusión nueva"],
                    management_es="Revisar con el médico si alguno puede sustituirse por una alternativa con menor efecto anticolinérgico.",
                    source="Farmacología Clínica Geriátrica / AEMPS SmPC",
                ),
            )

        abx = [d for d in drugs if "cdiff_antibiotic" in PD_RISK_TAGS.get(d.inn_en, set())]
        ppis = [d for d in drugs if "cdiff_ppi" in PD_RISK_TAGS.get(d.inn_en, set())]
        if abx and ppis:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=ppis[0].inn_es,
                    drug_b_es=abx[0].inn_es,
                    drug_a_en=ppis[0].inn_en,
                    drug_b_en=abx[0].inn_en,
                    involved_drugs_en=[ppis[0].inn_en, abx[0].inn_en],
                    severity="minor",
                    actionability_tier="reference_only",
                    resolution_owner="shared",
                    is_often_intentional=True,
                    mechanism_type="PD",
                    shared_pathways=["Microbiota intestinal (C. difficile)"],
                    title_es="Vigilancia de diarrea asociada a antibióticos + IBP en mayores de 65 años",
                    patient_title_es="Vigilar diarrea líquida intensa durante o después del antibiótico",
                    patient_summary_es=(
                        f"Combinar un protector gástrico ({ppis[0].inn_es}) con antibióticos ({abx[0].inn_es}) es habitual en esquemas como H. pylori, "
                        f"pero en mayores de 65 años conviene consultar si aparece diarrea líquida intensa o persistente."
                    ),
                    clinical_detail_es="La supresión ácida + antibióticos de amplio espectro incrementa el riesgo de infección por Clostridioides difficile en adultos mayores.",
                    red_flag_symptoms_es=["diarrea acuosa frecuente (≥3–4 veces/día) con fiebre o dolor abdominal durante o semanas después del tratamiento"],
                    symptoms_to_watch_es=["diarrea acuosa persistente con fiebre"],
                    management_es="No suspender el esquema sin consultar; acudir a médico si aparece diarrea acuosa severa o persistente.",
                    source="FDA Drug Safety / Guías IDSA",
                ),
            )

    # 13. SAFETY FIX (v0.4.0 + v0.7.0 contextual PPI check): Corticosteroid + NSAID / Anticoagulant / Antiplatelet GI bleeding
    corticosteroids = [d for d in drugs if "corticosteroid" in PD_RISK_TAGS.get(d.inn_en, set())]
    anticoags = [d for d in drugs if "anticoagulant" in PD_RISK_TAGS.get(d.inn_en, set())]
    antiplatelets = [d for d in drugs if "antiplatelet" in PD_RISK_TAGS.get(d.inn_en, set())]
    has_active_ppi = any("ppi" in PD_RISK_TAGS.get(d.inn_en, set()) for d in drugs)
    for cort in corticosteroids:
        for ns in nsaid_drugs:
            short_protected = (
                has_active_ppi
                and not is_older
                and not anticoags
                and not antiplatelets
                and not cort.is_chronic
                and not ns.is_chronic
            )
            sev_cn = "moderate" if short_protected else "major"
            tier_cn = "adjust_monitor" if short_protected else "avoid_modify"
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=cort.inn_es,
                    drug_b_es=ns.inn_es,
                    drug_a_en=cort.inn_en,
                    drug_b_en=ns.inn_en,
                    involved_drugs_en=[cort.inn_en, ns.inn_en],
                    severity=sev_cn,  # type: ignore[arg-type]
                    actionability_tier=tier_cn,  # type: ignore[arg-type]
                    resolution_owner="shared",
                    is_often_intentional=short_protected,
                    mechanism_type="PD",
                    shared_pathways=["Mucosa gástrica / Riesgo de úlcera y sangrado GI"],
                    title_es=(
                        "Ciclo corto corticoide + AINE (protegido con IBP — vigilar síntomas gástricos)"
                        if short_protected
                        else "Alto riesgo de úlcera y sangrado gástrico (corticoide + AINE)"
                    ),
                    patient_title_es=(
                        "Receta corta para dolor agudo ya protegida con protector gástrico (vigilar estómago)"
                        if short_protected
                        else "Combinación agresiva para el estómago: riesgo alto de úlcera o sangrado"
                    ),
                    patient_summary_es=(
                        f"Combinar {cort.inn_es} con {ns.inn_es} irrita más el estómago, pero tu receta ya incluye protector gástrico para este ciclo breve. "
                        f"Tómalos siempre con comida, respeta los pocos días indicados y evita alcohol."
                        if short_protected
                        else (
                            f"Tomar {cort.inn_es} junto con {ns.inn_es} multiplica el riesgo de irritación severa, "
                            f"úlcera o sangrado digestivo"
                            + (" (riesgo aún mayor a partir de los 65 años)." if is_older else " (especialmente sin protector gástrico).")
                        )
                    ),
                    clinical_detail_es=(
                        f"Coadministración breve corticoide ({cort.inn_es}) + AINE ({ns.inn_es}) cubierta con IBP activo en paciente <65 años sin anticoagulación; limitar duración y vigilar alarma GI."
                        if short_protected
                        else f"Sinergia gastrolesiva mayor entre corticoide sistémico ({cort.inn_es}) y AINE ({ns.inn_es}); evitar o valorar gastroprotección con IBP."
                    ),
                    red_flag_symptoms_es=["heces negras o con sangre", "dolor intenso en la boca del estómago", "vómitos oscuros"],
                    symptoms_to_watch_es=["heces negras o con sangre", "dolor intenso de estómago"],
                    management_es=(
                        "Mantener el protector gástrico antes del desayuno, tomar el corticoide y el antiinflamatorio con comida, limitar a los días recetados y consultar si aparece dolor gástrico fuerte o heces negras."
                        if short_protected
                        else "Evitar AINEs mientras tomas corticoides (valorar paracetamol como alternativa) o confirmar gastroprotección con tu médico."
                    ),
                    structured_alternatives=(
                        []
                        if short_protected
                        else [
                            TherapeuticOption(
                                option_id=f"cort_nsaid_parac_{ns.inn_en}",
                                action_type="switch_drug",
                                target_drug_es=ns.inn_es,
                                label_es=f"Evitar {ns.inn_es} durante el corticoide y valorar Paracetamol",
                                rationale_es="Reduce sustancialmente el riesgo de hemorragia digestiva alta.",
                                public_formulary_friendly=True,
                            )
                        ]
                    ),
                    source=(
                        "FDA Drug Labels / Pediatría Clínica"
                        if profile.age_band == "0-17"
                        else "FDA Drug Labels / EMA EPAR · Guías ACG"
                    ),
                ),
            )
        for ac in anticoags:
            is_vka = ac.inn_en in ("warfarin", "acenocoumarol")
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=cort.inn_es,
                    drug_b_es=ac.inn_es,
                    drug_a_en=cort.inn_en,
                    drug_b_en=ac.inn_en,
                    involved_drugs_en=[cort.inn_en, ac.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PK+PD" if is_vka else "PD",
                    shared_pathways=(
                        ["Hemostasia / Mucosa GI / Variabilidad de INR"]
                        if is_vka
                        else ["Hemostasia / Mucosa gástrica (riesgo hemorrágico GI)"]
                    ),
                    title_es=(
                        "Mayor riesgo de sangrado digestivo y alteración del INR (corticoide + anticoagulante)"
                        if is_vka
                        else "Mayor riesgo de sangrado digestivo (corticoide sistémico + anticoagulante)"
                    ),
                    patient_title_es=(
                        "El corticoide puede desajustar el anticoagulante y facilitar sangrados"
                        if is_vka
                        else "El corticoide y el anticoagulante juntos aumentan el riesgo de sangrado gástrico"
                    ),
                    patient_summary_es=(
                        f"{cort.inn_es} puede irritar el estómago y elevar el efecto de {ac.inn_es}, aumentando el riesgo de sangrados."
                        if is_vka
                        else f"{cort.inn_es} puede irritar la mucosa gástrica y facilitar sangrados mientras tomas {ac.inn_es}."
                    ),
                    clinical_detail_es=(
                        f"Corticoides sistémicos potencian riesgo hemorrágico GI y pueden elevar el INR con cumarínicos ({ac.inn_es})."
                        if is_vka
                        else f"Corticoides sistémicos aumentan el riesgo de ulceración y sangrado gastrointestinal al combinarse con {ac.inn_es}."
                    ),
                    red_flag_symptoms_es=["heces negras o con sangre", "moretones grandes sin golpe", "sangrado de encías/nariz"],
                    symptoms_to_watch_es=["heces negras", "moretones espontáneos"],
                    management_es=(
                        "Avisar al médico/unidad de anticoagulación para vigilar INR (en 3–5 días) y valorar protección gástrica."
                        if is_vka
                        else "Valorar protección gástrica, usar la menor dosis/duración eficaz del corticoide y vigilar signos de sangrado digestivo."
                    ),
                    monitoring_labs_es=(
                        ["INR a los 3–5 días si toma warfarina o Sintrom"]
                        if is_vka
                        else ["Hemoglobina / vigilancia clínica de sangrado digestivo"]
                    ),
                    source="FDA Drug Labels / Farmacovigilancia Clínica",
                ),
            )
        for ap in antiplatelets:
            # Pediatric safety guard: NEVER tell a parent "No suspender el antiagregante" for Aspirin in <18!
            if profile.age_band == "0-17" and ap.inn_en == "aspirin":
                _merge_or_append_pd(
                    interactions,
                    InteractionFinding(
                        drug_a_es=cort.inn_es,
                        drug_b_es=ap.inn_es,
                        drug_a_en=cort.inn_en,
                        drug_b_en=ap.inn_en,
                        involved_drugs_en=[cort.inn_en, ap.inn_en],
                        severity="major",
                        actionability_tier="avoid_modify",
                        resolution_owner="prescriber",
                        mechanism_type="PD",
                        shared_pathways=["Pediatría · Síndrome de Reye / Mucosa gástrica"],
                        title_es="CONTRAINDICADO EN PEDIATRÍA: evitar Aspirina en menores de 18 años (riesgo de síndrome de Reye)",
                        patient_title_es="NO dar Aspirina a menores de 18 años (riesgo de síndrome de Reye e irritación gástrica)",
                        patient_summary_es="La aspirina debe evitarse en niños y adolescentes con fiebre o cuadros virales por riesgo grave de síndrome de Reye, y junto a corticoides irrita doblemente el estómago.",
                        clinical_detail_es="Contraindicación pediátrica de salicilatos en cuadros febriles/virales (síndrome de Reye) + lesión mucosa aditiva con corticoides.",
                        red_flag_symptoms_es=["vómitos repetidos", "somnolencia inusual o irritabilidad", "confusión"],
                        symptoms_to_watch_es=["vómitos persistentes", "somnolencia inusual"],
                        management_es="Retirar/NO administrar Aspirina y usar exclusivamente el antipirético indicado por pediatría dosificado por peso (mg/kg).",
                        source="AAP / AEMPS / FDA Pediatric Safety",
                    ),
                )
                continue
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=cort.inn_es,
                    drug_b_es=ap.inn_es,
                    drug_a_en=cort.inn_en,
                    drug_b_en=ap.inn_en,
                    involved_drugs_en=[cort.inn_en, ap.inn_en],
                    severity="moderate",
                    actionability_tier="adjust_monitor",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Mucosa gástrica / Hemostasia"],
                    title_es="Riesgo aumentado de irritación y sangrado digestivo (corticoide + antiagregante)",
                    patient_title_es="Cuidar el estómago al combinar corticoide con antiagregante",
                    patient_summary_es=f"Combinar {cort.inn_es} con {ap.inn_es} aumenta el riesgo de gastritis o sangrado digestivo.",
                    clinical_detail_es="Efecto lesivo gástrico sumado a antiagregación plaquetaria; valorar gastroprotección si curso >7 días o factores de riesgo.",
                    red_flag_symptoms_es=["heces negras", "dolor intenso en la boca del estómago"],
                    symptoms_to_watch_es=["dolor gástrico persistente", "heces negras"],
                    management_es="No suspender el antiagregante; consultar con el médico si conviene protección gástrica mientras dura el corticoide.",
                    source="Guías ACG / Farmacología Clínica",
                ),
            )

    # 14. SAFETY FIX (v0.4.0): Therapeutic Class Duplications (different INNs, same pharmacological class!)
    # 14a. PPI + PPI
    ppi_drugs = [d for d in drugs if "ppi" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(ppi_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="shared",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de clase terapéutica (IBP / protectores gástricos)"],
                title_es="Duplicidad terapéutica: dos protectores gástricos (IBP) a la vez",
                patient_title_es="Dos protectores gástricos de la misma familia al mismo tiempo",
                patient_summary_es=(
                    f"{a.inn_es} y {b.inn_es} cumplen exactamente la misma función en el estómago; "
                    f"tomar dos a la vez no aporta beneficio extra y suele ocurrir cuando una receta nueva se suma al protector habitual."
                ),
                clinical_detail_es=f"Duplicidad de clase ATC A02BC (IBP): {a.inn_es} + {b.inn_es}. Conciliar para dejar un único IBP.",
                red_flag_symptoms_es=[],
                symptoms_to_watch_es=[],
                management_es="Confirmar hoy con el médico o farmacéutico cuál de los dos protectores gástricos dejar en el pastillero.",
                source="Conciliación Terapéutica · FDA SPL / EMA EPAR",
            ),
        )

    # 14b. Statin + Statin
    statin_drugs = [d for d in drugs if "statin" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(statin_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="prescriber",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de clase terapéutica (Estatinas · riesgo muscular)"],
                title_es="Duplicidad terapéutica: dos estatinas a la vez (riesgo muscular y hepático)",
                patient_title_es="Dos remedios del colesterol de la misma familia: confirmar hoy cuál dejar",
                patient_summary_es=(
                    f"{a.inn_es} y {b.inn_es} son ambos estatinas para el colesterol; tomarlas juntas "
                    f"multiplica el riesgo de dolor/lesión muscular sin mejorar la seguridad."
                ),
                clinical_detail_es=f"Duplicidad de clase ATC C10AA (Estatinas): {a.inn_es} + {b.inn_es}. Frecuente al migrar entre receta privada y APS; dejar solo una.",
                red_flag_symptoms_es=["dolor o debilidad muscular inusual", "orina oscura"],
                symptoms_to_watch_es=["dolor muscular", "calambres"],
                management_es="Confirmar de inmediato con tu médico o farmacéutico cuál de las dos cajas es la receta vigente y retirar la anterior.",
                monitoring_labs_es=["CPK si aparece dolor muscular"],
                source="Guías de Seguridad Farmacológica / Conciliación",
            ),
        )

    # 14c. Benzodiazepine + Benzodiazepine
    benzo_drugs = [d for d in drugs if "benzo" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(benzo_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major" if is_older else "moderate",
                actionability_tier="avoid_modify" if is_older else "adjust_monitor",
                resolution_owner="prescriber",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de clase (Benzodiazepinas · caídas y sedación)"],
                title_es="Duplicidad de benzodiazepinas: sedación acumulada y riesgo de caídas",
                patient_title_es="Dos tranquilizantes o pastillas para dormir de la misma familia",
                patient_summary_es=(
                    f"Tomar {a.inn_es} junto con {b.inn_es} suma sedación, enlentece los reflejos y eleva mucho el riesgo de caídas o confusión."
                ),
                clinical_detail_es=f"Duplicidad de clase (Benzodiazepinas): {a.inn_es} + {b.inn_es} (seguridad geriátrica / fichas técnicas AEMPS-FDA). Evaluar simplificación gradual.",
                red_flag_symptoms_es=["somnolencia extrema", "caídas o desorientación"],
                symptoms_to_watch_es=["mareo matutino", "somnolencia diurna"],
                management_es="NO suspender de golpe (riesgo de rebote/abstinencia); conversar con tu médico cómo simplificar el esquema gradualmente.",
                source="Farmacología Clínica Geriátrica / AEMPS SmPC",
            ),
        )

    # 14d. SSRI/SNRI + SSRI/SNRI
    ssri_drugs = [d for d in drugs if "ssri" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(ssri_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="prescriber",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de clase (ISRS/IRSN · riesgo serotoninérgico)"],
                title_es="Duplicidad de antidepresivos ISRS/IRSN (verificar si es cambio gradual)",
                patient_title_es="Dos antidepresivos de la misma familia juntos: confirmar si estás cambiando de uno a otro",
                patient_summary_es=(
                    f"{a.inn_es} y {b.inn_es} pertenecen a la misma familia; salvo que tu médico esté haciendo una transición breve planificada, "
                    f"tomarlos juntos sube el riesgo de exceso de serotonina."
                ),
                clinical_detail_es=f"Duplicidad de clase ISRS/IRSN ({a.inn_es} + {b.inn_es}); confirmar si corresponde a titulación cruzada supervisada.",
                red_flag_symptoms_es=["agitación, temblor o sudoración excesiva", "palpitaciones"],
                symptoms_to_watch_es=["agitación", "temblor", "sudoración"],
                management_es="NO suspender ninguno por cuenta propia; confirmar con el médico si se trata de un traspaso temporal o una duplicidad.",
                source="FDA Drug Labels / Farmacología Clínica",
            ),
        )

    # 14e. Antipsychotic + Antipsychotic
    antipsych_drugs = [d for d in drugs if "antipsychotic" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(antipsych_drugs, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major" if is_older else "moderate",
                actionability_tier="avoid_modify" if is_older else "adjust_monitor",
                resolution_owner="prescriber",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de antipsicóticos (QT / sedación / extrapiramidal)"],
                title_es="Uso simultáneo de dos antipsicóticos (confirmar conciliación especializada)",
                patient_title_es="Dos medicamentos de la misma familia: confirmar pauta con el especialista",
                patient_summary_es=f"Combinar {a.inn_es} con {b.inn_es} aumenta somnolencia, rigidez, caídas y exigencia cardíaca (QT).",
                clinical_detail_es=f"Polifarmacia antipsicótica ({a.inn_es} + {b.inn_es}); confirmar si existe indicación especializada explícita.",
                red_flag_symptoms_es=["rigidez muscular marcada", "mareo súbito o palpitaciones", "caídas"],
                symptoms_to_watch_es=["somnolencia marcada", "temblor o rigidez"],
                management_es="No suspender bruscamente; confirmar pauta vigente con psiquiatría/neurología.",
                source="Farmacología Clínica Geriátrica / AEMPS SmPC",
            ),
        )

    # 15. Lithium + NSAIDs / Diuretics / RAAS blockers (acute lithium toxicity!)
    lithium_drugs = [d for d in drugs if d.inn_en == "lithium"]
    if lithium_drugs:
        li = lithium_drugs[0]
        li_perps = nsaid_drugs + diuretics + raas
        for perp in li_perps:
            is_nsaid_perp = perp in nsaid_drugs
            is_thiazide_perp = perp.inn_en in ("hydrochlorothiazide", "chlorthalidone", "indapamide")
            is_raas_perp = perp in raas
            if is_thiazide_perp:
                detail_li = (
                    f"{perp.inn_es} (diurético tiazídico) aumenta la reabsorción tubular proximal de sodio y litio "
                    f"(↑litemia 25–60 %, toxicidad frecuente); valorar relevo antihipertensivo sin retención de litio "
                    f"(p. ej. calcioantagonista como amlodipino) o pausa temporal en LRA. Referencia EXTRIP: ante "
                    f"neurotoxicidad grave, la terapia extracorpórea prioriza la clínica neurológica sobre la litemia "
                    f"aislada y contempla rebote post-hemodiálisis."
                )
                mgmt_li = (
                    f"Valorar con el médico relevo de {perp.inn_es} por alternativa neutra sobre litio (ej. amlodipino) "
                    f"o pausa temporal si hay LRA/deshidratación; monitorizar litemia, creatinina y signos neurológicos."
                )
            elif is_raas_perp:
                detail_li = (
                    f"{perp.inn_es} reduce la excreción renal de litio por descenso de perfusión glomerular y "
                    f"reabsorción proximal (↑litemia 25–50 %), especialmente en deshidratación o LRA (referencia EXTRIP "
                    f"si aparecen signos neurológicos graves)."
                )
                mgmt_li = "Coordinar con el médico control temprano de litemia y función renal o alternativa antihipertensiva (ej. amlodipino)."
            else:
                detail_li = (
                    f"{perp.inn_es} inhibe prostaglandinas renales y disminuye el aclaramiento de litio "
                    f"(↑litemia 25–60 %); evitar AINEs sistémicos y vigilar función renal y litemia estrechamente."
                )
                mgmt_li = "Evitar automedicarse con AINEs y avisar al médico para valorar alternativa analgésica (p. ej. paracetamol) y medir litemia."
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=li.inn_es,
                    drug_b_es=perp.inn_es,
                    drug_a_en=li.inn_en,
                    drug_b_en=perp.inn_en,
                    involved_drugs_en=[li.inn_en, perp.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PK",
                    shared_pathways=["Excreción renal de litio (índice terapéutico estrecho)"],
                    title_es=f"Alto riesgo de intoxicación por litio al combinar con {perp.inn_es}",
                    patient_title_es=f"{perp.inn_es} puede hacer que el litio se acumule peligrosamente",
                    patient_summary_es=(
                        f"{perp.inn_es} reduce la eliminación renal de litio, elevando sus niveles en sangre hasta rangos tóxicos "
                        f"(temblor intenso, vómitos, diarrea o confusión)."
                    ),
                    clinical_detail_es=detail_li,
                    red_flag_symptoms_es=["temblor grueso de manos", "diarrea o vómitos persistentes", "confusión, ataxia o visión borrosa"],
                    symptoms_to_watch_es=["temblor marcado", "náuseas o mareo"],
                    management_es=mgmt_li,
                    monitoring_labs_es=["Litemia sérica, creatinina/TFGe y electrolitos en 5–7 días (o inmediato si LRA/síntomas)"],
                    source="FDA Drug Label / Guías CANMAT · EXTRIP",
                ),
            )

    # 16. Methotrexate + NSAIDs / Trimethoprim-Sulfamethoxazole (potentially fatal myelosuppression!)
    mtx_drugs = [d for d in drugs if d.inn_en == "methotrexate"]
    if mtx_drugs:
        mtx = mtx_drugs[0]
        trim_sulfa = [d for d in drugs if d.inn_en in ("trimethoprim", "sulfamethoxazole")]
        for perp in trim_sulfa + nsaid_drugs:
            is_tmp = perp.inn_en in ("trimethoprim", "sulfamethoxazole")
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=mtx.inn_es,
                    drug_b_es=perp.inn_es,
                    drug_a_en=mtx.inn_en,
                    drug_b_en=perp.inn_en,
                    involved_drugs_en=[mtx.inn_en, perp.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PK+PD" if is_tmp else "PK",
                    shared_pathways=["Antagonismo de folatos / Excreción renal de metotrexato"],
                    title_es=(
                        f"CONTRAINDICADO / RIESGO FATAL: pancitopenia severa (Metotrexato + {perp.inn_es})"
                        if is_tmp
                        else f"Riesgo grave de toxicidad hematológica (metotrexato + {perp.inn_es})"
                    ),
                    patient_title_es=f"Combinación de alto cuidado: {perp.inn_es} puede volver tóxico el metotrexato",
                    patient_summary_es=(
                        f"Combinar metotrexato con {perp.inn_es} puede hacer caer peligrosamente las defensas (glóbulos blancos) y dañar el riñón o la boca."
                    ),
                    clinical_detail_es=(
                        "Bloqueo dual de folatos + desplazamiento/reducción tubular renal de metotrexato (riesgo de pancitopenia fatal). "
                        "En toxicidad establecida o mucositis/citopenia por MTX semanal, la literatura de toxicología clínica destaca iniciar rescate inmediato con ácido folínico (Leucovorina IV) sin esperar nivel sérico de MTX (un nivel <0,05 µmol/L no descarta toxicidad por poliglutamatos intracelulares)."
                        if is_tmp
                        else f"Reducción de secreción tubular renal de metotrexato por AINE ({perp.inn_es}), aumentando toxicidad hematológica, mucocutánea y renal."
                    ),
                    red_flag_symptoms_es=["llagas en la boca", "fiebre o dolor de garganta", "moretones o sangrados espontáneos"],
                    symptoms_to_watch_es=["llagas bucales", "fiebre", "fatiga extrema"],
                    management_es=(
                        "Contactar hoy al médico/reumatólogo ANTES de combinarlos (en ITU no complicada existen alternativas sin cotrimoxazol como fosfomicina o cefalexina; ante signos de toxicidad medular/mucositis, urgencias valora rescate inmediato con Leucovorina IV)."
                        if is_tmp
                        else f"Evitar AINE sistémicos ({perp.inn_es}) junto a Metotrexato; consultar al médico/reumatólogo por analgesia alternativa (p. ej. paracetamol) y control de hemograma y función renal."
                    ),
                    monitoring_labs_es=["Hemograma completo, creatinina y hepatograma (GOT/GPT)"],
                    structured_alternatives=(
                        [
                            TherapeuticOption(
                                option_id="mtx_bactrim_fosfomycin",
                                action_type="switch_drug",
                                target_drug_es=perp.inn_es,
                                label_es="Sustituir Cotrimoxazol (Bactrim) por Fosfomicina monodosis (o Cefalexina) para ITU no complicada",
                                rationale_es="Evita el bloqueo dual de folatos y el riesgo de pancitopenia mortal con Metotrexato.",
                                public_formulary_friendly=True,
                            )
                        ]
                        if is_tmp
                        else []
                    ),
                    source="FDA Boxed/Drug Interactions Label / ACR",
                ),
            )

    # 17. Oral Contraceptive & Progestin-Only Pill/Implant + Strong/Moderate CYP3A4 Inducers (dynamic ENZYME_ROLES_BY_DRUG!)
    oc_drugs = [
        d
        for d in drugs
        if d.inn_en in ("oral contraceptive", "progestin only pill", "etonogestrel", "drospirenone")
        or _drug_atc(d).startswith(("G03AA", "G03AB", "G03AC"))
    ]
    if oc_drugs:
        oc = oc_drugs[0]
        _legacy_inducers = {
            "rifampin",
            "rifabutin",
            "carbamazepine",
            "oxcarbazepine",
            "phenytoin",
            "phenobarbital",
            "primidone",
            "topiramate",
            "efavirenz",
            "modafinil",
            "st johns wort",
        }
        inducers = [
            d
            for d in drugs
            if d.inn_en != oc.inn_en
            and (
                d.inn_en in _legacy_inducers
                or _has_enzyme_role(d.inn_en, "CYP3A4", "inducer", ("strong", "moderate"))
            )
        ]
        has_teratogen = any(d.inn_en in ("carbamazepine", "topiramate", "valproic acid", "phenytoin", "isotretinoin", "methotrexate") for d in drugs)
        for ind in inducers:
            is_herb_inducer = ind.inn_en == "st johns wort"
            mgmt_ind = (
                "Suspender la Hierba de San Juan (suplemento herbal sin receta) y usar preservativo adicional durante al menos 28 días tras dejarla; consultar con ginecología si se requiere un método no afectado."
                if is_herb_inducer
                else "NO suspender el medicamento de base de golpe. Usar preservativo de inmediato y consultar con ginecología por un método de alta eficacia no afectado (DIU de cobre o levonorgestrel / medroxiprogesterona inyectable)."
            )
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=ind.inn_es,
                    drug_b_es=oc.inn_es,
                    drug_a_en=ind.inn_en,
                    drug_b_en=oc.inn_en,
                    involved_drugs_en=[ind.inn_en, oc.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="shared",
                    mechanism_type="PK",
                    shared_pathways=["CYP3A4 (Inducción enzimática · falla anticonceptiva)"],
                    title_es=f"Pérdida de eficacia anticonceptiva por inducción ({ind.inn_es})",
                    patient_title_es=f"TU ANTICONCEPTIVO PUEDE FALLAR: {ind.inn_es} reduce fuertemente su protección",
                    patient_summary_es=(
                        f"{ind.inn_es} acelera mucho la eliminación hormonal de {oc.inn_es}, con riesgo alto de embarazo no planificado"
                        + (" (especialmente crítico porque tomas fármacos con riesgo fetal si ocurre un embarazo). Usa preservativo desde hoy y consulta por un DIU." if has_teratogen else ". Usa preservativo adicional desde hoy" + (" y suspende la Hierba de San Juan." if is_herb_inducer else " y consulta por un método que no pierda eficacia."))
                    ),
                    clinical_detail_es=f"Inducción enzimática potente por {ind.inn_es} reduce drásticamente niveles hormonales anticonceptivos (incluye estrógenos y solo progestágeno/desogestrel; OMS MEC categoría 3–4). Valorar DIU de cobre/levonorgestrel o medroxiprogesterona IM.",
                    red_flag_symptoms_es=[],
                    symptoms_to_watch_es=["sangrado intermenstrual (señal de niveles hormonales bajos)"],
                    management_es=mgmt_ind,
                    source="OMS MEC / FDA Drug Labels",
                    evidence_url="https://www.fda.gov/drugs/drug-interactions-labeling/healthcare-professionals-fdas-examples-drugs-interact-cyp-enzymes-and-transporter-systems",
                ),
            )

    # 18. CRITICAL LATAM/ES SAFETY RULE (v0.5.0): Ergotamine (Migranol/Cafergot) + Strong CYP3A4 inhibitors -> Ergotism/Vasospasm!
    ergots = [d for d in drugs if "ergot" in PD_RISK_TAGS.get(d.inn_en, set())]
    strong_3a4_inhibs = [
        d
        for d in drugs
        if d.inn_en in ("clarithromycin", "ketoconazole", "itraconazole", "voriconazole", "atazanavir", "fluconazole", "ritonavir", "cobicistat", "posaconazole")
        or _has_enzyme_role(d.inn_en, "CYP3A4", "inhibitor", ("strong",))
    ]
    for erg in ergots:
        for inh in strong_3a4_inhibs:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=inh.inn_es,
                    drug_b_es=erg.inn_es,
                    drug_a_en=inh.inn_en,
                    drug_b_en=erg.inn_en,
                    involved_drugs_en=[inh.inn_en, erg.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PK",
                    shared_pathways=["CYP3A4 (inhibición crítica — ergotismo)"],
                    title_es="CONTRAINDICADO: Riesgo de vasoespasmo grave / ergotismo (Ergotamina + inhibidor CYP3A4)",
                    patient_title_es=f"NO juntar {erg.inn_es} con {inh.inn_es}: riesgo circulatorio grave",
                    patient_summary_es=(
                        f"Combinar {erg.inn_es} (antimigrañoso) con {inh.inn_es} bloquea su eliminación y puede provocar "
                        f"un cierre peligroso de los vasos sanguíneos (dedos fríos/azulados, dolor de pecho o isquemia). Evitar completamente."
                    ),
                    clinical_detail_es=f"Contraindicación absoluta AEMPS/FDA: inhibición CYP3A4 por {inh.inn_es} dispara exposición sistémica de {erg.inn_es} causando ergotismo agudo.",
                    red_flag_symptoms_es=["dedos fríos, pálidos o azulados", "hormigueo o dolor intenso en extremidades", "dolor de pecho"],
                    symptoms_to_watch_es=["frialdad o palidez en dedos"],
                    management_es="Evitar totalmente ergotamina mientras tomes este medicamento; consultar alternativa para crisis de migraña.",
                    source="FDA Boxed Warning / Ficha Técnica AEMPS",
                    evidence_url="https://cima.aemps.es/",
                ),
            )

    # 19. CRITICAL CARDIOLOGY SAFETY RULE: Sacubitril/Valsartan (Entresto) + ACE Inhibitor -> Angioedema!
    arnis = [d for d in drugs if "arni" in PD_RISK_TAGS.get(d.inn_en, set())]
    aceis = [
        d
        for d in drugs
        if d.inn_en in ("enalapril", "ramipril", "lisinopril", "perindopril", "captopril")
        or _drug_atc(d).startswith("C09AA")
    ]
    for arni in arnis:
        for acei in aceis:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=arni.inn_es,
                    drug_b_es=acei.inn_es,
                    drug_a_en=arni.inn_en,
                    drug_b_en=acei.inn_en,
                    involved_drugs_en=[arni.inn_en, acei.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Bradicinina / Riesgo de angioedema"],
                    title_es="CONTRAINDICADO: Alto riesgo de angioedema (Sacubitrilo/Valsartán + IECA)",
                    patient_title_es=f"NO tomar {arni.inn_es} junto con {acei.inn_es}",
                    patient_summary_es=(
                        f"{arni.inn_es} y {acei.inn_es} nunca deben tomarse juntos ni con menos de 36 horas de diferencia, "
                        "por alto riesgo de hinchazón grave de labios, lengua o garganta (angioedema)."
                    ),
                    clinical_detail_es="Contraindicación absoluta (FDA/EMA): doble inhibición de degradación de bradicinina; período de lavado obligatorio ≥36 h.",
                    red_flag_symptoms_es=["hinchazón de labios, lengua, cara o garganta", "dificultad para respirar"],
                    symptoms_to_watch_es=["hinchazón facial o lingual"],
                    management_es="Confirmar hoy mismo con el médico/cardiólogo cuál de los dos es el esquema vigente (nunca ambos a la vez).",
                    source="FDA Boxed Warning / Guías ESC Insuficiencia Cardíaca",
                    evidence_url="https://cima.aemps.es/",
                ),
            )

    # 20. VITAL SAFETY RULE (v0.7.0 + v2.37.0 sGC closure): Nitrates / sGC stimulators + PDE-5 Inhibitors -> Life-threatening hypotension!
    nitrates = [
        d
        for d in drugs
        if ({"nitrate", "sgc_stimulator"} & PD_RISK_TAGS.get(d.inn_en, set()))
    ]
    pde5s = [d for d in drugs if "pde5_inhibitor" in PD_RISK_TAGS.get(d.inn_en, set())]
    for nit in nitrates:
        for pde in pde5s:
            washout_h = "48 horas" if pde.inn_en == "tadalafil" else "24 horas"
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=nit.inn_es,
                    drug_b_es=pde.inn_es,
                    drug_a_en=nit.inn_en,
                    drug_b_en=pde.inn_en,
                    involved_drugs_en=[nit.inn_en, pde.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Vía óxido nítrico / GMPc (CONTRAINDICADO — hipotensión grave)"],
                    title_es=f"CONTRAINDICADO: Caída potencialmente mortal de presión ({nit.inn_es} + {pde.inn_es})",
                    patient_title_es=f"NO TOMAR NUNCA JUNTOS: {pde.inn_es} + {nit.inn_es} puede desplomar tu presión peligrosamente",
                    patient_summary_es=(
                        f"Mezclar {pde.inn_es} con un nitrato para el corazón ({nit.inn_es}) puede causar una bajada súbita y potencialmente mortal "
                        f"de la presión arterial, desmayo o infarto. No tomes {pde.inn_es} hoy; el lavado mínimo de seguridad es de al menos {washout_h}."
                    ),
                    clinical_detail_es=(
                        f"Contraindicación absoluta (FDA Boxed Warning / EMA): sinergia vasodilatadora NO/GMPc entre {nit.inn_es} y {pde.inn_es}; "
                        f"prohibido administrar nitratos dentro de las {washout_h} posteriores a {pde.inn_es}."
                    ),
                    red_flag_symptoms_es=["mareo extremo o desmayo", "dolor de pecho", "sudoración fría o visión borrosa"],
                    symptoms_to_watch_es=["mareo intenso", "dolor de pecho"],
                    management_es=f"NO tomar {pde.inn_es} mientras uses {nit.inn_es}. Consultar con cardiología/urología opciones seguras (NO suspender tu medicación cardíaca).",
                    source="FDA Boxed Warning / Guías ESC Cardiología",
                    evidence_url="https://cima.aemps.es/",
                ),
            )

    # 21. Alpha-blockers (Tamsulosin/Doxazosin) + PDE-5 Inhibitors -> Orthostatic hypotension / syncope
    alphas = [d for d in drugs if "alpha_blocker" in PD_RISK_TAGS.get(d.inn_en, set())]
    for alp in alphas:
        for pde in pde5s:
            is_unsupervised_or_older = pde.prescription_source != "prescribed_md" or is_older
            sev_ap = "major" if is_unsupervised_or_older else "moderate"
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=alp.inn_es,
                    drug_b_es=pde.inn_es,
                    drug_a_en=alp.inn_en,
                    drug_b_en=pde.inn_en,
                    involved_drugs_en=[alp.inn_en, pde.inn_en],
                    severity=sev_ap,  # type: ignore[arg-type]
                    actionability_tier="avoid_modify" if sev_ap == "major" else "adjust_monitor",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Vasodilatación aditiva (hipotensión ortostática)"],
                    title_es=f"Riesgo de mareo intenso o desmayo al combinar {alp.inn_es} + {pde.inn_es}",
                    patient_title_es=f"{pde.inn_es} junto a {alp.inn_es} puede bajar bruscamente tu presión al levantarte",
                    patient_summary_es=(
                        f"Tanto {alp.inn_es} (próstata/presión) como {pde.inn_es} relajan los vasos sanguíneos; "
                        f"usarlos juntos (especialmente con alcohol o sin ajuste médico) puede provocar mareo fuerte o desmayo."
                    ),
                    clinical_detail_es=f"Hipotensión ortostática aditiva entre alfabloqueante ({alp.inn_es}) e inhibidor PDE-5 ({pde.inn_es}); confirmar estabilidad y dosis mínima inicial.",
                    red_flag_symptoms_es=["mareo intenso al ponerse de pie", "desmayo", "palpitaciones"],
                    symptoms_to_watch_es=["mareo al levantarse", "visión nublada"],
                    management_es=f"Confirmar con tu médico la dosis mínima segura de {pde.inn_es}, evitar alcohol y levantarte despacio.",
                    source="FDA Drug Labels / AEMPS CIMA",
                    evidence_url="https://cima.aemps.es/",
                ),
            )

    # 22. Decongestants (Phenylephrine/Pseudoephedrine in cold meds) + Antihypertensives -> Blood pressure spike!
    decongs = [d for d in drugs if "decongestant" in PD_RISK_TAGS.get(d.inn_en, set())]
    antihyps = [
        d for d in drugs
        if bool(PD_RISK_TAGS.get(d.inn_en, set()) & {"raas_blocker", "diuretic", "antihypertensive"})
    ]
    for dec in decongs:
        for ah in antihyps[:2]:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=dec.inn_es,
                    drug_b_es=ah.inn_es,
                    drug_a_en=dec.inn_en,
                    drug_b_en=ah.inn_en,
                    involved_drugs_en=[dec.inn_en, ah.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="pharmacist",
                    mechanism_type="PD",
                    shared_pathways=["Vasoconstricción adrenérgica (antagonismo antihipertensivo)"],
                    title_es=f"Descongestionante antigripal ({dec.inn_es}) puede subir tu presión y frenar a {ah.inn_es}",
                    patient_title_es=f"Ojo con tu presión: {dec.inn_es} (en antigripales) sube la presión arterial",
                    patient_summary_es=(
                        f"{dec.inn_es}, presente en muchos sobres/pastillas antigripales, estrecha los vasos sanguíneos "
                        f"y puede subir tu presión arterial contrarrestando a {ah.inn_es}."
                    ),
                    clinical_detail_es=f"Antagonismo farmacodinámico presor de simpaticomimético oral ({dec.inn_es}) frente a {ah.inn_es} en paciente hipertenso.",
                    red_flag_symptoms_es=["presión arterial alta", "dolor de cabeza pulsátil", "palpitaciones"],
                    symptoms_to_watch_es=["subida de presión arterial", "palpitaciones"],
                    management_es="Preferir Paracetamol solo (sin descongestionante) + lavado nasal con suero salino; confirmar en farmacia un antigripal apto para hipertensión.",
                    structured_alternatives=[
                        TherapeuticOption(
                            option_id=f"decong_safe_hta_{dec.inn_en}",
                            action_type="switch_drug",
                            target_drug_es=dec.inn_es,
                            label_es="Cambiar el antigripal compuesto por Paracetamol solo + suero nasal salino",
                            rationale_es="Alivia fiebre/malestar y congestión sin elevar la presión arterial.",
                            public_formulary_friendly=True,
                        )
                    ],
                    source="Guías AHA/ESC Hipertensión / Farmacología Clínica",
                ),
            )

    # 20. CRITICAL RESPIRATORY SAFETY RULE (v2.8.2): Non-selective Beta-Blockers + Inhaled Beta-2 Agonists -> Bronchospasm & Rescue Failure!
    ns_bbs = [d for d in drugs if "nonselective_beta_blocker" in PD_RISK_TAGS.get(d.inn_en, set())]
    b2_ags = [d for d in drugs if "beta2_agonist" in PD_RISK_TAGS.get(d.inn_en, set())]
    for bb in ns_bbs:
        for b2 in b2_ags:
            _merge_or_append_pd(
                interactions,
                InteractionFinding(
                    drug_a_es=bb.inn_es,
                    drug_b_es=b2.inn_es,
                    drug_a_en=bb.inn_en,
                    drug_b_en=b2.inn_en,
                    involved_drugs_en=[bb.inn_en, b2.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    mechanism_type="PD",
                    shared_pathways=["Antagonismo receptor β2 bronquial (riesgo de broncoespasmo grave)"],
                    title_es=f"CONTRAINDICADO en asma: {bb.inn_es} bloquea el efecto broncodilatador de {b2.inn_es}",
                    patient_title_es=f"RIESGO RESPIRATORIO: {bb.inn_es} puede cerrar los bronquios e impedir que {b2.inn_es} te alivie",
                    patient_summary_es=(
                        f"{bb.inn_es} es un betabloqueador no selectivo que puede desencadenar una crisis de ahogo (broncoespasmo) "
                        f"y bloquear el efecto de rescate de {b2.inn_es}. Contacta HOY a tu médico para valorar un cambio seguro; "
                        f"si tomas {bb.inn_es} hace tiempo, no lo cortes de golpe sin indicación médica."
                    ),
                    clinical_detail_es=(
                        f"Antagonismo farmacodinámico directo sobre receptores β2 adrenérgicos bronquiales ({bb.inn_es} frente a {b2.inn_es}). "
                        f"Contraindicado en asma (GINA 2025 / FDA SPL / AEMPS CIMA): precipita broncoespasmo grave refractario a SABA/LABA."
                    ),
                    red_flag_symptoms_es=[
                        "silbidos en el pecho o falta de aire súbita",
                        "el inhalador de rescate no alivia el ahogo",
                        "opresión en el pecho o dificultad para hablar frases completas",
                    ],
                    symptoms_to_watch_es=["falta de aire", "silbidos en el pecho", "necesidad repetida del inhalador de rescate"],
                    management_es=(
                        f"Contactar HOY al médico prescriptor para sustituir {bb.inn_es} (p. ej. por un fármaco de otra familia según indicación: "
                        f"amlodipino/ARA-II en HTA, candesartán/topiramato en migraña, o valorar cardioselectivo β1 como bisoprolol con cautela solo si es imprescindible). "
                        f"Si {bb.inn_es} es de uso crónico, planificar descenso/relevo guiado."
                    ),
                    alternative_discussion_es="Según la indicación del betabloqueador: valorar Amlodipino/Losartán (HTA), Candesartán/Topiramato (migraña) o Bisoprolol cardioselectivo bajo supervisión si hay cardiopatía.",
                    structured_alternatives=[
                        TherapeuticOption(
                            option_id=f"nsbb_asthma_switch_ccb_{bb.inn_en}",
                            action_type="switch_drug",
                            target_drug_es=bb.inn_es,
                            label_es=f"Sustituir {bb.inn_es} por alternativa sin bloqueo β2 (ej. Amlodipino/Candesartán, o Bisoprolol cardioselectivo si cardiopatía)",
                            rationale_es="Elimina el bloqueo bronquial β2 y restituye la respuesta segura a los inhaladores (GINA 2025).",
                            public_formulary_friendly=True,
                        )
                    ],
                    source="GINA 2025 / FDA Drug Label / AEMPS CIMA SmPC",
                ),
            )

    # 21. Class-level Myelosuppression / Agranulocytosis Stacking Safety Net (v2.31.2)
    _MYELO_TOPIC_KWS = ("agranulocit", "mielosupres", "pancitopen", "neutropen", "leucopen", "médula ósea", "medula osea")
    for a, b in combinations(drugs, 2):
        if a.source_combo_brand and a.source_combo_brand == b.source_combo_brand:
            continue
        pair_set = {a.inn_en, b.inn_en}
        if pair_set == {"sulfamethoxazole", "trimethoprim"}:
            continue
        a_trig = a.inn_en in _AGRANULOCYTOSIS_HIGH_RISK_INNS or a.inn_en in _MYELOTOXIC_ANTIINFECTIVE_INNS
        b_trig = b.inn_en in _AGRANULOCYTOSIS_HIGH_RISK_INNS or b.inn_en in _MYELOTOXIC_ANTIINFECTIVE_INNS
        if not (a_trig or b_trig):
            continue
        a_pool = a_trig or _is_myelotoxic_immuno_or_chemo(a) or (a.inn_en == "carbamazepine" and b.inn_en in ("clozapine", "deferiprone"))
        b_pool = b_trig or _is_myelotoxic_immuno_or_chemo(b) or (b.inn_en == "carbamazepine" and a.inn_en in ("clozapine", "deferiprone"))
        if not (a_pool and b_pool):
            continue
        pair_key = tuple(sorted([a.inn_en, b.inn_en]))
        if _pair_already_covers_topic(interactions, pair_key, _MYELO_TOPIC_KWS):
            continue

        has_high_agran = bool(pair_set & _AGRANULOCYTOSIS_HIGH_RISK_INNS)
        has_ganciclovir = bool(pair_set & {"ganciclovir", "valganciclovir"})
        has_tmp_smx = bool(pair_set & {"sulfamethoxazole", "trimethoprim"})
        has_linezolid = "linezolid" in pair_set
        has_metamizole = "metamizole" in pair_set
        severe_immuno_with_antiinf = bool(
            pair_set
            & {
                "mycophenolate", "azathioprine", "mercaptopurine", "thioguanine",
                "methotrexate", "cyclophosphamide", "hydroxyurea", "cladribine",
                "pyrimethamine", "flucytosine", "zidovudine",
            }
        )
        # Mild PJP prophylaxis nuance for cotrimoxazole + MMF/anti-CD20/S1P/leflunomide, or linezolid + anti-CD20/S1P
        if has_high_agran or has_ganciclovir:
            sev_m = "major"
            often_int = False
        elif has_tmp_smx and (pair_set & {"azathioprine", "mercaptopurine", "thioguanine", "methotrexate", "cyclophosphamide", "hydroxyurea", "cladribine", "pyrimethamine", "flucytosine", "zidovudine"}):
            sev_m = "major"
            often_int = False
        elif has_linezolid and severe_immuno_with_antiinf:
            sev_m = "major"
            often_int = False
        else:
            sev_m = "moderate"
            often_int = has_tmp_smx

        short_a = a.inn_es.split(" (")[0].strip()
        short_b = b.inn_es.split(" (")[0].strip()
        if has_metamizole:
            meta_drug = a if a.inn_en == "metamizole" else b
            partner = b if a.inn_en == "metamizole" else a
            short_p = partner.inn_es.split(" (")[0].strip()
            title_m = f"RIESGO HEMATOLÓGICO (AGRANULOCITOSIS / MIELOSUPRESIÓN): Metamizol + {short_p}"
            pat_title_m = f"Cuidado con las defensas: combinar Metamizol con {short_p} puede bajar bruscamente los glóbulos blancos"
            pat_sum_m = (
                f"Metamizol tiene un riesgo poco frecuente pero grave de bajar las defensas (agranulocitosis), que se suma al efecto "
                f"inmunosupresor/mielotóxico de {short_p}. Consulta con tu médico si conviene usar otra opción analgésica (como paracetamol)."
            )
            clin_m = (
                f"Riesgo aditivo de agranulocitosis idiosincrásica y mielosupresión al asociar metamizol con {short_p} "
                "(EMA PRAC 2024 · AEMPS MUH (FV) 15/2018 · SmPC §4.3–§4.5)."
            )
            mgmt_m = (
                f"Evitar metamizol cuando exista alternativa analgésica segura (p. ej. paracetamol si no hay contraindicación hepática) "
                f"y vigilar signos precoces de agranulocitosis con hemograma urgente ante fiebre o odinofagia."
            )
            alts_m = [
                TherapeuticOption(
                    option_id=f"myelo_swap_metamizole_apap_{partner.inn_en}",
                    action_type="switch_drug",
                    target_drug_es=meta_drug.inn_es,
                    label_es="Valorar Paracetamol en lugar de Metamizol (evita agranulocitosis idiosincrásica)",
                    rationale_es="Paracetamol carece de riesgo de agranulocitosis o mielosupresión aditiva sobre inmunosupresores (verificar techo diario según función hepática/peso).",
                    public_formulary_friendly=True,
                )
            ]
            owner_m: ResolutionOwner = "shared"
        elif has_tmp_smx and sev_m == "moderate":
            title_m = f"Mielosupresión aditiva posible: {short_a} + {short_b} (confirmar si es profilaxis PJP)"
            pat_title_m = f"Vigilar defensas (hemograma) al combinar {short_a} con {short_b}"
            pat_sum_m = (
                f"Si {short_a}/{short_b} fue indicado en dosis bajas como prevención de infecciones por tu especialista, suele mantenerse con análisis de sangre periódicos; "
                "si es un antibiótico puntual para infección urinaria, pregunta si existe alternativa."
            )
            clin_m = (
                f"Antagonismo de folatos / toxicidad medular aditiva potencial entre {short_a} y {short_b}. "
                "Diferenciar profilaxis PJP a dosis bajas (intencional con hemograma periódico) de tratamiento empírico evitable."
            )
            mgmt_m = "Confirmar si corresponde a profilaxis PJP prescrita por especialista (mantener con hemograma periódico); si es tratamiento empírico de ITU, valorar alternativa sin cotrimoxazol."
            alts_m = []
            owner_m = "prescriber"
        else:
            title_m = f"RIESGO DE MIELOSUPRESIÓN / AGRANULOCITOSIS ADITIVA: {short_a} + {short_b}"
            pat_title_m = f"Combinación que puede bajar demasiado las defensas: {short_a} + {short_b}"
            pat_sum_m = (
                f"Tanto {short_a} como {short_b} pueden disminuir los glóbulos blancos o las plaquetas. Requiere revisión médica antes de combinarlos "
                "y análisis de sangre estrechos si el especialista decide mantenerlos."
            )
            clin_m = (
                f"Toxicidad hematológica aditiva (neutropenia grave, agranulocitosis o pancitopenia) al combinar {short_a} y {short_b} "
                "(FDA SPL §5/§7 · EMA EPAR SmPC §4.3–§4.5)."
            )
            mgmt_m = (
                "Evitar la combinación si existe alternativa terapéutica no mielotóxica; si es clínicamente indispensable, "
                "realizar hemograma completo con recuento absoluto de neutrófilos (RAN) seriado."
            )
            alts_m = []
            owner_m = "prescriber"

        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_m,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev_m),
                resolution_owner=owner_m,
                spacing_solvable=False,
                is_often_intentional=often_int,
                mechanism_type="PD",
                shared_pathways=["Mielosupresión / agranulocitosis aditiva (médula ósea y neutrófilos)"],
                title_es=title_m,
                patient_title_es=pat_title_m,
                patient_summary_es=pat_sum_m,
                clinical_detail_es=clin_m,
                red_flag_symptoms_es=[
                    "fiebre ≥38 °C o escalofríos",
                    "dolor de garganta intenso o úlceras en la boca",
                    "infecciones inusuales o moretones/sangrados espontáneos",
                ],
                symptoms_to_watch_es=["fiebre", "dolor de garganta o llagas bucales", "fatiga marcada o moretones"],
                management_es=mgmt_m,
                structured_alternatives=alts_m,
                monitoring_labs_es=["Hemograma completo con fórmula leucocitaria (recuento absoluto de neutrófilos — RAN) y plaquetas"],
                source="EMA PRAC 2024 · AEMPS CIMA SmPC §4.3–§4.5 · FDA SPL §5/§7",
            ),
        )

    # 22. Class-level Dual Systemic Immunosuppression & Anti-CD20 / Biologic / S1P / JAKi Stacking (v2.31.2)
    # O(N) pre-filter eliminates ~900 redundant _is_targeted_immuno calls per 30-drug snapshot!
    _DUAL_IMMUNO_KWS = ("inmunosupres", "biológico", "biologico", "depleción", "deplecion", "anti-cd20", "duplicidad de inmunosupresor")
    targ_inns_present = {d.inn_en for d in drugs if _is_targeted_immuno(d)}
    immuno_drugs = [d for d in drugs if d.inn_en in targ_inns_present or d.inn_en in _CLASSICAL_IMMUNO_INNS]
    for a, b in combinations(immuno_drugs, 2):
        if a.source_combo_brand and a.source_combo_brand == b.source_combo_brand:
            continue
        a_targ = a.inn_en in targ_inns_present
        b_targ = b.inn_en in targ_inns_present
        a_class = a.inn_en in _CLASSICAL_IMMUNO_INNS
        b_class = b.inn_en in _CLASSICAL_IMMUNO_INNS
        if not ((a_targ or a_class) and (b_targ or b_class)):
            continue
        pair_set = {a.inn_en, b.inn_en}
        pair_key = tuple(sorted([a.inn_en, b.inn_en]))
        if _pair_already_covers_topic(interactions, pair_key, _DUAL_IMMUNO_KWS):
            continue

        # Tier C: Standard transplant & LN backbones — exempt from dual-immuno alarm (KDIGO/AURORA gold standard)
        if (
            (pair_set & _CLASSICAL_CNI_INNS and pair_set & {"mycophenolate", "azathioprine"})
            or (pair_set & _CLASSICAL_MTOR_INNS and pair_set & ({"mycophenolate"} | _CLASSICAL_CNI_INNS))
        ):
            continue

        sev_im: str | None = None
        often_int_im = False
        pathway_im = "Inmunosupresión sistémica dual aditiva (riesgo de infecciones graves/oportunistas)"

        # Tier A1: Targeted × Targeted (biologic+biologic, anti-CD20+anti-CD20, anti-CD20+S1P, biologic+JAKi, etc.)
        if a_targ and b_targ:
            sev_im = "major"
            pathway_im = "Doble inmunomodulación dirigida (biológico / anti-CD20 / S1P / iJAK)"
        # Tier A2 / B: Targeted × Classical
        elif (a_targ and b_class) or (b_targ and a_class):
            targ = a if a_targ else b
            clas = b if a_targ else a
            # Tier B intentional guideline combos (ACR/EULAR RA/PsA, ECCO IBD SONIC, BLISS-LN)
            is_mtx_anchor = clas.inn_en == "methotrexate" and (
                _is_tnf_inhibitor(targ)
                or targ.inn_en in (
                    "tocilizumab", "sarilumab", "secukinumab", "ixekizumab", "ustekinumab",
                    "guselkumab", "risankizumab", "abatacept", "anakinra", "rituximab",
                    "belimumab", "tofacitinib", "baricitinib", "upadacitinib", "filgotinib",
                )
            )
            is_lef_anchor = clas.inn_en == "leflunomide" and (
                _is_tnf_inhibitor(targ) or targ.inn_en in ("tocilizumab", "abatacept", "rituximab")
            )
            is_ibd_sle_thio = clas.inn_en in ("azathioprine", "mercaptopurine") and (
                _is_tnf_inhibitor(targ) or targ.inn_en in ("ustekinumab", "vedolizumab", "belimumab")
            )
            is_bliss_ln = clas.inn_en == "mycophenolate" and targ.inn_en == "belimumab"
            if is_mtx_anchor or is_lef_anchor or is_ibd_sle_thio or is_bliss_ln:
                sev_im = "moderate"
                often_int_im = True
            else:
                sev_im = "major"
                if _is_bcell_depletor(targ):
                    pathway_im = "Depleción de linfocitos B (anti-CD20/CD19) + inmunosupresor sistémico (riesgo infeccioso/LMP)"
        # Tier A3: Classical hazardous duplications & antimetabolite stacking
        else:
            if (
                pair_set == {"leflunomide", "teriflunomide"}
                or len(pair_set & {"azathioprine", "mercaptopurine", "thioguanine"}) == 2
                or ("mycophenolate" in pair_set and bool(pair_set & {"azathioprine", "mercaptopurine", "thioguanine"}))
                or pair_set == {"sirolimus", "everolimus"}
                or len(pair_set & _CLASSICAL_CNI_INNS) == 2
                or ("cyclophosphamide" in pair_set and bool(pair_set & {"mycophenolate", "azathioprine", "mercaptopurine", "methotrexate", "leflunomide", "cladribine"}))
                or ("methotrexate" in pair_set and bool(pair_set & {"azathioprine", "mercaptopurine", "mycophenolate", "leflunomide", "cladribine"}))
            ):
                sev_im = "major"
                pathway_im = "Duplicidad o apilamiento de inmunosupresores clásicos (toxicidad medular e infecciosa grave)"

        if not sev_im:
            continue

        short_a = a.inn_es.split(" (")[0].strip()
        short_b = b.inn_es.split(" (")[0].strip()
        if often_int_im:
            title_im = f"Inmunosupresión combinada habitual ({short_a} + {short_b}): vigilar infecciones y analítica"
            pat_title_im = f"Combinación habitual de especialista ({short_a} + {short_b}): vigilar infecciones y controles de sangre"
            pat_sum_m_im = (
                f"{short_a} y {short_b} suelen indicarse juntos por reumatología, digestivo o nefrología para controlar mejor la enfermedad. "
                "Nunca los suspendas por tu cuenta; acude a tus análisis periódicos y consulta ante fiebre persistente o herpes zóster."
            )
            clin_im = (
                f"Combinación inmunomoduladora contemplada en guías ACR/EULAR/ECCO/KDIGO ({short_a} + {short_b}): "
                "incremento moderado de riesgo infeccioso que requiere cribado basal (VHB/TB), vacunación inactivada y hemograma/perfil hepático periódicos."
            )
            mgmt_im = "Mantener según pauta del especialista; evitar vacunas de virus vivos atenuados y monitorizar hemograma, perfil hepático y signos precoces de infección."
        else:
            title_im = f"INMUNOSUPRESIÓN SISTÉMICA DUAL DE ALTO RIESGO: {short_a} + {short_b}"
            pat_title_im = f"Dos tratamientos fuertes sobre las defensas a la vez ({short_a} + {short_b}): confirmar con tu especialista"
            pat_sum_m_im = (
                f"Combinar {short_a} con {short_b} suma dos potentes moduladores de las defensas y eleva el riesgo de infecciones graves u oportunistas. "
                "No suspendas ninguno de golpe, pero confirma con el equipo especialista si ambos deben coexistir."
            )
            clin_im = (
                f"Coadministración no recomendada de doble inmunosupresión sistémica ({short_a} + {short_b}): "
                "riesgo elevado de infecciones graves/oportunistas, reactivación viral (VHB/VZ/LMP) y citopenias sin beneficio demostrado (FDA SPL §5/§7 · EMA EPAR §4.4–§4.5)."
            )
            mgmt_im = (
                "Conciliar urgentemente con neurología/trasplante/reumatología para confirmar si existe solapamiento inadvertido o periodo de lavado pendiente; "
                "si se mantiene por indicación excepcional, documentar vigilancia hematológica, serológica e infecciosa estrecha y evitar vacunas vivas."
            )

        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity=sev_im,  # type: ignore[arg-type]
                actionability_tier=_tier_from_severity(sev_im),
                resolution_owner="prescriber",
                spacing_solvable=False,
                is_often_intentional=often_int_im,
                mechanism_type="PD",
                shared_pathways=[pathway_im],
                title_es=title_im,
                patient_title_es=pat_title_im,
                patient_summary_es=pat_sum_m_im,
                clinical_detail_es=clin_im,
                red_flag_symptoms_es=[
                    "fiebre persistente, escalofríos o tos con falta de aire",
                    "herpes zóster (ampollas dolorosas en franja) o llagas bucales",
                    "síntomas neurológicos nuevos progresivos (debilidad, visión borrosa o confusión)",
                ],
                symptoms_to_watch_es=["fiebre", "infecciones respiratorias o urinarias repetidas", "lesiones cutáneas dolorosas"],
                management_es=mgmt_im,
                monitoring_labs_es=["Hemograma con recuento de linfocitos/neutrófilos (CBC/RAN)", "Perfil hepático y vigilancia de infecciones / reactivación viral"],
                source="FDA SPL §5/§7 · EMA EPAR SmPC §4.4–§4.5 · Guías ACR/EULAR/ECCO/KDIGO",
            ),
        )


def evaluate_exposure_alerts(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
) -> list[ExposureAlert]:
    alerts: list[ExposureAlert] = []
    if not profile.exposures:
        return alerts
    for exp in profile.exposures:
        exp_label = EXPOSURE_LABELS_ES.get(exp, exp)
        for drug in drugs:
            rule = EXPOSURE_RULES.get((exp, drug.inn_en))
            if not rule:
                continue
            sev, title, pat, clin, advice = rule
            is_spacing = exp == "dairy_supplements"
            owner: ResolutionOwner = "pharmacist" if (is_spacing or sev != "major") else "shared"
            cg_txt = (
                f"Se soluciona en casa separando los horarios: {advice}"
                if is_spacing
                else f"Importante en casa ({exp_label}): {advice}"
            )
            alerts.append(
                ExposureAlert(
                    exposure=exp,
                    exposure_label_es=exp_label,
                    drug_inn_es=drug.inn_es,
                    drug_inn_en=drug.inn_en,
                    severity=sev,  # type: ignore[arg-type]
                    resolution_owner=owner,
                    spacing_solvable=is_spacing,
                    title_es=title,
                    patient_summary_es=pat,
                    caregiver_summary_es=cg_txt,
                    clinical_detail_es=clin,
                    practical_advice_es=advice,
                )
            )
    sev_rank = {"major": 0, "moderate": 1, "minor": 2}
    alerts.sort(key=lambda a: (sev_rank.get(a.severity, 9), a.drug_inn_es))
    return alerts


# Intentional pharmacokinetic boosting pairs (WHO / DHHS / EACS / FDA / EMA):
# Ritonavir and Cobicistat deliberately inhibit CYP3A4 (and P-gp) to sustain therapeutic
# exposure of their partner HIV protease/integrase inhibitor or COVID-19 antiviral.
# They must NEVER generate an adverse Tier 1 phenoconversion or "pause regimen" alarm!
INTENTIONAL_PK_BOOSTER_PAIRS: dict[tuple[str, str], dict[str, str]] = {
    ("darunavir", "ritonavir"): {
        "code": "DRV/r",
        "indication": "VIH (esquema potenciado con inhibidor de proteasa)",
        "admin_tip": "Se toman juntos y siempre CON comida para asegurar absorción adecuada.",
        "source": "Guías OMS / DHHS / EACS VIH · Ficha técnica FDA/EMA",
    },
    ("cobicistat", "darunavir"): {
        "code": "DRV/c (Rezolsta / Prezcobix / Symtuza)",
        "indication": "VIH (esquema potenciado con inhibidor de proteasa)",
        "admin_tip": "Se toman juntos y siempre CON comida para asegurar absorción adecuada.",
        "source": "Guías OMS / DHHS / EACS VIH · Ficha técnica FDA/EMA",
    },
    ("atazanavir", "ritonavir"): {
        "code": "ATV/r",
        "indication": "VIH (esquema potenciado con inhibidor de proteasa)",
        "admin_tip": "Se toman juntos CON comida; evitar omeprazol/IBP salvo indicación especializada.",
        "source": "Guías OMS / DHHS / EACS VIH · Ficha técnica FDA/EMA",
    },
    ("atazanavir", "cobicistat"): {
        "code": "ATV/c (Evotaz)",
        "indication": "VIH (esquema potenciado con inhibidor de proteasa)",
        "admin_tip": "Se toman juntos CON comida; evitar omeprazol/IBP salvo indicación especializada.",
        "source": "Guías OMS / DHHS / EACS VIH · Ficha técnica FDA/EMA",
    },
    ("lopinavir", "ritonavir"): {
        "code": "LPV/r (Kaletra / Aluvia)",
        "indication": "VIH (esquema potenciado con inhibidor de proteasa)",
        "admin_tip": "Se administran juntos según la pauta prescrita para mantener niveles efectivos.",
        "source": "Guías OMS / DHHS VIH · Ficha técnica FDA/EMA",
    },
    ("cobicistat", "elvitegravir"): {
        "code": "EVG/c (Genvoya / Stribild)",
        "indication": "VIH (inhibidor de integrasa potenciado)",
        "admin_tip": "Se toman juntos CON comida y separados de calcio, hierro, magnesio o antiácidos.",
        "source": "Guías DHHS / EACS VIH · Ficha técnica FDA/EMA",
    },
    ("nirmatrelvir", "ritonavir"): {
        "code": "Paxlovid (Nirmatrelvir/Ritonavir)",
        "indication": "COVID-19 (antiviral potenciado de curso corto)",
        "admin_tip": "Se toman juntos cada 12 h durante 5 días completos según receta médica.",
        "source": "Ficha técnica FDA / EMA Paxlovid · Guías OMS COVID-19",
    },
}

# Intentional boosted-PI + TAF pairs (when entered separately, e.g. Descovy + DRV/r):
# Ritonavir/Cobicistat inhibits intestinal P-gp and raises TAF absorption (~2x); standard in WHO/DHHS/EACS
# guidelines — NEVER an adverse "pause HIV regimen" red alert, just a TAF tablet-strength verification (10 mg vs 25 mg).
INTENTIONAL_BOOSTER_TAF_PAIRS: set[tuple[str, str]] = {
    ("ritonavir", "tenofovir alafenamide"),
    ("cobicistat", "tenofovir alafenamide"),
}


def build_pathway_map(drugs: list[NormalizedDrug]) -> list[PathwayNode]:
    by_enzyme: dict[str, dict[str, list[str]]] = {}
    inns_by_enzyme: dict[str, dict[str, set[str]]] = {}
    for drug in drugs:
        for spec in ENZYME_ROLES_BY_DRUG.get(drug.inn_en, []):
            bucket = by_enzyme.setdefault(spec.enzyme, {"substrates": [], "inhibitors": [], "inducers": []})
            inn_bucket = inns_by_enzyme.setdefault(spec.enzyme, {"substrates": set(), "inhibitors": set(), "inducers": set()})
            label = drug.inn_es
            if spec.role == "substrate":
                suffix = " (profármaco)" if spec.is_prodrug_activation else ""
                if f"{label}{suffix}" not in bucket["substrates"]:
                    bucket["substrates"].append(f"{label}{suffix}")
                inn_bucket["substrates"].add(drug.inn_en)
            elif spec.role == "inhibitor":
                tag = f"{label} ({STRENGTH_LABELS_ES.get(spec.strength, spec.strength)})"
                if tag not in bucket["inhibitors"]:
                    bucket["inhibitors"].append(tag)
                inn_bucket["inhibitors"].add(drug.inn_en)
            elif spec.role == "inducer":
                tag = f"{label} ({STRENGTH_LABELS_ES.get(spec.strength, spec.strength)})"
                if tag not in bucket["inducers"]:
                    bucket["inducers"].append(tag)
                inn_bucket["inducers"].add(drug.inn_en)

    nodes: list[PathwayNode] = []
    for enzyme, buckets in sorted(by_enzyme.items()):
        # Require at least 2 distinct drugs between substrates and modulators (prevents Duloxetine self-conflict on CYP2D6!)
        # Exclude intentional PK booster pairs (e.g. Ritonavir/Cobicistat + Darunavir on CYP3A4 or + TAF on P-gp)
        # from being misclassified as adverse bottlenecks when no external victim drug is present.
        inn_b = inns_by_enzyme[enzyme]
        adverse_cross = False
        intentional_boost_only = False
        for s_inn in inn_b["substrates"]:
            for m_inn in inn_b["inhibitors"]:
                if s_inn == m_inn:
                    continue
                pk = tuple(sorted([s_inn, m_inn]))
                if (enzyme == "CYP3A4" and pk in INTENTIONAL_PK_BOOSTER_PAIRS) or (
                    enzyme == "P-gp" and pk in INTENTIONAL_BOOSTER_TAF_PAIRS
                ):
                    intentional_boost_only = True
                else:
                    adverse_cross = True
            for m_inn in inn_b["inducers"]:
                if s_inn != m_inn:
                    adverse_cross = True

        has_conflict = adverse_cross
        tech_summary: str | None = None
        pat_summary: str | None = None
        if has_conflict:
            mods = buckets["inhibitors"] + buckets["inducers"]
            tech_summary = (
                f"Cuello de botella en {enzyme}: {', '.join(mods)} modula la vía usada por {', '.join(buckets['substrates'])}."
            )
            if buckets["inhibitors"]:
                pat_summary = (
                    f"{', '.join(buckets['inhibitors'])} frena este carril del organismo mientras procesa {', '.join(buckets['substrates'])}."
                )
            else:
                pat_summary = (
                    f"{', '.join(buckets['inducers'])} acelera este carril y puede acortar el efecto de {', '.join(buckets['substrates'])}."
                )
        elif intentional_boost_only:
            tech_summary = (
                f"Potenciación farmacocinética intencional en {enzyme}: {', '.join(buckets['inhibitors'])} "
                f"sostiene deliberadamente los niveles de {', '.join(buckets['substrates'])} (verificar cualquier otro sustrato externo añadido)."
            )
            pat_summary = (
                f"Potenciación prevista en {enzyme}: trabajan juntos a propósito para mantener activo tu tratamiento; "
                "recuerda revisar con Pascal cualquier medicamento nuevo antes de agregarlo."
            )
        elif len(buckets["substrates"]) >= 2:
            tech_summary = f"Vía compartida por {len(buckets['substrates'])} sustratos ({', '.join(buckets['substrates'])})."
            pat_summary = f"Compartida por {', '.join(buckets['substrates'])}."

        gene_key = _gene_key_from_enzyme(enzyme)
        nodes.append(
            PathwayNode(
                enzyme=enzyme,
                substrates=buckets["substrates"],
                inhibitors=buckets["inhibitors"],
                inducers=buckets["inducers"],
                has_bottleneck=has_conflict,
                bottleneck_summary_es=tech_summary,
                patient_summary_es=pat_summary,
                pgx_variable_gene=gene_key in GENE_PHENOTYPE_FREQUENCIES,
            )
        )
    nodes.sort(key=lambda n: (not n.has_bottleneck, not n.pgx_variable_gene, n.enzyme))
    return nodes


def analyze_concomitant_interactions(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    biogeog_group: str = "Latino",
    *,
    fast_optimizer_mode: bool = False,
    spl_pair_cache: dict[tuple[str, str], dict | None] | None = None,
) -> tuple[list[InteractionFinding], list[PhenoconversionEvent], list[PathwayNode], list[ExposureAlert]]:
    interactions: list[InteractionFinding] = []
    phenoconversions: list[PhenoconversionEvent] = []
    pk_covered_pairs: set[tuple[str, str]] = set()

    from app.data.pgx_diplotype_tables import normalize_pgx_gene, normalize_pgx_phenotype

    known_map: dict[str, PhenotypeCode] = {}
    for g in profile.known_genotypes:
        # Lane 2 (exploratory_raw_unconfirmed) MUST NOT drive phenoconversion genetic floors!
        if g.evidence_status != "clinical_confirmed":
            continue
        gn = normalize_pgx_gene(g.gene)
        pn = normalize_pgx_phenotype(gn, g.phenotype) if g.phenotype else None
        if pn:
            known_map[gn] = pn  # type: ignore[assignment]

    # 1. Pairwise curated DDIs + Layer 1x2 Phenoconversion
    drug_by_en = {d.inn_en: d for d in drugs}
    any_chronic = any(d.is_chronic for d in drugs)
    drug_pairs = list(combinations(drugs, 2))
    for a, b in drug_pairs:
        pair_key = tuple(sorted([a.inn_en, b.inn_en]))

        # Suppress intra-FDC same-package pairs (e.g., Symtuza cobicistat+darunavir/TAF, Voquezna Triple Pak
        # clarithromycin+vonoprazan, Pylera bismuth+tetracycline): approved co-formulations are intentionally
        # boosted/packaged together and must NEVER crowd out true external DDIs!
        if a.source_combo_brand and a.source_combo_brand == b.source_combo_brand:
            pk_covered_pairs.add(pair_key)
            continue

        # Intentional PK booster synergy when entered as separate tablets (e.g., Darunavir 800 mg + Ritonavir 100 mg,
        # Atazanavir + Ritonavir, Lopinavir + Ritonavir, Darunavir + Cobicistat, Elvitegravir + Cobicistat, Paxlovid):
        # NEVER emit a false red Tier 1 phenoconversion alarm telling the patient to pause their HIV/antiviral regimen!
        if pair_key in INTENTIONAL_PK_BOOSTER_PAIRS:
            pk_covered_pairs.add(pair_key)
            meta = INTENTIONAL_PK_BOOSTER_PAIRS[pair_key]
            booster = a if a.inn_en in ("ritonavir", "cobicistat") else b
            partner = b if booster is a else a
            interactions.append(
                InteractionFinding(
                    drug_a_es=booster.inn_es,
                    drug_b_es=partner.inn_es,
                    drug_a_en=booster.inn_en,
                    drug_b_en=partner.inn_en,
                    involved_drugs_en=[booster.inn_en, partner.inn_en],
                    severity="minor",
                    actionability_tier="reference_only",
                    resolution_owner="shared",
                    spacing_solvable=False,
                    is_often_intentional=True,
                    mechanism_type="PK",
                    shared_pathways=["CYP3A4 (potenciación farmacocinética intencional)"],
                    title_es=f"Potenciación farmacocinética intencional ({meta['code']}): sinergia prevista en guías",
                    patient_title_es=f"{booster.inn_es} potencia a propósito a {partner.inn_es} (combinación prevista en guías)",
                    patient_summary_es=(
                        f"Esta combinación ({meta['code']}) es intencional y habitual en {meta['indication']}: "
                        f"{booster.inn_es} frena deliberadamente la enzima CYP3A4 para que {partner.inn_es} mantenga niveles "
                        f"activos todo el día. NO los suspendas ni los separes. {meta['admin_tip']} "
                        f"Lo único importante es revisar con Pascal o tu médico cualquier OTRO medicamento o suplemento que agregues, "
                        f"porque el potenciador sí puede frenar a otros fármacos."
                    ),
                    clinical_detail_es=(
                        f"Potenciación farmacocinética deliberada vía inhibición CYP3A4 ({meta['code']}): no constituye una "
                        f"interacción adversa entre ambos principios activos. Mantener coadministración ({meta['admin_tip']}) y "
                        f"cribar toda medicación concomitante externa dependiente de CYP3A4/P-gp (estatinas, corticoides inhalados o "
                        f"nasales, anticoagulantes orales directos, rifampicina o psicofármacos)."
                    ),
                    red_flag_symptoms_es=[],
                    symptoms_to_watch_es=[],
                    management_es=(
                        f"Mantener juntos según receta médica ({meta['admin_tip']}). NO pausar ni separar; "
                        "revisar siempre cualquier otro fármaco o suplemento añadido al esquema."
                    ),
                    spacing_note_es="Deben tomarse JUNTOS en el mismo horario (no separarlos): el potenciador necesita coincidir para mantener activo al antiviral.",
                    source=meta["source"],
                )
            )
            continue

        # Intentional boosted-PI + TAF combination entered separately (e.g., Descovy + Darunavir/Ritonavir):
        # Standard guideline regimen — do NOT fire red P-gp phenoconversion; guide TAF tablet-strength verification (10 mg vs 25 mg).
        if pair_key in INTENTIONAL_BOOSTER_TAF_PAIRS:
            pk_covered_pairs.add(pair_key)
            booster = a if a.inn_en in ("ritonavir", "cobicistat") else b
            taf = b if booster is a else a
            interactions.append(
                InteractionFinding(
                    drug_a_es=booster.inn_es,
                    drug_b_es=taf.inn_es,
                    drug_a_en=booster.inn_en,
                    drug_b_en=taf.inn_en,
                    involved_drugs_en=[booster.inn_en, taf.inn_en],
                    severity="moderate",
                    actionability_tier="adjust_monitor",
                    resolution_owner="prescriber",
                    spacing_solvable=False,
                    is_often_intentional=True,
                    mechanism_type="PK",
                    shared_pathways=["P-gp (ajuste de presentación TAF con potenciador VIH)"],
                    title_es=f"Combinación prevista en guías VIH ({booster.inn_es} + Tenofovir alafenamida): verificar dosis de TAF",
                    patient_title_es=f"Esquema VIH habitual ({booster.inn_es} + TAF): confirmar dosis de la caja sin suspender",
                    patient_summary_es=(
                        f"{taf.inn_es} se combina frecuentemente en guías de VIH con potenciadores como {booster.inn_es}. "
                        f"Como el potenciador aumenta la absorción de TAF, en muchos países se usa la presentación ajustada de 10 mg "
                        f"(en lugar de 25 mg). NO suspendas tu tratamiento: solo confirma con tu infectólogo o farmacia que la "
                        f"concentración entregada corresponde a tu esquema."
                    ),
                    clinical_detail_es=(
                        f"Inhibición intestinal de P-gp por {booster.inn_es} incrementa la exposición sistémica de TAF (~2×). "
                        f"Combinación prevista en guías OMS/DHHS/EACS (como en Symtuza/Genvoya o Descovy + DRV/r): confirmar "
                        f"presentación recomendada según ficha local (TAF 10 mg con potenciador en EMA/OMS; 25 mg admitido en "
                        f"ficha FDA con DRV/r o DRV/c) y mantener control renal habitual."
                    ),
                    red_flag_symptoms_es=[],
                    symptoms_to_watch_es=[],
                    management_es=(
                        "NO suspender el esquema antirretroviral; verificar que la dosis de TAF (10 mg vs. 25 mg según "
                        "presentación local y ficha técnica) esté alineada con el potenciador."
                    ),
                    spacing_note_es="No requiere separar tomas; la verificación es únicamente sobre la concentración de TAF recetada.",
                    source="Guías OMS / DHHS / EACS VIH · Ficha técnica EMA/FDA Descovy",
                )
            )
            continue

        # Persistent confirmed formulation guard (v2.32.0):
        # When Mycophenolate is confirmed as enteric-coated sodium (Myfortic® / EC-MPS), gastric-pH elevation
        # by PPIs or P-CABs does NOT reduce MPA AUC (d_ph = 0.05). Suppress red MMF+PPI/P-CAB alert and emit
        # a single informational reference_only confirmation so re-analysis closes the loop cleanly!
        if "mycophenolate" in pair_key:
            mmf_obj = a if a.inn_en == "mycophenolate" else b
            other_obj = b if mmf_obj is a else a
            if mmf_obj.confirmed_formulation == "mycophenolate_ec_mps" and _is_ppi_or_pcab_drug(other_obj):
                pk_covered_pairs.add(pair_key)
                short_acid = other_obj.inn_es.split(" (")[0].strip()
                interactions.append(
                    InteractionFinding(
                        drug_a_es=mmf_obj.inn_es,
                        drug_b_es=other_obj.inn_es,
                        drug_a_en=mmf_obj.inn_en,
                        drug_b_en=other_obj.inn_en,
                        involved_drugs_en=[mmf_obj.inn_en, other_obj.inn_en],
                        severity="minor",
                        actionability_tier="reference_only",
                        resolution_owner="shared",
                        spacing_solvable=False,
                        is_often_intentional=True,
                        mechanism_type="PK",
                        shared_pathways=["Formulación confirmada EC-MPS (inmune al pH gástrico)"],
                        title_es=f"Formulación confirmada: Micofenolato sódico entérico (Myfortic® / EC-MPS) compatible con {short_acid}",
                        patient_title_es=f"Presentación entérica confirmada (Myfortic®): compatible con {short_acid}",
                        patient_summary_es=(
                            f"Al haberse confirmado la sal entérica Myfortic® (micofenolato sódico / EC-MPS), el medicamento "
                            f"se libera en el intestino y NO pierde absorción con {short_acid}. Mantener la presentación exacta sin intercambiar por MMF sin aviso."
                        ),
                        clinical_detail_es=(
                            f"Formulación confirmada `mycophenolate_ec_mps` (d_pH ≈ 0.05): la cubierta entérica de micofenolato sódico "
                            f"(EC-MPS) evita la dependencia de disolución ácida observada con micofenolato mofetilo (MMF) frente a {short_acid}."
                        ),
                        red_flag_symptoms_es=[],
                        symptoms_to_watch_es=[],
                        management_es="Confirmar continuidad de la misma sal entérica (EC-MPS / Myfortic®) en cada dispensación; no intercambiar por MMF sin revisar el supresor ácido.",
                        source="FDA Myfortic SPL §7 · AEMPS SmPC · Guías AST Trasplante",
                    )
                )
                continue

        curated = find_curated_ddi(a.inn_en, b.inn_en)
        if curated:
            pk_covered_pairs.add(pair_key)
            eff_sev = curated.severity
            eff_tier = _tier_from_severity(eff_sev)
            eff_pat_title = curated.patient_title_es or curated.title_es
            eff_pat_summary = curated.patient_summary_es
            dose_note: str | None = None

            # Dose-gated FDA limit: Simvastatin <= 20 mg + Amlodipine, Amiodarone, or Ranolazine!
            if pair_key in {("amlodipine", "simvastatin"), ("amiodarone", "simvastatin"), ("ranolazine", "simvastatin")}:
                simv = a if a.inn_en == "simvastatin" else b
                other = b if simv is a else a
                if simv.parsed_dose_mg is not None:
                    dose_lbl = simv.raw_dose_text or f"{simv.parsed_dose_mg:g} mg"
                    if simv.parsed_dose_mg <= 20.0:
                        eff_sev = "minor"
                        eff_tier = "reference_only"
                        dose_note = (
                            f"Dosis actual de simvastatina ({dose_lbl}) dentro del límite FDA ≤20 mg/día con {other.inn_es}; "
                            f"mantener vigilancia habitual y no subir dosis sin revisión."
                        )
                        eff_pat_title = f"Dosis actual de simvastatina ({dose_lbl}) dentro del límite seguro con {other.inn_es}"
                        eff_pat_summary = (
                            f"Con {other.inn_es}, la simvastatina no debe superar 20 mg/día. Tu dosis ingresada ({dose_lbl}) "
                            f"cumple ese límite; solo vigila si alguna vez aparece dolor muscular nuevo o si cambian la dosis."
                        )
                    else:
                        dose_note = (
                            f"Atención: la dosis ingresada ({dose_lbl}) supera el límite máximo FDA de 20 mg/día junto a {other.inn_es}."
                        )

            safe_owner: ResolutionOwner = (
                curated.resolution_owner  # type: ignore[assignment]
                if curated.resolution_owner in ("prescriber", "pharmacist", "shared")
                else "pharmacist"
            )
            interactions.append(
                InteractionFinding(
                    drug_a_es=a.inn_es,
                    drug_b_es=b.inn_es,
                    drug_a_en=a.inn_en,
                    drug_b_en=b.inn_en,
                    involved_drugs_en=[a.inn_en, b.inn_en],
                    severity=eff_sev,  # type: ignore[arg-type]
                    actionability_tier=eff_tier,
                    resolution_owner=safe_owner,
                    spacing_solvable=curated.spacing_solvable,
                    is_often_intentional=curated.is_often_intentional,
                    dose_note_es=dose_note,
                    mechanism_type=curated.mechanism_type,  # type: ignore[arg-type]
                    shared_pathways=list(curated.shared_pathways),
                    title_es=curated.title_es,
                    patient_title_es=eff_pat_title,
                    patient_summary_es=eff_pat_summary,
                    clinical_detail_es=curated.clinical_detail_es,
                    red_flag_symptoms_es=list(curated.red_flag_symptoms_es),
                    symptoms_to_watch_es=list(curated.red_flag_symptoms_es),
                    management_es=curated.management_es,
                    alternative_discussion_es=curated.alternative_discussion_es,
                    structured_alternatives=[TherapeuticOption(**alt) for alt in curated.structured_alternatives],
                    monitoring_labs_es=list(curated.monitoring_labs_es),
                    source=curated.source,
                )
            )

        # 1A-bis. Class-Product DDI Closure Matrix (v2.37.0 · Ola 1):
        # Fills every intra-class symmetry hole NOT already covered by a curated pair of equal-or-higher severity.
        cls_hit = find_class_product_ddi(a.inn_en, b.inn_en)
        if cls_hit is not None:
            cls_rule, inn_cls_a, inn_cls_b = cls_hit
            _m_flags_cls = set(profile.metabolic_flags or [])
            _active_hyperk_only_cls = (
                "hyperkalemia" in _m_flags_cls
                and "baseline_qtc_prolonged" not in _m_flags_cls
                and "hypomagnesemia" not in _m_flags_cls
                and "hypokalemia" not in _m_flags_cls
            )
            _cur_sev_rank = {"major": 3, "moderate": 2, "minor": 1}.get(curated.severity, 0) if curated else 0
            _cls_sev_rank = {"major": 3, "moderate": 2, "minor": 1}[cls_rule.severity]
            if not (cls_rule.skip_if_active_hyperkalemia_only and _active_hyperk_only_cls) and _cls_sev_rank > _cur_sev_rank:
                da_obj = a if a.inn_en == inn_cls_a else b
                db_obj = b if a.inn_en == inn_cls_a else a
                da_short = da_obj.inn_es.split(" (")[0].strip()
                db_short = db_obj.inn_es.split(" (")[0].strip()
                if cls_rule.mechanism_type in ("PK", "PK+PD"):
                    pk_covered_pairs.add(pair_key)
                _merge_or_append_pd(
                    interactions,
                    InteractionFinding(
                        drug_a_es=da_obj.inn_es,
                        drug_b_es=db_obj.inn_es,
                        drug_a_en=da_obj.inn_en,
                        drug_b_en=db_obj.inn_en,
                        involved_drugs_en=[da_obj.inn_en, db_obj.inn_en],
                        severity=cls_rule.severity,
                        actionability_tier=_tier_from_severity(cls_rule.severity),
                        resolution_owner=cls_rule.resolution_owner,
                        spacing_solvable=cls_rule.spacing_solvable,
                        is_often_intentional=cls_rule.is_often_intentional,
                        interaction_context=_compute_interaction_context([da_obj, db_obj], any_chronic),
                        mechanism_type=cls_rule.mechanism_type,
                        shared_pathways=list(cls_rule.shared_pathways),
                        title_es=cls_rule.title_template_es.format(drug_a=da_short, drug_b=db_short),
                        patient_title_es=cls_rule.patient_title_template_es.format(drug_a=da_short, drug_b=db_short),
                        patient_summary_es=cls_rule.patient_summary_template_es.format(drug_a=da_short, drug_b=db_short),
                        clinical_detail_es=cls_rule.clinical_detail_template_es.format(drug_a=da_short, drug_b=db_short),
                        red_flag_symptoms_es=list(cls_rule.red_flag_symptoms_es),
                        symptoms_to_watch_es=list(cls_rule.red_flag_symptoms_es),
                        management_es=cls_rule.management_template_es.format(drug_a=da_short, drug_b=db_short),
                        monitoring_labs_es=list(cls_rule.monitoring_labs_es),
                        source=cls_rule.source,
                    ),
                )

        # Phenoconversion check in BOTH directions (a -> b and b -> a)
        specs_a = ENZYME_ROLES_BY_DRUG.get(a.inn_en, [])
        specs_b = ENZYME_ROLES_BY_DRUG.get(b.inn_en, [])
        pair_phenos: list[PhenoconversionEvent] = []
        for sa in specs_a:
            for sb in specs_b:
                ev1 = _evaluate_phenoconversion_pair(a, b, sa, sb, known_map, biogeog_group)
                if ev1:
                    pair_phenos.append(ev1)
                ev2 = _evaluate_phenoconversion_pair(b, a, sb, sa, known_map, biogeog_group)
                if ev2:
                    pair_phenos.append(ev2)

        seen_p: set[tuple[str, str, str]] = set()
        for ev in pair_phenos:
            k = (ev.perpetrator_en, ev.victim_en, ev.enzyme)
            if k not in seen_p:
                seen_p.add(k)
                phenoconversions.append(ev)

        if pair_phenos and pair_key not in pk_covered_pairs:
            top_ev = sorted(pair_phenos, key=lambda e: 0 if e.severity == "major" else 1)[0]
            pk_covered_pairs.add(pair_key)
            sym = (
                ["falta de efecto esperado del tratamiento"]
                if top_ev.clinical_effect == "efficacy_loss"
                else ["aparición o intensificación de efectos adversos habituales"]
            )
            pat_t = (
                f"{top_ev.perpetrator_es} puede disminuir el efecto de {top_ev.victim_es}"
                if top_ev.clinical_effect == "efficacy_loss"
                else f"{top_ev.perpetrator_es} puede hacer que {top_ev.victim_es} se acumule de más"
            )
            interactions.append(
                InteractionFinding(
                    drug_a_es=top_ev.perpetrator_es,
                    drug_b_es=top_ev.victim_es,
                    drug_a_en=top_ev.perpetrator_en,
                    drug_b_en=top_ev.victim_en,
                    involved_drugs_en=[top_ev.perpetrator_en, top_ev.victim_en],
                    severity=top_ev.severity,
                    actionability_tier=_tier_from_severity(top_ev.severity),
                    resolution_owner="prescriber",
                    mechanism_type="PK",
                    shared_pathways=[top_ev.enzyme],
                    title_es=f"Interacción metabólica por fenoconversión en {top_ev.enzyme}",
                    patient_title_es=pat_t,
                    patient_summary_es=top_ev.patient_summary_es,
                    clinical_detail_es=top_ev.clinical_detail_es,
                    red_flag_symptoms_es=sym,
                    symptoms_to_watch_es=sym,
                    management_es="Consultar con el médico o farmacéutico si conviene vigilar síntomas, ajustar dosis o considerar una alternativa sin interacción en esta vía.",
                    source=top_ev.source,
                )
            )

    # 1B. Class-level Gastric-pH PK Safety Net (v2.30.2) & Renal Tubular Secretion Safety Net (v2.32.0):
    aman_drug = drug_by_en.get("amantadine")
    if aman_drug is not None:
        for thz in drugs:
            if thz.inn_en not in ("hydrochlorothiazide", "chlorthalidone", "indapamide", "metolazone"):
                continue
            pair_key = tuple(sorted(["amantadine", thz.inn_en]))
            if pair_key in pk_covered_pairs:
                continue
            pk_covered_pairs.add(pair_key)
            short_thz = thz.inn_es.split(" (")[0].strip()
            interactions.append(
                InteractionFinding(
                    drug_a_es=aman_drug.inn_es,
                    drug_b_es=thz.inn_es,
                    drug_a_en=aman_drug.inn_en,
                    drug_b_en=thz.inn_en,
                    involved_drugs_en=[aman_drug.inn_en, thz.inn_en],
                    severity="moderate",
                    actionability_tier="adjust_monitor",
                    resolution_owner="prescriber",
                    spacing_solvable=False,
                    interaction_context=_compute_interaction_context([aman_drug, thz], any_chronic),
                    mechanism_type="PK",
                    shared_pathways=["Secreción tubular renal (reducción del aclaramiento de Amantadina)"],
                    title_es=f"Amantadina + {short_thz}: reducción de eliminación renal de amantadina (toxicidad SNC)",
                    patient_title_es=f"{short_thz} puede hacer que Amantadina se acumule más en tu cuerpo",
                    patient_summary_es=(
                        f"Los diuréticos tiazídicos y afines como {short_thz} reducen la salida renal de amantadina, "
                        "elevando el riesgo de mareo, confusión, alucinaciones o sacudidas musculares."
                    ),
                    clinical_detail_es=(
                        f"Efecto de clase tiazida/tiazida-like ({short_thz}): disminuye la secreción tubular renal de amantadina "
                        "(f_e ≈ 90%), elevando niveles plasmáticos y riesgo de toxicidad neuropsiquiátrica especialmente en ERC."
                    ),
                    red_flag_symptoms_es=["confusión aguda o alucinaciones", "sacudidas musculares (mioclonías)", "mareo intenso"],
                    symptoms_to_watch_es=["confusión", "alucinaciones", "mioclonías"],
                    management_es="Ajustar estrictamente la dosis de amantadina según TFGe o valorar diurético/alternativa neurológica sin competencia tubular.",
                    source="FDA Amantadine SPL §7 · AEMPS SmPC (Efecto de clase tiazidas)",
                )
            )

    mmf_drug = drug_by_en.get("mycophenolate")
    if mmf_drug is not None and mmf_drug.confirmed_formulation != "mycophenolate_ec_mps":
        for acid_blocker in drugs:
            if acid_blocker.inn_en == "mycophenolate" or not _is_ppi_or_pcab_drug(acid_blocker):
                continue
            pair_key = tuple(sorted(["mycophenolate", acid_blocker.inn_en]))
            if pair_key in pk_covered_pairs:
                continue
            pk_covered_pairs.add(pair_key)
            is_pcab = acid_blocker.inn_en in _PCAB_CLASS_INNS
            class_lbl = "P-CAB (bloqueador ácido competitivo de potasio)" if is_pcab else "IBP"
            short_acid = acid_blocker.inn_es.split(" (")[0].strip()
            short_mmf = mmf_drug.inn_es.split(" (")[0].strip()
            interactions.append(
                InteractionFinding(
                    drug_a_es=mmf_drug.inn_es,
                    drug_b_es=acid_blocker.inn_es,
                    drug_a_en=mmf_drug.inn_en,
                    drug_b_en=acid_blocker.inn_en,
                    involved_drugs_en=[mmf_drug.inn_en, acid_blocker.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    spacing_solvable=False,
                    interaction_context=_compute_interaction_context([mmf_drug, acid_blocker], any_chronic),
                    mechanism_type="PK",
                    shared_pathways=["pH gástrico elevado (reducción de absorción de Micofenolato mofetilo)"],
                    title_es=(
                        f"{short_acid} ({'P-CAB' if is_pcab else 'IBP'}) reduce 30–50 % la absorción de Micofenolato mofetilo (riesgo de rechazo / brote)"
                    ),
                    patient_title_es=f"{short_acid} puede restar efecto protector a tu {short_mmf} (consultar con tu equipo tratante)",
                    patient_summary_es=(
                        f"Al bloquear con fuerza el ácido del estómago ({class_lbl}), {short_acid} dificulta que el micofenolato mofetilo (CellCept®) "
                        f"se disuelva y absorba bien, lo que puede bajar sus niveles protectores. Separar los horarios NO evita el problema "
                        f"(salvo que uses la presentación entérica Myfortic®). No suspendas tu inmunosupresor por cuenta propia."
                    ),
                    caregiver_summary_es=_caregiver_note_for_interaction(
                        short_mmf,
                        short_acid,
                        False,
                        "Confirmar con el médico o equipo de trasplante/reumatología si usa MMF (CellCept®) o sal entérica (Myfortic®) y valorar alternativa gástrica.",
                    ),
                    clinical_detail_es=(
                        f"Efecto de clase de supresión ácida sostenida (ATC A02BC · {class_lbl}): "
                        + (
                            "los P-CAB elevan el pH intragástrico >4 de forma rápida y sostenida durante 24 h (incluso mayor que los IBP clásicos), "
                            if is_pcab
                            else "los IBP elevan de forma sostenida el pH intragástrico, "
                        )
                        + "impidiendo la disolución dependiente de ácido de micofenolato mofetilo (MMF, ↓AUC MPA 30–50 %). "
                        "NO afecta al micofenolato sódico con cubierta entérica (EC-MPS / Myfortic®). Separar horarios no corrige la interacción."
                    ),
                    red_flag_symptoms_es=["fiebre o malestar inesperado", "dolor en zona del injerto o disminución de orina", "reactivación de síntomas autoinmunes"],
                    symptoms_to_watch_es=["disminución de orina", "fiebre", "brote de la enfermedad de base"],
                    management_es=(
                        f"NO suspender {short_mmf}. Confirmar si la presentación actual es MMF (CellCept®) o micofenolato sódico entérico (Myfortic® / EC-MPS). "
                        f"Si usa MMF, valorar cambiar a Myfortic®, sustituir {short_acid} por Famotidina (ajustada a función renal) o desescalar supresor ácido según guía AGA/ACG."
                    ),
                    alternative_discussion_es=(
                        f"Opciones basadas en evidencia: (1) confirmar/cambiar a Micofenolato sódico entérico (Myfortic® / EC-MPS), inmune al pH gástrico; "
                        f"(2) sustituir {short_acid} por Famotidina ajustada a TFGe (sin choque CYP2C19 con Clopidogrel); "
                        f"(3) reevaluar indicación estricta de supresión ácida (Guía AGA/ACG Deprescripción)."
                    ),
                    structured_alternatives=[
                        TherapeuticOption(
                            option_id=f"mmf_{acid_blocker.inn_en}_myfortic",
                            action_type="dose_adjust",
                            target_drug_es=short_mmf,
                            label_es="Confirmar o valorar Micofenolato sódico entérico (Myfortic® / EC-MPS) — inmune al pH gástrico",
                            rationale_es="La cubierta entérica EC-MPS se disuelve en intestino delgado y no se ve afectada por IBP ni P-CAB.",
                            public_formulary_friendly=True,
                        ),
                        TherapeuticOption(
                            option_id=f"mmf_{acid_blocker.inn_en}_famotidine",
                            action_type="switch_drug",
                            target_drug_es=short_acid,
                            label_es=f"Sustituir {short_acid} por Famotidina (ajustada a función renal) si la indicación gástrica lo permite",
                            rationale_es="Menor impacto sobre la disolución de MMF que los IBP y P-CAB, y sin inhibición CYP2C19.",
                            public_formulary_friendly=True,
                        ),
                    ],
                    monitoring_labs_es=["Creatinina / función del injerto y vigilancia clínica de actividad inmunológica"],
                    source="FDA CellCept & Myfortic SPL §7 · EMA EPAR · Guías AST Trasplante · Farmacología P-CAB/IBP",
                )
            )

    for acid_dep in drugs:
        if acid_dep.inn_en not in _ACID_DEPENDENT_CRITICAL_INNS:
            continue
        for acid_blocker in drugs:
            if acid_blocker.inn_en == acid_dep.inn_en:
                continue
            if not (_is_ppi_or_pcab_drug(acid_blocker) or acid_blocker.inn_en == "famotidine"):
                continue
            pair_key = tuple(sorted([acid_dep.inn_en, acid_blocker.inn_en]))
            if pair_key in pk_covered_pairs:
                continue
            pk_covered_pairs.add(pair_key)
            short_dep = acid_dep.inn_es.split(" (")[0].strip()
            short_blk = acid_blocker.inn_es.split(" (")[0].strip()
            interactions.append(
                InteractionFinding(
                    drug_a_es=acid_dep.inn_es,
                    drug_b_es=acid_blocker.inn_es,
                    drug_a_en=acid_dep.inn_en,
                    drug_b_en=acid_blocker.inn_en,
                    involved_drugs_en=[acid_dep.inn_en, acid_blocker.inn_en],
                    severity="major",
                    actionability_tier="avoid_modify",
                    resolution_owner="prescriber",
                    spacing_solvable=False,
                    interaction_context=_compute_interaction_context([acid_dep, acid_blocker], any_chronic),
                    mechanism_type="PK",
                    shared_pathways=["pH gástrico elevado (pérdida de absorción dependiente de ácido)"],
                    title_es=f"EVITAR: {short_blk} reduce drásticamente la absorción de {short_dep} (pH gástrico)",
                    patient_title_es=f"NO combinar así: {short_blk} puede impedir que {short_dep} se absorba bien",
                    patient_summary_es=(
                        f"{short_dep} necesita acidez normal en el estómago para pasar a la sangre. "
                        f"{short_blk} mantiene el ácido bloqueado muchas horas y puede causar pérdida de eficacia del tratamiento."
                    ),
                    caregiver_summary_es=_caregiver_note_for_interaction(
                        short_dep,
                        short_blk,
                        False,
                        f"Consultar con el especialista antes de tomar {short_blk} junto a {short_dep}.",
                    ),
                    clinical_detail_es=(
                        f"Interacción farmacocinética de clase por pH intragástrico elevado ({short_blk} + {short_dep}): "
                        "la supresión ácida sostenida reduce de forma marcada la biodisponibilidad oral (↓AUC 40–75 %) con riesgo de fracaso terapéutico."
                    ),
                    red_flag_symptoms_es=["pérdida de control de la enfermedad tratada", "consultar con especialista antes de combinar"],
                    symptoms_to_watch_es=["falta de respuesta clínica"],
                    management_es=(
                        f"Evitar coadministración de {short_blk} con {short_dep}; si requiere alivio puntual de acidez, "
                        f"valorar antiácido local (Almagato / Al-Mg) separado ≥2 horas según ficha técnica."
                    ),
                    source="FDA SPL §7 · EMA EPAR · AEMPS CIMA",
                )
            )

    # 1C. Class-level Oral Polyvalent Cation / Antacid Chelation Safety Net (v2.31.2)
    # Covers ALL oral Al/Mg/Ca/Fe/Zn/Bi/La/Sevelamer chelators against chelation-sensitive oral victims!
    oral_chelators = [d for d in drugs if d.inn_en in _ORAL_POLYVALENT_CATION_INNS]
    if oral_chelators:
        for chel in oral_chelators:
            for vic in drugs:
                if vic.inn_en == chel.inn_en or vic.inn_en in _ORAL_POLYVALENT_CATION_INNS:
                    continue
                if chel.source_combo_brand and chel.source_combo_brand == vic.source_combo_brand:
                    continue
                pair_key = tuple(sorted([chel.inn_en, vic.inn_en]))
                if pair_key in pk_covered_pairs:
                    continue

                sev_c: str | None = None
                spacing_ok = True
                owner_c: ResolutionOwner = "pharmacist"
                window_es = "separar ≥2 horas"
                detail_c = ""
                title_c = ""
                pat_title_c = ""
                pat_sum_c = ""
                mgmt_c = ""
                labs_c: list[str] = []
                short_ch = chel.inn_es.split(" (")[0].strip()
                short_v = vic.inn_es.split(" (")[0].strip()

                if vic.inn_en == "raltegravir":
                    if chel.inn_en in _ORAL_AL_MG_ANTACID_INNS:
                        sev_c = "major"
                        spacing_ok = False
                        owner_c = "prescriber"
                        title_c = f"CONTRAINDICADO / NO RECOMENDADO: {short_ch} reduce Raltegravir incluso separando tomas"
                        pat_title_c = f"Evitar {short_ch} junto a Raltegravir (bloquea el antiviral incluso en horarios distintos)"
                        pat_sum_c = f"Los antiácidos o sales con aluminio/magnesio ({short_ch}) reducen drásticamente Raltegravir aunque se separen las horas, con riesgo de rebote viral."
                        detail_c = "Quelación de integrasa con Al3+/Mg2+: ↓Cmin de raltegravir 41–75 % incluso espaciado (FDA Isentress §7 · EMA EPAR §4.5)."
                        mgmt_c = f"Evitar {short_ch} (Al/Mg) en pacientes con Raltegravir; consultar al equipo de infectología por alternativa."
                        labs_c = ["Carga viral VIH"]
                    elif chel.inn_en == "calcium carbonate":
                        sev_c = "moderate"
                        spacing_ok = True
                        owner_c = "prescriber"
                        window_es = "confirmar pauta BID y separar tomas"
                        title_c = f"Quelación parcial con Calcio: verificar pauta de Raltegravir con {short_ch}"
                        pat_title_c = f"Confirmar horarios y pauta de Raltegravir junto a {short_ch}"
                        pat_sum_c = f"{short_ch} puede bajar la absorción de Raltegravir (especialmente en pauta una vez al día)."
                        detail_c = "Carbonato cálcico no se recomienda con raltegravir 1.200 mg QD; en 400 mg BID separar y confirmar con infectología (FDA SPL §7)."
                        mgmt_c = "Confirmar esquema con infectología y separar la toma de calcio."
                elif vic.inn_en in _INSTI_SPACING_INNS:
                    sev_c = "major"
                    window_es = "separar ≥2 h ANTES o ≥6 h DESPUÉS"
                    title_c = f"QUELACIÓN ANTIRRETROVIRAL: {short_ch} bloquea absorción de {short_v} (separar ≥2 h antes / ≥6 h después)"
                    pat_title_c = f"Separar {short_v} de {short_ch} para que el tratamiento VIH no pierda fuerza"
                    pat_sum_c = f"{short_ch} se une a {short_v} en el intestino e impide su absorción, arriesgando rebote viral. Toma {short_v} al menos 2 h antes o 6 h después de {short_ch}."
                    detail_c = f"Quelación directa por cationes polivalentes ({short_ch}) sobre inhibidor de integrasa ({short_v}): caída marcada de AUC/Cmin (FDA SPL §7 · DHHS/EACS)."
                    mgmt_c = f"Administrar {short_v} al menos 2 horas ANTES o 6 horas DESPUÉS de {short_ch}."
                    labs_c = ["Carga viral VIH"]
                elif vic.inn_en in _ORAL_FQ_INNS:
                    sev_c = "major"
                    window_es = "separar ≥2 h ANTES o ≥4–6 h DESPUÉS"
                    title_c = f"ABSORCIÓN BLOQUEADA (QUELACIÓN): {short_ch} reduce drásticamente {short_v}"
                    pat_title_c = f"Separar el antibiótico {short_v} de {short_ch} para que haga efecto"
                    pat_sum_c = f"{short_ch} atrapa a {short_v} en el estómago e impide que pase a la sangre (↓50–90 %), lo que puede hacer fallar la infección."
                    detail_c = f"Complejos insolubles entre cationes polivalentes ({short_ch}) y fluoroquinolona oral ({short_v}): ↓AUC 50–90 % (FDA SPL §7 · AEMPS CIMA §4.5)."
                    mgmt_c = f"Tomar {short_v} al menos 2 horas ANTES o 4–6 horas DESPUÉS de {short_ch}."
                elif vic.inn_en in _ORAL_TETRACYCLINE_INNS:
                    sev_c = "moderate"
                    window_es = "separar ≥2–3 horas"
                    title_c = f"Quelación gastrointestinal: {short_ch} reduce absorción de {short_v} (separar ≥2–3 h)"
                    pat_title_c = f"Separar {short_v} al menos 2–3 horas de {short_ch}"
                    pat_sum_c = f"{short_ch} se une a {short_v} en el estómago y resta eficacia al antibiótico; basta con tomarlos separados por 2 a 3 horas."
                    detail_c = f"Quelación gastrointestinal por cationes polivalentes ({short_ch}) sobre tetraciclina ({short_v}): ↓absorción 40–85 % (FDA SPL §7 · AEMPS CIMA §4.5)."
                    mgmt_c = f"Espaciar {short_v} y {short_ch} al menos 2–3 horas en el pastillero."
                elif vic.inn_en in _ORAL_BISPHOSPHONATE_INNS:
                    sev_c = "major"
                    window_es = "tomar en ayunas solo con agua y separar ≥2 horas"
                    title_c = f"ABSORCIÓN ANULADA: {short_ch} impide absorber {short_v} (separar ≥2 h)"
                    pat_title_c = f"Tomar {short_v} solo con agua en ayunas y separar ≥2 h de {short_ch}"
                    pat_sum_c = f"{short_v} ya se absorbe muy poco de por sí (<1 %); si se junta con {short_ch}, prácticamente no llega al hueso."
                    detail_c = f"Quelación luminal por cationes polivalentes ({short_ch}) anula la absorción oral de {short_v} (FDA SPL §2/§7 · AEMPS CIMA §4.5)."
                    mgmt_c = f"Administrar {short_v} al despertar solo con agua simple y esperar al menos 30–60 min para desayunar y ≥2 horas antes de tomar {short_ch}."
                elif vic.inn_en in _THYROID_HORMONE_INNS:
                    sev_c = "major" if chel.inn_en in ("sevelamer", "lanthanum carbonate", "sucroferric oxyhydroxide") else "moderate"
                    window_es = "separar ≥4 horas"
                    title_c = f"Menor absorción tiroidea: {short_ch} reduce absorción de {short_v} (separar ≥4 h)"
                    pat_title_c = f"Separar {short_v} al menos 4 horas de {short_ch}"
                    pat_sum_c = f"{short_ch} retiene {short_v} en el intestino y puede descontrolar la tiroides (TSH). Toma {short_v} al despertar y deja {short_ch} para 4 horas después."
                    detail_c = f"Adsorción/quelación intestinal de {short_v} por {short_ch} (↓absorción tiroidea → elevación de TSH; FDA SPL §7 · ATA Guidelines)."
                    mgmt_c = f"Separar {short_v} y {short_ch} al menos 4 horas y controlar TSH a las 6–8 semanas si se inicia uso crónico."
                    labs_c = ["TSH y T4 libre (6–8 semanas si uso crónico)"]
                elif vic.inn_en == "mycophenolate":
                    sev_c = "moderate"
                    window_es = "separar ≥2 horas"
                    title_c = f"Quelación gastrointestinal: {short_ch} reduce absorción de Micofenolato (separar ≥2 h)"
                    pat_title_c = f"Separar {short_ch} al menos 2 horas de Micofenolato"
                    pat_sum_c = (
                        f"Los antiácidos o sales minerales ({short_ch}) reducen la absorción de Micofenolato si se toman juntos. "
                        f"Separar las tomas al menos 2 horas en el pastillero protege el efecto de tu inmunosupresor."
                    )
                    detail_c = (
                        f"Quelación/adsorción digestiva de Micofenolato mofetilo (MMF) por {short_ch} (↓Cmax ~33 %, ↓AUC ~17–37 %; "
                        "FDA CellCept §7 · EMA EPAR §4.5): mitigable mediante separación horaria ≥2 horas."
                    )
                    mgmt_c = f"Separar {short_ch} al menos 2 horas antes o después de Micofenolato (anotar explícitamente en pastillero)."
                elif vic.inn_en == "eltrombopag":
                    sev_c = "major"
                    window_es = "separar ≥2 h ANTES o ≥4 h DESPUÉS"
                    title_c = f"QUELACIÓN GRAVE: {short_ch} reduce ~70 % la absorción de Eltrombopag"
                    pat_title_c = f"Separar Eltrombopag de {short_ch} para evitar caída de plaquetas"
                    pat_sum_c = f"{short_ch} bloquea casi por completo la absorción de Eltrombopag (↓70 %), con riesgo de bajada brusca de plaquetas."
                    detail_c = f"Quelación intensa de eltrombopag por cationes polivalentes ({short_ch}): ↓AUC ~70 % (FDA Promacta §2/§7)."
                    mgmt_c = f"Tomar Eltrombopag al menos 2 horas ANTES o 4 horas DESPUÉS de {short_ch} y lácteos."
                    labs_c = ["Recuento de plaquetas"]
                elif vic.inn_en == "baloxavir marboxil":
                    sev_c = "major"
                    window_es = "omitir el día de la toma o separar ≥4 h"
                    title_c = f"ABSORCIÓN BLOQUEADA: {short_ch} reduce eficacia de Baloxavir marboxil"
                    pat_title_c = f"NO tomar {short_ch} junto a Baloxavir (antiviral de gripe)"
                    pat_sum_c = f"{short_ch} reduce 35–48 % la absorción de la dosis única de Baloxavir; evita minerales y antiácidos alrededor de la toma."
                    detail_c = f"Quelación por cationes polivalentes ({short_ch}) reduce Cmax/AUC de baloxavir 35–48 % (FDA Xofluza §7)."
                    mgmt_c = f"Evitar coadministración de {short_ch} con Baloxavir marboxil (omitir ese día o separar ≥4 horas)."
                elif vic.inn_en in _WILSON_CHELATOR_INNS:
                    sev_c = "major"
                    owner_c = "prescriber" if chel.inn_en in ("zinc", "zinc acetate") else "pharmacist"
                    window_es = "separar ≥2–3 horas"
                    title_c = f"Quelación recíproca: {short_ch} inactiva a {short_v} (separar ≥2–3 h)"
                    pat_title_c = f"Separar {short_v} al menos 2–3 horas de {short_ch}"
                    pat_sum_c = f"{short_ch} y {short_v} se neutralizan entre sí en el intestino si se toman juntos."
                    detail_c = f"Quelación directa entre {short_v} y cationes ({short_ch}), perdiendo efecto quelante de cobre (FDA SPL §7)."
                    mgmt_c = f"Separar {short_v} y {short_ch} al menos 2–3 horas y confirmar pauta con hepatología/neurología."
                elif vic.inn_en in _DOPA_IRON_VICTIM_INNS and chel.inn_en in _ORAL_IRON_INNS:
                    sev_c = "moderate"
                    window_es = "separar ≥2 horas"
                    title_c = f"Quelación por hierro oral: {short_ch} reduce absorción de {short_v} (separar ≥2 h)"
                    pat_title_c = f"Separar {short_v} al menos 2 horas de {short_ch}"
                    pat_sum_c = f"El hierro oral ({short_ch}) reduce 30–50 % la absorción de {short_v}, pudiendo empeorar los síntomas entre dosis."
                    detail_c = f"Quelación catecólica directa por sales de hierro ({short_ch}) reduce AUC de {short_v} 30–51 % (FDA Sinemet §7)."
                    mgmt_c = f"Tomar {short_ch} separado al menos 2 horas de {short_v}."
                elif vic.inn_en == "deferasirox" and chel.inn_en in ("almagate", "sucralfate"):
                    sev_c = "major"
                    spacing_ok = False
                    owner_c = "prescriber"
                    title_c = f"NO RECOMENDADO: {short_ch} (aluminio) con Deferasirox"
                    pat_title_c = f"Evitar antiácidos con aluminio ({short_ch}) mientras tomas Deferasirox"
                    pat_sum_c = f"Deferasirox tiene afinidad por el aluminio contenido en {short_ch}; evita combinarlos y consulta por otra opción gástrica."
                    detail_c = "FDA Exjade/Jadenu §7 / EMA EPAR §4.5: no coadministrar deferasirox con antiácidos que contengan aluminio."
                    mgmt_c = "Evitar antiácidos con aluminio durante el tratamiento con deferasirox."
                elif vic.inn_en in ("gabapentin", "sotalol") and chel.inn_en in ("almagate", "sucralfate"):
                    sev_c = "moderate"
                    window_es = "separar ≥2 horas"
                    title_c = f"Menor absorción con antiácido Al/Mg: separar {short_v} ≥2 h de {short_ch}"
                    pat_title_c = f"Separar {short_v} al menos 2 horas de {short_ch}"
                    pat_sum_c = f"{short_ch} reduce ~20–25 % la absorción de {short_v} si se toman al mismo tiempo; basta con separarlos 2 horas."
                    detail_c = f"Antiácidos Al/Mg ({short_ch}) reducen la biodisponibilidad oral de {short_v} ~20–25 % (FDA SPL §7)."
                    mgmt_c = f"Administrar {short_v} al menos 2 horas después de {short_ch}."
                elif vic.inn_en == "deferiprone":
                    sev_c = "moderate"
                    window_es = "separar ≥4 horas"
                    title_c = f"Quelación de cationes: separar Deferiprona ≥4 h de {short_ch}"
                    pat_title_c = f"Separar Deferiprona al menos 4 horas de {short_ch}"
                    pat_sum_c = f"{short_ch} puede unirse a Deferiprona en el estómago y reducir su efecto."
                    detail_c = f"FDA Ferriprox §7: separar deferiprona al menos 4 horas de suplementos o antiácidos con cationes polivalentes ({short_ch})."
                    mgmt_c = f"Separar Deferiprona y {short_ch} al menos 4 horas."

                if not sev_c:
                    continue

                pk_covered_pairs.add(pair_key)
                interactions.append(
                    InteractionFinding(
                        drug_a_es=vic.inn_es,
                        drug_b_es=chel.inn_es,
                        drug_a_en=vic.inn_en,
                        drug_b_en=chel.inn_en,
                        involved_drugs_en=[vic.inn_en, chel.inn_en],
                        severity=sev_c,  # type: ignore[arg-type]
                        actionability_tier=_tier_from_severity(sev_c),
                        resolution_owner=owner_c,
                        spacing_solvable=spacing_ok,
                        mechanism_type="PK",
                        shared_pathways=[f"Quelación / adsorción GI por cationes polivalentes ({window_es})"],
                        title_es=title_c,
                        patient_title_es=pat_title_c,
                        patient_summary_es=pat_sum_c,
                        clinical_detail_es=detail_c,
                        red_flag_symptoms_es=["pérdida de efecto del tratamiento si se toman a la misma hora"],
                        symptoms_to_watch_es=["falta de control de síntomas si coinciden en horario"],
                        management_es=mgmt_c,
                        monitoring_labs_es=labs_c,
                        source="FDA SPL §7 · EMA EPAR SmPC §4.5 · AEMPS CIMA",
                    )
                )

    # 2. Additive pharmacodynamic risks — MERGED with existing PK alerts (never suppressed!)
    _detect_pharmacodynamic_interactions(drugs, profile, interactions)

    # 22. Double oral decongestant duplication (Pseudoephedrine + Phenylephrine -> tachycardia, BP spike, insomnia!)
    decongestants = [d for d in drugs if "decongestant" in PD_RISK_TAGS.get(d.inn_en, set())]
    for a, b in combinations(decongestants, 2):
        _merge_or_append_pd(
            interactions,
            InteractionFinding(
                drug_a_es=a.inn_es,
                drug_b_es=b.inn_es,
                drug_a_en=a.inn_en,
                drug_b_en=b.inn_en,
                involved_drugs_en=[a.inn_en, b.inn_en],
                severity="major",
                actionability_tier="avoid_modify",
                resolution_owner="pharmacist",
                mechanism_type="PD",
                shared_pathways=["Duplicidad de descongestionantes orales (simpaticomiméticos)"],
                title_es="CONTRAINDICADO / DUPLICIDAD: dos descongestionantes orales a la vez (palpitaciones, tensión alta e insomnio)",
                patient_title_es="Estás sumando dos descongestionantes a la vez (pueden acelerar el pulso y quitarte el sueño)",
                patient_summary_es=(
                    f"Tanto {a.inn_es} como {b.inn_es} son descongestionantes de la misma familia (presentes en antigripales o antialérgicos 'D'). "
                    "Tomar dos juntos no destapa mejor la nariz pero multiplica palpitaciones, subida de presión, nerviosismo e insomnio."
                ),
                clinical_detail_es=f"Duplicidad terapéutica simpaticomimética ({a.inn_es} + {b.inn_es}); retirar al menos uno y preferir antihistamínico sin 'D' + lavado nasal salino.",
                red_flag_symptoms_es=["palpitaciones rápidas", "subida brusca de presión", "nerviosismo o insomnio severo"],
                symptoms_to_watch_es=["pulso rápido", "nerviosismo o dificultad para dormir"],
                management_es="NO mezclar dos cajas con descongestionante el mismo día: elige un antialérgico simple (sin 'D') o paracetamol simple + lavado nasal salino.",
                source="Farmacología Clínica / Seguridad OTC",
            ),
        )

    # 3. OpenFDA SPL batch fallback ONLY for pairs not yet covered by curated/phenoconversion/PD
    # Suppress: (a) intra-combo same-tablet pairs, (b) known clinically safe/synergistic pairs,
    # and (c) pairs already subsumed by a 3-drug Triple Whammy interaction!
    _DDINTER_SUPPRESSED_SAFE_PAIRS: set[tuple[str, str]] = {
        ("clopidogrel", "rabeprazole"),
        ("clopidogrel", "pantoprazole"),
        ("atorvastatin", "clopidogrel"),
        ("folic acid", "methotrexate"),
        ("methotrexate", "prednisone"),
        ("doxycycline", "oral contraceptive"),
        ("budesonide", "ibuprofen"),
        ("aspirin", "budesonide"),
        ("atorvastatin", "omeprazole"),
        ("atorvastatin", "pantoprazole"),
        ("atorvastatin", "metronidazole"),
        ("hydrochlorothiazide", "metformin"),
    }
    tw_subsumed_pairs: set[tuple[str, str]] = set()
    for inter in interactions:
        if len(inter.involved_drugs_en) >= 3:
            for x, y in combinations(inter.involved_drugs_en, 2):
                tw_subsumed_pairs.add(tuple(sorted([x, y])))

    all_covered = (
        {
            tuple(sorted(inter.involved_drugs_en))
            for inter in interactions
            if len(inter.involved_drugs_en) == 2
        }
        | pk_covered_pairs
        | _DDINTER_SUPPRESSED_SAFE_PAIRS
        | tw_subsumed_pairs
    )
    # Co-formulated synergistic pairs whose own FDA SPL drug_interactions text mentions both halves (P0-3 fix!)
    _COFORMULATED_SYNERGISTIC_PAIRS: frozenset[frozenset[str]] = frozenset(
        {
            frozenset({"trimethoprim", "sulfamethoxazole"}),
            frozenset({"amoxicillin", "clavulanic acid"}),
            frozenset({"piperacillin", "tazobactam"}),
            frozenset({"ampicillin", "sulbactam"}),
            frozenset({"ceftazidime", "avibactam"}),
            frozenset({"imipenem", "cilastatin"}),
            frozenset({"nirmatrelvir", "ritonavir"}),
            frozenset({"sacubitril", "valsartan"}),
            frozenset({"levodopa", "carbidopa"}),
            frozenset({"levodopa", "benserazide"}),
        }
    )
    uncovered_pairs = [
        (a, b)
        for a, b in drug_pairs
        if tuple(sorted([a.inn_en, b.inn_en])) not in all_covered
        and not (a.source_combo_brand and a.source_combo_brand == b.source_combo_brand)
        and frozenset({a.inn_en, b.inn_en}) not in _COFORMULATED_SYNERGISTIC_PAIRS
    ]
    if uncovered_pairs:
        # Commercial-clean fallback: OpenFDA Drug Label (SPL section 7 drug_interactions, US Public Domain)
        # Memoize pair hits/misses per optimization request when spl_pair_cache is supplied (avoids 400+ SQLite hits!)
        if spl_pair_cache is not None:
            missing_keys = [
                tuple(sorted([a.inn_en, b.inn_en]))
                for a, b in uncovered_pairs
                if tuple(sorted([a.inn_en, b.inn_en])) not in spl_pair_cache
            ]
            if missing_keys:
                fresh_hits = lookup_openfda_spl_interaction_pairs_batch(missing_keys)
                for mk in missing_keys:
                    spl_pair_cache[mk] = fresh_hits.get(mk)
            spl_hits = spl_pair_cache
        else:
            spl_hits = lookup_openfda_spl_interaction_pairs_batch([(a.inn_en, b.inn_en) for a, b in uncovered_pairs])
        for a, b in uncovered_pairs:
            hit = spl_hits.get(tuple(sorted([a.inn_en, b.inn_en])))
            if hit:
                sev = hit["severity"]
                sev_es = "mayor" if sev == "major" else "moderada"
                interactions.append(
                    InteractionFinding(
                        drug_a_es=a.inn_es,
                        drug_b_es=b.inn_es,
                        drug_a_en=a.inn_en,
                        drug_b_en=b.inn_en,
                        involved_drugs_en=[a.inn_en, b.inn_en],
                        severity=sev,  # type: ignore[arg-type]
                        actionability_tier="adjust_monitor",
                        resolution_owner="shared",
                        mechanism_type="PK+PD",
                        shared_pathways=["Ficha Técnica FDA (OpenFDA SPL)"],
                        title_es=f"Interacción ({sev_es}) mencionada en ficha técnica oficial FDA",
                        patient_title_es=f"Posible cruce entre {a.inn_es} y {b.inn_es} citado en ficha oficial",
                        patient_summary_es=(
                            f"La ficha técnica oficial de la FDA menciona una posible interacción entre {a.inn_es} y {b.inn_es}. "
                            f"Conviene confirmar con tu farmacéutico o médico si requiere ajuste de dosis o vigilancia."
                        ),
                        clinical_detail_es=(
                            f"Referencia en sección 7 (Interacciones farmacológicas) de ficha oficial FDA "
                            f"({hit['matched_in_drug']}) · [Extracto original FDA (EN)]: \"{hit['excerpt']}\""
                        ),
                        red_flag_symptoms_es=[],
                        symptoms_to_watch_es=[],
                        management_es="Revisar sección de interacciones en la ficha técnica con el médico o farmacéutico para confirmar manejo.",
                        source="OpenFDA Drug Label (SPL · Dominio Público)",
                        evidence_url="https://labels.fda.gov/",
                    )
                )

    # 4. Final transversal post-pass: guarantee finding_id, interaction_context, patient_title_es, caregiver_summary_es & spacing_note_es
    for inter in interactions:
        sorted_inns = sorted(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
        inter.finding_id = f"ddi:{'+'.join(sorted_inns)}"
        inv_objs = [drug_by_en[inn] for inn in sorted_inns if inn in drug_by_en]
        inter.interaction_context = _compute_interaction_context(inv_objs, any_chronic)
        if not inter.patient_title_es:
            inter.patient_title_es = inter.title_es
        if not inter.caregiver_summary_es:
            inter.caregiver_summary_es = _caregiver_note_for_interaction(
                inter.drug_a_es,
                inter.drug_b_es,
                inter.spacing_solvable,
                inter.management_es,
                inter.is_often_intentional,
            )
        if not inter.spacing_note_es:
            inter.spacing_note_es = (
                "Resolvible hoy ajustando horarios en el pastillero (separar tomas)."
                if inter.spacing_solvable
                else "Separar los horarios de toma NO evita esta interacción."
            )
        if not fast_optimizer_mode and not inter.alternative_discussion_es and inter.actionability_tier != "reference_only":
            from app.engine.family_comparator import suggest_alternatives_for_interaction

            inter.alternative_discussion_es = suggest_alternatives_for_interaction(inter, drugs, profile)
        if not inter.source_section:
            src_low = inter.source.lower()
            if "biotin" in inter.drug_a_en.lower() or "biotin" in inter.drug_b_en.lower():
                inter.source_section = "FDA Safety Communication (Biotin Lab Interference)"
            elif "cpic" in src_low:
                inter.source_section = "CPIC Clinical Pharmacogenetics Guideline (CC0)"
            elif "hmpc" in src_low or "ods" in src_low or "efsa" in src_low:
                inter.source_section = "EMA HMPC Monograph / NIH ODS / FDA SPL"
            elif "aemps" in src_low or "cima" in src_low:
                inter.source_section = "AEMPS CIMA SmPC §4.5 / FDA SPL §7"
            elif "ema" in src_low:
                inter.source_section = "EMA EPAR SmPC §4.5 / FDA SPL §7"
            else:
                inter.source_section = "FDA Drug Label (SPL §7) / AEMPS SmPC §4.5"
        inter.last_reviewed_iso = settings.knowledge_last_reviewed_iso
        if not inter.evidence_url:
            from urllib.parse import quote_plus as _qp

            src_low = inter.source.lower()
            if "biotin" in inter.drug_a_en.lower() or "biotin" in inter.drug_b_en.lower():
                inter.evidence_url = "https://www.fda.gov/medical-devices/in-vitro-diagnostics/biotin-interference-troponin-lab-tests-assays-subject-biotin-interference"
            elif "cpic" in src_low:
                inter.evidence_url = "https://cpicpgx.org/guidelines/"
            elif "hmpc" in src_low:
                inter.evidence_url = f"https://www.ema.europa.eu/en/search?search_api_fulltext={_qp(inter.drug_a_en)}"
            elif "ods" in src_low:
                inter.evidence_url = "https://ods.od.nih.gov/factsheets/list-all/"
            elif "aemps" in src_low or "cima" in src_low or "muh" in src_low:
                inter.evidence_url = f"https://cima.aemps.es/cima/publico/lista.html?texto={_qp(inter.drug_a_es.split('(')[0].strip())}"
            elif "ema" in src_low:
                inter.evidence_url = f"https://www.ema.europa.eu/en/search?search_api_fulltext={_qp(inter.drug_a_en)}"
            elif "oms" in src_low or "who" in src_low:
                inter.evidence_url = "https://www.who.int/publications"
            else:
                inter.evidence_url = f"https://dailymed.nlm.nih.gov/dailymed/search.cfm?labeltype=all&query={_qp(inter.drug_a_en)}"

    tier_rank = {"avoid_modify": 0, "adjust_monitor": 1, "pgx_population_context": 2, "reference_only": 3}
    sev_rank = {"major": 0, "moderate": 1, "minor": 2}
    interactions.sort(
        key=lambda x: (
            0 if "contraindicado" in x.title_es.lower() else 1,
            tier_rank.get(x.actionability_tier, 9),
            sev_rank.get(x.severity, 9),
            x.title_es,
        )
    )
    phenoconversions.sort(key=lambda x: (sev_rank.get(x.severity, 9), x.enzyme))

    if fast_optimizer_mode:
        return interactions, phenoconversions, [], []

    pathway_map = build_pathway_map(drugs)
    exposure_alerts = evaluate_exposure_alerts(drugs, profile)
    return interactions, phenoconversions, pathway_map, exposure_alerts
