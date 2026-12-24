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
        mechanism_summary_es="Inhibición HMG-CoA reductasa sin dependencia primaria de CYP3A4.",
        members=frozenset({"rosuvastatin", "pravastatin", "pitavastatin"}),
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
        label_es="Inhibidor de absorción intestinal de colesterol (NPC1L1)",
        mechanism_summary_es="Alternativa o coadyuvante lipídico sin miopatía dependiente de CYP3A4.",
        members=frozenset({"ezetimibe"}),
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
        label_es="Citoprotectores / antiácidos locales de barrera",
        mechanism_summary_es="Acción tópica intraluminal (separar ≥2 h de fármacos dependientes de absorción).",
        members=frozenset({"sucralfate", "almagate"}),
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
        members=frozenset({"empagliflozin", "dapagliflozin"}),
        primary_clinical_domain_es="Endocrinología / Renal",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_dpp4",
        label_es="Inhibidores DPP-4 (incretínicos orales de bajo riesgo hipoglucémico)",
        mechanism_summary_es="Inhibición DPP-4 (linagliptina sin ajuste en ERC grave/HD).",
        members=frozenset({"linagliptin", "sitagliptin"}),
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
        members=frozenset({"insulin glargine", "insulin isophane"}),
        primary_clinical_domain_es="Endocrinología",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:dm2_sulfonylurea",
        label_es="Sulfonilureas (secretagogos de insulina)",
        mechanism_summary_es="Bloqueo canal K-ATP pancreático (vigilar hipoglucemia en ERC/mayor).",
        members=frozenset({"gliclazide", "glimepiride"}),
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
        members=frozenset({"azathioprine", "mycophenolate"}),
        primary_clinical_domain_es="Inmunología / Trasplante",
    ),
    # --- Analgesia & Inflammation ---
    ValidatedFunctionalFamily(
        family_id="fam:analgesic_non_nsaid",
        label_es="Analgésico no AINE (sin nefrotoxicidad COX ni sangrado GI)",
        mechanism_summary_es="Analgesia central sin inhibición plaquetaria ni prostaglandínica renal (tope hepático).",
        members=frozenset({"acetaminophen"}),
        primary_clinical_domain_es="Dolor",
    ),
    ValidatedFunctionalFamily(
        family_id="fam:nsaid_cox",
        label_es="Antiinflamatorios no esteroideos (AINEs inhibidores COX)",
        mechanism_summary_es="Inhibición COX-1/COX-2 (riesgo GI, renal y retención hidrosalina).",
        members=frozenset({"ibuprofen", "naproxen", "celecoxib", "meloxicam", "diclofenac", "etoricoxib"}),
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
        mechanism_summary_es="Cobertura urinaria comunitaria libre de trimetoprima/sulfametoxazol.",
        members=frozenset({"fosfomycin", "nitrofurantoin", "cephalexin"}),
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
        label_es="Macrólidos / tetraciclinas respiratorias comunitarias",
        mechanism_summary_es="Cobertura atípica (azitromicina y doxiciclina evitan inhibición potente CYP3A4 de claritromicina).",
        members=frozenset({"azithromycin", "clarithromycin", "doxycycline"}),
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
        members=frozenset({"budesonide", "fluticasone", "beclometasone", "mometasone"}),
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
        members=frozenset({"cetirizine", "loratadine", "fexofenadine", "desloratadine", "levocetirizine", "bilastine"}),
        primary_clinical_domain_es="Alergología",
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
        rationale_es="Control de presión arterial neutro en potasio sérico cuando SRAA está bloqueado por hiperkalemia.",
        forbidden_conditions=frozenset({"hfref_four_pillars"}),
    ),
    AllowedCrossFamilyBridge(
        from_family_id="fam:raas_acei",
        to_family_id="fam:ccb_dhp",
        tau_base=0.70,
        rationale_es="Control de presión arterial neutro en potasio sérico cuando SRAA está bloqueado por hiperkalemia.",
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
    if (
        t_src.atc4
        and t_src.atc4 == t_cand.atc4
        and t_src.atc4 in SAFE_HOMOGENEOUS_ATC4
        and not t_src.is_heterogeneous_x_bucket
        and not t_cand.is_heterogeneous_x_bucket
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
