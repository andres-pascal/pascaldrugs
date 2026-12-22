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
    CHILD_PUGH_BC_CONTRA_INNS,
    CHILD_PUGH_C_CONTRA_B_REDUCE_INNS,
    CHILD_PUGH_SPECIFIC_CEILINGS_ES,
    CHOLESTASIS_BILIARY_INNS,
    CRRT_HIGH_CLEARANCE_INNS,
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
    K_SPARING_AGENTS,
    KDIGO_URL,
    LACTIC_AND_METABOLIC_ACIDOSIS_INNS,
    MALNUTRITION_LOW_LEAN_MASS_INNS,
    NPO_ANTIDIABETIC_HOLD_REVIEW_INNS,
    NPO_CRITICAL_BRIDGE_INNS,
    OBESITY_WEIGHT_DOSING_INNS,
    REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS,
    REFEEDING_PHOSPHATE_DEPLETION_TRAPS,
    SGLT2_INHIBITORS,
    SULFONYLUREAS,
    SYSTEMIC_BETA_BLOCKERS,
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
                        clinical_detail_es=_tr(
                            lang,
                            "En lesión renal aguda la creatinina sérica va rezagada respecto a la TFG real; fármacos nefrotóxicos tubulares, cristalúricos o vasoconstrictores aferentes (AINEs/CNI/SRAA/iSGLT2) requieren reevaluación prioritaria.",
                            "In unstable AKI, serum creatinine lags behind true GFR; tubular nephrotoxins, crystal-forming agents, and glomerular hemodynamic modifiers (NSAIDs/CNIs/RAASi/SGLT2i) warrant urgent clinical reassessment.",
                            "Na LRA instável a creatinina acompanha com atraso a TFG real; nefrotóxicos tubulares e modificadores hemodinâmicos (AINEs/CNI/SRAA/iSGLT2) exigem reavaliação prioritária.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede exigir ajuste o pausa temporal mientras el riñón se recupera.",
                            f"{nm} may require temporary adjustment or review while kidney function recovers.",
                            f"{nm} pode exigir ajuste ou revisão temporária enquanto o rim se recupera.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Revisar necesidad diaria, balance hídrico, tendencia de creatinina/diuresis y alternativas menos nefrotóxicas con el equipo clínico.",
                            "Review daily necessity, volume status, creatinine/urine output trends, and less nephrotoxic alternatives with the clinical team.",
                            "Revisar necessidade diária, balanço hídrico, tendência de creatinina/diurese e alternativas menos nefrotóxicas com a equipe clínica.",
                        ),
                        monitoring_cues_es=["Creatinina sérica diaria", "Diuresis horaria y electrolitos"],
                        linked_lab_exam_ids=["egfr_creatinine", "potassium"],
                        source_citation="KDIGO AKI · FDA SPL §5 · AEMPS CIMA §4.4",
                        official_reference_url=KDIGO_URL,
                    ),
                )
            elif inn in AKI_RAPID_ACCUMULATORS:
                sev_acc: HospitalFindingSeverity = "critical" if inn in ("metformin", "cefepime", "dabigatran", "fondaparinux", "baclofen", "meperidine", "digoxin", "lithium", "colchicine", "sotalol") else "major"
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
                        clinical_detail_es=_tr(
                            lang,
                            "Fármaco de eliminación renal predominante o metabolitos activos renales; las fórmulas crónicas de TFGe sobrestiman la depuración durante la fase aguda, con riesgo de neurotoxicidad, acidosis, sangrado o arritmias.",
                            "Predominantly renally cleared drug or active renal metabolites; chronic eGFR equations overestimate clearance during acute decline, raising toxicity risk (neurotoxicity, acidosis, bleeding, arrhythmias).",
                            "Fármaco de eliminação renal predominante ou metabólitos ativos; fórmulas crônicas superestimam a depuração na fase aguda, elevando o risco de toxicidade.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede acumularse rápidamente si el riñón filtra menos de lo habitual.",
                            f"{nm} can build up rapidly when kidney filtration temporarily drops.",
                            f"{nm} pode acumular-se rapidamente quando a filtração renal cai.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Verificar pauta renal dinámica, TDM si aplica o puente con alternativa no renal (p. ej. heparina no fraccionada en lugar de HBPM/fondaparinux).",
                            "Verify dynamic renal dosing, TDM where applicable, or non-renally cleared alternatives (e.g., UFH instead of LMWH/fondaparinux).",
                            "Verificar ajuste renal dinâmico, TDM quando aplicável ou alternativas de eliminação não renal.",
                        ),
                        monitoring_cues_es=["Creatinina y TFG dinámica", "Signos neurológicos / sangrado / TDM"],
                        linked_lab_exam_ids=["egfr_creatinine"],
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
                        clinical_detail_es=_tr(
                            lang,
                            "Fichas técnicas regulatorias señalan contraindicación o toxicidad grave en diálisis (p. ej. encefalopatía por baclofeno/aluminio de sucralfato, acidosis láctica por metformina, acumulación de ciclodextrina SBECD en voriconazol IV o sangrado por dabigatrán/fondaparinux).",
                            "Official labeling notes contraindication or severe ESRD toxicity (e.g., baclofen/sucralfate neurotoxicity, metformin lactic acidosis, IV voriconazole SBECD vehicle accumulation, or dabigatran/fondaparinux bleeding).",
                            "Bulas oficiais indicam contraindicação ou toxicidade grave na diálise (encefalopatia, acidose láctica, acúmulo de veículo SBECD ou sangramento).",
                        ),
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
                        linked_lab_exam_ids=["egfr_creatinine", "potassium"],
                        source_citation="FDA SPL §4/§5 · AEMPS CIMA §4.2 · EMA EPAR",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in HD_DIALYZABLE_POST_DOSE_INNS and profile.renal_context == "hemodialysis":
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
                        monitoring_cues_es=["Horario relativo a sesión de HD", "TDM si antimicrobiano/antiepiléptico"],
                        linked_lab_exam_ids=["egfr_creatinine"],
                        source_citation="FDA SPL §2/§12.3 · AEMPS CIMA §4.2",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )
            elif inn in HD_NON_DIALYZABLE_INNS and inn in NARROW_THERAPEUTIC_INDEX_NOTES_ES and profile.renal_context == "hemodialysis":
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
                            "Evitar suplementación post-HD y reforzar TDM o vigilancia de toxicidad según rango terapéutico.",
                            "Avoid post-HD supplementation and maintain TDM/toxicity monitoring.",
                            "Evitar suplementação pós-HD e manter TDM/vigilância de toxicidade.",
                        ),
                        monitoring_cues_es=["Niveles séricos TDM según fármaco"],
                        linked_lab_exam_ids=["egfr_creatinine"],
                        source_citation="FDA SPL §12.3 · EMA EPAR",
                        official_reference_url=EMA_EPAR_URL,
                    ),
                )

        # 3. CRRT (UCI)
        if profile.renal_context == "crrt" and inn in CRRT_HIGH_CLEARANCE_INNS:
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
                    clinical_detail_es=_tr(
                        lang,
                        "Flujos de efluente estándar en TRRC/CRRT (20–35 mL/kg/h) depuran solutos hidrofílicos de baja unión proteica de forma equivalente a ClCr ~25–50 mL/min; aplicar dosis de hemodiálisis intermitente conlleva riesgo de fracaso antimicrobiano en shock séptico o crisis convulsivas.",
                        "Standard CRRT effluent rates (20–35 mL/kg/h) clear hydrophilic low-protein-bound solutes similarly to CrCl ~25–50 mL/min; applying anuric/IHD regimens risks antimicrobial failure in septic shock or breakthrough seizures.",
                        "Taxas padrão de efluente em CRRT (20–35 mL/kg/h) depuram solutos hidrofílicos de modo equivalente a ClCr ~25–50 mL/min; doses anúricas/HD elevam risco de falha terapêutica.",
                    ),
                    patient_summary_es=_tr(
                        lang,
                        f"La terapia renal continua en UCI requiere protocolo de dosis específico para {nm}.",
                        f"Continuous ICU kidney therapy requires dedicated CRRT dosing protocols for {nm}.",
                        f"A terapia renal contínua em UTI requer protocolo específico de dose para {nm}.",
                    ),
                    action_cue_es=_tr(
                        lang,
                        "Verificar dosis de carga completa, ajuste según tasa de efluente/modalidad CRRT y TDM precoz (vancomicina/aminoglucósidos/betalactámicos) con farmacia clínica UCI.",
                        "Verify full loading dose, effluent-rate-adjusted maintenance, and early TDM with ICU clinical pharmacy.",
                        "Verificar dose de ataque completa, ajuste pela taxa de efluente e TDM precoce com farmácia clínica de UTI.",
                    ),
                    monitoring_cues_es=["Tasa de efluente CRRT (mL/kg/h)", "TDM precoz / función renal residual"],
                    linked_lab_exam_ids=["egfr_creatinine"],
                    source_citation="KDIGO AKI · Surviving Sepsis · EMA EPAR",
                    official_reference_url=KDIGO_URL,
                ),
            )

        # 4. Augmented Renal Clearance (ARC, ICU GFR >130 mL/min)
        if profile.renal_context == "arc_hyperfiltration" and inn in ARC_UNDERDOSING_RISK_INNS:
            is_edox = inn == "edoxaban"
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
                    clinical_detail_es=_tr(
                        lang,
                        "En edoxabán (FA no valvular), ficha técnica FDA incluye advertencia en recuadro por menor eficacia y mayor riesgo de ACV isquémico con ClCr >95 mL/min."
                        if is_edox
                        else "La hiperfiltración renal (ClCr >130 mL/min en sepsis, trauma, quemados o neuro-UCI) acorta la semivida y reduce %fT>MIC / AUC, exponiendo a fracaso terapéutico o crisis convulsivas.",
                        "Edoxaban carries an FDA Boxed Warning for reduced efficacy and increased ischemic stroke risk in NVAF patients with CrCl >95 mL/min."
                        if is_edox
                        else "Augmented renal clearance (CrCl >130 mL/min in sepsis, trauma, burns, or neuro-ICU) accelerates elimination, reducing %fT>MIC or AUC and risking treatment failure.",
                        "Edoxabana possui alerta em caixa da FDA por menor eficácia e maior risco de AVC isquêmico com ClCr >95 mL/min."
                        if is_edox
                        else "A hiperfiltração renal (ClCr >130 mL/min em sepse, trauma ou neuro-UTI) acelera a eliminação e reduz %fT>MIC ou AUC, com risco de falha terapêutica.",
                    ),
                    patient_summary_es=_tr(
                        lang,
                        f"El riñón hiperactivo en hospitalización puede eliminar {nm} demasiado rápido.",
                        f"Hyperactive kidney filtration can clear {nm} faster than expected.",
                        f"A hiperfiltração renal pode eliminar {nm} rápido demais.",
                    ),
                    action_cue_es=_tr(
                        lang,
                        "Valorar anticoagulante alternativo sin restricción en ClCr elevado."
                        if is_edox
                        else "Considerar perfusión extendida/continua en betalactámicos, rango superior autorizado o TDM precoz (vancomicina/anti-Xa/levetiracetam) con equipo UCI.",
                        "Consider an alternative anticoagulant without high-CrCl restriction."
                        if is_edox
                        else "Consider extended/continuous beta-lactam infusions, upper-range labeled dosing, or early TDM (vancomycin/anti-Xa/levetiracetam) with ICU pharmacy.",
                        "Avaliar anticoagulante alternativo sem restrição para ClCr elevado."
                        if is_edox
                        else "Considerar infusão estendida/contínua de betalactâmicos, limite superior em bula ou TDM precoce com equipe de UTI.",
                    ),
                    monitoring_cues_es=["Aclaramiento medido / TDM precoz (vancomicina, anti-Xa, betalactámicos)"],
                    linked_lab_exam_ids=["egfr_creatinine"],
                    source_citation="FDA SPL · Surviving Sepsis · EMA EPAR",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # 5. Baseline CKD (moderate_ckd / severe_ckd) when renal_context is none
        if profile.renal_context == "none" and profile.has_known_ckd:
            spec = POSOLOGY_CURATED_TIER1.get(inn)
            stratum_ckd_rule = next(
                (r for r in STRATUM_RULES_BY_INN.get(inn, []) if r.stratum_key == profile.renal_status),
                None,
            )
            r_alert = RENAL_ALERTS_ES.get(inn, {}).get(profile.renal_status)
            is_contra = bool(
                (spec and spec.renal_contra_severe_ckd and profile.renal_status == "severe_ckd")
                or (stratum_ckd_rule and stratum_ckd_rule.is_contraindicated)
            )
            cap_val = (
                spec.renal_max_daily_severe_ckd
                if (spec and profile.renal_status == "severe_ckd")
                else (spec.renal_max_daily_moderate_ckd if spec else None)
            )
            if cap_val is None and stratum_ckd_rule and stratum_ckd_rule.max_daily_dose is not None:
                cap_val = stratum_ckd_rule.max_daily_dose
            if is_contra or r_alert or cap_val is not None or stratum_ckd_rule is not None:
                detail = (
                    (stratum_ckd_rule.contra_or_cap_reason_es if stratum_ckd_rule else None)
                    or r_alert
                    or (
                        f"Tope renal de referencia en ficha técnica: ≤{cap_val:g} {spec.canonical_unit}/día."
                        if (cap_val is not None and spec)
                        else "Requiere verificación de ajuste renal según ficha técnica oficial."
                    )
                )
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:renal:ckd:{inn}",
                        axis="renal",
                        severity="critical" if is_contra else ("major" if profile.renal_status == "severe_ckd" else "moderate"),
                        trigger_flags=[profile.renal_status],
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
                        monitoring_cues_es=["Creatinina sérica y TFGe", "Potasio si fármaco SRAA/ARM"],
                        linked_lab_exam_ids=["egfr_creatinine"],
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
                        clinical_detail_es=_tr(
                            lang,
                            "En cirrosis descompensada (Child-Pugh B/C), las guías EASL/AASLD y fichas técnicas advierten contraindicación o riesgo severo de síndrome hepatorrenal (AINEs), sangrado variceal/coagulopatía, DILI fulminante o acidosis láctica.",
                            "In decompensated cirrhosis (Child-Pugh B/C), EASL/AASLD guidance and product labels warn of contraindication or severe risks (HRS-AKI with NSAIDs, variceal/coagulopathy bleeding, DILI decompensation, or lactic acidosis).",
                            "Na cirrose descompensada (Child-Pugh B/C), diretrizes EASL/AASLD e bulas alertam para contraindicação ou risco grave de síndrome hepatorrenal, sangramento ou DILI.",
                        ),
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
                        linked_lab_exam_ids=["liver_panel", "inr"],
                        source_citation="FDA SPL §4/§5 · EMA EPAR · EASL/AASLD",
                        official_reference_url=EASL_URL,
                    ),
                )
            elif inn in CHILD_PUGH_C_CONTRA_B_REDUCE_INNS:
                ceiling_note = CHILD_PUGH_SPECIFIC_CEILINGS_ES.get(inn)
                sev_h: HospitalFindingSeverity = "critical" if cp == "child_c" else "major"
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
                        action_cue_es=_tr(
                            lang,
                            "Corroborar techo hepático específico en ficha técnica y vigilar signos de acumulación/sedación.",
                            "Verify specific hepatic ceiling in official labeling and monitor for accumulation/sedation.",
                            "Confirmar limite hepático específico na bula oficial e monitorar sinais de acúmulo.",
                        ),
                        monitoring_cues_es=["Perfil hepático (AST/ALT/Bilirrubina)", "INR y estado mental"],
                        linked_lab_exam_ids=["liver_panel", "inr"],
                        source_citation="FDA SPL §2/§8.6 · AEMPS CIMA §4.2 · EASL",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

            if inn in HEPATIC_ENCEPHALOPATHY_PRECIPITANTS:
                he_drugs.append((inn, nm))

        # Cholestasis / Acute liver injury
        elif cp == "acute_cholestatic":
            if inn in CHOLESTASIS_BILIARY_INNS:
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
                        clinical_detail_es=_tr(
                            lang,
                            "En ictericia obstructiva, colestasis o lesión hepática aguda puede acumularse marcadamente (p. ej. telmisartán, quimioterapia ajustada por bilirrubina) o agravar colestasis/DILI.",
                            "In obstructive jaundice, cholestasis, or acute liver injury, biliary-cleared drugs accumulate markedly or amplify cholestatic DILI.",
                            "Na icterícia obstrutiva ou colestase, fármacos de excreção biliar acumulam-se marcadamente ou agravam colestase/DILI.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} se elimina por la bilis o exige vigilancia cuando hay colestasis/ictericia.",
                            f"{nm} clears via bile or requires caution during cholestasis/jaundice.",
                            f"{nm} tem eliminação biliar ou exige cautela na colestase/icterícia.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Verificar bilirrubina/fosfatasa alcalina/GGT y valorar ajuste o alternativa no biliar según ficha técnica.",
                            "Check bilirubin/ALP/GGT and evaluate non-biliary alternatives or SmPC bilirubin-stratified adjustments.",
                            "Avaliar bilirrubina/FA/GGT e considerar ajustes ou alternativas não biliares conforme bula.",
                        ),
                        monitoring_cues_es=["Bilirrubina total/directa, FA, GGT, AST/ALT"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="FDA SPL §5/§8.6 · EMA EPAR · EASL",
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
                    "Sedantes GABAérgicos (benzodiacepinas/Z), opioides (sedación + estreñimiento), anticolinérgicos, diuréticos hipokalemiantes e IBP innecesarios son desencadenantes frecuentes de encefalopatía hepática y PBE en cirrosis descompensada (EASL/AASLD).",
                    "GABAergic sedatives, opioids (sedation + constipation), anticholinergics, K+-depleting diuretics, and unnecessary chronic PPIs commonly precipitate hepatic encephalopathy and SBP in decompensated cirrhosis (EASL/AASLD).",
                    "Sedativos GABAérgicos, opioides, anticolinérgicos, diuréticos depletores de K+ e IBPs desnecessários precipitam encefalopatia hepática na cirrose descompensada (EASL/AASLD).",
                ),
                patient_summary_es=_tr(
                    lang,
                    "Estos medicamentos pueden aumentar la somnolencia o confusión cuando el hígado está debilitado.",
                    "These medicines can increase drowsiness or confusion when liver function is impaired.",
                    "Estes medicamentos podem aumentar sonolência ou confusão quando o fígado está enfraquecido.",
                ),
                action_cue_es=_tr(
                    lang,
                    "Revisar deprescripción o reducción de sedantes/IBP no indicados, asegurar tránsito intestinal (lactulosa si indicado) y vigilar K+ y estado neurológico.",
                    "Review deprescribing or reduction of unnecessary sedatives/PPIs, maintain bowel transit, and monitor K+ and mental status.",
                    "Avaliar desprescrição de sedativos/IBPs sem indicação, manter trânsito intestinal e monitorar K+ e estado mental.",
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
                involved_drugs_es=qtc_names[:8],
                involved_drugs_en=[d.inn_en for d in qtc_drugs[:8]],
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
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypok:{inn}",
                    axis="metabolic_electrolyte",
                    severity="major" if inn in ("furosemide", "torasemide", "bumetanide", "amphotericin b", "insulin", "insulin regular") else "moderate",
                    trigger_flags=["hypokalemia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hypokalemia_aggravation",
                    title_es=_tr(lang, f"{nm}: favorece pérdida o desplazamiento intracelular de potasio", f"{nm}: promotes potassium loss or intracellular shift", f"{nm}: favorece perda ou deslocamento intracelular de potássio"),
                    clinical_detail_es=_tr(lang, "Puede profundizar la hipokalemia existente y potenciar arritmias cardíacas o debilidad neuromuscular.", "May deepen existing hypokalemia and precipitate arrhythmias or neuromuscular weakness.", "Pode agravar a hipocalemia existente e precipitar arritmias."),
                    patient_summary_es=_tr(lang, f"{nm} puede bajar aún más el potasio en sangre.", f"{nm} may lower blood potassium further.", f"{nm} pode reduzir ainda mais o potássio no sangue."),
                    action_cue_es=_tr(lang, "Controlar K+ y Mg2+ seriados y coordinar reposición electrolítica.", "Monitor serial K+/Mg2+ and coordinate electrolyte repletion.", "Monitorar K+ e Mg2+ seriados e coordenar reposição eletrolítica."),
                    monitoring_cues_es=["Potasio (K+) y Magnesio (Mg2+)"],
                    linked_lab_exam_ids=["potassium"],
                    source_citation="FDA SPL §5 · AEMPS CIMA §4.4",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hypomagnesemia inducers
        if "hypomagnesemia" in flags and inn in HYPOMAGNESEMIA_INDUCERS:
            _add_finding(
                findings,
                HospitalSafetyFinding(
                    finding_id=f"hosp:metabolic:hypomg:{inn}",
                    axis="metabolic_electrolyte",
                    severity="major" if inn in ("amphotericin b", "cisplatin", "tacrolimus", "cyclosporine", "gentamicin", "amikacin") else "moderate",
                    trigger_flags=["hypomagnesemia"],
                    drug_inn_en=inn,
                    drug_inn_es=nm,
                    involved_drugs_es=[nm],
                    mechanism_code="hypomagnesemia_aggravation",
                    title_es=_tr(lang, f"{nm}: depletor de magnesio (riesgo de hipokalemia refractaria y QTc)", f"{nm}: magnesium-depleting agent (refractory hypokalemia & QTc risk)", f"{nm}: depletor de magnésio (risco de hipocalemia refratária e QTc)"),
                    clinical_detail_es=_tr(lang, "Incrementa la pérdida renal o reduce la absorción intestinal de magnesio (incluyendo IBP en uso prolongado según alerta FDA); la hipomagnesemia impide corregir hipokalemia y facilita Torsades.", "Increases renal Mg2+ wasting or impairs absorption (including chronic PPIs per FDA safety communication); hypomagnesemia sustains refractory hypokalemia and Torsades risk.", "Aumenta a perda renal ou reduz absorção intestinal de magnésio, sustentando hipocalemia refratária e risco de Torsades."),
                    patient_summary_es=_tr(lang, f"{nm} puede disminuir los niveles de magnesio en sangre.", f"{nm} can reduce blood magnesium levels.", f"{nm} pode diminuir os níveis de magnésio no sangue."),
                    action_cue_es=_tr(lang, "Monitorizar Mg2+ sérico, reponer magnesio y revisar indicación de IBP si no es esencial.", "Monitor serum Mg2+, replete magnesium, and reassess non-essential PPI use.", "Monitorar Mg2+ sérico, repor magnésio e revisar indicação de IBP."),
                    monitoring_cues_es=["Magnesio (Mg2+) y Potasio (K+)"],
                    linked_lab_exam_ids=["potassium", "micronutrients_b12_mg_ferritin"],
                    source_citation="FDA Safety Communication · AEMPS CIMA §4.4",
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
                    clinical_detail_es=_tr(lang, "Fármacos bloqueadores SRAA, antagonistas mineralocorticoides, trimetoprima (bloqueo ENaC), heparinas (supresión aldosterona tras ≥3–5 d), CNI, AINEs y sales de K+ potencian hiperkalemia con riesgo de arritmia/paro cardíaco.", "RAAS blockers, MRAs, trimethoprim (ENaC block), heparins (aldosterone suppression), CNIs, NSAIDs, and K+ salts compound hyperkalemia and arrhythmia risk.", "Bloqueadores SRAA, ARM, trimetoprima, heparinas, CNI, AINEs e sais de K+ agravam hipercalemia com risco arrítmico."),
                    patient_summary_es=_tr(lang, f"{nm} puede subir peligrosamente el potasio en sangre.", f"{nm} can raise blood potassium to unsafe levels.", f"{nm} pode elevar perigosamente o potássio no sangue."),
                    action_cue_es=_tr(lang, "Evaluar pausa temporal o ajuste, realizar ECG si hiperkalemia significativa y controlar K+ sérico seriado.", "Evaluate temporary hold/adjustment, ECG if significant hyperkalemia, and serial serum K+.", "Avaliar pausa temporária ou ajuste, ECG e controle seriado de K+ sérico."),
                    monitoring_cues_es=["Potasio (K+) sérico seriado", "ECG si sospecha hiperkalemia moderada-grave"],
                    linked_lab_exam_ids=["potassium", "qtc_ecg"],
                    source_citation="FDA SPL §5 · KDIGO · AEMPS CIMA §4.4",
                    official_reference_url=KDIGO_URL,
                ),
            )

        # Hyponatremia / SIADH triggers
        if "hyponatremia" in flags and inn in HYPONATREMIA_SIADH_TRIGGERS:
            sev_na: HospitalFindingSeverity = "critical" if inn in ("desmopressin", "vasopressin", "terlipressin", "oxytocin", "hydrochlorothiazide", "chlorthalidone", "indapamide", "oxcarbazepine", "carbamazepine") else "major"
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
                    clinical_detail_es=_tr(lang, "Las tiazidas, análogos de ADH, oxcarbazepina/carbamazepina, ISRS/IRSN, antipsicóticos y ciertos antineoplásicos inducen retención de agua libre o SIADH con riesgo de confusión, caídas y convulsiones.", "Thiazides, ADH analogues, oxcarbazepine/carbamazepine, SSRIs/SNRIs, antipsychotics, and select antineoplastics cause free-water retention or SIADH risking confusion, falls, and seizures.", "Tiazídicos, análogos de ADH, oxcarbazepina/carbamazepina, ISRS/IRSN e antipsicóticos induzem SIADH com risco de confusão e convulsões."),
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
                    clinical_detail_es=_tr(
                        lang,
                        "Los inhibidores SGLT2 pueden precipitar cetoacidosis diabética incluso con glucemias <250 mg/dL en sepsis, cirugía, ayuno o deshidratación (FDA SPL §5 · ADA/EASD).",
                        "SGLT2 inhibitors can trigger life-threatening diabetic ketoacidosis even at glucose <250 mg/dL during acute illness, sepsis, fasting, or surgery (FDA SPL §5 · ADA/EASD).",
                        "Inibidores SGLT2 podem desencadear CAD mesmo com glicemia <250 mg/dL durante doença aguda, sepse, jejum ou cirurgia.",
                    )
                    if is_sglt2
                    else _tr(
                        lang,
                        "Corticoides sistémicos, antipsicóticos atípicos, CNI, inhibidores checkpoint (DM1 autoinmune fulminante) y alpelisib elevan la glucemia o precipitan CAD; metformina se pausa ante inestabilidad/CAD.",
                        "Systemic corticosteroids, atypical antipsychotics, CNIs, checkpoint inhibitors (autoimmune T1DM), and alpelisib destabilize glycemia; metformin is held in unstable DKA.",
                        "Corticoides sistêmicos, antipsicóticos atípicos, CNI e inibidores de checkpoint elevam a glicemia ou precipitam CAD; metformina é pausada na CAD instável.",
                    ),
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} exige vigilancia estrecha del azúcar y cetonas durante la hospitalización.",
                        f"{nm} requires close blood sugar and ketone monitoring during hospitalization.",
                        f"{nm} exige vigilância estreita de glicemia e cetonas na hospitalização.",
                    ),
                    action_cue_es=_tr(
                        lang,
                        "Evaluar pausa hospitalaria de iSGLT2/metformina según protocolo ADA/EASD y monitorizar cetonemia/pH + glucemia capilar.",
                        "Evaluate inpatient SGLT2i/metformin hold per ADA/EASD guidance and monitor ketones/pH + capillary glucose.",
                        "Avaliar pausa hospitalar de iSGLT2/metformina conforme ADA/EASD e monitorar cetonas/pH + glicemia capilar.",
                    ),
                    monitoring_cues_es=["Glucemia capilar seriada", "Cetonemia / pH / bicarbonato si iSGLT2 o síntomas"],
                    linked_lab_exam_ids=["hba1c"],
                    source_citation="FDA SPL §5 · ADA/EASD Inpatient Glycemia",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Hypoglycemia risk & adrenergic masking
        if "hypoglycemia_risk" in flags and inn in HYPOGLYCEMIA_AND_MASKING_INNS:
            is_bb = inn in SYSTEMIC_BETA_BLOCKERS
            sev_hypo: HospitalFindingSeverity = "critical" if inn in (INSULINS | SULFONYLUREAS) else "major"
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
                    clinical_detail_es=_tr(
                        lang,
                        "Los betabloqueantes (en especial no selectivos) atenúan palpitaciones/temblor y bloquean la glucogenólisis hepática beta-2 (suele persistir sudoración fría).",
                        "Beta-blockers (especially non-selective agents) blunt tachycardia/tremor and impair hepatic beta-2 glycogenolysis (diaphoresis usually persists).",
                        "Betabloqueadores atenuam taquicardia/tremor e reduzem a glicogenólise hepática beta-2 (sudorese fria costuma persistir).",
                    )
                    if is_bb
                    else _tr(
                        lang,
                        "Insulinas, sulfonilureas (sobre todo glibenclamida/glimepirida en ERC/ayuno), repaglinida y fluoroquinolonas (alerta FDA) pueden producir hipoglucemia grave y prolongada.",
                        "Insulins, sulfonylureas (notably glibenclamide/glimepiride in CKD/fasting), repaglinide, and fluoroquinolones (FDA safety alert) can trigger severe prolonged hypoglycemia.",
                        "Insulinas, sulfonilureias, repaglinida e fluoroquinolonas podem provocar hipoglicemia grave e prolongada.",
                    ),
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} requiere vigilancia frecuente del azúcar en sangre para evitar bajadas bruscas.",
                        f"{nm} requires frequent blood sugar checks to avoid sudden drops.",
                        f"{nm} requer controles frequentes de glicemia para evitar quedas bruscas.",
                    ),
                    action_cue_es=_tr(
                        lang,
                        "Intensificar control de glucemia capilar, revisar pausa de sulfonilureas en hospitalización y verificar protocolo de rescate glucémico.",
                        "Increase capillary glucose checks, review holding sulfonylureas during hospitalization, and keep hypoglycemia rescue ready.",
                        "Intensificar glicemia capilar, revisar pausa de sulfonilureias na internação e manter protocolo de resgate.",
                    ),
                    monitoring_cues_es=["Glucemia capilar antes de comidas / cada 4–6 h si NPO"],
                    linked_lab_exam_ids=["hba1c"],
                    source_citation="FDA SPL §5 · ADA Inpatient Care",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Metabolic / Lactic acidosis
        if "metabolic_acidosis" in flags and inn in LACTIC_AND_METABOLIC_ACIDOSIS_INNS:
            is_crit_ac = inn in ({"metformin", "linezolid", "propofol"} | SGLT2_INHIBITORS)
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
                    title_es=_tr(
                        lang,
                        f"{nm}: riesgo crítico de acidosis láctica / PRIS / acidosis metabólica",
                        f"{nm}: critical risk of lactic acidosis / PRIS / metabolic acidosis",
                        f"{nm}: risco crítico de acidose láctica / PRIS / acidose metabólica",
                    ),
                    clinical_detail_es=_tr(
                        lang,
                        "Metformina está contraindicada en acidosis metabólica/hipoperfusión; propofol en infusión prolongada/altas dosis puede causar PRIS (acidosis láctica + CK + hiperkalemia); linezolid y NRTIs inducen toxicidad mitocondrial; iSGLT2 riesgo de CAD euglucémica; acetazolamida/topiramato generan acidosis hiperclorémica.",
                        "Metformin is contraindicated in metabolic acidosis/hypoperfusion; prolonged high-dose propofol risks PRIS; linezolid and NRTIs cause mitochondrial lactic acidosis; SGLT2i risk euglycemic DKA; acetazolamide/topiramate cause NAGMA.",
                        "Metformina é contraindicada na acidose metabólica; propofol traz risco de PRIS; linezolida e ITRN causam toxicidade mitocondrial; iSGLT2 risco de CAD euglicêmica.",
                    ),
                    patient_summary_es=_tr(
                        lang,
                        f"{nm} exige revisión urgente cuando existe acidosis o lactato elevado.",
                        f"{nm} requires urgent review when metabolic acidosis or high lactate is present.",
                        f"{nm} exige revisão urgente na presença de acidose metabólica ou lactato elevado.",
                    ),
                    action_cue_es=_tr(
                        lang,
                        "Evaluar suspensión/relevo inmediato de metformina/iSGLT2/propofol sospechoso y monitorizar lactato, pH, bicarbonato y CK.",
                        "Evaluate immediate hold/replacement of metformin/SGLT2i/suspect propofol and monitor lactate, pH, bicarbonate, and CK.",
                        "Avaliar suspensão/substituição imediata de metformina/iSGLT2/propofol suspeito e monitorar lactato, pH, bicarbonato e CK.",
                    ),
                    monitoring_cues_es=["Lactato arterial y gasometría (pH / HCO3-)", "CK y potasio si propofol"],
                    linked_lab_exam_ids=["cpk", "potassium"],
                    source_citation="FDA SPL Boxed/§5 · AEMPS CIMA §4.3/§4.4",
                    official_reference_url=FDA_DAILYMED_URL,
                ),
            )

        # Severe Obesity weight-dosing cautions
        if "obesity_severe" in flags and inn in OBESITY_WEIGHT_DOSING_INNS:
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
                    clinical_detail_es=_tr(lang, "En IMC ≥35–40 kg/m² o >120 kg, dosificar hidrofílicos por peso total eleva toxicidad (aciclovir, aminoglucósidos, digoxina), mientras pautas fijas arriesgan subdosificación (cefazolina 3 g, enoxaparina/anti-Xa, dabigatrán/edoxabán según guías ISTH).", "At BMI ≥35–40 kg/m² or >120 kg, TBW dosing of hydrophilic agents risks toxicity (acyclovir, aminoglycosides, digoxin), while fixed caps risk underdosing (cefazolin, LMWH/anti-Xa, dabigatran/edoxaban per ISTH).", "Em IMC ≥35–40 ou >120 kg, peso real em hidrofílicos eleva toxicidade, enquanto doses fixas arriscam subdosagem (cefazolina, HBPM/anti-Xa, DOACs segundo ISTH)."),
                    patient_summary_es=_tr(lang, f"La dosis hospitalaria de {nm} requiere verificar el cálculo ajustado al peso.", f"Inpatient dosing of {nm} requires weight-adjusted verification.", f"A dose hospitalar de {nm} requer verificação ajustada ao peso."),
                    action_cue_es=_tr(lang, "Verificar escalar de peso (peso ideal/ajustado vs real) y considerar TDM (vancomicina AUC, anti-Xa) con farmacia hospitalaria.", "Verify weight scalar (IBW/AdjBW vs TBW) and consider TDM (vancomycin AUC, anti-Xa) with hospital pharmacy.", "Verificar peso ideal/ajustado vs real e considerar TDM (vancomicina AUC, anti-Xa) com farmácia hospitalar."),
                    monitoring_cues_es=["TDM (vancomicina AUC, anti-Xa, aminoglucósidos) si aplica"],
                    linked_lab_exam_ids=["egfr_creatinine"],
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
                        clinical_detail_es=_tr(
                            lang,
                            "En hipoalbuminemia, los niveles séricos TOTALES de fenitoína/valproato pueden parecer normales o bajos mientras la fracción libre neurotóxica está elevada; solicitar niveles libres o corregir con cautela (FDA SPL · ESPEN)."
                            if is_free_tdm
                            else "Alta unión a albúmina (>90 %): la hipoalbuminemia eleva la fracción libre farmacológicamente activa, potenciando sangrado (AVK), sedación/hipotensión profunda (midazolam/propofol/dexmedetomidina) o nefro/neurotoxicidad (CNI/micofenolato).",
                            "In hypoalbuminemia, TOTAL serum phenytoin/valproate concentrations can appear falsely normal/low while active unbound drug is toxic; reference free drug levels (FDA SPL · ESPEN)."
                            if is_free_tdm
                            else "High albumin binding (>90%): hypoalbuminemia elevates active unbound fraction, amplifying bleeding (VKAs), deep ICU sedation/hypotension, or CNI/MPA toxicity.",
                            "Na hipoalbuminemia, níveis TOTAIS de fenitoína/valproato podem parecer normais enquanto a fração livre está tóxica; referenciar níveis livres."
                            if is_free_tdm
                            else "Alta ligação à albumina (>90%): a hipoalbuminemia eleva a fração livre ativa, potencializando sangramento, sedação ou toxicidade.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"Con albúmina baja o desnutrición, {nm} circula en mayor proporción activa y exige vigilancia estrecha.",
                            f"With low albumin or malnutrition, more active {nm} circulates freely, requiring closer monitoring.",
                            f"Com albumina baixa ou desnutrição, há maior fração ativa de {nm}, exigindo vigilância estreita.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Referenciar concentración libre (fenitoína/valproato), INR más frecuente (AVK) o titulación conservadora.",
                            "Reference free drug concentrations (phenytoin/valproate), closer INR checks (VKAs), or conservative titration.",
                            "Referenciar concentração livre (fenitoína/valproato), INR frequente (AVK) ou titulação conservadora.",
                        ),
                        monitoring_cues_es=["Nivel libre TDM (fenitoína/valproato)" if is_free_tdm else "Albúmina y vigilancia de toxicidad / INR"],
                        linked_lab_exam_ids=["asm_levels_tdm"] if is_free_tdm else (["inr"] if inn in VKAS else ["liver_panel"]),
                        source_citation="FDA SPL §12.3 · AEMPS CIMA · ASPEN/ESPEN",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in HYPOALBUMINEMIA_CLEARANCE_OR_DIURETIC_LOSS_INNS:
                is_loop = inn in ("furosemide", "bumetanide", "torasemide")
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
                        clinical_detail_es=_tr(
                            lang,
                            "Los diuréticos de asa dependen de la unión a albúmina para ser secretados en el túbulo proximal vía OAT1/OAT3; en hipoalbuminemia severa disminuye su llegada al asa de Henle.",
                            "Loop diuretics rely on albumin binding for proximal tubular OAT1/OAT3 secretion; severe hypoalbuminemia impairs delivery to the loop of Henle.",
                            "Diuréticos de alça dependem da albumina para secreção tubular proximal; hipoalbuminemia grave reduz resposta diurética.",
                        )
                        if is_loop
                        else _tr(
                            lang,
                            "Antimicrobianos con alta unión a albúmina (ceftriaxona, ertapenem, daptomicina) aumentan su fracción libre en hipoalbuminemia, elevando Vd y aclaramiento renal/CRRT con menor %fT>MIC.",
                            "Highly albumin-bound antimicrobials (ceftriaxone, ertapenem, daptomycin) exhibit higher unbound fraction in hypoalbuminemia, raising Vd/clearance and shortening %fT>MIC.",
                            "Antimicrobianos de alta ligação à albumina têm maior depuração da fração livre na hipoalbuminemia, reduzindo %fT>MIC.",
                        ),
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
                        linked_lab_exam_ids=["egfr_creatinine"],
                        source_citation="FDA SPL §12.3 · Surviving Sepsis · ESPEN",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            elif inn in MALNUTRITION_LOW_LEAN_MASS_INNS:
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
                        clinical_detail_es=_tr(
                            lang,
                            "En desnutrición/sarcopenia disminuyen las reservas hepáticas de glutatión (paracetamol: techo ≤2 g/día), folato (metotrexato) y volumen muscular de distribución (digoxina: mayor riesgo de toxicidad).",
                            "Malnutrition and sarcopenia deplete hepatic glutathione (acetaminophen ceiling ≤2 g/day), folate (methotrexate), and skeletal-muscle Vd (digoxin toxicity risk).",
                            "Desnutrição e sarcopenia reduzem reservas de glutationa (paracetamol ≤2 g/dia), folato e massa muscular (digoxina).",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"El bajo peso o desnutrición requiere vigilar la dosis máxima de {nm}.",
                            f"Low weight or malnutrition calls for careful dose review of {nm}.",
                            f"Baixo peso ou desnutrição exige atenção à dose máxima de {nm}.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Verificar techo reducido en desnutrición (paracetamol ≤2 g/día) y soporte nutricional/folato según caso.",
                            "Verify reduced ceiling in malnutrition (acetaminophen ≤2 g/day) and monitor closely.",
                            "Verificar limite reduzido na desnutrição (paracetamol ≤2 g/dia) e monitorar de perto.",
                        ),
                        monitoring_cues_es=["Peso corporal / perfil hepático / digoxinemia si aplica"],
                        linked_lab_exam_ids=["digoxin_level"] if inn == "digoxin" else ["liver_panel"],
                        source_citation="FDA SPL §2/§5 · AEMPS CIMA · ESPEN",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )

        # 2. Enteral Tube Feeding (SNG / PEG)
        if "enteral_tube_sng_peg" in flags:
            if inn in ENTERAL_DO_NOT_CRUSH_INNS:
                do_not_crush_list.append(nm)
                is_t1_dnc = inn in TIER1_CRITICAL_DNC_INNS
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
                        clinical_detail_es=_tr(
                            lang,
                            "Formulación de liberación modificada, cubierta entérica, cáustica, sublingual o citotóxica/teratógena (p. ej. abrir cápsulas de dabigatrán aumenta +75 % la biodisponibilidad con riesgo de hemorragia grave; triturar LP causa liberación masiva).",
                            "Modified-release, enteric-coated, caustic, sublingual, or hazardous cytotoxic/teratogenic dosage form (e.g., opening dabigatran capsules increases bioavailability +75% risking major hemorrhage; crushing ER causes dose dumping).",
                            "Formulação de liberação modificada, revestimento entérico ou citotóxica/teratogênica (abrir dabigatrana eleva biodisponibilidade em +75%; triturar LP gera liberação imediata tóxica).",
                        ),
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
                        route_tube_status="avoid_enteral_needs_iv_bridge" if is_biphos else "hold_feed_or_separate",
                        title_es=_tr(
                            lang,
                            f"{nm}: EVITAR vía sonda (ulceración esofágica/gástrica y absorción <1 %)"
                            if is_biphos
                            else f"{nm}: requiere PAUSA de nutrición enteral (1–2 h antes y después) + lavado",
                            f"{nm}: AVOID via feeding tube (ulceration & <1% absorption)"
                            if is_biphos
                            else f"{nm}: requires enteral feed HOLD (1–2 h before & after) + water flush",
                            f"{nm}: EVITAR por sonda (ulceração e absorção <1%)"
                            if is_biphos
                            else f"{nm}: requer PAUSA da nutrição enteral (1–2 h antes e após) + lavagem",
                        ),
                        clinical_detail_es=_tr(
                            lang,
                            "Interacción física/quelación con proteínas, cationes divalentes (Ca2+/Mg2+/Fe) o pared de sonda PVC (fenitoína pierde hasta 70–80 % de absorción; warfarina sufre antagonismo por vitamina K; sucralfato puede formar bezoares obstructivos).",
                            "Direct adsorption/chelation with enteral formula proteins, divalent cations, or PVC tubing (phenytoin loses up to 70–80% absorption; warfarin is antagonized by formula vitamin K; sucralfate risks obstructive bezoars).",
                            "Interação por quelação/adsorção com proteínas, cátions divalentes ou sonda PVC (fenitoína perde até 70–80%; varfarina antagonizada por vitamina K; sucralfato risco de bezoar).",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"El alimento por sonda bloquea la absorción de {nm}; requiere pausar la nutrición y lavar la sonda con agua.",
                            f"Tube feeding blocks absorption of {nm}; feedings are typically paused with water flushes around dosing.",
                            f"A dieta por sonda bloqueia a absorção de {nm}; requer pausa da dieta e lavagem da sonda.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Coordinar pausa de nutrición enteral (1–2 h pre y post toma con lavado 15–30 mL agua) y recalcular tasa horaria de nutrición; vigilar niveles TDM/INR/TSH.",
                            "Coordinate enteral nutrition hold (1–2 h pre/post dose with 15–30 mL water flush), recalculate hourly rate, and monitor TDM/INR/TSH.",
                            "Coordenar pausa da nutrição enteral (1–2 h pré e pós com 15–30 mL de água) e monitorar TDM/INR/TSH.",
                        ),
                        monitoring_cues_es=["Pausa NE 1–2 h + lavado 15–30 mL", "TDM / INR / TSH según fármaco"],
                        linked_lab_exam_ids=["asm_levels_tdm"] if inn in ("phenytoin", "carbamazepine") else (["inr"] if inn in VKAS else []),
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
            elif inn in TPN_LIPID_HYPERTRIGLYCERIDEMIA_INNS:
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
                            else "Fármaco asociado a elevación de triglicéridos séricos; vigilar perfil lipídico durante NPT para evitar pancreatitis o inestabilidad de emulsión.",
                            "Propofol 1% delivers 0.1 g/mL lipid (1.1 kcal/mL); failing to deduct from TPN lipids risks triglycerides >400 mg/dL, pancreatitis, and IFALD."
                            if inn == "propofol"
                            else "Associated with hypertriglyceridemia during TPN; monitor triglycerides to reduce pancreatitis/lipid-overload risk.",
                            "Propofol 1% fornece 1,1 kcal/mL de lipídios; sem desconto na NPT aumenta risco de triglicerídeos >400 mg/dL e pancreatite."
                            if inn == "propofol"
                            else "Associado a hipertrigliceridemia durante NPT; monitorar triglicerídeos.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"El equipo de nutrición debe considerar {nm} al calcular las grasas de la nutrición intravenosa.",
                            f"The nutrition team accounts for {nm} when balancing IV nutrition fats.",
                            f"A equipe de nutrição considera {nm} ao balancear lipídios da nutrição parenteral.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Descontar calorías lipídicas de propofol en la fórmula de NPT y controlar triglicéridos cada 48–72 h.",
                            "Deduct propofol lipid calories from TPN formulation and check triglycerides every 48–72 h.",
                            "Descontar calorias lipídicas do propofol na NPT e controlar triglicerídeos a cada 48–72 h.",
                        ),
                        monitoring_cues_es=["Triglicéridos séricos c/48–72 h", "Perfil hepático (IFALD)"],
                        linked_lab_exam_ids=["liver_panel"],
                        source_citation="ASPEN / ESPEN Parenteral Nutrition · FDA SPL §5",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            elif inn in TPN_YSITE_INCOMPATIBLE_INNS:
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
                        clinical_detail_es=_tr(lang, "Riesgo de precipitación (fenitoína, anfotericina B, aciclovir, furosemida) o ruptura de emulsión lipídica 3-en-1 (heparina, hierro IV, pH extremo); reservar lumen exclusivo para NPT.", "High risk of precipitation (phenytoin, amphotericin B, acyclovir, furosemide) or 3-in-1 lipid-emulsion cracking (heparin, IV iron, extreme pH); maintain dedicated TPN lumen.", "Alto risco de precipitação ou quebra da emulsão 3-em-1; manter lúmen exclusivo para NPT."),
                        patient_summary_es=_tr(lang, f"{nm} requiere vía intravenosa separada de la nutrición parenteral.", f"{nm} requires a separate IV access from parenteral nutrition.", f"{nm} requer acesso IV separado da nutrição parenteral."),
                        action_cue_es=_tr(lang, "Confirmar lumen dedicado para NPT y compatibilidad fisicoquímica con farmacia hospitalaria.", "Maintain a dedicated TPN lumen and confirm Y-site compatibility with hospital pharmacy.", "Manter lúmen exclusivo para NPT e confirmar compatibilidade em Y com farmácia hospitalar."),
                        monitoring_cues_es=["Acceso IV / lumen dedicado para NPT"],
                        linked_lab_exam_ids=[],
                        source_citation="ASPEN Safe Practices for PN · FDA SPL",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            elif inn in VKAS:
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
                        clinical_detail_es=_tr(lang, "Las emulsiones lipídicas de soya y multivitamínicos de NPT aportan vitamina K1 (antagonismo), mientras NPT sin vitamina K dispara el INR.", "Soy lipid emulsions and TPN multivitamins supply vitamin K1 (warfarin resistance), whereas vitamin-K-free TPN drives steep INR spikes.", "Emulsões lipídicas e polivitamínicos da NPT fornecem vitamina K1 (resistência), enquanto NPT sem vitamina K eleva rapidamente o INR."),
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
                        clinical_detail_es=_tr(lang, "La omisión brusca por ayuno NPO puede desencadenar síndromes graves de retirada o rebote (parkinsonismo-hiperpirexia con levodopa, estatus epiléptico, crisis suprarrenal, hipertensión de rebote por clonidina, crisis miasténica, isquemia de rebote o rechazo de injerto).", "Abrupt NPO omission risks severe withdrawal/rebound syndromes (parkinsonism-hyperpyrexia with levodopa, status epilepticus, adrenal crisis, rebound hypertension with clonidine, myasthenic crisis, or graft rejection).", "A omissão abrupta em jejum NPO traz risco grave de rebote/abstinência (parkinsonismo-hiperpirexia, estado de mal epiléptico, crise adrenal, hipertensão de rebote ou rejeição)."),
                        patient_summary_es=_tr(lang, f"{nm} no debe suspenderse bruscamente por estar en ayuno; el equipo médico coordina una vía alternativa.", f"{nm} should not be abruptly skipped during fasting; clinicians coordinate an alternate route.", f"{nm} não deve ser suspenso bruscamente pelo jejum; a equipe coordena uma via alternativa."),
                        action_cue_es=_tr(lang, "Definir conversión parenteral/transdérmica (p. ej. rotigotina en Parkinson, hidrocortisona IV, esmolol/metoprolol IV, levetiracetam IV) o administración con sorbo mínimo autorizado.", "Plan parenteral/transdermal conversion (e.g., rotigotine patch, IV hydrocortisone, IV beta-blocker, IV AED) or authorized small-sip intake.", "Planejar conversão parenteral/transdérmica ou administração autorizada conforme protocolo."),
                        monitoring_cues_es=["Plan explícito de puente de vía durante NPO"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §5 · AEMPS CIMA · Perioperative Med Reconciliation",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )
            if inn in NPO_ANTIDIABETIC_HOLD_REVIEW_INNS:
                is_glp1 = inn in GLP1_GIP_AGONISTS
                is_sglt2_or_su = inn in (SGLT2_INHIBITORS | SULFONYLUREAS)
                _add_finding(
                    findings,
                    HospitalSafetyFinding(
                        finding_id=f"hosp:nutrition:npo_antidiab:{inn}",
                        axis="nutritional_route",
                        severity="critical" if (is_glp1 or is_sglt2_or_su) else "major",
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
                        clinical_detail_es=_tr(
                            lang,
                            "Actualizaciones FDA/EMA/ASA 2024–2025: agonistas GLP-1/GIP retrasan el vaciamiento gástrico y pueden mantener contenido gástrico residual pese al ayuno NPO estándar, elevando riesgo de aspiración bajo anestesia/sedación.",
                            "FDA/EMA/ASA 2024–2025 label updates: GLP-1/GIP agonists delay gastric emptying and may leave residual gastric contents despite standard NPO fasting, raising aspiration risk under anesthesia/sedation.",
                            "Atualizações FDA/EMA/ASA: agonistas GLP-1/GIP retardam o esvaziamento gástrico e podem manter conteúdo residual apesar do jejum NPO padrão.",
                        )
                        if is_glp1
                        else _tr(
                            lang,
                            "Durante NPO se suele pausar sulfonilureas/repaglinida/insulina prandial (hipoglucemia) e iSGLT2 (CAD euglucémica ≥3–4 días preprocedimiento); en DM1 no omitir completamente la insulina basal (riesgo de CAD).",
                            "During NPO, secretagogues/prandial insulin (hypoglycemia) and SGLT2i (euglycemic DKA) are typically reviewed for hold; basal insulin in T1DM is typically reduced rather than omitted.",
                            "Em NPO, secretagogos/insulina prandial e iSGLT2 costumam ser revistos para pausa; insulina basal no DM1 costuma ser reduzida e não omitida totalmente.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"Avisar siempre al anestesiólogo o médico que usas {nm} antes de ayunos o procedimientos.",
                            f"Always inform your anesthesiologist/clinician about {nm} before fasting or procedures.",
                            f"Sempre informar ao anestesiologista/médico sobre {nm} antes de jejuns ou procedimentos.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Revisar protocolo perioperatorio/anestesia (evaluación gástrica/pausa) y pauta de glucemia capilar.",
                            "Follow perioperative/anesthesia guidance and capillary glucose monitoring.",
                            "Seguir protocolo perioperatório/anestesia e monitoramento de glicemia capilar.",
                        ),
                        monitoring_cues_es=["Glucemia capilar c/4–6 h en NPO", "Evaluación perioperatoria si GLP-1/GIP"],
                        linked_lab_exam_ids=["hba1c"],
                        source_citation="FDA / EMA 2024–2025 · ADA Standards",
                        official_reference_url=FDA_DAILYMED_URL,
                    ),
                )

        # 5. Refeeding Syndrome traps
        if "refeeding_risk" in flags:
            if inn in REFEEDING_PHOSPHATE_DEPLETION_TRAPS:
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
                            "Quelantes de fósforo (sevelámero, sucralfato, sales de calcio/aluminio) y carboximaltosa férrica (vía FGF23) agravan críticamente la caída intracelular de fosfato propia de la realimentación, con riesgo de paro respiratorio/cardíaco.",
                            "Phosphate binders (sevelamer, sucralfate, calcium/aluminum salts) and ferric carboxymaltose (FGF23-mediated) severely amplify refeeding hypophosphatemia, risking respiratory/cardiac arrest.",
                            "Quelantes de fósforo e carboximaltose férrica agravam criticamente a hipofosfatemia da realimentação.",
                        ),
                        patient_summary_es=_tr(
                            lang,
                            f"{nm} puede bajar aún más el fósforo al reiniciar alimentación tras ayuno/desnutrición.",
                            f"{nm} can further lower phosphate when restarting nutrition.",
                            f"{nm} pode reduzir ainda mais o fósforo ao reiniciar a nutrição.",
                        ),
                        action_cue_es=_tr(
                            lang,
                            "Valorar pausa temporal de quelantes de fósforo o evitar carboximaltosa férrica hasta estabilizar PO4 sérico.",
                            "Evaluate holding phosphate binders or avoiding ferric carboxymaltose until serum phosphate stabilizes.",
                            "Avaliar pausa de quelantes de fósforo ou evitar carboximaltose férrica até estabilizar o fósforo.",
                        ),
                        monitoring_cues_es=["Fósforo sérico (PO4) diario", "K+ y Mg2+ diarios"],
                        linked_lab_exam_ids=["potassium"],
                        source_citation="ASPEN 2020 Refeeding · EMA EPAR",
                        official_reference_url=ASPEN_URL,
                    ),
                )
            elif inn in REFEEDING_ELECTROLYTE_SHIFT_AMPLIFIERS:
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
                        clinical_detail_es=_tr(lang, "Insulina, diuréticos depletores de potasio, beta-2 agonistas y digoxina incrementan el riesgo arrítmico y neuromuscular durante la caída aguda de electrolitos en realimentación.", "Insulin, K+-depleting diuretics, beta-2 agonists, and digoxin heighten arrhythmia/neuromuscular risk during acute refeeding electrolyte shifts.", "Insulina, diuréticos, beta-2 agonistas e digoxina aumentam o risco arrítmico durante a realimentação."),
                        patient_summary_es=_tr(lang, f"{nm} requiere vigilancia estricta de sales minerales durante la realimentación.", f"{nm} requires close electrolyte checks during refeeding.", f"{nm} exige vigilância estreita de eletrólitos na realimentação."),
                        action_cue_es=_tr(lang, "Controlar K+, Mg2+ y PO4 diarios con avance calórico progresivo según protocolo ASPEN/ESPEN.", "Monitor daily K+, Mg2+, and PO4 with gradual caloric advancement per ASPEN/ESPEN.", "Controlar K+, Mg2+ e PO4 diários com progressão calórica gradual."),
                        monitoring_cues_es=["PO4, K+, Mg2+ diarios", "ECG si digoxina o QTc"],
                        linked_lab_exam_ids=["potassium", "qtc_ecg"],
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
                        clinical_detail_es=_tr(lang, "Bisfosfonatos, tetraciclinas, KCl en matriz cérea, AINEs, dabigatrán, psyllium/sevelámero (expansión) y benzonatato (anestesia orofaríngea) conllevan riesgo alto de úlcera esofágica o atragantamiento si hay disfagia.", "Bisphosphonates, tetracyclines, wax-matrix KCl, NSAIDs, dabigatran, psyllium/sevelamer (swelling), and benzonatate (oropharyngeal anesthesia) pose high esophagitis/choking risks in dysphagia.", "Bisfosfonatos, tetraciclinas, KCl, AINEs, dabigatrana e fibras expansíveis trazem alto risco de esofagite ou engasgo na disfagia."),
                        patient_summary_es=_tr(lang, f"{nm} puede irritar el esófago o atascarse si hay dificultad para tragar.", f"{nm} can irritate the esophagus or lodge if swallowing is difficult.", f"{nm} pode irritar o esôfago ou engasgar em caso de disfagia."),
                        action_cue_es=_tr(lang, "Evaluar presentación líquida/efervescente/IV o alternativa segura con fonoaudiología y farmacia.", "Evaluate liquid/IV formulations or safe alternatives with speech-language therapy and pharmacy.", "Avaliar apresentação líquida/IV ou alternativa segura com fonoaudiologia e farmácia."),
                        monitoring_cues_es=["Evaluación de deglución / forma farmacéutica segura"],
                        linked_lab_exam_ids=[],
                        source_citation="FDA SPL §2/§5 · AEMPS CIMA §4.2",
                        official_reference_url=AEMPS_CIMA_URL,
                    ),
                )
            elif inn in DYSPHAGIA_ASPIRATION_AMPLIFIERS:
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
                        clinical_detail_es=_tr(lang, "Antipsicóticos/metoclopramida (síntomas extrapiramidales faríngeos), benzodiacepinas/opioides (reflejo tusígeno disminuido) y anticolinérgicos (sequedad bucal) empeoran la disfagia orofaríngea y el riesgo de neumonía aspirativa.", "Antipsychotics/metoclopramide (pharyngeal EPS), benzos/opioids (blunted cough/alertness), and anticholinergics (xerostomia) worsen oropharyngeal dysphagia and aspiration pneumonia risk.", "Antipsicóticos, benzodiacepínicos, opioides e anticolinérgicos agravam a disfagia orofaríngea e o risco de pneumonia aspirativa."),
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
    """Attach clickable, No-SaMD structured conduct options onto actionable 4-axis findings for Agreed Plan sync (v2.29.0)."""
    nsaid_inns = {
        "ibuprofen", "naproxen", "diclofenac", "ketorolac", "meloxicam",
        "celecoxib", "etoricoxib", "indomethacin", "piroxicam", "ketoprofen", "dexketoprofen",
    }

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
            opts.append(
                TherapeuticOption(
                    option_id=f"hosp4:tpn_lipid:{inn}",
                    action_type="dose_adjust",
                    target_drug_es=nm,
                    label_es=f"Descontar aporte lipídico de {nm} en fórmula de NPT y vigilar triglicéridos c/48–72 h",
                    rationale_es=f.clinical_detail_es,
                    monitoring_labs=["Triglicéridos séricos c/48–72 h"],
                    evidence_grade_label_es=f.source_citation,
                    suggested_timing_note_es="Descontar lípidos en NPT + control TG c/48–72 h",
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
                opts.append(
                    TherapeuticOption(
                        option_id=f"hosp4:alb_free:{inn}",
                        action_type="dose_adjust",
                        target_drug_es=nm,
                        label_es=f"Ajustar {nm} guiado por concentración libre o corrección por albúmina (TDM)",
                        rationale_es=f.action_cue_es,
                        monitoring_labs=list(f.monitoring_cues_es[:2]),
                        evidence_grade_label_es=f.source_citation,
                        suggested_timing_note_es="Guiar dosis por fracción libre / albúmina corregida",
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
