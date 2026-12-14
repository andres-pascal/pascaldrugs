"""Layer 2B: Regimen Coherence Engine — Therapeutic Goal Groups, Positive Synergies, Prescribing Cascades, START Gaps & SADMANS Sick-Day Rules."""

from app.data.cyp_phenoconversion import PD_RISK_TAGS
from app.schemas import (
    CareContextInput,
    MonitoringOrder,
    NormalizedDrug,
    PatientProfileInput,
    RegimenCoherenceSummary,
    RegimenOptimizationPrompt,
    SynergyExplanation,
    TherapeuticGoalGroup,
    TimelineMilestone,
)

_PPI_INNS = {"omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole"}
_ACUTE_ABX_INNS = {
    "clarithromycin", "amoxicillin", "clavulanic acid", "metronidazole", "tetracycline",
    "doxycycline", "levofloxacin", "ciprofloxacin", "azithromycin", "sulfamethoxazole",
    "trimethoprim", "nitrofurantoin", "cefadroxil", "cephalexin", "clindamycin", "fosfomycin",
    "cefuroxime", "erythromycin",
}
_SGLT2_INNS = {"empagliflozin", "dapagliflozin"}
_BETA_BLOCKER_INNS = {"metoprolol", "bisoprolol", "carvedilol", "nebivolol", "atenolol", "propranolol"}
_STATIN_INNS = {"atorvastatin", "simvastatin", "rosuvastatin", "pravastatin"}
_BENZO_Z_INNS = {"diazepam", "clonazepam", "lorazepam", "alprazolam", "bromazepam", "lormetazepam", "clorazepate", "clotiazepam", "zolpidem", "zopiclone"}
_SSRI_SNRI_INNS = {"sertraline", "escitalopram", "citalopram", "fluoxetine", "paroxetine", "fluvoxamine", "venlafaxine", "desvenlafaxine", "duloxetine", "mirtazapine"}
_NSAID_INNS = {"ibuprofen", "naproxen", "meloxicam", "celecoxib", "dexketoprofen", "diclofenac", "ketoprofen", "ketorolac", "etoricoxib", "nimesulide", "lysine clonixinate", "aceclofenac"}
_ANTICOAG_INNS = {"warfarin", "acenocoumarol", "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin"}
_DIABETES_INNS = {"metformin", "glibenclamide", "gliclazide", "glimepiride", "repaglinide", "empagliflozin", "dapagliflozin", "semaglutide", "tirzepatide", "liraglutide", "sitagliptin", "linagliptin", "vildagliptin"}
_RAAS_INNS = {"enalapril", "ramipril", "lisinopril", "perindopril", "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan", "sacubitril/valsartan"}
_DIURETIC_INNS = {"furosemide", "hydrochlorothiazide", "chlorthalidone", "spironolactone", "eplerenone", "indapamide", "torasemide"}
_ANTIHYP_INNS = _RAAS_INNS | _DIURETIC_INNS | _BETA_BLOCKER_INNS | {"amlodipine", "nifedipine", "lercanidipine", "methyldopa"}
_HIV_NRTI_INNS = {"abacavir", "lamivudine", "emtricitabine", "tenofovir disoproxil", "tenofovir alafenamide", "zidovudine"}
_HIV_BOOSTER_INNS = {"ritonavir", "cobicistat"}
_HIV_BOOSTED_TARGET_INNS = {"darunavir", "atazanavir", "lopinavir", "elvitegravir", "nirmatrelvir"}
_HIV_ANCHOR_INNS = {"darunavir", "atazanavir", "lopinavir", "dolutegravir", "bictegravir", "elvitegravir", "doravirine", "rilpivirine", "efavirenz"}


def _detect_synergies(drugs: list[NormalizedDrug]) -> list[SynergyExplanation]:
    by_inn = {d.inn_en: d for d in drugs}
    inns = set(by_inn.keys())
    synergies: list[SynergyExplanation] = []

    # 1. H. pylori eradication team (triple or bismuth quadruple / Pylera + PPI)
    ppi_list = [d for d in drugs if d.inn_en in _PPI_INNS]
    has_ppi = bool(ppi_list)
    hp_triple = has_ppi and "clarithromycin" in inns and "amoxicillin" in inns
    hp_quad = has_ppi and bool(inns & {"bismuth subcitrate", "bismuth subsalicylate"}) and (
        ("metronidazole" in inns and "tetracycline" in inns) or "clarithromycin" in inns
    )
    if hp_quad or hp_triple:
        # Exclude duplicate chronic PPI from synergy team so we NEVER say two PPIs "are not repeated"!
        chosen_ppi = next((p for p in ppi_list if p.purpose_code == "h_pylori" or not p.is_chronic), ppi_list[0])
        has_dup_ppi = len(ppi_list) >= 2
        team_inns = [chosen_ppi.inn_es] + [
            d.inn_es for d in drugs
            if d.inn_en in {"clarithromycin", "amoxicillin", "metronidazole", "tetracycline", "bismuth subcitrate", "bismuth subsalicylate"}
        ]
        dup_note = (
            f" (Importante: tienes 2 protectores gástricos en tu lista — confirma cuál único dejar y suspende el duplicado.)"
            if has_dup_ppi
            else ""
        )
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_h_pylori",
                title_es="Equipo de erradicación de H. pylori",
                drugs_es=team_inns,
                patient_explanation_es=(
                    "Estos medicamentos trabajan en equipo: un protector gástrico baja el ácido para que la bacteria quede vulnerable "
                    "y los antibióticos no se destruyan, mientras los antibióticos"
                    + (" y el bismuto" if hp_quad else "")
                    + f" atacan a H. pylori desde frentes distintos para evitar resistencia.{dup_note}"
                ),
                clinical_rationale_es=(
                    "Sinergia Maastricht VI: supresión ácida (pH >6) induce replicación bacteriana y estabilidad antibiótica + "
                    "doble/triple cobertura bactericida."
                ),
            )
        )

    # 1B. Diabetes combined synergy (Metformin + GLP-1 / SGLT2)
    glp1_sglt2 = [d for d in drugs if d.inn_en in ({"semaglutide", "tirzepatide", "liraglutide"} | _SGLT2_INNS)]
    if "metformin" in inns and glp1_sglt2:
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_dm2_combo",
                title_es="Equipo combinado para glucosa y protección metabólica",
                drugs_es=[by_inn["metformin"].inn_es, glp1_sglt2[0].inn_es],
                patient_explanation_es=(
                    f"{by_inn['metformin'].inn_es} y {glp1_sglt2[0].inn_es} se combinan habitualmente porque actúan por mecanismos complementarios "
                    "para controlar el azúcar (HbA1c) y cuidar el corazón/peso con bajo riesgo de bajadas bruscas de azúcar."
                ),
                clinical_rationale_es="Terapia combinada ADA/EASD de primera línea (metformina + agonista GLP-1 o iSGLT2).",
            )
        )

    # 1C. HIV Combined Antiretroviral Therapy (WHO / DHHS / EACS) & Intentional PK Boosting
    hiv_nrtis = [d for d in drugs if d.inn_en in _HIV_NRTI_INNS]
    hiv_anchors = [d for d in drugs if d.inn_en in _HIV_ANCHOR_INNS]
    hiv_boosters = [d for d in drugs if d.inn_en in _HIV_BOOSTER_INNS]
    hiv_boosted_targets = [d for d in drugs if d.inn_en in _HIV_BOOSTED_TARGET_INNS]
    is_full_hiv_combo = (
        (len(hiv_nrtis) >= 2 and bool(hiv_anchors))
        or {"dolutegravir", "lamivudine"}.issubset(inns)
        or {"dolutegravir", "rilpivirine"}.issubset(inns)
    )
    if is_full_hiv_combo:
        hiv_team_objs = hiv_anchors + hiv_boosters + hiv_nrtis
        hiv_team_names = list(dict.fromkeys(d.inn_es for d in hiv_team_objs))
        has_boost = bool(hiv_boosters and hiv_boosted_targets)
        boost_pat = (
            f" Además, {hiv_boosters[0].inn_es} potencia intencionalmente a {hiv_boosted_targets[0].inn_es} para mantener niveles activos todo el día (no es un error ni una alerta entre ellos; solo obliga a revisar cualquier otro remedio externo que agregues)."
            if has_boost
            else ""
        )
        boost_clin = (
            f" Incluye potenciación farmacocinética deliberada ({hiv_boosters[0].inn_es} + {hiv_boosted_targets[0].inn_es}) vía CYP3A4: no suspender ni separar; cribar fármacos externos concomitantes."
            if has_boost
            else ""
        )
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_hiv_art_regimen",
                title_es="Esquema antirretroviral combinado para VIH (guías OMS / DHHS / EACS)",
                drugs_es=hiv_team_names,
                patient_explanation_es=(
                    "Estos medicamentos antirretrovirales trabajan juntos a propósito desde frentes distintos para mantener el VIH "
                    f"controlado (carga viral indetectable) y evitar resistencia.{boost_pat} Mantén las tomas constantes sin suspender por tu cuenta."
                ),
                clinical_rationale_es=(
                    "Terapia antirretroviral combinada (TAR) acorde a guías OMS / DHHS / EACS (base nucleosídica ITIAN + tercer agente ancla o terapia dual validada)."
                    f"{boost_clin}"
                ),
            )
        )
    elif hiv_boosters and hiv_boosted_targets:
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_pk_boosting",
                title_es="Potenciación farmacocinética intencional (trabajan juntos a propósito)",
                drugs_es=[hiv_boosted_targets[0].inn_es, hiv_boosters[0].inn_es],
                patient_explanation_es=(
                    f"{hiv_boosters[0].inn_es} se toma a propósito junto a {hiv_boosted_targets[0].inn_es} para que el antiviral dure más tiempo "
                    "y mantenga niveles eficaces en tu cuerpo. NO los separes ni los suspendas; solo recuerda revisar cualquier otro medicamento o suplemento que agregues."
                ),
                clinical_rationale_es=(
                    f"Potenciación farmacocinética intencional ({hiv_boosted_targets[0].inn_es} + {hiv_boosters[0].inn_es}) por inhibición deliberada de CYP3A4 "
                    "según guías OMS / DHHS / EACS / fichas FDA-EMA. Cribar toda medicación externa añadida."
                ),
            )
        )

    # 2B. Rheumatology protective co-therapy: Methotrexate + Folic Acid (taken on DIFFERENT days!)
    if {"methotrexate", "folic acid"}.issubset(inns):
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_mtx_folate",
                title_es="Protección obligatoria con Ácido fólico junto a Metotrexato (en días distintos)",
                drugs_es=[by_inn["methotrexate"].inn_es, by_inn["folic acid"].inn_es],
                patient_explanation_es=(
                    "El ácido fólico se indica a propósito junto al metotrexato semanal para proteger la boca, el estómago, el hígado "
                    "y la sangre de efectos adversos. Se toma en días distintos al metotrexato (usualmente 24–48 h después, nunca el mismo día)."
                ),
                clinical_rationale_es="Co-terapia protectora estándar ACR/EULAR: suplementación de folato reduce mucositis, hepatotoxicidad y citopenias sin restar eficacia antirreumática cuando se administra en días separados del MTX.",
            )
        )

    # 2. Post-ACS / Stent Cardiovascular Shield (DAPT ± Statin ± Compatible PPI)
    if {"aspirin", "clopidogrel"}.issubset(inns):
        team = [by_inn["aspirin"].inn_es, by_inn["clopidogrel"].inn_es]
        statin_hit = [by_inn[i].inn_es for i in _STATIN_INNS if i in inns]
        safe_gastro = [by_inn[i].inn_es for i in ("pantoprazole", "rabeprazole", "famotidine") if i in inns]
        team.extend(statin_hit[:1] + safe_gastro[:1])
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_dapt_cv",
                title_es="Escudo arterial combinado (trabajan en equipo para proteger arterias/stent)",
                drugs_es=team,
                patient_explanation_es=(
                    "Aspirina y clopidogrel bloquean dos vías distintas de las plaquetas para impedir que se formen coágulos"
                    + (f"; {statin_hit[0]} estabiliza las paredes arteriales" if statin_hit else "")
                    + (f" y {safe_gastro[0]} protege el estómago sin frenar al clopidogrel." if safe_gastro else ".")
                ),
                clinical_rationale_es="Doble antiagregación plaquetaria (COX-1 + P2Y12) ± estabilización de placa (estatina) ± gastroprotección no inhibidora CYP2C19.",
            )
        )

    # 3. Combined Antihypertensive Therapy (RAAS + Amlodipine OR RAAS + HCTZ)
    raas_hits = [by_inn[i] for i in _RAAS_INNS if i in inns]
    if len(raas_hits) == 1:
        raas_d = raas_hits[0]
        if "amlodipine" in inns:
            synergies.append(
                SynergyExplanation(
                    synergy_id="synergy_htn_raas_ccb",
                    title_es="Control combinado de presión arterial (mecanismos complementarios)",
                    drugs_es=[raas_d.inn_es, by_inn["amlodipine"].inn_es],
                    patient_explanation_es=(
                        f"{raas_d.inn_es} y Amlodipino bajan la presión por dos caminos distintos con menos dosis; "
                        f"además, {raas_d.inn_es} suele ayudar a disminuir la hinchazón de tobillos que a veces produce amlodipino."
                    ),
                    clinical_rationale_es="Combinación preferente ESC/ESH & MINSAL: sinergia hipotensora + atenuación de edema maleolar precapilar por venodilatación IECA/ARA-II.",
                )
            )
        elif "hydrochlorothiazide" in inns:
            synergies.append(
                SynergyExplanation(
                    synergy_id="synergy_htn_raas_thiazide",
                    title_es="Control combinado de presión arterial (se equilibran mutuamente)",
                    drugs_es=[raas_d.inn_es, by_inn["hydrochlorothiazide"].inn_es],
                    patient_explanation_es=(
                        f"{raas_d.inn_es} e Hidroclorotiazida se complementan muy bien para controlar la presión "
                        f"y además equilibran el balance de potasio (uno tiende a retenerlo y el otro a eliminarlo)."
                    ),
                    clinical_rationale_es="Combinación estándar IECA/ARA-II + tiazida con compensación parcial de kalemia.",
                )
            )

    # 4. Heart Failure Neurohormonal Team (RAAS + Beta-blocker + Spironolactone/SGLT2)
    bb_hits = [by_inn[i] for i in _BETA_BLOCKER_INNS if i in inns]
    sglt2_hits = [by_inn[i] for i in _SGLT2_INNS if i in inns]
    if raas_hits and bb_hits and ("spironolactone" in inns or sglt2_hits):
        hf_team = [raas_hits[0].inn_es, bb_hits[0].inn_es]
        if "spironolactone" in inns:
            hf_team.append(by_inn["spironolactone"].inn_es)
        if sglt2_hits:
            hf_team.append(sglt2_hits[0].inn_es)
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_heart_failure",
                title_es="Terapia combinada de protección cardíaca",
                drugs_es=hf_team,
                patient_explanation_es=(
                    "Estos medicamentos suelen recetarse juntos a propósito para reducir el esfuerzo del corazón, "
                    "prevenir retención de líquidos y protegerlo a largo plazo."
                ),
                clinical_rationale_es="Bloqueo neurohormonal combinado (pilares ESC/AHA en IC con FE reducida/preservada); vigilar PA, TFG y K+.",
            )
        )

    # 5. Dual Lipid Lowering (Statin + Ezetimibe)
    statin_hits = [by_inn[i] for i in _STATIN_INNS if i in inns]
    if len(statin_hits) == 1 and "ezetimibe" in inns:
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_lipid_dual",
                title_es="Control reforzado de colesterol (hígado + intestino)",
                drugs_es=[statin_hits[0].inn_es, by_inn["ezetimibe"].inn_es],
                patient_explanation_es=(
                    f"{statin_hits[0].inn_es} baja el colesterol que fabrica el hígado y Ezetimiba frena el que se absorbe en el intestino: "
                    f"logran metas más exigentes sin tener que subir tanto la dosis de estatina."
                ),
                clinical_rationale_es="Sinergia hipolipemiante dual (inhibición HMG-CoA reductasa + NPC1L1).",
            )
        )

    # 6. Gout Initiation (Allopurinol + Colchicine)
    if {"allopurinol", "colchicine"}.issubset(inns):
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_gout_init",
                title_es="Inicio coordinado para gota (bajar ácido úrico + evitar brotes)",
                drugs_es=[by_inn["allopurinol"].inn_es, by_inn["colchicine"].inn_es],
                patient_explanation_es=(
                    "Al empezar alopurinol pueden aparecer ataques pasajeros de gota mientras baja el ácido úrico; "
                    "por eso a veces se indica colchicina en dosis baja por unos meses. Confirma con tu médico hasta cuándo mantener la colchicina."
                ),
                clinical_rationale_es="Profilaxis de brotes con colchicina al inicio de terapia hipouricemiante (ACR/EULAR); definir horizonte temporal.",
            )
        )

    # 7. Antimicrobial synergies (Amox+Clav, Cotrimoxazole)
    if {"amoxicillin", "clavulanic acid"}.issubset(inns):
        synergies.append(
            SynergyExplanation(
                synergy_id="synergy_amox_clav",
                title_es="Antibiótico con escudo protector (Amoxicilina + Ácido clavulánico)",
                drugs_es=[by_inn["amoxicillin"].inn_es, by_inn["clavulanic acid"].inn_es],
                patient_explanation_es="El ácido clavulánico bloquea las defensas de las bacterias para que la amoxicilina pueda actuar con eficacia.",
                clinical_rationale_es="Inhibición de betalactamasas ampliando el espectro de amoxicilina.",
            )
        )

    return synergies


def _detect_optimization_prompts(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    care_context: CareContextInput,
) -> list[RegimenOptimizationPrompt]:
    by_inn = {d.inn_en: d for d in drugs}
    inns = set(by_inn.keys())
    prompts: list[RegimenOptimizationPrompt] = []
    has_gastroprotect = bool(inns & (_PPI_INNS | {"famotidine"}))

    # --- A. 6 PRESCRIBING CASCADES ---
    # 1. Amlodipine -> ankle edema -> Furosemide / HCTZ
    if "amlodipine" in inns and bool(inns & {"furosemide", "hydrochlorothiazide"}):
        diur = by_inn.get("furosemide") or by_inn.get("hydrochlorothiazide")
        assert diur is not None
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="cascade_amlodipine_diuretic",
                prompt_type="prescribing_cascade",
                prm_category="need",
                title_es="Posible cascada de prescripción: Amlodipino + Diurético",
                drugs_es=[by_inn["amlodipine"].inn_es, diur.inn_es],
                patient_explanation_es=(
                    f"El amlodipino a veces hincha los tobillos y, en algunos casos, se agrega {diur.inn_es} para deshincharlos "
                    f"en lugar de ajustar el amlodipino (el diurético suele ayudar poco para ese tipo de hinchazón)."
                ),
                when_intentional_es=(
                    f"Es completamente normal tomar ambos si {diur.inn_es} fue indicado para controlar tu presión, corazón o riñones."
                ),
                shared_decision_question_es=(
                    f"¿{diur.inn_es} forma parte de mi tratamiento de base de presión/corazón o se sumó por hinchazón de pies asociada a amlodipino?"
                ),
                clinical_rationale_es=(
                    "Cascada clásica (Rochon/STOPP): edema maleolar por vasodilatación precapilar de BCC tratado con diurético de asa/tiazida; "
                    "valorar asociación con IECA/ARA-II o reducción de dosis si no hay sobrecarga de volumen."
                ),
            )
        )

    # 2. Enalapril -> dry cough -> Codeine
    if {"enalapril", "codeine"}.issubset(inns):
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="cascade_enalapril_codeine",
                prompt_type="prescribing_cascade",
                prm_category="need",
                title_es="Posible cascada: Enalapril + Codeína (¿tos seca?)",
                drugs_es=[by_inn["enalapril"].inn_es, by_inn["codeine"].inn_es],
                patient_explanation_es=(
                    "El enalapril produce una tos seca persistente en algunas personas. Si la codeína se indicó para calmar esa tos, "
                    "suele ser más seguro conversar cambiar enalapril por otro remedio de la presión (como losartán)."
                ),
                when_intentional_es="Si la codeína fue indicada por un dolor agudo puntual y no tienes tos seca, esta alerta no aplica.",
                shared_decision_question_es="Si estoy con tos seca, ¿podría deberse al enalapril y convenir evaluar un cambio a losartán?",
                clinical_rationale_es="Cascada IECA → tos mediada por bradicinina → antitusivo opioide; considerar transición a ARA-II.",
            )
        )

    # 3. Chronic PPI + Chronic Metformin -> additive Vitamin B12 deficiency
    chronic_ppis = [d for d in drugs if d.inn_en in _PPI_INNS and d.is_chronic]
    metf = by_inn.get("metformin")
    if chronic_ppis and metf and metf.is_chronic:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="cascade_ppi_metformin_b12",
                prompt_type="prescribing_cascade",
                prm_category="safety",
                title_es="Vigilancia nutricional: Protector gástrico + Metformina de uso prolongado (Vitamina B12)",
                drugs_es=[chronic_ppis[0].inn_es, metf.inn_es],
                patient_explanation_es=(
                    "Tomar metformina junto a un protector gástrico durante meses o años puede bajar gradualmente la Vitamina B12 "
                    "(causando cansancio u hormigueo en pies que a veces se confunde con neuropatía)."
                ),
                when_intentional_es="Ambos medicamentos se combinan con frecuencia de forma segura; solo conviene revisar B12 en exámenes anuales.",
                shared_decision_question_es="Como llevo tiempo con metformina y protector gástrico, ¿conviene incluir Vitamina B12 en mis próximos exámenes de sangre?",
                clinical_rationale_es="Malabsorción aditiva de cobalamina (metformina + hipoclorhidria por IBP); ADA/STOPP sugieren cribado periódico de Vitamina B12.",
            )
        )

    # 4. NSAID + Antihypertensive (blood pressure loss of control)
    nsaid_hits = [by_inn[i] for i in _NSAID_INNS if i in inns]
    antihyp_hits = [by_inn[i] for i in _ANTIHYP_INNS if i in inns]
    if nsaid_hits and antihyp_hits:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="cascade_nsaid_htn",
                prompt_type="prescribing_cascade",
                prm_category="effectiveness",
                title_es="Los antiinflamatorios pueden restar efecto a tu remedio de la presión",
                drugs_es=[nsaid_hits[0].inn_es, antihyp_hits[0].inn_es],
                patient_explanation_es=(
                    f"{nsaid_hits[0].inn_es} hace retener sal y agua y puede subir la presión arterial, haciendo parecer que "
                    f"{antihyp_hits[0].inn_es} no está funcionando bien."
                ),
                when_intentional_es="Un uso muy breve (1–3 días) en personas con presión controlada y riñón sano suele ser manejable con precaución.",
                shared_decision_question_es=f"Para aliviar mi dolor sin subir la presión ni exigir al riñón, ¿conviene preferir paracetamol en lugar de {nsaid_hits[0].inn_es}?",
                clinical_rationale_es="Antagonismo hemodinámico por inhibición de prostaglandinas renales (AINEs elevan PAS ~3–6 mmHg y desencadenan escalada antihipertensiva).",
            )
        )

    # 5. SSRI/SNRI + Chronic Benzodiazepine / Zolpidem
    ssri_hits = [by_inn[i] for i in _SSRI_SNRI_INNS if i in inns]
    chronic_benzos = [d for d in drugs if d.inn_en in _BENZO_Z_INNS and d.is_chronic]
    if ssri_hits and chronic_benzos:
        ssri_is_established = any(s.is_chronic for s in ssri_hits)
        q_deprescribe = (
            f"Ahora que ya llevo tiempo con {ssri_hits[0].inn_es}, ¿conviene evaluar si podemos reducir gradualmente {chronic_benzos[0].inn_es}?"
            if ssri_is_established
            else f"Una vez que {ssri_hits[0].inn_es} alcance su efecto pleno (4–8 semanas), ¿podremos planificar un descenso gradual de {chronic_benzos[0].inn_es}?"
        )
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="cascade_ssri_chronic_benzo",
                prompt_type="prescribing_cascade",
                prm_category="need",
                title_es="Revisión de sueño/ansiedad: antidepresivo + hipnótico/tranquilizante prolongado",
                drugs_es=[ssri_hits[0].inn_es, chronic_benzos[0].inn_es],
                patient_explanation_es=(
                    f"Es común usar {chronic_benzos[0].inn_es} al comienzo mientras hace efecto {ssri_hits[0].inn_es}, "
                    f"pero muchas veces se prolonga meses sin volver a evaluarse."
                ),
                when_intentional_es="Algunas personas requieren pautas combinadas bajo seguimiento estrecho; NUNCA cortes ninguno de golpe.",
                shared_decision_question_es=q_deprescribe,
                clinical_rationale_es="Persistencia post-titulación de BZD/fármaco Z tras inicio de ISRS/IRSN; valorar deprescripción gradual pactada (Guía Bruyère/Deprescribing.org).",
                tapering_guide_steps_es=[
                    "Paso 1 (en consulta): acordar un calendario lento (ej. bajar ~25% cada 2 semanas y ~12,5% al final; nunca cortar en seco).",
                    "Paso 2 (qué esperar): puede haber 2–5 noches de sueño más liviano al bajar cada escalón; si molesta, pausar el escalón sin volver atrás sin avisar.",
                    "Paso 3 (apoyo): acompañar con higiene del sueño y revisión quincenal con médico o farmacéutico.",
                ],
                evidence_url="https://deprescribing.org/resources/deprescribing-guidelines-algorithms/",
            )
        )

    # 6. Prednisone + Diabetes / Antihypertensive
    if "prednisone" in inns and (bool(inns & _DIABETES_INNS) or bool(inns & _ANTIHYP_INNS)):
        partner = next((by_inn[i] for i in (_DIABETES_INNS | _ANTIHYP_INNS) if i in inns), None)
        if partner:
            prompts.append(
                RegimenOptimizationPrompt(
                    prompt_id="cascade_prednisone_metabolic",
                    prompt_type="prescribing_cascade",
                    prm_category="effectiveness",
                    title_es="La prednisona puede elevar temporalmente el azúcar y la presión",
                    drugs_es=[by_inn["prednisone"].inn_es, partner.inn_es],
                    patient_explanation_es=(
                        "Los corticoides como prednisona suelen subir la glucosa y la presión mientras se toman; "
                        "conviene medirlas más seguido y no subir dosis de tus remedios crónicos sin consultar."
                    ),
                    when_intentional_es="Suele ser un efecto transitorio y esperado que mejora al terminar el ciclo de prednisona.",
                    shared_decision_question_es="Mientras dure la prednisona, ¿con qué frecuencia debo controlar mi azúcar o presión arterial?",
                    clinical_rationale_es="Hiperglucemia e HTA inducidas por corticoides sistémicos; monitorizar sin escalar crónicos innecesariamente si es curso corto.",
                )
            )

    # --- B. 3 START PROTECTIVE GAPS & INCOMPLETE REGIMENS ---
    # 1. DAPT without compatible gastroprotection
    if {"aspirin", "clopidogrel"}.issubset(inns) and not has_gastroprotect:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="start_dapt_gastroprotection",
                prompt_type="protective_gap_start",
                prm_category="need",
                title_es="Pregunta útil de protección gástrica (doble antiagregación)",
                drugs_es=[by_inn["aspirin"].inn_es, by_inn["clopidogrel"].inn_es],
                patient_explanation_es=(
                    "Cuando se combinan aspirina y clopidogrel, las guías cardiológicas suelen recomendar valorar un protector gástrico "
                    "compatible (como pantoprazol, rabeprazol o famotidina — evitando omeprazol) para prevenir sangrado digestivo."
                ),
                when_intentional_es="En personas jóvenes sin antecedentes gástricos ni otros riesgos, el médico puede decidir no agregarlo.",
                shared_decision_question_es="Tomando aspirina y clopidogrel juntos, ¿corresponde en mi caso sumar un protector gástrico compatible (como pantoprazol o famotidina)?",
                clinical_rationale_es="Criterio START / Guías ESC-ACC: gastroprotección sistemática en DAPT (preferir pantoprazol/rabeprazol/famotidina para evitar inhibición CYP2C19).",
            )
        )

    # 2. High GI-bleed combo (NSAID + Prednisone OR Anticoagulant + NSAID/Antiplatelet) without gastroprotection
    has_high_gi_combo = (
        ("prednisone" in inns and bool(inns & _NSAID_INNS))
        or (bool(inns & _ANTICOAG_INNS) and bool(inns & (_NSAID_INNS | {"aspirin", "clopidogrel"})))
    )
    if has_high_gi_combo and not has_gastroprotect:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="start_high_gi_gastroprotection",
                prompt_type="protective_gap_start",
                prm_category="need",
                title_es="Combinación exigente para el estómago sin protector gástrico registrado",
                drugs_es=[d.inn_es for d in drugs if d.inn_en in (_NSAID_INNS | _ANTICOAG_INNS | {"prednisone", "aspirin", "clopidogrel"})][:3],
                patient_explanation_es=(
                    "Esta combinación aumenta el riesgo de úlcera o sangrado estomacal y no aparece ningún protector gástrico en tu lista."
                ),
                when_intentional_es="Si ya tomas un protector gástrico y olvidaste anotarlo, agrégalo a la lista; si el AINE era de venta libre, lo ideal es evitarlo.",
                shared_decision_question_es="Con estos medicamentos juntos, ¿conviene evitar el antiinflamatorio o añadir protección gástrica?",
                clinical_rationale_es="Criterio START v3 / ACG: alto riesgo de HDA en corticoide+AINE o anticoagulante+AINE/antiagregante sin IBP.",
            )
        )

    # 3. Incomplete H. pylori regimen (Pylera without PPI)
    if {"bismuth subcitrate", "metronidazole", "tetracycline"}.issubset(inns) and not bool(inns & _PPI_INNS):
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="incomplete_pylera_no_ppi",
                prompt_type="incomplete_regimen",
                prm_category="effectiveness",
                title_es="¿Faltó ingresar el protector gástrico junto a Pylera?",
                drugs_es=["Pylera (bismuto + metronidazol + tetraciclina)"],
                patient_explanation_es=(
                    "Las cápsulas de Pylera siempre se acompañan de un protector gástrico (como omeprazol o esomeprazol) "
                    "para que el tratamiento contra H. pylori funcione bien. Si también te lo recetaron, agrégalo a tu lista."
                ),
                when_intentional_es="Si ya lo estás tomando aparte, añádelo para verificar horarios y posibles cruces con tus otros remedios.",
                shared_decision_question_es="¿Con qué protector gástrico y en qué horario debo acompañar mis cápsulas de Pylera?",
                clinical_rationale_es="Ficha técnica AEMPS/EMA Pylera: co-prescripción obligatoria de IBP (ej. omeprazol 20 mg c/12 h) para erradicación de H. pylori.",
            )
        )

    # --- C. LEGACY / REASSESSMENT REVIEWS (ALL AGES, NOT JUST >=65!) ---
    # 1. Chronic PPI without active gastroprotection reason or H. pylori
    needs_gastro = bool(inns & (_NSAID_INNS | {"prednisone"})) or {"aspirin", "clopidogrel"}.issubset(inns) or (
        bool(inns & _ANTICOAG_INNS) and bool(inns & {"aspirin", "clopidogrel"})
    )
    if chronic_ppis and not needs_gastro and all(p.purpose_code not in ("h_pylori", "gastroprotection") for p in chronic_ppis):
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="legacy_chronic_ppi_review",
                prompt_type="legacy_review",
                prm_category="need",
                title_es="¿Aún necesitas tomar protector gástrico todos los días?",
                drugs_es=[chronic_ppis[0].inn_es],
                patient_explanation_es=(
                    f"Si llevas más de 8 semanas seguidas con {chronic_ppis[0].inn_es} por una gastritis o acidez pasada, "
                    f"vale la pena preguntar en tu control si puedes bajar la dosis o hacer una retirada gradual (cortarlo de golpe suele dar acidez de rebote)."
                ),
                when_intentional_es="Sí es necesario mantenerlo de forma continua en reflujo severo, esófago de Barrett, úlcera complicada o protección indicada por tu médico.",
                shared_decision_question_es=f"Llevo bastante tiempo tomando {chronic_ppis[0].inn_es}: ¿sigue siendo necesario a diario o podríamos probar bajar dosis gradualmente?",
                clinical_rationale_es="Revisión periódica de IBP (>8 semanas, criterios STOPP / AGA / Guía Bruyère): evaluar indicación vigente o desescalada gradual.",
                tapering_guide_steps_es=[
                    "Paso 1 (acordar con médico): reducir a la mitad la dosis diaria o pasar a días alternos durante 2–4 semanas.",
                    "Paso 2 (rebote esperado): en las semanas 1–3 puede aparecer acidez pasajera de rebote (no siempre significa recaída); consultar si usar antiácido puntual o famotidina.",
                    "Paso 3 (seguimiento): reevaluar a las 4 y 12 semanas; volver a la dosis previa si reaparecen síntomas persistentes.",
                ],
                evidence_url="https://deprescribing.org/resources/deprescribing-guidelines-algorithms/",
            )
        )

    # 2. Chronic Benzodiazepine / Zolpidem / Zopiclone review (all ages!)
    if chronic_benzos and not ssri_hits:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="legacy_chronic_benzo_review",
                prompt_type="legacy_review",
                prm_category="need",
                title_es="Revisión periódica de tranquilizante / pastilla para dormir",
                drugs_es=[chronic_benzos[0].inn_es],
                patient_explanation_es=(
                    f"Cuando {chronic_benzos[0].inn_es} se toma por meses o años, pierde eficacia y aumenta somnolencia, caídas y olvidos. "
                    f"Nunca debe cortarse de golpe, pero sí conviene conversar un plan gradual con tu médico."
                ),
                when_intentional_es="En algunos cuadros neurológicos o psiquiátricos específicos el especialista indica mantenerlo con seguimiento.",
                shared_decision_question_es=f"¿Sigue siendo la mejor opción mantener {chronic_benzos[0].inn_es} a largo plazo o podemos conversar un plan gradual?",
                clinical_rationale_es="Uso crónico de BZD/hipnóticos Z (>4–12 sem): alto impacto en caídas/dependencia en LATAM y España; deprescripción supervisada (Guía Bruyère / EMPOWER).",
                tapering_guide_steps_es=[
                    "Paso 1 (pauta médica): reducir ~25% cada 2 semanas (y ~12,5% en las últimas semanas); nunca interrumpir bruscamente.",
                    "Paso 2 (qué vigilar): ansiedad leve o insomnio transitorio 2–5 días tras cada ajuste; consultar si hay temblor o agitación marcada.",
                    "Paso 3 (acompañamiento): registrar el sueño en la bitácora y revisar en control cada 2–4 semanas.",
                ],
                evidence_url="https://deprescribing.org/resources/deprescribing-guidelines-algorithms/",
            )
        )

    # 2b. Frailty-aware SDM review (MedStopper / Deprescribing.org for frail older adults!)
    if profile.is_frail_older_adult:
        sulfos = [d for d in drugs if d.inn_en in ("glibenclamide", "gliclazide")]
        if sulfos:
            prompts.append(
                RegimenOptimizationPrompt(
                    prompt_id="frail_hypoglycemia_review",
                    prompt_type="legacy_review",
                    prm_category="safety",
                    title_es="Adulto mayor frágil: prevenir bajadas peligrosas de azúcar (hipoglucemia)",
                    drugs_es=[sulfos[0].inn_es],
                    patient_explanation_es=(
                        f"En personas mayores con fragilidad, evitar bajadas bruscas de azúcar (mareos, sudor frío, caídas) "
                        f"suele ser más importante que metas muy estrictas de glucosa; {sulfos[0].inn_es} puede causar hipoglucemias."
                    ),
                    when_intentional_es="Si la glucosa está bien equilibrada sin episodios de bajada, el médico define la meta segura personalizada (HbA1c ~7,5–8,5%).",
                    shared_decision_question_es=f"Considerando la fragilidad, ¿conviene flexibilizar la meta de azúcar o revisar la dosis/cambio de {sulfos[0].inn_es}?",
                    clinical_rationale_es="Guía Deprescribing.org Antihiperglucemiantes / ADA Geriatría: en adultos mayores frágiles priorizar prevención de hipoglucemia severa sobre control intensivo.",
                    tapering_guide_steps_es=[
                        "Paso 1: revisar controles de glicemia capilar y episodios de sudoración, mareo o confusión nocturna.",
                        "Paso 2: valorar con el médico reducción de dosis o cambio a antidiabético sin riesgo de hipoglucemia.",
                    ],
                    evidence_url="https://deprescribing.org/resources/deprescribing-guidelines-algorithms/",
                )
            )
        chronic_statins = [d for d in drugs if d.inn_en in _STATIN_INNS and d.is_chronic]
        if chronic_statins and profile.age_band == "80+":
            prompts.append(
                RegimenOptimizationPrompt(
                    prompt_id="frail_80plus_preventive_review",
                    prompt_type="legacy_review",
                    prm_category="need",
                    title_es="Priorizar calidad de vida y metas en mayores de 80 años con fragilidad",
                    drugs_es=[chronic_statins[0].inn_es],
                    patient_explanation_es=(
                        f"En mayores de 80 años con fragilidad, vale la pena conversar con el médico si medicamentos preventivos de largo plazo "
                        f"como {chronic_statins[0].inn_es} siguen alineados con sus prioridades diarias."
                    ),
                    when_intentional_es="Suelen mantenerse si hubo infarto o ACV previo reciente y se toleran bien sin dolores musculares.",
                    shared_decision_question_es=f"Pensando en su bienestar diario actual, ¿sigue siendo prioritario mantener {chronic_statins[0].inn_es} o simplificar el pastillero?",
                    clinical_rationale_es="Enfoque MedStopper / STOPPFrail: reevaluar balance beneficio-horizonte temporal de estatinas en prevención primaria con fragilidad severa.",
                    evidence_url="https://medstopper.com/",
                )
            )

    # 3. Acute antibiotic mistakenly tagged as chronic
    chronic_abx = [d for d in drugs if d.inn_en in _ACUTE_ABX_INNS and d.is_chronic]
    if chronic_abx:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="legacy_chronic_abx_check",
                prompt_type="legacy_review",
                prm_category="need",
                title_es=f"Verificar duración de antibiótico ({chronic_abx[0].inn_es})",
                drugs_es=[chronic_abx[0].inn_es],
                patient_explanation_es=(
                    f"Marcaste {chronic_abx[0].inn_es} como medicamento habitual/crónico. La mayoría de los antibióticos tienen fecha de término clara (5–14 días)."
                ),
                when_intentional_es="Solo en profilaxis específicas indicadas por especialista se mantienen por periodos largos.",
                shared_decision_question_es=f"¿Hasta qué fecha exacta debo tomar {chronic_abx[0].inn_es}?",
                clinical_rationale_es="Verificación de conciliación: antibiótico agudo etiquetado como crónico.",
            )
        )

    # 4. Multiple prescribers / brown-bag review prompt
    distinct_prescribers = {d.prescriber_tag.strip().lower() for d in drugs if d.prescriber_tag and d.prescriber_tag.strip()}
    if "multiple_prescribers" in care_context.adherence_barriers or len(distinct_prescribers) >= 2:
        prompts.append(
            RegimenOptimizationPrompt(
                prompt_id="legacy_multiple_prescribers",
                prompt_type="legacy_review",
                prm_category="need",
                title_es="Recetas de varios especialistas: conviene llevar todas las cajas a un control",
                drugs_es=[d.inn_es for d in drugs[:5]],
                patient_explanation_es=(
                    "Cuando distintos médicos recetan por separado, es muy fácil acumular medicamentos repetidos o que compiten entre sí. "
                    "Llevar la Hoja de Consulta de 1 página ayuda a alinear todo el tratamiento en una sola mirada."
                ),
                when_intentional_es="Tener varios especialistas es habitual; la clave es que todos vean la lista completa actualizada.",
                shared_decision_question_es="¿Podemos revisar esta lista completa de todos mis especialistas para confirmar que nada se repite ni sobra?",
                clinical_rationale_es="Riesgo de fragmentación asistencial (múltiples prescriptores); recomendada revisión de bolsa marrón / conciliación APS.",
            )
        )

    # Extra safeguard: pregnancy + never_stop_abruptly reminder
    if profile.pregnant:
        critical_preg = [d.inn_es for d in drugs if d.discontinuation_class == "never_stop_abruptly"]
        if critical_preg:
            prompts.append(
                RegimenOptimizationPrompt(
                    prompt_id="pregnancy_no_abrupt_stop",
                    prompt_type="legacy_review",
                    prm_category="safety",
                    title_es="Embarazo: planificar transición sin suspender medicación crítica de golpe",
                    drugs_es=critical_preg[:4],
                    patient_explanation_es=(
                        f"Al confirmar un embarazo, NO suspendas bruscamente {', '.join(critical_preg[:3])}: "
                        f"agenda evaluación prioritaria para ajustar dosis (ej. levotiroxina suele requerir control pronto de TSH) o cambiar a alternativas seguras."
                    ),
                    when_intentional_es="Mantener controlada la enfermedad de base protege tanto a la madre como al bebé.",
                    shared_decision_question_es="¿Qué medicamentos debo ajustar de inmediato por el embarazo y cuáles debo mantener sin interrumpir?",
                    clinical_rationale_es="Seguridad materno-fetal: evitar suspensión abrupta no supervisada de fármacos críticos en embarazo.",
                )
            )

    return prompts[:6]


def _build_sick_day_rules(drugs: list[NormalizedDrug]) -> list[str]:
    sadmans_hits: list[str] = []
    for d in drugs:
        tags = PD_RISK_TAGS.get(d.inn_en, set())
        if (
            d.inn_en == "metformin"
            or "sglt2" in tags
            or "raas_blocker" in tags
            or "diuretic" in tags
            or "nsaid" in tags
        ):
            sadmans_hits.append(d.inn_es)
    if not sadmans_hits:
        return []
    joined = ", ".join(sadmans_hits[:5])
    has_dm_sadmans = any(d.inn_en in _DIABETES_INNS for d in drugs)
    sugar_clause = " o alterar el azúcar" if has_dm_sadmans else ""
    return [
        f"Regla de días de enfermedad (fiebre alta, vómitos o diarrea que impiden hidratarte): con {joined}, deshidratarte puede sobrecargar los riñones{sugar_clause}. Llama ese mismo día a tu médico o centro de salud para confirmar si conviene pausar alguno hasta volver a comer y beber normal."
    ]


def _build_goal_groups(
    drugs: list[NormalizedDrug],
    synergies: list[SynergyExplanation],
) -> list[TherapeuticGoalGroup]:
    buckets: dict[str, list[NormalizedDrug]] = {}
    for d in drugs:
        key = f"{d.therapeutic_goal}:{d.purpose_code or d.therapeutic_goal}"
        buckets.setdefault(key, []).append(d)

    goal_order = {
        "cure": 0,
        "protect_other_drug": 1,
        "prevent_silent": 2,
        "replace_regulate": 3,
        "control_symptoms": 4,
    }
    groups: list[TherapeuticGoalGroup] = []
    for key, grp_drugs in buckets.items():
        first = grp_drugs[0]
        is_short = all(d.horizon_class in ("short_course_fixed", "prn_minimal") for d in grp_drugs)
        title_pat = (
            f"{first.therapeutic_goal_label_es}: {first.purpose_plain_es}"
            if first.purpose_plain_es
            else first.therapeutic_goal_label_es
        )
        title_clin = (
            f"{first.therapeutic_goal_label_es} — {first.purpose_clinical_es}"
            if first.purpose_clinical_es
            else first.therapeutic_goal_label_es
        )
        drug_names = [d.inn_es for d in grp_drugs]
        matched_syn = next(
            (s.patient_explanation_es for s in synergies if any(dn in s.drugs_es for dn in drug_names)),
            None,
        )
        reassess = next((d.reassessment_note_es for d in grp_drugs if d.reassessment_note_es), None)
        groups.append(
            TherapeuticGoalGroup(
                goal_key=key,
                therapeutic_goal=first.therapeutic_goal,
                goal_title_patient_es=title_pat,
                goal_title_clinical_es=title_clin,
                is_short_course=is_short,
                drugs_es=drug_names,
                teamwork_summary_es=matched_syn,
                time_to_effect_es=first.onset_short_es,
                how_to_know_it_works_es=first.how_to_know_works_es,
                expected_duration_review_es=reassess,
            )
        )

    groups.sort(key=lambda g: (goal_order.get(g.therapeutic_goal, 9), g.goal_title_patient_es))
    return groups


def _build_timeline_milestones(
    drugs: list[NormalizedDrug],
    monitoring_orders: list[MonitoringOrder],
) -> list[TimelineMilestone]:
    milestones: list[TimelineMilestone] = []

    # 1. Días 1–3 (Inicio y efectos benignos esperables)
    harmless_bits = [
        f"{d.inn_es}: {d.expected_harmless_es[0]}"
        for d in drugs
        if d.expected_harmless_es
    ][:2]
    early_notes: list[str] = []
    if harmless_bits:
        early_notes.append(f"Efectos esperables inofensivos (NO suspender): {'; '.join(harmless_bits)}.")
    if any(d.inn_en in _ACUTE_ABX_INNS for d in drugs):
        early_notes.append("Antibióticos: la mejoría inicial suele notarse a las 48–72 h, pero completa todos los días recetados.")
    if any(d.inn_en in _SSRI_SNRI_INNS for d in drugs):
        early_notes.append("Antidepresivos: las náuseas o inquietud de la primera semana suelen ceder solas antes del alivio real (2–4 sem).")
    if early_notes:
        milestones.append(TimelineMilestone(window_label_es="Días 1–3 (Arranque)", summary_es=" ".join(early_notes)))

    # 2. Semanas 1–4 (Controles tempranos / latencia)
    mid_notes: list[str] = []
    early_labs = [m.test_name_es for m in monitoring_orders if "3–5" in m.timing_es or "3 días" in m.timing_es or "semanal" in m.timing_es.lower()]
    if early_labs:
        mid_notes.append(f"Controles tempranos sugeridos: {', '.join(early_labs[:2])}.")
    if any(d.inn_en == "levothyroxine" for d in drugs):
        mid_notes.append("Levotiroxina: el equilibrio tiroideo tarda 4–6 semanas (confirmar con TSH en control).")
    if any(d.inn_en in _STATIN_INNS for d in drugs):
        mid_notes.append("Estatinas: actúan de forma silenciosa bajando el colesterol en 4–6 semanas.")
    if mid_notes:
        milestones.append(TimelineMilestone(window_label_es="Semanas 1–4 (Adaptación y controles)", summary_es=" ".join(mid_notes)))

    # 3. Al terminar / Control periódico
    end_notes: list[str] = []
    washouts = [d.washout_note_es for d in drugs if d.washout_note_es][:1]
    if washouts and washouts[0]:
        end_notes.append(washouts[0])
    if any(d.purpose_code == "h_pylori" for d in drugs):
        end_notes.append("H. pylori: confirmar curación con test de aliento o antígeno en heces al menos 4 semanas después de finalizar.")
    reassess_drugs = [d.inn_es for d in drugs if d.reassessment_note_es]
    if reassess_drugs:
        end_notes.append(f"En tu próximo control: revisar continuidad o dosis mínima de {', '.join(reassess_drugs[:3])}.")
    if end_notes:
        milestones.append(TimelineMilestone(window_label_es="Al terminar / Próximo control", summary_es=" ".join(end_notes)))

    return milestones[:3]


def build_regimen_coherence(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    care_context: CareContextInput,
    monitoring_orders: list[MonitoringOrder],
) -> RegimenCoherenceSummary:
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    if not active_drugs:
        return RegimenCoherenceSummary(
            regime_headline_es="Todos los medicamentos ingresados están marcados como pausados por indicación médica.",
        )

    synergies = _detect_synergies(active_drugs)
    goal_groups = _build_goal_groups(active_drugs, synergies)
    opt_prompts = _detect_optimization_prompts(active_drugs, profile, care_context)
    sick_days = _build_sick_day_rules(active_drugs)
    milestones = _build_timeline_milestones(active_drugs, monitoring_orders)

    short_count = sum(1 for d in active_drugs if d.horizon_class in ("short_course_fixed", "prn_minimal"))
    chronic_count = len(active_drugs) - short_count
    paused_count = sum(1 for d in drugs if d.is_paused_by_md)

    parts: list[str] = []
    if short_count > 0:
        parts.append(f"{short_count} de ciclo corto o alivio puntual")
    if chronic_count > 0:
        parts.append(f"{chronic_count} de cuidado diario continuo")
    if paused_count > 0:
        parts.append(f"{paused_count} pausado(s) temporalmente por médico")
    headline = "Tu esquema actual combina " + " · ".join(parts) + "."

    return RegimenCoherenceSummary(
        regime_headline_es=headline,
        goal_groups=goal_groups,
        synergy_explanations=synergies,
        optimization_prompts=opt_prompts,
        sick_day_rules_es=sick_days,
        timeline_milestones=milestones,
    )
