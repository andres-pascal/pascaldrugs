"""Curated PK-Temporal Tier-1 Reference Catalog (v2.51.0 · Clean-Room · Strictly No-SaMD · 0% PHI).

Encodes published population-level SmPC §4.2/§4.5/§5.2 and FDA SPL §2/§7/§12.3 pharmacokinetic
timing attributes across ~130 highest-impact clinical INNs:
  - Categorical half-life bands & published SmPC ranges (NEVER individualized Cp(t) curves!)
  - Structured washout drivers (parent t½, active metabolite tail, irreversible MBI enzyme turnover,
    transcriptional induction de-induction lag, and PD/receptor turnover)
  - Published steady-state recheck horizons (anti-dose-stacking & TDM timing)
  - Nonlinear PK flags (Michaelis–Menten saturation), Tmax / release profile / Cmax peak flags,
    GLP-1 delayed gastric emptying sensitivity, and ICU kinetic reversibility agility.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

HalfLifeBand = Literal[
    "ultra_short_lt2h",
    "short_2_8h",
    "intermediate_8_24h",
    "long_24_72h",
    "ultra_long_gt72h",
    "variable_nonlinear",
]
WashoutDriver = Literal[
    "none",
    "parent_t12",
    "active_metabolite_t12",
    "irreversible_mbi_enzyme",
    "induction_deinduction_lag",
    "pd_turnover_receptors",
]
ReleaseProfile = Literal[
    "ir_standard",
    "er_xr_mr_oros",
    "ec_dr_gastroresistant",
    "depot_long_acting",
    "transdermal_patch",
    "iv_titratable",
    "local_non_systemic",
]
TmaxBand = Literal["rapid_lt1h", "standard_1_4h", "delayed_gt4h", "iv_immediate"]
IcuTitrationAgility = Literal["high_agile", "standard", "low_sluggish"]


@dataclass(frozen=True)
class PkTemporalSpec:
    inn_en: str
    half_life_band: HalfLifeBand
    half_life_smpc_range_es: str
    steady_state_band_es: str
    washout_days_min: float = 0.0
    washout_driver: WashoutDriver = "none"
    washout_clinical_note_es: str | None = None
    active_metabolite_names: tuple[str, ...] = ()
    active_metabolite_renal_cleared: bool = False
    active_metabolite_prolongs_tail: bool = False
    is_nonlinear_pk: bool = False
    is_mbi_irreversible_inhibitor: bool = False
    tmax_band: TmaxBand = "standard_1_4h"
    release_profile: ReleaseProfile = "ir_standard"
    cmax_driven_toxicity: bool = False
    glp1_gastric_emptying_sensitive: bool = False
    icu_titration_agility: IcuTitrationAgility = "standard"
    official_source: str = "FDA SPL §12.3 · EMA EPAR §5.2"


_RAW_SPECS: tuple[PkTemporalSpec, ...] = (
    # --- Ultra-long tail / active-metabolite washout perpetrators & anchors ---
    PkTemporalSpec(
        "amiodarone", "ultra_long_gt72h", "40–55 días (desetilamiodarona >60 d)", "Semanas a meses (requiere carga)",
        washout_days_min=30.0, washout_driver="active_metabolite_t12",
        washout_clinical_note_es="Efecto inhibidor CYP2C9/CYP3A4/P-gp y prolongación QTc persisten semanas o meses tras suspender; vigilar INR/digoxina/estatinas durante todo el lavado.",
        active_metabolite_names=("desetilamiodarona",), active_metabolite_prolongs_tail=True,
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "fluoxetine", "variable_nonlinear", "4–6 días (norfluoxetina 4–16 días; cinética no lineal)", "4–5 semanas",
        washout_days_min=35.0, washout_driver="active_metabolite_t12",
        washout_clinical_note_es="Norfluoxetina mantiene bloqueo CYP2D6 y actividad serotoninérgica hasta 5 semanas tras suspender: respetar ≥5 semanas antes de IMAO y escalonar con cautela al rotar ISRS/IRSN o tamoxifeno.",
        active_metabolite_names=("norfluoxetina",), active_metabolite_prolongs_tail=True,
        is_nonlinear_pk=True, is_mbi_irreversible_inhibitor=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "diazepam", "ultra_long_gt72h", "20–50 h (desmetildiazepam 40–100+ h; mayor en anciano/cirrosis)", "7–14 días (más largo en cirrosis)",
        washout_days_min=7.0, washout_driver="active_metabolite_t12",
        washout_clinical_note_es="Metabolitos activos acumulan durante días en adulto mayor o hepatopatía; en rotación a benzodiacepina LOT vigilar sedación residual los primeros 5–7 días.",
        active_metabolite_names=("desmetildiazepam", "oxazepam"), active_metabolite_prolongs_tail=True,
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "leflunomide", "ultra_long_gt72h", "~14–18 días (recirculación enterohepática hasta 2 años)", "6–10 semanas",
        washout_days_min=14.0, washout_driver="active_metabolite_t12",
        washout_clinical_note_es="Metabolito activo teriflunomida persiste meses/años sin lavado acelerado con colestiramina o carbón activado.",
        active_metabolite_names=("teriflunomida",), active_metabolite_prolongs_tail=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "teriflunomide", "ultra_long_gt72h", "~18–19 días (recirculación enterohepática prolongada)", "2–3 meses",
        washout_days_min=14.0, washout_driver="parent_t12",
        washout_clinical_note_es="Requiere protocolo de eliminación acelerada (colestiramina/carbón activado) si se busca lavado rápido.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "chloroquine", "ultra_long_gt72h", "30–60 días (distribución tisular extensa)", "Semanas",
        washout_days_min=21.0, washout_driver="parent_t12",
        washout_clinical_note_es="Cola tisular prolongada: vigilar QTc y otros fármacos prolongadores durante semanas tras suspender.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "hydroxychloroquine", "ultra_long_gt72h", "40–50 días (distribución tisular extensa)", "Semanas",
        washout_days_min=21.0, washout_driver="parent_t12",
        washout_clinical_note_es="Cola tisular de semanas: la contribución al QTc persiste tras la suspensión.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "methadone", "long_24_72h", "15–60 h (alta variabilidad interindividual)", "5–7 días (alto riesgo de dose-stacking)",
        washout_days_min=5.0, washout_driver="parent_t12",
        washout_clinical_note_es="No escalar dosis antes de 5–7 días (riesgo de depresión respiratoria tardía por acumulación); vigilar QTc y sedación residual al rotar.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "terbinafine", "ultra_long_gt72h", "36 h (fase terminal tisular 200–400 h)", "10–14 días",
        washout_days_min=14.0, washout_driver="parent_t12",
        washout_clinical_note_es="La inhibición potente de CYP2D6 puede persistir varias semanas tras finalizar terbinafina oral.",
    ),
    PkTemporalSpec(
        "fingolimod", "ultra_long_gt72h", "6–9 días", "1–2 meses",
        washout_days_min=42.0, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Linfopenia y efectos sobre conducción AV persisten hasta 6 semanas tras suspender.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "tamoxifen", "ultra_long_gt72h", "5–7 días (endoxifeno/N-desmetiltamoxifeno ~14 días)", "4–8 semanas",
        washout_days_min=14.0, washout_driver="active_metabolite_t12",
        active_metabolite_names=("endoxifeno", "N-desmetiltamoxifeno"), active_metabolite_prolongs_tail=True,
    ),
    # --- Irreversible MBI enzyme inactivators (recovery decoupled from parent t½!) ---
    PkTemporalSpec(
        "brivudine", "intermediate_8_24h", "~16 h (pero inhibición irreversible DPD ≥4 semanas)", "No aplica (curso 7 días)",
        washout_days_min=28.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="ALERTA CRÍTICA DPD: aunque brivudina se elimine en horas, su metabolito BVU inactiva irreversiblemente la DPD durante ≥4 semanas — CONTRAINDICADO iniciar 5-FU/capecitabina en ese periodo.",
        active_metabolite_names=("bromoviniluracilo (BVU)",), is_mbi_irreversible_inhibitor=True,
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "nirmatrelvir/ritonavir", "short_2_8h", "Ritonavir ~3–5 h (pero inactivación CYP3A4 persiste 3–5 días)", "Curso 5 días",
        washout_days_min=3.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Ritonavir inactiva CYP3A4 de forma irreversible: esperar ≥3 días (5 días para simvastatina/lovastatina y vigilancia de niveles en tacrolimus) tras la última dosis antes de reanudar sustratos pausados.",
        is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "ritonavir", "short_2_8h", "3–5 h (inactivación CYP3A4 persistente 3–5 días)", "2–3 días",
        washout_days_min=3.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor irreversible (MBI) CYP3A4: la recuperación enzimática tarda 3–5 días tras suspender.",
        is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "cobicistat", "short_2_8h", "3–4 h (inhibición MBI CYP3A4 2–3 días)", "2 días",
        washout_days_min=2.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor MBI de CYP3A4: considerar 48–72 h de recuperación enzimática al suspender.",
        is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "clarithromycin", "short_2_8h", "3–7 h (inhibición MBI CYP3A4 persiste 2–3 días)", "2–3 días",
        washout_days_min=2.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibición irreversible CYP3A4 (MBI): esperar 48–72 h tras finalizar claritromicina antes de reanudar estatinas CYP3A4 o colchicina pausadas.",
        is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "erythromycin", "short_2_8h", "1.5–3 h (inhibición MBI CYP3A4 1–2 días)", "1–2 días",
        washout_days_min=2.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor MBI de CYP3A4: considerar 48 h de recuperación enzimática al suspender.",
        is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "phenelzine", "intermediate_8_24h", "~11 h (pero inhibición irreversible MAO-A/B ≥14 días)", "2 semanas",
        washout_days_min=14.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor irreversible MAO: respetar lavado estricto ≥14 días antes de iniciar ISRS, IRSN, opioides serotoninérgicos o simpaticomiméticos.",
        is_mbi_irreversible_inhibitor=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "tranylcypromine", "short_2_8h", "~2–3 h (pero inhibición irreversible MAO-A/B ≥14 días)", "1–2 semanas",
        washout_days_min=14.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor irreversible MAO: respetar lavado estricto ≥14 días antes de agentes serotoninérgicos o simpaticomiméticos.",
        is_mbi_irreversible_inhibitor=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "paroxetine", "intermediate_8_24h", "~21 h (cinética no lineal + MBI CYP2D6)", "7–10 días",
        washout_days_min=7.0, washout_driver="irreversible_mbi_enzyme",
        washout_clinical_note_es="Inhibidor MBI potente de CYP2D6 y alto riesgo de síndrome de discontinuación: reducir de forma gradual; respetar ≥14 días antes de IMAO.",
        is_nonlinear_pk=True, is_mbi_irreversible_inhibitor=True,
    ),
    PkTemporalSpec(
        "verapamil", "short_2_8h", "4–12 h (inhibición MBI CYP3A4 + metabolito norverapamilo)", "3–4 días",
        washout_days_min=2.0, washout_driver="irreversible_mbi_enzyme",
        active_metabolite_names=("norverapamilo",), is_mbi_irreversible_inhibitor=True,
        release_profile="er_xr_mr_oros",
    ),
    PkTemporalSpec(
        "diltiazem", "short_2_8h", "3–6 h (inhibición MBI CYP3A4)", "2–3 días",
        washout_days_min=2.0, washout_driver="irreversible_mbi_enzyme",
        is_mbi_irreversible_inhibitor=True, release_profile="er_xr_mr_oros",
    ),
    PkTemporalSpec(
        "clopidogrel", "short_2_8h", "Pro-fármaco ~6 h (pero inhibición plaquetaria irreversible 5–7 días)", "3–7 días",
        washout_days_min=5.0, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Inhibición plaquetaria irreversible P2Y12: la recuperación hemostática tarda 5–7 días tras suspender.",
    ),
    PkTemporalSpec(
        "prasugrel", "short_2_8h", "Metabolito ~7 h (inhibición plaquetaria irreversible 7 días)", "3–5 días",
        washout_days_min=7.0, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Inhibición plaquetaria irreversible P2Y12: la recuperación hemostática tarda ~7 días tras suspender.",
    ),
    # --- Transcriptional inducers (7–14 day de-induction rebound lag!) ---
    PkTemporalSpec(
        "rifampin", "short_2_8h", "2–5 h (pero des-inducción CYP/P-gp tarda 7–14 días)", "Auto-inducción 1–2 semanas",
        washout_days_min=14.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Rezago de des-inducción (7–14 días): al suspender rifampicina, la exposición de warfarina, tacrolimus o ACOD sube progresivamente durante 1–2 semanas — vigilar INR/niveles al día 5–14 para evitar rebote tóxico.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "carbamazepine", "intermediate_8_24h", "12–17 h en estado estacionario (auto-inducción 2–4 semanas)", "2–4 semanas (auto-inducción)",
        washout_days_min=14.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Al suspender o rotar carbamazepina, la des-inducción CYP3A4/2C9 tarda 1–2 semanas: vigilar aumento tardío de INR (warfarina) o niveles de concomitantes; repetir nivel valle solo tras completar auto-inducción.",
        active_metabolite_names=("carbamazepina-10,11-epóxido",), icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "phenytoin", "variable_nonlinear", "Variable 12–60+ h (cinética no lineal Michaelis–Menten)", "7–14 días (hasta 3 sem en dosis altas)",
        washout_days_min=14.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Cinética no lineal (pequeños cambios de dosis causan saltos desproporcionados) + des-inducción CYP de 1–2 semanas; en hipoalbuminemia interpretar nivel LIBRE, no solo total.",
        is_nonlinear_pk=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "phenobarbital", "ultra_long_gt72h", "70–100 h (3–5 días)", "2–3 semanas",
        washout_days_min=14.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Vida media muy larga + des-inducción enzimática de 2 semanas al suspender; vigilar rebote en warfarina y sedación residual.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "enzalutamide", "ultra_long_gt72h", "~5.8 días (N-desmetilenzalutamida ~8.6 días)", "~4 semanas",
        washout_days_min=28.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Inductor potente de CYP3A4/2C9/2C19/P-gp con cola prolongada (~1 mes tras suspender).",
        active_metabolite_names=("N-desmetilenzalutamida",), active_metabolite_prolongs_tail=True,
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "st johns wort", "long_24_72h", "Hiperforina ~15–20 h (des-inducción CYP3A4/P-gp 7–14 días)", "1–2 semanas",
        washout_days_min=10.0, washout_driver="induction_deinduction_lag",
        washout_clinical_note_es="Al suspender Hierba de San Juan, las enzimas CYP3A4/P-gp tardan 1–2 semanas en normalizarse: vigilar rebote de niveles en inmunosupresores/anticoagulantes.",
    ),
    # --- Mandatory PD / receptor washouts (ACEi <-> ARNI 36h, PDE5i <-> nitrates) ---
    PkTemporalSpec(
        "sacubitril/valsartan", "intermediate_8_24h", "Sacubitrilato ~11.5 h · Valsartán ~10 h", "3 días",
        washout_days_min=1.5, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="LAVADO OBLIGATORIO ≥36 HORAS entre IECA (enalapril/lisinopril/ramipril) y sacubitril/valsartán para prevenir angioedema grave.",
    ),
    PkTemporalSpec(
        "enalapril", "intermediate_8_24h", "Enalaprilato ~11 h (prolongada en ERC)", "3–4 días",
        washout_days_min=1.5, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Respetar lavado estricto ≥36 horas antes de iniciar sacubitril/valsartán (riesgo de angioedema).",
        active_metabolite_names=("enalaprilato",), active_metabolite_renal_cleared=True,
    ),
    PkTemporalSpec(
        "lisinopril", "intermediate_8_24h", "~12 h (eliminación renal pura; prolongada en ERC)", "3–5 días",
        washout_days_min=1.5, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Respetar lavado estricto ≥36 horas antes de iniciar sacubitril/valsartán (riesgo de angioedema).",
    ),
    PkTemporalSpec(
        "ramipril", "intermediate_8_24h", "Ramiprilato ~13–17 h", "4 días",
        washout_days_min=1.5, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Respetar lavado estricto ≥36 horas antes de iniciar sacubitril/valsartán (riesgo de angioedema).",
        active_metabolite_names=("ramiprilato",), active_metabolite_renal_cleared=True,
    ),
    PkTemporalSpec(
        "perindopril", "long_24_72h", "Perindoprilato fase efectiva ~17–30 h", "4–7 días",
        washout_days_min=1.5, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="Respetar lavado estricto ≥36 horas antes de iniciar sacubitril/valsartán.",
        active_metabolite_names=("perindoprilato",), active_metabolite_renal_cleared=True,
    ),
    PkTemporalSpec(
        "tadalafil", "long_24_72h", "~17.5 h (efecto vasodilatador hasta 36–48 h)", "5 días (uso diario)",
        washout_days_min=2.0, washout_driver="parent_t12",
        washout_clinical_note_es="NO administrar nitratos cardíacos hasta pasadas al menos 48 horas desde la última toma de tadalafilo.",
    ),
    PkTemporalSpec(
        "sildenafil", "short_2_8h", "~3–5 h", "1 día",
        washout_days_min=1.0, washout_driver="parent_t12",
        washout_clinical_note_es="NO administrar nitratos cardíacos hasta pasadas al menos 24 horas desde la última toma de sildenafilo.",
        tmax_band="rapid_lt1h",
    ),
    # --- NTI, Steady-state TDM horizons, renal accumulation & GLP-1 / long-acting drugs ---
    PkTemporalSpec(
        "digoxin", "long_24_72h", "36–48 h (4–6 días en ERC grave)", "7–14 días (hasta 3 sem en ERC grave)",
        washout_days_min=4.0, washout_driver="parent_t12",
        washout_clinical_note_es="Acumulación lenta en ERC: no esperar estabilidad ni repetir digoxinemia valle antes de 7–14 días tras un cambio de dosis o al retirar inhibidores P-gp.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "lithium", "intermediate_8_24h", "18–24 h (36–50 h en anciano/ERC)", "5–7 días (valle 12 h post-dosis)",
        washout_days_min=3.0, washout_driver="parent_t12",
        washout_clinical_note_es="Controlar litemia valle (12 h post-dosis) 5–7 días tras cualquier ajuste de dosis o cambio de AINE/diurético/IECA/ARA-II.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "warfarin", "long_24_72h", "36–42 h (efecto sobre factores II/VII/IX/X 3–5 días)", "5–7 días (revisión INR)",
        washout_days_min=4.0, washout_driver="pd_turnover_receptors",
        washout_clinical_note_es="El cambio en INR tarda 3–5 días en estabilizarse tras modificar dosis o añadir/retirar inhibidores/inductores CYP2C9.",
        glp1_gastric_emptying_sensitive=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "acenocoumarol", "intermediate_8_24h", "8–11 h (efecto anticoagulante 2–4 días)", "3–5 días (revisión INR)",
        washout_days_min=2.0, washout_driver="pd_turnover_receptors",
        glp1_gastric_emptying_sensitive=True,
    ),
    PkTemporalSpec(
        "tacrolimus", "intermediate_8_24h", "12–18 h (variable por CYP3A5)", "3–5 días (valle C0)",
        washout_days_min=2.0, washout_driver="parent_t12",
        washout_clinical_note_es="Repetir nivel valle (C0) a los 3–5 días tras cualquier cambio de inhibidor/inductor CYP3A4.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "cyclosporine", "intermediate_8_24h", "8–18 h", "3–5 días (valle C0 / C2)",
        washout_days_min=2.0, washout_driver="parent_t12",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "valproic acid", "intermediate_8_24h", "9–16 h", "3–5 días (medir fracción libre en hipoalbuminemia)",
        washout_days_min=2.0, washout_driver="parent_t12",
        washout_clinical_note_es="Inhibe UGT1A4 (lamotrigina) y en hipoalbuminemia el nivel total subestima la fracción libre activa.",
    ),
    PkTemporalSpec(
        "lamotrigine", "long_24_72h", "24–35 h (~60 h con valproato; ~14 h con inductores)", "5–7 días (titulación lenta obligatoria en semanas)",
        washout_days_min=3.0, washout_driver="parent_t12",
        washout_clinical_note_es="Requiere titulación lenta en semanas para prevenir SJS/TEN; si se suspende >5 vidas medias (~5 días), reiniciar desde dosis inicial.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "voriconazole", "variable_nonlinear", "Variable ~6–12 h (cinética no lineal saturable)", "5–7 días (valle TDM)",
        washout_days_min=2.0, washout_driver="parent_t12",
        is_nonlinear_pk=True,
    ),
    PkTemporalSpec(
        "levothyroxine", "ultra_long_gt72h", "6–7 días", "6–8 semanas (control TSH)",
        glp1_gastric_emptying_sensitive=True,
    ),
    PkTemporalSpec(
        "amlodipine", "long_24_72h", "35–50 h", "7–10 días",
        washout_days_min=3.0, washout_driver="parent_t12",
        washout_clinical_note_es="Vida media larga (35–50 h): en hipotensión o shock en UCI su efecto persiste 24–48 h tras suspender.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "piroxicam", "long_24_72h", "50–70 h", "7–12 días",
        washout_days_min=5.0, washout_driver="parent_t12",
        washout_clinical_note_es="AINE de vida media muy larga (~50–70 h): el riesgo GI y renal persiste varios días tras suspender.",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "tenoxicam", "long_24_72h", "60–75 h", "10–14 días",
        washout_days_min=5.0, washout_driver="parent_t12",
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "glibenclamide", "intermediate_8_24h", "4–10 h (metabolitos activos renales acumulan 24–72 h en ERC)", "2–3 días",
        washout_days_min=2.0, washout_driver="active_metabolite_t12",
        washout_clinical_note_es="Metabolitos activos de eliminación renal causan hipoglucemia prolongada (24–72 h) en ERC o adulto mayor.",
        active_metabolite_names=("4-trans-hidroxiglibenclamida",), active_metabolite_renal_cleared=True,
        active_metabolite_prolongs_tail=True, icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "morphine", "short_2_8h", "2–4 h (pero M6G/M3G renales acumulan horas/días en ERC)", "1–2 días (prolongado en ERC)",
        active_metabolite_names=("M6G", "M3G"), active_metabolite_renal_cleared=True, active_metabolite_prolongs_tail=True,
    ),
    PkTemporalSpec(
        "meperidine", "short_2_8h", "3–5 h (normeperidina 15–30+ h renal, neurotóxica)", "No apta uso repetido",
        active_metabolite_names=("normeperidina",), active_metabolite_renal_cleared=True, active_metabolite_prolongs_tail=True,
        icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "allopurinol", "short_2_8h", "1–2 h (oxipurinol renal 18–30 h; >50 h en ERC)", "5–7 días (más largo en ERC)",
        active_metabolite_names=("oxipurinol",), active_metabolite_renal_cleared=True, active_metabolite_prolongs_tail=True,
    ),
    PkTemporalSpec(
        "semaglutide", "ultra_long_gt72h", "~7 días (1 semana)", "4–5 semanas",
        washout_days_min=7.0, washout_driver="parent_t12",
        washout_clinical_note_es="Vida media de ~7 días + enlentecimiento del vaciamiento gástrico: considerar ventana pre-procedimiento/NPO (ASA) y retraso de Tmax de fármacos orales concomitantes.",
        release_profile="depot_long_acting", icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "tirzepatide", "ultra_long_gt72h", "~5 días", "4 semanas",
        washout_days_min=7.0, washout_driver="parent_t12",
        washout_clinical_note_es="Enlentece el vaciamiento gástrico (reduce Cmax/retrasa Tmax de anticonceptivos orales durante 4 sem tras inicio o escalada y de fármacos orales de acción rápida).",
        release_profile="depot_long_acting", icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "dulaglutide", "ultra_long_gt72h", "~5 días", "2–4 semanas",
        washout_days_min=7.0, washout_driver="parent_t12",
        release_profile="depot_long_acting", icu_titration_agility="low_sluggish",
    ),
    PkTemporalSpec(
        "liraglutide", "intermediate_8_24h", "~13 h", "3 días",
        washout_days_min=1.0, washout_driver="parent_t12",
    ),
    PkTemporalSpec(
        "azithromycin", "long_24_72h", "68 h (vida media tisular prolongada)", "3–5 días (efecto QTc persiste días tras acabar)",
        washout_days_min=5.0, washout_driver="parent_t12",
        washout_clinical_note_es="Cola tisular de ~68 h: la contribución al QTc persiste varios días tras terminar un curso corto de 3–5 días.",
    ),
    PkTemporalSpec(
        "clozapine", "intermediate_8_24h", "12–16 h", "3–5 días (titulación lenta; vigilar cambio de tabaquismo/CYP1A2)",
        washout_days_min=2.0, washout_driver="parent_t12", icu_titration_agility="low_sluggish",
    ),
    # --- Cmax-driven peak side-effect / ER release / GLP-1 Tmax sensitive agents ---
    PkTemporalSpec(
        "doxazosin", "intermediate_8_24h", "~22 h", "4–5 días",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "tamsulosin", "intermediate_8_24h", "10–15 h (liberación modificada)", "4–5 días",
        release_profile="er_xr_mr_oros", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "prazosin", "short_2_8h", "2–4 h", "1 día",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "terazosin", "intermediate_8_24h", "9–12 h", "2–3 días",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "trazodone", "short_2_8h", "5–9 h", "2 días",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "zolpidem", "short_2_8h", "2–3 h", "1 día",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True, glp1_gastric_emptying_sensitive=True,
    ),
    PkTemporalSpec(
        "zopiclone", "short_2_8h", "4–6 h", "1–2 días",
        tmax_band="rapid_lt1h", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "nifedipine", "short_2_8h", "2–5 h (OROS liberación osmótica: NO triturar)", "2 días",
        release_profile="er_xr_mr_oros", cmax_driven_toxicity=True,
    ),
    PkTemporalSpec(
        "dabigatran", "intermediate_8_24h", "12–17 h (25–34 h en ERC grave; NO abrir cápsula: +75% biodisponibilidad)", "3 días",
        release_profile="ec_dr_gastroresistant",
    ),
    PkTemporalSpec(
        "ethinyl estradiol", "intermediate_8_24h", "10–20 h", "4–5 días",
        glp1_gastric_emptying_sensitive=True,
    ),
    # --- Agile short-t½ ICU / reversible / clean alternatives ---
    PkTemporalSpec(
        "esmolol", "ultra_short_lt2h", "~9 min (esterasas eritrocitarias)", "5–10 min (infusión IV)",
        tmax_band="iv_immediate", release_profile="iv_titratable", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "heparin", "ultra_short_lt2h", "1–2 h (reversible con protamina)", "6 h (aPTT)",
        tmax_band="iv_immediate", release_profile="iv_titratable", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "enoxaparin", "short_2_8h", "4–7 h (se prolonga en ERC/LRA; reversión parcial)", "2 días",
        icu_titration_agility="standard",
    ),
    PkTemporalSpec(
        "nicardipine", "short_2_8h", "2–4 h (titulable IV)", "Horas",
        tmax_band="iv_immediate", release_profile="iv_titratable", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "fentanyl", "short_2_8h", "2–4 h IV (sin metabolitos renales activos)", "Horas IV (2–3 d en parche)",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "hydromorphone", "short_2_8h", "2–3 h (menor acumulación renal que morfina)", "1 día",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "propofol", "ultra_short_lt2h", "Distribución 2–8 min (despertar rápido)", "Minutos (infusión IV)",
        tmax_band="iv_immediate", release_profile="iv_titratable", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "dexmedetomidine", "short_2_8h", "~2 h", "Horas (infusión IV)",
        tmax_band="iv_immediate", release_profile="iv_titratable", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "lorazepam", "intermediate_8_24h", "10–15 h (glucuronidación UGT2B7 pura, sin metabolitos activos)", "2–3 días",
        icu_titration_agility="standard",
    ),
    PkTemporalSpec(
        "oxazepam", "short_2_8h", "5–10 h (UGT2B7 pura, sin metabolitos activos)", "1–2 días",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "temazepam", "intermediate_8_24h", "8–15 h (UGT2B7 pura, sin metabolitos activos)", "2–3 días",
        icu_titration_agility="standard",
    ),
    PkTemporalSpec(
        "acetaminophen", "short_2_8h", "2–3 h", "1 día",
        tmax_band="rapid_lt1h", glp1_gastric_emptying_sensitive=True, icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "ibuprofen", "short_2_8h", "2–4 h", "1 día",
        tmax_band="rapid_lt1h", glp1_gastric_emptying_sensitive=True, icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "pantoprazole", "short_2_8h", "~1–2 h (efecto antisecretor 24 h)", "2–3 días",
        release_profile="ec_dr_gastroresistant", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "rabeprazole", "short_2_8h", "~1–2 h (vía no enzimática predominante)", "2–3 días",
        release_profile="ec_dr_gastroresistant", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "famotidine", "short_2_8h", "2.5–4 h (ajustar en ERC grave)", "1 día",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "pravastatin", "short_2_8h", "1.5–2 h (sin metabolismo CYP450)", "1–2 días",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "rosuvastatin", "intermediate_8_24h", "~19 h (no sustrato CYP3A4)", "4–5 días",
    ),
    PkTemporalSpec(
        "levetiracetam", "short_2_8h", "6–8 h (hidrólisis no-CYP; ajustar en ERC)", "2 días",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "lacosamide", "intermediate_8_24h", "~13 h (bajo potencial de interacción CYP)", "3 días",
    ),
    PkTemporalSpec(
        "desvenlafaxine", "intermediate_8_24h", "~11 h (UGT directa; sin dependencia CYP2D6)", "4–5 días",
        release_profile="er_xr_mr_oros",
    ),
    PkTemporalSpec(
        "linagliptin", "intermediate_8_24h", "Efectiva ~12 h (eliminación biliar; sin ajuste renal)", "3 días",
    ),
    PkTemporalSpec(
        "gliclazide", "intermediate_8_24h", "10–12 h (sin metabolitos activos renales)", "2–3 días",
        release_profile="er_xr_mr_oros",
    ),
    PkTemporalSpec(
        "repaglinide", "ultra_short_lt2h", "~1 h (prandial, aclaramiento hepático rápido)", "Horas",
        tmax_band="rapid_lt1h", icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "metformin", "short_2_8h", "4–6 h (acumula en ERC grave/LRA)", "1–2 días",
        icu_titration_agility="high_agile",
    ),
    PkTemporalSpec(
        "gabapentin", "short_2_8h", "5–7 h (hasta 50–130 h en anuria)", "1–2 días (semanas en ERC grave)",
    ),
    PkTemporalSpec(
        "pregabalin", "short_2_8h", "6 h (prolongada en ERC grave)", "1–2 días",
    ),
)

PK_TEMPORAL_TIER1: dict[str, PkTemporalSpec] = {s.inn_en: s for s in _RAW_SPECS}
