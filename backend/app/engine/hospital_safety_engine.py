"""4-Axis Categorical Hospital & Complex-Care Clinical Safety Engine (v2.28.0 · 0% PHI · No-SaMD · Clean-Room).

Evaluates active medications across 4 clinical axes using strictly categorical profile flags:
  1. Renal & Clearance (`renal`: CKD, unstable AKI, IHD, PD, CRRT, ICU ARC hyperfiltration)
  2. Hepatic & Biliary (`hepatic`: Child-Pugh A/B/C, hepatic encephalopathy precipitants, cholestasis)
  3. Metabolic, Electrolytes & QTc (`metabolic_electrolyte`: K+, Mg2+, Na+/SIADH, glycemia/euDKA, acidosis, QTc, BMI >=35-40)
  4. Nutritional & Administration Route (`nutritional_route`: hypoalbuminemia free fraction, SNG/PEG do-not-crush & EN pause,
     TPN Y-site/lipid load, NPO bridge & GLP-1/antidiabetic review, refeeding syndrome, dysphagia/esophagitis)

Zero numeric lab values, zero PHI, strictly descriptive non-prescriptive bibliographic phrasing (ES/EN/PT native).
"""

from __future__ import annotations

from app.data.cyp_phenoconversion import HEPATIC_ALERTS_ES, PD_RISK_TAGS, RENAL_ALERTS_ES
from app.data.hospital_safety_catalog import (
    AEMPS_CIMA_URL,
    AKI_DIRECT_NEPHROTOXINS,
    AKI_RAPID_ACCUMULATORS,
    ARC_UNDERDOSING_RISK_INNS,
    ASPEN_URL,
    BENZOS_AND_Z,
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    CHILD_PUGH_SPECIFIC_CEILINGS_ES,
    CHOLESTASIS_BILIARY_INNS,
    CLASSIC_PPIS,
    CRRT_HIGH_CLEARANCE_INNS,
    DOACS,
    DPP4_INHIBITORS,
    DYSPHAGIA_ASPIRATION_AMPLIFIERS,
    DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS,
    EASL_URL,
    EMA_EPAR_URL,
    ENTERAL_DO_NOT_CRUSH_INNS,
    ENTERAL_EN_PAUSE_REQUIRED_INNS,
    FDA_DAILYMED_URL,
    GLP1_GIP_AGONISTS,
    HD_AVOID_OR_CONTRA_INNS,
    HD_DIALYZABLE_POST_DOSE_INNS,
    HD_NON_DIALYZABLE_INNS,
    HEPARINS,
    HEPATIC_ENCEPHALOPATHY_PRECIPITANTS,
    HIGH_RISK_QTC_INNS,
    HYPERGLYCEMIA_DKA_INNS,
    HYPERKALEMIA_TRAPS,
    HYPOALBUMINEMIA_CLEARANCE_OR_DIURETIC_LOSS_INNS,
    HYPOALBUMINEMIA_FREE_FRACTION_INNS,
    HYPOGLYCEMIA_AND_MASKING_INNS,
    HYPOKALEMIA_INDUCERS,
    HYPOMAGNESEMIA_INDUCERS,
    HYPONATREMIA_SIADH_TRIGGERS,
    INSULINS,
    K_DEPLETING_DIURETICS,
    K_SPARING_AGENTS,
    KDIGO_URL,
    LACTIC_AND_METABOLIC_ACIDOSIS_INNS,
    MALNUTRITION_LOW_LEAN_MASS_INNS,
    NPO_ANTIDIABETIC_HOLD_REVIEW_INNS,
    NPO_CRITICAL_BRIDGE_INNS,
    NRTIS,
    OBESITY_WEIGHT_DOSING_INNS,
    RAAS_BLOCKERS,
    REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS,
    REFEEDING_PHOSPHATE_DEPLETION_TRAPS,
    SGLT2_INHIBITORS,
    SULFONYLUREAS,
    SYSTEMIC_BETA_BLOCKERS,
    SYSTEMIC_CORTICOSTEROIDS,
    SYSTEMIC_FLUOROQUINOLONES,
    SYSTEMIC_NSAIDS,
    SYSTEMIC_OPIOIDS,
    TIER1_CRITICAL_DNC_INNS,
    TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS,
    TPN_CALCIUM_FATAL_PRECIP_INNS,
    TPN_IFALD_CHOLESTASIS_INNS,
    TPN_LIPID_HYPERTRIGLYCERIDEMIA_INNS,
    TPN_YSITE_INCOMPATIBLE_INNS,
    VKAS,
)
from app.data.hospital_stratum_adjustments import (
    ENTERAL_TUBE_ALTERNATIVES_MAP,
    STRATUM_RULES_BY_INN,
    StratumPosologyRule,
)
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.data.transversal_meta import NARROW_THERAPEUTIC_INDEX_NOTES_ES, TRANSVERSAL_META_BY_INN
from app.i18n.core import SupportedLang, normalize_lang
from app.i18n.drug_names import get_drug_display_name
from app.schemas import (
    AnticholinergicBurdenSummary,
    HospitalAxisId,
    HospitalAxisStatus,
    HospitalAxisSummaryCard,
    HospitalFindingSeverity,
    HospitalSafetyAssessment,
    HospitalSafetyFinding,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
    RouteTubeCompatibility,
    TherapeuticOption,
)


def _tr(lang: SupportedLang, es: str, en: str, pt: str) -> str:
    if lang == "en":
        return en
    if lang == "pt":
        return pt
    return es


_SEV_RANK: dict[HospitalFindingSeverity, int] = {"critical": 0, "major": 1, "moderate": 2, "info": 3}
_AXIS_ORDER: dict[HospitalAxisId, int] = {
    "renal": 0,
    "hepatic": 1,
    "metabolic_electrolyte": 2,
    "nutritional_route": 3,
}


def _trigger_label(code: str, lang: SupportedLang) -> str:
    labels: dict[str, tuple[str, str, str]] = {
        "moderate_ckd": ("ERC moderada (30–59)", "Moderate CKD (30–59)", "DRC moderada (30–59)"),
        "severe_ckd": ("ERC severa (<30)", "Severe CKD (<30)", "DRC grave (<30)"),
        "aki_unstable": ("LRA / TFG inestable", "Unstable AKI", "LRA / TFG instável"),
        "hemodialysis": ("Hemodiálisis (HD)", "Hemodialysis (HD)", "Hemodiálise (HD)"),
        "peritoneal_dialysis": ("Diálisis peritoneal (DP)", "Peritoneal dialysis (PD)", "Diálise peritoneal (DP)"),
        "crrt": ("TRRC / CRRT (UCI)", "CRRT (ICU)", "TSRC / CRRT (UTI)"),
        "arc_hyperfiltration": ("Hiperfiltración (ARC)", "Augmented renal clearance (ARC)", "Hiperfiltração (ARC)"),
        "impaired": ("Alteración hepática", "Hepatic impairment", "Alteração hepática"),
        "child_a": ("Child-Pugh A", "Child-Pugh A", "Child-Pugh A"),
        "child_b": ("Child-Pugh B", "Child-Pugh B", "Child-Pugh B"),
        "child_c": ("Child-Pugh C / Descompensada", "Child-Pugh C / Decompensated", "Child-Pugh C / Descompensada"),
        "acute_cholestatic": ("Colestasis / Falla aguda", "Cholestasis / Acute liver injury", "Colestase / Lesão aguda"),
        "hypokalemia": ("Hipokalemia (K+ bajo)", "Hypokalemia (low K+)", "Hipocalemia (K+ baixo)"),
        "hyperkalemia": ("Hiperkalemia (K+ alto)", "Hyperkalemia (high K+)", "Hipercalemia (K+ alto)"),
        "hyponatremia": ("Hiponatremia (Na+ bajo)", "Hyponatremia (low Na+)", "Hiponatremia (Na+ baixo)"),
        "hypomagnesemia": ("Hipomagnesemia (Mg2+ bajo)", "Hypomagnesemia (low Mg2+)", "Hipomagnesemia (Mg2+ baixo)"),
        "hyperglycemia_dka": ("Hiperglucemia / Riesgo CAD", "Hyperglycemia / DKA risk", "Hiperglicemia / Risco CAD"),
        "hypoglycemia_risk": ("Riesgo de hipoglucemia", "Hypoglycemia risk", "Risco de hipoglicemia"),
        "metabolic_acidosis": ("Acidosis metabólica / Lactato", "Metabolic / Lactic acidosis", "Acidose metabólica / Lactato"),
        "baseline_qtc_prolonged": ("QTc basal prolongado", "Baseline prolonged QTc", "QTc basal prolongado"),
        "obesity_severe": ("Obesidad severa (IMC ≥35–40)", "Severe obesity (BMI ≥35–40)", "Obesidade grave (IMC ≥35–40)"),
        "hypoalbuminemia_malnutrition": ("Hipoalbuminemia / Desnutrición", "Hypoalbuminemia / Malnutrition", "Hipoalbuminemia / Desnutrição"),
        "enteral_tube_sng_peg": ("Sonda enteral (SNG/PEG) / NE", "Enteral tube (NG/PEG) / EN", "Sonda enteral (SNG/PEG) / NE"),
        "parenteral_nutrition_tpn": ("Nutrición parenteral (NPT/TPN)", "Parenteral nutrition (TPN)", "Nutrição parenteral (NPT/TPN)"),
        "npo_fasting": ("Régimen cero / Ayuno (NPO)", "NPO / Fasting", "Jejum absoluto (NPO)"),
        "refeeding_risk": ("Riesgo síndrome realimentación", "Refeeding syndrome risk", "Risco síndrome de realimentação"),
        "dysphagia": ("Disfagia / Trastorno deglución", "Dysphagia / Swallowing disorder", "Disfagia / Distúrbio de deglutição"),
    }
    row = labels.get(code)
    return _tr(lang, row[0], row[1], row[2]) if row else code


def _drug_name(drug: NormalizedDrug, lang: SupportedLang) -> str:
    return get_drug_display_name(drug.inn_en, drug.inn_es, lang)


def _add_finding(
    bucket: dict[str, HospitalSafetyFinding],
    finding: HospitalSafetyFinding,
) -> None:
    prev = bucket.get(finding.finding_id)
    if prev is None or _SEV_RANK[finding.severity] < _SEV_RANK[prev.severity]:
        bucket[finding.finding_id] = finding


def _eval_renal_axis(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: SupportedLang,
    findings: dict[str, HospitalSafetyFinding],
) -> list[str]:
    triggers: list[str] = []
    if profile.renal_context != "none":
        triggers.append(profile.renal_context)
    if profile.has_known_ckd and profile.renal_status not in triggers:
        triggers.append(profile.renal_status)
    if not triggers:
        return triggers

    inns = {d.inn_en for d in active_drugs}
    by_inn = {d.inn_en: d for d in active_drugs}

    # Special ICU synergistic AKI alert: Vancomycin + Piperacillin/Tazobactam
    if "vancomycin" in inns and "piperacillin/tazobactam" in inns and (
        profile.renal_context == "aki_unstable" or profile.has_known_ckd or profile.is_hospital_setting
    ):
        v_nm = _drug_name(by_inn["vancomycin"], lang)
        p_nm = _drug_name(by_inn["piperacillin/tazobactam"], lang)
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:renal:aki:vanco_pip_tazo",
                axis="renal",
                severity="critical",
                trigger_flags=triggers,
                involved_drugs_es=[v_nm, p_nm],
                involved_drugs_en=["vancomycin", "piperacillin/tazobactam"],
                mechanism_code="synergistic_aki_vanco_piptazo",
                title_es=_tr(
                    lang,
                    f"{v_nm} + {p_nm}: sinergia nefrotóxica de alta incidencia de LRA intrahospitalaria",
                    f"{v_nm} + {p_nm}: high-incidence synergistic hospital AKI risk",
                    f"{v_nm} + {p_nm}: sinergia nefrotóxica com alta incidência de LRA hospitalar",
                ),
                clinical_detail_es=_tr(
                    lang,
                    "Múltiples cohortes hospitalarias y alertas de seguridad vinculan vancomicina + piperacilina/tazobactam con riesgo elevado de lesión renal aguda frente a vancomicina + cefepima o meropenem.",
                    "Hospital safety cohorts link vancomycin + piperacillin/tazobactam with elevated acute kidney injury rates compared with vancomycin + cefepime or meropenem.",
                    "Coortes hospitalares associam vancomicina + piperacilina/tazobactam a maior risco de lesão renal aguda em comparação a cefepima ou meropenem.",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Esta pareja de antibióticos hospitalarios exige control estrecho de los riñones.",
                    "This inpatient antibiotic pair requires close kidney monitoring.",
                    "Esta combinação de antibióticos hospitalares exige controle rigoroso dos rins.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Valorar monitoreo diario de creatinina y AUC/valle de vancomicina, o considerar alternativa antipseudomónica (cefepima/meropenem) según antibiograma y criterio clínico.",
                    "Consider daily creatinine + vancomycin AUC/trough monitoring or an alternative antipseudomonal beta-lactam (cefepime/meropenem) per microbiology and clinical judgment.",
                    "Avaliar creatinina diária + AUC/vale de vancomicina ou alternativa antipseudomônica (cefepima/meropenem) conforme antibiograma e critério clínico.",
                ),
                monitoring_cues_es=["Creatinina sérica diaria y diuresis", "Vancomicina AUC/MIC o valle"],
                linked_lab_exam_ids=["egfr_creatinine"],
                source_citation="FDA SPL · KDIGO AKI · Surviving Sepsis",
                official_reference_url=KDIGO_URL,
            ),
        )

    for d in active_drugs:
        inn = d.inn_en
        if inn in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS:
            continue
        nm = _drug_name(d, lang)

        # 1. Unstable AKI
        if profile.renal_context == "aki_unstable":
            if inn in AKI_DIRECT_NEPHROTOXINS:
                sev: HospitalFindingSeverity = "critical" if inn in ("gentamicin", "amikacin", "amphotericin b", "cisplatin", "foscarnet", "vancomycin", "lithium", "methotrexate", "ketorolac", "ibuprofen", "naproxen", "diclofenac") else "major"
                if inn in SYSTEMIC_NSAIDS:
                    aki_det = _tr(
                        lang,
                        "Los AINEs sistémicos bloquean las prostaglandinas vasodilatadoras de la arteriola aferente, reduciendo abruptamente la filtración glomerular en LRA.",
                        "Systemic NSAIDs inhibit afferent arteriolar prostaglandins, acutely reducing glomerular filtration in unstable AKI.",
                        "AINEs sistêmicos bloqueiam prostaglandinas aferentes, reduzindo agudamente a filtração glomerular na LRA instável.",
                    )
                    aki_act = _tr(
                        lang,
                        "Valorar pausa temporal de AINE sistémico durante LRA inestable y considerar analgesia sin impacto hemodinámico glomerular.",
                        "Consider holding systemic NSAIDs during unstable AKI and evaluating non-nephrotoxic analgesia.",
                        "Avaliar pausa temporária de AINE sistêmico na LRA instável e considerar analgesia alternativa.",
                    )
                    aki_labs = ["egfr_creatinine", "potassium"]
                elif inn in RAAS_BLOCKERS:
                    aki_det = _tr(
                        lang,
                        "IECA/ARA-II/aliskireno dilatan la arteriola eferente glomerular y retienen K+, pudiendo profundizar la caída de TFG y la hiperkalemia en LRA inestable.",
                        "RAAS blockers dilate the efferent glomerular arteriole and retain K+, risking further GFR decline and hyperkalemia during unstable AKI.",
                        "Bloqueadores do SRAA dilatam a arteríola eferente e retêm K+, podendo agravar a queda da TFG e hipercalemia na LRA.",
                    )
                    aki_act = _tr(
                        lang,
                        "Evaluar pausa temporal en LRA hemodinámica/depleción de volumen y reevaluar reintroducción al estabilizarse la creatinina.",
                        "Evaluate temporary hold during volume-depleted/hemodynamic AKI and review re-initiation once stable.",
                        "Avaliar pausa temporária na LRA hemodinâmica e reintrodução após estabilização.",
                    )
                    aki_labs = ["egfr_creatinine", "potassium"]
                elif inn in SGLT2_INHIBITORS:
                    aki_det = _tr(
                        lang,
                        "Los iSGLT2 inducen diuresis osmótica y retroalimentación tubuloglomerular, aumentando riesgo de depleción de volumen y CAD euglucémica en enfermedad aguda/LRA.",
                        "SGLT2 inhibitors promote osmotic diuresis and tubuloglomerular constriction, increasing volume-depletion and euglycemic DKA risk in acute AKI.",
                        "Inibidores SGLT2 induzem diurese osmótica e constrição aferente, elevando risco de hipovolemia e CAD euglicêmica na LRA.",
                    )
                    aki_act = _tr(
                        lang,
                        "Valorar pausa temporal por reglas de días de enfermedad aguda hasta recuperar volemia y función renal.",
                        "Review temporary sick-day hold until volume status and kidney function stabilize.",
                        "Avaliar pausa temporária durante doença aguda até estabilização renal.",
                    )
                    aki_labs = ["egfr_creatinine"]
                elif inn in ("tacrolimus", "cyclosporine", "voclosporin"):
                    aki_det = _tr(
                        lang,
                        "Los inhibidores de calcineurina causan vasoconstricción arteriolar aferente dependiente de concentración y nefrotoxicidad tubular.",
                        "Calcineurin inhibitors cause concentration-dependent afferent arteriolar vasoconstriction and tubular injury.",
                        "Inibidores de calcineurina causam vasoconstrição aferente dependente de nível e lesão tubular.",
                    )
                    aki_act = _tr(
                        lang,
                        "Verificar niveles valle (TDM), estado de volemia y creatinina diaria junto al equipo de trasplante/nefrología.",
                        "Verify trough levels (TDM), volume status, and daily creatinine with transplant/nephrology.",
                        "Verificar níveis de vale (TDM), volemia e creatinina diária com nefrologia/transplante.",
                    )
                    aki_labs = ["egfr_creatinine", "tacrolimus_trough", "potassium"] if inn == "tacrolimus" else ["egfr_creatinine", "potassium"]
                elif inn in ("acyclovir", "valacyclovir", "ganciclovir", "valganciclovir", "methotrexate", "oral phosphate salts"):
                    aki_det = _tr(
                        lang,
                        "Alto riesgo de nefropatía por cristales intratubulares o toxicidad tubular aguda si la diuresis o la TFG caen bruscamente.",
                        "High risk of intratubular crystal nephropathy or acute tubular toxicity when urine output or GFR drops acutely.",
                        "Alto risco de nefropatia por cristais intratubulares ou lesão tubular aguda com queda súbita de diurese/TFG.",
                    )
                    aki_act = _tr(
                        lang,
                        "Confirmar hidratación adecuada, velocidad de infusión, ajuste renal dinámico y controles de toxicidad con el equipo clínico.",
                        "Review hydration, infusion rate, dynamic renal dosing, and toxicity labs with the clinical team.",
                        "Confirmar hidratação adequada, ajuste renal dinâmico e vigilância laboratorial.",
                    )
                    aki_labs = ["egfr_creatinine", "cbc_anc"] if inn in ("methotrexate", "ganciclovir", "valganciclovir") else ["egfr_creatinine"]
                else:
                    aki_det = _tr(
                        lang,
                        "En LRA la creatinina sérica va rezagada respecto a la TFG real; este fármaco presenta riesgo directo de lesión tubular o nefritis intersticial aguda.",
                        "In unstable AKI serum creatinine lags behind true GFR; this agent carries direct tubular or acute interstitial nephrotoxicity risk.",
                        "Na LRA instável a creatinina acompanha com atraso a TFG real; este fármaco oferece risco direto de lesão tubular ou nefrite intersticial.",
                    )
                    aki_act = _tr(
                        lang,
                        "Revisar necesidad diaria, tendencia de creatinina/diuresis, TDM si aplica y alternativas menos nefrotóxicas con el equipo clínico.",
                        "Review daily necessity, creatinine/urine output trends, TDM where applicable, and less nephrotoxic alternatives.",
                        "Revisar necessidade diária, creatinina/diurese, TDM quando aplicável e alternativas menos nefrotóxicas.",
                    )
                    if inn == "lithium":
                        aki_labs = ["egfr_creatinine", "lithium_trough"]
                    elif inn in ("amphotericin b", "pentamidine", "foscarnet", "gentamicin", "amikacin", "tobramycin"):
                        aki_labs = ["egfr_creatinine", "potassium"]
                    else:
                        aki_labs = ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:aki_nephro:{inn}",
                        axis="renal",
                        severity=sev,
                        trigger_flags=["aki_unstable"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="aki_nephrotoxin",
                        title_es=_tr(
                            lang,
                            f"{nm}: nefrotóxico o modificador hemodinámico glomerular en LRA inestable",
                            f"{nm}: nephrotoxin or glomerular hemodynamic modifier in unstable AKI",
                            f"{nm}: nefrotóxico ou modulador hemodinâmico glomerular na LRA instável",
                        ),
                        clinical_detail_es=aki_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede exigir ajuste o pausa temporal mientras el riñón se recupera.",
                            f"{nm} may require temporary adjustment or review while kidney function recovers.",
                            f"{nm} pode exigir ajuste ou revisão temporária enquanto o rim se recupera.",
                        ),
                        action_cue_es=aki_act,
                        monitoring_cues_es=["Creatinina sérica diaria", "Diuresis horaria y electrolitos"],
                        linked_lab_exam_ids=aki_labs,
                        source_citation="KDIGO AKI · FDA SPL §5 · AEMPS CIMA §4.4",
                        official_reference_url=KDIGO_URL,
                    ),
                )
            elif inn in AKI_RAPID_ACCUMULATORS:
                sev_acc: HospitalFindingSeverity = "critical" if inn in ("metformin", "cefepime", "dabigatran", "fondaparinux", "baclofen", "meperidine", "digoxin", "lithium", "colchicine", "sotalol") else "major"
                if inn == "metformin":
                    acc_det = _tr(lang, "Eliminación 100 % renal: en LRA inestable el rápido acúmulo eleva críticamente el riesgo de acidosis láctica (MALA).", "100% renal elimination: rapid accumulation in unstable AKI sharply raises lactic acidosis (MALA) risk.", "Eliminação 100% renal: o acúmulo rápido na LRA eleva criticamente o risco de acidose láctica (MALA).")
                    acc_act = _tr(lang, "Valorar pausa temporal de metformina en LRA hasta estabilizar TFGe ≥30 mL/min y vigilar lactato/glucemia.", "Review temporary hold until eGFR stabilizes ≥30 mL/min and monitor lactate/glucose.", "Avaliar pausa temporária até estabilizar TFGe ≥30 mL/min e monitorar lactato/glicemia.")
                    acc_mon = ["Creatinina y TFG dinámica", "Lactato / bicarbonato y glucemia"]
                    acc_labs = ["egfr_creatinine"]
                elif inn in (HEPARINS | DOACS | {"fondaparinux"}):
                    acc_det = _tr(lang, "Depuración renal relevante: las fórmulas crónicas de TFGe sobrestiman el aclaramiento en LRA, elevando el riesgo de hemorragia mayor.", "Significant renal clearance: chronic eGFR equations overestimate clearance in AKI, raising major bleeding risk.", "Depuração renal relevante: fórmulas crônicas superestimam a eliminação na LRA, elevando risco de hemorragia.")
                    acc_act = _tr(lang, "Verificar ajuste renal, nivel anti-Xa si aplica o puente con alternativa de aclaramiento no renal (p. ej. heparina no fraccionada).", "Review renal dosing, anti-Xa monitoring where applicable, or non-renal bridge (e.g., UFH).", "Verificar ajuste renal, anti-Xa ou alternativa de eliminação não renal (ex.: HNF).")
                    acc_mon = ["Creatinina y TFG dinámica", "Signos de sangrado / anti-Xa si aplica"]
                    acc_labs = ["egfr_creatinine", "platelets"]
                elif inn in ("digoxin", "sotalol", "dofetilide", "flecainide", "disopyramide", "atenolol", "nadolol", "lithium"):
                    acc_det = _tr(lang, "Eliminación renal predominante de estrecho margen terapéutico: en LRA aumenta rápidamente el riesgo de bradicardia, arritmias/QTc o toxicidad.", "Narrow-TI predominantly renally cleared drug: AKI rapidly raises bradycardia, arrhythmia/QTc, or toxicity risk.", "Fármaco de índice terapêutico estreito e eliminação renal: na LRA eleva rapidamente risco arrítmico/QTc ou toxicidade.")
                    acc_act = _tr(lang, "Verificar ajuste renal dinámico, ECG y niveles séricos TDM según fármaco.", "Verify dynamic renal dosing, ECG, and drug-specific TDM levels.", "Verificar ajuste renal dinâmico, ECG e níveis séricos TDM.")
                    acc_mon = ["Creatinina y TFG dinámica", "ECG / niveles TDM según fármaco"]
                    acc_labs = (
                        ["egfr_creatinine", "digoxin_level", "potassium"] if inn == "digoxin"
                        else (["egfr_creatinine", "lithium_trough"] if inn == "lithium"
                        else (["egfr_creatinine", "qtc_ecg", "potassium"] if inn in ("sotalol", "dofetilide", "flecainide", "disopyramide")
                        else ["egfr_creatinine"]))
                    )
                elif inn in (K_SPARING_AGENTS | {"potassium chloride", "potassium citrate", "potassium phosphate", "magnesium sulfate", "magnesium"}):
                    acc_det = _tr(lang, "En LRA cae bruscamente la excreción tubular de K+ y Mg2+, con alto riesgo de hiperkalemia grave o hipermagnesemia.", "Acute GFR loss sharply impairs K+/Mg2+ excretion, raising severe hyperkalemia or hypermagnesemia risk.", "Na LRA cai abruptamente a excreção de K+ e Mg2+, com alto risco de hipercalemia ou hipermagnesemia.")
                    acc_act = _tr(lang, "Evaluar pausa temporal durante LRA inestable y controlar electrolitos séricos seriados.", "Evaluate temporary hold during unstable AKI and monitor serial serum electrolytes.", "Avaliar pausa temporária na LRA instável e monitorar eletrólitos seriados.")
                    acc_mon = ["Creatinina y TFG dinámica", "Potasio (K+) y magnesio séricos seriados"]
                    acc_labs = ["egfr_creatinine", "potassium"]
                elif inn in SULFONYLUREAS:
                    acc_det = _tr(lang, "Metabolitos activos de eliminación renal: la acumulación en LRA desencadena hipoglucemia grave y prolongada.", "Active renally cleared metabolites accumulate in AKI, risking severe prolonged hypoglycemia.", "Metabólitos ativos de eliminação renal acumulam-se na LRA, causando hipoglicemia grave e prolongada.")
                    acc_act = _tr(lang, "Valorar pausa temporal durante LRA y reforzar control de glucemia capilar.", "Review temporary hold during AKI and increase capillary glucose monitoring.", "Avaliar pausa temporária na LRA e intensificar glicemia capilar.")
                    acc_mon = ["Creatinina y TFG dinámica", "Glucemia capilar seriada"]
                    acc_labs = ["egfr_creatinine", "hba1c"]
                elif inn in ("cefepime", "meropenem", "ertapenem", "ceftazidime", "ceftazidime/avibactam", "cefotaxime", "cefazolin", "piperacillin/tazobactam", "ampicillin", "benzylpenicillin", "ciprofloxacin", "levofloxacin", "norfloxacin", "acyclovir", "valacyclovir", "ganciclovir", "valganciclovir", "gabapentin", "pregabalin", "baclofen", "amantadine", "fampridine", "levetiracetam", "famotidine", "sucralfate", "tranexamic acid", "morphine", "meperidine", "hydromorphone", "codeine", "tramadol", "tapentadol"):
                    acc_det = _tr(lang, "Bioacumulación rápida del fármaco o metabolitos activos renales en LRA, con riesgo de encefalopatía, mioclonías, sedación prolongada o convulsiones.", "Rapid accumulation of parent drug or active renal metabolites in AKI risks encephalopathy, myoclonus, prolonged sedation, or seizures.", "Bioacumulação rápida do fármaco ou metabólitos renais ativos na LRA, com risco de encefalopatia, sedação ou convulsões.")
                    acc_act = _tr(lang, "Revisar pauta renal dinámica o alternativa de eliminación hepática/biliar y vigilar estado neurológico.", "Review dynamic renal dosing or hepatically cleared alternatives and monitor neurologic status.", "Revisar ajuste renal dinâmico ou alternativa hepática e monitorar estado neurológico.")
                    acc_mon = ["Creatinina y TFG dinámica", "Estado neurológico / nivel de conciencia"]
                    acc_labs = ["egfr_creatinine"]
                else:
                    acc_det = _tr(lang, "Eliminación renal predominante: en LRA el aclaramiento cae por debajo de lo estimado por fórmulas crónicas, elevando riesgo de toxicidad sistémica.", "Predominantly renally cleared agent: acute GFR decline outpaces chronic eGFR estimates, raising systemic toxicity risk.", "Eliminação renal predominante: na LRA a depuração cai mais rápido que fórmulas crônicas, elevando risco de toxicidade.")
                    acc_act = _tr(lang, "Verificar ajuste renal dinámico, TDM cuando aplique y vigilancia de signos de toxicidad.", "Verify dynamic renal dosing, TDM where applicable, and organ-specific toxicity monitoring.", "Verificar ajuste renal dinâmico, TDM quando aplicável e vigilância de toxicidade.")
                    acc_mon = ["Creatinina y TFG dinámica", "Vigilancia clínica y analítica de toxicidad"]
                    acc_labs = (
                        ["egfr_creatinine", "cpk"] if inn in ("colchicine", "daptomycin")
                        else (["egfr_creatinine", "cbc_anc"] if inn in ("methotrexate", "flucytosine")
                        else (["egfr_creatinine", "potassium"] if inn in ("trimethoprim", "sulfamethoxazole")
                        else ["egfr_creatinine"]))
                    )
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:aki_accum:{inn}",
                        axis="renal",
                        severity=sev_acc,
                        trigger_flags=["aki_unstable"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="aki_rapid_accumulation",
                        title_es=_tr(
                            lang,
                            f"{nm}: alto riesgo de bioacumulación rápida en LRA inestable",
                            f"{nm}: high risk of rapid bioaccumulation in unstable AKI",
                            f"{nm}: alto risco de bioacumulação rápida na LRA instável",
                        ),
                        clinical_detail_es=acc_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede acumularse rápidamente si el riñón filtra menos de lo habitual.",
                            f"{nm} can build up rapidly when kidney filtration temporarily drops.",
                            f"{nm} pode acumular-se rapidamente quando a filtração renal cai.",
                        ),
                        action_cue_es=acc_act,
                        monitoring_cues_es=acc_mon,
                        linked_lab_exam_ids=acc_labs,
                        source_citation="KDIGO AKI · FDA SPL §2 · AEMPS CIMA §4.2",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )

        # 2. Hemodialysis / Peritoneal Dialysis
        if profile.renal_context in ("hemodialysis", "peritoneal_dialysis"):
            hd_stratum_rule = next(
                (r for r in STRATUM_RULES_BY_INN.get(inn, []) if r.stratum_key == "hemodialysis"),
                None,
            )
            if inn in HD_AVOID_OR_CONTRA_INNS or (hd_stratum_rule and hd_stratum_rule.is_contraindicated):
                if inn == "metformin":
                    hd_det = _tr(lang, "Contraindicado en diálisis/ERC terminal por acumulación sistémica y riesgo crítico de acidosis láctica (MALA).", "Contraindicated in dialysis/ESRD due to accumulation and critical lactic acidosis (MALA) risk.", "Contraindicado na diálise/DRC terminal por acúmulo e risco crítico de acidose láctica (MALA).")
                    hd_labs = ["egfr_creatinine"]
                elif inn in (DOACS | {"fondaparinux"}):
                    hd_det = _tr(lang, "Acumulación marcada y alto riesgo de hemorragia mayor en diálisis/ERC terminal (revisar anticoagulación compatible con nefrología).", "Severe accumulation and major bleeding risk in dialysis/ESRD (review dialysis-compatible anticoagulation with nephrology).", "Acúmulo acentuado e alto risco de hemorragia maior na diálise/DRC terminal.")
                    hd_labs = ["egfr_creatinine", "platelets"]
                elif inn in ("baclofen", "meperidine", "sucralfate", "voriconazole", "remdesivir"):
                    hd_det = _tr(lang, "Riesgo severo de neurotoxicidad/encefalopatía (baclofeno/meperidina), toxicidad por aluminio (sucralfato) o acumulación de vehículo ciclodextrina SBECD en formulaciones IV (voriconazol IV/remdesivir).", "Severe neurotoxicity/encephalopathy (baclofen/meperidine), aluminum toxicity (sucralfate), or IV SBECD cyclodextrin vehicle accumulation (IV voriconazole/remdesivir).", "Alto risco de neurotoxicidade, acúmulo de alumínio ou veículo ciclodextrina SBECD em diálise.")
                    hd_labs = ["egfr_creatinine"]
                elif inn in (K_SPARING_AGENTS | {"magnesium sulfate", "oral phosphate salts"}):
                    hd_det = _tr(lang, "Riesgo grave de hiperkalemia, hipermagnesemia o hiperfosfatemia refractaria en diálisis/ERC terminal.", "Severe hyperkalemia, hypermagnesemia, or refractory hyperphosphatemia risk in dialysis/ESRD.", "Alto risco de hipercalemia, hipermagnesemia ou hiperfosfatemia grave em diálise.")
                    hd_labs = ["egfr_creatinine", "potassium"]
                elif inn in ("dofetilide", "sotalol"):
                    hd_det = _tr(lang, "Eliminación renal predominante: acumulación extrema en diálisis con riesgo crítico de prolongación QTc y Torsades de Pointes.", "Predominantly renal clearance: severe accumulation in ESRD/dialysis with critical QTc prolongation and Torsades risk.", "Eliminação renal predominante: acúmulo extremo na diálise com risco crítico de QTc/Torsades.")
                    hd_labs = ["egfr_creatinine", "qtc_ecg", "potassium"]
                elif inn == "glibenclamide":
                    hd_det = _tr(lang, "Metabolitos hipoglucemiantes activos de eliminación renal: riesgo de hipoglucemia grave y prolongada en diálisis.", "Active renally cleared metabolites risk severe prolonged hypoglycemia in dialysis/ESRD.", "Metabólitos ativos renais causam hipoglicemia grave e prolongada na diálise.")
                    hd_labs = ["egfr_creatinine", "hba1c"]
                else:
                    hd_det = _tr(lang, f"Fichas técnicas oficiales desaconsejan o contraindican {nm} en diálisis/ERC terminal por toxicidad sistémica acumulativa o falta de eficacia renal.", f"Official labeling discourages or contraindicates {nm} in dialysis/ESRD due to systemic toxicity or negligible renal clearance.", f"Bulas oficiais desaconselham ou contraindicam {nm} em diálise/DRC terminal por toxicidade sistêmica acumulativa.")
                    hd_labs = ["egfr_creatinine", "cbc_anc"] if inn == "methotrexate" else ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:hd_avoid:{inn}",
                        axis="renal",
                        severity="critical",
                        trigger_flags=[profile.renal_context],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="dialysis_avoid_contraindicated",
                        title_es=_tr(
                            lang,
                            f"{nm}: desaconsejado o contraindicado en diálisis / ERC terminal",
                            f"{nm}: discouraged or contraindicated in dialysis / ESRD",
                            f"{nm}: desaconselhado ou contraindicado em diálise / DRC terminal",
                        ),
                        clinical_detail_es=hd_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} suele evitarse en personas en diálisis por riesgo de acumulación.",
                            f"{nm} is generally avoided during dialysis due to accumulation risk.",
                            f"{nm} costuma ser evitado na diálise devido ao risco de acúmulo.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Confirmar alternativa compatible con diálisis junto con nefrología y farmacia hospitalaria.",
                            "Review a dialysis-compatible alternative with nephrology and hospital pharmacy.",
                            "Avaliar alternativa compatível com diálise junto à nefrologia e farmácia hospitalar.",
                        ),
                        monitoring_cues_es=["Revisión nefrológica / farmacia hospitalaria"],
                        linked_lab_exam_ids=hd_labs,
                        source_citation="FDA SPL §4/§5 · AEMPS CIMA §4.2 · EMA EPAR",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in HD_DIALYZABLE_POST_DOSE_INNS and profile.renal_context == "hemodialysis":
                is_cv_hd = inn in (RAAS_BLOCKERS | SYSTEMIC_BETA_BLOCKERS | {"methyldopa"})
                is_li_hd = inn == "lithium"
                hd_post_mon = (
                    ["Horario post-sesión de HD", "Presión arterial intradiálisis"]
                    if is_cv_hd
                    else (["Horario post-sesión de HD", "Litemia pre-diálisis / rebote post-HD"] if is_li_hd
                    else ["Horario relativo a sesión de HD", "Confirmar dosis suplementaria post-HD"])
                )
                hd_post_labs = ["egfr_creatinine", "lithium_trough"] if is_li_hd else ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:hd_dialyzable:{inn}",
                        axis="renal",
                        severity="major",
                        trigger_flags=["hemodialysis"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="hd_dialyzable_post_dose",
                        title_es=_tr(
                            lang,
                            f"{nm}: fármaco dializable — verificar horario post-hemodiálisis / dosis suplementaria",
                            f"{nm}: dialyzable drug — verify post-hemodialysis timing / supplemental dosing",
                            f"{nm}: fármaco dialisável — verificar horário pós-hemodiálise / suplementação",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Bajo peso molecular y baja unión proteica permiten depuración significativa durante hemodiálisis de alto flujo; fichas técnicas describen programar la toma después de la sesión o valorar suplementación post-HD para evitar subdosificación.",
                            "Low molecular weight and low protein binding lead to substantial high-flux HD removal; labeling describes scheduling maintenance doses after HD or evaluating post-HD supplementation to avoid underexposure.",
                            "Baixo peso molecular e baixa ligação proteica resultam em remoção significativa na hemodiálise; bulas orientam programar após a sessão ou avaliar suplementação pós-HD.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"La hemodiálisis retira parte de {nm}; suele coordinarse su horario después de la sesión.",
                            f"Hemodialysis clears part of {nm}; timing is usually coordinated after the session.",
                            f"A hemodiálise remove parte de {nm}; o horário costuma ser coordenado após a sessão.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Coordinar horario de administración post-diálisis en días de sesión y validar pauta en ficha técnica/protocolo renal.",
                            "Coordinate post-dialysis administration timing on HD days and verify protocolized renal dosing.",
                            "Coordenar administração pós-diálise nos dias de sessão e validar esquema renal institucional.",
                        ),
                        monitoring_cues_es=hd_post_mon,
                        linked_lab_exam_ids=hd_post_labs,
                        source_citation="FDA SPL §2/§12.3 · AEMPS CIMA §4.2",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )
            elif inn in HD_NON_DIALYZABLE_INNS and inn in NARROW_THERAPEUTIC_INDEX_NOTES_ES and profile.renal_context == "hemodialysis":
                if inn in VKAS:
                    nd_mon, nd_labs = ["INR seriado"], ["inr", "egfr_creatinine"]
                elif inn == "digoxin":
                    nd_mon, nd_labs = ["Digoxinemia valle, K+ y ECG"], ["digoxin_level", "potassium", "egfr_creatinine"]
                elif inn == "tacrolimus":
                    nd_mon, nd_labs = ["Tacrolimemia valle (TDM)"], ["tacrolimus_trough", "egfr_creatinine"]
                elif inn == "amiodarone":
                    nd_mon, nd_labs = ["ECG/QTc, TSH/T4L y perfil hepático"], ["qtc_ecg", "tsh_ft4", "liver_panel"]
                elif inn == "colchicine":
                    nd_mon, nd_labs = ["Signos neuromusculares/GI, CPK y hemograma"], ["cpk", "cbc_anc", "egfr_creatinine"]
                else:
                    nd_mon, nd_labs = ["Niveles séricos / vigilancia de toxicidad clínica"], ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:hd_nondial:{inn}",
                        axis="renal",
                        severity="moderate",
                        trigger_flags=["hemodialysis"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="hd_non_dialyzable_nti",
                        title_es=_tr(
                            lang,
                            f"{nm}: NO dializable — no requiere suplemento post-HD (toxicidad no removible por HD)",
                            f"{nm}: non-dialyzable — no post-HD supplement (toxicity not cleared by HD)",
                            f"{nm}: não dialisável — sem suplemento pós-HD (toxicidade não removível por HD)",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Alta unión a proteínas o gran volumen de distribución impiden remoción relevante en hemodiálisis; no requiere suplemento post-sesión, pero ante sobredosis/acumulación la HD estándar no depura el fármaco.",
                            "High protein binding or large Vd prevents meaningful HD clearance; no post-HD supplement is warranted, and standard HD will not rapidly remove toxicity.",
                            "Alta ligação proteica ou grande Vd impede remoção por HD; não exige suplemento pós-sessão, mas eventual toxicidade não é depurada pela HD.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} no se elimina con la sesión de diálisis; mantener control de niveles/signos según indicación.",
                            f"{nm} is not removed by dialysis; follow scheduled lab monitoring.",
                            f"{nm} não é removido pela diálise; seguir monitorização programada.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Evitar suplementación post-HD y reforzar controles de laboratorio o vigilancia de toxicidad específicos.",
                            "Avoid post-HD supplementation and maintain drug-specific lab/toxicity monitoring.",
                            "Evitar suplementação pós-HD e manter vigilância laboratorial e clínica específica.",
                        ),
                        monitoring_cues_es=nd_mon,
                        linked_lab_exam_ids=nd_labs,
                        source_citation="FDA SPL §12.3 · EMA EPAR",
                        official_reference_url=EMA_EPAR_URL,
                    ),
                )

        # 3. CRRT (UCI)
        if profile.renal_context == "crrt" and inn in CRRT_HIGH_CLEARANCE_INNS:
            is_aed_crrt = inn in ("levetiracetam", "lacosamide", "gabapentin", "pregabalin")
            crrt_det = (
                _tr(
                    lang,
                    "Flujos de efluente estándar en TRRC/CRRT (20–35 mL/kg/h) depuran continuamente este antiepiléptico/gabapentinoide; usar dosis de anuria conlleva riesgo de crisis convulsivas o pérdida de control neurológico.",
                    "Standard CRRT effluent rates (20–35 mL/kg/h) continuously clear this antiepileptic/gabapentinoid; applying anuric/IHD dosing risks breakthrough seizures or loss of neurologic control.",
                    "Taxas padrão de efluente em CRRT (20–35 mL/kg/h) depuram continuamente este antiepiléptico/gabapentinoide, elevando o risco de crises convulsivas em doses anúricas.",
                )
                if is_aed_crrt
                else _tr(
                    lang,
                    "Flujos de efluente estándar en TRRC/CRRT (20–35 mL/kg/h) depuran antimicrobianos hidrofílicos de baja unión proteica de forma equivalente a ClCr ~25–50 mL/min; aplicar dosis anúricas conlleva riesgo de fracaso terapéutico en sepsis.",
                    "Standard CRRT effluent rates (20–35 mL/kg/h) clear hydrophilic low-protein-bound antimicrobials similarly to CrCl ~25–50 mL/min; applying anuric/IHD regimens risks antimicrobial failure in sepsis.",
                    "Taxas padrão de efluente em CRRT (20–35 mL/kg/h) depuram antimicrobianos hidrofílicos de modo equivalente a ClCr ~25–50 mL/min; doses anúricas elevam risco de falha em sepse.",
                )
            )
            crrt_act = (
                _tr(
                    lang,
                    "Verificar dosis de mantenimiento ajustada a tasa de efluente CRRT y monitorizar control clínico/niveles séricos según disponibilidad con farmacia clínica UCI.",
                    "Verify effluent-rate-adjusted maintenance dosing and monitor clinical response/serum levels with ICU clinical pharmacy.",
                    "Verificar dose de manutenção ajustada à taxa de efluente CRRT e monitorar resposta clínica/níveis com equipe de UTI.",
                )
                if is_aed_crrt
                else _tr(
                    lang,
                    "Verificar dosis de carga completa, ajuste según tasa de efluente/modalidad CRRT y monitorización farmacocinética (TDM si disponible) con farmacia clínica UCI.",
                    "Verify full loading dose, effluent-rate-adjusted maintenance, and early TDM where available with ICU clinical pharmacy.",
                    "Verificar dose de ataque completa, ajuste pela taxa de efluente e TDM precoce quando disponível com farmácia clínica de UTI.",
                )
            )
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:renal:crrt:{inn}",
                    axis="renal",
                    severity="major",
                    trigger_flags=["crrt"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="crrt_clearance",
                    title_es=_tr(
                        lang,
                        f"{nm}: depuración continua relevante en TRRC/CRRT — evitar subdosificación de pauta anúrica",
                        f"{nm}: substantial CRRT clearance — avoid anuric/IHD underdosing",
                        f"{nm}: depuração contínua relevante em CRRT — evitar subdosagem de esquema anúrico",
                    ),
                    clinical_detail_es=crrt_det,
                    patient_summary_es=_tr(
                        lang,
                        f"La terapia renal continua en UCI requiere protocolo de dosis específico para {nm}.",
                        f"Continuous ICU kidney therapy requires dedicated CRRT dosing protocols for {nm}.",
                        f"A terapia renal contínua em UTI requer protocolo específico de dose para {nm}.",
                    ),
                    action_cue_es=crrt_act,
                    monitoring_cues_es=["Tasa de efluente CRRT (mL/kg/h)", "Control clínico / niveles séricos si aplica"],
                    linked_lab_exam_ids=["egfr_creatinine"],
                    source_citation="KDIGO AKI · Surviving Sepsis · EMA EPAR",
                    official_reference_url=KDIGO_URL,
                ),
            )

        # 4. Augmented Renal Clearance (ARC, ICU GFR >130 mL/min)
        if profile.renal_context == "arc_hyperfiltration" and inn in ARC_UNDERDOSING_RISK_INNS:
            is_edox = inn == "edoxaban"
            is_arc_anticoag = inn in (HEPARINS | DOACS | {"fondaparinux"}) and not is_edox
            is_arc_bl = inn in ("piperacillin/tazobactam", "meropenem", "cefepime", "ceftazidime", "ceftazidime/avibactam", "cefotaxime", "cefazolin", "ceftriaxone", "ampicillin", "amoxicillin", "clavulanic acid", "benzylpenicillin")
            if is_edox:
                arc_det = _tr(lang, "En edoxabán (FA no valvular), ficha técnica FDA incluye advertencia en recuadro por menor eficacia y mayor riesgo de ACV isquémico con ClCr >95 mL/min.", "Edoxaban carries an FDA Boxed Warning for reduced efficacy and increased ischemic stroke risk in NVAF patients with CrCl >95 mL/min.", "Edoxabana possui alerta em caixa da FDA por menor eficácia e maior risco de AVC isquêmico com ClCr >95 mL/min.")
                arc_act = _tr(lang, "Valorar anticoagulante alternativo sin restricción en ClCr elevado.", "Consider an alternative anticoagulant without high-CrCl restriction.", "Avaliar anticoagulante alternativo sem restrição para ClCr elevado.")
                arc_mon = ["Aclaramiento de creatinina medido", "Revisión de anticoagulante alternativo"]
            elif is_arc_anticoag:
                arc_det = _tr(lang, "La hiperfiltración renal (ClCr >130 mL/min) acelera la eliminación renal de este anticoagulante, pudiendo generar subexposición y riesgo tromboembólico.", "Augmented renal clearance (CrCl >130 mL/min) accelerates renal clearance of this anticoagulant, risking subtherapeutic exposure and VTE.", "A hiperfiltração renal acelera a depuração deste anticoagulante, elevando risco de subexposição tromboembólica.")
                arc_act = _tr(lang, "Considerar monitorización anti-Xa (en HBPM) o pauta/alternativa anticoagulante adecuada al aclaramiento con equipo UCI.", "Consider anti-Xa monitoring (LMWH) or upper-range/alternative anticoagulation with ICU team.", "Considerar monitorização anti-Xa (HBPM) ou alternativa anticoagulante com equipe de UTI.")
                arc_mon = ["Aclaramiento medido", "Nivel anti-Xa si HBPM / vigilancia trombótica"]
            elif inn == "levetiracetam":
                arc_det = _tr(lang, "La hiperfiltración renal (frecuente en neuro-UCI/TCE/HSA) acelera la depuración de levetiracetam y eleva el riesgo de crisis convulsivas intercurrentes.", "ARC (common in neuro-ICU/TBI/SAH) accelerates levetiracetam clearance and raises breakthrough seizure risk.", "A hiperfiltração renal acelera a eliminação de levetiracetam, elevando risco de crises convulsivas.")
                arc_act = _tr(lang, "Revisar rango superior autorizado en ficha técnica y control clínico/niveles séricos si están disponibles.", "Review upper labeled dosing and clinical/serum level monitoring where available.", "Revisar limite superior em bula e vigilância clínica/níveis séricos se disponíveis.")
                arc_mon = ["Aclaramiento de creatinina medido", "Control de crisis / niveles si aplica"]
            elif is_arc_bl:
                arc_det = _tr(lang, "La hiperfiltración renal (ClCr >130 mL/min en sepsis/trauma/UCI) acorta la semivida de betalactámicos y reduce %fT>MIC, exponiendo a fracaso antimicrobiano.", "Augmented renal clearance (CrCl >130 mL/min in sepsis/trauma/ICU) shortens beta-lactam half-life and reduces %fT>MIC, risking treatment failure.", "A hiperfiltração renal encurta a meia-vida de betalactâmicos e reduz %fT>MIC, com risco de falha antimicrobiana.")
                arc_act = _tr(lang, "Considerar perfusión extendida/continua, rango superior autorizado o TDM de betalactámicos con equipo UCI.", "Consider extended/continuous infusion, upper-range labeled dosing, or beta-lactam TDM with ICU pharmacy.", "Considerar infusão estendida/contínua ou limite superior em bula com equipe de UTI.")
                arc_mon = ["Aclaramiento medido", "Estrategia de perfusión extendida / TDM si aplica"]
            else:
                arc_det = _tr(lang, "La hiperfiltración renal (ClCr >130 mL/min) acelera la depuración y reduce el AUC/exposición antimicrobiana, elevando el riesgo de fracaso terapéutico.", "Augmented renal clearance (CrCl >130 mL/min) accelerates elimination and lowers antimicrobial AUC/exposure, raising treatment failure risk.", "A hiperfiltração renal acelera a eliminação e reduz AUC/exposição antimicrobiana.")
                arc_act = _tr(lang, "Considerar rango superior autorizado y TDM precoz (vancomicina AUC o niveles de aminoglucósidos si aplica) con farmacia clínica UCI.", "Consider upper-range labeled dosing and early TDM (vancomycin AUC or aminoglycoside levels where applicable) with ICU pharmacy.", "Considerar limite superior em bula e TDM precoce quando aplicável com farmácia clínica de UTI.")
                arc_mon = ["Aclaramiento medido", "TDM precoz / vigilancia de respuesta clínica"]
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:renal:arc:{inn}",
                    axis="renal",
                    severity="critical" if is_edox else "major",
                    trigger_flags=["arc_hyperfiltration"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="arc_underdosing_risk",
                    title_es=_tr(
                        lang,
                        f"{nm}: riesgo de subdosificación por hiperfiltración renal (ARC)" + (" — Boxed Warning FDA" if is_edox else ""),
                        f"{nm}: subtherapeutic underdosing risk in Augmented Renal Clearance (ARC)" + (" — FDA Boxed Warning" if is_edox else ""),
                        f"{nm}: risco de subdosagem por hiperfiltração renal (ARC)" + (" — Alerta em Caixa FDA" if is_edox else ""),
                    ),
                    clinical_detail_es=arc_det,
                    patient_summary_es=_tr(
                        lang,
                        f"El riñón hiperactivo en hospitalización puede eliminar {nm} demasiado rápido.",
                        f"Hyperactive kidney filtration can clear {nm} faster than expected.",
                        f"A hiperfiltração renal pode eliminar {nm} rápido demais.",
                    ),
                    action_cue_es=arc_act,
                    monitoring_cues_es=arc_mon,
                    linked_lab_exam_ids=["egfr_creatinine"],
                    source_citation="FDA SPL · Surviving Sepsis · EMA EPAR",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # 5. Baseline CKD (moderate_ckd / severe_ckd) — also preserve severe-CKD contraindications in HD/PD
        # so active-metabolite traps (e.g., codeine, glibenclamide, tramadol) NEVER silently drop to score=0 in dialysis!
        if (profile.renal_context == "none" and profile.has_known_ckd) or (
            profile.renal_context in ("hemodialysis", "peritoneal_dialysis")
            and f"hosp:renal:hd_avoid:{inn}" not in findings
        ):
            spec = POSOLOGY_CURATED_TIER1.get(inn)
            eff_renal_status = "severe_ckd" if profile.renal_context in ("hemodialysis", "peritoneal_dialysis") else profile.renal_status
            stratum_ckd_rule = next(
                (r for r in STRATUM_RULES_BY_INN.get(inn, []) if r.stratum_key == eff_renal_status),
                None,
            )
            r_dict = RENAL_ALERTS_ES.get(inn, {})
            r_alert = r_dict.get(eff_renal_status) or (
                r_dict.get("moderate_ckd") if eff_renal_status == "severe_ckd" else None
            )
            is_contra = bool(
                (spec and spec.renal_contra_severe_ckd and eff_renal_status == "severe_ckd")
                or (stratum_ckd_rule and stratum_ckd_rule.is_contraindicated)
                or (inn in ("codeine", "glibenclamide", "meperidine") and eff_renal_status == "severe_ckd")
            )
            # In HD/PD, only emit severe-CKD fallback when drug is contraindicated or carries severe active-metabolite alert
            if profile.renal_context in ("hemodialysis", "peritoneal_dialysis") and not (
                is_contra or inn in ("codeine", "tramadol", "morphine", "oxycodone", "glibenclamide")
            ):
                continue
            cap_val = (
                spec.renal_max_daily_severe_ckd
                if (spec and eff_renal_status == "severe_ckd")
                else (spec.renal_max_daily_moderate_ckd if spec else None)
            )
            if cap_val is None and stratum_ckd_rule and stratum_ckd_rule.max_daily_dose is not None:
                cap_val = stratum_ckd_rule.max_daily_dose
            if is_contra or r_alert or cap_val is not None or stratum_ckd_rule is not None:
                detail = (
                    (stratum_ckd_rule.contra_or_cap_reason_es if stratum_ckd_rule else None)
                    or r_alert
                    or (
                        _tr(
                            lang,
                            f"Tope renal de referencia en ficha técnica: ≤{cap_val:g} {spec.canonical_unit}/día.",
                            f"Reference renal daily ceiling in official labeling: ≤{cap_val:g} {spec.canonical_unit}/day.",
                            f"Limite renal diário de referência em bula: ≤{cap_val:g} {spec.canonical_unit}/dia.",
                        )
                        if (cap_val is not None and spec)
                        else _tr(
                            lang,
                            "Requiere verificación de ajuste renal según ficha técnica oficial.",
                            "Requires renal dose verification per official labeling.",
                            "Requer verificação de ajuste renal conforme bula oficial.",
                        )
                    )
                )
                ckd_affects_k = inn in (RAAS_BLOCKERS | K_SPARING_AGENTS | SYSTEMIC_NSAIDS | {"trimethoprim", "sulfamethoxazole"})
                ckd_mon = ["Creatinina sérica y TFGe", "Potasio sérico (K+)"] if ckd_affects_k else ["Creatinina sérica y TFGe"]
                ckd_labs = ["egfr_creatinine", "potassium"] if ckd_affects_k else ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:ckd:{inn}",
                        axis="renal",
                        severity="critical" if is_contra else ("major" if eff_renal_status == "severe_ckd" else "moderate"),
                        trigger_flags=[eff_renal_status],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="ckd_label_adjustment",
                        title_es=_tr(
                            lang,
                            f"{nm}: {'evitar / contraindicado en ERC severa' if is_contra else 'ajuste o vigilancia renal según ERC'}",
                            f"{nm}: {'avoid / contraindicated in severe CKD' if is_contra else 'renal dose adjustment or monitoring in CKD'}",
                            f"{nm}: {'evitar / contraindicado na DRC grave' if is_contra else 'ajuste ou vigilância renal na DRC'}",
                        ),
                        clinical_detail_es=detail,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} requiere revisión de dosis según la función renal.",
                            f"{nm} requires dose review according to kidney function.",
                            f"{nm} requer revisão de dose conforme a função renal.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Corroborar tope diario renal o alternativa en ficha técnica y Plan Acordado.",
                            "Confirm renal daily ceiling or alternative in official labeling and Agreed Plan.",
                            "Confirmar limite diário renal ou alternativa na bula oficial e no Plano Acordado.",
                        ),
                        monitoring_cues_es=ckd_mon,
                        linked_lab_exam_ids=ckd_labs,
                        source_citation="FDA SPL §2 · AEMPS CIMA §4.2 · KDIGO",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

    return triggers


def _eval_hepatic_axis(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: SupportedLang,
    findings: dict[str, HospitalSafetyFinding],
) -> list[str]:
    triggers: list[str] = []
    if profile.hepatic_child_pugh != "none":
        triggers.append(profile.hepatic_child_pugh)
    elif profile.has_known_hepatic_impairment:
        triggers.append("impaired")
    if not triggers:
        return triggers

    cp = profile.hepatic_child_pugh
    he_drugs: list[str] = []

    for d in active_drugs:
        inn = d.inn_en
        if inn in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS:
            continue
        nm = _drug_name(d, lang)

        # Child-Pugh B or C (decompensated cirrhosis)
        if cp in ("child_b", "child_c"):
            if inn in CHILD_PUGH_BC_CONTRA_INNS:
                if inn in SYSTEMIC_NSAIDS:
                    cpbc_det = _tr(lang, "En cirrosis descompensada (Child-Pugh B/C), los AINEs sistémicos precipitan síndrome hepatorrenal (SHR-LRA), retención hidrosalina resistente a diuréticos y hemorragia digestiva/variceal (EASL/AASLD).", "In decompensated cirrhosis (Child-Pugh B/C), systemic NSAIDs precipitate hepatorenal syndrome (HRS-AKI), diuretic-resistant ascites, and GI/variceal bleeding (EASL/AASLD).", "Na cirrose descompensada, AINEs sistêmicos precipitam síndrome hepatorrenal (SHR-LRA) e hemorragia varicosa (EASL/AASLD).")
                    cpbc_labs = ["liver_panel", "egfr_creatinine"]
                elif inn in (VKAS | DOACS):
                    cpbc_det = _tr(lang, "Contraindicado o alto riesgo de hemorragia mayor/variceal por coagulopatía hepática y aclaramiento reducido en Child-Pugh B/C.", "Contraindicated or high major/variceal bleeding risk due to hepatic coagulopathy and reduced clearance in Child-Pugh B/C.", "Contraindicado ou alto risco de hemorragia maior/varicosa por coagulopatia hepática em Child-Pugh B/C.")
                    cpbc_labs = ["liver_panel", "inr", "platelets"]
                elif inn == "metformin":
                    cpbc_det = _tr(lang, "En hepatopatía avanzada/Child-Pugh B-C se deteriora la depuración hepática de lactato, elevando el riesgo de acidosis láctica (MALA).", "Advanced liver disease/Child-Pugh B-C impairs hepatic lactate clearance, raising lactic acidosis (MALA) risk.", "Na hepatopatia avançada reduz-se a depuração hepática de lactato, elevando o risco de acidose láctica (MALA).")
                    cpbc_labs = ["liver_panel", "egfr_creatinine"]
                elif inn in ("simvastatin", "lovastatin", "atorvastatin", "gemfibrozil", "fenofibrate", "bezafibrate", "ciprofibrate"):
                    cpbc_det = _tr(lang, "Contraindicado en hepatopatía activa/cirrosis descompensada por aumento marcado de exposición sistémica (>10× en estatinas) y riesgo de miopatía/hepatotoxicidad.", "Contraindicated in active liver disease/decompensated cirrhosis due to markedly elevated systemic exposure and myopathy/hepatotoxicity risk.", "Contraindicado na hepatopatia ativa/cirrose descompensada por aumento marcante de exposição e risco de miopatia/hepatotoxicidade.")
                    cpbc_labs = ["liver_panel", "cpk"]
                elif inn in ("acetazolamide", "methenamine"):
                    cpbc_det = _tr(lang, "Favorece hiperamonemia y precipitación de encefalopatía hepática en cirrosis descompensada (EASL/AASLD).", "Promotes hyperammonemia and hepatic encephalopathy precipitation in decompensated cirrhosis (EASL/AASLD).", "Favorece hiperamonemia e precipitação de encefalopatia hepática na cirrose descompensada.")
                    cpbc_labs = ["liver_panel", "potassium"]
                else:
                    cpbc_det = _tr(lang, "Contraindicado o desaconsejado en Child-Pugh B/C por alto riesgo de descompensación hepática, DILI grave o marcada acumulación sistémica (FDA SPL · EASL/AASLD).", "Contraindicated or discouraged in Child-Pugh B/C due to high risk of hepatic decompensation, severe DILI, or marked systemic accumulation (FDA SPL · EASL/AASLD).", "Contraindicado ou desaconselhado em Child-Pugh B/C por risco de descompensação hepática, DILI grave ou acúmulo sistêmico.")
                    cpbc_labs = ["liver_panel", "cbc_anc", "platelets"] if inn in ("methotrexate", "valproic acid") else ["liver_panel", "inr"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:cpbc_contra:{inn}",
                        axis="hepatic",
                        severity="critical",
                        trigger_flags=[cp],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="child_pugh_bc_contraindicated",
                        title_es=_tr(
                            lang,
                            f"{nm}: contraindicado o alto riesgo de descompensación en cirrosis Child-Pugh B/C",
                            f"{nm}: contraindicated or high decompensation risk in Child-Pugh B/C cirrhosis",
                            f"{nm}: contraindicado ou alto risco de descompensação em cirrose Child-Pugh B/C",
                        ),
                        clinical_detail_es=cpbc_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} suele evitarse cuando el hígado está debilitado o hay cirrosis avanzada.",
                            f"{nm} is usually avoided in advanced liver disease or cirrhosis.",
                            f"{nm} costuma ser evitado em doença hepática avançada ou cirrose.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Valorar suspensión o sustitución por alternativa segura en hepatopatía avanzada junto con hepatología/medicina interna.",
                            "Discuss discontinuation or a cirrhosis-safe alternative with hepatology / internal medicine.",
                            "Avaliar substituição por alternativa segura em hepatopatia avançada com hepatologia/clínica médica.",
                        ),
                        monitoring_cues_es=["Bilirrubina, INR, albúmina y creatinina (MELD/Child-Pugh)"],
                        linked_lab_exam_ids=cpbc_labs,
                        source_citation="FDA SPL §4/§5 · EMA EPAR · EASL/AASLD",
                        official_reference_url=EASL_URL,
                    ),
                )
            elif inn in CHILD_PUGH_C_CONTRA_B_REDUCE_INNS:
                from app.data.organ_severity_taxonomy import CHILD_PUGH_C_DOSE_CAP_PREFERRED_INNS

                ceiling_note = CHILD_PUGH_SPECIFIC_CEILINGS_ES.get(inn)
                is_dose_cap_preferred = inn in CHILD_PUGH_C_DOSE_CAP_PREFERRED_INNS
                sev_h: HospitalFindingSeverity = "major" if (cp != "child_c" or is_dose_cap_preferred) else "critical"
                if inn in (BENZOS_AND_Z | SYSTEMIC_OPIOIDS | {"dexmedetomidine", "propofol", "phenobarbital", "lacosamide", "mirtazapine"}):
                    cpc_act = _tr(lang, "Corroborar techo hepático específico en ficha técnica y vigilar signos de acumulación, sedación excesiva o encefalopatía.", "Verify hepatic label ceiling and monitor closely for accumulation, deep sedation, or encephalopathy.", "Confirmar limite hepático em bula e monitorar sinais de acúmulo, sedação ou encefalopatia.")
                    cpc_mon, cpc_labs = ["Perfil hepático (AST/ALT/Bilirrubina)", "Estado mental y sedación"], ["liver_panel", "inr"]
                elif inn in (SYSTEMIC_BETA_BLOCKERS | {"ivabradine", "sacubitril/valsartan", "telmisartan", "lercanidipine", "amlodipine", "finerenone", "mexiletine", "propafenone", "disopyramide"}):
                    cpc_act = _tr(lang, "Corroborar techo hepático en ficha técnica y vigilar hipotensión, bradicardia o signos de acumulación cardiovascular.", "Verify hepatic label ceiling and monitor for hypotension, bradycardia, or cardiovascular accumulation.", "Confirmar limite hepático em bula e vigiar hipotensão, bradicardia ou acúmulo cardiovascular.")
                    cpc_mon, cpc_labs = ["Perfil hepático (AST/ALT/Bilirrubina)", "Presión arterial y frecuencia cardíaca"], ["liver_panel"]
                elif inn in (DOACS | {"ticagrelor"}):
                    cpc_act = _tr(lang, "Verificar contraindicación en Child-Pugh C o coagulopatía asociada y vigilar signos de sangrado.", "Verify Child-Pugh C contraindication or coagulopathy and monitor closely for bleeding.", "Verificar contraindicação em Child-Pugh C ou coagulopatia e vigiar sinais de sangramento.")
                    cpc_mon, cpc_labs = ["Perfil hepático y coagulación (INR/plaquetas)", "Vigilancia de sangrado"], ["liver_panel", "inr", "platelets"]
                elif inn in ("tacrolimus", "cyclosporine", "sirolimus", "everolimus"):
                    cpc_act = _tr(lang, "Verificar reducción de dosis hepática y controlar niveles valle (TDM) más frecuentes.", "Verify hepatic dose reduction and monitor trough concentrations (TDM) more frequently.", "Verificar redução de dose hepática e intensificar níveis de vale (TDM).")
                    cpc_mon = ["Niveles valle (TDM)", "Perfil hepático y función renal"]
                    cpc_labs = ["liver_panel", "tacrolimus_trough"] if inn == "tacrolimus" else ["liver_panel", "egfr_creatinine"]
                elif inn in (SULFONYLUREAS | DPP4_INHIBITORS | {"repaglinide"}):
                    cpc_act = _tr(lang, "Corroborar techo hepático y reforzar glucemia capilar (alto riesgo de hipoglucemia en cirrosis).", "Verify hepatic dosing and intensify capillary glucose checks (high hypoglycemia risk in cirrhosis).", "Confirmar limite hepático e intensificar glicemia capilar (alto risco de hipoglicemia).")
                    cpc_mon, cpc_labs = ["Perfil hepático", "Glucemia capilar seriada"], ["liver_panel", "hba1c"]
                else:
                    cpc_act = _tr(lang, "Corroborar techo hepático específico en ficha técnica y vigilar signos clínicos y analíticos de toxicidad.", "Verify specific hepatic ceiling in official labeling and monitor for clinical/lab toxicity.", "Confirmar limite hepático específico em bula e monitorar sinais de toxicidade.")
                    cpc_mon = ["Perfil hepático (AST/ALT/Bilirrubina)"]
                    cpc_labs = ["liver_panel", "qtc_ecg"] if inn in ("ribociclib", "nilotinib", "ondansetron", "citalopram", "escitalopram") else ["liver_panel"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:cpc_cap:{inn}",
                        axis="hepatic",
                        severity=sev_h,
                        trigger_flags=[cp],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="child_pugh_c_contra_or_b_ceiling",
                        title_es=_tr(
                            lang,
                            f"{nm}: {'evitar o reducir drásticamente en Child-Pugh C' if cp == 'child_c' else 'requiere techo o reducción posológica en Child-Pugh B'}",
                            f"{nm}: {'avoid or markedly reduce in Child-Pugh C' if cp == 'child_c' else 'requires dose ceiling/reduction in Child-Pugh B'}",
                            f"{nm}: {'evitar ou reduzir acentuadamente em Child-Pugh C' if cp == 'child_c' else 'requer limite/redução de dose em Child-Pugh B'}",
                        ),
                        clinical_detail_es=ceiling_note
                        or _tr(
                            lang,
                            "Disminución del aclaramiento hepático y efecto de primer paso en cirrosis moderada-severa; verificar tope de ficha técnica o alternativa de baja extracción hepática.",
                            "Reduced hepatic clearance and first-pass extraction in moderate-to-severe cirrhosis; verify official SmPC ceiling or low-extraction alternative.",
                            "Redução da depuração hepática na cirrose moderada a grave; verificar limite oficial em bula ou alternativa.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} necesita dosis más bajas o vigilancia estrecha por la función hepática.",
                            f"{nm} requires lower doses or close liver-safety monitoring.",
                            f"{nm} requer doses menores ou vigilância estreita pela função hepática.",
                        ),
                        action_cue_es=cpc_act,
                        monitoring_cues_es=cpc_mon,
                        linked_lab_exam_ids=cpc_labs,
                        source_citation="FDA SPL §2/§8.6 · AEMPS CIMA §4.2 · EASL",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

            if inn in HEPATIC_ENCEPHALOPATHY_PRECIPITANTS:
                he_drugs.append((inn, nm))

        # Cholestasis / Acute liver injury
        elif cp == "acute_cholestatic":
            if inn in CHOLESTASIS_BILIARY_INNS:
                is_chemo_bil = inn in ("doxorubicin", "daunorubicin", "docetaxel", "paclitaxel", "vincristine", "irinotecan", "etoposide", "erlotinib", "sorafenib", "pazopanib", "nilotinib", "brentuximab vedotin", "imatinib")
                is_dili_chol = inn in ("clavulanic acid", "flucloxacillin", "oxacillin", "dicloxacillin", "cloxacillin", "erythromycin", "clarithromycin", "azithromycin", "roxithromycin", "obeticholic acid", "chlorpromazine", "terbinafine", "azathioprine", "mercaptopurine", "danazol", "ethinyl estradiol", "oral contraceptive", "sulfamethoxazole", "diclofenac", "methimazole", "carbimazole", "fat emulsions")
                if is_chemo_bil:
                    chol_det = _tr(lang, f"{nm} requiere reducción escalonada o pausa según bilirrubina total/directa por riesgo de mielosupresión y toxicidad sistémica grave en colestasis.", f"{nm} requires bilirubin-stratified dose reduction or hold per SmPC to prevent severe cytopenia/toxicity in cholestasis.", f"{nm} requer ajuste ou pausa guiada por bilirrubina para evitar toxicidade grave na colestase.")
                    chol_labs = ["liver_panel", "cbc_anc"]
                elif is_dili_chol:
                    chol_det = _tr(lang, f"{nm} posee un perfil documentado de hepatotoxicidad colestásica (DILI) y puede empeorar la ictericia obstructiva o lesión hepática aguda.", f"{nm} carries a documented cholestatic DILI profile and may worsen obstructive jaundice or acute liver injury.", f"{nm} tem perfil documentado de hepatotoxicidade colestásica (DILI) e pode agravar a colestase.")
                    chol_labs = ["liver_panel"]
                else:
                    chol_det = _tr(lang, f"{nm} presenta excreción biliar predominante: en colestasis o ictericia obstructiva se reduce su aclaramiento y aumenta el riesgo de acumulación sistémica.", f"{nm} undergoes predominant biliary clearance: cholestasis or obstructive jaundice impairs elimination and raises accumulation risk.", f"{nm} tem excreção biliar predominante: na colestase reduz-se a depuração com risco de acúmulo sistêmico.")
                    chol_labs = ["liver_panel"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:cholestasis:{inn}",
                        axis="hepatic",
                        severity="major",
                        trigger_flags=["acute_cholestatic"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="cholestatic_biliary_accumulation",
                        title_es=_tr(
                            lang,
                            f"{nm}: excreción biliar predominante o riesgo de hepatotoxicidad colestásica",
                            f"{nm}: predominant biliary excretion or cholestatic DILI risk",
                            f"{nm}: excreção biliar predominante ou risco de hepatotoxicidade colestática",
                        ),
                        clinical_detail_es=chol_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} se elimina por la bilis o exige vigilancia cuando hay colestasis/ictericia.",
                            f"{nm} clears via bile or requires caution during cholestasis/jaundice.",
                            f"{nm} tem eliminação biliar ou exige cautela na colestase/icterícia.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Verificar bilirrubina/fosfatasa alcalina/GGT y valorar ajuste o alternativa no biliar/no colestásica según ficha técnica.",
                            "Check bilirubin/ALP/GGT and evaluate non-biliary/non-cholestatic alternatives or SmPC adjustments.",
                            "Avaliar bilirrubina/FA/GGT e considerar ajustes ou alternativas não biliares conforme bula.",
                        ),
                        monitoring_cues_es=["Bilirrubina total/directa, FA, GGT, AST/ALT"],
                        linked_lab_exam_ids=chol_labs,
                        source_citation="FDA SPL §5/§8.6 · EMA EPAR · EASL",
                        official_reference_url=EMA_EPAR_URL,
                    ),
                )
            elif inn in DOACS:
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:acute_coag_doac:{inn}",
                        axis="hepatic",
                        severity="critical",
                        trigger_flags=["acute_cholestatic"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="acute_hepatic_coagulopathy_bleeding",
                        title_es=_tr(
                            lang,
                            f"{nm}: alto riesgo hemorrágico / contraindicado en lesión hepática aguda con coagulopatía (HELLP / falla hepática)",
                            f"{nm}: high bleeding risk / contraindicated in acute liver injury with coagulopathy (HELLP / acute hepatic failure)",
                            f"{nm}: alto risco hemorrágico / contraindicado em lesão hepática aguda com coagulopatia",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            f"{nm} presenta metabolismo hepático y/o contraindicación en hepatopatía asociada a coagulopatía y riesgo hemorrágico relevante (incluyendo lesión hepática aguda colestásica o síndrome HELLP).",
                            f"{nm} carries hepatic clearance sensitivity and bleeding contraindication in acute liver disease with coagulopathy (including cholestatic injury or HELLP syndrome).",
                            f"{nm} é contraindicado em doença hepática aguda associada a coagulopatia e risco hemorrágico clinicamente relevante.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} requiere revisión urgente cuando hay alteración hepática aguda por mayor riesgo de sangrado.",
                            f"{nm} requires urgent review during acute liver injury due to elevated bleeding risk.",
                            f"{nm} requer revisão urgente na lesão hepática aguda pelo risco de sangramento.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Verificar INR, plaquetas y transaminasas; valorar puente parenteral supervisado (HBPM o HNF según función renal y riesgo obstétrico/hemorrágico).",
                            "Check INR, platelets, and transaminases; evaluate supervised parenteral anticoagulation bridge per renal/bleeding risk.",
                            "Verificar INR, plaquetas e transaminases; avaliar ponte parenteral supervisionada conforme risco.",
                        ),
                        monitoring_cues_es=["INR / TTPa", "Plaquetas y hemoglobina", "AST / ALT / Bilirrubina"],
                        linked_lab_exam_ids=["liver_panel", "platelets"],
                        source_citation="FDA SPL §4/§8.6 · EMA EPAR · ISTH / EASL",
                        official_reference_url=EMA_EPAR_URL,
                    ),
                )
            elif inn == "labetalol":
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:acute_dili:{inn}",
                        axis="hepatic",
                        severity="major",
                        trigger_flags=["acute_cholestatic"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="acute_hepatic_injury_caution",
                        title_es=_tr(
                            lang,
                            f"{nm}: metabolismo hepático extenso y advertencia de lesión hepatocelular aguda (vigilar en colestasis / HELLP)",
                            f"{nm}: extensive hepatic metabolism and hepatocellular injury warning (monitor closely in acute liver injury / HELLP)",
                            f"{nm}: metabolismo hepático extenso e alerta de lesão hepatocelular aguda (vigiar em colestase / HELLP)",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Labetalol tiene eliminación predominantemente hepática con alto efecto de primer paso y advertencia en ficha técnica FDA/AEMPS por hepatotoxicidad idiosincrásica grave; en lesión hepática aguda o preeclampsia/HELLP se vigilan transaminasas y respuesta hemodinámica conservando el balance beneficio-riesgo.",
                            "Labetalol undergoes extensive first-pass hepatic clearance and carries an FDA/EMA warning for severe idiosyncratic hepatocellular injury; in acute liver injury or preeclampsia/HELLP monitor AST/ALT/bilirubin closely while preserving blood-pressure control.",
                            "Labetalol tem extenso metabolismo hepático e alerta oficial para hepatotoxicidade idiossincrática; vigiar AST/ALT/bilirrubina na lesão hepática aguda ou HELLP.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} requiere control estrecho de pruebas hepáticas y presión arterial cuando existe alteración aguda del hígado.",
                            f"{nm} requires close liver-panel and blood-pressure monitoring during acute liver injury.",
                            f"{nm} exige vigilância de enzimas hepáticas e pressão arterial na alteração hepática aguda.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Monitorizar AST/ALT y bilirrubina seriadas; si las transaminasas empeoran sin causa obstétrica explicativa, reevaluar antihipertensivo alternativo con el equipo tratante.",
                            "Monitor serial AST/ALT and bilirubin; if transaminases worsen beyond obstetric etiology, review alternative antihypertensive with the clinical team.",
                            "Monitorar AST/ALT e bilirrubina seriadas; reavaliar alternativa se houver piora hepática inexplicada.",
                        ),
                        monitoring_cues_es=["AST / ALT / Bilirrubina seriadas", "Presión arterial y frecuencia cardíaca"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="FDA Labetalol SPL §5 · AEMPS CIMA · ACOG / EASL",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in (
                "nifedipine",
                "amlodipine",
                "verapamil",
                "diltiazem",
                "carvedilol",
                "propranolol",
                "metoprolol",
                "lidocaine",
                "midazolam",
                "fentanyl",
                "morphine",
            ):
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:acute_clearance:{inn}",
                        axis="hepatic",
                        severity="moderate",
                        trigger_flags=["acute_cholestatic"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="acute_hepatic_clearance_reduction",
                        title_es=_tr(
                            lang,
                            f"{nm}: depuración hepática extensa (CYP/primer paso) con riesgo de acumulación en lesión hepática aguda",
                            f"{nm}: extensive hepatic clearance (CYP/first-pass) with accumulation risk in acute liver injury",
                            f"{nm}: depuração hepática extensa com risco de acúmulo na lesão hepática aguda",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            f"{nm} depende de aclaramiento hepático de alta extracción o vía CYP3A4: en lesión hepática aguda o colestasis se prolonga su semivida, elevando el riesgo de hipotensión o sedación excesiva.",
                            f"{nm} relies on high-extraction hepatic or CYP3A4 clearance: acute liver injury or cholestasis prolongs half-life and enhances hypotension or sedation.",
                            f"{nm} depende de depuração hepática extensa/CYP3A4: na lesão hepática aguda sua meia-vida se prolonga com maior risco de hipotensão ou sedação.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede durar más tiempo en el organismo cuando el hígado trabaja con dificultad.",
                            f"{nm} may remain active longer when liver clearance is reduced.",
                            f"{nm} pode permanecer ativo por mais tempo quando a função hepática está reduzida.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Titular a la mínima dosis eficaz y vigilar presión arterial, nivel de sedación y perfil hepático seriado.",
                            "Titrate to lowest effective dose and monitor blood pressure, sedation, and serial liver panel.",
                            "Titular à menor dose eficaz e vigiar pressão arterial, sedação e painel hepático.",
                        ),
                        monitoring_cues_es=["AST / ALT / Bilirrubina", "Presión arterial / estado de conciencia"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="FDA SPL §8.6 · EMA EPAR · EASL",
                        official_reference_url=EMA_EPAR_URL,
                    ),
                )

        # Child-Pugh A or general impaired hepatic_status
        else:
            spec = POSOLOGY_CURATED_TIER1.get(inn)
            h_alert = HEPATIC_ALERTS_ES.get(inn)
            is_h_contra = bool(spec and spec.hepatic_contra_impaired)
            if is_h_contra or h_alert or (spec and spec.hepatic_max_daily_dose is not None):
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:hepatic:base:{inn}",
                        axis="hepatic",
                        severity="major" if is_h_contra else "moderate",
                        trigger_flags=triggers,
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="hepatic_impairment_label",
                        title_es=_tr(
                            lang,
                            f"{nm}: {'evitar o valorar alternativa en alteración hepática' if is_h_contra else 'precaución o tope hepático en ficha técnica'}",
                            f"{nm}: {'avoid or review alternative in hepatic impairment' if is_h_contra else 'hepatic precaution or label ceiling'}",
                            f"{nm}: {'evitar ou avaliar alternativa na insuficiência hepática' if is_h_contra else 'precaução ou limite hepático em bula'}",
                        ),
                        clinical_detail_es=h_alert
                        or (
                            f"Tope hepático de referencia: ≤{spec.hepatic_max_daily_dose:g} {spec.canonical_unit}/día."
                            if (spec and spec.hepatic_max_daily_dose is not None)
                            else "Requiere vigilancia de perfil hepático según ficha técnica."
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} requiere cuidado adicional cuando el hígado está alterado.",
                            f"{nm} requires extra monitoring when liver function is reduced.",
                            f"{nm} exige cuidado adicional quando a função hepática está alterada.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Monitorizar transaminasas/bilirrubina y confirmar pauta hepática en ficha técnica.",
                            "Monitor transaminases/bilirubin and verify hepatic labeling.",
                            "Monitorar transaminases/bilirrubina e confirmar posologia hepática em bula.",
                        ),
                        monitoring_cues_es=["AST / ALT / Bilirrubina"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="FDA SPL §8.6 · AEMPS CIMA §4.2",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

    # Aggregate Hepatic Encephalopathy precipitant load in Child-Pugh B/C
    if he_drugs and cp in ("child_b", "child_c"):
        uniq_he_pairs: list[tuple[str, str]] = []
        seen_he_inns: set[str] = set()
        for he_inn, he_nm in he_drugs:
            if he_inn not in seen_he_inns:
                seen_he_inns.add(he_inn)
                uniq_he_pairs.append((he_inn, he_nm))
        uniq_he = [nm for _inn, nm in uniq_he_pairs]
        uniq_he_inns = [inn for inn, _nm in uniq_he_pairs]
        he_set = set(uniq_he_inns)
        he_mechs_es: list[str] = []
        if he_set & BENZOS_AND_Z:
            he_mechs_es.append("sedantes GABAérgicos (benzodiacepinas/Z)")
        if he_set & SYSTEMIC_OPIOIDS:
            he_mechs_es.append("opioides (sedación y estreñimiento)")
        if he_set & K_DEPLETING_DIURETICS:
            he_mechs_es.append("diuréticos depletores de potasio (hipokalemia/alcalosis)")
        if he_set & CLASSIC_PPIS:
            he_mechs_es.append("IBP crónicos (riesgo de PBE y encefalopatía)")
        if he_set & {"valproic acid", "topiramate", "acetazolamide", "methenamine"}:
            he_mechs_es.append("agentes hiperamonemiantes")
        if he_set - (BENZOS_AND_Z | SYSTEMIC_OPIOIDS | K_DEPLETING_DIURETICS | CLASSIC_PPIS | {"valproic acid", "topiramate", "acetazolamide", "methenamine"}):
            he_mechs_es.append("fármacos sedantes/anticolinérgicos del SNC")
        he_mech_str = ", ".join(he_mechs_es) if he_mechs_es else "fármacos precipitantes de encefalopatía"
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:hepatic:encephalopathy_precipitants",
                axis="hepatic",
                severity="critical" if (cp == "child_c" or len(uniq_he) >= 2) else "major",
                trigger_flags=[cp],
                involved_drugs_es=uniq_he[:8],
                involved_drugs_en=uniq_he_inns[:8],
                mechanism_code="hepatic_encephalopathy_load",
                title_es=_tr(
                    lang,
                    f"Carga de precipitantes de encefalopatía hepática ({len(uniq_he)} fármacos): {', '.join(uniq_he[:4])}",
                    f"Hepatic encephalopathy precipitant burden ({len(uniq_he)} drugs): {', '.join(uniq_he[:4])}",
                    f"Carga de precipitantes de encefalopatia hepática ({len(uniq_he)} fármacos): {', '.join(uniq_he[:4])}",
                ),
                clinical_detail_es=_tr(
                    lang,
                    f"Presencia activa de {he_mech_str}, desencadenantes reconocidos de encefalopatía hepática en cirrosis descompensada (EASL/AASLD).",
                    f"Active precipitants detected ({', '.join(uniq_he[:4])}): recognized triggers of hepatic encephalopathy in decompensated cirrhosis (EASL/AASLD).",
                    f"Presença ativa de precipitantes de encefalopatia hepática ({', '.join(uniq_he[:4])}) na cirrose descompensada (EASL/AASLD).",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Estos medicamentos pueden aumentar la somnolencia o confusión cuando el hígado está debilitado.",
                    "These medicines can increase drowsiness or confusion when liver function is impaired.",
                    "Estes medicamentos podem aumentar sonolência ou confusão quando o fígado está enfraquecido.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Revisar deprescripción o reducción de los precipitantes activos presentes, asegurar tránsito intestinal y vigilar K+ y estado neurológico.",
                    "Review deprescribing or reduction of active precipitants, maintain bowel transit, and monitor K+ and mental status.",
                    "Avaliar desprescrição ou redução dos precipitantes ativos, manter trânsito intestinal e monitorar K+ e estado mental.",
                ),
                monitoring_cues_es=["Estado mental / asterixis (West Haven)", "Potasio (K+) y función renal"],
                linked_lab_exam_ids=["liver_panel", "potassium"],
                source_citation="EASL / AASLD Hepatic Encephalopathy Guidelines · FDA SPL",
                official_reference_url=EASL_URL,
            ),
        )

    return triggers


def _eval_metabolic_axis(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: SupportedLang,
    findings: dict[str, HospitalSafetyFinding],
) -> list[str]:
    flags = list(profile.metabolic_flags)
    inns = {d.inn_en for d in active_drugs}
    by_inn = {d.inn_en: d for d in active_drugs}

    # Collect QTc drugs in regimen (both hospital high-risk list and PD_RISK_TAGS)
    qtc_drugs = [
        d for d in active_drugs
        if d.inn_en not in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS
        and (d.inn_en in HIGH_RISK_QTC_INNS or "qt_prolongation" in PD_RISK_TAGS.get(d.inn_en, ()))
    ]

    # Proactive ICU/Hospital QTc stacking alert even if baseline_qtc_prolonged not ticked yet!
    has_low_k_mg = ("hypokalemia" in flags) or ("hypomagnesemia" in flags)
    has_qtc_flag = "baseline_qtc_prolonged" in flags
    if qtc_drugs and (has_qtc_flag or has_low_k_mg or (profile.is_hospital_setting and len(qtc_drugs) >= 2)):
        qtc_names = [_drug_name(d, lang) for d in qtc_drugs]
        sev_qt: HospitalFindingSeverity = (
            "critical"
            if (has_qtc_flag and (has_low_k_mg or len(qtc_drugs) >= 2)) or (has_low_k_mg and len(qtc_drugs) >= 2)
            else ("major" if (has_qtc_flag or has_low_k_mg or len(qtc_drugs) >= 3) else "moderate")
        )
        t_flags = [f for f in ("baseline_qtc_prolonged", "hypokalemia", "hypomagnesemia") if f in flags] or [profile.care_setting]
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:metabolic:qtc_torsades_multiplier",
                axis="metabolic_electrolyte",
                severity=sev_qt,
                trigger_flags=t_flags,
                involved_drugs_es=qtc_names[:12],
                involved_drugs_en=[d.inn_en for d in qtc_drugs],
                mechanism_code="qtc_torsades_electrolyte_stack",
                title_es=_tr(
                    lang,
                    f"Riesgo multiplicado de prolongación QTc / Torsades de Pointes ({len(qtc_names)} fármacos QTc)",
                    f"Multiplied QTc prolongation / Torsades de Pointes risk ({len(qtc_names)} QTc drugs)",
                    f"Risco multiplicado de prolongamento QTc / Torsades de Pointes ({len(qtc_names)} fármacos QTc)",
                ),
                clinical_detail_es=_tr(
                    lang,
                    f"Fármacos involucrados: {', '.join(qtc_names[:6])}. La hipokalemia, hipomagnesemia y el QTc basal prolongado multiplican de forma no lineal el riesgo de arritmia ventricular polimorfa (Torsades de Pointes).",
                    f"Involved drugs: {', '.join(qtc_names[:6])}. Hypokalemia, hypomagnesemia, and baseline QTc prolongation non-linearly amplify Torsades de Pointes arrhythmia risk.",
                    f"Fármacos envolvidos: {', '.join(qtc_names[:6])}. Hipocalemia, hipomagnesemia e QTc basal longo ampliam de forma não linear o risco de Torsades de Pointes.",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Esta combinación junto con electrolitos bajos o QT prolongado exige vigilar el ritmo cardíaco (ECG).",
                    "This combination alongside low electrolytes or prolonged QT requires heart-rhythm (ECG) monitoring.",
                    "Esta combinação com eletrólitos baixos ou QT longo exige monitorização do ritmo cardíaco (ECG).",
                ),
                action_cue_es=_tr(
                    lang,
                    "Corregir K+ (meta ≥4,0 mEq/L) y Mg2+ (≥2,0 mg/dL), realizar ECG/telemetría seriada y revisar si puede sustituirse algún agente QTc.",
                    "Replete K+ and Mg2+, obtain serial ECG/telemetry, and evaluate replacing non-essential QTc agents.",
                    "Repor K+ e Mg2+, realizar ECG/telemetria seriada e avaliar substituição de agentes QTc não essenciais.",
                ),
                monitoring_cues_es=["ECG 12 derivaciones / QTc seriado", "Potasio (K+) y Magnesio (Mg2+) séricos"],
                linked_lab_exam_ids=["qtc_ecg", "potassium"],
                source_citation="FDA SPL §5 · EMA EPAR · AHA/ACC QTc Consensus",
                official_reference_url=FDA_DAILYMED_URL,
            ),
        )

    # Digoxin + Hypokalemia / Hypomagnesemia -> CRITICAL
    if "digoxin" in inns and has_low_k_mg:
        dn = _drug_name(by_inn["digoxin"], lang)
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:metabolic:digoxin_low_k_mg",
                axis="metabolic_electrolyte",
                severity="critical",
                trigger_flags=[f for f in ("hypokalemia", "hypomagnesemia") if f in flags],
                drug_inn_en="digoxin",
                drug_inn_es=dn,
                involved_drugs_es=[dn],
                mechanism_code="digoxin_electrolyte_toxicity",
                title_es=_tr(
                    lang,
                    f"{dn} + K+/Mg2+ bajos: alto riesgo de intoxicación digitálica incluso con niveles terapéuticos",
                    f"{dn} + low K+/Mg2+: high risk of digoxin toxicity even at normal serum levels",
                    f"{dn} + K+/Mg2+ baixos: alto risco de intoxicação digitálica mesmo com níveis terapêuticos",
                ),
                clinical_detail_es=_tr(
                    lang,
                    "La hipokalemia e hipomagnesemia aumentan la afinidad de digoxina por la bomba Na+/K+-ATPasa miocárdica, precipitando arritmias graves incluso con digoxinemia en rango normal (FDA SPL §5).",
                    "Hypokalemia and hypomagnesemia enhance myocardial Na+/K+-ATPase binding of digoxin, precipitating severe arrhythmias even at therapeutic serum digoxin concentrations (FDA SPL §5).",
                    "Hipocalemia e hipomagnesemia aumentam a ligação da digoxina à bomba Na+/K+-ATPase, precipitando arritmias graves mesmo com digoxinemia normal.",
                ),
                patient_summary_es=_tr(
                    lang,
                    "El potasio o magnesio bajos vuelven más tóxica la digoxina para el corazón.",
                    "Low potassium or magnesium makes digoxin much more toxic to the heart.",
                    "Potássio ou magnésio baixos aumentam a toxicidade cardíaca da digoxina.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Priorizar reposición de K+ y Mg2+, vigilar ECG y valorar digoxinemia valle.",
                    "Prioritize K+/Mg2+ repletion, ECG monitoring, and trough digoxin level assessment.",
                    "Priorizar reposição de K+/Mg2+, monitorização ECG e digoxinemia de vale.",
                ),
                monitoring_cues_es=["Potasio y Magnesio séricos", "Digoxinemia valle y ECG"],
                linked_lab_exam_ids=["digoxin_level", "potassium", "qtc_ecg"],
                source_citation="FDA SPL §5 · AEMPS CIMA §4.4",
                official_reference_url=FDA_DAILYMED_URL,
            ),
        )

    # 5-Oxoproline (pyroglutamic) metabolic acidosis trap: Acetaminophen + Flucloxacillin!
    if "acetaminophen" in inns and "flucloxacillin" in inns and (
        "metabolic_acidosis" in flags or "hypoalbuminemia_malnutrition" in profile.nutritional_flags or profile.is_hospital_setting
    ):
        ap_n = _drug_name(by_inn["acetaminophen"], lang)
        fl_n = _drug_name(by_inn["flucloxacillin"], lang)
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:metabolic:pyroglutamic_hagma",
                axis="metabolic_electrolyte",
                severity="critical",
                trigger_flags=["metabolic_acidosis"] if "metabolic_acidosis" in flags else [profile.care_setting],
                involved_drugs_es=[ap_n, fl_n],
                involved_drugs_en=["acetaminophen", "flucloxacillin"],
                mechanism_code="pyroglutamic_acidosis_5oxoproline",
                title_es=_tr(
                    lang,
                    f"{ap_n} + {fl_n}: alerta EMA de acidosis metabólica por 5-oxoprolina (piroglutámica)",
                    f"{ap_n} + {fl_n}: EMA warning for 5-oxoproline (pyroglutamic) high-anion-gap acidosis",
                    f"{ap_n} + {fl_n}: alerta EMA de acidose metabólica por 5-oxoprolina (piroglutâmica)",
                ),
                clinical_detail_es=_tr(
                    lang,
                    "Alerta regulatoria EMA/AEMPS: la combinación de paracetamol y flucloxacilina —especialmente en desnutrición, sepsis, ERC o edad avanzada— puede desencadenar acidosis metabólica con anión gap elevado por acumulación de 5-oxoprolina.",
                    "EMA regulatory warning: acetaminophen plus flucloxacillin—particularly in malnutrition, sepsis, CKD, or older adults—can trigger high-anion-gap metabolic acidosis due to 5-oxoproline accumulation.",
                    "Alerta regulatório EMA/AEMPS: paracetamol com flucloxacilina, sobretudo em desnutrição, sepse ou DRC, pode desencadear acidose metabólica com ânion gap elevado por 5-oxoprolina.",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Esta combinación hospitalaria exige vigilancia de acidez en sangre cuando hay debilidad o infección grave.",
                    "This inpatient combination requires blood-acid monitoring during severe illness or malnutrition.",
                    "Esta combinação hospitalar requer vigilância do equilíbrio ácido-base.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Monitorizar gasometría, bicarbonato y anión gap si coexisten; considerar analgesia alternativa en riesgo nutricional/sepsis.",
                    "Monitor blood gases, bicarbonate, and anion gap; consider alternative analgesia in sepsis/malnutrition.",
                    "Monitorar gasometria, bicarbonato e ânion gap; avaliar analgesia alternativa em sepse/desnutrição.",
                ),
                monitoring_cues_es=["Gasometría / Bicarbonato / Anión gap"],
                linked_lab_exam_ids=["egfr_creatinine"],
                source_citation="EMA PRAC 2024 · AEMPS CIMA §4.4",
                official_reference_url=EMA_EPAR_URL,
            ),
        )

    for d in active_drugs:
        inn = d.inn_en
        if inn in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS:
            continue
        nm = _drug_name(d, lang)

        # Hypokalemia inducers
        if "hypokalemia" in flags and inn in HYPOKALEMIA_INDUCERS:
            is_k_binder = inn in ("polystyrene sulfonate", "patiromer", "sodium zirconium cyclosilicate")
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypok:{inn}",
                    axis="metabolic_electrolyte",
                    severity="major" if (is_k_binder or inn in ("furosemide", "torasemide", "bumetanide", "amphotericin b", "insulin", "insulin regular")) else "moderate",
                    trigger_flags=["hypokalemia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hypokalemia_aggravation",
                    title_es=_tr(
                        lang,
                        f"{nm}: quelante de potasio activo durante hipokalemia" if is_k_binder else f"{nm}: favorece pérdida o desplazamiento intracelular de potasio",
                        f"{nm}: active potassium binder during hypokalemia" if is_k_binder else f"{nm}: promotes potassium loss or intracellular shift",
                        f"{nm}: quelante de potássio ativo durante hipocalemia" if is_k_binder else f"{nm}: favorece perda ou deslocamento intracelular de potássio",
                    ),
                    clinical_detail_es=_tr(
                        lang,
                        "Los quelantes gastrointestinales de potasio profundizan activamente la hipokalemia existente, con alto riesgo de arritmias cardíacas.",
                        "Gastrointestinal potassium binders actively worsen existing hypokalemia, sharply raising arrhythmia risk.",
                        "Quelantes gastrointestinais de potássio agravam ativamente a hipocalemia, elevando risco arrítmico.",
                    ) if is_k_binder else _tr(
                        lang,
                        "Puede profundizar la hipokalemia existente y potenciar arritmias cardíacas o debilidad neuromuscular.",
                        "May deepen existing hypokalemia and precipitate arrhythmias or neuromuscular weakness.",
                        "Pode agravar a hipocalemia existente e precipitar arritmias.",
                    ),
                    patient_summary_es=_tr(lang, f"{nm} puede bajar aún más el potasio en sangre.", f"{nm} may lower blood potassium further.", f"{nm} pode reduzir ainda mais o potássio no sangue."),
                    action_cue_es=_tr(
                        lang,
                        "Valorar pausa inmediata del quelante de potasio hasta normalizar K+ sérico y monitorizar electrolitos/ECG.",
                        "Evaluate immediate hold of potassium binder until serum K+ normalizes and monitor electrolytes/ECG.",
                        "Avaliar pausa imediata do quelante de potássio até normalizar K+ sérico.",
                    ) if is_k_binder else _tr(
                        lang,
                        "Controlar K+ y Mg2+ seriados y coordinar reposición electrolítica.",
                        "Monitor serial K+/Mg2+ and coordinate electrolyte repletion.",
                        "Monitorar K+ e Mg2+ seriados e coordenar reposição eletrolítica.",
                    ),
                    monitoring_cues_es=["Potasio (K+) y Magnesio (Mg2+)"],
                    linked_lab_exam_ids=["potassium", "qtc_ecg"] if is_k_binder else ["potassium"],
                    source_citation="FDA SPL §5 · AEMPS CIMA §4.4",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hypomagnesemia inducers
        if "hypomagnesemia" in flags and inn in HYPOMAGNESEMIA_INDUCERS:
            if inn in CLASSIC_PPIS:
                mg_det = _tr(lang, "El uso prolongado de IBP reduce la absorción intestinal de magnesio (alerta FDA), manteniendo hipokalemia refractaria y riesgo QTc.", "Long-term PPI use impairs intestinal magnesium absorption (FDA safety alert), sustaining refractory hypokalemia and QTc risk.", "O uso prolongado de IBP reduz a absorção intestinal de magnésio (alerta FDA), sustentando hipocalemia refratária e risco QTc.")
                mg_act = _tr(lang, "Monitorizar Mg2+ sérico, reponer magnesio y reevaluar indicación de IBP si no es esencial.", "Monitor serum Mg2+, replete magnesium, and reassess non-essential PPI use.", "Monitorar Mg2+ sérico, repor magnésio e reavaliar indicação do IBP.")
                mg_labs = ["potassium", "micronutrients_b12_mg_ferritin"]
            elif inn == "digoxin":
                mg_det = _tr(lang, "La hipomagnesemia potencia la toxicidad miocárdica y arrítmica de digoxina incluso con niveles séricos en rango normal.", "Hypomagnesemia potentiates myocardial and arrhythmic digoxin toxicity even at normal serum levels.", "A hipomagnesemia potencializa a toxicidade miocárdica e arrítmica da digoxina mesmo com níveis normais.")
                mg_act = _tr(lang, "Reponer magnesio/potasio con prioridad y vigilar ECG y digoxinemia.", "Replete magnesium/potassium promptly and monitor ECG and digoxin levels.", "Repor magnésio/potássio prontamente e monitorar ECG e digoxinemia.")
                mg_labs = ["digoxin_level", "potassium", "qtc_ecg"]
            elif inn in INSULINS:
                mg_det = _tr(lang, "La insulina desplaza Mg2+ y K+ al espacio intracelular, pudiendo profundizar la hipomagnesemia existente.", "Insulin drives intracellular shift of Mg2+ and K+, potentially deepening existing hypomagnesemia.", "A insulina desloca Mg2+ e K+ para o meio intracelular, podendo agravar a hipomagnesemia.")
                mg_act = _tr(lang, "Monitorizar Mg2+ y K+ seriados y coordinar reposición de magnesio.", "Monitor serial Mg2+/K+ and coordinate magnesium repletion.", "Monitorar Mg2+ e K+ seriados e coordenar reposição de magnésio.")
                mg_labs = ["potassium", "micronutrients_b12_mg_ferritin"]
            else:
                mg_det = _tr(lang, "Incrementa la pérdida tubular renal de magnesio, dificultando corregir hipokalemia y elevando riesgo de arritmias/QTc.", "Increases renal tubular Mg2+ wasting, impairing hypokalemia correction and raising arrhythmia/QTc risk.", "Aumenta a perda renal tubular de magnésio, dificultando correção de hipocalemia e elevando risco arrítmico.")
                mg_act = _tr(lang, "Monitorizar Mg2+ y K+ seriados y coordinar reposición de magnesio.", "Monitor serial Mg2+ and K+ and coordinate magnesium repletion.", "Monitorar Mg2+ e K+ seriados e coordenar reposição de magnésio.")
                mg_labs = ["potassium", "tacrolimus_trough", "micronutrients_b12_mg_ferritin"] if inn == "tacrolimus" else ["potassium", "micronutrients_b12_mg_ferritin"]
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypomg:{inn}",
                    axis="metabolic_electrolyte",
                    severity="major" if inn in ("amphotericin b", "cisplatin", "tacrolimus", "cyclosporine", "gentamicin", "amikacin", "digoxin") else "moderate",
                    trigger_flags=["hypomagnesemia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hypomagnesemia_aggravation",
                    title_es=_tr(lang, f"{nm}: riesgo aumentado / pérdida de magnesio en hipomagnesemia", f"{nm}: magnesium depletion or heightened risk in hypomagnesemia", f"{nm}: depleção ou risco aumentado na hipomagnesemia"),
                    clinical_detail_es=mg_det,
                    patient_summary_es=_tr(lang, f"{nm} exige vigilancia estrecha cuando el magnesio en sangre está bajo.", f"{nm} requires close monitoring when blood magnesium is low.", f"{nm} exige vigilância estreita com magnésio baixo."),
                    action_cue_es=mg_act,
                    monitoring_cues_es=["Magnesio (Mg2+) y Potasio (K+)"],
                    linked_lab_exam_ids=mg_labs,
                    source_citation="FDA SPL §5 · AEMPS CIMA §4.4",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hyperkalemia traps
        if "hyperkalemia" in flags and inn in HYPERKALEMIA_TRAPS:
            sev_hk: HospitalFindingSeverity = (
                "critical"
                if inn in (K_SPARING_AGENTS | {"potassium chloride", "potassium citrate", "potassium phosphate", "trimethoprim", "pentamidine"})
                else "major"
            )
            if inn in RAAS_BLOCKERS:
                hk_det = _tr(lang, "Reduce la excreción renal de potasio al disminuir aldosterona, pudiendo agravar la hiperkalemia con riesgo arrítmico.", "Reduces aldosterone-mediated renal K+ excretion, compounding hyperkalemia and arrhythmia risk.", "Reduz a excreção renal de potássio mediada por aldosterona, agravando a hipercalemia.")
                hk_labs = ["potassium", "egfr_creatinine", "qtc_ecg"]
            elif inn in K_SPARING_AGENTS:
                hk_det = _tr(lang, "Retención directa de potasio en el túbulo colector (bloqueo mineralocorticoide o canal ENaC); alto riesgo de hiperkalemia grave.", "Direct collecting-duct K+ retention (MR or ENaC blockade); high risk of severe hyperkalemia.", "Retenção direta de potássio no túbulo coletor; alto risco de hipercalemia grave.")
                hk_labs = ["potassium", "egfr_creatinine", "qtc_ecg"]
            elif inn in ("potassium chloride", "potassium citrate", "potassium phosphate", "oral phosphate salts"):
                hk_det = _tr(lang, "Aporte exógeno directo de sales de potasio durante hiperkalemia activa, con riesgo inmediato de arritmia cardíaca.", "Direct exogenous potassium load during active hyperkalemia, risking acute cardiac arrhythmia.", "Aporte exógeno direto de sais de potássio durante hipercalemia ativa, com risco arrítmico imediato.")
                hk_labs = ["potassium", "qtc_ecg"]
            elif inn in HEPARINS:
                hk_det = _tr(lang, "Las heparinas suprimen de forma reversible la síntesis adrenal de aldosterona tras ≥3–5 días, elevando el potasio sérico.", "Heparins reversibly suppress adrenal aldosterone synthesis after ≥3–5 days, elevating serum K+.", "Heparinas suprimem reversivelmente a síntese de aldosterona após ≥3–5 dias, elevando o K+ sérico.")
                hk_labs = ["potassium", "qtc_ecg"]
            elif inn in ("trimethoprim", "sulfamethoxazole", "pentamidine"):
                hk_det = _tr(lang, "Bloqueo tipo amilorida del canal epitelial de sodio (ENaC) en el túbulo colector, reduciendo la excreción urinaria de potasio.", "Amiloride-like ENaC blockade in the renal collecting duct impairs urinary K+ excretion.", "Bloqueio tipo amilorida do canal ENaC no túbulo coletor, reduzindo excreção de potássio.")
                hk_labs = ["potassium", "egfr_creatinine", "qtc_ecg"]
            elif inn in ("tacrolimus", "cyclosporine", "voclosporin"):
                hk_det = _tr(lang, "Los inhibidores de calcineurina deterioran la secreción tubular renal de potasio y favorecen acidosis tubular tipo 4.", "Calcineurin inhibitors impair renal tubular K+ secretion and promote type-4 RTA hyperkalemia.", "Inibidores de calcineurina reduzem a secreção tubular de K+ e favorecem acidose tubular tipo 4.")
                hk_labs = ["potassium", "tacrolimus_trough", "qtc_ecg"] if inn == "tacrolimus" else ["potassium", "egfr_creatinine", "qtc_ecg"]
            elif inn in SYSTEMIC_NSAIDS:
                hk_det = _tr(lang, "Los AINEs inducen hipoaldosteronismo hiporreninémico y reducen la TFG, potenciando hiperkalemia.", "Systemic NSAIDs induce hyporeninemic hypoaldosteronism and reduce GFR, worsening hyperkalemia.", "AINEs sistêmicos induzem hipoaldosteronismo hiporreninêmico e reduzem TFG, agravando hipercalemia.")
                hk_labs = ["potassium", "egfr_creatinine", "qtc_ecg"]
            else:
                hk_det = _tr(lang, "Puede reducir la captación celular de potasio o favorecer desplazamiento extracelular, agravando la hiperkalemia.", "May reduce cellular K+ uptake or promote extracellular shift, compounding hyperkalemia.", "Pode reduzir a captação celular de K+ ou favorecer deslocamento extracelular.")
                hk_labs = ["digoxin_level", "potassium", "qtc_ecg"] if inn == "digoxin" else ["potassium", "qtc_ecg"]
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hyperk:{inn}",
                    axis="metabolic_electrolyte",
                    severity=sev_hk,
                    trigger_flags=["hyperkalemia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hyperkalemia_trap",
                    title_es=_tr(lang, f"{nm}: eleva potasio sérico en presencia de hiperkalemia", f"{nm}: elevates serum potassium in active hyperkalemia", f"{nm}: eleva potássio sérico na hipercalemia ativa"),
                    clinical_detail_es=hk_det,
                    patient_summary_es=_tr(lang, f"{nm} puede subir peligrosamente el potasio en sangre.", f"{nm} can raise blood potassium to unsafe levels.", f"{nm} pode elevar perigosamente o potássio no sangue."),
                    action_cue_es=_tr(lang, "Evaluar pausa temporal o ajuste, realizar ECG si hiperkalemia significativa y controlar K+ sérico seriado.", "Evaluate temporary hold/adjustment, ECG if significant hyperkalemia, and serial serum K+.", "Avaliar pausa temporária ou ajuste, ECG e controle seriado de K+ sérico."),
                    monitoring_cues_es=["Potasio (K+) sérico seriado", "ECG si hiperkalemia moderada-grave"],
                    linked_lab_exam_ids=hk_labs,
                    source_citation="FDA SPL §5 · KDIGO · AEMPS CIMA §4.4",
                    official_reference_url=KDIGO_URL,
                ),
            )

        # Hyponatremia / SIADH triggers
        if "hyponatremia" in flags and inn in HYPONATREMIA_SIADH_TRIGGERS:
            sev_na: HospitalFindingSeverity = "critical" if inn in ("desmopressin", "vasopressin", "terlipressin", "oxytocin", "hydrochlorothiazide", "chlorthalidone", "indapamide", "oxcarbazepine", "carbamazepine") else "major"
            if inn in ("hydrochlorothiazide", "chlorthalidone", "indapamide", "metolazone"):
                na_det = _tr(lang, "Los diuréticos tiazídicos deterioran la dilución renal de agua libre y son una de las causas más frecuentes de hiponatremia severa.", "Thiazide diuretics impair renal free-water dilution and are a leading trigger of severe hyponatremia.", "Diuréticos tiazídicos prejudicam a diluição renal de água livre e são causa frequente de hiponatremia grave.")
            elif inn in ("desmopressin", "vasopressin", "terlipressin", "oxytocin"):
                na_det = _tr(lang, "Efecto antidiurético V2 directo con retención marcada de agua libre y riesgo crítico de hiponatremia sintomática/convulsiones.", "Direct V2 antidiuretic free-water retention with critical risk of symptomatic hyponatremia and seizures.", "Efeito antidiurético V2 direto com retenção de água livre e risco crítico de hiponatremia grave.")
            elif inn in ("oxcarbazepine", "eslicarbazepine", "carbamazepine", "valproic acid", "lamotrigine", "levetiracetam"):
                na_det = _tr(lang, f"{nm} puede inducir SIADH o sensibilización tubular a ADH, reduciendo aún más el sodio sérico (riesgo de confusión o convulsiones).", f"{nm} can induce SIADH or renal ADH sensitivity, lowering serum sodium further (confusion/seizure risk).", f"{nm} pode induzir SIADH ou sensibilidade tubular ao ADH, reduzindo o sódio sérico.")
            else:
                na_det = _tr(lang, f"{nm} se asocia a síndrome de secreción inadecuada de ADH (SIADH) o pérdida renal de sodio, agravando hiponatremia con riesgo de confusión y caídas.", f"{nm} is associated with SIADH or renal sodium loss, worsening hyponatremia and raising confusion/fall risk.", f"{nm} associa-se a SIADH ou perda renal de sódio, agravando a hiponatremia.")
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypona:{inn}",
                    axis="metabolic_electrolyte",
                    severity=sev_na,
                    trigger_flags=["hyponatremia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hyponatremia_siadh_trigger",
                    title_es=_tr(lang, f"{nm}: desencadenante de hiponatremia / SIADH", f"{nm}: hyponatremia / SIADH trigger", f"{nm}: desencadeante de hiponatremia / SIADH"),
                    clinical_detail_es=na_det,
                    patient_summary_es=_tr(lang, f"{nm} puede bajar aún más el sodio en sangre.", f"{nm} may further lower blood sodium levels.", f"{nm} pode reduzir ainda mais o sódio no sangue."),
                    action_cue_es=_tr(lang, "Revisar alternativa sin SIADH, vigilar osmolaridad y controlar Na+ sérico evitando sobrecorrección rápida.", "Review non-SIADH alternatives, monitor serum Na+ and osmolality, and avoid overly rapid Na+ overcorrection.", "Avaliar alternativa sem SIADH e monitorar Na+ sérico evitando sobrecorreção rápida."),
                    monitoring_cues_es=["Sodio sérico (Na+) y osmolaridad plasmática/urinaria"],
                    linked_lab_exam_ids=["sodium"],
                    source_citation="FDA SPL §5 · AEMPS CIMA §4.4 · ESE Hyponatremia",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hyperglycemia / DKA / Euglycemic DKA
        if "hyperglycemia_dka" in flags and (inn in HYPERGLYCEMIA_DKA_INNS or inn == "metformin"):
            is_sglt2 = inn in SGLT2_INHIBITORS
            sev_glu: HospitalFindingSeverity = "critical" if (is_sglt2 or inn in ("metformin", "alpelisib")) else "major"
            if is_sglt2:
                glu_det = _tr(lang, "Los inhibidores SGLT2 pueden precipitar cetoacidosis diabética incluso con glucemias <250 mg/dL en sepsis, cirugía, ayuno o deshidratación (FDA SPL §5 · ADA/EASD).", "SGLT2 inhibitors can trigger life-threatening diabetic ketoacidosis even at glucose <250 mg/dL during acute illness, sepsis, fasting, or surgery (FDA SPL §5 · ADA/EASD).", "Inibidores SGLT2 podem desencadear CAD mesmo com glicemia <250 mg/dL durante doença aguda, sepse, jejum ou cirurgia.")
                glu_act = _tr(lang, "Evaluar pausa hospitalaria de iSGLT2 según protocolo ADA/EASD y monitorizar cetonemia/pH + glucemia capilar.", "Evaluate inpatient SGLT2i hold per ADA/EASD guidance and monitor ketones/pH + capillary glucose.", "Avaliar pausa hospitalar de iSGLT2 conforme ADA/EASD e monitorar cetonas/pH + glicemia capilar.")
                glu_mon, glu_labs = ["Glucemia capilar seriada", "Cetonemia / pH / bicarbonato"], ["hba1c"]
            elif inn == "metformin":
                glu_det = _tr(lang, "En hiperglucemia inestable, CAD o deshidratación aguda, metformina conlleva riesgo elevado de acidosis láctica (MALA).", "In unstable hyperglycemia, DKA, or acute dehydration, metformin carries high lactic acidosis (MALA) risk.", "Na hiperglicemia instável, CAD ou desidratação aguda, a metformina eleva risco de acidose láctica.")
                glu_act = _tr(lang, "Valorar pausa temporal intrahospitalaria de metformina hasta estabilizar pH, volemia y función renal.", "Review temporary inpatient metformin hold until pH, volume status, and renal function stabilize.", "Avaliar pausa hospitalar temporária da metformina até estabilizar pH, volemia e função renal.")
                glu_mon, glu_labs = ["Glucemia capilar seriada", "Lactato / pH y creatinina"], ["hba1c", "egfr_creatinine"]
            elif inn in SYSTEMIC_CORTICOSTEROIDS:
                glu_det = _tr(lang, "Los corticoides sistémicos inducen marcada resistencia a la insulina e hiperglucemia posprandial/vespertina.", "Systemic corticosteroids induce marked insulin resistance and postprandial/afternoon hyperglycemia.", "Corticoides sistêmicos induzem resistência à insulina e hiperglicemia pós-prandial/vespertina.")
                glu_act = _tr(lang, "Intensificar glucemia capilar (especialmente posalmuerzo/tarde) y ajustar esquema glucémico intrahospitalario con el equipo clínico.", "Intensify capillary glucose monitoring (especially afternoon/postprandial) and adjust inpatient glycemic plan.", "Intensificar glicemia capilar (sobretudo à tarde) e ajustar esquema glicêmico hospitalar.")
                glu_mon, glu_labs = ["Glucemia capilar seriada (énfasis vespertino)"], ["hba1c"]
            elif inn in ("nivolumab", "pembrolizumab", "atezolizumab", "durvalumab", "ipilimumab", "cemiplimab"):
                glu_det = _tr(lang, "Riesgo poco frecuente pero fulminante de diabetes tipo 1 autoinmune y cetoacidosis diabética asociada a inmunoterapia.", "Uncommon but fulminant risk of immune-checkpoint-induced autoimmune type-1 diabetes and DKA.", "Risco incomum mas fulminante de diabetes tipo 1 autoimune e CAD associada a imunoterapia.")
                glu_act = _tr(lang, "Controlar glucemia capilar y cetonemia/pH de forma precoz ante hiperglucemia aguda o síntomas de CAD.", "Monitor capillary glucose and blood ketones/pH promptly if acute hyperglycemia develops.", "Monitorar glicemia capilar e cetonemia/pH precocemente diante de hiperglicemia aguda.")
                glu_mon, glu_labs = ["Glucemia capilar seriada", "Cetonemia / pH ante hiperglucemia aguda"], ["hba1c"]
            elif inn in ("tacrolimus", "cyclosporine", "sirolimus", "everolimus", "alpelisib"):
                glu_det = _tr(lang, f"{nm} deteriora la secreción o señalización de insulina y puede descompensar agudamente la glucemia intrahospitalaria.", f"{nm} impairs insulin secretion or signaling and can acutely destabilize inpatient glycemia.", f"{nm} prejudica a secreção ou sinalização de insulina, descompensando a glicemia hospitalar.")
                glu_act = _tr(lang, "Monitorizar glucemia capilar seriada y ajustar esquema antidiabético según protocolo clínico.", "Monitor serial capillary glucose and adjust glycemic regimen per clinical protocol.", "Monitorar glicemia capilar seriada e ajustar esquema antidiabético conforme protocolo.")
                glu_mon = ["Glucemia capilar seriada"]
                glu_labs = ["hba1c", "tacrolimus_trough"] if inn == "tacrolimus" else ["hba1c"]
            else:
                glu_det = _tr(lang, f"{nm} puede elevar la glucemia y desestabilizar el control metabólico durante enfermedad aguda u hospitalización.", f"{nm} may elevate blood glucose and destabilize glycemic control during acute illness or hospitalization.", f"{nm} pode elevar a glicemia e desestabilizar o controle metabólico durante internação.")
                glu_act = _tr(lang, "Intensificar control de glucemia capilar y revisar pauta glucémica intrahospitalaria.", "Intensify capillary glucose monitoring and review inpatient glycemic regimen.", "Intensificar controle de glicemia capilar e revisar esquema glicêmico hospitalar.")
                glu_mon, glu_labs = ["Glucemia capilar seriada"], ["hba1c"]
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hyperglu:{inn}",
                    axis="metabolic_electrolyte",
                    severity=sev_glu,
                    trigger_flags=["hyperglycemia_dka"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="euglycemic_dka_sglt2" if is_sglt2 else "hyperglycemia_dka_precipitant",
                    title_es=_tr(
                        lang,
                        f"{nm}: ALERTA CRÍTICA de cetoacidosis diabética euglucémica (CAD) en hospitalización"
                        if is_sglt2
                        else f"{nm}: descompensación glucémica o riesgo en CAD/hiperglucemia",
                        f"{nm}: CRITICAL euglycemic DKA alert in hospitalized/unstable illness"
                        if is_sglt2
                        else f"{nm}: hyperglycemia or DKA instability risk",
                        f"{nm}: ALERTA CRÍTICO de cetoacidose diabética euglicêmica (CAD) em hospitalização"
                        if is_sglt2
                        else f"{nm}: risco de hiperglicemia ou instabilidade na CAD",
                    ),
                    clinical_detail_es=glu_det,
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} exige vigilancia estrecha del azúcar durante la hospitalización.",
                        f"{nm} requires close blood sugar monitoring during hospitalization.",
                        f"{nm} exige vigilância estreita da glicemia na hospitalização.",
                    ),
                    action_cue_es=glu_act,
                    monitoring_cues_es=glu_mon,
                    linked_lab_exam_ids=glu_labs,
                    source_citation="FDA SPL §5 · ADA/EASD Inpatient Glycemia",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hypoglycemia risk & adrenergic masking
        if "hypoglycemia_risk" in flags and inn in HYPOGLYCEMIA_AND_MASKING_INNS:
            is_bb = inn in (SYSTEMIC_BETA_BLOCKERS | {"timolol", "betaxolol", "clonidine"})
            sev_hypo: HospitalFindingSeverity = "critical" if inn in (INSULINS | SULFONYLUREAS) else "major"
            if is_bb:
                hypo_det = _tr(lang, "Atenúa síntomas adrenérgicos de alarma (taquicardia y temblor) y puede retrasar la recuperación glucémica (suele persistir sudoración fría).", "Blunts adrenergic warning symptoms (tachycardia/tremor) and may delay glucose recovery (diaphoresis usually persists).", "Atenua sinais adrenérgicos de alerta (taquicardia/tremor) e pode atrasar recuperação glicêmica.")
                hypo_act = _tr(lang, "Intensificar glucemia capilar programada sin confiar únicamente en síntomas adrenérgicos de alarma.", "Intensify scheduled capillary glucose monitoring rather than relying on adrenergic warning symptoms.", "Intensificar glicemia capilar programada sem depender apenas de sintomas adrenérgicos.")
            elif inn in INSULINS:
                hypo_det = _tr(lang, "Alto riesgo directo de hipoglucemia severa intrahospitalaria, especialmente ante ingesta irregular, ayuno o deterioro renal.", "Direct high risk of severe inpatient hypoglycemia, particularly with erratic intake, fasting, or renal decline.", "Alto risco direto de hipoglicemia grave hospitalar, sobretudo com jejum ou queda renal.")
                hypo_act = _tr(lang, "Revisar ajuste de bolos prandiales y dosis basal, intensificar glucemia capilar y mantener protocolo de rescate glucémico.", "Review prandial/basal insulin adjustments, intensify capillary glucose checks, and maintain rescue protocol.", "Revisar ajuste de insulina basal/prandial, intensificar glicemia capilar e manter protocolo de resgate.")
            elif inn in (SULFONYLUREAS | {"repaglinide"}):
                hypo_det = _tr(lang, "Secretagogo de insulina con alto riesgo de hipoglucemia grave y prolongada en hospitalización, ayuno o enfermedad renal.", "Insulin secretagogue carrying high risk of severe prolonged hypoglycemia during hospitalization, fasting, or CKD.", "Secretagogo de insulina com alto risco de hipoglicemia grave e prolongada na internação ou jejum.")
                hypo_act = _tr(lang, "Valorar pausa temporal de secretagogo durante hospitalización/inestabilidad y reforzar glucemia capilar.", "Evaluate holding secretagogue temporarily during hospitalization/instability and reinforce capillary glucose checks.", "Avaliar pausa temporária do secretagogo na internação e reforçar glicemia capilar.")
            elif inn in SYSTEMIC_FLUOROQUINOLONES:
                hypo_det = _tr(lang, "Alerta de seguridad FDA por disglucemia e hipoglucemia severa (incluyendo coma hipoglucémico) asociada a fluoroquinolonas sistémicas.", "FDA safety communication warns of severe dysglycemia and hypoglycemia with systemic fluoroquinolones.", "Alerta de segurança FDA para disglicemia e hipoglicemia grave associada a fluoroquinolonas sistêmicas.")
                hypo_act = _tr(lang, "Intensificar glucemia capilar y valorar alternativa antibiótica si se presentan hipoglucemias recurrentes.", "Intensify capillary glucose monitoring and consider an alternative antibiotic if hypoglycemia recurs.", "Intensificar glicemia capilar e avaliar antibiótico alternativo se houver hipoglicemias.")
            else:
                hypo_det = _tr(lang, f"{nm} se asocia a hipoglucemia clínica por estimulación insulínica o deterioro de la gluconeogénesis.", f"{nm} is associated with clinical hypoglycemia via insulin release or impaired gluconeogenesis.", f"{nm} associa-se a hipoglicemia por liberação insulínica ou redução da gliconeogênese.")
                hypo_act = _tr(lang, "Intensificar control de glucemia capilar y verificar protocolo de rescate glucémico.", "Intensify capillary glucose monitoring and verify hypoglycemia rescue protocol.", "Intensificar glicemia capilar e verificar protocolo de resgate glicêmico.")
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypoglu:{inn}",
                    axis="metabolic_electrolyte",
                    severity=sev_hypo,
                    trigger_flags=["hypoglycemia_risk"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hypoglycemia_masking" if is_bb else "severe_hypoglycemia_agent",
                    title_es=_tr(
                        lang,
                        f"{nm}: enmascara síntomas de alarma de hipoglucemia (taquicardia/temblor)"
                        if is_bb
                        else f"{nm}: alto riesgo de hipoglucemia severa intrahospitalaria",
                        f"{nm}: masks adrenergic hypoglycemia warning signs (tachycardia/tremor)"
                        if is_bb
                        else f"{nm}: high inpatient severe hypoglycemia risk",
                        f"{nm}: mascara sinais adrenérgicos de hipoglicemia (taquicardia/tremor)"
                        if is_bb
                        else f"{nm}: alto risco de hipoglicemia grave hospitalar",
                    ),
                    clinical_detail_es=hypo_det,
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} requiere vigilancia frecuente del azúcar en sangre para evitar bajadas bruscas.",
                        f"{nm} requires frequent blood sugar checks to avoid sudden drops.",
                        f"{nm} requer controles frequentes de glicemia para evitar quedas bruscas.",
                    ),
                    action_cue_es=hypo_act,
                    monitoring_cues_es=["Glucemia capilar antes de comidas / cada 4–6 h si NPO"],
                    linked_lab_exam_ids=["hba1c"],
                    source_citation="FDA SPL §5 · ADA Inpatient Care",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Metabolic / Lactic acidosis
        if "metabolic_acidosis" in flags and inn in LACTIC_AND_METABOLIC_ACIDOSIS_INNS:
            is_crit_ac = inn in ({"metformin", "linezolid", "propofol"} | SGLT2_INHIBITORS)
            if inn == "metformin":
                ac_tit = _tr(lang, f"{nm}: riesgo crítico de acidosis láctica (MALA)", f"{nm}: critical lactic acidosis (MALA) risk", f"{nm}: risco crítico de acidose láctica (MALA)")
                ac_det = _tr(lang, "Metformina está contraindicada en acidosis metabólica, hipoperfusión o hipoxemia por riesgo de acidosis láctica grave (MALA).", "Metformin is contraindicated in metabolic acidosis, hypoperfusion, or hypoxemia due to severe lactic acidosis (MALA) risk.", "Metformina é contraindicada na acidose metabólica ou hipoperfusão por risco de acidose láctica grave.")
                ac_act = _tr(lang, "Valorar pausa inmediata de metformina y monitorizar lactato, pH, bicarbonato y creatinina.", "Evaluate immediate metformin hold and monitor lactate, pH, bicarbonate, and creatinine.", "Avaliar pausa imediata da metformina e monitorar lactato, pH, bicarbonato e creatinina.")
                ac_mon, ac_labs = ["Lactato arterial y gasometría (pH / HCO3-)", "Creatinina sérica"], ["egfr_creatinine", "potassium"]
            elif inn == "propofol":
                ac_tit = _tr(lang, f"{nm}: riesgo de síndrome de infusión de propofol (PRIS)", f"{nm}: propofol infusion syndrome (PRIS) risk", f"{nm}: risco de síndrome de infusão de propofol (PRIS)")
                ac_det = _tr(lang, "La infusión prolongada o a dosis altas de propofol puede precipitar PRIS (acidosis láctica refractaria, rabdomiólisis/CK elevada, hiperkalemia y arritmias).", "Prolonged or high-dose propofol infusion risks PRIS (refractory lactic acidosis, rhabdomyolysis/elevated CK, hyperkalemia, arrhythmias).", "Infusão prolongada ou em alta dose de propofol pode precipitar PRIS (acidose láctica, rabdomiólise/CK, hipercalemia e arritmias).")
                ac_act = _tr(lang, "Evaluar relevo de sedación si se sospecha PRIS y monitorizar lactato, pH, CK, triglicéridos, K+ y ECG.", "Evaluate alternative sedation if PRIS is suspected and monitor lactate, pH, CK, triglycerides, K+, and ECG.", "Avaliar troca da sedação se suspeita de PRIS e monitorar lactato, pH, CK, triglicerídeos, K+ e ECG.")
                ac_mon, ac_labs = ["Lactato arterial y gasometría (pH / HCO3-)", "CPK, potasio (K+) y ECG"], ["cpk", "potassium", "qtc_ecg"]
            elif inn in SGLT2_INHIBITORS:
                ac_tit = _tr(lang, f"{nm}: riesgo crítico de cetoacidosis euglucémica en acidosis metabólica", f"{nm}: critical euglycemic DKA risk in metabolic acidosis", f"{nm}: risco crítico de CAD euglicêmica na acidose metabólica")
                ac_det = _tr(lang, "Los iSGLT2 pueden causar o agravar acidosis metabólica con anión gap elevado por cetoacidosis euglucémica incluso con glucemia casi normal.", "SGLT2 inhibitors can cause or worsen high-anion-gap metabolic acidosis via euglycemic DKA even with near-normal glucose.", "Inibidores SGLT2 podem causar ou agravar acidose metabólica por cetoacidose euglicêmica.")
                ac_act = _tr(lang, "Evaluar pausa inmediata del iSGLT2 y monitorizar cetonemia, pH, bicarbonato y glucemia.", "Evaluate immediate SGLT2i hold and monitor blood ketones, pH, bicarbonate, and glucose.", "Avaliar pausa imediata do iSGLT2 e monitorar cetonemia, pH, bicarbonato e glicemia.")
                ac_mon, ac_labs = ["Cetonemia, pH y bicarbonato", "Glucemia capilar"], ["potassium", "hba1c"]
            elif inn == "linezolid" or inn in NRTIS:
                ac_tit = _tr(lang, f"{nm}: riesgo de acidosis láctica por toxicidad mitocondrial", f"{nm}: mitochondrial lactic acidosis risk", f"{nm}: risco de acidose láctica por toxicidade mitocondrial")
                ac_det = _tr(lang, "La exposición prolongada inhibe la fosforilación oxidativa mitocondrial, induciendo acidosis láctica tipo B.", "Prolonged exposure impairs mitochondrial oxidative phosphorylation, risking type-B lactic acidosis.", "A exposição prolongada prejudica a fosforilação oxidativa mitocondrial, causando acidose láctica tipo B.")
                ac_act = _tr(lang, "Monitorizar lactato, bicarbonato y pH; valorar alternativa terapéutica si acidosis en curso.", "Monitor lactate, bicarbonate, and pH; evaluate an alternative agent if acidosis persists.", "Monitorar lactato, bicarbonato e pH; avaliar alternativa se acidose ativa.")
                ac_mon = ["Lactato arterial y gasometría (pH / HCO3-)"]
                ac_labs = ["cbc_anc", "liver_panel"] if inn == "linezolid" else ["liver_panel", "egfr_creatinine"]
            elif inn in ("acetaminophen", "flucloxacillin"):
                ac_tit = _tr(lang, f"{nm}: riesgo de acidosis metabólica por 5-oxoprolina (anión gap elevado)", f"{nm}: 5-oxoproline (pyroglutamic) high-anion-gap acidosis risk", f"{nm}: risco de acidose metabólica por 5-oxoprolina")
                ac_det = _tr(lang, "En sepsis, desnutrición o ERC la depleción de glutatión favorece acidosis piroglutámica (especialmente al combinar paracetamol + flucloxacilina).", "Glutathione depletion in sepsis, malnutrition, or CKD risks pyroglutamic acidosis (especially if acetaminophen + flucloxacillin co-occur).", "A depleção de glutationa na sepse, desnutrição ou DRC favorece acidose piroglutâmica.")
                ac_act = _tr(lang, "Monitorizar bicarbonato, anión gap y perfil hepático; revisar techo diario o alternativa.", "Monitor bicarbonate, anion gap, and liver panel; review daily ceiling or alternative.", "Monitorar bicarbonato, ânion gap e perfil hepático; revisar dose máxima.")
                ac_mon, ac_labs = ["Gasometría (pH / HCO3- / anión gap)", "Perfil hepático"], ["liver_panel", "egfr_creatinine"]
            elif inn in ("acetazolamide", "topiramate", "zonisamide", "amphotericin b", "ifosfamide", "spironolactone"):
                ac_tit = _tr(lang, f"{nm}: riesgo de acidosis metabólica hiperclorémica / tubular renal", f"{nm}: hyperchloremic / renal tubular metabolic acidosis risk", f"{nm}: risco de acidose metabólica hiperclorêmica / tubular renal")
                ac_det = _tr(lang, "Favorece pérdida tubular de bicarbonato (inhibición de anhidrasa carbónica o acidosis tubular renal) profundizando la acidosis metabólica.", "Promotes renal tubular bicarbonate wasting (carbonic anhydrase inhibition or RTA), worsening metabolic acidosis.", "Favorece perda tubular de bicarbonato ou acidose tubular renal, agravando a acidose metabólica.")
                ac_act = _tr(lang, "Controlar bicarbonato, cloro, pH y potasio sérico; evaluar ajuste o alternativa.", "Monitor bicarbonate, chloride, pH, and serum potassium; review adjustment or alternative.", "Monitorar bicarbonato, cloro, pH e potássio sérico; avaliar ajuste ou alternativa.")
                ac_mon, ac_labs = ["Gasometría (pH / HCO3- / cloro)", "Potasio (K+)"], ["potassium", "egfr_creatinine"]
            else:
                ac_tit = _tr(lang, f"{nm}: asociado a hiperlactatemia o acidosis metabólica", f"{nm}: associated with hyperlactatemia or metabolic acidosis", f"{nm}: associado a hiperlactatemia ou acidose metabólica")
                ac_det = _tr(lang, f"{nm} puede inducir hiperlactatemia (glucólisis aeróbica o toxicidad metabólica) o agravar una acidosis con anión gap elevado.", f"{nm} may induce hyperlactatemia or compound high-anion-gap metabolic acidosis.", f"{nm} pode induzir hiperlactatemia ou agravar acidose metabólica.")
                ac_act = _tr(lang, "Correlacionar lactato, pH y anión gap con el cuadro clínico y revisar dosis o alternativa.", "Correlate lactate, pH, and anion gap clinically and review dosing or alternatives.", "Correlacionar lactato, pH e ânion gap com o quadro clínico e revisar dose.")
                ac_mon, ac_labs = ["Lactato arterial y gasometría (pH / HCO3-)"], ["egfr_creatinine", "potassium"]
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:acidosis:{inn}",
                    axis="metabolic_electrolyte",
                    severity="critical" if is_crit_ac else "major",
                    trigger_flags=["metabolic_acidosis"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="metabolic_lactic_acidosis",
                    title_es=ac_tit,
                    clinical_detail_es=ac_det,
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} exige revisión urgente cuando existe acidosis o lactato elevado.",
                        f"{nm} requires urgent review when metabolic acidosis or high lactate is present.",
                        f"{nm} exige revisão urgente na presença de acidose metabólica ou lactato elevado.",
                    ),
                    action_cue_es=ac_act,
                    monitoring_cues_es=ac_mon,
                    linked_lab_exam_ids=ac_labs,
                    source_citation="FDA SPL Boxed/§5 · AEMPS CIMA §4.3/§4.4",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Severe Obesity weight-dosing cautions
        if "obesity_severe" in flags and inn in OBESITY_WEIGHT_DOSING_INNS:
            if inn in (HEPARINS | {"fondaparinux"}):
                ob_det = _tr(lang, "En obesidad severa (IMC ≥35–40 kg/m² o >120 kg), las dosis fijas pueden subdosificar y las dosis terapéuticas por peso real requieren validar topes/anti-Xa.", "In severe obesity (BMI ≥35–40 kg/m² or >120 kg), fixed prophylactic doses may underdose while full TBW therapeutic dosing merits anti-Xa review.", "Na obesidade grave, doses fixas podem subdosar e doses terapêuticas por peso real exigem validação/anti-Xa.")
                ob_act = _tr(lang, "Verificar pauta ajustada al peso y valorar control anti-Xa con hematología/farmacia hospitalaria.", "Verify weight-based dosing and consider anti-Xa monitoring with hospital pharmacy.", "Verificar dose ajustada ao peso e considerar controle anti-Xa.")
                ob_mon, ob_labs = ["Peso real / IMC y anti-Xa si dosis terapéutica"], ["egfr_creatinine", "platelets"]
            elif inn in DOACS:
                ob_det = _tr(lang, "Guías ISTH recomiendan cautela en IMC >40 kg/m² o >120 kg (apixabán/rivaroxabán disponen de mayor respaldo frente a dabigatrán/edoxabán).", "ISTH guidance recommends caution at BMI >40 kg/m² or >120 kg (apixaban/rivaroxaban generally preferred over dabigatran/edoxaban).", "Diretrizes ISTH recomendam cautela em IMC >40 ou >120 kg (preferência relativa por apixabana/rivaroxabana).")
                ob_act = _tr(lang, "Corroborar selección de anticoagulante compatible con IMC extremo según guías ISTH.", "Verify ISTH-aligned anticoagulant selection for severe obesity.", "Confirmar seleção de anticoagulante compatível com obesidade extrema (ISTH).")
                ob_mon, ob_labs = ["Peso/IMC y vigilancia clínica tromboembólica/hemorrágica"], ["egfr_creatinine"]
            elif inn in ("gentamicin", "amikacin", "tobramycin", "streptomycin", "acyclovir", "daptomycin", "ciprofloxacin", "levofloxacin", "voriconazole"):
                ob_det = _tr(lang, f"{nm} es un antimicrobiano hidrofílico o de distribución restringida: dosificar por peso real total en obesidad severa eleva el riesgo de toxicidad.", f"{nm} has restricted tissue distribution: dosing by total body weight in severe obesity increases toxicity risk.", f"{nm} apresenta risco elevado de toxicidade se dosado pelo peso corporal total na obesidade grave.")
                ob_act = _tr(lang, "Verificar cálculo por peso ideal/ajustado (IBW/AdjBW) y TDM cuando aplique con farmacia hospitalaria.", "Verify IBW/AdjBW dosing scalar and TDM where applicable with hospital pharmacy.", "Verificar cálculo por peso ideal/ajustado (IBW/AdjBW) e TDM quando aplicável.")
                ob_mon, ob_labs = ["Escalar de peso (IBW/AdjBW) y función renal"], ["egfr_creatinine"]
            elif inn in ("vancomycin", "cefazolin", "piperacillin/tazobactam", "meropenem", "cefepime", "ceftazidime", "ertapenem", "ceftriaxone", "linezolid", "fluconazole", "amphotericin b", "caspofungin", "micafungin"):
                ob_det = _tr(lang, f"En obesidad severa aumenta el volumen de distribución y aclaramiento de {nm}, exponiendo a subdosificación con pautas estándar.", f"Severe obesity increases Vd and clearance of {nm}, risking subtherapeutic exposure on standard adult doses.", f"Na obesidade grave aumentam o Vd e a depuração de {nm}, com risco de subdosagem.")
                ob_act = _tr(lang, "Verificar dosis de carga y rango superior autorizado (y AUC/MIC si vancomicina) con farmacia hospitalaria.", "Verify loading/upper-range labeled dosing (and AUC/MIC TDM if vancomycin) with hospital pharmacy.", "Verificar dose de ataque e limite superior em bula com farmácia hospitalar.")
                ob_mon = ["Escalar de peso y TDM AUC/MIC"] if inn == "vancomycin" else ["Peso/IMC y respuesta clínica antimicrobiana"]
                ob_labs = ["egfr_creatinine"]
            else:
                ob_det = _tr(lang, f"La obesidad severa modifica el volumen de distribución y vida media de {nm}; verificar el escalar de peso apropiado (IBW/AdjBW vs TBW).", f"Severe obesity alters the volume of distribution and half-life of {nm}; verify the appropriate weight scalar (IBW/AdjBW vs TBW).", f"A obesidade grave altera o volume de distribuição e meia-vida de {nm}; verificar o escalar de peso adequado.")
                ob_act = _tr(lang, "Confirmar escalar de peso en ficha técnica o protocolo hospitalario y vigilar respuesta/toxicidad.", "Confirm weight scalar per official labeling/protocol and monitor clinical response.", "Confirmar escalar de peso conforme bula/protocolo e monitorar resposta clínica.")
                ob_mon = ["Digoxinemia valle"] if inn == "digoxin" else (["TSH y T4 libre"] if inn == "levothyroxine" else ["Peso corporal / escalar de dosificación"])
                ob_labs = ["digoxin_level"] if inn == "digoxin" else (["tsh_ft4"] if inn == "levothyroxine" else ["egfr_creatinine"])
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:obesity:{inn}",
                    axis="metabolic_electrolyte",
                    severity="major" if inn in ("enoxaparin", "dabigatran", "edoxaban", "vancomycin", "gentamicin", "amikacin", "acyclovir", "cefazolin", "daptomycin") else "moderate",
                    trigger_flags=["obesity_severe"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="obesity_weight_scalar",
                    title_es=_tr(lang, f"{nm}: precaución de escalar de peso (TBW vs IBW/AdjBW) en obesidad severa", f"{nm}: weight-scalar dosing caution (TBW vs IBW/AdjBW) in severe obesity", f"{nm}: cautela de peso (peso real vs ideal/ajustado) na obesidade grave"),
                    clinical_detail_es=ob_det,
                    patient_summary_es=_tr(lang, f"La dosis hospitalaria de {nm} requiere verificar el cálculo ajustado al peso.", f"Inpatient dosing of {nm} requires weight-adjusted verification.", f"A dose hospitalar de {nm} requer verificação ajustada ao peso."),
                    action_cue_es=ob_act,
                    monitoring_cues_es=ob_mon,
                    linked_lab_exam_ids=ob_labs,
                    source_citation="FDA SPL §2 · ISTH Obesity DOAC · EMA EPAR",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

    return flags


def _eval_nutritional_route_axis(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    lang: SupportedLang,
    findings: dict[str, HospitalSafetyFinding],
) -> tuple[list[str], list[str], list[str]]:
    flags = list(profile.nutritional_flags)
    inns = {d.inn_en for d in active_drugs}
    do_not_crush_list: list[str] = []
    npo_bridge_list: list[str] = []

    if not flags:
        return flags, do_not_crush_list, npo_bridge_list

    # Refeeding Syndrome proactive thiamine check!
    if "refeeding_risk" in flags and "thiamine" not in inns:
        _add_finding(
            findings,
            HospitalSafetyFinding(
                finding_id="hosp:nutrition:refeeding:thiamine_missing",
                axis="nutritional_route",
                severity="critical",
                trigger_flags=["refeeding_risk"],
                mechanism_code="refeeding_thiamine_prophylaxis",
                title_es=_tr(
                    lang,
                    "Síndrome de realimentación: Tiamina (Vitamina B1) no figura en el esquema activo",
                    "Refeeding syndrome risk: Thiamine (Vitamin B1) is not listed in active regimen",
                    "Risco de síndrome de realimentação: Tiamina (Vitamina B1) ausente no esquema ativo",
                ),
                clinical_detail_es=_tr(
                    lang,
                    "Consenso ASPEN/ESPEN de síndrome de realimentación: la reposición de tiamina IV/IM ANTES de iniciar dextrosa o aporte calórico es clave para prevenir encefalopatía de Wernicke, junto con control seriado de fósforo, potasio y magnesio.",
                    "ASPEN/ESPEN refeeding consensus highlights IV/IM thiamine prior to dextrose or caloric initiation to prevent Wernicke encephalopathy, alongside serial phosphate, potassium, and magnesium monitoring.",
                    "Consenso ASPEN/ESPEN destaca reposição de tiamina IV/IM antes de dextrose ou calorias para prevenir encefalopatia de Wernicke, junto ao controle de fósforo, K+ e Mg2+.",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Al reiniciar nutrición tras desnutrición o ayuno prolongado suele indicarse vitamina B1 antes de los nutrientes.",
                    "When restarting nutrition after prolonged fasting/malnutrition, vitamin B1 is typically checked before feeding.",
                    "Ao reiniciar nutrição após jejum prolongado, costuma-se avaliar vitamina B1 antes das calorias.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Verificar indicación de tiamina IV/IM previa a nutrición/dextrosa y panel diario de PO4, K+ y Mg2+ durante los primeros 3–5 días.",
                    "Confirm IV/IM thiamine prior to nutrition/dextrose and daily PO4, K+, and Mg2+ monitoring for days 1–5.",
                    "Confirmar tiamina IV/IM antes de nutrição/dextrose e controle diário de PO4, K+ e Mg2+ nos primeiros 3–5 dias.",
                ),
                monitoring_cues_es=["Fósforo (PO4), Potasio (K+) y Magnesio (Mg2+) diarios"],
                linked_lab_exam_ids=["potassium", "micronutrients_b12_mg_ferritin"],
                source_citation="ASPEN 2020 Refeeding Consensus · ESPEN",
                official_reference_url=ASPEN_URL,
            ),
        )

    for d in active_drugs:
        inn = d.inn_en
        if inn in TOPICAL_OR_OPHTHALMIC_LOCAL_EXCLUSIONS:
            continue
        nm = _drug_name(d, lang)

        # 1. Hypoalbuminemia / Malnutrition
        if "hypoalbuminemia_malnutrition" in flags:
            if inn in HYPOALBUMINEMIA_FREE_FRACTION_INNS:
                is_free_tdm = inn in ("phenytoin", "fosphenytoin", "valproic acid")
                if is_free_tdm:
                    alb_det = _tr(
                        lang,
                        "En hipoalbuminemia, los niveles séricos TOTALES de fenitoína/valproato pueden parecer normales o bajos mientras la fracción libre neurotóxica está elevada; solicitar niveles libres o corregir con cautela (FDA SPL · ESPEN).",
                        "In hypoalbuminemia, TOTAL serum phenytoin/valproate concentrations can appear falsely normal/low while active unbound drug is toxic; reference free drug levels (FDA SPL · ESPEN).",
                        "Na hipoalbuminemia, níveis TOTAIS de fenitoína/valproato podem parecer normais enquanto a fração livre está tóxica; referenciar níveis livres.",
                    )
                    alb_act = _tr(
                        lang,
                        "Solicitar concentración libre (TDM) o aplicar corrección por albúmina con cautela y vigilar signos de neurotoxicidad.",
                        "Obtain free drug concentration (TDM) or apply albumin correction cautiously and monitor for neurotoxicity.",
                        "Solicitar concentração livre (TDM) ou corrigir pela albumina com cautela e vigiar neurotoxicidade.",
                    )
                    alb_mon = ["Concentración libre (TDM) y albúmina sérica", "Signos de neurotoxicidad (ataxia/nistagmo/sedación)"]
                    alb_labs = ["liver_panel"] if inn == "valproic acid" else []
                elif inn in VKAS:
                    alb_det = _tr(
                        lang,
                        "Unión >97–99 % a albúmina: en hipoalbuminemia o desnutrición aumenta la fracción libre activa y la sensibilidad anticoagulante (riesgo de elevación brusca de INR y hemorragia).",
                        ">97–99% albumin binding: hypoalbuminemia or malnutrition raises active unbound drug and anticoagulant sensitivity, increasing steep INR spikes and bleeding risk.",
                        "Ligação >97–99% à albumina: hipoalbuminemia ou desnutrição elevam a fração livre e a sensibilidade anticoagulante (risco de elevação do INR e sangramento).",
                    )
                    alb_act = _tr(
                        lang,
                        "Intensificar controles de INR, revisar ingesta de vitamina K y valorar titulación conservadora.",
                        "Increase INR monitoring frequency, review vitamin K intake, and use conservative titration.",
                        "Intensificar controles de INR, revisar aporte de vitamina K e titular conservadoramente.",
                    )
                    alb_mon, alb_labs = ["INR más frecuente", "Albúmina sérica y signos de sangrado"], ["inr"]
                elif inn == "mycophenolate":
                    alb_det = _tr(
                        lang,
                        "El ácido micofenólico (MPA) se une ~97 % a la albúmina: en hipoalbuminemia (<3,0 g/dL) o ERC aumenta la fracción libre farmacológicamente activa, elevando el riesgo de leucopenia/neutropenia e intolerancia gastrointestinal (FDA CellCept §12.3).",
                        "Mycophenolic acid (MPA) is ~97% albumin-bound: hypoalbuminemia (<3.0 g/dL) or CKD increases active unbound fraction, elevating neutropenia/leukopenia and GI toxicity risk (FDA CellCept §12.3).",
                        "O ácido micofenólico liga-se ~97% à albumina: hipoalbuminemia (<3,0 g/dL) ou DRC aumentam a fração livre ativa, elevando risco de neutropenia e intolerância GI.",
                    )
                    alb_act = _tr(
                        lang,
                        "Vigilar hemograma completo (neutrófilos/leucocitos), tolerancia digestiva y albúmina junto al equipo de trasplante o autoinmunidad; evitar cambios bruscos sin conciliación especializada.",
                        "Monitor CBC/ANC, GI tolerance, and serum albumin with the transplant/autoimmune team; avoid abrupt changes without specialist review.",
                        "Monitorar hemograma completo (RAN), tolerância GI e albumina com a equipe especialista; evitar alterações abruptas.",
                    )
                    alb_mon, alb_labs = ["Hemograma completo (CBC/RAN)", "Albúmina sérica y tolerancia GI"], ["cbc_anc", "liver_panel"]
                elif inn in ("tacrolimus", "cyclosporine"):
                    alb_det = _tr(
                        lang,
                        "Alta unión a proteínas plasmáticas y eritrocitos: la hipoalbuminemia o anemia elevan la fracción libre activa incluso con niveles valle totales aparentemente en rango, aumentando nefro y neurotoxicidad.",
                        "Highly bound to plasma proteins and erythrocytes: hypoalbuminemia or anemia elevates unbound active drug despite seemingly therapeutic whole-blood troughs, raising nephro/neurotoxicity risk.",
                        "Alta ligação a proteínas e eritrócitos: hipoalbuminemia ou anemia elevam a fração livre mesmo com níveis totais aparentes em faixa, aumentando nefro/neurotoxicidade.",
                    )
                    alb_act = _tr(
                        lang,
                        "Interpretar niveles valle (TDM) considerando albúmina y hematocrito, y vigilar creatinina, temblor y presión arterial.",
                        "Interpret trough TDM alongside albumin/hematocrit and monitor renal function, tremor, and blood pressure.",
                        "Interpretar níveis de vale (TDM) junto à albumina/hematócrito e vigiar função renal e neurotoxicidade.",
                    )
                    alb_mon = ["Niveles valle (TDM) con albúmina/hematocrito", "Creatinina y signos neurotóxicos"]
                    alb_labs = ["tacrolimus_trough", "egfr_creatinine"] if inn == "tacrolimus" else ["egfr_creatinine"]
                elif inn in ("midazolam", "diazepam", "lorazepam", "dexmedetomidine", "propofol"):
                    alb_det = _tr(
                        lang,
                        "Unión >90–98 % a albúmina: en hipoalbuminemia aumenta la fracción libre cerebral/cardiovascular, potenciando sedación profunda, depresión respiratoria o hipotensión.",
                        ">90–98% albumin binding: hypoalbuminemia raises unbound CNS/cardiovascular exposure, amplifying deep sedation, respiratory depression, or hypotension.",
                        "Ligação >90–98% à albumina: a hipoalbuminemia eleva a fração livre, potencializando sedação profunda, depressão respiratória ou hipotensão.",
                    )
                    alb_act = _tr(
                        lang,
                        "Iniciar con dosis conservadoras y titular gradualmente según escala de sedación (RASS) y hemodinamia.",
                        "Use conservative starting doses and titrate cautiously to sedation score (RASS) and hemodynamics.",
                        "Iniciar com doses conservadoras e titular conforme escala de sedação (RASS) e hemodinâmica.",
                    )
                    alb_mon, alb_labs = ["Escala de sedación (RASS) y hemodinamia", "Albúmina sérica"], []
                elif inn == "amiodarone":
                    alb_det = _tr(
                        lang,
                        "Unión >96 % a proteínas plasmáticas: la hipoalbuminemia puede alterar la fracción libre; vigilar bradicardia, QTc y toxicidad hepática.",
                        ">96% plasma protein binding: hypoalbuminemia may alter free fraction; monitor bradycardia, QTc, and liver enzymes.",
                        "Ligação >96% a proteínas plasmáticas: a hipoalbuminemia pode alterar a fração livre; vigiar bradicardia, QTc e perfil hepático.",
                    )
                    alb_act = _tr(lang, "Monitorizar ECG/QTc, frecuencia cardíaca y perfil hepático.", "Monitor ECG/QTc, heart rate, and liver panel.", "Monitorar ECG/QTc, frequência cardíaca e perfil hepático.")
                    alb_mon, alb_labs = ["ECG/QTc y frecuencia cardíaca", "Perfil hepático y albúmina"], ["qtc_ecg", "liver_panel"]
                else:
                    alb_det = _tr(
                        lang,
                        "Unión >97–99 % a albúmina: la hipoalbuminemia modifica la distribución y fracción libre; vigilar respuesta clínica y transaminasas.",
                        ">97–99% albumin binding: hypoalbuminemia alters distribution and free fraction; monitor clinical response and liver enzymes.",
                        "Ligação >97–99% à albumina: a hipoalbuminemia altera a distribuição e fração livre; vigiar resposta clínica e transaminases.",
                    )
                    alb_act = _tr(lang, "Monitorizar respuesta clínica y perfil hepático.", "Monitor clinical response and liver panel.", "Monitorar resposta clínica e perfil hepático.")
                    alb_mon, alb_labs = ["Respuesta clínica", "Perfil hepático y albúmina"], ["liver_panel"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:albumin_free:{inn}",
                        axis="nutritional_route",
                        severity="critical" if (is_free_tdm or inn in VKAS or inn == "propofol") else "major",
                        trigger_flags=["hypoalbuminemia_malnutrition"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="albumin_free_fraction_toxicity",
                        title_es=_tr(
                            lang,
                            f"{nm}: unión a albúmina >90 % — aumento de fracción libre activa en hipoalbuminemia",
                            f"{nm}: >90% albumin binding — elevated active free fraction in hypoalbuminemia",
                            f"{nm}: ligação à albumina >90% — aumento da fração livre ativa na hipoalbuminemia",
                        ),
                        clinical_detail_es=alb_det,
                        patient_summary_es=_tr(
                            lang,
                            f"Con albúmina baja o desnutrición, {nm} circula en mayor proporción activa y exige vigilancia estrecha.",
                            f"With low albumin or malnutrition, more active {nm} circulates freely, requiring closer monitoring.",
                            f"Com albumina baixa ou desnutrição, há maior fração ativa de {nm}, exigindo vigilância estreita.",
                        ),
                        action_cue_es=alb_act,
                        monitoring_cues_es=alb_mon,
                        linked_lab_exam_ids=alb_labs,
                        source_citation="FDA SPL §12.3 · AEMPS CIMA · ASPEN/ESPEN",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in HYPOALBUMINEMIA_CLEARANCE_OR_DIURETIC_LOSS_INNS:
                is_loop = inn in ("furosemide", "bumetanide", "torasemide")
                is_dapto = inn == "daptomycin"
                if is_loop:
                    al_det = _tr(lang, "Los diuréticos de asa dependen de la unión a albúmina para ser secretados en el túbulo proximal vía OAT1/OAT3; en hipoalbuminemia severa disminuye su llegada al asa de Henle.", "Loop diuretics rely on albumin binding for proximal tubular OAT1/OAT3 secretion; severe hypoalbuminemia impairs delivery to the loop of Henle.", "Diuréticos de alça dependem da albumina para secreção tubular proximal; hipoalbuminemia grave reduz resposta diurética.")
                    al_labs = ["egfr_creatinine", "potassium"]
                elif is_dapto:
                    al_det = _tr(lang, f"{nm} presenta unión ~90–93 % a albúmina: en hipoalbuminemia aumenta el Vd y la depuración de fracción libre, reduciendo la exposición AUC/MIC en infección crítica.", f"{nm} is ~90–93% albumin-bound: hypoalbuminemia increases Vd and unbound clearance, lowering AUC/MIC exposure in critical sepsis.", f"{nm} tem ligação ~90–93% à albumina: hipoalbuminemia eleva Vd e depuração, reduzindo exposição AUC/MIC.")
                    al_labs = ["egfr_creatinine", "cpk"]
                else:
                    al_det = _tr(lang, f"{nm} presenta alta unión a albúmina: en hipoalbuminemia aumenta la fracción libre, el volumen de distribución y la depuración renal/CRRT, acortando %fT>MIC.", f"{nm} is highly albumin-bound: hypoalbuminemia raises unbound fraction, Vd, and renal/CRRT clearance, shortening %fT>MIC.", f"{nm} tem alta ligação à albumina: na hipoalbuminemia aumenta a depuração da fração livre, reduzindo %fT>MIC.")
                    al_labs = ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:albumin_loss:{inn}",
                        axis="nutritional_route",
                        severity="major",
                        trigger_flags=["hypoalbuminemia_malnutrition"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="albumin_diuretic_resistance" if is_loop else "albumin_antimicrobial_clearance",
                        title_es=_tr(
                            lang,
                            f"{nm}: posible resistencia diurética por hipoalbuminemia"
                            if is_loop
                            else f"{nm}: mayor fracción libre y depuración acelerada (riesgo de subexposición en UCI)",
                            f"{nm}: possible diuretic resistance in severe hypoalbuminemia"
                            if is_loop
                            else f"{nm}: increased unbound clearance (risk of ICU subtherapeutic exposure)",
                            f"{nm}: possível resistência diurética na hipoalbuminemia grave"
                            if is_loop
                            else f"{nm}: aumento de depuração da fração livre (risco de subexposição)",
                        ),
                        clinical_detail_es=al_det,
                        patient_summary_es=_tr(
                            lang,
                            f"La albúmina baja puede reducir la eficacia esperada de {nm}.",
                            f"Low albumin may reduce the expected effectiveness of {nm}.",
                            f"A albumina baixa pode reduzir a eficácia esperada de {nm}.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Evaluar respuesta diurética/balance hídrico (o pauta IV/coadyuvante según criterio clínico)."
                            if is_loop
                            else "Considerar fraccionamiento/rango superior autorizado o alternativa de menor unión proteica en infección crítica.",
                            "Monitor diuretic response and fluid balance with the clinical team."
                            if is_loop
                            else "Consider divided/upper-range labeled dosing or lower-protein-bound alternatives in critical sepsis.",
                            "Monitorar resposta diurética e balanço hídrico com a equipe clínica."
                            if is_loop
                            else "Considerar fracionamento ou alternativa de menor ligação proteica em infecção crítica.",
                        ),
                        monitoring_cues_es=["Balance hídrico / respuesta clínica", "Albúmina sérica"],
                        linked_lab_exam_ids=al_labs,
                        source_citation="FDA SPL §12.3 · Surviving Sepsis · ESPEN",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in MALNUTRITION_LOW_LEAN_MASS_INNS:
                if inn == "acetaminophen":
                    mal_det = _tr(lang, "En desnutrición o bajo peso disminuyen las reservas hepáticas de glutatión, elevando el riesgo de hepatotoxicidad por metabolito NAPQI a dosis estándar.", "Malnutrition and low body weight deplete hepatic glutathione stores, increasing NAPQI hepatotoxicity risk at standard adult doses.", "Desnutrição e baixo peso reduzem as reservas hepáticas de glutationa, aumentando risco de hepatotoxicidade por NAPQI.")
                    mal_act = _tr(lang, "Verificar techo diario reducido en desnutrición/bajo peso (≤2.000 mg/día según ficha técnica y ESPEN) y evitar duplicidad en combinaciones.", "Verify reduced daily ceiling in malnutrition/low body weight (≤2,000 mg/day per labeling/ESPEN) and avoid hidden combo duplication.", "Verificar limite diário reduzido na desnutrição (≤2.000 mg/dia conforme bula/ESPEN) e evitar duplicidades.")
                    mal_mon, mal_labs = ["Dosis acumulada ≤2 g/día", "Perfil hepático (AST/ALT)"], ["liver_panel"]
                elif inn == "methotrexate":
                    mal_det = _tr(lang, "La desnutrición, hipoalbuminemia y deficiencia de folato elevan la fracción libre y potencian mielosupresión severa y mucositis por metotrexato.", "Malnutrition, hypoalbuminemia, and folate deficiency elevate free fraction and amplify severe methotrexate myelosuppression and mucositis.", "Desnutrição, hipoalbuminemia e déficit de folato elevam a fração livre e potencializam mielossupressão grave e mucosite.")
                    mal_act = _tr(lang, "Confirmar suplementación de ácido fólico/folínico, pauta estrictamente semanal (si uso no oncológico) y control de hemograma/función renal.", "Verify folic/folinic acid supplementation, strict weekly dosing where applicable, and CBC/renal/hepatic monitoring.", "Confirmar suplementação de ácido fólico, posologia semanal estrita quando aplicável e controle de hemograma.")
                    mal_mon, mal_labs = ["Hemograma (CBC/RAN) y plaquetas", "Perfil hepático y creatinina"], ["cbc_anc", "liver_panel"]
                elif inn == "digoxin":
                    mal_det = _tr(lang, "En sarcopenia/baja masa magra disminuye el volumen muscular de distribución de digoxina y la creatinina baja puede sobrestimar la TFG real, aumentando el riesgo de intoxicación digitálica.", "Sarcopenia/low lean mass shrinks skeletal-muscle volume of distribution for digoxin while low serum creatinine overestimates true GFR, raising toxicity risk.", "Na sarcopenia reduz-se o volume muscular de distribuição da digoxina e a creatinina baixa superestima a TFG real, elevando risco de toxicidade.")
                    mal_act = _tr(lang, "Valorar dosis de mantenimiento conservadora, controlar digoxinemia valle, potasio y ECG.", "Consider conservative maintenance dosing and monitor trough digoxin level, potassium, and ECG.", "Avaliar dose de manutenção conservadora e monitorar digoxinemia de vale, K+ e ECG.")
                    mal_mon, mal_labs = ["Digoxinemia valle", "Creatinina, K+ y ECG"], ["digoxin_level", "egfr_creatinine", "potassium"]
                elif inn == "fentanyl":
                    mal_det = _tr(lang, "En caquexia, desnutrición y baja grasa subcutánea se altera la farmacocinética de fentanilo (especialmente parches transdérmicos), elevando el riesgo de sedación profunda y depresión respiratoria.", "Cachexia and depleted subcutaneous/lean tissue alter fentanyl pharmacokinetics (notably transdermal patches), increasing deep sedation and respiratory depression risk.", "Caquexia e baixo tecido subcutâneo/magro alteram a farmacocinética do fentanil (especialmente adesivos transdérmicos), elevando risco de depressão respiratória.")
                    mal_act = _tr(lang, "Evaluar titulación conservadora, vigilancia respiratoria estrecha y verificar integridad/adherencia en caso de parche transdérmico.", "Use conservative titration, close respiratory monitoring, and review patch absorption/adherence if transdermal.", "Utilizar titulação conservadora e vigilância respiratória estreita.")
                    mal_mon, mal_labs = ["Nivel de sedación y frecuencia respiratoria", "Peso corporal / caquexia"], []
                else:
                    # Systemic NSAIDs (diclofenac, ibuprofen, naproxen, ketorolac, indomethacin, meloxicam, celecoxib, piroxicam)
                    mal_det = _tr(lang, "Los AINEs tienen >99 % de unión a albúmina (mayor fracción libre activa en hipoalbuminemia); además, la sarcopenia enmascara una TFG real reducida y eleva el riesgo de sangrado digestivo y lesión renal aguda.", "Systemic NSAIDs are >99% albumin-bound (higher active free fraction in hypoalbuminemia), while sarcopenia masks reduced true GFR and heightens GI bleeding and AKI risk.", "AINEs sistêmicos têm >99% de ligação à albumina (maior fração livre na hipoalbuminemia) e a sarcopenia mascara queda real da TFG, elevando risco de sangramento GI e LRA.")
                    mal_act = _tr(lang, "Valorar dosis mínima eficaz durante el menor tiempo posible o alternativa analgésica no-AINE; vigilar creatinina y signos de sangrado digestivo.", "Consider lowest effective dose for shortest duration or a non-NSAID analgesic alternative; monitor kidney function and GI bleeding signs.", "Avaliar menor dose eficaz pelo menor tempo ou alternativa não-AINE; monitorar creatinina e sinais de sangramento GI.")
                    mal_mon, mal_labs = ["Creatinina sérica / función renal", "Signos de sangrado GI y peso corporal"], ["egfr_creatinine"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:malnutrition_lean:{inn}",
                        axis="nutritional_route",
                        severity="major" if inn in ("digoxin", "methotrexate", "acetaminophen") else "moderate",
                        trigger_flags=["hypoalbuminemia_malnutrition"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="malnutrition_sarcopenia_glutathione",
                        title_es=_tr(
                            lang,
                            f"{nm}: sensibilidad aumentada en desnutrición / baja masa magra",
                            f"{nm}: heightened sensitivity in malnutrition / low lean body mass",
                            f"{nm}: sensibilidade aumentada na desnutrição / baixa massa magra",
                        ),
                        clinical_detail_es=mal_det,
                        patient_summary_es=_tr(
                            lang,
                            f"El bajo peso o desnutrición requiere vigilar la dosis máxima de {nm}.",
                            f"Low weight or malnutrition calls for careful dose review of {nm}.",
                            f"Baixo peso ou desnutrição exige atenção à dose máxima de {nm}.",
                        ),
                        action_cue_es=mal_act,
                        monitoring_cues_es=mal_mon,
                        linked_lab_exam_ids=mal_labs,
                        source_citation="FDA SPL §2/§5 · AEMPS CIMA · ESPEN",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

        # 2. Enteral Tube Feeding (SNG / PEG)
        if "enteral_tube_sng_peg" in flags:
            if inn in ENTERAL_DO_NOT_CRUSH_INNS:
                do_not_crush_list.append(nm)
                is_t1_dnc = inn in TIER1_CRITICAL_DNC_INNS
                if inn == "dabigatran":
                    dnc_det = _tr(lang, "Abrir o triturar cápsulas de dabigatrán destruye su matriz de ácido tartárico y dispara +75 % la biodisponibilidad, con riesgo crítico de hemorragia mayor (FDA SPL §2).", "Opening or crushing dabigatran capsules increases bioavailability by +75%, risking major hemorrhage (FDA SPL §2).", "Abrir cápsulas de dabigatrana aumenta a biodisponibilidade em +75%, com risco crítico de hemorragia maior.")
                elif inn in (CLASSIC_PPIS | {"duloxetine", "mesalazine", "sulfasalazine", "bisacodyl", "pancreatin", "aspirin", "dimethyl fumarate", "posaconazole"}):
                    dnc_det = _tr(lang, "Formulación con cubierta entérica o gránulos gastrorresistentes: triturar destruye la protección frente al ácido gástrico, inactiva el principio activo y puede obstruir la sonda.", "Enteric-coated or gastro-resistant pellet dosage form: crushing destroys acid protection, degrades active drug, and risks feeding-tube clogging.", "Formulação com revestimento entérico: triturar destrói a proteção gástrica, inativa o fármaco e pode obstruir a sonda.")
                elif inn in ("mycophenolate", "methotrexate", "capecitabine", "temozolomide", "hydroxyurea", "chlorambucil", "lomustine", "cyclophosphamide", "mercaptopurine", "thioguanine", "leflunomide", "teriflunomide", "isotretinoin", "acitretin", "thalidomide", "lenalidomide", "pomalidomide", "finasteride", "dutasteride", "valganciclovir", "cyclosporine", "tacrolimus", "sirolimus", "everolimus"):
                    dnc_det = _tr(lang, "Fármaco citotóxico, teratógeno o inmunosupresor de alto riesgo: triturar genera aerosoles tóxicos para el personal/cuidador y dosificación inexacta (NIOSH/ISMP).", "Hazardous cytotoxic, teratogenic, or immunosuppressant drug: crushing generates occupational aerosol/contact hazard and inaccurate dosing (NIOSH/ISMP).", "Fármaco citotóxico, teratogênico ou imunossupressor: triturar gera risco ocupacional por aerossóis e dose imprecisa.")
                elif inn in ("asenapine", "nitroglycerin", "benzonatate", "alendronate", "risedronate", "ibandronate", "pinaverium", "potassium chloride", "potassium citrate"):
                    dnc_det = _tr(lang, "Formulación sublingual, cáustica esofágica o anestésica local: triturar causa lesión mucosa grave, anestesia orofaríngea o pérdida de absorción sublingual.", "Sublingual, mucosal-caustic, or local anesthetic dosage form: crushing causes severe mucosal injury, oropharyngeal numbness, or loss of sublingual absorption.", "Formulação sublingual, cáustica ou anestésica: triturar causa lesão mucosa grave ou perda de absorção sublingual.")
                else:
                    dnc_det = _tr(lang, "Formulación de liberación prolongada o modificada (LP/XR/SR): triturar provoca liberación masiva inmediata (dose-dumping) con riesgo de toxicidad o pérdida de efecto sostenido.", "Modified- or extended-release (ER/XR/SR) dosage form: crushing causes immediate dose-dumping toxicity or loss of sustained therapeutic effect.", "Formulação de liberação prolongada/modificada: triturar causa liberação imediata maciça (dose-dumping) ou perda de efeito sustentado.")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tube_dnc:{inn}",
                        axis="nutritional_route",
                        severity="critical" if is_t1_dnc else "major",
                        trigger_flags=["enteral_tube_sng_peg"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tube_do_not_crush",
                        route_tube_status="do_not_crush_seek_alt",
                        title_es=_tr(
                            lang,
                            f"{nm}: NO TRITURAR para sonda enteral (SNG/PEG)",
                            f"{nm}: DO NOT CRUSH for enteral feeding tube (NG/PEG)",
                            f"{nm}: NÃO TRITURAR para sonda enteral (SNG/PEG)",
                        ),
                        clinical_detail_es=dnc_det,
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} no debe triturarse para pasar por sonda; consultar presentación líquida o alternativa.",
                            f"{nm} should not be crushed for tube administration; ask pharmacy for liquid or alternative forms.",
                            f"{nm} não deve ser triturado para sonda; consultar formulação líquida ou alternativa.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Solicitar a farmacia hospitalaria formulación líquida/dispersable, liberación inmediata equivalente o vía alternativa (IV/transdérmica).",
                            "Check with hospital pharmacy for liquid/dispersible formulations, immediate-release equivalents, or IV/transdermal alternatives.",
                            "Solicitar à farmácia hospitalar formulação líquida/dispersível, liberação imediata equivalente ou via alternativa.",
                        ),
                        monitoring_cues_es=["Confirmar forma farmacéutica apta para SNG/PEG antes de administrar"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §2 · AEMPS CIMA §4.2 · ASPEN Enteral · ISMP",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            if inn in ENTERAL_EN_PAUSE_REQUIRED_INNS:
                is_biphos = inn in ("alendronate", "risedronate", "ibandronate")
                if is_biphos:
                    en_det = _tr(lang, "Los bifosfonatos orales presentan <1 % de biodisponibilidad y alto riesgo de ulceración mucosa grave si se administran por sonda enteral.", "Oral bisphosphonates have <1% bioavailability and high risk of severe mucosal ulceration via feeding tubes.", "Bisfosfonatos orais têm <1% de biodisponibilidade e alto risco de ulceração mucosa grave por sonda.")
                    en_pat = _tr(lang, f"{nm} no debe administrarse por sonda enteral; el equipo médico valora pausarlo temporalmente.", f"{nm} should not be given via feeding tube; clinicians review a temporary hold.", f"{nm} não deve ser administrado por sonda; a equipe avalia pausa temporária.")
                    en_act = _tr(lang, "Valorar pausa temporal del bifosfonato oral durante el uso de sonda enteral (o alternativa IV diferida).", "Consider temporarily holding oral bisphosphonate during feeding-tube use (or deferred IV alternative).", "Avaliar pausa temporária do bisfosfonato oral durante uso de sonda (ou alternativa IV posterior).")
                    en_mon, en_labs = ["Confirmar pausa durante uso de SNG/PEG"], []
                elif inn == "sucralfate":
                    en_det = _tr(lang, "Sucralfato forma complejos insolubles (bezoares de aluminio-proteína) con la nutrición enteral que obstruyen la sonda y el tracto GI.", "Sucralfate forms insoluble aluminum-protein bezoars with enteral formulas, obstructing feeding tubes and the GI tract.", "Sucralfato forma bezoares insolúveis de alumínio-proteína com a dieta enteral, obstruindo a sonda.")
                    en_pat = _tr(lang, "Sucralfato puede obstruir la sonda al mezclarse con la nutrición enteral.", "Sucralfate can clog the feeding tube when mixed with enteral formula.", "Sucralfato pode obstruir a sonda ao misturar-se com a dieta enteral.")
                    en_act = _tr(lang, "Evitar sucralfato por sonda enteral y valorar alternativa gastroprotectora compatible con farmacia.", "Avoid sucralfate via feeding tube and evaluate a tube-compatible gastroprotectant with pharmacy.", "Evitar sucralfato via sonda enteral e avaliar gastroprotetor alternativo compatível.")
                    en_mon, en_labs = ["Permeabilidad de sonda / alternativa gastroprotectora"], []
                elif inn in ("phenytoin", "carbamazepine"):
                    en_det = _tr(lang, f"{nm} se adsorbe a la pared de PVC de la sonda y a las proteínas de la fórmula enteral (pérdida de hasta 70–80 % de absorción), con riesgo de crisis convulsivas.", f"{nm} binds to PVC tubing and enteral formula proteins (up to 70–80% absorption loss), risking breakthrough seizures.", f"{nm} adere à sonda PVC e proteínas da dieta enteral (perda de até 70–80%), com risco de crises convulsivas.")
                    en_pat = _tr(lang, f"El alimento por sonda bloquea la absorción de {nm}; requiere pausar la nutrición y lavar la sonda con agua.", f"Tube feeding blocks absorption of {nm}; feedings are paused with water flushes around dosing.", f"A dieta por sonda bloqueia a absorção de {nm}; requer pausa da dieta e lavagem da sonda.")
                    en_act = _tr(lang, "Coordinar pausa de nutrición enteral 1–2 h pre y post toma + lavado 15–30 mL agua (diluir carbamazepina suspensión 1:1) y monitorizar niveles antiepilépticos.", "Hold enteral feeds 1–2 h pre/post dose + 15–30 mL water flush (dilute carbamazepine suspension 1:1) and monitor ASM serum levels.", "Pausar dieta enteral 1–2 h pré e pós + lavagem 15–30 mL água e monitorar níveis antiepilépticos.")
                    en_mon, en_labs = ["Pausa NE 1–2 h + lavado 15–30 mL", "Niveles séricos de antiepiléptico (TDM)"], []
                elif inn in VKAS:
                    en_det = _tr(lang, "La vitamina K y las proteínas de la fórmula enteral antagonizan los antagonistas de vitamina K, reduciendo el INR y aumentando riesgo trombótico.", "Enteral formula vitamin K and protein binding antagonize VKAs, lowering INR and raising thromboembolic risk.", "A vitamina K e proteínas da dieta enteral antagonizam AVKs, reduzindo o INR.")
                    en_pat = _tr(lang, f"La nutrición por sonda puede reducir el efecto anticoagulante de {nm}; requiere pausa y control de INR.", f"Tube feeding can reduce the blood-thinning effect of {nm}; requires feed hold and INR checks.", f"A dieta por sonda pode reduzir o efeito de {nm}; requer pausa e controle de INR.")
                    en_act = _tr(lang, "Coordinar pausa de nutrición enteral 1 h pre/post toma con lavado de agua y monitorizar INR seriado.", "Hold enteral feeds 1 h pre/post dose with water flush and monitor serial INR.", "Pausar dieta enteral 1 h pré/pós com lavagem e monitorar INR seriado.")
                    en_mon, en_labs = ["Pausa NE 1 h + lavado 15–30 mL", "INR seriado"], ["inr"]
                elif inn in ("levothyroxine", "liothyronine"):
                    en_det = _tr(lang, "La fibra, soya y cationes de la fórmula enteral bloquean la absorción de hormona tiroidea por sonda.", "Enteral fiber, soy, and divalent cations impair thyroid hormone absorption via feeding tube.", "Fibras, soja e cátions da dieta enteral bloqueiam a absorção do hormônio tireoidiano pela sonda.")
                    en_pat = _tr(lang, f"La nutrición por sonda impide absorber bien {nm}; requiere pausa constante y lavado.", f"Tube feeding blocks absorption of {nm}; requires consistent feed hold and water flush.", f"A dieta por sonda impede a absorção de {nm}; requer pausa constante e lavagem.")
                    en_act = _tr(lang, "Mantener pausa constante de nutrición enteral ≥1 h pre/post toma con lavado de agua y vigilar TSH/T4 libre.", "Maintain consistent enteral feed hold ≥1 h pre/post dose with water flush and monitor TSH/free T4.", "Manter pausa constante de dieta enteral ≥1 h pré/pós com lavagem e vigiar TSH/T4 livre.")
                    en_mon, en_labs = ["Pausa NE ≥1 h + lavado 15–30 mL", "TSH y T4 libre"], ["tsh_ft4"]
                elif inn in (SYSTEMIC_FLUOROQUINOLONES | {"doxycycline", "tetracycline", "minocycline", "lymecycline", "dolutegravir", "bictegravir", "raltegravir", "elvitegravir", "ferrous sulfate", "eltrombopag", "penicillamine", "trientine"}):
                    en_det = _tr(lang, f"Quelación directa de {nm} con cationes divalentes (Ca2+/Mg2+/Fe2+/Zn2+) de la fórmula enteral, reduciendo drásticamente su biodisponibilidad.", f"Direct chelation of {nm} with divalent cations (Ca2+/Mg2+/Fe2+/Zn2+) in enteral formula markedly reduces bioavailability.", f"Quelação direta de {nm} com cátions divalentes da fórmula enteral reduz drasticamente sua absorção.")
                    en_pat = _tr(lang, f"Los minerales de la nutrición por sonda bloquean la absorción de {nm}; requiere pausa y lavado.", f"Minerals in tube feeding block absorption of {nm}; requires feed hold and water flush.", f"Minerais da dieta por sonda bloqueiam a absorção de {nm}; requer pausa e lavagem.")
                    en_act = _tr(lang, "Pausar nutrición enteral 1–2 h antes y después de la toma con lavado de 15–30 mL de agua y vigilar respuesta clínica.", "Hold enteral nutrition 1–2 h pre/post dose with 15–30 mL water flush and monitor clinical efficacy.", "Pausar dieta enteral 1–2 h pré e pós com lavagem de 15–30 mL de água e vigiar resposta clínica.")
                    en_mon, en_labs = ["Pausa NE 1–2 h + lavado 15–30 mL", "Vigilancia de eficacia clínica"], []
                else:
                    en_det = _tr(lang, f"Las proteínas y componentes de la fórmula enteral reducen la absorción gastrointestinal de {nm} (o compiten por transporte en el caso de levodopa).", f"Enteral formula proteins and matrix reduce GI absorption of {nm} (or compete for LNAA transport with levodopa).", f"Proteínas e componentes da dieta enteral reduzem a absorção gastrointestinal de {nm}.")
                    en_pat = _tr(lang, f"El alimento por sonda puede reducir la absorción de {nm}; requiere pausar la nutrición y lavar la sonda.", f"Tube feeding can lower absorption of {nm}; requires pausing feeds and flushing the tube.", f"A dieta por sonda pode reduzir a absorção de {nm}; requer pausa e lavagem da sonda.")
                    en_act = _tr(lang, "Coordinar pausa de nutrición enteral 1–2 h pre/post toma con lavado de 15–30 mL de agua y vigilar respuesta clínica/niveles según fármaco.", "Coordinate enteral nutrition hold 1–2 h pre/post dose with 15–30 mL water flush and monitor clinical response/drug levels.", "Coordenar pausa da nutrição enteral 1–2 h pré/pós com lavagem de 15–30 mL de água e vigiar resposta clínica.")
                    en_mon = (
                        ["Pausa NE 1–2 h + lavado 15–30 mL", "Tacrolimemia valle (TDM)"] if inn == "tacrolimus"
                        else (["Pausa NE 1–2 h + lavado 15–30 mL", "Digoxinemia valle"] if inn == "digoxin"
                        else ["Pausa NE 1–2 h + lavado 15–30 mL", "Vigilancia clínica de respuesta"])
                    )
                    en_labs = ["tacrolimus_trough"] if inn == "tacrolimus" else (["digoxin_level"] if inn == "digoxin" else [])
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tube_en_pause:{inn}",
                        axis="nutritional_route",
                        severity="critical" if (is_biphos or inn in ("phenytoin", "warfarin", "acenocoumarol", "sucralfate")) else "major",
                        trigger_flags=["enteral_tube_sng_peg"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="enteral_feed_pause_required",
                        route_tube_status="avoid_enteral_needs_iv_bridge" if (is_biphos or inn == "sucralfate") else "hold_feed_or_separate",
                        title_es=_tr(
                            lang,
                            f"{nm}: EVITAR vía sonda (ulceración esofágica/gástrica y absorción <1 %)"
                            if is_biphos
                            else (f"{nm}: EVITAR vía sonda (riesgo de bezoar obstructivo)" if inn == "sucralfate"
                            else f"{nm}: requiere PAUSA de nutrición enteral (1–2 h antes y después) + lavado"),
                            f"{nm}: AVOID via feeding tube (ulceration & <1% absorption)"
                            if is_biphos
                            else (f"{nm}: AVOID via feeding tube (obstructive bezoar risk)" if inn == "sucralfate"
                            else f"{nm}: requires enteral feed HOLD (1–2 h before & after) + water flush"),
                            f"{nm}: EVITAR por sonda (ulceração e absorção <1%)"
                            if is_biphos
                            else (f"{nm}: EVITAR por sonda (risco de bezoar obstrutivo)" if inn == "sucralfate"
                            else f"{nm}: requer PAUSA da nutrição enteral (1–2 h antes e após) + lavagem"),
                        ),
                        clinical_detail_es=en_det,
                        patient_summary_es=en_pat,
                        action_cue_es=en_act,
                        monitoring_cues_es=en_mon,
                        linked_lab_exam_ids=en_labs,
                        source_citation="ASPEN Enteral Nutrition Practice · FDA SPL §7",
                        official_reference_url=ASPEN_URL,
                    ),
                )

        # 3. Parenteral Nutrition (TPN / NPT)
        if "parenteral_nutrition_tpn" in flags:
            if inn in TPN_CALCIUM_FATAL_PRECIP_INNS:
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tpn_ca_precip:{inn}",
                        axis="nutritional_route",
                        severity="critical",
                        trigger_flags=["parenteral_nutrition_tpn"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tpn_ceftriaxone_calcium_precipitation",
                        route_tube_status="y_site_or_tpn_incompatibility",
                        title_es=_tr(
                            lang,
                            f"{nm} + NPT con calcio: CONTRAINDICACIÓN en Y-site (precipitación mortal Ca-ceftriaxona)",
                            f"{nm} + Ca-containing TPN: Y-site CONTRAINDICATION (fatal Ca-ceftriaxone precipitates)",
                            f"{nm} + NPT com cálcio: CONTRAINDICAÇÃO em Y (precipitação fatal Ca-ceftriaxona)",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Advertencia mayor FDA/EMA: jamás infundir ceftriaxona simultáneamente con soluciones IV que contengan calcio (NPT, Ringer Lactato) por el mismo acceso o en Y por formación de precipitados pulmonares/renales mortales (contraindicado en neonatos incluso secuencialmente).",
                            "FDA/EMA major warning: never co-infuse ceftriaxone simultaneously via Y-site with calcium-containing IV solutions (TPN, Ringer's) due to fatal pulmonary/renal precipitates (contraindicated in neonates even sequentially).",
                            "Alerta maior FDA/EMA: nunca infundir ceftriaxona simultaneamente em Y com soluções contendo cálcio (NPT, Ringer) por risco de precipitados fatais.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} nunca debe mezclarse por la misma vía que la nutrición intravenosa.",
                            f"{nm} must never be mixed through the same IV line as parenteral nutrition.",
                            f"{nm} nunca deve ser misturado na mesma via da nutrição parenteral.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Utilizar lumen exclusivo separado o lavado exhaustivo secuencial en adultos (evitar en neonatos con soluciones cálcicas).",
                            "Use a dedicated separate lumen or thorough sequential line flushing in adults (avoid in neonates receiving calcium solutions).",
                            "Utilizar lúmen exclusivo separado ou lavagem sequencial rigorosa em adultos (evitar em neonatos).",
                        ),
                        monitoring_cues_es=["Confirmar lumen exclusivo para NPT"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL Boxed/§4 · EMA EPAR · ASPEN TPN",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            if inn in TPN_LIPID_HYPERTRIGLYCERIDEMIA_INNS:
                is_prop = inn in ("propofol", "fat emulsions")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tpn_lipid:{inn}",
                        axis="nutritional_route",
                        severity="major" if is_prop else "moderate",
                        trigger_flags=["parenteral_nutrition_tpn"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tpn_lipid_overload_htg",
                        title_es=_tr(
                            lang,
                            f"{nm} + NPT: carga lipídica oculta (1,1 kcal/mL) y riesgo de hipertrigliceridemia"
                            if inn == "propofol"
                            else f"{nm} + NPT: riesgo de hipertrigliceridemia / sobrecarga lipídica",
                            f"{nm} + TPN: hidden lipid calorie load (1.1 kcal/mL) & hypertriglyceridemia risk"
                            if inn == "propofol"
                            else f"{nm} + TPN: hypertriglyceridemia / lipid clearance risk",
                            f"{nm} + NPT: carga lipídica (1,1 kcal/mL) e risco de hipertrigliceridemia"
                            if inn == "propofol"
                            else f"{nm} + NPT: risco de hipertrigliceridemia / sobrecarga lipídica",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Propofol 1 % aporta 0,1 g/mL de lípidos (1,1 kcal/mL); sumado a lípidos de NPT sin ajuste favorece triglicéridos >400 mg/dL, pancreatitis e hígado graso/colestasis (IFALD)."
                            if inn == "propofol"
                            else f"{nm} se asocia a elevación de triglicéridos séricos; durante NPT aumenta el riesgo de hipertrigliceridemia (>400 mg/dL) y pancreatitis.",
                            "Propofol 1% delivers 0.1 g/mL lipid (1.1 kcal/mL); failing to deduct from TPN lipids risks triglycerides >400 mg/dL, pancreatitis, and IFALD."
                            if inn == "propofol"
                            else f"{nm} is associated with elevated serum triglycerides during TPN, increasing hypertriglyceridemia (>400 mg/dL) and pancreatitis risk.",
                            "Propofol 1% fornece 1,1 kcal/mL de lipídios; sem desconto na NPT aumenta risco de triglicerídeos >400 mg/dL e pancreatite."
                            if inn == "propofol"
                            else f"{nm} associa-se a elevação de triglicerídeos durante NPT, elevando risco de hipertrigliceridemia e pancreatite.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"El equipo de nutrición debe considerar {nm} al vigilar las grasas/triglicéridos de la nutrición intravenosa.",
                            f"The nutrition team accounts for {nm} when monitoring triglycerides during IV nutrition.",
                            f"A equipe de nutrição considera {nm} ao monitorar lipídios na nutrição parenteral.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Descontar calorías lipídicas exógenas (propofol/emulsión) en la fórmula de NPT y controlar triglicéridos cada 48–72 h."
                            if is_prop
                            else "Controlar triglicéridos séricos cada 48–72 h y valorar reducción del aporte lipídico de NPT si TG >400 mg/dL.",
                            "Deduct exogenous lipid calories (propofol/fat emulsion) from TPN formula and check triglycerides every 48–72 h."
                            if is_prop
                            else "Check serum triglycerides every 48–72 h and consider reducing TPN lipid load if TG >400 mg/dL.",
                            "Descontar calorias lipídicas exógenas na fórmula da NPT e controlar triglicerídeos a cada 48–72 h."
                            if is_prop
                            else "Controlar triglicerídeos séricos a cada 48–72 h e avaliar redução de lipídios da NPT se TG >400 mg/dL.",
                        ),
                        monitoring_cues_es=["Triglicéridos séricos c/48–72 h", "Perfil hepático (IFALD)"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="ASPEN / ESPEN Parenteral Nutrition · FDA SPL §5",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            if inn in TPN_YSITE_INCOMPATIBLE_INNS:
                is_emulsion_cracker = inn in ("heparin", "iron sucrose", "ferric carboxymaltose", "calcium gluconate", "potassium phosphate", "cyclosporine")
                ys_det = (
                    _tr(lang, f"{nm} puede desestabilizar o romper la emulsión lipídica 3-en-1 de la NPT (creaming/cracking) con riesgo de embolia grasa; reservar lumen exclusivo.", f"{nm} can destabilize or crack 3-in-1 TPN lipid emulsions risking fat embolism; maintain a dedicated TPN lumen.", f"{nm} pode desestabilizar ou quebrar a emulsão lipídica 3-em-1 da NPT; manter lúmen exclusivo.")
                    if is_emulsion_cracker
                    else _tr(lang, f"{nm} presenta alta incompatibilidad fisicoquímica/pH en Y con la NPT, con riesgo de precipitación o pérdida de estabilidad; reservar lumen exclusivo.", f"{nm} has high physicochemical/pH Y-site incompatibility with TPN, risking precipitation or instability; maintain a dedicated TPN lumen.", f"{nm} tem alta incompatibilidade físico-química em Y com NPT, com risco de precipitação; manter lúmen exclusivo.")
                )
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tpn_ysite:{inn}",
                        axis="nutritional_route",
                        severity="major",
                        trigger_flags=["parenteral_nutrition_tpn"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tpn_ysite_incompatibility",
                        route_tube_status="y_site_or_tpn_incompatibility",
                        title_es=_tr(lang, f"{nm}: alta incompatibilidad fisicoquímica en Y con NPT", f"{nm}: high Y-site physical incompatibility with TPN", f"{nm}: alta incompatibilidade físico-química em Y com NPT"),
                        clinical_detail_es=ys_det,
                        patient_summary_es=_tr(lang, f"{nm} requiere vía intravenosa separada de la nutrición parenteral.", f"{nm} requires a separate IV access from parenteral nutrition.", f"{nm} requer acesso IV separado da nutrição parenteral."),
                        action_cue_es=_tr(lang, "Confirmar lumen dedicado para NPT y compatibilidad fisicoquímica con farmacia hospitalaria.", "Maintain a dedicated TPN lumen and confirm Y-site compatibility with hospital pharmacy.", "Manter lúmen exclusivo para NPT e confirmar compatibilidade em Y com farmácia hospitalar."),
                        monitoring_cues_es=["Acceso IV / lumen dedicado para NPT"],
                        linked_lab_exam_ids=[],
                        source_citation="ASPEN Safe Practices for PN · FDA SPL",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            if inn in VKAS:
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tpn_vitk:{inn}",
                        axis="nutritional_route",
                        severity="major",
                        trigger_flags=["parenteral_nutrition_tpn"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tpn_vitamin_k_vka",
                        title_es=_tr(lang, f"{nm} + NPT: volatilidad del INR por contenido variable de vitamina K", f"{nm} + TPN: INR volatility from variable vitamin K content", f"{nm} + NPT: volatilidade do INR pelo teor variável de vitamina K"),
                        clinical_detail_es=_tr(lang, "Las emulsiones lipídicas de soya y multivitamínicos de NPT aportan vitamina K1 (antagonismo), mientras NPT sin vitamina K dispara el INR.", "Soy lipid emulsions and TPN multivitamins supply vitamin K1 (VKA antagonism), whereas vitamin-K-free TPN drives steep INR spikes.", "Emulsões lipídicas e polivitamínicos da NPT fornecem vitamina K1 (antagonismo AVK), enquanto NPT sem vitamina K eleva rapidamente o INR."),
                        patient_summary_es=_tr(lang, f"La nutrición intravenosa puede modificar el efecto anticoagulante de {nm}.", f"IV nutrition can alter the blood-thinning effect of {nm}.", f"A nutrição parenteral pode alterar o efeito anticoagulante de {nm}."),
                        action_cue_es=_tr(lang, "Verificar contenido de vitamina K en la mezcla de NPT y monitorizar INR frecuentemente.", "Check vitamin K content in TPN formula and monitor INR closely.", "Verificar conteúdo de vitamina K na NPT e monitorar INR de perto."),
                        monitoring_cues_es=["INR seriado"],
                        linked_lab_exam_ids=["inr"],
                        source_citation="ASPEN PN Safety · FDA SPL §7",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            elif inn in TPN_IFALD_CHOLESTASIS_INNS:
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:tpn_ifald:{inn}",
                        axis="nutritional_route",
                        severity="moderate",
                        trigger_flags=["parenteral_nutrition_tpn"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="tpn_ifald_cholestasis",
                        title_es=_tr(lang, f"{nm} + NPT: vigilar colestasis / hepatopatía asociada a NPT (IFALD)", f"{nm} + TPN: monitor for TPN-associated cholestasis (IFALD)", f"{nm} + NPT: vigiar colestase associada à NPT (IFALD)"),
                        clinical_detail_es=_tr(lang, "Fármaco con excreción biliar o perfil colestásico que puede sumar daño hepático durante NPT prolongada y estasis biliar por ayuno.", "Biliary-cleared or cholestatic drug that may compound TPN-associated liver injury (IFALD) and fasting biliary stasis.", "Fármaco biliar/colestásico que pode agravar lesão hepática associada à NPT (IFALD)."),
                        patient_summary_es=_tr(lang, f"Conviene vigilar pruebas hepáticas al combinar {nm} con nutrición intravenosa.", f"Liver tests are checked when combining {nm} with IV nutrition.", f"Convém acompanhar exames hepáticos ao combinar {nm} com NPT."),
                        action_cue_es=_tr(lang, "Vigilar bilirrubina, FA y GGT periódicamente.", "Monitor bilirubin, ALP, and GGT periodically.", "Monitorar bilirrubina, FA e GGT periodicamente."),
                        monitoring_cues_es=["Bilirrubina, FA, GGT, AST/ALT"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="ASPEN / ESPEN IFALD Guidance",
                        official_reference_url=ASPEN_URL,
                    ),
                )

        # 4. NPO / Fasting
        if "npo_fasting" in flags:
            if inn in NPO_CRITICAL_BRIDGE_INNS:
                npo_bridge_list.append(nm)
                is_ultra_crit = inn in ("levodopa", "clonidine", "pyridostigmine", "baclofen", "carbamazepine", "valproic acid", "phenytoin", "levetiracetam", "tacrolimus", "cyclosporine", "prednisone", "hydrocortisone", "metoprolol", "propranolol")
                if inn in ("levodopa", "pramipexole", "ropinirole", "rotigotine", "amantadine", "selegiline", "rasagiline"):
                    npo_det = _tr(lang, "La omisión brusca de terapia antiparkinsoniana en ayuno NPO puede desencadenar síndrome de parkinsonismo-hiperpirexia potencialmente mortal o rigidez severa.", "Abrupt NPO omission of antiparkinsonian therapy risks life-threatening parkinsonism-hyperpyrexia syndrome or severe rigidity.", "A omissão abrupta de antiparkinsonianos em NPO traz risco de síndrome parkinsonismo-hiperpirexia grave.")
                    npo_act = _tr(lang, "Coordinar puente transdérmico (p. ej. rotigotina parche) o administración por SNG/sorbo mínimo autorizado con neurología.", "Coordinate transdermal bridge (e.g., rotigotine patch) or NG/authorized small-sip protocol with neurology.", "Coordenar ponte transdérmica (ex.: rotigotina) ou SNG conforme protocolo neurológico.")
                elif inn in ("carbamazepine", "valproic acid", "phenytoin", "levetiracetam", "lacosamide", "lamotrigine", "phenobarbital", "topiramate", "oxcarbazepine", "clobazam", "brivaracetam", "zonisamide"):
                    npo_det = _tr(lang, "La omisión de antiepilépticos durante ayuno NPO eleva bruscamente el riesgo de crisis convulsivas intercurrentes o estatus epiléptico.", "Skipping antiseizure drugs during NPO sharply elevates breakthrough seizure or status epilepticus risk.", "A omissão de antiepilépticos em NPO eleva rapidamente o risco de crises ou estado de mal epiléptico.")
                    npo_act = _tr(lang, "Planificar equivalente parenteral (IV) o administración con sorbo mínimo autorizado según protocolo de anestesia/neurología.", "Plan IV equivalent or authorized small-sip intake per anesthesia/neurology protocol.", "Planejar equivalente IV ou administração autorizada conforme protocolo de anestesia/neurologia.")
                elif inn in SYSTEMIC_CORTICOSTEROIDS:
                    npo_det = _tr(lang, "En usuarios crónicos de corticoides sistémicos, la omisión durante ayuno/estrés quirúrgico puede precipitar insuficiencia suprarrenal aguda (crisis adrenal).", "In chronic systemic corticosteroid users, NPO/perioperative omission can precipitate acute adrenal crisis.", "Em usuários crônicos de corticoides sistêmicos, a omissão em NPO/estresse pode precipitar crise suprarrenal.")
                    npo_act = _tr(lang, "Coordinar puente parenteral (hidrocortisona o metilprednisolona IV a dosis de estrés según protocolo perioperatorio).", "Arrange parenteral stress-dose corticosteroid bridge (IV hydrocortisone/methylprednisolone per protocol).", "Coordenar ponte parenteral (hidrocortisona/metilprednisolona IV conforme protocolo).")
                elif inn in (SYSTEMIC_BETA_BLOCKERS | {"clonidine", "guanfacine", "moxonidine", "methyldopa"}):
                    npo_det = _tr(lang, "La interrupción abrupta durante NPO puede provocar hipertensión de rebote severa, taquicardia refleja o isquemia miocárdica.", "Abrupt NPO discontinuation can provoke severe rebound hypertension, reflex tachycardia, or myocardial ischemia.", "A interrupção abrupta em NPO pode causar hipertensão de rebote, taquicardia ou isquemia miocárdica.")
                    npo_act = _tr(lang, "Mantener con sorbo mínimo autorizado o coordinar puente IV/transdérmico (betabloqueador IV o parche de clonidina) según anestesia.", "Continue with authorized small sip or coordinate IV/transdermal bridge (IV beta-blocker or clonidine patch).", "Manter com mínimo gole autorizado ou coordenar ponte IV/transdérmica.")
                elif inn in ("tacrolimus", "cyclosporine", "sirolimus", "everolimus", "mycophenolate", "azathioprine"):
                    npo_det = _tr(lang, "La omisión de inmunosupresores de trasplante/autoinmunidad durante NPO arriesga rechazo agudo del injerto o reactivación grave.", "Omitting transplant/specialty immunosuppressants during NPO risks acute graft rejection or severe flare.", "A omissão de imunossupressores em NPO eleva risco de rejeição aguda do enxerto ou reativação.")
                    npo_act = _tr(lang, "Coordinar administración por sorbo mínimo autorizado, SNG o conversión IV equivalente junto al equipo de trasplante/especialista.", "Coordinate authorized small-sip, NG, or IV equivalent bridge with the transplant/specialist team.", "Coordenar administração por SNG, mínimo gole autorizado ou conversão IV com equipe especialista.")
                elif inn in ("pyridostigmine", "baclofen"):
                    npo_det = _tr(lang, "La omisión súbita puede desencadenar crisis miasténica (piridostigmina) o síndrome de abstinencia grave con hipertermia/rigidez (baclofeno).", "Sudden omission risks myasthenic crisis (pyridostigmine) or severe life-threatening withdrawal (baclofen).", "A omissão súbita traz risco de crise miastênica (piridostigmina) ou abstinência grave (baclofeno).")
                    npo_act = _tr(lang, "Definir puente parenteral o SNG inmediato con neurología antes de iniciar ayuno NPO.", "Establish immediate parenteral or NG bridge with neurology prior to NPO.", "Definir ponte parenteral ou SNG imediata com neurologia antes do NPO.")
                elif inn in (VKAS | DOACS | {"clopidogrel", "prasugrel", "ticagrelor"}):
                    npo_det = _tr(lang, "Los antitrombóticos en NPO/perioperatorio exigen balance explícito entre riesgo tromboembólico/trombosis de stent y riesgo hemorrágico.", "Antithrombotics during NPO/procedures require an explicit thromboembolic/stent vs bleeding bridge plan.", "Antitrombóticos em NPO/procedimentos exigem plano explícito entre risco trombótico e hemorrágico.")
                    npo_act = _tr(lang, "Documentar ventana exacta de pausa/puente o continuidad según riesgo del procedimiento con cardiología/hematología.", "Document explicit hold/bridge or continuation window per procedure bleeding risk.", "Documentar janela exata de pausa/ponte ou continuidade conforme risco do procedimento.")
                else:
                    npo_det = _tr(lang, f"La omisión brusca de {nm} durante ayuno NPO puede desencadenar rebote clínico, descompensación o abstinencia.", f"Abrupt omission of {nm} during NPO fasting can trigger clinical rebound, decompensation, or withdrawal.", f"A omissão abrupta de {nm} em jejum NPO pode desencadear rebote clínico ou abstinência.")
                    npo_act = _tr(lang, "Definir conversión parenteral/transdérmica o administración con sorbo mínimo autorizado según protocolo hospitalario.", "Plan parenteral/transdermal conversion or authorized small-sip administration per hospital protocol.", "Planejar conversão parenteral/transdérmica ou administração autorizada conforme protocolo.")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:npo_bridge:{inn}",
                        axis="nutritional_route",
                        severity="critical" if is_ultra_crit else "major",
                        trigger_flags=["npo_fasting"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="npo_never_stop_bridge",
                        route_tube_status="avoid_enteral_needs_iv_bridge",
                        title_es=_tr(lang, f"{nm}: medicación crítica en ayuno NPO — valorar puente IV/transdérmico o SNG", f"{nm}: critical maintenance drug during NPO — review IV/patch/NG bridge", f"{nm}: medicação crítica em jejum NPO — avaliar ponte IV/transdérmica ou SNG"),
                        clinical_detail_es=npo_det,
                        patient_summary_es=_tr(lang, f"{nm} no debe suspenderse bruscamente por estar en ayuno; el equipo médico coordina una vía alternativa.", f"{nm} should not be abruptly skipped during fasting; clinicians coordinate an alternate route.", f"{nm} não deve ser suspenso bruscamente pelo jejum; a equipe coordena uma via alternativa."),
                        action_cue_es=npo_act,
                        monitoring_cues_es=["Plan explícito de puente de vía durante NPO"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §5 · AEMPS CIMA · Perioperative Med Reconciliation",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            if inn in NPO_ANTIDIABETIC_HOLD_REVIEW_INNS:
                is_glp1 = inn in GLP1_GIP_AGONISTS
                is_sglt2_or_su = inn in (SGLT2_INHIBITORS | SULFONYLUREAS)
                if is_glp1:
                    ad_det = _tr(lang, "Actualizaciones FDA/EMA/ASA 2024–2025: agonistas GLP-1/GIP retrasan el vaciamiento gástrico y pueden mantener contenido gástrico residual pese al ayuno NPO estándar, elevando riesgo de aspiración bajo anestesia/sedación.", "FDA/EMA/ASA 2024–2025 label updates: GLP-1/GIP agonists delay gastric emptying and may leave residual gastric contents despite standard NPO fasting, raising aspiration risk under anesthesia/sedation.", "Atualizações FDA/EMA/ASA: agonistas GLP-1/GIP retardam o esvaziamento gástrico e podem manter conteúdo residual apesar do jejum NPO padrão.")
                    ad_act = _tr(lang, "Revisar protocolo perioperatorio/anestesia (evaluación de vaciamiento gástrico/pausa) y pauta de glucemia capilar.", "Follow perioperative/anesthesia GLP-1 guidance (gastric assessment/hold) and capillary glucose monitoring.", "Seguir protocolo perioperatório/anestesia para GLP-1/GIP e monitorar glicemia capilar.")
                    ad_mon = ["Evaluación perioperatoria de vaciamiento gástrico (ASA)", "Glucemia capilar c/4–6 h en NPO"]
                elif inn in SGLT2_INHIBITORS:
                    ad_det = _tr(lang, "Los inhibidores SGLT2 elevan el riesgo de cetoacidosis diabética euglucémica en ayuno prolongado o cirugía (FDA/ADA recomiendan pausa ≥3–4 días preprocedimiento).", "SGLT2 inhibitors elevate euglycemic DKA risk during prolonged NPO or surgery (FDA/ADA recommend holding ≥3–4 days pre-procedure).", "Inibidores SGLT2 elevam risco de CAD euglicêmica em jejum ou cirurgia (pausa recomendada ≥3–4 dias pré-procedimento).")
                    ad_act = _tr(lang, "Valorar pausa preprocedimiento/NPO de iSGLT2 y monitorizar cetonemia/pH y glucemia capilar.", "Review pre-procedure/NPO SGLT2i hold and monitor ketones/pH and capillary glucose.", "Avaliar pausa pré-procedimento/NPO de iSGLT2 e monitorar cetonas/pH e glicemia.")
                    ad_mon = ["Glucemia capilar c/4–6 h en NPO", "Cetonemia / pH si ayuno prolongado"]
                elif inn in (SULFONYLUREAS | {"repaglinide"}):
                    ad_det = _tr(lang, "Secretagogo de insulina con alto riesgo de hipoglucemia grave durante el ayuno NPO.", "Insulin secretagogue carrying high risk of severe fasting hypoglycemia during NPO.", "Secretagogo de insulina com alto risco de hipoglicemia grave durante jejum NPO.")
                    ad_act = _tr(lang, "Valorar pausa temporal durante ayuno NPO y monitorizar glucemia capilar cada 4–6 h.", "Evaluate holding temporarily during NPO fasting and monitor capillary glucose every 4–6 h.", "Avaliar pausa temporária durante NPO e monitorar glicemia capilar a cada 4–6 h.")
                    ad_mon = ["Glucemia capilar c/4–6 h en NPO"]
                elif inn in INSULINS:
                    ad_det = _tr(lang, "Durante NPO deben pausarse los bolos prandiales por riesgo de hipoglucemia, mientras que la insulina basal (especialmente en DM1) suele reducirse en lugar de omitirse totalmente para prevenir CAD.", "During NPO, prandial boluses are held for hypoglycemia risk, whereas basal insulin (especially in T1DM) is typically reduced rather than fully omitted to prevent DKA.", "Em NPO, bolos prandiais são pausados, enquanto insulina basal (sobretudo no DM1) costuma ser reduzida e não omitida totalmente.")
                    ad_act = _tr(lang, "Ajustar pauta basal/prandial según protocolo hospitalario NPO y vigilar glucemia capilar cada 4–6 h.", "Adjust basal/prandial insulin per inpatient NPO protocol and check capillary glucose every 4–6 h.", "Ajustar esquema basal/prandial conforme protocolo hospitalar NPO e monitorar glicemia.")
                    ad_mon = ["Glucemia capilar c/4–6 h en NPO"]
                else:
                    ad_det = _tr(lang, f"Durante ayuno NPO o procedimientos con contraste/inestabilidad, revisar pausa temporal de {nm} para evitar acidosis o hipoglucemia.", f"During NPO fasting or acute procedures, review holding {nm} temporarily to avoid acidosis or dysglycemia.", f"Durante jejum NPO ou procedimentos, avaliar pausa temporária de {nm}.")
                    ad_act = _tr(lang, "Valorar pausa temporal durante NPO y monitorizar glucemia capilar cada 4–6 h.", "Review temporary NPO hold and monitor capillary glucose every 4–6 h.", "Avaliar pausa temporária em NPO e monitorar glicemia capilar a cada 4–6 h.")
                    ad_mon = ["Glucemia capilar c/4–6 h en NPO"]
                is_basal_insulin = inn in ("insulin glargine", "insulin degludec", "insulin detemir", "insulin isophane")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:npo_antidiab:{inn}",
                        axis="nutritional_route",
                        severity="critical" if (is_glp1 or is_sglt2_or_su) else ("moderate" if is_basal_insulin else "major"),
                        trigger_flags=["npo_fasting"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="npo_glp1_aspiration" if is_glp1 else "npo_antidiabetic_hold",
                        title_es=_tr(
                            lang,
                            f"{nm}: alerta de vaciamiento gástrico retardado y aspiración pulmonar en ayuno/procedimientos"
                            if is_glp1
                            else f"{nm}: antidiabético en ayuno NPO — valorar pausa o ajuste (hipoglucemia / euCAD)",
                            f"{nm}: delayed gastric emptying & perioperative pulmonary aspiration warning"
                            if is_glp1
                            else f"{nm}: antidiabetic during NPO — review hold/adjustment (hypoglycemia / euDKA)",
                            f"{nm}: alerta de esvaziamento gástrico lento e aspiração pulmonar em jejum/procedimentos"
                            if is_glp1
                            else f"{nm}: antidiabético em jejum NPO — revisar pausa/ajuste (hipoglicemia / euCAD)",
                        ),
                        clinical_detail_es=ad_det,
                        patient_summary_es=_tr(
                            lang,
                            f"Avisar siempre al anestesiólogo o médico que usas {nm} antes de ayunos o procedimientos.",
                            f"Always inform your anesthesiologist/clinician about {nm} before fasting or procedures.",
                            f"Sempre informar ao anestesiologista/médico sobre {nm} antes de jejuns ou procedimentos.",
                        ),
                        action_cue_es=ad_act,
                        monitoring_cues_es=ad_mon,
                        linked_lab_exam_ids=["hba1c"],
                        source_citation="FDA / EMA 2024–2025 · ADA Standards",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )

        # 5. Refeeding Syndrome traps
        if "refeeding_risk" in flags:
            if inn in REFEEDING_PHOSPHATE_DEPLETION_TRAPS:
                is_fcm = inn == "ferric carboxymaltose"
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:refeeding_po4:{inn}",
                        axis="nutritional_route",
                        severity="critical",
                        trigger_flags=["refeeding_risk"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="refeeding_phosphate_depletion_trap",
                        title_es=_tr(
                            lang,
                            f"{nm}: trampa oculta de hipofosfatemia severa en síndrome de realimentación",
                            f"{nm}: hidden severe hypophosphatemia amplifier in refeeding syndrome",
                            f"{nm}: armadilha oculta de hipofosfatemia grave na síndrome de realimentação",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Carboximaltosa férrica eleva FGF23 y provoca pérdida renal prolongada de fosfato, agravando críticamente la hipofosfatemia de la realimentación.",
                            "Ferric carboxymaltose raises FGF23 and induces prolonged renal phosphate wasting, critically worsening refeeding hypophosphatemia.",
                            "Carboximaltose férrica eleva FGF23 e causa perda renal prolongada de fosfato, agravando a hipofosfatemia na realimentação.",
                        ) if is_fcm else _tr(
                            lang,
                            f"{nm} bloquea la absorción gastrointestinal de fosfato y agrava críticamente la caída de PO4 durante la realimentación, con riesgo cardiopulmonar.",
                            f"{nm} binds intestinal phosphate and critically compounds refeeding hypophosphatemia, risking respiratory/cardiac complications.",
                            f"{nm} bloqueia a absorção intestinal de fosfato e agrava criticamente a hipofosfatemia da realimentação.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede bajar aún más el fósforo al reiniciar alimentación tras ayuno/desnutrición.",
                            f"{nm} can further lower phosphate when restarting nutrition.",
                            f"{nm} pode reduzir ainda mais o fósforo ao reiniciar a nutrição.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Evitar carboximaltosa férrica durante realimentación activa o considerar otra formulación de hierro IV con menor riesgo de hipofosfatemia.",
                            "Avoid ferric carboxymaltose during active refeeding or consider an alternative IV iron formulation with lower hypophosphatemia risk.",
                            "Evitar carboximaltose férrica durante realimentação ativa ou considerar outra formulação de ferro IV.",
                        ) if is_fcm else _tr(
                            lang,
                            "Valorar pausa temporal de quelantes orales de fósforo hasta estabilizar PO4 sérico.",
                            "Evaluate holding oral phosphate binders temporarily until serum phosphate stabilizes.",
                            "Avaliar pausa temporária de quelantes orais de fósforo até estabilizar o PO4 sérico.",
                        ),
                        monitoring_cues_es=["Fósforo sérico (PO4) diario", "K+ y Mg2+ diarios"],
                        linked_lab_exam_ids=["potassium"],
                        source_citation="ASPEN 2020 Refeeding · EMA EPAR",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            elif inn in REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS:
                if inn == "digoxin":
                    rf_det = _tr(lang, "La caída aguda de K+ y Mg2+ durante la realimentación potencia críticamente la toxicidad miocárdica y arrítmica de digoxina.", "Acute K+ and Mg2+ drops during refeeding critically amplify myocardial and arrhythmic digoxin toxicity.", "A queda aguda de K+ e Mg2+ na realimentação potencializa criticamente a toxicidade arrítmica da digoxina.")
                    rf_mon, rf_labs = ["PO4, K+, Mg2+ diarios", "Digoxinemia valle y ECG"], ["digoxin_level", "potassium", "qtc_ecg"]
                elif inn in (INSULINS | {"salbutamol", "terbutaline"}):
                    rf_det = _tr(lang, f"{nm} potencia el desplazamiento intracelular agudo de K+, Mg2+ y PO4 durante la realimentación.", f"{nm} amplifies acute intracellular shifting of K+, Mg2+, and PO4 during refeeding.", f"{nm} potencializa o deslocamento intracelular agudo de K+, Mg2+ e PO4 na realimentação.")
                    rf_mon, rf_labs = ["PO4, K+, Mg2+ diarios"], ["potassium", "qtc_ecg"]
                else:
                    rf_det = _tr(lang, f"{nm} aumenta la pérdida tubular renal de K+ y Mg2+, agravando las caídas electrolíticas de la realimentación.", f"{nm} increases renal tubular K+ and Mg2+ wasting, compounding refeeding electrolyte drops.", f"{nm} aumenta a perda renal de K+ e Mg2+, agravando quedas eletrolíticas na realimentação.")
                    rf_mon, rf_labs = ["PO4, K+, Mg2+ diarios"], ["potassium", "qtc_ecg"]
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:refeeding_shift:{inn}",
                        axis="nutritional_route",
                        severity="major",
                        trigger_flags=["refeeding_risk"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="refeeding_electrolyte_shift",
                        title_es=_tr(lang, f"{nm}: amplifica desplazamiento de K+/Mg2+/PO4 en realimentación", f"{nm}: amplifies K+/Mg2+/PO4 shift in refeeding syndrome", f"{nm}: amplifica queda de K+/Mg2+/PO4 na realimentação"),
                        clinical_detail_es=rf_det,
                        patient_summary_es=_tr(lang, f"{nm} requiere vigilancia estricta de sales minerales durante la realimentación.", f"{nm} requires close electrolyte checks during refeeding.", f"{nm} exige vigilância estreita de eletrólitos na realimentação."),
                        action_cue_es=_tr(lang, "Controlar K+, Mg2+ y PO4 diarios con avance calórico progresivo según protocolo ASPEN/ESPEN.", "Monitor daily K+, Mg2+, and PO4 with gradual caloric advancement per ASPEN/ESPEN.", "Controlar K+, Mg2+ e PO4 diários com progressão calórica gradual."),
                        monitoring_cues_es=rf_mon,
                        linked_lab_exam_ids=rf_labs,
                        source_citation="ASPEN 2020 Refeeding · ESPEN",
                        official_reference_url=ASPEN_URL,
                    ),
                )

        # 6. Dysphagia / Swallowing disorder
        if "dysphagia" in flags:
            if inn in DYSPHAGIA_ESOPHAGITIS_CAUSTIC_INNS:
                is_dnc = inn in ENTERAL_DO_NOT_CRUSH_INNS
                if is_dnc and nm not in do_not_crush_list:
                    do_not_crush_list.append(nm)
                if inn in ("alendronate", "risedronate", "ibandronate"):
                    dys_det = _tr(lang, "Los bifosfonatos orales conllevan alto riesgo de esofagitis erosiva, estenosis o ulceración grave si hay trastorno de deglución o imposibilidad de permanecer erguido.", "Oral bisphosphonates carry high risk of severe erosive esophagitis, stricture, or ulceration in dysphagia.", "Bisfosfonatos orais trazem alto risco de esofagite erosiva ou ulceração grave na disfagia.")
                elif inn in ("psyllium", "sevelamer"):
                    dys_det = _tr(lang, f"{nm} se expande al contacto con líquido y puede provocar obstrucción esofágica o asfixia si existe disfagia.", f"{nm} swells on contact with fluid and can cause esophageal obstruction or choking in dysphagia.", f"{nm} expande-se com líquido e pode causar obstrução esofágica ou engasgo na disfagia.")
                elif inn == "benzonatate":
                    dys_det = _tr(lang, "Masticar o disolver benzonatato en la boca produce anestesia orofaríngea inmediata con alto riesgo de broncoaspiración o laringoespasmo.", "Chewing or dissolving benzonatate causes rapid oropharyngeal anesthesia, risking aspiration or laryngospasm.", "Mastigar ou dissolver benzonatato causa anestesia orofaríngea com risco de broncoaspiração.")
                elif inn in (SYSTEMIC_NSAIDS | {"aspirin"}):
                    dys_det = _tr(lang, f"{nm} puede producir erosión esofágica y hemorragia digestiva si el comprimido queda retenido por disfagia.", f"{nm} can cause esophageal mucosal erosion and GI bleeding if tablets lodge due to dysphagia.", f"{nm} pode causar erosão esofágica e sangramento se o comprimido ficar retido na disfagia.")
                else:
                    dys_det = _tr(lang, f"{nm} es un irritante directo de la mucosa esofágica con riesgo de úlcera o esofagitis por comprimido si se retrasa el tránsito en disfagia.", f"{nm} is a direct esophageal mucosal irritant risking pill esophagitis or ulceration when transit is delayed in dysphagia.", f"{nm} irrita diretamente a mucosa esofágica com risco de úlcera por comprimido na disfagia.")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:dysphagia_esoph:{inn}",
                        axis="nutritional_route",
                        severity="major",
                        trigger_flags=["dysphagia"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="dysphagia_pill_esophagitis",
                        route_tube_status="do_not_crush_seek_alt" if is_dnc else "compatible_with_precaution",
                        title_es=_tr(lang, f"{nm}: riesgo de esofagitis cáustica u obstrucción en disfagia", f"{nm}: erosive esophagitis or obstruction risk in dysphagia", f"{nm}: risco de esofagite erosiva ou obstrução na disfagia"),
                        clinical_detail_es=dys_det,
                        patient_summary_es=_tr(lang, f"{nm} puede irritar el esófago o atascarse si hay dificultad para tragar.", f"{nm} can irritate the esophagus or lodge if swallowing is difficult.", f"{nm} pode irritar o esôfago ou engasgar em caso de disfagia."),
                        action_cue_es=_tr(lang, "Evaluar presentación líquida/efervescente/IV o alternativa segura con fonoaudiología y farmacia.", "Evaluate liquid/IV formulations or safe alternatives with speech-language therapy and pharmacy.", "Avaliar apresentação líquida/IV ou alternativa segura com fonoaudiologia e farmácia."),
                        monitoring_cues_es=["Evaluación de deglución / forma farmacéutica segura"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §2/§5 · AEMPS CIMA §4.2",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )
            elif inn in DYSPHAGIA_ASPIRATION_AMPLIFIERS:
                if inn in BENZOS_AND_Z:
                    asp_det = _tr(lang, "Sedación central y retraso del reflejo deglutorio que incrementan el riesgo de broncoaspiración en disfagia.", "Central sedation and delayed swallow reflex increase aspiration pneumonia risk in dysphagia.", "Sedação central e atraso do reflexo de deglutição elevam o risco de aspiração na disfagia.")
                elif inn in SYSTEMIC_OPIOIDS:
                    asp_det = _tr(lang, "Deprime el reflejo tusígeno y el nivel de alerta, elevando el riesgo de neumonía aspirativa en disfagia.", "Blunts cough reflex and alertness, raising aspiration pneumonia risk in dysphagia.", "Deprime o reflexo da tosse e o nível de alerta, elevando o risco de pneumonia aspirativa.")
                elif inn in ("haloperidol", "risperidone", "olanzapine", "quetiapine", "clozapine", "chlorpromazine", "levomepromazine", "zuclopenthixol", "aripiprazole", "paliperidone", "metoclopramide", "sulpiride"):
                    asp_det = _tr(lang, "Puede inducir síntomas extrapiramidales faríngeos, discinesia deglutoria o sialorrea, empeorando la disfagia y el riesgo de aspiración.", "May induce pharyngeal extrapyramidal symptoms, swallow dyskinesia, or sialorrhea, worsening dysphagia and aspiration risk.", "Pode induzir sintomas extrapiramidais faríngeos ou discinesia de deglutição, agravando o risco de aspiração.")
                else:
                    asp_det = _tr(lang, "Efecto anticolinérgico (xerostomía/boca seca) o sedación que dificulta la formación y propulsión del bolo en disfagia.", "Anticholinergic xerostomia or sedation impairs bolus formation and propulsion in dysphagia.", "Efeito anticolinérgico (boca seca) ou sedação dificulta a deglutição do bolo na disfagia.")
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:dysphagia_asp:{inn}",
                        axis="nutritional_route",
                        severity="moderate",
                        trigger_flags=["dysphagia"],
                        drug_inn_en=inn,
                        drug_inn_es=nm,
                        involved_drugs_es=[nm],
                        mechanism_code="dysphagia_aspiration_amplifier",
                        title_es=_tr(lang, f"{nm}: sedación, xerostomía o discinesia faríngea (mayor riesgo de aspiración)", f"{nm}: sedation, xerostomia, or pharyngeal dyskinesia (aspiration risk)", f"{nm}: sedação, xerostomia ou discinesia faríngea (risco de aspiração)"),
                        clinical_detail_es=asp_det,
                        patient_summary_es=_tr(lang, f"{nm} puede dificultar la deglución o causar sequedad bucal y somnolencia.", f"{nm} may worsen swallowing difficulty through drowsiness or dry mouth.", f"{nm} pode dificultar a deglutição por sonolência ou boca seca."),
                        action_cue_es=_tr(lang, "Revisar reducción de carga sedante/anticolinérgica y medidas antiaspiración.", "Review sedative/anticholinergic burden reduction and aspiration precautions.", "Avaliar redução de carga sedativa/anticolinérgica e medidas antiaspiração."),
                        monitoring_cues_es=["Evaluación de deglución y vigilancia respiratoria"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §5 · AEMPS CIMA §4.4",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )

    return flags, list(dict.fromkeys(do_not_crush_list)), list(dict.fromkeys(npo_bridge_list))


def _pick_stratum_rule_for_finding(
    inn: str | None,
    trigger_flags: list[str],
    profile: PatientProfileInput,
) -> StratumPosologyRule | None:
    if not inn:
        return None
    rules = STRATUM_RULES_BY_INN.get(inn)
    if not rules:
        return None
    by_key = {r.stratum_key: r for r in rules}
    # Prefer the exact trigger flag(s) of this finding first
    for tf in trigger_flags:
        if tf in by_key:
            return by_key[tf]
    # Fallback to hemodialysis -> severe_ckd when appropriate
    if "hemodialysis" in trigger_flags and "severe_ckd" in by_key:
        return by_key["severe_ckd"]
    if profile.renal_status in by_key and any(tf in ("moderate_ckd", "severe_ckd") for tf in trigger_flags):
        return by_key[profile.renal_status]
    return None


def _attach_structured_options_to_findings(
    findings: list[HospitalSafetyFinding],
    profile: PatientProfileInput,
    lang: SupportedLang,
) -> None:
    """Attach clickable, No-SaMD structured conduct options onto actionable 4-axis findings for Agreed Plan sync (v2.31.2)."""
    nsaid_inns = SYSTEMIC_NSAIDS

    for f in findings:
        if f.structured_options:
            continue
        inn = f.drug_inn_en
        nm = f.drug_inn_es or (f.involved_drugs_es[0] if f.involved_drugs_es else "Fármaco")
        mc = f.mechanism_code
        opts: list[TherapeuticOption] = []
        rule = _pick_stratum_rule_for_finding(inn, f.trigger_flags, profile)

        # 1. Enteral tube DO-NOT-CRUSH
        if mc == "tube_do_not_crush" and inn:
            alt = ENTERAL_TUBE_ALTERNATIVES_MAP.get(inn)
            if alt:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:tube_alt:{inn}",
                        action_type=alt.action_type,  # type: ignore[arg-type]
                        target_drug_es=nm,
                        label_es=alt.label_es,
                        rationale_es=alt.rationale_es,
                        monitoring_labs=["Confirmar presentación apta para SNG/PEG"],
                        replacement_drug_inn_en=alt.replacement_inn_en,
                        replacement_drug_es=alt.replacement_display_es if alt.replacement_inn_en else None,
                        evidence_grade_label_es="ASPEN Enteral · FDA SPL · ISMP",
                        suggested_timing_note_es=alt.timing_note_es,
                    )
                )
            else:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:tube_form:{inn}",
                        action_type="dose_adjust",
                        target_drug_es=nm,
                        label_es=_tr(
                            lang,
                            f"Cambiar {nm} a presentación líquida/dispersable o vía IV apta para sonda (NO triturar)",
                            f"Switch {nm} to tube-safe liquid/dispersible or IV formulation (DO NOT crush)",
                            f"Trocar {nm} para formulação líquida/dispersível ou IV apta para sonda (NÃO triturar)",
                        ),
                        rationale_es=f.action_cue_es,
                        monitoring_labs=["Validar forma farmacéutica para SNG/PEG con farmacia"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Vía líquida / dispersable o IV apta para SNG (NO triturar)",
                    )
                )

        # 2. Enteral tube nutrition pause required
        elif mc == "enteral_feed_pause_required" and inn:
            if inn in ("alendronate", "risedronate", "ibandronate"):
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:tube_pause_biphos:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar {nm} oral durante uso de sonda enteral (evitar ulceración / absorción <1 %)",
                        rationale_es=f.clinical_detail_es,
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado durante uso de sonda enteral",
                    )
                )
            else:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:tube_en_pause:{inn}",
                        action_type="schedule_space",
                        target_drug_es=nm,
                        label_es=_tr(
                            lang,
                            f"Pausar nutrición enteral 1–2 h antes y después de {nm} + lavado 30 mL agua",
                            f"Hold enteral feeds 1–2 h pre/post {nm} + 30 mL water flush",
                            f"Pausar dieta enteral 1–2 h antes e após {nm} + lavagem 30 mL água",
                        ),
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausar NE 1–2 h pre/post + lavado 30 mL agua",
                    )
                )

        # 3. TPN Ceftriaxone calcium precipitation or Y-site incompatibility
        elif mc in ("tpn_ceftriaxone_calcium_precipitation", "tpn_ysite_incompatibility") and inn:
            is_ceft = mc == "tpn_ceftriaxone_calcium_precipitation"
            opts.append(
                TherapeuticOption(
                    option_id=f"hosp4:tpn_lumen:{inn}",
                    action_type="schedule_space",
                    target_drug_es=nm,
                    label_es=_tr(
                        lang,
                        f"Administrar {nm} por lumen exclusivo separado de NPT"
                        + (" (nunca en Y con Ca²⁺ / lavado exhaustivo)" if is_ceft else " (vía dedicada)"),
                        f"Administer {nm} via dedicated lumen separate from TPN"
                        + (" (never Y-site with Ca2+)" if is_ceft else ""),
                        f"Administrar {nm} em lúmen exclusivo separado da NPT"
                        + (" (nunca em Y com Ca²⁺)" if is_ceft else ""),
                    ),
                    rationale_es=f.action_cue_es,
                    monitoring_labs=["Confirmar lumen exclusivo separado de NPT"],
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es="Lumen exclusivo separado de NPT/Ca²⁺ (nunca en Y)",
                )
            )

        # 4. TPN Propofol / lipid overload
        elif mc == "tpn_lipid_overload_htg" and inn:
            is_lipid_carrier = inn in ("propofol", "fat emulsions")
            opts.append(
                TherapeuticOption(
                    option_id=f"hosp4:tpn_lipid:{inn}",
                    action_type="dose_adjust" if is_lipid_carrier else "monitor_keep",
                    target_drug_es=nm,
                    label_es=(
                        f"Descontar aporte lipídico de {nm} en fórmula de NPT y vigilar triglicéridos c/48–72 h"
                        if is_lipid_carrier
                        else f"Monitorizar triglicéridos c/48–72 h y reducir lípidos de NPT si TG >400 mg/dL ({nm})"
                    ),
                    rationale_es=f.clinical_detail_es,
                    monitoring_labs=["Triglicéridos séricos c/48–72 h"],
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es=(
                        "Descontar lípidos en NPT + control TG c/48–72 h"
                        if is_lipid_carrier
                        else "Control triglicéridos c/48–72 h durante NPT"
                    ),
                )
            )

        # 5. NPO critical bridge (never omit)
        elif mc == "npo_never_stop_bridge" and inn:
            opts.append(
                TherapeuticOption(
                    option_id=f"hosp4:npo_bridge:{inn}",
                    action_type="dose_adjust",
                    target_drug_es=nm,
                    label_es=_tr(
                        lang,
                        f"Coordinar puente parenteral / transdérmico o SNG para {nm} durante ayuno NPO (no omitir)",
                        f"Arrange IV / transdermal / NG bridge for {nm} during NPO (do not omit)",
                        f"Coordenar ponte parenteral / transdérmica ou SNG para {nm} em NPO (não omitir)",
                    ),
                    rationale_es=f.action_cue_es,
                    monitoring_labs=["Verificar vía de puente durante NPO"],
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es="Puente IV/SC/parche o SNG obligatorio en NPO",
                )
            )

        # 6. NPO antidiabetic hold / GLP-1 aspiration
        elif mc in ("npo_antidiabetic_hold", "npo_glp1_aspiration") and inn:
            if inn in INSULINS:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:npo_ins:{inn}",
                        action_type="dose_adjust",
                        target_drug_es=nm,
                        label_es=f"Ajustar {nm} durante NPO (pausar bolos prandiales / valorar reducción basal según glucemia)",
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Glucemia capilar c/4–6 h"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Ajuste NPO + glucemia capilar c/4–6 h",
                    )
                )
            else:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:npo_hold:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=_tr(
                            lang,
                            f"Pausar temporalmente {nm} durante ayuno NPO / perioperatorio y vigilar glucemia",
                            f"Temporarily hold {nm} during NPO / perioperative fasting and monitor glucose",
                            f"Pausar temporariamente {nm} durante jejum NPO / perioperatório e vigiar glicemia",
                        ),
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Glucemia capilar c/4–6 h"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado durante ayuno NPO",
                    )
                )

        # 7. Synergistic Vancomycin + Piperacillin/Tazobactam AKI
        elif mc == "synergistic_aki_vanco_piptazo" and len(f.involved_drugs_es) >= 2:
            p_nm = f.involved_drugs_es[1]
            opts.append(
                TherapeuticOption(
                    option_id="hosp4:vanco_piptazo_switch_cefepime",
                    action_type="switch_drug",
                    target_drug_es=p_nm,
                    label_es=f"Valorar reemplazo de {p_nm} por Cefepima (o Meropenem) junto a Vancomicina para reducir riesgo de LRA",
                    rationale_es=f.clinical_detail_es,
                    monitoring_labs=["Creatinina diaria", "Vancomicina AUC/MIC"],
                    replacement_drug_inn_en="cefepime",
                    replacement_drug_es="Cefepima",
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es="Alternativa antipseudomónica con menor sinergia de LRA",
                )
            )
            opts.append(
                TherapeuticOption(
                    option_id="hosp4:vanco_piptazo_monitor",
                    action_type="monitor_keep",
                    target_drug_es=f.involved_drugs_es[0],
                    label_es="Mantener esquema si microbiología lo exige con creatinina diaria + Vancomicina AUC/MIC",
                    rationale_es=f.action_cue_es,
                    monitoring_labs=["Creatinina sérica diaria", "Vancomicina AUC/MIC"],
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es="Creatinina diaria + AUC/MIC vancomicina",
                )
            )

        # 8. Curated StratumPosologyRule-driven options (Renal / Hepatic / Nutritional / Metabolic)
        elif rule is not None:
            if rule.suggested_switch_inn_en and rule.suggested_switch_display_es:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:switch:{rule.stratum_key}:{inn}:{rule.suggested_switch_inn_en}",
                        action_type="switch_drug",
                        target_drug_es=nm,
                        label_es=f"Sustituir {nm} por {rule.suggested_switch_display_es} (ajuste 4-Ejes: {rule.stratum_key.replace('_', ' ')})",
                        rationale_es=rule.suggested_switch_rationale_es or rule.contra_or_cap_reason_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        replacement_drug_inn_en=rule.suggested_switch_inn_en,
                        replacement_drug_es=rule.suggested_switch_display_es,
                        evidence_grade_label_es=rule.official_source,
                        suggested_timing_note_es=f"Relevo 4-Ejes por {rule.suggested_switch_display_es}",
                    )
                )
            if rule.is_contraindicated:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:pause:{rule.stratum_key}:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar / suspender temporalmente {nm} mientras persista este estrato clínico",
                        rationale_es=rule.contra_or_cap_reason_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=rule.official_source,
                        suggested_timing_note_es="Pausado por seguridad 4-Ejes",
                    )
                )
            elif rule.regimens:
                reg0 = rule.regimens[0]
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:adjust:{rule.stratum_key}:{inn}",
                        action_type="dose_adjust",
                        target_drug_es=nm,
                        label_es=f"Ajustar pauta de {nm} según estrato ({reg0.label_es})",
                        rationale_es=rule.contra_or_cap_reason_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=rule.official_source,
                        suggested_timing_note_es=reg0.note_es,
                    )
                )

        # 9. High-yield generic fallbacks for critical/major 4-axis alerts without a dedicated rule
        elif f.severity in ("critical", "major") and inn:
            if mc == "hyperkalemia_trap" and (inn in K_SPARING_AGENTS or inn == "potassium chloride"):
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:hyperk_pause:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar {nm} durante hiperkalemia (K+ >5,0 mEq/L) y controlar potasio seriado",
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Potasio sérico seriado y ECG"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado por hiperkalemia hasta normalizar K+",
                    )
                )
            elif mc == "euglycemic_dka_sglt2":
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:eudka_pause:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar {nm} ante enfermedad aguda / hiperglucemia por riesgo de CAD euglucémica",
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Cetonemia / gases venosos y glucemia"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado por riesgo de CAD euglucémica",
                    )
                )
            elif mc == "metabolic_lactic_acidosis" and inn == "metformin":
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:acidosis_pause:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar {nm} durante acidosis metabólica / hiperlactatemia",
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Lactato sérico, pH y creatinina"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado por acidosis metabólica / lactato",
                    )
                )
            elif mc == "aki_nephrotoxin" and inn in nsaid_inns:
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:aki_nsaid_pause:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Pausar {nm} durante LRA inestable (evitar vasoconstricción aferente glomerular)",
                        rationale_es=f.clinical_detail_es,
                        monitoring_labs=["Creatinina sérica diaria y diuresis"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausado durante LRA inestable",
                    )
                )
            elif mc == "hd_dialyzable_post_dose":
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:hd_post:{inn}",
                        action_type="schedule_space",
                        target_drug_es=nm,
                        label_es=f"Programar administración de {nm} después de la sesión de hemodiálisis",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=["Confirmar horario pos-HD"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Administrar después de cada sesión de HD",
                    )
                )
            elif mc == "albumin_free_fraction_toxicity":
                if inn in ("phenytoin", "fosphenytoin", "valproic acid"):
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "dose_adjust",
                        f"Ajustar {nm} guiado por concentración libre o corrección por albúmina (TDM)",
                        "Guiar dosis por fracción libre / albúmina corregida",
                    )
                elif inn in VKAS:
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "monitor_keep",
                        f"Intensificar control de INR y vigilar sangrado con {nm} en hipoalbuminemia",
                        "Control de INR más frecuente por hipoalbuminemia",
                    )
                elif inn == "mycophenolate":
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "monitor_keep",
                        f"Vigilar hemograma (CBC/RAN), tolerancia GI y albúmina con {nm} (ancla protegida)",
                        "Vigilar CBC/RAN, tolerancia GI y albúmina (fracción libre MPA)",
                    )
                elif inn in ("tacrolimus", "cyclosporine"):
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "monitor_keep",
                        f"Interpretar TDM valle de {nm} junto a albúmina/hematocrito y vigilar función renal",
                        "Interpretar TDM valle junto a albúmina/hematocrito",
                    )
                elif inn in ("midazolam", "diazepam", "lorazepam", "dexmedetomidine", "propofol"):
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "dose_adjust",
                        f"Titular {nm} de forma conservadora guiada por escala RASS y hemodinamia",
                        "Titulación conservadora según RASS y hemodinamia",
                    )
                else:
                    alb_opt_act, alb_opt_lbl, alb_opt_note = (
                        "monitor_keep",
                        f"Vigilar toxicidad clínica y analítica de {nm} durante hipoalbuminemia",
                        "Vigilancia clínica y de laboratorio en hipoalbuminemia",
                    )
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:alb_free:{inn}",
                        action_type=alb_opt_act,  # type: ignore[arg-type]
                        target_drug_es=nm,
                        label_es=alb_opt_lbl,
                        rationale_es=f.action_cue_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es=alb_opt_note,
                    )
                )
            elif mc == "refeeding_phosphate_depletion_trap":
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:refeed_pause:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Valorar pausa temporal de {nm} hasta estabilizar fósforo sérico (PO4)",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=["Fósforo, K+ y Mg2+ diarios"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Pausar hasta estabilizar fósforo sérico",
                    )
                )
            elif mc in ("child_pugh_bc_contraindicated", "dialysis_avoid_contraindicated"):
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:contra_pause:{mc}:{inn}",
                        action_type="pause_temporary",
                        target_drug_es=nm,
                        label_es=f"Valorar suspensión o alternativa compatible para {nm} en este estrato",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Revisar suspensión o alternativa segura 4-Ejes",
                    )
                )
            elif mc in ("crrt_clearance", "arc_underdosing_risk", "child_pugh_c_contra_or_b_ceiling", "ckd_label_adjustment"):
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:stratum_adj:{mc}:{inn}",
                        action_type="dose_adjust",
                        target_drug_es=nm,
                        label_es=f"Corroborar ajuste posológico de {nm} para este estrato (ficha técnica / TDM)",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Verificar ajuste posológico por estrato / TDM",
                    )
                )
            elif mc == "qtc_torsades_electrolyte_stack":
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:qtc_mon:{inn}",
                        action_type="monitor_keep",
                        target_drug_es=nm,
                        label_es=f"Corregir K+ ≥4,0 y Mg2+ ≥2,0 mEq/L + ECG QTc seriado al mantener {nm}",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=["ECG QTc seriado", "K+ ≥4,0 y Mg2+ ≥2,0 mEq/L"],
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Vigilar ECG QTc + corregir K+/Mg2+",
                    )
                )

        if opts:
            f.structured_options = opts


def _rollup_status(axis_findings: list[HospitalSafetyFinding], active_triggers: list[str], is_hospital: bool) -> HospitalAxisStatus:
    if any(f.severity == "critical" for f in axis_findings):
        return "critical"
    if any(f.severity == "major" for f in axis_findings):
        return "caution"
    if any(f.severity in ("moderate", "info") for f in axis_findings):
        return "monitor"
    if active_triggers or is_hospital:
        return "clear"
    return "not_triggered"


def evaluate_hospital_safety(
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    interactions: list[InteractionFinding] | None = None,
    anticholinergic_burden: AnticholinergicBurdenSummary | None = None,
    lang: str = "es",
) -> HospitalSafetyAssessment | None:
    """Evaluate 4-axis categorical hospital safety. Returns None in clean outpatient queries with zero organ/metabolic/nutritional flags."""
    if not profile.has_hospital_safety_context or not active_drugs:
        return None

    norm_lang = normalize_lang(lang)
    findings_map: dict[str, HospitalSafetyFinding] = {}

    renal_triggers = _eval_renal_axis(active_drugs, profile, norm_lang, findings_map)
    hepatic_triggers = _eval_hepatic_axis(active_drugs, profile, norm_lang, findings_map)
    metabolic_triggers = _eval_metabolic_axis(active_drugs, profile, norm_lang, findings_map)
    nutr_triggers, do_not_crush_drugs, npo_bridge_drugs = _eval_nutritional_route_axis(
        active_drugs, profile, norm_lang, findings_map
    )

    # Also proactively list oral do_not_crush drugs in inpatient/ICU even before enteral_tube flag is toggled
    if profile.is_hospital_setting and not do_not_crush_drugs:
        do_not_crush_drugs = [
            _drug_name(d, norm_lang)
            for d in active_drugs
            if d.inn_en in ENTERAL_DO_NOT_CRUSH_INNS
        ]

    # Sort deterministically: severity -> axis -> drug
    sorted_findings = sorted(
        findings_map.values(),
        key=lambda f: (_SEV_RANK[f.severity], _AXIS_ORDER[f.axis], f.drug_inn_es or "", f.finding_id),
    )

    # Attach No-SaMD structured conduct options for 1-click Agreed Plan & Posology sync (v2.29.0)
    _attach_structured_options_to_findings(sorted_findings, profile, norm_lang)

    axis_defs: list[tuple[HospitalAxisId, str, list[str]]] = [
        ("renal", _tr(norm_lang, "Renal y Depuración", "Renal & Clearance", "Renal e Depuração"), renal_triggers),
        ("hepatic", _tr(norm_lang, "Hepático y Biliar", "Hepatic & Biliary", "Hepático e Biliar"), hepatic_triggers),
        ("metabolic_electrolyte", _tr(norm_lang, "Metabólico, Electrolitos y QTc", "Metabolic, Electrolytes & QTc", "Metabólico, Eletrólitos e QTc"), metabolic_triggers),
        ("nutritional_route", _tr(norm_lang, "Nutrición, Sonda y Vía", "Nutrition, Tube & Route", "Nutrição, Sonda e Via"), nutr_triggers),
    ]

    axis_cards: list[HospitalAxisSummaryCard] = []
    for axis_id, axis_label, triggers in axis_defs:
        af = [f for f in sorted_findings if f.axis == axis_id]
        st = _rollup_status(af, triggers, profile.is_hospital_setting)
        crit_c = sum(1 for f in af if f.severity == "critical")
        maj_c = sum(1 for f in af if f.severity == "major")
        mod_c = sum(1 for f in af if f.severity == "moderate")
        affected = list(dict.fromkeys([d for f in af for d in (f.involved_drugs_es or ([f.drug_inn_es] if f.drug_inn_es else []))]))[:10]
        mon_cues = list(dict.fromkeys([m for f in af for m in f.monitoring_cues_es]))[:4]
        if crit_c > 0:
            hl = _tr(norm_lang, f"{crit_c} alerta(s) crítica(s) y {maj_c} mayor(es) en {axis_label}.", f"{crit_c} critical and {maj_c} major alert(s) in {axis_label}.", f"{crit_c} alerta(s) crítico(s) e {maj_c} maior(es) em {axis_label}.")
        elif maj_c > 0:
            hl = _tr(norm_lang, f"{maj_c} hallazgo(s) mayor(es) que requieren verificación clínica.", f"{maj_c} major finding(s) requiring clinical verification.", f"{maj_c} achado(s) maior(es) exigindo verificação clínica.")
        elif mod_c > 0:
            hl = _tr(norm_lang, f"{mod_c} punto(s) de vigilancia en este eje.", f"{mod_c} monitoring cue(s) in this axis.", f"{mod_c} ponto(s) de vigilância neste eixo.")
        elif triggers:
            hl = _tr(norm_lang, "Sin hallazgos críticos detectados para los factores marcados.", "No critical alerts detected for selected factors.", "Sem alertas críticos detectados para os fatores marcados.")
        else:
            hl = _tr(norm_lang, "Sin factores activados en este eje (marca chips arriba para evaluar).", "No factors selected on this axis (select chips above to evaluate).", "Sem fatores ativados neste eixo (marque chips acima para avaliar).")

        axis_cards.append(
            HospitalAxisSummaryCard(
                axis=axis_id,
                axis_label_es=axis_label,
                status=st,
                active_triggers=triggers,
                active_trigger_labels_es=[_trigger_label(t, norm_lang) for t in triggers],
                critical_count=crit_c,
                major_count=maj_c,
                moderate_count=mod_c,
                headline_es=hl,
                key_monitoring_es=mon_cues,
                affected_drugs_es=affected,
            )
        )

    crit_total = sum(1 for f in sorted_findings if f.severity == "critical")
    maj_total = sum(1 for f in sorted_findings if f.severity == "major")
    mod_total = sum(1 for f in sorted_findings if f.severity == "moderate")
    overall_st = _rollup_status(
        sorted_findings,
        renal_triggers + hepatic_triggers + metabolic_triggers + nutr_triggers,
        profile.is_hospital_setting,
    )
    priority_mon = list(dict.fromkeys([m for f in sorted_findings if f.severity in ("critical", "major") for m in f.monitoring_cues_es]))[:8]

    setting_lbl = (
        _tr(norm_lang, "UCI / Crítico", "ICU / Critical Care", "UTI / Crítico")
        if profile.care_setting == "icu"
        else (
            _tr(norm_lang, "Hospitalario / Sala", "Hospital Ward", "Hospitalar / Enfermaria")
            if profile.care_setting == "hospital_ward"
            else _tr(norm_lang, "Complejidad orgánica/nutricional", "Organ/Nutritional Complexity", "Complexidade orgânica/nutricional")
        )
    )

    if crit_total > 0 or maj_total > 0:
        hl_clin = _tr(
            norm_lang,
            f"Evaluación 4-Ejes ({setting_lbl} · {len(active_drugs)} fármacos): {crit_total} hallazgo(s) crítico(s) y {maj_total} mayor(es) en Renal, Hepático, Metabólico y Nutrición/Vía.",
            f"4-Axis Evaluation ({setting_lbl} · {len(active_drugs)} drugs): {crit_total} critical and {maj_total} major finding(s) across Renal, Hepatic, Metabolic, and Nutrition/Route.",
            f"Avaliação 4-Eixos ({setting_lbl} · {len(active_drugs)} fármacos): {crit_total} achado(s) crítico(s) e {maj_total} maior(es) em Renal, Hepático, Metabólico e Nutrição/Via.",
        )
        hl_pat = _tr(
            norm_lang,
            f"Revisión hospitalaria prioritaria: se identificaron {crit_total + maj_total} puntos clave para confirmar con el equipo clínico.",
            f"Priority inpatient review: {crit_total + maj_total} key safety checkpoints identified for the clinical team.",
            f"Revisão hospitalar prioritária: {crit_total + maj_total} pontos-chave identificados para a equipe clínica.",
        )
    else:
        hl_clin = _tr(
            norm_lang,
            f"Evaluación 4-Ejes ({setting_lbl} · {len(active_drugs)} fármacos): sin alertas críticas ni mayores para los parámetros categóricos marcados.",
            f"4-Axis Evaluation ({setting_lbl} · {len(active_drugs)} drugs): no critical or major alerts for the selected categorical parameters.",
            f"Avaliação 4-Eixos ({setting_lbl} · {len(active_drugs)} fármacos): sem alertas críticos ou maiores para os parâmetros marcados.",
        )
        hl_pat = _tr(
            norm_lang,
            "Sin alertas hospitalarias mayores detectadas para los parámetros marcados.",
            "No major inpatient alerts detected for the selected parameters.",
            "Sem alertas hospitalares maiores detectados para os parâmetros marcados.",
        )

    return HospitalSafetyAssessment(
        care_setting=profile.care_setting,
        overall_status=overall_st,
        total_findings=len(sorted_findings),
        critical_count=crit_total,
        major_count=maj_total,
        moderate_count=mod_total,
        summary_headline_clinical_es=hl_clin,
        summary_headline_patient_es=hl_pat,
        axis_cards=axis_cards,
        findings=sorted_findings,
        priority_monitoring_cues_es=priority_mon,
        npo_or_route_bridge_drugs_es=npo_bridge_drugs,
        do_not_crush_drugs_es=do_not_crush_drugs,
        no_samd_notice_es=_tr(
            norm_lang,
            "Referencia bibliográfica hospitalaria basada en parámetros categóricos (No-SaMD · 0 % PHI · sin valores numéricos de laboratorio). No sustituye el protocolo institucional, TDM ni el criterio del equipo médico o de farmacia hospitalaria.",
            "Categorical inpatient bibliographic reference (No-SaMD · 0% PHI · zero numeric laboratory values). Does not replace institutional protocols, TDM, or physician/clinical-pharmacist judgment.",
            "Referência bibliográfica hospitalar baseada em parâmetros categóricos (No-SaMD · 0% PHI · sem valores numéricos laboratoriais). Não substitui protocolos institucionais, TDM ou o critério clínico.",
        ),
        last_reviewed_iso="2026-12-22",
    )
