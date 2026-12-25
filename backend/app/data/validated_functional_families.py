"""Validated Functional Families, Cross-Family Bridges & Signed Target Conservation (Ola 3 · v2.35.0).

Implements the 5-dimensional orthogonal contract for Level-2 Fallback (`Familia Funcional Validada
× Disponibilidad Local`) so absurd substitutions are impossible by construction:
1. `therapeutic_entity_role == "standalone_active"` strictly required (blocks adjuvants, boosters,
   coformulated halves, antidotes, electrolytes, and non-standalone enablers).
2. Atomic `ValidatedFunctionalFamily` catalog separating OR-interchangeable substitutes from
   AND-complementary pillars (destroying flat dangerous buckets).
3. Explicit `AllowedCrossFamilyBridge` edges guarded by `required_conditions` & `forbidden_conditions`
   (e.g. MRA -> alpha-blocker/vasodilator permitted ONLY in resistant HTN, FORBIDDEN in HFrEF and
   cirrhotic ascites; VKA -> DOAC FORBIDDEN in mechanical heart valve; PPI -> H2RA FORBIDDEN in LA C/D).
4. Signed target-vector conservation `tau_cons(cand, src) >= 0.60`:
   computes `cos_+(t_cand, t_src)` and strictly rejects agonist <-> antagonist sign flips (`dot < 0`).
5. Route × care-setting compatibility enforced upstream via `local_availability.py`.

GOVERNANCE:
- 100% Clean-Room, No-SaMD & 0% PHI.
- Every INN in `VALIDATED_FUNCTIONAL_FAMILIES` exists in `DRUG_BY_INN_EN` (0 orphans).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from app.data.condition_catalog import check_hard_disease_contraindication
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS
from app.data.mechanistic_tensor import SAFE_HOMOGENEOUS_ATC4, infer_mechanistic_tensor
from app.schemas import ClinicalConditionCode

TAU_CONS_MIN_THRESHOLD: float = 0.60


@dataclass(frozen=True)
class ValidatedFunctionalFamily:
    """Atomic OR-interchangeable pharmacological family (NEVER mixes AND-complementary pillars)."""

    family_id: str
    label_es: str
    mechanism_summary_es: str
    members: frozenset[str]
    primary_clinical_domain_es: str


@dataclass(frozen=True)
class AllowedCrossFamilyBridge:
    """Explicit condition-guarded bridge between two ValidatedFunctionalFamilies."""

    from_family_id: str
    to_family_id: str
    tau_base: float  # Must be >= 0.60
    rationale_es: str
    required_conditions: frozenset[ClinicalConditionCode] = frozenset()
    forbidden_conditions: frozenset[ClinicalConditionCode] = frozenset()


@dataclass(frozen=True)
class TargetConservationResult:
    """Deterministic conservation evaluation between a candidate INN and source INN."""

    candidate_inn_en: str
    source_inn_en: str
    accepted: bool
    tau_cons: float
    conservation_band_es: str  # Categorical No-SaMD label (never opaque 0-100 score)
    family_id: str
    family_label_es: str
    is_cross_family_bridge: bool
    bridge_rationale_es: str | None = None
    rejection_reason_es: str | None = None


VALIDATED_FUNCTIONAL_FAMILIES: tuple[ValidatedFunctionalFamily, ...] = (
    # --- Cardiovascular: Antihypertensives & Heart Failure (strictly separated OR families!) ---
    ValidatedFunctionalFamily(
        family_id="fam:raas_arb",
        label_es="Antagonistas del receptor AT1 de angiotensina II (ARA-II)",
        mechanism_summary_es="Bloqueo selectivo AT1 (control de PA y protección renal sin bradicinina).",
        members=frozenset({"losartan", "valsartan", "candesartan", "telmisartan", "irbesartan", "olmesartan"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:raas_acei",
        label_es="Inhibidores de la ECA (IECA)",
        mechanism_summary_es="Inhibición de enzima convertidora de angiotensina.",
        members=frozenset({"enalapril", "ramipril", "lisinopril", "perindopril", "captopril"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ccb_dhp",
        label_es="Calcioantagonistas dihidropiridínicos (vasodilatación arterial · neutros en K+)",
        mechanism_summary_es="Bloqueo canales L de calcio vascular periférico sin retención de potasio ni litio.",
        members=frozenset({"amlodipine", "nifedipine", "felodipine", "lercanidipine"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ccb_non_dhp",
        label_es="Calcioantagonistas no dihidropiridínicos (control de frecuencia AV)",
        mechanism_summary_es="Bloqueo canales L en nodo SA/AV (evitar en IC-FEr).",
        members=frozenset({"diltiazem", "verapamil"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:bb_hfref_evidence",
        label_es="Betabloqueadores con evidencia en IC-FEr y control de frecuencia",
        mechanism_summary_es="Antagonismo beta-1 adrenérgico (bisoprolol/metoprolol/carvedilol/nebivolol).",
        members=frozenset({"bisoprolol", "metoprolol", "carvedilol", "nebivolol"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:bb_nonselective_portal",
        label_es="Betabloqueadores no selectivos (profilaxis hipertensión portal / migraña)",
        mechanism_summary_es="Antagonismo beta-1 y beta-2 esplácnico (propranolol/carvedilol/nadolol).",
        members=frozenset({"propranolol", "carvedilol", "nadolol"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:htn_gestational",
        label_es="Antihipertensivos de referencia en gestación y lactancia",
        mechanism_summary_es="Perfil de seguridad gestacional establecido (labetalol, nifedipino, metildopa).",
        members=frozenset({"labetalol", "methyldopa", "nifedipine"}),
        primary_clinical_domain_es="Obstetricia / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:diuretic_thiazide",
        label_es="Diuréticos tiazídicos y afines",
        mechanism_summary_es="Inhibición cotransportador Na+/Cl- en túbulo contorneado distal.",
        members=frozenset({"hydrochlorothiazide", "chlorthalidone", "indapamide"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:diuretic_loop",
        label_es="Diuréticos de asa (decongestión y excreción de K+)",
        mechanism_summary_es="Inhibición NKCC2 en rama ascendente gruesa de Henle.",
        members=frozenset({"furosemide", "torasemide", "bumetanide"}),
        primary_clinical_domain_es="Cardiovascular / Renal",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:diuretic_mra",
        label_es="Antagonistas del receptor mineralocorticoide (ARM)",
        mechanism_summary_es="Antagonismo de aldosterona (ahorrador de potasio; pilar en IC-FEr y ascitis).",
        members=frozenset({"spironolactone", "eplerenone"}),
        primary_clinical_domain_es="Cardiovascular / Hepático",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:alpha_blocker_htn",
        label_es="Bloqueadores alfa-1 adrenérgicos (HTA resistente sin hiperkalemia)",
        mechanism_summary_es="Antagonismo selectivo alfa-1 periférico (no pilar de IC-FEr ni ascitis).",
        members=frozenset({"doxazosin", "prazosin"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:vasodilator_htn_adjunct",
        label_es="Vasodilatadores / simpaticolíticos centrales coadyuvantes en HTA",
        mechanism_summary_es="Reducción de resistencia periférica neutra en potasio (evitar en cirrosis hipotensa).",
        members=frozenset({"hydralazine", "clonidine", "moxonidine"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    # --- Antithrombotics (strictly separating VKA, Xa DOAC, IIa DOAC, P2Y12) ---
    ValidatedFunctionalFamily(
        family_id="fam:oac_doac_xa",
        label_es="Anticoagulantes orales directos inhibidores del factor Xa (ACOD Xa)",
        mechanism_summary_es="Inhibición directa selectiva del factor Xa (no aptos en válvula protésica mecánica).",
        members=frozenset({"apixaban", "rivaroxaban", "edoxaban"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oac_doac_iia",
        label_es="Anticoagulante oral directo inhibidor de trombina (IIa)",
        mechanism_summary_es="Inhibición directa de factor IIa (alta dependencia renal; no en válvula mecánica).",
        members=frozenset({"dabigatran"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oac_vka",
        label_es="Antagonistas de la vitamina K (AVK)",
        mechanism_summary_es="Inhibición VKORC1 (única clase oral en válvula protésica mecánica).",
        members=frozenset({"warfarin", "acenocoumarol"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antiplatelet_p2y12",
        label_es="Antiagregantes inhibidores del receptor P2Y12",
        mechanism_summary_es="Inhibición plaquetaria P2Y12 (clopidogrel depende de CYP2C19; ticagrelor/prasugrel no).",
        members=frozenset({"clopidogrel", "ticagrelor", "prasugrel"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    # --- Lipids ---
    ValidatedFunctionalFamily(
        family_id="fam:statin_non_3a4",
        label_es="Estatinas independientes de CYP3A4 (bajo riesgo de cruce metabólico)",
        mechanism_summary_es="Inhibición HMG-CoA reductasa sin dependencia primaria de CYP3A4 (fluvastatina es de elección a dosis acotada con ciclosporina).",
        members=frozenset({"rosuvastatin", "pravastatin", "pitavastatin", "fluvastatin"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:statin_3a4",
        label_es="Estatinas metabolizadas por CYP3A4",
        mechanism_summary_es="Inhibición HMG-CoA reductasa sustrato CYP3A4.",
        members=frozenset({"atorvastatin", "simvastatin"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:lipid_absorption_inhibitor",
        label_es="Hipolipemiantes LDL no estatinas (ezetimiba / ácido bempedoico)",
        mechanism_summary_es="Descenso LDL sin miopatía dependiente de CYP3A4.",
        members=frozenset({"ezetimibe", "bempedoic acid"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:lipid_pcsk9",
        label_es="Inhibidores PCSK9 / siRNA anti-LDL (sin interacciones CYP450)",
        mechanism_summary_es="Descenso potente de LDL subcutáneo sin interacción CYP ni OATP1B1 (evolocumab, alirocumab, inclisirán).",
        members=frozenset({"evolocumab", "alirocumab", "inclisiran"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    # --- Acid suppression & GI ---
    ValidatedFunctionalFamily(
        family_id="fam:ppi_low_cyp2c19",
        label_es="IBP con mínima inhibición de CYP2C19",
        mechanism_summary_es="Inhibición irreversible H+/K+-ATPasa gástrica con baja interacción CYP2C19.",
        members=frozenset({"pantoprazole", "rabeprazole"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ppi_strong_cyp2c19",
        label_es="IBP con inhibición moderada/fuerte de CYP2C19",
        mechanism_summary_es="Inhibición H+/K+-ATPasa gástrica con inhibición significativa de CYP2C19.",
        members=frozenset({"omeprazole", "esomeprazole", "lansoprazole", "dexlansoprazole"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:pcab",
        label_es="Bloqueadores ácidos competitivos de potasio (P-CAB)",
        mechanism_summary_es="Bloqueo reversible competitivo del sitio K+ de H+/K+-ATPasa.",
        members=frozenset({"vonoprazan", "fexuprazan", "tegoprazan"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:h2ra",
        label_es="Antagonistas del receptor H2 de histamina",
        mechanism_summary_es="Supresión ácida parcial (no equivalente a IBP en esofagitis LA C/D ni sangrado mayor).",
        members=frozenset({"famotidine"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:gi_mucosal_barrier",
        label_es="Citoprotectores / antiácidos y barreras físicas antirreflujo",
        mechanism_summary_es="Acción tópica intraluminal sin inhibición CYP ni bloqueo ácido prolongado (separar ≥2 h de cationes; vigilar Na+ en IC/cirrosis).",
        members=frozenset({"sucralfate", "almagate", "sodium alginate"}),
        primary_clinical_domain_es="Digestivo",
    ),
    # --- Glycemic Control ---
    ValidatedFunctionalFamily(
        family_id="fam:dm2_biguanide",
        label_es="Biguanidas (sensibilizador insulínico oral · evitar en TFGe <30 / acidosis / NPO)",
        mechanism_summary_es="Reducción de gluconeogénesis hepática (metformina).",
        members=frozenset({"metformin"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_sglt2i",
        label_es="Inhibidores SGLT2 (glucosúricos cardioprotectores/nefroprotectores)",
        mechanism_summary_es="Inhibición SGLT2 proximal (pausar en NPO/cirugía/CAD euglucémica).",
        members=frozenset({"empagliflozin", "dapagliflozin", "canagliflozin"}),
        primary_clinical_domain_es="Endocrinología / Renal",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_dpp4",
        label_es="Inhibidores DPP-4 (incretínicos orales de bajo riesgo hipoglucémico)",
        mechanism_summary_es="Inhibición DPP-4 (linagliptina sin ajuste en ERC grave/HD).",
        members=frozenset({"linagliptin", "sitagliptin", "vildagliptin"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_glp1",
        label_es="Agonistas del receptor GLP-1 / GIP",
        mechanism_summary_es="Efecto incretínico con enlentecimiento del vaciado gástrico.",
        members=frozenset({"semaglutide", "dulaglutide", "liraglutide", "tirzepatide"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_basal_insulin",
        label_es="Insulinas basales (puente hospitalario / NPO / ERC grave)",
        mechanism_summary_es="Control glucémico directo sin acidosis láctica ni cetosis por SGLT2i.",
        members=frozenset({"insulin glargine", "insulin isophane", "insulin degludec"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_sulfonylurea",
        label_es="Sulfonilureas (secretagogos de insulina)",
        mechanism_summary_es="Bloqueo canal K-ATP pancreático (vigilar hipoglucemia en ERC/mayor).",
        members=frozenset({"gliclazide", "glimepiride", "glibenclamide"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_tzd",
        label_es="Tiazolidinedionas (sensibilizador PPAR-γ · contraindicadas en IC-FEr)",
        mechanism_summary_es="Agonismo PPAR-γ con retención hidrosalina (pioglitazona · Clase III daño en IC-FEr).",
        members=frozenset({"pioglitazone"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_meglitinide",
        label_es="Meglitinidas prandiales (repaglinida · evitar con gemfibrozilo)",
        mechanism_summary_es="Secretagogo prandial rápido de eliminación hepática (repaglinida).",
        members=frozenset({"repaglinide"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    # --- Neurology & Psychiatry ---
    ValidatedFunctionalFamily(
        family_id="fam:asm_non_inducer_iv",
        label_es="Antiepilépticos no inductores con carga rápida IV (SV2A / sodio lento)",
        mechanism_summary_es="Control antiepiléptico libre de inducción CYP y sin choque con carbapenémicos.",
        members=frozenset({"levetiracetam", "lacosamide", "brivaracetam"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:asm_broad_oral",
        label_es="Antiepilépticos orales de amplio espectro",
        mechanism_summary_es="Control de crisis generalizadas/focales (valproato choca con carbapenémicos; lamotrigina requiere titulación lenta).",
        members=frozenset({"valproic acid", "lamotrigine", "topiramate", "zonisamide"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:asm_sodium_inducer",
        label_es="Antiepilépticos bloqueadores de sodio inductores enzimáticos",
        mechanism_summary_es="Bloqueo canales de sodio con fuerte inducción CYP3A4/UGT.",
        members=frozenset({"carbamazepine", "oxcarbazepine", "phenytoin"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ssri_low_ddi",
        label_es="ISRS con bajo potencial de inhibición CYP",
        mechanism_summary_es="Inhibición selectiva SERT (sertralina/escitalopram; vigilar QTc en citalopram/escitalopram).",
        members=frozenset({"sertraline", "escitalopram", "citalopram"}),
        primary_clinical_domain_es="Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ssri_cyp2d6",
        label_es="ISRS inhibidores potentes de CYP2D6",
        mechanism_summary_es="Inhibición SERT con inhibición fuerte CYP2D6 (fenoconversión).",
        members=frozenset({"fluoxetine", "paroxetine"}),
        primary_clinical_domain_es="Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:snri",
        label_es="IRSN (depresión, ansiedad y dolor neuropático)",
        mechanism_summary_es="Inhibición dual SERT/NET (menor carga anticolinérgica que tricíclicos).",
        members=frozenset({"venlafaxine", "desvenlafaxine", "duloxetine"}),
        primary_clinical_domain_es="Psiquiatría / Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antidepressant_atypical",
        label_es="Antidepresivos atípicos / multimodales",
        mechanism_summary_es="Modulación monoaminérgica alternativa (mirtazapina/bupropión/vortioxetina/trazodona).",
        members=frozenset({"mirtazapine", "bupropion", "vortioxetine", "trazodone"}),
        primary_clinical_domain_es="Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:tca_neuropathic",
        label_es="Antidepresivos tricíclicos (alta carga anticolinérgica / CYP2C19-2D6)",
        mechanism_summary_es="Inhibición recaptación monoaminas con bloqueo M1/H1/alfa-1.",
        members=frozenset({"amitriptyline", "nortriptyline"}),
        primary_clinical_domain_es="Neurología / Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:neuropathic_gabapentinoid",
        label_es="Gabapentinoides (dolor neuropático · ajuste renal)",
        mechanism_summary_es="Modulación subunidad alfa-2-delta sin metabolismo CYP450.",
        members=frozenset({"gabapentin", "pregabalin"}),
        primary_clinical_domain_es="Neurología / Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antipsychotic_atypical",
        label_es="Antipsicóticos atípicos (vigilar QTc y perfil metabólico)",
        mechanism_summary_es="Antagonismo D2/5-HT2A con perfiles diferenciados de QTc y sedación.",
        members=frozenset({"aripiprazole", "olanzapine", "risperidone", "quetiapine"}),
        primary_clinical_domain_es="Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antipsychotic_typical_d2",
        label_es="Antipsicóticos típicos de alto bloqueo D2 (evitar en Parkinson / QT largo)",
        mechanism_summary_es="Antagonismo D2 nigroestriatal potente (haloperidol, clorpromazina, levomepromazina).",
        members=frozenset({"haloperidol", "chlorpromazine", "levomepromazine", "fluphenazine"}),
        primary_clinical_domain_es="Psiquiatría / Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:parkinson_adjunct_nmda",
        label_es="Adyuvantes dopaminérgicos / antagonistas NMDA en Parkinson (amantadina)",
        mechanism_summary_es="Modulación NMDA/dopaminérgica antidiscinética (eliminación renal; vigilar QTc y tiazidas).",
        members=frozenset({"amantadine"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:parkinson_d2_agonist",
        label_es="Agonistas dopaminérgicos no ergóticos en Parkinson (rotigotina / pramipexol / ropinirol)",
        mechanism_summary_es="Agonismo D2/D3 directo (rotigotina transdérmica sin secreción tubular renal ni interacción tiazídica).",
        members=frozenset({"rotigotine", "pramipexole", "ropinirole"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:immunosuppressant_antimetabolite",
        label_es="Antimetabolitos inmunosupresores (tiopurinas vs micofenolato)",
        mechanism_summary_es="Inhibición de síntesis de purinas (micofenolato evita dependencia de xantina oxidasa y TPMT/NUDT15).",
        members=frozenset({"azathioprine", "mercaptopurine", "mycophenolate"}),
        primary_clinical_domain_es="Inmunología / Trasplante",
    ),
    # --- Analgesia & Inflammation ---
    ValidatedFunctionalFamily(
        family_id="fam:analgesic_non_nsaid",
        label_es="Analgésico no AINE (sin nefrotoxicidad COX ni sangrado GI)",
        mechanism_summary_es="Analgesia central sin inhibición plaquetaria ni prostaglandínica renal (respetar tope hepático/vigilancia hematológica según molécula).",
        members=frozenset({"acetaminophen", "metamizole"}),
        primary_clinical_domain_es="Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nsaid_topical",
        label_es="AINE tópico de absorción sistémica mínima (dolor musculoesquelético localizado)",
        mechanism_summary_es="Inhibición COX localizada tópica con exposición sistémica muy baja (guías ACR/OARSI/NICE en pacientes con riesgo GI, CV o renal).",
        members=frozenset({"diclofenac topical"}),
        primary_clinical_domain_es="Dolor / Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nsaid_cox",
        label_es="Antiinflamatorios no esteroideos (AINEs sistémicos inhibidores COX)",
        mechanism_summary_es="Inhibición COX-1/COX-2 sistémica (riesgo GI, sangrado antihemostático, renal y retención hidrosalina).",
        members=SYSTEMIC_NSAIDS,
        primary_clinical_domain_es="Dolor / Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:opioid_renal_safer",
        label_es="Opioides de menor acumulación de metabolitos renales activos",
        mechanism_summary_es="Agonismo mu preferido en ERC frente a morfina/codeína/tramadol (titular en hospital).",
        members=frozenset({"fentanyl", "buprenorphine", "hydromorphone", "oxycodone"}),
        primary_clinical_domain_es="Dolor",
    ),
    # --- Infectious Diseases (STRICTLY separated by spectrum/setting!) ---
    ValidatedFunctionalFamily(
        family_id="fam:abx_uti_uncomplicated",
        label_es="Antimicrobianos orales para cistitis/ITU no complicada sin antagonismo de folatos",
        mechanism_summary_es="Cobertura urinaria comunitaria libre de trimetoprima/sulfametoxazol y ahorradora de fluoroquinolonas.",
        members=frozenset({"fosfomycin", "nitrofurantoin", "cephalexin", "pivmecillinam"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_fluoroquinolone",
        label_es="Fluoroquinolonas sistémicas (J01MA · alerta tendón/QTc/CYP1A2)",
        mechanism_summary_es="Inhibición DNA girasa/topoisomerasa IV (reservar cuando existan opciones más seguras).",
        members=frozenset({"ciprofloxacin", "norfloxacin", "levofloxacin", "moxifloxacin"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_folate_antagonist",
        label_es="Antagonistas del metabolismo de folatos (cotrimoxazol)",
        mechanism_summary_es="Inhibición secuencial de folatos (choque crítico con metotrexato e hiperkalemia).",
        members=frozenset({"trimethoprim"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_macrolide_community",
        label_es="Macrólidos / betalactámicos / tetraciclinas respiratorias comunitarias",
        mechanism_summary_es="Cobertura comunitaria (amoxicilina, doxiciclina y azitromicina evitan inhibición potente CYP3A4 de claritromicina/eritromicina).",
        members=frozenset({"azithromycin", "clarithromycin", "erythromycin", "doxycycline", "amoxicillin"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_gram_neg_hospital",
        label_es="Betalactámicos parenterales hospitalarios anti-Gram negativos",
        mechanism_summary_es="Uso hospitalario IV (cefepime evita nefrotoxicidad vanco+pip/tazo; carbapenémicos en BLEE).",
        members=frozenset({"meropenem", "ertapenem", "cefepime", "ceftriaxone", "piperacillin/tazobactam", "ceftazidime"}),
        primary_clinical_domain_es="Infectología hospitalaria",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_mrsa",
        label_es="Antimicrobianos anti-SARM / Gram positivos resistentes",
        mechanism_summary_es="Cobertura SARM (daptomicina evita nefrotoxicidad de vancomicina y serotoninergia de linezolid; inactivada en pulmón).",
        members=frozenset({"vancomycin", "daptomycin", "linezolid"}),
        primary_clinical_domain_es="Infectología hospitalaria",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antiviral_covid19",
        label_es="Antivirales directos anti-SARS-CoV-2",
        mechanism_summary_es="Remdesivir IV evita inhibición CYP3A4/P-gp irreversible de ritonavir (Paxlovid).",
        members=frozenset({"nirmatrelvir/ritonavir", "remdesivir"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:hiv_insti",
        label_es="Inhibidores de integrasa VIH (2.ª generación, alta barrera, 0 booster)",
        mechanism_summary_es="Bloqueo integrasa VIH-1 libre de potenciadores CYP3A4 y sin dependencia de pH gástrico.",
        members=frozenset({"dolutegravir", "bictegravir"}),
        primary_clinical_domain_es="Infectología VIH",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:hiv_nnrti",
        label_es="ITINN VIH (doravirina inmune al pH; rilpivirina requiere acidez gástrica)",
        mechanism_summary_es="Inhibición no nucleósida de transcriptasa inversa.",
        members=frozenset({"doravirine", "rilpivirine", "efavirenz"}),
        primary_clinical_domain_es="Infectología VIH",
    ),
    # --- Gout, Respiratory & Allergy ---
    ValidatedFunctionalFamily(
        family_id="fam:gout_ult",
        label_es="Hipouricemiantes inhibidores de xantina oxidasa",
        mechanism_summary_es="Reducción de ácido úrico (alopurinol vs. febuxostat; evaluar HLA-B*58:01 y ERC).",
        members=frozenset({"allopurinol", "febuxostat"}),
        primary_clinical_domain_es="Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:asthma_ics",
        label_es="Corticoides inhalados controladores (CI)",
        mechanism_summary_es="Control antiinflamatorio bronquial inhalado.",
        members=frozenset({"budesonide", "fluticasone", "beclometasone", "mometasone", "ciclesonide"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:copd_lama",
        label_es="Antimuscarínicos inhalados de acción prolongada (LAMA)",
        mechanism_summary_es="Broncodilatación M3 inhalada de acción prolongada.",
        members=frozenset({"tiotropium", "umeclidinium", "glycopyrronium"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antihistamine_2gen",
        label_es="Antihistamínicos H1 de 2.ª generación (baja sedación / baja carga ACB)",
        mechanism_summary_es="Bloqueo H1 periférico no sedante.",
        members=frozenset({"cetirizine", "loratadine", "fexofenadine", "desloratadine", "levocetirizine", "bilastine", "rupatadine"}),
        primary_clinical_domain_es="Alergología",
    ),
    # --- v2.46.0 Cross-Mechanism Non-Mirror Families (OTC, Symptomatic & High-Impact Outpatient) ---
    ValidatedFunctionalFamily(
        family_id="fam:oral_decongestant_sympathomimetic",
        label_es="Descongestionantes simpaticomiméticos orales presores (R01BA)",
        mechanism_summary_es="Agonismo alfa-1 adrenérgico sistémico (eleva PA, antagoniza antihipertensivos y choca con ATC/IMAO).",
        members=frozenset({"phenylephrine", "pseudoephedrine"}),
        primary_clinical_domain_es="ORL / Respiratorio",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nasal_steroid_non_3a4",
        label_es="Corticoide tópico nasal / respiratorio de mínima dependencia CYP3A4",
        mechanism_summary_es="Acción antiinflamatoria nasal local sin efecto presor y segura incluso con inhibidores potentes CYP3A4 (eritromicina/claritromicina/ritonavir).",
        members=frozenset({"beclometasone", "ciclesonide"}),
        primary_clinical_domain_es="ORL / Alergología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nasal_steroid_cyp3a4",
        label_es="Corticoide intranasal (sin efecto presor · vigilar inhibidores potentes CYP3A4)",
        mechanism_summary_es="Descongestión antiinflamatoria nasal de 1.ª línea ARIA sin elevar PA (evitar con inhibidores potentes CYP3A4).",
        members=frozenset({"mometasone", "fluticasone", "budesonide"}),
        primary_clinical_domain_es="ORL / Alergología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nasal_antihistamine",
        label_es="Antihistamínico intranasal de acción local (sin efecto presor)",
        mechanism_summary_es="Alivio rápido de congestión y rinorrea por vía tópica nasal sin efecto presor sobre la PA.",
        members=frozenset({"azelastine"}),
        primary_clinical_domain_es="ORL / Alergología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antihistamine_1gen_sedating",
        label_es="Antihistamínicos H1 de 1.ª generación sedantes / anticolinérgicos",
        mechanism_summary_es="Bloqueo H1 central + M1 (somnolencia, caídas y alta carga anticolinérgica).",
        members=frozenset({"chlorpheniramine", "dexchlorpheniramine", "diphenhydramine", "doxylamine", "hydroxyzine", "promethazine"}),
        primary_clinical_domain_es="Alergología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antitussive_central_serotonergic",
        label_es="Antitusígenos centrales (riesgo serotoninérgico / CYP2D6 / SNC)",
        mechanism_summary_es="Supresión central del reflejo tusígeno (dextrometorfano choca con ISRS/IRSN/IMAO/CYP2D6).",
        members=frozenset({"dextromethorphan", "cloperastine"}),
        primary_clinical_domain_es="Respiratorio",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antitussive_peripheral",
        label_es="Antitusígenos de acción periférica (0 serotonina / 0 CYP2D6)",
        mechanism_summary_es="Inhibición periférica de fibras C o receptores de estiramiento bronquial (benzonatato contraindicado <10 años y disfagia; levodropropizina <2 años).",
        members=frozenset({"levodropropizine", "benzonatate"}),
        primary_clinical_domain_es="Respiratorio",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:gi_antispasmodic_anticholinergic",
        label_es="Antiespasmódicos GI anticolinérgicos (alta carga ACB)",
        mechanism_summary_es="Bloqueo muscarínico visceral con efectos anticolinérgicos sistémicos (evitar con inhibidores AChE y adulto mayor).",
        members=frozenset({"scopolamine butylbromide", "dicycloverine", "pargeverine"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:gi_antispasmodic_non_acb",
        label_es="Antiespasmódicos musculotropos / moduladores GI sin carga anticolinérgica",
        mechanism_summary_es="Alivio del espasmo intestinal con ACB = 0 (mebeverina, trimebutina, pinaverio con alimento y vaso de agua sin acostarse).",
        members=frozenset({"mebeverine", "trimebutine", "pinaverium"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:muscle_relaxant_high_acb",
        label_es="Relajantes musculares de alto riesgo SNC / ACB / CYP1A2",
        mechanism_summary_es="Ciclobenzaprina (estructura tricíclica ACB 3/serotonina), tizanidina (CYP1A2 extremo), orfenadrina y carisoprodol.",
        members=frozenset({"cyclobenzaprine", "orphenadrine", "carisoprodol", "tizanidine"}),
        primary_clinical_domain_es="Musculoesquelético",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:muscle_relaxant_low_acb",
        label_es="Relajantes musculares de menor carga anticolinérgica / sin choque CYP1A2",
        mechanism_summary_es="Opciones alternativas (metocarbamol, tolperisona; baclofeno solo en espasticidad y evitar en ERC grave).",
        members=frozenset({"methocarbamol", "tolperisone", "baclofen"}),
        primary_clinical_domain_es="Musculoesquelético",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oab_antimuscarinic_cns",
        label_es="Antimuscarínicos vesicales con paso a SNC (vejiga hiperactiva)",
        mechanism_summary_es="Bloqueo M3/M1 con carga anticolinérgica cognitiva (riesgo delirio y choque con donepezilo).",
        members=frozenset({"oxybutynin", "tolterodine", "solifenacin", "fesoterodine"}),
        primary_clinical_domain_es="Urología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oab_beta3_agonist",
        label_es="Agonistas beta-3 adrenérgicos vesicales (ACB = 0 · vejiga hiperactiva)",
        mechanism_summary_es="Relajación del detrusor vía beta-3 sin carga anticolinérgica (vigilar PA y CYP2D6 en mirabegrón; evitar en Child C / HD).",
        members=frozenset({"mirabegron", "vibegron"}),
        primary_clinical_domain_es="Urología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oab_quaternary_low_cns",
        label_es="Antimuscarínico vesical cuaternario de mínima penetración en SNC",
        mechanism_summary_es="Amina cuaternaria polar con mínimo cruce hematoencefálico (ajuste/evitar en ERC grave).",
        members=frozenset({"trospium"}),
        primary_clinical_domain_es="Urología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:insomnia_bzd_z_drug",
        label_es="Hipnóticos benzodiacepínicos y fármacos Z (alto riesgo caídas/SNC)",
        mechanism_summary_es="Modulación GABA-A con riesgo de sedación residual, caídas, delirio y depresión respiratoria con opioides.",
        members=frozenset({"zolpidem", "zopiclone", "lormetazepam", "temazepam"}),
        primary_clinical_domain_es="Sueño / Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:insomnia_melatonin_dora",
        label_es="Alternativas para insomnio sin modulación GABA-A (melatoninérgicos / DORA)",
        mechanism_summary_es="Agonismo MT1/MT2 (melatonina LP, ramelteón) o antagonismo dual de orexina (daridorexant, suvorexant) sin dependencia benzodiacepínica.",
        members=frozenset({"melatonin", "ramelteon", "daridorexant", "suvorexant", "trazodone"}),
        primary_clinical_domain_es="Sueño / Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:migraine_triptan",
        label_es="Triptanes antimigrañosos (agonistas 5-HT1B/1D vasoconstrictores)",
        mechanism_summary_es="Vasoconstricción craneal 5-HT1B/1D (riesgo serotoninérgico y contraindicados en cardiopatía isquémica/HTA no controlada).",
        members=frozenset({"sumatriptan", "rizatriptan", "zolmitriptan", "eletriptan", "naratriptan", "almotriptan", "frovatriptan"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:migraine_gepant",
        label_es="Gepantes antagonistas CGRP (sin vasoconstricción ni serotonina)",
        mechanism_summary_es="Bloqueo receptor CGRP sin vasoconstricción coronaria ni riesgo serotoninérgico (vigilar inhibidores CYP3A4 y Child C/HD).",
        members=frozenset({"rimegepant", "ubrogepant"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:migraine_ditan",
        label_es="Ditanes agonistas selectivos 5-HT1F (sin vasoconstricción coronaria ni CYP3A4)",
        mechanism_summary_es="Agonismo selectivo 5-HT1F sin vasoconstricción arterial ni metabolismo CYP3A4 (no conducir 8 h; vigilar bradicardia).",
        members=frozenset({"lasmiditan"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antiemetic_d2_prokinetic",
        label_es="Antieméticos / procinéticos antagonistas D2",
        mechanism_summary_es="Bloqueo D2 central/periférico (riesgo extrapiramidal en Parkinson o prolongación QTc).",
        members=frozenset({"metoclopramide", "domperidone"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antiemetic_5ht3",
        label_es="Antieméticos antagonistas 5-HT3 (sin bloqueo D2)",
        mechanism_summary_es="Control antiemético sin efecto extrapiramidal ni antagonismo dopaminérgico (vigilar QTc basal y tope hepático).",
        members=frozenset({"ondansetron", "granisetron", "palonosetron"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:prokinetic_5ht4",
        label_es="Procinéticos agonistas selectivos 5-HT4 (sin bloqueo D2)",
        mechanism_summary_es="Estimulación de motilidad GI vía 5-HT4 sin antagonismo D2 nigroestriatal.",
        members=frozenset({"mosapride", "prucalopride"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:laxative_stimulant",
        label_es="Laxantes estimulantes de contacto (riesgo hipokalemia / cólico)",
        mechanism_summary_es="Estimulación directa del plexo mientérico (pérdida de K+ en uso reiterado).",
        members=frozenset({"bisacodyl", "senna glycosides", "sodium picosulfate"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:laxative_osmotic",
        label_es="Laxantes osmóticos de 1.ª línea (neutros en K+ / sin absorción sistémica)",
        mechanism_summary_es="Retención osmótica intraluminal segura (macrogol / lactulosa; lactulosa además útil en encefalopatía hepática).",
        members=frozenset({"macrogol", "lactulose"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:vertigo_sedating_d2_h1",
        label_es="Antivertiginosos sedantes / bloqueadores D2-Ca2+",
        mechanism_summary_es="Riesgo de somnolencia, carga ACB y parkinsonismo iatrogénico (evitar en Parkinson y adulto mayor).",
        members=frozenset({"dimenhydrinate", "cinnarizine", "flunarizine", "sulpiride"}),
        primary_clinical_domain_es="ORL / Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:vertigo_histaminergic",
        label_es="Antivertiginoso histaminérgico no sedante (betahistina)",
        mechanism_summary_es="Agonismo H1 / antagonismo H3 vestibular sin sedación ni parkinsonismo (evitar junto a antihistamínicos H1).",
        members=frozenset({"betahistine"}),
        primary_clinical_domain_es="ORL / Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antidiarrheal_opioid_pgp",
        label_es="Antidiarreico opioide periférico (sustrato P-gp / riesgo íleo)",
        mechanism_summary_es="Enlentece tránsito intestinal (contraindicado en <2 años, disentería/C. diff y arritmias con inhibidores P-gp).",
        members=frozenset({"loperamide"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antidiarrheal_antisecretory",
        label_es="Antidiarreicos antisecretores / adsorbentes sin enlentecer tránsito",
        mechanism_summary_es="Racecadotrilo (inhibidor encefalinasa sin paso SNC/P-gp; vigilar angioedema con IECA) o diosmectita (separar ≥2 h).",
        members=frozenset({"racecadotril", "diosmectite"}),
        primary_clinical_domain_es="Digestivo",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dementia_achei",
        label_es="Inhibidores de acetilcolinesterasa (demencia)",
        mechanism_summary_es="Potenciación colinérgica central (donepezilo tiene señal QTc y CYP2D6/3A4; rivastigmina parche evita CYP).",
        members=frozenset({"donepezil", "galantamine", "rivastigmine"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dementia_nmda",
        label_es="Antagonista NMDA en demencia moderada-grave (0 QTc / 0 bradicardia)",
        mechanism_summary_es="Modulación glutamatérgica NMDA sin bradicardia, sin QTc y sin antagonismo anticolinérgico (ajustar en ERC).",
        members=frozenset({"memantine"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:glaucoma_bb",
        label_es="Betabloqueadores oftálmicos para glaucoma (absorción β sistémica)",
        mechanism_summary_es="Riesgo de broncoespasmo en asma/EPOC y bradicardia sistémica con verapamilo/diltiazem.",
        members=frozenset({"timolol", "betaxolol", "carteolol"}),
        primary_clinical_domain_es="Oftalmología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:glaucoma_prostaglandin",
        label_es="Análogos de prostaglandina oftálmicos (1.ª línea glaucoma sin bloqueo β)",
        mechanism_summary_es="Reducción de presión intraocular sin broncoespasmo ni bradicardia sistémica.",
        members=frozenset({"latanoprost", "bimatoprost", "travoprost"}),
        primary_clinical_domain_es="Oftalmología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:glaucoma_cai_alpha",
        label_es="Inhibidores de anhidrasa carbónica tópicos / agonista alfa-2 (glaucoma)",
        mechanism_summary_es="Alternativas tópicas sin efecto β-bloqueador bronquial/cardíaco (brimonidina contraindicada <2 años e IMAO).",
        members=frozenset({"dorzolamide", "brinzolamide", "brimonidine"}),
        primary_clinical_domain_es="Oftalmología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:steroid_cyp3a4_inducer",
        label_es="Corticoide sistémico inductor CYP3A4 (dexametasona)",
        mechanism_summary_es="Induce CYP3A4 (puede reducir niveles de ACOD, inmunosupresores y TAR VIH).",
        members=frozenset({"dexamethasone"}),
        primary_clinical_domain_es="Antiinflamatorio / Inmunología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:steroid_non_inducer",
        label_es="Corticoides sistémicos sin inducción CYP3A4 relevante",
        mechanism_summary_es="Prednisolona (forma activa directa en cirrosis), metilprednisolona o prednisona sin inducción CYP3A4 marcada.",
        members=frozenset({"prednisolone", "methylprednisolone", "prednisone"}),
        primary_clinical_domain_es="Antiinflamatorio / Inmunología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:osteoporosis_bisphosphonate",
        label_es="Bifosfonatos antirresortivos (evitar en TFGe <30–35 / esofagitis / SNG)",
        mechanism_summary_es="Inhibición osteoclástica (excreción renal estricta y riesgo esofágico oral).",
        members=frozenset({"alendronate", "risedronate", "ibandronate", "zoledronic acid"}),
        primary_clinical_domain_es="Endocrinología / Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:osteoporosis_rankl_serm",
        label_es="Antirresortivos no bifosfonatos (osteoporosis en ERC o disfagia)",
        mechanism_summary_es="Denosumab SC (sin ajuste renal; vigilar hipocalcemia grave en ERC G4–G5!) o raloxifeno (sin TEV).",
        members=frozenset({"denosumab", "raloxifene"}),
        primary_clinical_domain_es="Endocrinología / Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:fibrate_oatp_inhibitor",
        label_es="Fibrato inhibidor potente CYP2C8/OATP1B1 (gemfibrozilo)",
        mechanism_summary_es="Alto riesgo de rabdomiólisis con estatinas y repaglinida por inhibición OATP1B1/UGT.",
        members=frozenset({"gemfibrozil"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:fibrate_non_oatp",
        label_es="Fibratos sin inhibición OATP1B1/glucuronidación de estatinas",
        mechanism_summary_es="Fenofibrato / bezafibrato (menor riesgo miopático con estatinas; evitar en ERC grave y Child B/C).",
        members=frozenset({"fenofibrate", "bezafibrate"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:lipid_omega_non_statin",
        label_es="Modulador de triglicéridos no fibrato (icosapento de etilo · 0 CYP)",
        mechanism_summary_es="Icosapento de etilo (hipertrigliceridemia sin miopatía ni inhibición OATP1B1).",
        members=frozenset({"icosapent ethyl"}),
        primary_clinical_domain_es="Metabolismo / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antithyroid_imidazole",
        label_es="Antitiroideos imidazólicos (1.ª línea fuera de 1.er trimestre embarazo)",
        mechanism_summary_es="Metimazol / carbimazol (menor hepatotoxicidad fulminante que PTU).",
        members=frozenset({"methimazole", "carbimazole"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antithyroid_ptu",
        label_es="Propiltiouracilo (reservado para 1.er trimestre embarazo / tormenta tiroidea)",
        mechanism_summary_es="Antitiroideo de elección únicamente en 1.er trimestre gestacional (FDA Boxed hepatotoxicidad).",
        members=frozenset({"propylthiouracil"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:aud_hepatic_opioid_clash",
        label_es="Fármacos de trastorno por uso de alcohol con choque hepático/opioide",
        mechanism_summary_es="Naltrexona (antagoniza opioides / hepatotóxica) y disulfiram (CYP2C9 / hepatotóxico).",
        members=frozenset({"naltrexone", "disulfiram"}),
        primary_clinical_domain_es="Psiquiatría / Adicciones",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:aud_renal_safe",
        label_es="Modulador de abstinencia alcohólica sin metabolismo hepático ni choque opioide",
        mechanism_summary_es="Acamprosato: eliminación renal sin metabolismo hepático y compatible con analgésicos opioides (evitar en TFGe <30).",
        members=frozenset({"acamprosate"}),
        primary_clinical_domain_es="Psiquiatría / Adicciones",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:ssri_cyp1a2_strong",
        label_es="ISRS inhibidor potente de CYP1A2 y CYP2C19 (fluvoxamina)",
        mechanism_summary_es="Alto potencial de interacciones graves vía CYP1A2/CYP2C19.",
        members=frozenset({"fluvoxamine"}),
        primary_clinical_domain_es="Psiquiatría",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:tb_rifamycin_strong",
        label_es="Rifamicina inductora pan-CYP/P-gp (rifampicina)",
        mechanism_summary_es="Inductor extremo CYP3A4/2C9/2C19/P-gp en esquemas antituberculosos.",
        members=frozenset({"rifampin"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:tb_rifamycin_weak",
        label_es="Rifamicina con menor inducción CYP (rifabutina · especialista TB/VIH)",
        mechanism_summary_es="Alternativa especializada en TB/VIH o trasplante ajustando dosis si coexisten inhibidores CYP3A4.",
        members=frozenset({"rifabutin"}),
        primary_clinical_domain_es="Infectología",
    ),
    # --- v2.56.1 (Ola 2): 12-Domain MBE Escalation Families & 7-Ladder Unlock (strictly OR-separated!) ---
    ValidatedFunctionalFamily(
        family_id="fam:hf_arni",
        label_es="Inhibidor dual receptor angiotensina-neprilisina (ARNI)",
        mechanism_summary_es="Sacubitril/valsartán (pilar IC-FEr · lavar 36 h respecto a IECA).",
        members=frozenset({"sacubitril/valsartan"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:hf_if_channel",
        label_es="Inhibidor selectivo corriente If nodal sinusal (ivabradina)",
        mechanism_summary_es="Reducción selectiva de FC en ritmo sinusal en IC-FEr (evitar inhibidores CYP3A4 potentes).",
        members=frozenset({"ivabradine"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oac_parenteral_lmwh",
        label_es="Heparinas de bajo peso molecular (HBPM · embarazo/oncología/puente)",
        mechanism_summary_es="Inhibición anti-Xa subcutánea (elección en embarazo y TEV oncológico; ajuste/evitar en TFGe <30).",
        members=frozenset({"enoxaparin", "dalteparin", "tinzaparin", "nadroparin"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oac_parenteral_ufh",
        label_es="Heparina no fraccionada parenteral (HNF · segura en ERC terminal/HD)",
        mechanism_summary_es="Anticoagulación parenteral reversible sin aclaramiento renal (control TTPa).",
        members=frozenset({"heparin"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:oac_parenteral_fonda",
        label_es="Pentasacárido anti-Xa selectivo (fondaparinux · contraindicado TFGe <30)",
        mechanism_summary_es="Anticoagulación parenteral libre de trombocitopenia inducida por heparina (HIT).",
        members=frozenset({"fondaparinux"}),
        primary_clinical_domain_es="Hematología / Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antiplatelet_cox1",
        label_es="Antiagregantes inhibidores COX-1 (AAS / triflusal)",
        mechanism_summary_es="Inhibición plaquetaria irreversible COX-1.",
        members=frozenset({"aspirin", "triflusal"}),
        primary_clinical_domain_es="Cardiovascular",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:neuropathic_topical_local",
        label_es="Analgésicos tópicos para dolor neuropático periférico localizado (0 carga renal/CYP)",
        mechanism_summary_es="Lidocaína parche 5 % / capsaicina tópica (IASP NeuPSIG 2.ª línea · máxima seguridad sistémica).",
        members=frozenset({"lidocaine", "capsaicin"}),
        primary_clinical_domain_es="Neurología / Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:parkinson_maob_inhibitor",
        label_es="Inhibidores selectivos MAO-B en Parkinson (sin acumulación tubular renal)",
        mechanism_summary_es="Rasagilina / safinamida (eliminación hepática; sin interacción tubular renal con tiazidas).",
        members=frozenset({"rasagiline", "safinamide"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:fatigue_wakefulness_ms",
        label_es="Promotor de vigilia para fatiga en esclerosis múltiple (modafinilo)",
        mechanism_summary_es="Metabolismo predominantemente hepático sin acumulación tubular renal (evaluar inducción CYP3A4).",
        members=frozenset({"modafinil"}),
        primary_clinical_domain_es="Neurología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:opioid_renal_accumulating",
        label_es="Opioides con acumulación de metabolitos renales activos (morfina / codeína)",
        mechanism_summary_es="Morfina (M6G/M3G) y codeína (CYP2D6/renal): evitar en ERC avanzada y niños <12 años.",
        members=frozenset({"morphine", "codeine"}),
        primary_clinical_domain_es="Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:opioid_weak_atypical",
        label_es="Opioides atípicos / débiles (tramadol / tapentadol · riesgo serotoninérgico y renal)",
        mechanism_summary_es="Agonismo mu + recaptación monoaminas (tramadol depende de CYP2D6 y aclaramiento renal).",
        members=frozenset({"tramadol", "tapentadol"}),
        primary_clinical_domain_es="Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:gout_ult_uricosuric",
        label_es="Hipouricemiantes uricosúricos (benzbromarona / probenecid · evitar en ERC G4–G5)",
        mechanism_summary_es="Aumento de excreción renal de urato independiente de xantina oxidasa (EULAR/ACR 2.ª línea).",
        members=frozenset({"benzbromarone", "probenecid"}),
        primary_clinical_domain_es="Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:gout_flare_colchicine",
        label_es="Antinflamatorio antimitótico de crisis aguda de gota (colchicina)",
        mechanism_summary_es="Sustrato P-gp/CYP3A4 de margen estrecho (riesgo grave con ciclosporina/claritromicina/ERC).",
        members=frozenset({"colchicine"}),
        primary_clinical_domain_es="Reumatología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antifungal_azole",
        label_es="Antifúngicos azoles sistémicos (inhibidores CYP3A4/2C9/QTc)",
        mechanism_summary_es="Inhibición ergosterol con alto riesgo de interacciones CYP3A4 y QTc.",
        members=frozenset({"fluconazole", "voriconazole", "itraconazole", "posaconazole"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:antifungal_echinocandin",
        label_es="Equinocandinas IV (mínimas interacciones CYP450 · uso hospitalario)",
        mechanism_summary_es="Caspofungina / micafungina (bajo perfil DDI con inmunosupresores y QTc).",
        members=frozenset({"caspofungin", "micafungin"}),
        primary_clinical_domain_es="Infectología hospitalaria",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:hbv_nuc_anchor",
        label_es="Análogos nucleós(t)idos ancla anti-VHB (TDF / TAF / entecavir)",
        mechanism_summary_es="Alta barrera de resistencia frente a VHB (conservar siempre en HBsAg+).",
        members=frozenset({"tenofovir disoproxil", "tenofovir alafenamide", "entecavir"}),
        primary_clinical_domain_es="Infectología / Hepático",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:abx_cephalosporin_oral",
        label_es="Cefalosporinas orales comunitarias (bajo riesgo DDI CYP/QTc)",
        mechanism_summary_es="Cefuroxima / cefixima / cefpodoxima (alternativa libre de CYP3A4 y QTc).",
        members=frozenset({"cefuroxime", "cefixime", "cefpodoxime"}),
        primary_clinical_domain_es="Infectología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:inhaled_laba",
        label_es="Agonistas beta-2 inhalados de acción prolongada (LABA)",
        mechanism_summary_es="Broncodilatación prolongada (salmeterol/formoterol/indacaterol/olodaterol).",
        members=frozenset({"salmeterol", "formoterol", "indacaterol", "olodaterol"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:inhaled_saba",
        label_es="Agonistas beta-2 inhalados de acción corta (SABA)",
        mechanism_summary_es="Rescate broncodilatador rápido (salbutamol/terbutalina).",
        members=frozenset({"salbutamol", "terbutaline"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:inhaled_sama",
        label_es="Antimuscarínico inhalado de acción corta (SAMA · ipratropio)",
        mechanism_summary_es="Broncodilatación muscarínica corta (escalable a LAMA en EPOC).",
        members=frozenset({"ipratropium"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:asthma_ltra",
        label_es="Antagonista de receptores de leucotrienos (montelukast)",
        mechanism_summary_es="Controlador oral complementario en asma/rinitis (alerta FDA neuropsiquiátrica).",
        members=frozenset({"montelukast"}),
        primary_clinical_domain_es="Neumología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:respiratory_xanthine",
        label_es="Metilxantinas broncodilatadoras (teofilina · margen estrecho CYP1A2)",
        mechanism_summary_es="Margen terapéutico estrecho y alto riesgo de toxicidad CYP1A2; GOLD/GINA priorizan LAMA/LABA.",
        members=frozenset({"theophylline"}),
        primary_clinical_domain_es="Neumología",
    ),
)


ALLOWED_CROSS_FAMILY_BRIDGES: tuple[AllowedCrossFamilyBridge, ...] = (
    # Acid suppression bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_strong_cyp2c19",
        to_family_id="fam:ppi_low_cyp2c19",
        tau_base=0.95,
        rationale_es="Misma diana H+/K+-ATPasa reduciendo drásticamente la inhibición CYP2C19.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_strong_cyp2c19",
        to_family_id="fam:pcab",
        tau_base=0.84,
        rationale_es="Supresión ácida potente sobre H+/K+-ATPasa por bloqueo competitivo de K+ (verificar cobertura local).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_low_cyp2c19",
        to_family_id="fam:pcab",
        tau_base=0.84,
        rationale_es="Supresión ácida potente alternativa cuando IBP está limitado (verificar cobertura local).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_strong_cyp2c19",
        to_family_id="fam:h2ra",
        tau_base=0.72,
        rationale_es="Desescalada ácida a anti-H2 cuando no existe esofagitis grave ni sangrado GI activo.",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_low_cyp2c19",
        to_family_id="fam:h2ra",
        tau_base=0.72,
        rationale_es="Desescalada ácida a anti-H2 cuando no existe esofagitis grave ni sangrado GI activo.",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication"}),
    ),
    # Anticoagulation bridges (STRICTLY blocked in mechanical valve!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_vka",
        to_family_id="fam:oac_doac_xa",
        tau_base=0.84,
        rationale_es="Anticoagulación oral directa con menos interacciones CYP2C9/dieta en FA no valvular o TEV.",
        forbidden_conditions=frozenset({"mechanical_heart_valve", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_iia",
        to_family_id="fam:oac_doac_xa",
        tau_base=0.88,
        rationale_es="Anticoagulación directa Xa con menor dependencia de aclaramiento renal frente a dabigatrán.",
        forbidden_conditions=frozenset({"mechanical_heart_valve", "obstetric_vte_pregnancy"}),
    ),
    # Antihypertensive / RAAS / MRA bridges (STRICTLY guarded against HFrEF, Cirrhosis & Pregnancy!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:raas_arb",
        tau_base=0.90,
        rationale_es="Bloqueo SRAA equivalente evitando acumulación de bradicinina (tos/angioedema).",
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:ccb_dhp",
        tau_base=0.70,
        rationale_es="Control antihipertensivo de 1.ª línea neutro en potasio sérico y libre de antagonismo hemodinámico por AINE (evitar retirar SRAA en IC-FEr; valorar nefroprotección en DM2).",
        forbidden_conditions=frozenset({"hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:ccb_dhp",
        tau_base=0.70,
        rationale_es="Control antihipertensivo de 1.ª línea neutro en potasio sérico y libre de antagonismo hemodinámico por AINE (evitar retirar SRAA en IC-FEr; valorar nefroprotección en DM2).",
        forbidden_conditions=frozenset({"hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:diuretic_thiazide",
        to_family_id="fam:ccb_dhp",
        tau_base=0.76,
        rationale_es="Control antihipertensivo de 1.ª línea sin elevación tubular de litio ni hipokalemia.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:diuretic_mra",
        to_family_id="fam:diuretic_loop",
        tau_base=0.70,
        rationale_es="Puente descongestivo/antihipertensivo que promueve excreción renal de potasio.",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:diuretic_mra",
        to_family_id="fam:alpha_blocker_htn",
        tau_base=0.66,
        rationale_es="Alternativa antihipertensiva neutra en potasio únicamente en HTA resistente (prohibido en IC-FEr y ascitis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:diuretic_mra",
        to_family_id="fam:vasodilator_htn_adjunct",
        tau_base=0.64,
        rationale_es="Coadyuvante antihipertensivo neutro en potasio únicamente en HTA resistente (prohibido en IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis"}),
    ),
    # Lipid bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:statin_3a4",
        to_family_id="fam:statin_non_3a4",
        tau_base=0.94,
        rationale_es="Misma diana HMG-CoA reductasa evitando inhibición CYP3A4.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:statin_3a4",
        to_family_id="fam:lipid_absorption_inhibitor",
        tau_base=0.68,
        rationale_es="Descenso LDL sin dependencia CYP3A4 cuando ninguna estatina es viable.",
    ),
    # Epilepsy bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:asm_broad_oral",
        to_family_id="fam:asm_non_inducer_iv",
        tau_base=0.80,
        rationale_es="Relevo/puente antiepiléptico libre de interacción con carbapenémicos y carga rápida IV.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:asm_sodium_inducer",
        to_family_id="fam:asm_non_inducer_iv",
        tau_base=0.78,
        rationale_es="Antiepiléptico moderno libre de inducción enzimática CYP3A4/UGT.",
    ),
    # Psychiatry & Neuropathic pain bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:ssri_cyp2d6",
        to_family_id="fam:ssri_low_ddi",
        tau_base=0.92,
        rationale_es="Misma inhibición SERT eliminando fenoconversión CYP2D6.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:tca_neuropathic",
        to_family_id="fam:snri",
        tau_base=0.78,
        rationale_es="Control de dolor neuropático/depresión eliminando alta carga anticolinérgica y riesgo QTc de tricíclicos.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:tca_neuropathic",
        to_family_id="fam:neuropathic_gabapentinoid",
        tau_base=0.72,
        rationale_es="Alternativa para dolor neuropático libre de CYP2C19/CYP2D6 y sin carga anticolinérgica (ajustar en ERC).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ssri_low_ddi",
        to_family_id="fam:antidepressant_atypical",
        tau_base=0.74,
        rationale_es="Alternativa antidepresiva con menor riesgo de prolongación QTc o sangrado serotoninérgico.",
    ),
    # Diabetes bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sulfonylurea",
        to_family_id="fam:dm2_dpp4",
        tau_base=0.78,
        rationale_es="Control glucémico oral sin riesgo grave de hipoglucemia en ERC o adulto mayor.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_biguanide",
        to_family_id="fam:dm2_dpp4",
        tau_base=0.76,
        rationale_es="Relevo glucémico oral seguro en ERC G4–G5 (linagliptina sin ajuste renal).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sglt2i",
        to_family_id="fam:dm2_dpp4",
        tau_base=0.72,
        rationale_es="Control glucémico oral cuando iSGLT2 está contraindicado o en pausa.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sglt2i",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.74,
        rationale_es="Puente glucémico hospitalario seguro cuando iSGLT2 debe pausarse por NPO o riesgo de CAD euglucémica.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_biguanide",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.74,
        rationale_es="Puente glucémico hospitalario seguro cuando metformina se pausa por LRA, ERC grave, acidosis o NPO.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sulfonylurea",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.72,
        rationale_es="Transición glucémica hospitalaria titulable evitando hipoglucemia prolongada por sulfonilureas.",
    ),
    # Antipsychotic D2 -> Atypical low-D2 bridge (Parkinson / QT / EPS)
    AllowedCrossFamilyBridge(
        from_family_id="fam:antipsychotic_typical_d2",
        to_family_id="fam:antipsychotic_atypical",
        tau_base=0.78,
        rationale_es="Control de agitación/psicosis reduciendo bloqueo D2 nigroestriatal (quetiapina preferida en Parkinson).",
    ),
    # Parkinson adjunct NMDA (Amantadine) -> Non-ergot D2 agonist (Rotigotine) bridge
    AllowedCrossFamilyBridge(
        from_family_id="fam:parkinson_adjunct_nmda",
        to_family_id="fam:parkinson_d2_agonist",
        tau_base=0.76,
        rationale_es="Alternativa antiparkinsoniana dopaminérgica libre de secreción tubular renal (evita toxicidad SNC con tiazidas/ERC).",
    ),
    # Analgesia bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:nsaid_cox",
        to_family_id="fam:analgesic_non_nsaid",
        tau_base=0.68,
        rationale_es="Analgesia libre de nefrotoxicidad prostaglandínica y sangrado digestivo por AINE.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:nsaid_cox",
        to_family_id="fam:nsaid_topical",
        tau_base=0.72,
        rationale_es="AINE tópico para dolor musculoesquelético localizado con absorción sistémica mínima (guías ACR/OARSI/NICE en riesgo hemorrágico, GI o renal).",
    ),
    # Infectious disease bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:abx_folate_antagonist",
        to_family_id="fam:abx_uti_uncomplicated",
        tau_base=0.80,
        rationale_es="Cobertura urinaria comunitaria evitando antagonismo de folatos con metotrexato.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:hiv_nnrti",
        to_family_id="fam:hiv_insti",
        tau_base=0.86,
        rationale_es="Núcleo TAR de 1.ª línea libre de dependencia de acidez gástrica e inducción CYP.",
    ),
    # --- v2.46.0 Cross-Mechanism Non-Mirror Bridges (strictly one-way & safety-guarded!) ---
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_strong_cyp2c19",
        to_family_id="fam:gi_mucosal_barrier",
        tau_base=0.68,
        rationale_es="Barrera física antirreflujo sin alterar pH gástrico ni CYP2C19 (evitar en esofagitis C/D, H. pylori, IC-FEr y cirrosis/ascitis).",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication", "cirrhosis_ascites", "hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ppi_low_cyp2c19",
        to_family_id="fam:gi_mucosal_barrier",
        tau_base=0.68,
        rationale_es="Barrera física antirreflujo sin alterar pH gástrico ni CYP2C19 (evitar en esofagitis C/D, H. pylori, IC-FEr y cirrosis/ascitis).",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication", "cirrhosis_ascites", "hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:h2ra",
        to_family_id="fam:gi_mucosal_barrier",
        tau_base=0.72,
        rationale_es="Barrera física antirreflujo posprandial sin interacciones PK (vigilar carga de sodio).",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication", "cirrhosis_ascites", "hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oral_decongestant_sympathomimetic",
        to_family_id="fam:nasal_steroid_non_3a4",
        tau_base=0.80,
        rationale_es="Descongestión nasal antiinflamatoria tópica sin efecto presor y segura incluso ante inhibidores potentes CYP3A4 (ARIA 2024).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oral_decongestant_sympathomimetic",
        to_family_id="fam:nasal_steroid_cyp3a4",
        tau_base=0.78,
        rationale_es="Corticoide intranasal de 1.ª línea ARIA para congestión nasal sin elevar la presión arterial (vigilar inhibidores CYP3A4).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oral_decongestant_sympathomimetic",
        to_family_id="fam:nasal_antihistamine",
        tau_base=0.80,
        rationale_es="Spray nasal antihistamínico tópico de acción rápida sin efecto vasopresor ni choque con antihipertensivos.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oral_decongestant_sympathomimetic",
        to_family_id="fam:antihistamine_2gen",
        tau_base=0.72,
        rationale_es="Control de síntomas de rinitis sin efecto simpaticomimético presor ni sedación central (ARIA 2024).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antihistamine_1gen_sedating",
        to_family_id="fam:antihistamine_2gen",
        tau_base=0.90,
        rationale_es="Bloqueo H1 selectivo periférico eliminando sedación, caídas y carga anticolinérgica (ARIA 2024).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antihistamine_1gen_sedating",
        to_family_id="fam:nasal_antihistamine",
        tau_base=0.76,
        rationale_es="Control nasal tópico de rinitis reduciendo carga anticolinérgica sistémica.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antitussive_central_serotonergic",
        to_family_id="fam:antitussive_peripheral",
        tau_base=0.76,
        rationale_es="Alivio antitusígeno de acción periférica libre de riesgo serotoninérgico y sin dependencia CYP2D6 (adultos sin disfagia).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:gi_antispasmodic_anticholinergic",
        to_family_id="fam:gi_antispasmodic_non_acb",
        tau_base=0.80,
        rationale_es="Alivio del espasmo GI eliminando carga anticolinérgica (ACB = 0; seguro con inhibidores AChE y adultos mayores).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:muscle_relaxant_high_acb",
        to_family_id="fam:muscle_relaxant_low_acb",
        tau_base=0.74,
        rationale_es="Relajación muscular evitando alta carga anticolinérgica tricíclica, serotonina y bloqueo CYP1A2 extremo.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oab_antimuscarinic_cns",
        to_family_id="fam:oab_beta3_agonist",
        tau_base=0.82,
        rationale_es="Control de vejiga hiperactiva con carga anticolinérgica nula (AUA/SUFU 2024; vigilar PA y Child C/HD).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oab_antimuscarinic_cns",
        to_family_id="fam:oab_quaternary_low_cns",
        tau_base=0.78,
        rationale_es="Antimuscarínico cuaternario con mínima penetración en SNC frente a oxibutinina/solifenacina.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:insomnia_bzd_z_drug",
        to_family_id="fam:insomnia_melatonin_dora",
        tau_base=0.72,
        rationale_es="Alternativa para insomnio sin modulación GABA-A (menor riesgo de caídas, dependencia y depresión respiratoria con opioides).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:migraine_triptan",
        to_family_id="fam:migraine_gepant",
        tau_base=0.80,
        rationale_es="Antimigrañoso CGRP sin vasoconstricción coronaria ni riesgo serotoninérgico (IHS 2024; evitar con inhibidores CYP3A4 fuertes).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:migraine_triptan",
        to_family_id="fam:migraine_ditan",
        tau_base=0.76,
        rationale_es="Agonista selectivo 5-HT1F sin vasoconstricción coronaria ni dependencia CYP3A4 (IHS 2024; no conducir 8 h).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antiemetic_d2_prokinetic",
        to_family_id="fam:antiemetic_5ht3",
        tau_base=0.78,
        rationale_es="Control antiemético sin antagonismo D2 nigroestriatal (seguro en Parkinson; vigilar QTc).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antiemetic_d2_prokinetic",
        to_family_id="fam:prokinetic_5ht4",
        tau_base=0.74,
        rationale_es="Procinético agonista 5-HT4 sin bloqueo D2 central.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:laxative_stimulant",
        to_family_id="fam:laxative_osmotic",
        tau_base=0.84,
        rationale_es="Laxante osmótico de 1.ª línea sin pérdida de potasio ni irritación cólica.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:vertigo_sedating_d2_h1",
        to_family_id="fam:vertigo_histaminergic",
        tau_base=0.76,
        rationale_es="Control vestibular sin sedación ni parkinsonismo iatrogénico (evitar junto a antihistamínicos H1).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antidiarrheal_opioid_pgp",
        to_family_id="fam:antidiarrheal_antisecretory",
        tau_base=0.76,
        rationale_es="Control antidiarreico antisecretor sin enlentecer tránsito ni interacción P-gp/QTc.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:abx_fluoroquinolone",
        to_family_id="fam:abx_uti_uncomplicated",
        tau_base=0.76,
        rationale_es="Cobertura ITU comunitaria ahorradora de fluoroquinolonas (evita QTc, tendinitis y bloqueo CYP1A2).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:abx_fluoroquinolone",
        to_family_id="fam:abx_macrolide_community",
        tau_base=0.72,
        rationale_es="Alternativa comunitaria ahorradora de fluoroquinolonas según foco microbiológico (OMS AWaRe).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dementia_achei",
        to_family_id="fam:dementia_nmda",
        tau_base=0.72,
        rationale_es="Alternativa cognitiva NMDA sin bradicardia, sin prolongación QTc y sin antagonismo anticolinérgico (EA moderada-grave).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:glaucoma_bb",
        to_family_id="fam:glaucoma_prostaglandin",
        tau_base=0.86,
        rationale_es="1.ª línea EGS/AAO en glaucoma sin absorción beta-bloqueante sistémica (seguro en asma/EPOC/bradicardia).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:glaucoma_bb",
        to_family_id="fam:glaucoma_cai_alpha",
        tau_base=0.76,
        rationale_es="Alternativa tópica antiglaucoma sin bloqueo beta bronquial/cardíaco.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:steroid_cyp3a4_inducer",
        to_family_id="fam:steroid_non_inducer",
        tau_base=0.88,
        rationale_es="Equivalencia corticoidea sistémica eliminando inducción potente CYP3A4 (prednisolona no requiere activación hepática).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:osteoporosis_bisphosphonate",
        to_family_id="fam:osteoporosis_rankl_serm",
        tau_base=0.76,
        rationale_es="Antirresortivo sin excreción renal ni esofagitis (en ERC G4–G5 vigilar Ca2+/vit D/PTH previo a denosumab).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:fibrate_oatp_inhibitor",
        to_family_id="fam:fibrate_non_oatp",
        tau_base=0.86,
        rationale_es="Fibrato sin inhibición OATP1B1/CYP2C8 (evita rabdomiólisis con estatinas y repaglinida).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:fibrate_oatp_inhibitor",
        to_family_id="fam:lipid_omega_non_statin",
        tau_base=0.74,
        rationale_es="Descenso lipídico libre de inhibición OATP1B1/CYP2C8 y miopatía por fibrato.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antithyroid_imidazole",
        to_family_id="fam:antithyroid_ptu",
        tau_base=0.74,
        rationale_es="Propiltiouracilo reservado únicamente para 1.er trimestre gestacional o tormenta tiroidea bajo endocrinología (ATA).",
        required_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antithyroid_ptu",
        to_family_id="fam:antithyroid_imidazole",
        tau_base=0.84,
        rationale_es="Metimazol es 1.ª línea antitiroidea fuera del 1.er trimestre gestacional (evita hepatotoxicidad fulminante de PTU).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:aud_hepatic_opioid_clash",
        to_family_id="fam:aud_renal_safe",
        tau_base=0.78,
        rationale_es="Control de abstinencia alcohólica sin hepatotoxicidad ni precipitación de abstinencia con opioides (evitar en TFGe <30).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ssri_cyp1a2_strong",
        to_family_id="fam:ssri_low_ddi",
        tau_base=0.90,
        rationale_es="Misma inhibición SERT eliminando inhibición potente CYP1A2 y CYP2C19 de fluvoxamina.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:tb_rifamycin_strong",
        to_family_id="fam:tb_rifamycin_weak",
        tau_base=0.78,
        rationale_es="Rifabutina reduce drásticamente la inducción CYP3A4/2C9 frente a rifampicina en TB con warfarina, TAR o inmunosupresores bajo infectología.",
    ),
    # --- v2.56.1 (Ola 2): Guarded 12-Domain MBE Escalation Bridges & 7-Ladder Gate G1 Unlocks ---
    # 1. HTA / Hiperkalemia / Gestación / Control FC (strictly forbidden in HFrEF / cirrhosis where harmful!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:htn_gestational",
        tau_base=0.82,
        rationale_es="Control de HTA gestacional seguro (labetalol / nifedipino / metildopa · ACOG / ESC Pregnancy) evitando teratogenicidad IECA.",
        required_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:htn_gestational",
        tau_base=0.82,
        rationale_es="Control de HTA gestacional seguro (labetalol / nifedipino / metildopa · ACOG / ESC Pregnancy) evitando teratogenicidad ARA-II.",
        required_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:diuretic_thiazide",
        tau_base=0.68,
        rationale_es="Alternativa antihipertensiva de 1.ª línea ESC-ESH sin elevación de K+ (prohibida en gestación e IC-FEr sin pilar SRAA).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:diuretic_thiazide",
        tau_base=0.68,
        rationale_es="Alternativa antihipertensiva de 1.ª línea ESC-ESH sin elevación de K+ (prohibida en gestación e IC-FEr sin pilar SRAA).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:diuretic_loop",
        tau_base=0.66,
        rationale_es="Diurético de asa kaliurético en HTA/ERC con hiperkalemia (KDIGO 2024 · fuera de IC-FEr/cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:diuretic_loop",
        tau_base=0.66,
        rationale_es="Diurético de asa kaliurético en HTA/ERC con hiperkalemia (KDIGO 2024 · fuera de IC-FEr/cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:alpha_blocker_htn",
        tau_base=0.64,
        rationale_es="Bloqueador alfa-1 neutro en K+ como 2.ª/3.ª línea en HTA resistente (prohibido en IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:alpha_blocker_htn",
        tau_base=0.64,
        rationale_es="Bloqueador alfa-1 neutro en K+ como 2.ª/3.ª línea en HTA resistente (prohibido en IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:vasodilator_htn_adjunct",
        tau_base=0.64,
        rationale_es="Vasodilatador / simpaticolítico neutro en K+ en HTA con SRAA bloqueado (prohibido en IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:vasodilator_htn_adjunct",
        tau_base=0.64,
        rationale_es="Vasodilatador / simpaticolítico neutro en K+ en HTA con SRAA bloqueado (prohibido en IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:diuretic_thiazide",
        to_family_id="fam:diuretic_loop",
        tau_base=0.78,
        rationale_es="Escalada de tiazida a diurético de asa cuando TFGe <30 mL/min (ESC 2024 / KDIGO).",
        required_conditions=frozenset({"chronic_kidney_disease_g4_g5"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ccb_dhp",
        to_family_id="fam:diuretic_thiazide",
        tau_base=0.72,
        rationale_es="Relevo antihipertensivo de 1.ª línea ESC-ESH cuando BCC-DHP no es viable.",
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ccb_dhp",
        to_family_id="fam:raas_arb",
        tau_base=0.72,
        rationale_es="Relevo antihipertensivo de 1.ª línea ESC-ESH con nefroprotección (evitar en gestación).",
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ccb_non_dhp",
        to_family_id="fam:bb_hfref_evidence",
        tau_base=0.76,
        rationale_es="Control de frecuencia cardíaca en FA o IC-FEr evitando inotropismo negativo e inhibición CYP3A4/P-gp de verapamilo/diltiazem.",
    ),
    # 2. IC-FEr / ARNI bridges
    AllowedCrossFamilyBridge(
        from_family_id="fam:hf_arni",
        to_family_id="fam:raas_arb",
        tau_base=0.84,
        rationale_es="Desescalada de ARNI a ARA-II manteniendo bloqueo AT1 (evitar en gestación).",
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:hf_arni",
        to_family_id="fam:raas_acei",
        tau_base=0.80,
        rationale_es="Transición supervisada de ARNI a IECA respetando lavado estricto de 36 h por riesgo de angioedema.",
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_arb",
        to_family_id="fam:hf_arni",
        tau_base=0.84,
        rationale_es="Escalada a ARNI en IC-FEr según guías ESC 2023 / AHA-ACC.",
        required_conditions=frozenset({"hfref_four_pillars"}),
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:hf_arni",
        tau_base=0.82,
        rationale_es="Escalada a ARNI en IC-FEr respetando lavado obligatorio de 36 h desde última dosis de IECA.",
        required_conditions=frozenset({"hfref_four_pillars"}),
        forbidden_conditions=frozenset({"obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:hf_arni",
        to_family_id="fam:diuretic_loop",
        tau_base=0.64,
        rationale_es="Diurético de asa kaliurético en hiperkalemia severa fuera de IC-FEr/cirrosis.",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:hf_arni",
        to_family_id="fam:alpha_blocker_htn",
        tau_base=0.62,
        rationale_es="Alternativa neutra en K+ únicamente fuera de IC-FEr y cirrosis.",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:hf_arni",
        to_family_id="fam:vasodilator_htn_adjunct",
        tau_base=0.62,
        rationale_es="Alternativa neutra en K+ únicamente fuera de IC-FEr y cirrosis.",
        forbidden_conditions=frozenset({"hfref_four_pillars", "cirrhosis_ascites", "portal_htn_variceal_prophylaxis", "obstetric_vte_pregnancy"}),
    ),
    # 3. Anticoagulación & Antiagregación
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_xa",
        to_family_id="fam:oac_doac_iia",
        tau_base=0.84,
        rationale_es="Anticoagulación oral directa alternativa (dabigatrán · solo si TFGe conservada y sin válvula mecánica).",
        forbidden_conditions=frozenset({"mechanical_heart_valve", "chronic_kidney_disease_g4_g5", "obstetric_vte_pregnancy"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_xa",
        to_family_id="fam:oac_vka",
        tau_base=0.78,
        rationale_es="Transición supervisada a AVK (warfarina con INR) en válvula protésica mecánica o ERC terminal (ESC/KDIGO).",
        required_conditions=frozenset({"mechanical_heart_valve", "chronic_kidney_disease_g4_g5"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_iia",
        to_family_id="fam:oac_vka",
        tau_base=0.78,
        rationale_es="Transición supervisada a AVK (warfarina con INR) en válvula protésica mecánica o ERC terminal (ESC/KDIGO).",
        required_conditions=frozenset({"mechanical_heart_valve", "chronic_kidney_disease_g4_g5"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_xa",
        to_family_id="fam:oac_parenteral_lmwh",
        tau_base=0.76,
        rationale_es="Transición a HBPM subcutánea en gestación, lactancia o TEV/oncología activa (ASH/ESC/ACOG).",
        required_conditions=frozenset({"obstetric_vte_pregnancy", "oncology_fluoropyrimidine", "vte_cancer_associated"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_doac_iia",
        to_family_id="fam:oac_parenteral_lmwh",
        tau_base=0.76,
        rationale_es="Transición a HBPM subcutánea en gestación, lactancia o TEV/oncología activa (ASH/ESC/ACOG).",
        required_conditions=frozenset({"obstetric_vte_pregnancy", "oncology_fluoropyrimidine", "vte_cancer_associated"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_vka",
        to_family_id="fam:oac_parenteral_lmwh",
        tau_base=0.76,
        rationale_es="Puente supervisado con HBPM ante interacción crítica oncológica (capecitabina/5-FU) o gestación (ASH/ESMO).",
        required_conditions=frozenset({"obstetric_vte_pregnancy", "oncology_fluoropyrimidine", "vte_cancer_associated"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_parenteral_lmwh",
        to_family_id="fam:oac_parenteral_ufh",
        tau_base=0.82,
        rationale_es="Anticoagulación parenteral sin aclaramiento renal (HNF) preferida en ERC grave/LRA/diálisis.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:oac_parenteral_ufh",
        to_family_id="fam:oac_parenteral_lmwh",
        tau_base=0.82,
        rationale_es="HBPM subcutánea estable cuando la función renal está conservada.",
        forbidden_conditions=frozenset({"chronic_kidney_disease_g4_g5"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antiplatelet_cox1",
        to_family_id="fam:antiplatelet_p2y12",
        tau_base=0.76,
        rationale_es="Monoterapia antiagregante P2Y12 en intolerancia/alergia a AAS (prohibido romper DAPT <12 m post-SCA).",
        forbidden_conditions=frozenset({"acs_recent_dapt_lt12m"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antiplatelet_p2y12",
        to_family_id="fam:antiplatelet_cox1",
        tau_base=0.74,
        rationale_es="Monoterapia con AAS fuera de ventana obligatoria de DAPT.",
        forbidden_conditions=frozenset({"acs_recent_dapt_lt12m"}),
    ),
    # 4. Diabetes DM2 (connects fam:dm2_glp1, fam:dm2_tzd & fam:dm2_meglitinide -> unlocks semaglutide 7/7!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_biguanide",
        to_family_id="fam:dm2_glp1",
        tau_base=0.76,
        rationale_es="Opción incretínica cardiorrenal sin acumulación renal ni acidosis láctica (ADA 2026 / KDIGO FLOW).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sglt2i",
        to_family_id="fam:dm2_glp1",
        tau_base=0.76,
        rationale_es="Protección cardiorrenal GLP-1 cuando iSGLT2 está contraindicado o en pausa (ADA 2026 / KDIGO).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_sulfonylurea",
        to_family_id="fam:dm2_glp1",
        tau_base=0.76,
        rationale_es="Control glucémico sin hipoglucemia grave y con beneficio cardiovascular/renal (ADA 2026).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_dpp4",
        to_family_id="fam:dm2_glp1",
        tau_base=0.76,
        rationale_es="Escalada incretínica con protección cardiorrenal (suspender iDPP-4 al iniciar GLP-1).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_dpp4",
        to_family_id="fam:dm2_sglt2i",
        tau_base=0.74,
        rationale_es="Escalada oral cardiorrenal cuando no existe NPO ni riesgo de CAD euglucémica.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_dpp4",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.72,
        rationale_es="Puente glucémico basal hospitalario / NPO (ADA 2026).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_tzd",
        to_family_id="fam:dm2_sglt2i",
        tau_base=0.78,
        rationale_es="Sustituir pioglitazona (retención hidrosalina / Clase III en IC-FEr) por iSGLT2 cardioprotector (ESC / ADA 2026).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_tzd",
        to_family_id="fam:dm2_dpp4",
        tau_base=0.76,
        rationale_es="Alternativa oral neutra en volumen e IC (linagliptina/sitagliptina; evitar saxagliptina en IC).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_tzd",
        to_family_id="fam:dm2_glp1",
        tau_base=0.76,
        rationale_es="Control glucémico sin retención hidrosalina y con protección cardiovascular (ADA 2026).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_tzd",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.72,
        rationale_es="Puente glucémico hospitalario sin sobrecarga de volumen por TZD.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_meglitinide",
        to_family_id="fam:dm2_dpp4",
        tau_base=0.76,
        rationale_es="Control glucémico oral evitando choque CYP2C8/OATP1B1 (gemfibrozilo) e hipoglucemia.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:dm2_meglitinide",
        to_family_id="fam:dm2_basal_insulin",
        tau_base=0.72,
        rationale_es="Transición glucémica hospitalaria segura.",
    ),
    # 5. Dislipidemia (LDL non-statin + PCSK9i cleanly separated from TG omega-3!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:statin_non_3a4",
        to_family_id="fam:lipid_absorption_inhibitor",
        tau_base=0.68,
        rationale_es="Descenso LDL no estatínico (ezetimiba / ácido bempedoico) en intolerancia o choque OATP1B1.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:statin_3a4",
        to_family_id="fam:lipid_pcsk9",
        tau_base=0.70,
        rationale_es="Terapia anti-LDL sin interacción CYP/OATP1B1 en alto riesgo cardiovascular e intolerancia a estatinas (ESC/EAS).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:statin_non_3a4",
        to_family_id="fam:lipid_pcsk9",
        tau_base=0.70,
        rationale_es="Terapia anti-LDL libre de CYP/OATP1B1 en alto riesgo CV cuando estatinas están bloqueadas (ESC/EAS).",
    ),
    # 6. Dolor neuropático & Psiquiatría (unlocks lidocaine/capsaicin 6/6 & gabapentinoid <-> snri!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:tca_neuropathic",
        to_family_id="fam:neuropathic_topical_local",
        tau_base=0.70,
        rationale_es="Opción tópica periférica de 2.ª línea NeuPSIG (0 carga renal, hepática, QTc ni anticolinérgica).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:neuropathic_gabapentinoid",
        to_family_id="fam:neuropathic_topical_local",
        tau_base=0.70,
        rationale_es="Opción tópica periférica de 2.ª línea NeuPSIG sin acumulación en ERC grave ni sedación.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:snri",
        to_family_id="fam:neuropathic_topical_local",
        tau_base=0.68,
        rationale_es="Opción tópica periférica de 2.ª línea NeuPSIG en cirrosis/ERC o intolerancia sistémica a IRSN.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:neuropathic_gabapentinoid",
        to_family_id="fam:snri",
        tau_base=0.74,
        rationale_es="Alternativa de 1.ª línea NeuPSIG en dolor neuropático (IRSN con menor sedación/dependencia renal que gabapentinoides).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:snri",
        to_family_id="fam:neuropathic_gabapentinoid",
        tau_base=0.74,
        rationale_es="Alternativa de 1.ª línea NeuPSIG en dolor neuropático sin metabolismo hepático ni riesgo serotoninérgico (ajustar en ERC).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:ssri_low_ddi",
        to_family_id="fam:snri",
        tau_base=0.76,
        rationale_es="Escalada antidepresiva/ansiolítica CANMAT/NICE cuando ISRS no es adecuado.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:snri",
        to_family_id="fam:ssri_low_ddi",
        tau_base=0.74,
        rationale_es="Relevo antidepresivo de menor carga presora/hepática (CANMAT 2024).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:snri",
        to_family_id="fam:antidepressant_atypical",
        tau_base=0.72,
        rationale_es="Alternativa antidepresiva multimodal/atípica cuando IRSN choca con estado orgánico o serotonina.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antidepressant_atypical",
        to_family_id="fam:ssri_low_ddi",
        tau_base=0.74,
        rationale_es="Alternativa antidepresiva de 1.ª línea CANMAT/NICE con bajo potencial de interacción.",
    ),
    # 7. Parkinson / Fatiga EM (unlocks amantadine_renal_rescue 4/4!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:parkinson_adjunct_nmda",
        to_family_id="fam:parkinson_maob_inhibitor",
        tau_base=0.74,
        rationale_es="Adyuvante antiparkinsoniano IMAO-B de eliminación hepática sin acumulación tubular renal (NICE NG71 / MDS-ES).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:parkinson_adjunct_nmda",
        to_family_id="fam:fatigue_wakefulness_ms",
        tau_base=0.66,
        rationale_es="Opción para fatiga en esclerosis múltiple sin acumulación tubular renal (EAN / AAN).",
    ),
    # 8. Dolor OMS (strictly NO unguarded nsaid -> opioid auto-jump!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:analgesic_non_nsaid",
        to_family_id="fam:nsaid_topical",
        tau_base=0.68,
        rationale_es="AINE tópico para dolor musculoesquelético localizado cuando analgésicos sistémicos no son viables (ACR/OARSI).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:opioid_renal_accumulating",
        to_family_id="fam:opioid_renal_safer",
        tau_base=0.84,
        rationale_es="Opioide de menor acumulación de metabolitos renales activos en ERC/LRA (KDIGO / EAPC).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:opioid_weak_atypical",
        to_family_id="fam:opioid_renal_safer",
        tau_base=0.76,
        rationale_es="Opioide sin dependencia CYP2D6 ni toxicidad serotoninérgica/renal de tramadol (titulación supervisada).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:opioid_weak_atypical",
        to_family_id="fam:analgesic_non_nsaid",
        tau_base=0.68,
        rationale_es="Desescalada analgésica libre de serotonina, CYP2D6 y depresión respiratoria.",
    ),
    # 9. ERGE / P-CABs (unlocks gastro_mmf_dual_acid_rescue for all 3 P-CABs!)
    AllowedCrossFamilyBridge(
        from_family_id="fam:pcab",
        to_family_id="fam:ppi_low_cyp2c19",
        tau_base=0.84,
        rationale_es="Supresión ácida potente mediante IBP con mínima inhibición CYP2C19 (evita sustrato CYP3A4 de P-CAB).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:pcab",
        to_family_id="fam:h2ra",
        tau_base=0.72,
        rationale_es="Desescalada ácida a anti-H2 cuando no existe esofagitis grave ni H. pylori.",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:pcab",
        to_family_id="fam:gi_mucosal_barrier",
        tau_base=0.68,
        rationale_es="Barrera física antirreflujo sin alterar pH gástrico ni CYP3A4 (evitar en esofagitis C/D, H. pylori, IC-FEr y cirrosis).",
        forbidden_conditions=frozenset({"esophagitis_la_cd_barrett_ugib", "h_pylori_active_eradication", "cirrhosis_ascites", "hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:h2ra",
        to_family_id="fam:ppi_low_cyp2c19",
        tau_base=0.76,
        rationale_es="Escalada a IBP de baja interacción CYP2C19 si persisten síntomas o necesidad de gastroprotección.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:h2ra",
        to_family_id="fam:pcab",
        tau_base=0.74,
        rationale_es="Escalada a bloqueador ácido competitivo de potasio (verificar cobertura local y CYP3A4).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:gi_mucosal_barrier",
        to_family_id="fam:ppi_low_cyp2c19",
        tau_base=0.68,
        rationale_es="Escalada a IBP sin inhibición CYP2C19 cuando la barrera física resulta insuficiente.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:gi_mucosal_barrier",
        to_family_id="fam:h2ra",
        tau_base=0.70,
        rationale_es="Alternativa antisecretora H2 sin carga de sodio ni quelación de cationes.",
    ),
    # 10. Gota, Infectología & Asma/EPOC
    AllowedCrossFamilyBridge(
        from_family_id="fam:gout_ult",
        to_family_id="fam:gout_ult_uricosuric",
        tau_base=0.72,
        rationale_es="Hipouricemiante uricosúrico 2.ª línea EULAR/ACR independiente de xantina oxidasa (solo con TFGe conservada).",
        forbidden_conditions=frozenset({"chronic_kidney_disease_g4_g5"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:gout_flare_colchicine",
        to_family_id="fam:steroid_non_inducer",
        tau_base=0.74,
        rationale_es="Corticoide oral de curso corto (prednisona/prednisolona) en crisis de gota cuando colchicina está contraindicada por P-gp/CYP3A4 o ERC (EULAR/ACR).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:antifungal_azole",
        to_family_id="fam:antifungal_echinocandin",
        tau_base=0.76,
        rationale_es="Equinocandina IV hospitalaria evitando inhibición CYP3A4/QTc de azoles sistémicos (IDSA).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:inhaled_sama",
        to_family_id="fam:copd_lama",
        tau_base=0.82,
        rationale_es="Escalada unidireccional de SAMA a LAMA de acción prolongada según GOLD 2025.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:asthma_ltra",
        to_family_id="fam:asthma_ics",
        tau_base=0.76,
        rationale_es="Controlador inhalado de 1.ª línea GINA 2025 evitando eventos neuropsiquiátricos de montelukast.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:respiratory_xanthine",
        to_family_id="fam:copd_lama",
        tau_base=0.74,
        rationale_es="Sustituir teofilina (estrecho margen CYP1A2) por LAMA inhalado de 1.ª línea GOLD 2025.",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:respiratory_xanthine",
        to_family_id="fam:inhaled_laba",
        tau_base=0.74,
        rationale_es="Sustituir teofilina (estrecho margen CYP1A2) por broncodilatador LABA inhalado (GOLD 2025).",
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:asthma_ics",
        to_family_id="fam:nasal_steroid_non_3a4",
        tau_base=0.84,
        rationale_es="Corticoide inhalado de mínima dependencia CYP3A4 (beclometasona/ciclesonida) ante inhibidores potentes CYP3A4.",
    ),
)


@lru_cache(maxsize=1)
def _build_family_indexes() -> tuple[
    dict[str, ValidatedFunctionalFamily],
    dict[str, tuple[ValidatedFunctionalFamily, ...]],
    dict[tuple[str, str], AllowedCrossFamilyBridge],
]:
    fam_by_id = {f.family_id: f for f in VALIDATED_FUNCTIONAL_FAMILIES}
    by_inn: dict[str, list[ValidatedFunctionalFamily]] = {}
    for fam in VALIDATED_FUNCTIONAL_FAMILIES:
        for inn in fam.members:
            by_inn.setdefault(inn, []).append(fam)
    bridge_map = {(b.from_family_id, b.to_family_id): b for b in ALLOWED_CROSS_FAMILY_BRIDGES}
    return fam_by_id, {k: tuple(v) for k, v in by_inn.items()}, bridge_map


def get_families_for_inn(inn_en: str) -> tuple[ValidatedFunctionalFamily, ...]:
    _, by_inn, _ = _build_family_indexes()
    return by_inn.get((inn_en or "").strip().lower(), ())


def _signed_target_cosine(
    targets_a: dict[str, float],
    targets_b: dict[str, float],
) -> tuple[float | None, bool]:
    """Compute signed cosine cos_+(a, b) on molecular target vectors.
    Returns `(cosine_or_none, polarity_conflict_detected)`.
    If `dot < 0` on shared receptors (agonist vs antagonist!), returns `(0.0, True)`.
    """
    if not targets_a or not targets_b:
        return None, False
    shared = set(targets_a.keys()) & set(targets_b.keys())
    if not shared:
        return 0.0, False
    dot = sum(targets_a[k] * targets_b[k] for k in shared)
    if dot < -1e-6:
        return 0.0, True
    norm_a = math.sqrt(sum(v * v for v in targets_a.values()))
    norm_b = math.sqrt(sum(v * v for v in targets_b.values()))
    if norm_a <= 1e-9 or norm_b <= 1e-9:
        return None, False
    return max(0.0, min(1.0, dot / (norm_a * norm_b))), False


def evaluate_target_conservation(
    candidate_inn_en: str,
    source_inn_en: str,
    active_condition_ids: list[ClinicalConditionCode] | None = None,
) -> TargetConservationResult:
    """Compute signed target conservation `tau_cons(cand, src)` enforcing `>= 0.60` & zero absurd swaps."""
    cand = (candidate_inn_en or "").strip().lower()
    src = (source_inn_en or "").strip().lower()
    cond_list = list(active_condition_ids or [])
    cond_set = set(cond_list)

    if not cand or not src or cand == src or cand not in DRUG_BY_INN_EN:
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=False,
            tau_cons=0.0,
            conservation_band_es="No elegible",
            family_id="",
            family_label_es="",
            is_cross_family_bridge=False,
            rejection_reason_es="Molécula fuera de catálogo o idéntica a la original.",
        )

    t_cand = infer_mechanistic_tensor(cand)
    t_src = infer_mechanistic_tensor(src)

    # Dimension 1: Standalone therapeutic entity role check
    if t_cand.therapeutic_entity_role != "standalone_active":
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=False,
            tau_cons=0.0,
            conservation_band_es="Bloqueado (no principio activo autónomo)",
            family_id="",
            family_label_es="",
            is_cross_family_bridge=False,
            rejection_reason_es=f"Rol farmacológico no autónomo ({t_cand.therapeutic_entity_role}): no puede usarse como sustituto independiente.",
        )
    if t_cand.substitute_policy == "never_suggest_auto":
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=False,
            tau_cons=0.0,
            conservation_band_es="Bloqueado por política de seguridad",
            family_id="",
            family_label_es="",
            is_cross_family_bridge=False,
            rejection_reason_es="Molécula marcada como no sugerible automáticamente por perfil de seguridad.",
        )

    # Hard disease contraindication check (H3)
    blocked, block_reason = check_hard_disease_contraindication(
        candidate_inn=cand,
        action_type="switch_drug",
        active_condition_ids=cond_list,
        source_inn=src,
    )
    if blocked:
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=False,
            tau_cons=0.0,
            conservation_band_es="Contraindicado por escenario clínico",
            family_id="",
            family_label_es="",
            is_cross_family_bridge=False,
            rejection_reason_es=block_reason or "Contraindicación dura por enfermedad/escenario declarado.",
        )

    # Dimension 4: Signed target-vector polarity check (strictly blocks agonist <-> antagonist!)
    cos_val, polarity_flip = _signed_target_cosine(t_cand.targets, t_src.targets)
    if polarity_flip:
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=False,
            tau_cons=0.0,
            conservation_band_es="Bloqueado (polaridad opuesta)",
            family_id="",
            family_label_es="",
            is_cross_family_bridge=False,
            rejection_reason_es="Polaridad opuesta sobre diana molecular (agonista ↔ antagonista).",
        )

    fam_by_id, by_inn, bridge_map = _build_family_indexes()
    src_fams = by_inn.get(src, ())
    cand_fams = by_inn.get(cand, ())

    # Check 1: Same ValidatedFunctionalFamily (OR-interchangeable!)
    shared_fams = [f for f in src_fams if f in cand_fams]
    if shared_fams:
        fam = shared_fams[0]
        tau = 0.94 if cos_val is None else round(0.55 * 0.94 + 0.45 * max(0.70, cos_val), 3)
        band = "Alta conservación de diana (misma familia validada)" if tau >= 0.85 else "Conservación funcional validada"
        return TargetConservationResult(
            candidate_inn_en=cand,
            source_inn_en=src,
            accepted=tau >= TAU_CONS_MIN_THRESHOLD,
            tau_cons=tau,
            conservation_band_es=band,
            family_id=fam.family_id,
            family_label_es=fam.label_es,
            is_cross_family_bridge=False,
        )

    # Check 2: Explicit condition-guarded AllowedCrossFamilyBridge
    best_bridge: tuple[float, AllowedCrossFamilyBridge, ValidatedFunctionalFamily] | None = None
    for sf in src_fams:
        for cf in cand_fams:
            br = bridge_map.get((sf.family_id, cf.family_id))
            if br is None:
                continue
            if br.forbidden_conditions and (cond_set & br.forbidden_conditions):
                continue
            if br.required_conditions and not (cond_set & br.required_conditions):
                continue
            tau_b = br.tau_base if cos_val is None else round(0.75 * br.tau_base + 0.25 * max(0.50, cos_val), 3)
            if best_bridge is None or tau_b > best_bridge[0]:
                best_bridge = (tau_b, br, cf)

    if best_bridge is not None:
        tau_b, br, cf = best_bridge
        if tau_b >= TAU_CONS_MIN_THRESHOLD:
            band = (
                "Alta conservación de diana (puente validado)"
                if tau_b >= 0.85
                else "Conservación moderada (puente funcional validado)"
            )
            return TargetConservationResult(
                candidate_inn_en=cand,
                source_inn_en=src,
                accepted=True,
                tau_cons=tau_b,
                conservation_band_es=band,
                family_id=cf.family_id,
                family_label_es=cf.label_es,
                is_cross_family_bridge=True,
                bridge_rationale_es=br.rationale_es,
            )

    # Check 3: Long-tail homogeneous ATC-4 allowlist (`SAFE_HOMOGENEOUS_ATC4`, never heterogeneous X-buckets!)
    # v2.46.0 P0 + v2.56.1: never equate sotalol/C07AA, lasmiditan/N02CC, ICU argatroban/B01AE, or finerenone/C03DA!
    _ATC4_HOMOGENEOUS_EXCLUSIONS: dict[str, frozenset[str]] = {
        "C07AA": frozenset({"sotalol"}),
        "N02CC": frozenset({"lasmiditan"}),
        "B01AE": frozenset({"argatroban"}),
        "C03DA": frozenset({"finerenone"}),
    }
    if (
        t_src.atc4
        and t_src.atc4 == t_cand.atc4
        and t_src.atc4 in SAFE_HOMOGENEOUS_ATC4
        and not t_src.is_heterogeneous_x_bucket
        and not t_cand.is_heterogeneous_x_bucket
        and src not in _ATC4_HOMOGENEOUS_EXCLUSIONS.get(t_src.atc4, frozenset())
        and cand not in _ATC4_HOMOGENEOUS_EXCLUSIONS.get(t_src.atc4, frozenset())
    ):
        tau_atc = 0.78 if cos_val is None else round(0.50 * 0.78 + 0.50 * max(0.60, cos_val), 3)
        if tau_atc >= TAU_CONS_MIN_THRESHOLD:
            return TargetConservationResult(
                candidate_inn_en=cand,
                source_inn_en=src,
                accepted=True,
                tau_cons=tau_atc,
                conservation_band_es="Conservación por clase ATC-4 homogénea validada",
                family_id=f"atc4:{t_src.atc4}",
                family_label_es=f"Subgrupo ATC-4 homogéneo ({t_src.atc4})",
                is_cross_family_bridge=False,
            )

    return TargetConservationResult(
        candidate_inn_en=cand,
        source_inn_en=src,
        accepted=False,
        tau_cons=round(cos_val or 0.0, 3),
        conservation_band_es="Sin equivalencia funcional validada",
        family_id="",
        family_label_es="",
        is_cross_family_bridge=False,
        rejection_reason_es="No comparte familia funcional validada ni puente inter-familia habilitado para el escenario actual.",
    )


def gather_validated_family_candidates(
    source_inn_en: str,
    active_inns: set[str],
    active_condition_ids: list[ClinicalConditionCode] | None = None,
) -> list[TargetConservationResult]:
    """Enumerate all Level-2 candidates passing `tau_cons >= 0.60` for a source drug (0 orphans, 0 cross-pillar leaks)."""
    src = (source_inn_en or "").strip().lower()
    if not src or src not in DRUG_BY_INN_EN:
        return []

    fam_by_id, by_inn, bridge_map = _build_family_indexes()
    cond_set = set(active_condition_ids or [])
    pool: set[str] = set()

    src_fams = by_inn.get(src, ())
    for fam in src_fams:
        pool.update(fam.members)
        for (f_from, f_to), br in bridge_map.items():
            if f_from != fam.family_id:
                continue
            if br.forbidden_conditions and (cond_set & br.forbidden_conditions):
                continue
            if br.required_conditions and not (cond_set & br.required_conditions):
                continue
            target_fam = fam_by_id.get(f_to)
            if target_fam:
                pool.update(target_fam.members)

    # Long-tail fallback: homogeneous ATC-4 siblings if drug not in a curated family
    t_src = infer_mechanistic_tensor(src)
    if not src_fams and t_src.atc4 in SAFE_HOMOGENEOUS_ATC4 and not t_src.is_heterogeneous_x_bucket:
        for inn, entry in DRUG_BY_INN_EN.items():
            if (entry.atc_code or "").upper()[:5] == t_src.atc4:
                pool.add(inn)

    pool.discard(src)
    pool.difference_update(active_inns)

    results: list[TargetConservationResult] = []
    for cand in sorted(pool):
        res = evaluate_target_conservation(cand, src, active_condition_ids)
        if res.accepted and res.tau_cons >= TAU_CONS_MIN_THRESHOLD:
            results.append(res)

    results.sort(key=lambda r: (-r.tau_cons, 1 if r.is_cross_family_bridge else 0, r.candidate_inn_en))
    return results
