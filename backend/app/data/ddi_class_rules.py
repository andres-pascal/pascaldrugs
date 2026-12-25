"""Class-Product DDI Closure Matrix (v2.37.0 · Ola 1 · Single Source of Truth).

Replaces ad-hoc pairwise DDI patching with deterministic pharmacological class-product rules:
    (Members(Class_A) \\ Exceptions_A)  x  (Members(Class_B) \\ Exceptions_B)

Every drug in `DRUG_CATALOG` (1,171+ INNs and all future waves) automatically inherits class-level
DDI protection via WHO ATC prefixes + curated trait overrides, eliminating the "adversarial sibling
substitution trap" in `regimen_optimizer.py`, `portfolio_line_solver.py`, and `dead_end_mus_fallback.py`.

100 % Clean-Room (Gate 1): FDA SPL · EMA EPAR · AEMPS CIMA · international society guidelines only.
100 % No-SaMD (Gate 2) · 0 % PHI (Gate 6).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Literal

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS


DdiSeverity = Literal["major", "moderate", "minor"]
DdiMechanismType = Literal["PK", "PD", "PK+PD"]


@dataclass(frozen=True)
class ClassProductDdiRule:
    rule_id: str
    class_a: str
    class_b: str
    severity: DdiSeverity
    mechanism_type: DdiMechanismType
    shared_pathways: tuple[str, ...]
    title_template_es: str
    patient_title_template_es: str
    patient_summary_template_es: str
    clinical_detail_template_es: str
    management_template_es: str
    red_flag_symptoms_es: tuple[str, ...]
    monitoring_labs_es: tuple[str, ...]
    source: str
    exceptions_a: frozenset[str] = frozenset()
    exceptions_b: frozenset[str] = frozenset()
    resolution_owner: Literal["prescriber", "pharmacist", "shared"] = "prescriber"
    spacing_solvable: bool = False
    is_often_intentional: bool = False
    skip_if_active_hyperkalemia_only: bool = False
    symmetry_scope: Literal["class_wide", "pk_axis_gated"] = "class_wide"


# ---------------------------------------------------------------------------
# 1. Deterministic ATC + Trait Class Membership (Single Source of Truth)
# ---------------------------------------------------------------------------
def _inns_by_atc4(prefixes: tuple[str, ...], *, exclude: frozenset[str] = frozenset()) -> frozenset[str]:
    out: set[str] = set()
    for d in DRUG_CATALOG:
        inn = d.inn_en.lower()
        if inn in exclude:
            continue
        codes = [d.atc_code or ""] + list(getattr(d, "secondary_atc_codes", ()) or ())
        for raw in codes:
            c = (raw or "").upper().strip()
            if any(c.startswith(p) for p in prefixes):
                out.add(inn)
                break
    return frozenset(out)


def _existing(inns: set[str] | frozenset[str]) -> frozenset[str]:
    return frozenset(i for i in inns if i in DRUG_BY_INN_EN)


@lru_cache(maxsize=1)
def _build_ddi_class_index() -> dict[str, frozenset[str]]:
    strong_3a4_inh = {
        inn
        for inn, roles in ENZYME_ROLES_BY_DRUG.items()
        if any(r.enzyme == "CYP3A4" and r.role == "inhibitor" and r.strength == "strong" for r in roles)
    } | {"ritonavir", "cobicistat", "nirmatrelvir/ritonavir"}

    oral_bisphosphonates = _inns_by_atc4(
        ("M05BA",),
        exclude=frozenset({"zoledronic acid", "pamidronate", "pamidronic acid"}),
    )

    return {
        # 1. Xanthine Oxidase Inhibitors x Thiopurines (thioguanine explicitly bypasses XO)
        "xo_inhibitor": _inns_by_atc4(("M04AA",)) | _existing({"allopurinol", "febuxostat"}),
        "thiopurine_xo_dependent": _existing({"azathioprine", "mercaptopurine"}),
        # 2. PDE-5 Inhibitors x Nitrates & sGC Stimulators
        "pde5_inhibitor": _inns_by_atc4(("G04BE",)) | _existing({"sildenafil", "tadalafil", "vardenafil", "avanafil"}),
        "nitrate_or_sgc": (
            _inns_by_atc4(("C01DA",))
            | _existing({"nicorandil", "riociguat", "vericiguat", "sodium nitrite", "nitroprusside"})
        ),
        # 3. Systemic Beta-Blockers x Non-DHP CCBs & Central Alpha-2 & S1P Modulators
        "beta_blocker_systemic": _inns_by_atc4(("C07AA", "C07AB", "C07AG")),
        "non_dhp_ccb": _inns_by_atc4(("C08DA", "C08DB")) | _existing({"verapamil", "diltiazem"}),
        "central_alpha2_clonidine": _existing({"clonidine"}),
        "s1p_modulator": _inns_by_atc4(("L04AE",)) | _existing({"fingolimod", "siponimod", "ozanimod", "ponesimod"}),
        # 4. Oral Bisphosphonates x Systemic NSAIDs
        "oral_bisphosphonate": oral_bisphosphonates,
        "systemic_nsaid": _existing(SYSTEMIC_NSAIDS),
        # 5. Potent Acid Suppressants (PPIs + P-CABs) x Acid-Dependent Critical Drugs & Methotrexate
        "potent_acid_suppressant": _inns_by_atc4(("A02BC",))
        | _existing(
            {
                "omeprazole",
                "esomeprazole",
                "pantoprazole",
                "rabeprazole",
                "lansoprazole",
                "dexlansoprazole",
                "ilaprazole",
                "vonoprazan",
                "fexuprazan",
                "tegoprazan",
            }
        ),
        "acid_dependent_critical": _existing(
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
        ),
        "methotrexate_systemic": _existing({"methotrexate"}),
        # 6. Class Ia/III High-TdP Antiarrhythmics x K+-Depleting Diuretics
        "class_i_iii_tdp_antiarrhythmic": _existing(
            {
                "sotalol",
                "dofetilide",
                "dronedarone",
                "quinidine",
                "disopyramide",
                "ibutilide",
                "procainamide",
                "flecainide",
                "propafenone",
            }
        ),
        "k_depleting_diuretic": _inns_by_atc4(("C03AA", "C03BA", "C03CA")),
        # 7. BTK Inhibitors x Systemic Anticoagulants
        "btk_inhibitor": _inns_by_atc4(("L01EL",)) | _existing({"ibrutinib", "acalabrutinib", "zanubrutinib", "pirtobrutinib"}),
        "systemic_anticoagulant": _inns_by_atc4(("B01AA", "B01AB", "B01AE", "B01AF"))
        | _existing({"fondaparinux", "argatroban"}),
        # 8. VKA Symmetry (Warfarin / Acenocoumarol / Phenprocoumon) x Fluoropyrimidines & Fibrates & Tamoxifen
        "vka_anticoagulant": _inns_by_atc4(("B01AA",)) | _existing({"warfarin", "acenocoumarol", "phenprocoumon"}),
        "fluoropyrimidine": _existing({"capecitabine", "fluorouracil", "tegafur"}),
        "fibrate": _inns_by_atc4(("C10AB",)) | _existing({"fenofibrate", "bezafibrate", "gemfibrozil", "ciprofibrate"}),
        "tamoxifen_serm": _existing({"tamoxifen"}),
        "brivudine_dpd": _existing({"brivudine"}),
        # 9. Carbapenems x Valproate (APEH inhibition)
        "carbapenem": _inns_by_atc4(("J01DH",)) | _existing({"meropenem", "ertapenem", "imipenem", "doripenem"}),
        "valproate": _existing({"valproic acid"}),
        # 10. Strong CYP3A4 Inhibitors/Boosters x CYP3A4-Dependent Corticosteroids (ICS/intranasal)
        "strong_cyp3a4_inhibitor": _existing(strong_3a4_inh),
        "cyp3a4_dependent_ics": _existing({"fluticasone", "budesonide", "mometasone", "triamcinolone"}),
        # 11. Sulfonylureas x CYP3A4/P-gp Macrolides & CYP2C9 Inhibitors
        "sulfonylurea": _inns_by_atc4(("A10BB",)),
        "macrolide_cyp3a4_pgp": _existing({"clarithromycin", "erythromycin"}),
        "cyp2c9_inhibitor_su": _existing({"fluconazole", "voriconazole", "miconazole", "sulfamethoxazole"}),
        # 12. Penicillins (OAT1/OAT3 tubular competition) x Methotrexate
        "penicillin_oat3": _inns_by_atc4(("J01CA", "J01CE", "J01CF", "J01CR")),
        # 13. Central D2 Antagonists (Antipsychotics + Benzamide Prokinetics) x Levodopa / D2 Agonists
        "levodopa_or_d2_agonist": _existing({"levodopa", "pramipexole", "ropinirole", "rotigotine", "apomorphine"}),
        "central_d2_antagonist": _existing(
            {
                "haloperidol",
                "chlorpromazine",
                "levomepromazine",
                "fluphenazine",
                "zuclopenthixol",
                "sulpiride",
                "amisulpride",
                "tiapride",
                "risperidone",
                "paliperidone",
                "olanzapine",
                "metoclopramide",
                "cinitapride",
                "clebopride",
            }
        ),
        # 14. Thyroid Hormones x Strong UGT/CYP Inducers
        "thyroid_hormone": _existing({"levothyroxine", "liothyronine"}),
        "strong_ugt_inducer_t4": _existing(
            {
                "carbamazepine",
                "phenytoin",
                "phenobarbital",
                "primidone",
                "rifampin",
                "rifabutin",
                "oxcarbazepine",
                "st johns wort",
            }
        ),
        # 15. Classic/Irreversible MAOIs x Bupropion & Stimulants
        "maoi_irreversible": _inns_by_atc4(("N06AF",)) | _existing({"tranylcypromine", "phenelzine", "isocarboxazid", "linezolid"}),
        "bupropion_or_stimulant": _existing({"bupropion", "methylphenidate", "lisdexamfetamine", "amphetamine", "atomoxetine"}),
        # 16. AChE Inhibitors x Strong CNS Anticholinergics (v2.46.0: added A03 antispasmodics & trospium/dicycloverine/pargeverine)
        "ache_inhibitor": _inns_by_atc4(("N06DA",)) | _existing({"donepezil", "rivastigmine", "galantamine"}),
        "strong_anticholinergic_cns": _existing(
            {
                "amitriptyline",
                "nortriptyline",
                "imipramine",
                "clomipramine",
                "doxepin",
                "oxybutynin",
                "tolterodine",
                "solifenacin",
                "trihexyphenidyl",
                "biperiden",
                "hydroxyzine",
                "diphenhydramine",
                "promethazine",
                "chlorpheniramine",
                "dexchlorpheniramine",
                "doxylamine",
                "hyoscine",
                "scopolamine butylbromide",
                "dicycloverine",
                "pargeverine",
            }
        ),
        # 19. v2.46.0: Betahistine (H1 agonist) x H1 Antihistamines (direct pharmacological antagonism!)
        "betahistine_h1_agonist": _existing({"betahistine"}),
        "h1_antihistamine_all": _inns_by_atc4(("R06AA", "R06AB", "R06AC", "R06AD", "R06AE", "R06AX"))
        | _existing({"chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "hydroxyzine", "promethazine", "dimenhydrinate", "cetirizine", "levocetirizine", "loratadine", "desloratadine", "fexofenadine", "bilastine", "rupatadine", "azelastine", "cinnarizine"}),
        # 20. v2.46.0: Strong CYP3A4 Inhibitors x Gepants (rimegepant / ubrogepant — FDA Nurtec/Ubrelvy SPL §7!)
        "cgrp_gepant_cyp3a4": _existing({"rimegepant", "ubrogepant"}),
        # 21. v2.46.0: Bradycardia / AV-node depressants x Lasmiditan (FDA Reyvow SPL §5.4)
        "lasmiditan_ditan": _existing({"lasmiditan"}),
        "bradycardia_av_agent": _existing({"diltiazem", "verapamil", "propranolol", "metoprolol", "bisoprolol", "carvedilol", "atenolol", "nebivolol", "nadolol", "ivabradine", "digoxin"}),
        # 17. Statins x Colchicine (myopathy / rhabdomyolysis closure)
        "statin_class": _inns_by_atc4(("C10AA",)),
        "colchicine": _existing({"colchicine"}),
        # 18. DOACs (P-gp dependent) x Strong P-gp/CYP3A4 Inducers
        "doac_pgp": _inns_by_atc4(("B01AF", "B01AE")) & _existing({"apixaban", "rivaroxaban", "edoxaban", "dabigatran"}),
        "strong_pgp_cyp3a4_inducer": _existing(
            {"rifampin", "carbamazepine", "phenytoin", "phenobarbital", "enzalutamide", "apalutamide", "st johns wort"}
        ),
    }


def get_ddi_class_members(class_id: str) -> frozenset[str]:
    return _build_ddi_class_index().get(class_id, frozenset())


# ---------------------------------------------------------------------------
# 2. Declarative Class-Product Rules (23 high-impact clinical domains)
# ---------------------------------------------------------------------------
CLASS_PRODUCT_DDI_RULES: tuple[ClassProductDdiRule, ...] = (
    # 1. XO Inhibitors x Thiopurines (H067 closure: allopurinol/febuxostat x azathioprine/mercaptopurine)
    ClassProductDdiRule(
        rule_id="cls:xo_inhibitor_x_thiopurine",
        class_a="xo_inhibitor",
        class_b="thiopurine_xo_dependent",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición de Xantina Oxidasa (acumulación letal de metabolitos tioguanínicos)",),
        title_template_es="{drug_a} + {drug_b}: CONTRAINDICADO / riesgo crítico de aplasia medular (inhibición XO)",
        patient_title_template_es="Combinación de muy alto riesgo en sangre: {drug_a} potencia gravemente a {drug_b}",
        patient_summary_template_es=(
            "{drug_a} frena la enzima xantina oxidasa que elimina {drug_b}, multiplicando el riesgo de caída grave de defensas y plaquetas. "
            "Nunca sustituir alopurinol por febuxostat si se mantiene una tiopurina."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inhibidor de xantina oxidasa ({drug_a}) sobre tiopurina ({drug_b}): bloquea el catabolismo a ácido 6-tioúrico "
            "y multiplica los nucleótidos 6-TGN con riesgo de pancitopenia/aplasia medular fatal (FDA Boxed / EMA EPAR). "
            "Febuxostat está CONTRAINDICADO de forma absoluta con azatioprina y 6-mercaptopurina."
        ),
        management_template_es=(
            "Evitar esta combinación (febuxostat está absolutamente contraindicado; nunca reemplazar alopurinol por febuxostat). "
            "Coordinar de inmediato con hematología/reumatología alternativa no dependiente de XO (p. ej. micofenolato según indicación) "
            "o protocolo supervisado con reducción de tiopurina al 25–33 % (solo con alopurinol) y hemograma semanal."
        ),
        red_flag_symptoms_es=("fiebre o escalofríos", "hematomas o sangrados inusuales", "úlceras bucales o cansancio extremo"),
        monitoring_labs_es=("Hemograma completo semanal (neutrófilos/plaquetas)", "Ácido úrico sérico"),
        source="FDA SPL §4/§7 · EMA EPAR · ACR / EULAR (Regla de clase XO × Tiopurinas)",
    ),
    # 2. PDE-5 Inhibitors x Nitrates / sGC Stimulators (sildenafil/tadalafil/vardenafil x ISDN/ISMN/NTG/riociguat/vericiguat)
    ClassProductDdiRule(
        rule_id="cls:pde5_x_nitrate_sgc",
        class_a="pde5_inhibitor",
        class_b="nitrate_or_sgc",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Sinergia óxido nítrico / GMPc (CONTRAINDICADO — hipotensión grave potencialmente mortal)",),
        title_template_es="CONTRAINDICADO: Hipotensión potencialmente mortal ({drug_a} + {drug_b})",
        patient_title_template_es="NO TOMAR JUNTOS: {drug_a} + {drug_b} puede desplomar la presión peligrosamente",
        patient_summary_template_es=(
            "Combinar un inhibidor PDE-5 ({drug_a}) con un nitrato o estimulador sGC ({drug_b}) provoca una caída brusca y peligrosa "
            "de la presión arterial con riesgo de síncope o isquemia cardíaca."
        ),
        clinical_detail_template_es=(
            "Contraindicación absoluta de clase (FDA Boxed Warning / EMA EPAR): potenciación extrema de la vía NO/GMPc entre {drug_a} "
            "y {drug_b}. No existe sustituto seguro dentro de los inhibidores PDE-5 (sildenafilo, tadalafilo, vardenafilo, avanafilo comparten la contraindicación)."
        ),
        management_template_es=(
            "CONTRAINDICADO: no administrar {drug_a} junto a {drug_b} (respetar lavado ≥24 h o ≥48 h para tadalafilo). "
            "No suspender la medicación cardiovascular de base; consultar con cardiología/urología alternativas no dependientes de GMPc."
        ),
        red_flag_symptoms_es=("mareo extremo o síncope", "dolor torácico", "sudoración fría o visión borrosa"),
        monitoring_labs_es=("Presión arterial y vigilancia hemodinámica si exposición reciente",),
        source="FDA Boxed Warning · EMA EPAR · Guías ESC Cardiología (Regla de clase PDE-5 × NO/sGC)",
    ),
    # 3. Systemic Beta-Blockers x Non-DHP CCBs (H004 closure: all 18 BB x verapamil/diltiazem pairs)
    ClassProductDdiRule(
        rule_id="cls:beta_blocker_x_non_dhp_ccb",
        class_a="beta_blocker_systemic",
        class_b="non_dhp_ccb",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("Depresión aditiva del nodo sinusal/AV e inotropismo negativo (bradicardia/bloqueo AV/IC)",),
        title_template_es="{drug_a} + {drug_b}: alto riesgo de bradicardia grave, bloqueo AV y descompensación de IC",
        patient_title_template_es="{drug_a} junto a {drug_b} puede frenar demasiado el ritmo del corazón",
        patient_summary_template_es=(
            "Ambos medicamentos frenan la conducción eléctrica y la fuerza de contracción del corazón; combinarlos eleva el riesgo de "
            "pulso muy lento, mareos, desmayos o empeoramiento de insuficiencia cardíaca."
        ),
        clinical_detail_template_es=(
            "Efecto de clase betabloqueador ({drug_a}) + calcioantagonista no dihidropiridínico ({drug_b}): sinergia cronotrópica, dromotrópica "
            "e inotrópica negativa (con inhibición CYP3A4/P-gp adicional). En IC-FEr los no-DHP están contraindicados (ESC Clase III); "
            "para control de PA preferir BCC dihidropiridínico (amlodipino)."
        ),
        management_template_es=(
            "Evitar la combinación salvo indicación cardiológica muy específica con monitorización ECG: si el objetivo es HTA o angina, "
            "valorar cambiar {drug_b} por un calcioantagonista dihidropiridínico (p. ej. Amlodipino) y vigilar frecuencia cardíaca y PR."
        ),
        red_flag_symptoms_es=("pulso muy lento (<50 lpm)", "mareo intenso o desmayo", "falta de aire o hinchazón de piernas"),
        monitoring_labs_es=("ECG (intervalo PR y frecuencia cardíaca)", "Presión arterial"),
        source="FDA SPL §7 · EMA EPAR · Guías ESC IC 2023 & FA 2024 (Regla de clase BB × BCC no-DHP)",
    ),
    # 4. Systemic Beta-Blockers x Clonidine (severe rebound hypertension / bradycardia)
    ClassProductDdiRule(
        rule_id="cls:beta_blocker_x_clonidine",
        class_a="beta_blocker_systemic",
        class_b="central_alpha2_clonidine",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Bradicardia aditiva y crisis hipertensiva grave por retirada de clonidina bajo betabloqueo",),
        title_template_es="{drug_a} + {drug_b}: riesgo de bradicardia grave e hipertensión de rebote al suspender clonidina",
        patient_title_template_es="Precaución mayor al combinar {drug_a} con {drug_b} (nunca suspender de golpe)",
        patient_summary_template_es=(
            "Esta combinación puede bajar demasiado el pulso y causar subidas muy bruscas de presión si se suspende clonidina de golpe "
            "mientras sigue activo el betabloqueador."
        ),
        clinical_detail_template_es=(
            "Efecto de clase betabloqueador ({drug_a}) + clonidina: depresión sinusal aditiva y antagonismo beta-2 sin oposición alfa si se retira "
            "clonidina bruscamente (FDA SPL §5/§7). Si se decide retirar clonidina, suspender primero el betabloqueador varios días antes "
            "y descender clonidina progresivamente."
        ),
        management_template_es=(
            "Evitar iniciar esta combinación si existen alternativas (BCC DHP / SRAA); si ya coexisten, NUNCA suspender clonidina de golpe "
            "y monitorizar presión arterial y frecuencia cardíaca estrechamente."
        ),
        red_flag_symptoms_es=("pulso muy lento o mareo", "dolor de cabeza intenso o subida brusca de presión", "temblor o nerviosismo al olvidar una dosis"),
        monitoring_labs_es=("Presión arterial y frecuencia cardíaca", "ECG si bradicardia"),
        source="FDA Catapres SPL §5/§7 · EMA EPAR · Guías ESC HTA 2024 (Regla de clase BB × Clonidina)",
    ),
    # 5. S1P Modulators x Systemic Beta-Blockers (bradyarrhythmia / AV block)
    ClassProductDdiRule(
        rule_id="cls:s1p_modulator_x_beta_blocker",
        class_a="s1p_modulator",
        class_b="beta_blocker_systemic",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Bradicardia aditiva y bloqueo AV (receptores S1P1 auriculares + bloqueo beta-1)",),
        title_template_es="{drug_a} + {drug_b}: riesgo elevado de bradicardia grave y bloqueo AV (requiere cardiología)",
        patient_title_template_es="Combinación vigilada: {drug_a} + {drug_b} puede enlentecer demasiado el corazón",
        patient_summary_template_es=(
            "Los moduladores S1P ({drug_a}) y los betabloqueadores ({drug_b}) reducen la frecuencia cardíaca; combinarlos exige evaluación cardiológica previa."
        ),
        clinical_detail_template_es=(
            "Efecto de clase modulador S1P ({drug_a}) + betabloqueador ({drug_b}): riesgo aditivo de bradicardia severa y bloqueo AV "
            "especialmente al iniciar o reanudar terapia (FDA Gilenya/Zeposia/Mayzent SPL §5/§7 · EMA EPAR)."
        ),
        management_template_es=(
            "Valorar antihipertensivo que no reduzca la frecuencia cardíaca (p. ej. Amlodipino o ARA-II) antes de iniciar {drug_a}, "
            "o coordinar monitorización ECG continua con cardiología/neurología."
        ),
        red_flag_symptoms_es=("mareo o síncope", "pulso lento (<50 lpm)", "dolor de pecho o fatiga súbita"),
        monitoring_labs_es=("ECG basal y monitorización cardíaca de primera dosis",),
        source="FDA SPL §5/§7 · EMA EPAR · ECTRIMS / EAN (Regla de clase S1P × Betabloqueadores)",
    ),
    # 6. Oral Bisphosphonates x Systemic NSAIDs
    ClassProductDdiRule(
        rule_id="cls:oral_bisphosphonate_x_nsaid",
        class_a="oral_bisphosphonate",
        class_b="systemic_nsaid",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Toxicidad tópica gastroesofágica aditiva y riesgo elevado de úlcera / HDA",),
        title_template_es="{drug_a} + {drug_b}: riesgo aditivo elevado de úlcera gastroesofágica y hemorragia digestiva",
        patient_title_template_es="{drug_a} junto a {drug_b} aumenta el riesgo de irritación y úlcera de estómago",
        patient_summary_template_es=(
            "Tanto los bifosfonatos orales ({drug_a}) como los antiinflamatorios ({drug_b}) irritan el esófago y el estómago; "
            "conviene preferir paracetamol o terapia tópica para el dolor."
        ),
        clinical_detail_template_es=(
            "Efecto de clase bifosfonato oral ({drug_a}) + AINE sistémico ({drug_b}): irritación mucosa sinérgica con mayor riesgo de "
            "esofagitis erosiva, úlcera péptica y HDA (FDA SPL §7 · EMA EPAR). Evitar AINEs crónicos o valorar alternativa parenteral si intolerancia GI/ERC."
        ),
        management_template_es=(
            "Sustituir {drug_b} por Paracetamol o analgésico tópico cuando sea clínicamente posible; cumplir estrictamente la toma en ayunas "
            "con agua y postura erguida ≥30–60 min, y valorar gastroprotección si uso inevitable."
        ),
        red_flag_symptoms_es=("dolor al tragar o ardor retroesternal intenso", "dolor abdominal fuerte", "heces negras o vómito con sangre"),
        monitoring_labs_es=("Vigilancia de síntomas GI / hemoglobina si uso repetido",),
        source="FDA SPL §7 · EMA EPAR · Endocrine Society (Regla de clase Bifosfonato oral × AINE)",
    ),
    # 7. Potent Acid Suppressants (PPI + P-CAB) x Acid-Dependent Critical Drugs (incl. acalabrutinib, ledipasvir, velpatasvir, sotorasib)
    ClassProductDdiRule(
        rule_id="cls:acid_suppressant_x_acid_dependent",
        class_a="potent_acid_suppressant",
        class_b="acid_dependent_critical",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Elevación sostenida de pH gástrico (pérdida severa de solubilidad y exposición oral)",),
        title_template_es="{drug_a} + {drug_b}: pérdida marcada de absorción por elevación del pH gástrico (fracaso terapéutico)",
        patient_title_template_es="{drug_a} puede impedir que tu cuerpo absorba bien {drug_b}",
        patient_summary_template_es=(
            "Los protectores gástricos potentes ({drug_a}) reducen el ácido que {drug_b} necesita para disolverse, pudiendo restarle eficacia crítica."
        ),
        clinical_detail_template_es=(
            "Efecto de clase supresión ácida sostenida (IBP / P-CAB: {drug_a}) sobre {drug_b}: reduce 40–80 % el AUC/Cmax por insolubilidad a pH >4 "
            "(FDA SPL §7 · EMA EPAR). Cambiar a otro IBP o P-CAB NO resuelve la interacción."
        ),
        management_template_es=(
            "Evitar IBP y P-CAB junto a {drug_b}: valorar suspensión del supresor ácido o desescalada a anti-H2 (Famotidina separada según ficha técnica) "
            "o antiácido separado, o confirmar formulación/alternativa con el especialista."
        ),
        red_flag_symptoms_es=("pérdida de control de la enfermedad tratada con el fármaco dependiente de ácido",),
        monitoring_labs_es=("Confirmar formulación y respuesta terapéutica con especialista",),
        source="FDA SPL §7 · EMA EPAR · AEMPS CIMA (Regla de clase IBP/P-CAB × pH-dependientes)",
    ),
    # 8. Potent Acid Suppressants (PPI + P-CAB) x Methotrexate (OAT3/BCRP — moderate/monitor, critical on high-dose oncology MTX)
    ClassProductDdiRule(
        rule_id="cls:acid_suppressant_x_methotrexate",
        class_a="potent_acid_suppressant",
        class_b="methotrexate_systemic",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Inhibición renal OAT3/BCRP (riesgo de eliminación retardada de Metotrexato en dosis altas)",),
        title_template_es="{drug_a} + {drug_b}: posible retraso en eliminación de Metotrexato (crítico en dosis altas oncológicas)",
        patient_title_template_es="Vigilar la combinación de {drug_a} con Metotrexato (sobre todo en dosis altas)",
        patient_summary_template_es=(
            "Los protectores gástricos ({drug_a}) pueden retrasar la salida renal de metotrexato; en dosis semanales bajas suele bastar vigilancia, "
            "pero en dosis altas hospitalarias suele suspenderse el protector temporalmente."
        ),
        clinical_detail_template_es=(
            "FDA Methotrexate SPL §7 / EMA EPAR: IBP y supresores potentes inhiben BCRP/OAT3 pudiendo prolongar la eliminación de metotrexato "
            "y su metabolito 7-OH-MTX. En dosis altas oncológicas valorar pausa temporal del IBP o cambio a Famotidina; en dosis bajas semanales "
            "(AR/psoriasis) el riesgo es menor pero exige vigilar citopenias y mucositis."
        ),
        management_template_es=(
            "En dosis altas de metotrexato valorar sustituir temporalmente {drug_a} por Famotidina; en dosis bajas semanales mantener vigilancia clínica "
            "y de hemograma/función renal."
        ),
        red_flag_symptoms_es=("úlceras en la boca", "fiebre o sangrados inusuales", "náuseas o cansancio extremo"),
        monitoring_labs_es=("Hemograma completo y creatinina/TFGe", "Niveles séricos de MTX si dosis altas"),
        source="FDA Methotrexate SPL §7 · EMA EPAR (Regla de clase IBP/P-CAB × Metotrexato)",
    ),
    # 9. Class Ia/III High-TdP Antiarrhythmics x K+-Depleting Diuretics
    ClassProductDdiRule(
        rule_id="cls:tdp_antiarrhythmic_x_k_diuretic",
        class_a="class_i_iii_tdp_antiarrhythmic",
        class_b="k_depleting_diuretic",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Hipokalemia / hipomagnesemia inducida por diurético → alto riesgo de Torsades de Pointes",),
        title_template_es="{drug_a} + {drug_b}: alto riesgo de Torsades de Pointes por pérdida de K+ / Mg2+",
        patient_title_template_es="Vigilar potasio y ritmo cardíaco al combinar {drug_a} con {drug_b}",
        patient_summary_template_es=(
            "{drug_b} puede bajar el potasio y magnesio en sangre, lo que multiplica el riesgo de arritmias graves al combinarse con {drug_a}."
        ),
        clinical_detail_template_es=(
            "Efecto de clase antiarrítmico prolongador de QTc ({drug_a}) + diurético depletor de potasio ({drug_b}): la hipokalemia/hipomagnesemia "
            "actúa como precipitante mayor de Torsades de Pointes (FDA Boxed / EMA EPAR). Cambiar a otro diurético de asa o tiazida (p. ej. bumetanida/torasemida) "
            "NO elimina el riesgo electrolítico."
        ),
        management_template_es=(
            "Mantener K+ >4,0 mEq/L y Mg2+ >2,0 mg/dL con control estrecho de electrolitos y ECG (QTc), o valorar con cardiología esquema ahorrador de potasio "
            "o antiarrítmico alternativo."
        ),
        red_flag_symptoms_es=("palpitaciones rápidas o irregulares", "mareo súbito o desmayo", "calambres musculares intensos"),
        monitoring_labs_es=("Electrolitos (K+, Mg2+) frecuentes", "ECG (intervalo QTc)"),
        source="FDA SPL §5/§7 · EMA EPAR · Guías ESC Arritmias (Regla de clase Antiarrítmico QT × Diurético K+)",
        skip_if_active_hyperkalemia_only=True,
    ),
    # 10. BTK Inhibitors x Systemic Anticoagulants
    ClassProductDdiRule(
        rule_id="cls:btk_inhibitor_x_anticoagulant",
        class_a="btk_inhibitor",
        class_b="systemic_anticoagulant",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Disfunción plaquetaria mediada por BTK + anticoagulación sistémica (hemorragia mayor)",),
        title_template_es="{drug_a} + {drug_b}: riesgo elevado de hemorragia mayor (BTKi + anticoagulante)",
        patient_title_template_es="Alto riesgo de sangrado al combinar {drug_a} con {drug_b}",
        patient_summary_template_es=(
            "{drug_a} altera la función de las plaquetas y al sumarse con {drug_b} eleva de forma importante el riesgo de hemorragia; "
            "requiere balance hematológico estrecho."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inhibidor BTK ({drug_a}) + anticoagulante sistémico ({drug_b}): sangrado mayor documentado en ficha técnica "
            "(FDA SPL §5/§7 · EMA EPAR · guías ASCO/ESMO/ITAC). Evitar AINEs/antiagregantes añadidos y vigilar hemoglobina y plaquetas."
        ),
        management_template_es=(
            "Coordinar con hematología/oncología el balance riesgo trombótico vs. hemorrágico, mantener recuento plaquetario seguro, "
            "evitar AINEs/antiagregantes concomitantes y monitorizar signos de sangrado y hemograma."
        ),
        red_flag_symptoms_es=("heces negras o sangre en orina", "hematomas extensos", "sangrado nasal/gingival persistente o cefalea súbita"),
        monitoring_labs_es=("Hemograma completo (Hb y plaquetas)", "Signos clínicos de sangrado"),
        source="FDA SPL §5/§7 · EMA EPAR · Guías ASCO / ESMO / ITAC (Regla de clase BTKi × Anticoagulantes)",
    ),
    # 11. VKA Anticoagulants (Warfarin/Acenocoumarol/Phenprocoumon) x Fluoropyrimidines
    ClassProductDdiRule(
        rule_id="cls:vka_x_fluoropyrimidine",
        class_a="vka_anticoagulant",
        class_b="fluoropyrimidine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición/downregulation prolongada de CYP2C9 por 5-FU (disparo de INR y hemorragia fatal)",),
        title_template_es="RIESGO CRÍTICO DE SANGRADO: {drug_b} potencia gravemente a {drug_a} (INR impredecible)",
        patient_title_template_es="Muy alto riesgo de hemorragia: {drug_b} potencia fuertemente tu anticoagulante {drug_a}",
        patient_summary_template_es=(
            "{drug_b} frena de forma marcada la eliminación de {drug_a}, disparando el INR incluso días después del ciclo; "
            "oncología suele preferir cambiar a heparina (HBPM) o ACOD."
        ),
        clinical_detail_template_es=(
            "FDA Boxed Warning / EMA EPAR (efecto de clase AVK: warfarina, acenocumarol, fenprocumón × fluoropirimidinas): "
            "elevaciones tardías y potencialmente fatales del INR por inhibición CYP2C9. Cambiar warfarina por acenocumarol NO resuelve el riesgo."
        ),
        management_template_es=(
            "Coordinar con oncología y anticoagulación transición a HBPM (Enoxaparina) o DOAC (Apixabán si no hay lesión GI sangrante) "
            "antes de iniciar {drug_b}, o control intensivo de INR 2–3 veces/semana durante y hasta 4 semanas tras finalizar."
        ),
        red_flag_symptoms_es=("cualquier sangrado activo", "heces negras u orina roja", "moretones extensos o cefalea intensa"),
        monitoring_labs_es=("INR seriado 2–3×/semana", "Hemograma completo"),
        source="FDA Boxed Warning · EMA EPAR · Guías ASCO / ESMO / ITAC (Regla de clase AVK × Fluoropirimidinas)",
    ),
    # 12. VKA Anticoagulants x Fibrates
    ClassProductDdiRule(
        rule_id="cls:vka_x_fibrate",
        class_a="vka_anticoagulant",
        class_b="fibrate",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("Inhibición CYP2C9 y desplazamiento proteico (potenciación marcada de INR)",),
        title_template_es="{drug_b} potencia de forma marcada a {drug_a} (riesgo de sobredosificación y sangrado)",
        patient_title_template_es="{drug_b} puede subir mucho el efecto de tu anticoagulante {drug_a}",
        patient_summary_template_es=(
            "Al combinar {drug_b} con {drug_a} aumenta el riesgo de que el INR suba demasiado y cause hemorragias; requiere ajuste de dosis y control rápido de INR."
        ),
        clinical_detail_template_es=(
            "Efecto de clase fibratos ({drug_b}) sobre anticoagulantes cumarínicos ({drug_a}: warfarina/acenocumarol/fenprocumón): "
            "potenciación marcada del efecto anticoagulante por inhibición CYP2C9 y sinergia metabólica (FDA SPL §7 · AEMPS CIMA)."
        ),
        management_template_es=(
            "Reducir preventivamente la dosis de {drug_a} (~30 %) según protocolo de anticoagulación y controlar INR en 3–5 días, "
            "o valorar alternativa hipolipemiante sin potenciación cumarínica."
        ),
        red_flag_symptoms_es=("sangrado nasal o encías", "moretones espontáneos", "heces negras u orina rojiza"),
        monitoring_labs_es=("INR a los 3–5 días de iniciar o suspender el fibrato",),
        source="FDA SPL §7 · AEMPS CIMA · EMA EPAR (Regla de clase AVK × Fibratos)",
    ),
    # 13. VKA Anticoagulants x Tamoxifen
    ClassProductDdiRule(
        rule_id="cls:vka_x_tamoxifen",
        class_a="vka_anticoagulant",
        class_b="tamoxifen_serm",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición CYP2C9 por tamoxifeno (elevación prolongada del INR y riesgo hemorrágico)",),
        title_template_es="Tamoxifeno potencia gravemente a {drug_a} (riesgo de sangrado mayor / INR elevado)",
        patient_title_template_es="Tamoxifeno puede potenciar demasiado el efecto de {drug_a}",
        patient_summary_template_es=(
            "Tamoxifeno aumenta de forma notable el efecto anticoagulante de {drug_a}; conviene valorar un anticoagulante alternativo o vigilar INR muy de cerca."
        ),
        clinical_detail_template_es=(
            "FDA Tamoxifen SPL §4/§7 · EMA EPAR: contraindicado o de alto riesgo hemorrágico en combinación con antagonistas de vitamina K "
            "({drug_a}: warfarina/acenocumarol) por inhibición metabólica CYP2C9."
        ),
        management_template_es=(
            "Valorar con oncología/hematología transición de {drug_a} a HBPM o DOAC si está indicado, o monitorizar INR de forma estrecha con ajuste anticipado."
        ),
        red_flag_symptoms_es=("sangrado inusual", "hematomas extensos", "orina roja o heces negras"),
        monitoring_labs_es=("INR seriado estrecho", "Hemograma completo"),
        source="FDA Tamoxifen SPL §4/§7 · EMA EPAR · AEMPS CIMA (Regla de clase AVK × Tamoxifeno)",
    ),
    # 14. Brivudine x Fluoropyrimidines (FATAL irreversible DPD inhibition)
    ClassProductDdiRule(
        rule_id="cls:brivudine_x_fluoropyrimidine",
        class_a="brivudine_dpd",
        class_b="fluoropyrimidine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición irreversible de DPD (dihidropirimidina deshidrogenasa) — TOXICIDAD LETAL",),
        title_template_es="CONTRAINDICACIÓN ABSOLUTA LETAL: Brivudina + {drug_b} (inhibición irreversible DPD)",
        patient_title_template_es="PELIGRO MORTAL: NUNCA tomar Brivudina junto a {drug_b} ni en las 4 semanas previas",
        patient_summary_template_es=(
            "Brivudina bloquea de forma irreversible la enzima que elimina {drug_b}, produciendo intoxicación quimioterápica potencialmente mortal."
        ),
        clinical_detail_template_es=(
            "Alerta EMA / AEMPS / DHPC de seguridad máxima: la coadministración de brivudina con cualquier fluoropirimidina ({drug_b}) "
            "o con menos de 4 semanas de lavado está ABSOLUTAMENTE CONTRAINDICADA (casos mortales de aplasia medular y enterocolitis grave)."
        ),
        management_template_es=(
            "CONTRAINDICACIÓN ABSOLUTA: suspender/evitar Brivudina y sustituir por Aciclovir o Valaciclovir (si herpes zóster), "
            "respetando al menos 4 semanas de lavado antes de iniciar o reanudar {drug_b}."
        ),
        red_flag_symptoms_es=("fiebre", "úlceras bucales severas o diarrea intensa", "sangrado o debilidad extrema"),
        monitoring_labs_es=("Hemograma urgente y valoración oncológica inmediata si hubo exposición",),
        source="EMA PRAC / AEMPS Nota de Seguridad · SmPC §4.3 (Regla de clase Brivudina × Fluoropirimidinas)",
    ),
    # 15. Carbapenems x Valproic Acid (APEH inhibition — universal J01DH closure)
    ClassProductDdiRule(
        rule_id="cls:carbapenem_x_valproate",
        class_a="carbapenem",
        class_b="valproate",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición hepática de acilpéptido hidrolasa (APEH) → desplome 60–90 % de ácido valproico",),
        title_template_es="CONTRAINDICADO: {drug_a} desploma los niveles de Ácido valproico (riesgo de estatus epiléptico)",
        patient_title_template_es="{drug_a} anula rápidamente el efecto protector de tu Ácido valproico",
        patient_summary_template_es=(
            "Todos los antibióticos carbapenémicos ({drug_a}) reducen en 24–48 horas los niveles de ácido valproico hasta en 90 %, "
            "con riesgo alto de crisis convulsivas graves."
        ),
        clinical_detail_template_es=(
            "Efecto universal de clase carbapenémicos J01DH ({drug_a}: meropenem, ertapenem, imipenem, doripenem) sobre ácido valproico: "
            "inhibición irreversible de APEH impidiendo hidrólisis del glucurónido (FDA SPL §5/§7 · EMA EPAR). Subir dosis de valproato NO corrige la caída."
        ),
        management_template_es=(
            "Evitar la combinación: elegir antibiótico no carbapenémico si microbiología lo permite (p. ej. cefepima/pip-tazo), o si el carbapenémico "
            "es insustituible (shock séptico BLEE), coordinar cobertura antiepiléptica puente con Levetiracetam o Lacosamida junto a neurología."
        ),
        red_flag_symptoms_es=("crisis convulsivas o auras", "descompensación anímica aguda"),
        monitoring_labs_es=("Valproemia sérica y evaluación neurológica inmediata",),
        source="FDA SPL §5/§7 · EMA EPAR · IDSA AMR (Regla de clase Carbapenémicos J01DH × Valproato)",
    ),
    # 16. Strong CYP3A4 Inhibitors / Boosters x CYP3A4-Dependent Corticosteroids (fluticasone/budesonide/mometasone/triamcinolone)
    ClassProductDdiRule(
        rule_id="cls:strong_3a4i_x_cyp3a4_ics",
        class_a="strong_cyp3a4_inhibitor",
        class_b="cyp3a4_dependent_ics",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición potente CYP3A4 (acumulación sistémica de corticoide inhalado → Cushing / supresión suprarrenal)",),
        title_template_es="{drug_a} + {drug_b}: alto riesgo de síndrome de Cushing e insuficiencia suprarrenal (CYP3A4)",
        patient_title_template_es="{drug_a} hace que el corticoide {drug_b} se acumule demasiado en tu organismo",
        patient_summary_template_es=(
            "Aunque {drug_b} sea inhalado o nasal, {drug_a} bloquea su eliminación y puede provocar exceso de corticoide (Cushing) "
            "y supresión suprarrenal; suele preferirse Beclometasona."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inhibidor potente CYP3A4 ({drug_a}) sobre corticoide inhalado/nasal dependiente de CYP3A4 ({drug_b}: fluticasona, "
            "budesonida, mometasona, triamcinolona — FDA Paxlovid/Norvir SPL §7 · EMA EPAR · GINA). "
            "Cambiar fluticasona por budesonida o mometasona NO evita el choque; Beclometasona o Ciclesonida tienen mínima dependencia CYP3A4."
        ),
        management_template_es=(
            "Evitar {drug_b} durante la exposición a {drug_a}: valorar transición a Beclometasona inhalada/nasal (mínima metabolización CYP3A4) "
            "o confirmar ajuste con neumología/infectología."
        ),
        red_flag_symptoms_es=("cara redondeada o aumento rápido de peso", "debilidad muscular o fatiga intensa", "subida de glucosa o presión arterial"),
        monitoring_labs_es=("Cortisol matutino si exposición prolongada o síntomas de supresión suprarrenal",),
        source="FDA SPL §7 · EMA EPAR · GINA / DHHS HIV (Regla de clase Inhib. CYP3A4 fuerte × Corticoide CYP3A4)",
        symmetry_scope="pk_axis_gated",
    ),
    # 17. Sulfonylureas x CYP3A4/P-gp Macrolides (clarithromycin/erythromycin — azithromycin explicitly excluded)
    ClassProductDdiRule(
        rule_id="cls:macrolide_3a4_x_sulfonylurea",
        class_a="macrolide_cyp3a4_pgp",
        class_b="sulfonylurea",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición P-gp / OATP / CYP por macrólido (hipoglucemia grave hospitalaria por sulfonilurea)",),
        title_template_es="{drug_a} + {drug_b}: alto riesgo de hipoglucemia grave y prolongada",
        patient_title_template_es="{drug_a} junto a {drug_b} puede provocar bajadas graves de azúcar en sangre",
        patient_summary_template_es=(
            "{drug_a} frena la eliminación de {drug_b} y aumenta el riesgo de hipoglucemia intensa, sobre todo en adultos mayores o ERC; "
            "conviene preferir Azitromicina, Amoxicilina o Doxiciclina según la infección."
        ),
        clinical_detail_template_es=(
            "Efecto de clase macrólido inhibidor CYP3A4/P-gp ({drug_a}: claritromicina/eritromicina) sobre sulfonilureas ({drug_b}: "
            "glimepirida, glibenclamida, gliclazida, glipizida — FDA SPL §7 · AEMPS CIMA). "
            "Cambiar claritromicina por eritromicina NO evita la interacción; Azitromicina o Doxiciclina son alternativas sin inhibición P-gp/CYP."
        ),
        management_template_es=(
            "Preferir antibiótico sin inhibición P-gp/CYP (Azitromicina, Doxiciclina o Amoxicilina según foco) o valorar cambiar la sulfonilurea "
            "a iDPP-4 (Linagliptina/Sitagliptina) con monitoreo frecuente de glucemia capilar."
        ),
        red_flag_symptoms_es=("sudoración fría", "temblor o confusión súbita", "mareo o pérdida de conciencia"),
        monitoring_labs_es=("Glucemia capilar frecuente durante el ciclo antibiótico",),
        source="FDA Clarithromycin/Erythromycin SPL §7 · AEMPS CIMA (Regla de clase Macrólido CYP3A4/P-gp × Sulfonilurea)",
        symmetry_scope="pk_axis_gated",
    ),
    # 18. Sulfonylureas x CYP2C9 Inhibitors (fluconazole/voriconazole/miconazole/sulfamethoxazole)
    ClassProductDdiRule(
        rule_id="cls:cyp2c9_inhibitor_x_sulfonylurea",
        class_a="cyp2c9_inhibitor_su",
        class_b="sulfonylurea",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición CYP2C9 (acumulación de sulfonilurea → hipoglucemia grave refractaria)",),
        title_template_es="{drug_a} + {drug_b}: riesgo elevado de hipoglucemia grave (inhibición CYP2C9)",
        patient_title_template_es="{drug_a} puede potenciar demasiado {drug_b} y causar bajadas fuertes de azúcar",
        patient_summary_template_es=(
            "{drug_a} bloquea la enzima que elimina {drug_b}, elevando el riesgo de hipoglucemia grave durante y tras el tratamiento."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inhibidor CYP2C9 ({drug_a}) sobre sulfonilurea ({drug_b}: glibenclamida, glimepirida, gliclazida, glipizida — "
            "FDA SPL §7 · EMA EPAR): riesgo documentado de hipoglucemia severa hospitalaria."
        ),
        management_template_es=(
            "Monitorizar glucemia capilar de forma estrecha y valorar pausa/reducción temporal de {drug_b} o transición a iDPP-4 (Linagliptina/Sitagliptina) "
            "o antibiótico/antifúngico sin inhibición CYP2C9."
        ),
        red_flag_symptoms_es=("sudoración fría", "confusión o temblor", "mareo o debilidad súbita"),
        monitoring_labs_es=("Glucemia capilar frecuente",),
        source="FDA SPL §7 · EMA EPAR · ADA 2026 (Regla de clase Inhib. CYP2C9 × Sulfonilureas)",
    ),
    # 19. Penicillins (OAT1/OAT3 competition) x Methotrexate
    ClassProductDdiRule(
        rule_id="cls:penicillin_x_methotrexate",
        class_a="penicillin_oat3",
        class_b="methotrexate_systemic",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Competición de secreción tubular renal OAT1/OAT3 (acumulación tóxica de Metotrexato)",),
        title_template_es="{drug_a} + Metotrexato: riesgo de toxicidad hematológica/mucosa por retención renal",
        patient_title_template_es="{drug_a} puede dificultar que el riñón elimine el Metotrexato",
        patient_summary_template_es=(
            "Las penicilinas ({drug_a}) compiten con el metotrexato en el riñón y pueden hacer que se acumule; "
            "no basta cambiar a otra penicilina, requiere vigilancia estrecha o antibiótico de otra clase."
        ),
        clinical_detail_template_es=(
            "Efecto de clase penicilinas J01C ({drug_a}: amoxicilina, ampicilina, cloxacilina, flucloxacilina, dicloxacilina, pip-tazo, penicilina G/V) "
            "sobre metotrexato: reducción de secreción tubular renal vía OAT1/OAT3 con reportes de pancitopenia y mucositis grave (FDA MTX SPL §7 · AEMPS CIMA)."
        ),
        management_template_es=(
            "Valorar antibiótico de clase distinta a penicilinas según foco (p. ej. cefalosporina o macrólido/doxiciclina si procede; evitar cotrimoxazol), "
            "o monitorizar hemograma y creatinina estrechamente valorando pausa temporal de metotrexato con el prescriptor."
        ),
        red_flag_symptoms_es=("úlceras en la boca", "fiebre o escalofríos", "hematomas o sangrados inusuales"),
        monitoring_labs_es=("Hemograma completo (leucocitos/plaquetas)", "Creatinina / TFGe"),
        source="FDA Methotrexate SPL §7 · EMA EPAR · AEMPS CIMA (Regla de clase Penicilinas × Metotrexato)",
    ),
    # 20. Central D2 Antagonists x Levodopa / D2 Agonists
    ClassProductDdiRule(
        rule_id="cls:central_d2_antagonist_x_levodopa",
        class_a="central_d2_antagonist",
        class_b="levodopa_or_d2_agonist",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Antagonismo dopaminérgico D2 nigroestriatal directo (crisis acinética / parkinsonismo grave)",),
        title_template_es="CONTRAINDICADO EN PARKINSON: {drug_a} bloquea el efecto de {drug_b} (empeoramiento motor grave)",
        patient_title_template_es="{drug_a} anula el efecto de {drug_b} y puede empeorar gravemente la rigidez o el temblor",
        patient_summary_template_es=(
            "{drug_a} bloquea los receptores de dopamina en el cerebro y contrarresta directamente a {drug_b}; "
            "en Parkinson se prefieren alternativas sin bloqueo D2 central (Quetiapina/Clozapina o Domperidona/Ondansetrón según síntoma)."
        ),
        clinical_detail_template_es=(
            "Efecto de clase antagonista dopaminérgico D2 central ({drug_a}) frente a terapia dopaminérgica ({drug_b}): pérdida de eficacia "
            "antiparkinsoniana, rigidez grave, disfagia y riesgo de crisis acinética (NICE NG71 · MDS-ES · FDA SPL §5/§7)."
        ),
        management_template_es=(
            "Evitar {drug_a}: para psicosis/agitación en Parkinson valorar Quetiapina a dosis baja o Clozapina supervisada (NICE NG71); "
            "para náuseas valorar Ondansetrón o Domperidona (si QTc normal) en lugar de metoclopramida/cinitaprida."
        ),
        red_flag_symptoms_es=("rigidez muscular intensa o imposibilidad de moverse", "empeoramiento brusco del temblor", "dificultad para tragar o fiebre"),
        monitoring_labs_es=("Evaluación motora extrapiramidal", "ECG (QTc) si antipsicótico alternativo"),
        source="NICE NG71 · MDS-ES · FDA SPL §5/§7 (Regla de clase Anti-D2 central × Dopaminérgicos)",
    ),
    # 21. Thyroid Hormones x Strong UGT/CYP Inducers
    ClassProductDdiRule(
        rule_id="cls:ugt_inducer_x_thyroid",
        class_a="strong_ugt_inducer_t4",
        class_b="thyroid_hormone",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inducción hepática UGT/CYP (aceleración de depuración de T4/T3 → hipotiroidismo descompensado)",),
        title_template_es="{drug_a} acelera el metabolismo de {drug_b} (riesgo de hipotiroidismo / TSH elevada)",
        patient_title_template_es="{drug_a} puede reducir el efecto de tu hormona tiroidea {drug_b}",
        patient_summary_template_es=(
            "{drug_a} hace que el hígado elimine más rápido {drug_b}; suele requerir control de TSH y ajuste de dosis o alternativa no inductora."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inductor enzimático potente ({drug_a}) sobre hormonas tiroideas ({drug_b}: levotiroxina/liotironina): "
            "induce glucuronidación UGT y deiodinación de T4, reduciendo T4 libre y elevando TSH (FDA Synthroid SPL §7 · ATA Guidelines)."
        ),
        management_template_es=(
            "Controlar TSH y T4 libre a las 4–6 semanas tras iniciar o retirar {drug_a} para ajustar {drug_b}; en epilepsia valorar antiepiléptico "
            "no inductor (Levetiracetam o Lacosamida)."
        ),
        red_flag_symptoms_es=("cansancio marcado", "intolerancia al frío", "aumento de peso o bradicardia"),
        monitoring_labs_es=("TSH y T4 libre a las 4–6 semanas",),
        source="FDA Synthroid SPL §7 · ATA Hypothyroidism Guidelines · AEMPS CIMA (Regla de clase Inductores UGT × T4/T3)",
    ),
    # 22. Irreversible MAOIs / Linezolid x Bupropion & Stimulants
    ClassProductDdiRule(
        rule_id="cls:maoi_x_bupropion_stimulant",
        class_a="maoi_irreversible",
        class_b="bupropion_or_stimulant",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Inhibición MAO + exceso catecolaminérgico/dopaminérgico (CONTRAINDICADO — crisis hipertensiva y convulsiones)",),
        title_template_es="CONTRAINDICADO: {drug_a} + {drug_b} (riesgo de crisis hipertensiva aguda y convulsiones)",
        patient_title_template_es="NO COMBINAR: {drug_a} junto a {drug_b} puede provocar una subida peligrosa de presión o convulsiones",
        patient_summary_template_es=(
            "Combinar un IMAO ({drug_a}) con {drug_b} eleva bruscamente la noradrenalina y dopamina, con riesgo de crisis hipertensiva grave."
        ),
        clinical_detail_template_es=(
            "Contraindicación de clase (FDA Boxed / SPL §4 · EMA EPAR): coadministración de IMAO irreversible/linezolid ({drug_a}) con {drug_b} "
            "exige período de lavado ≥14 días. Cambiar un IMAO por otro (p. ej. tranilcipromina → fenelzina) mantiene la contraindicación."
        ),
        management_template_es=(
            "CONTRAINDICADO: no coadministrar {drug_a} con {drug_b} (respetar lavado ≥14 días). Consultar alternativas sin inhibición MAO con psiquiatría/infectología."
        ),
        red_flag_symptoms_es=("dolor de cabeza explosivo o subida brusca de presión", "rigidez de cuello o palpitaciones", "convulsiones o agitación extrema"),
        monitoring_labs_es=("Presión arterial y vigilancia neurológica si exposición reciente",),
        source="FDA Boxed / SPL §4 · EMA EPAR (Regla de clase IMAO × Bupropión/Estimulantes)",
    ),
    # 23. AChE Inhibitors x Strong CNS Anticholinergics
    ClassProductDdiRule(
        rule_id="cls:achei_x_strong_anticholinergic",
        class_a="ache_inhibitor",
        class_b="strong_anticholinergic_cns",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Antagonismo colinérgico muscarínico directo (anula eficacia en demencia y precipita delirio)",),
        title_template_es="{drug_b} contrarresta el efecto de {drug_a} (riesgo de delirio y deterioro cognitivo)",
        patient_title_template_es="{drug_b} anula el beneficio para la memoria de {drug_a} y puede causar confusión",
        patient_summary_template_es=(
            "{drug_a} aumenta la acetilcolina para apoyar la memoria, mientras {drug_b} la bloquea directamente; combinarlos resta beneficio y favorece confusión."
        ),
        clinical_detail_template_es=(
            "Efecto de clase inhibidor de acetilcolinesterasa ({drug_a}: donepezilo, rivastigmina, galantamina) + anticolinérgico potente ({drug_b}): "
            "antagonismo farmacodinámico directo y alto riesgo de delirio/caídas en adultos mayores (NICE NG97 · FDA SPL §7). "
            "Cambiar a otro inhibidor AChE NO resuelve el choque: sustituir el anticolinérgico ({drug_b})."
        ),
        management_template_es=(
            "Retirar o sustituir {drug_b} por alternativa sin carga anticolinérgica (p. ej. Sertralina/Duloxetina/Gabapentina en dolor/ánimo, "
            "Mirabegrón en vejiga hiperactiva, Loratadina/Cetirizina en alergia)."
        ),
        red_flag_symptoms_es=("confusión aguda o desorientación", "empeoramiento de memoria", "boca muy seca, retención urinaria o caídas"),
        monitoring_labs_es=("Evaluación cognitiva / escala de carga anticolinérgica (ACB)",),
        source="NICE NG97 Demencia · FDA SPL §7 · EMA EPAR (Regla de clase Inhib. AChE × Anticolinérgicos)",
    ),
    # 24. DOACs (P-gp dependent) x Strong P-gp/CYP3A4 Inducers
    ClassProductDdiRule(
        rule_id="cls:doac_x_strong_pgp_inducer",
        class_a="doac_pgp",
        class_b="strong_pgp_cyp3a4_inducer",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inducción potente P-gp / CYP3A4 (pérdida de eficacia anticoagulante y riesgo tromboembólico)",),
        title_template_es="CONTRAINDICADO / EVITAR: {drug_b} reduce drásticamente el efecto de {drug_a} (riesgo de trombosis/ACV)",
        patient_title_template_es="{drug_b} hace que tu anticoagulante {drug_a} pierda su efecto protector",
        patient_summary_template_es=(
            "{drug_b} acelera la eliminación de {drug_a}, dejando al paciente desprotegido frente a coágulos o embolias; "
            "todos los anticoagulantes orales directos comparten sensibilidad a inductores potentes P-gp."
        ),
        clinical_detail_template_es=(
            "Efecto de clase DOAC ({drug_a}: apixabán, rivaroxabán, edoxabán, dabigatrán) + inductor potente P-gp/CYP3A4 ({drug_b}: "
            "rifampicina, carbamazepina, fenitoína, fenobarbital, enzalutamida, apalutamida, hierba de San Juan — FDA SPL §7 · EMA EPAR · ESC 2024). "
            "Cambiar apixabán por dabigatrán o edoxabán NO resuelve la inducción de P-gp."
        ),
        management_template_es=(
            "Evitar la combinación: sustituir {drug_b} por alternativa no inductora (p. ej. Levetiracetam/Lacosamida en epilepsia) "
            "o valorar puente a HBPM (Enoxaparina) o AVK con monitorización estrecha de INR."
        ),
        red_flag_symptoms_es=("hinchazón o dolor en una pierna", "falta de aire súbita", "debilidad facial o dificultad para hablar"),
        monitoring_labs_es=("Evaluación hematológica/cardiológica para cambio de esquema",),
        source="FDA SPL §7 · EMA EPAR · Guías ESC FA 2024 (Regla de clase DOAC × Inductores P-gp/CYP3A4)",
    ),
    # 25. Statins (all C10AA incl. lovastatin & pitavastatin) x Colchicine
    ClassProductDdiRule(
        rule_id="cls:statin_x_colchicine",
        class_a="statin_class",
        class_b="colchicine",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("Miotoxicidad aditiva y competición CYP3A4/P-gp/OATP1B1 (riesgo de rabdomiólisis)",),
        title_template_es="{drug_a} + Colchicina: riesgo aumentado de miopatía y rabdomiólisis",
        patient_title_template_es="Vigilar dolor muscular al combinar {drug_a} con Colchicina",
        patient_summary_template_es=(
            "Tanto las estatinas ({drug_a}) como la colchicina pueden irritar el músculo; juntas aumentan el riesgo de dolor muscular intenso o rabdomiólisis, "
            "especialmente en adultos mayores o enfermedad renal."
        ),
        clinical_detail_template_es=(
            "Efecto de clase estatina C10AA ({drug_a}) + colchicina: miotoxicidad aditiva (potenciada por CYP3A4/P-gp en simvastatina/lovastatina/atorvastatina "
            "y OATP1B1/PD en rosuvastatina/pitavastatina/pravastatina — FDA Colcrys SPL §7 · EMA EPAR). En gota aguda valorar alternativas no-colchicina si ERC o miopatía."
        ),
        management_template_es=(
            "Vigilar síntomas musculares y CK basal/ante mialgias; preferir estatinas de menor interacción CYP3A4 (Pravastatina/Fluvastatina o Rosuvastatina a dosis baja) "
            "y limitar dosis/duración de colchicina especialmente si TFGe <60 mL/min."
        ),
        red_flag_symptoms_es=("dolor, calambres o debilidad muscular intensa", "orina oscura color té o cola"),
        monitoring_labs_es=("Creatinquinasa (CK) si aparecen mialgias", "Creatinina / TFGe"),
        source="FDA Colcrys SPL §7 · EMA EPAR · ACR Gout (Regla de clase Estatinas × Colchicina)",
    ),
    # 26. v2.46.0: Betahistine (H1 agonist) x H1 Antihistamines (direct receptor antagonism)
    ClassProductDdiRule(
        rule_id="cls:betahistine_x_h1_antihistamine",
        class_a="betahistine_h1_agonist",
        class_b="h1_antihistamine_all",
        severity="moderate",
        mechanism_type="PD",
        shared_pathways=("Antagonismo farmacodinámico directo sobre el receptor H1 (pérdida mutua de eficacia)",),
        title_template_es="Betahistina + {drug_b}: antagonismo directo H1 (anulación mutua de eficacia)",
        patient_title_template_es="{drug_b} bloquea el efecto de Betahistina para el vértigo",
        patient_summary_template_es=(
            "Betahistina actúa estimulando los receptores de histamina H1 y {drug_b} los bloquea, por lo que al tomarse juntos se restan eficacia."
        ),
        clinical_detail_template_es=(
            "Antagonismo farmacodinámico directo (AEMPS Betaserc SmPC §4.5): betahistina es análogo de histamina (agonista H1 / antagonista H3) "
            "y los antihistamínicos H1 ({drug_b}) reducen su eficacia antivertiginosa."
        ),
        management_template_es=(
            "Evitar la asociación simultánea: si se requiere control alérgico nasal con Betahistina activa, priorizar corticoide intranasal o lavado salino."
        ),
        red_flag_symptoms_es=("reaparición o persistencia de vértigo rotatorio",),
        monitoring_labs_es=("Evaluar eficacia clínica del control vertiginoso"),
        source="AEMPS CIMA Betahistina SmPC §4.5 · EMA EPAR",
    ),
    # 27. v2.46.0: Strong CYP3A4 Inhibitors x CGRP Gepants (Rimegepant / Ubrogepant)
    ClassProductDdiRule(
        rule_id="cls:strong_3a4i_x_gepant",
        class_a="strong_cyp3a4_inhibitor",
        class_b="cgrp_gepant_cyp3a4",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Inhibición potente CYP3A4/P-gp (aumento 4–9× del AUC del gepante)",),
        title_template_es="CONTRAINDICADO / EVITAR: {drug_a} eleva drásticamente los niveles de {drug_b} (CYP3A4)",
        patient_title_template_es="{drug_a} impide que tu cuerpo elimine adecuadamente {drug_b}",
        patient_summary_template_es=(
            "{drug_a} bloquea la enzima CYP3A4 necesaria para eliminar {drug_b}, acumulando demasiado medicamento antimigrañoso."
        ),
        clinical_detail_template_es=(
            "FDA Nurtec/Ubrelvy SPL §4/§7 · EMA Vydura EPAR: los inhibidores potentes de CYP3A4 ({drug_a}) multiplican la exposición de rimegepant/ubrogepant "
            "(contraindicado en Ubrogepant; evitar en Rimegepant)."
        ),
        management_template_es=(
            "Evitar la coadministración de {drug_b} durante el tratamiento con {drug_a}: considerar Lasmiditán (no sustrato CYP3A4), analgésico no-AINE o cambiar el inhibidor CYP3A4."
        ),
        red_flag_symptoms_es=("náuseas intensas, somnolencia marcada o malestar persistente",),
        monitoring_labs_es=("Evaluar alternativa antimigrañosa libre de CYP3A4"),
        source="FDA Nurtec/Ubrelvy SPL §4/§7 · EMA Vydura EPAR",
        symmetry_scope="pk_axis_gated",
    ),
    # 28. v2.46.0: Lasmiditan x Bradycardia / AV-node agents (FDA Reyvow SPL §5.4)
    ClassProductDdiRule(
        rule_id="cls:lasmiditan_x_bradycardia_agent",
        class_a="lasmiditan_ditan",
        class_b="bradycardia_av_agent",
        severity="moderate",
        mechanism_type="PD",
        shared_pathways=("Efecto cronotrópico negativo aditivo (descenso de frecuencia cardíaca)",),
        title_template_es="Lasmiditán + {drug_b}: riesgo aditivo de bradicardia",
        patient_title_template_es="Vigilar pulso lento o mareo al combinar Lasmiditán con {drug_b}",
        patient_summary_template_es=(
            "Lasmiditán puede reducir la frecuencia cardíaca, efecto que se suma al de {drug_b}."
        ),
        clinical_detail_template_es=(
            "FDA Reyvow SPL §5.4/§7: lasmiditán produce reducciones medias de 5–10 lpm de la frecuencia cardíaca que se potencian con "
            "betabloqueadores, verapamilo, diltiazem, ivabradina o digoxina."
        ),
        management_template_es=(
            "Vigilar frecuencia cardíaca y síntomas de mareo/presíncope; evitar en bradicardia basal sintomática o bloqueo AV avanzado."
        ),
        red_flag_symptoms_es=("pulso muy lento, mareo intenso o desmayo",),
        monitoring_labs_es=("Control clínico de frecuencia cardíaca"),
        source="FDA Reyvow SPL §5.4 · EMA Rayvow EPAR",
    ),
)


@lru_cache(maxsize=1)
def _build_pair_rule_lookup() -> dict[tuple[str, str], tuple[ClassProductDdiRule, str, str]]:
    """Precompile `(min_inn, max_inn) -> (rule, inn_in_class_a, inn_in_class_b)` for O(1) runtime lookup."""
    lookup: dict[tuple[str, str], tuple[ClassProductDdiRule, str, str]] = {}
    sev_rank = {"major": 3, "moderate": 2, "minor": 1}
    for rule in CLASS_PRODUCT_DDI_RULES:
        mem_a = get_ddi_class_members(rule.class_a) - rule.exceptions_a
        mem_b = get_ddi_class_members(rule.class_b) - rule.exceptions_b
        for a in mem_a:
            for b in mem_b:
                if a == b:
                    continue
                key = (a, b) if a < b else (b, a)
                prev = lookup.get(key)
                if prev is None or sev_rank[rule.severity] > sev_rank[prev[0].severity]:
                    lookup[key] = (rule, a, b)
    return lookup


def find_class_product_ddi(drug_a_en: str, drug_b_en: str) -> tuple[ClassProductDdiRule, str, str] | None:
    """O(1) lookup returning `(rule, inn_matching_class_a, inn_matching_class_b)` if pair falls in a ClassProductDdiRule."""
    a = (drug_a_en or "").strip().lower()
    b = (drug_b_en or "").strip().lower()
    if not a or not b or a == b:
        return None
    key = (a, b) if a < b else (b, a)
    return _build_pair_rule_lookup().get(key)


def get_causal_ddi_class_for_drug_against_partner(drug_en: str, partner_en: str) -> tuple[str, frozenset[str]] | None:
    """Defense-in-depth helper for optimizer: returns `(rule_id, same_causal_class_inns)` if `(drug, partner)` matches a rule."""
    hit = find_class_product_ddi(drug_en, partner_en)
    if hit is None:
        return None
    rule, inn_a, inn_b = hit
    d_low = (drug_en or "").strip().lower()
    if d_low == inn_a:
        return rule.rule_id, (get_ddi_class_members(rule.class_a) - rule.exceptions_a)
    if d_low == inn_b:
        return rule.rule_id, (get_ddi_class_members(rule.class_b) - rule.exceptions_b)
    return None
