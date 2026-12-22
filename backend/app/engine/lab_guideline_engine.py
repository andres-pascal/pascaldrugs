"""Deterministic engine matching international/local guidelines & dual-lens No-SaMD lab references (ES/EN/PT)."""

from app.data.countries import get_country
from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.pgx_diplotype_tables import (
    get_pgx_action_guidance,
    normalize_pgx_gene,
    normalize_pgx_phenotype,
)
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.ddi_curated import find_curated_ddi
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.guideline_exploratory_ebm import (
    EXPLORATORY_ALTERNATIVES_BY_GUIDELINE,
    ExploratoryOptionSpec,
)
from app.data.guideline_treatment_lines import (
    DRUG_GUIDELINE_ROLES,
    DRUG_GUIDELINE_ROLES_MULTI,
    GUIDELINE_ENRICHMENT,
    DrugGuidelineRoleSpec,
)
from app.data.guidelines_catalog import (
    GUIDELINE_BY_ID,
    INTERNATIONAL_GUIDELINES,
    SUPPORTED_LOCAL_DELTA_COUNTRIES,
    InternationalGuidelineSpec,
    get_local_delta_for_guideline,
)
from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG, LabExamSpec
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN, evaluate_allergies_and_excipients
from app.engine.pv_engine import LACTATION_ALERTS_ES, PREGNANCY_ALERTS_ES
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name
from app.i18n.guidelines_i18n import localize_guideline_ref, localize_supported_local_countries
from app.i18n.labs_i18n import (
    NO_SAMD_LAB_NOTICE_BY_LANG,
    localize_lab_exam_item,
    localize_lab_reason,
)
from app.schemas import (
    ClinicalGuidelineLocalDelta,
    ClinicalGuidelineRef,
    DrugGuidelineMatchItem,
    ExploratoryAlternativeItem,
    ExploratorySelectableDrug,
    FormularyBadgeItem,
    LabExamReferenceItem,
    LabThresholdBracket,
    NormalizedDrug,
    PatientProfileInput,
    TreatmentLineStep,
)

NO_SAMD_LAB_NOTICE_ES = NO_SAMD_LAB_NOTICE_BY_LANG["es"]


def _atc_replacement_bucket(inn_en: str) -> str | None:
    """Map an INN to its safe therapeutic replacement family so an MBE swap NEVER suspends a different-class drug (e.g. Clopidogrel)."""
    entry = DRUG_BY_INN_EN.get(inn_en)
    atc = (entry.atc_code or "").upper().strip() if entry else ""
    if not atc:
        return None
    # Gastroprotection (PPIs, P-CABs, H2 blockers)
    if atc.startswith("A02B"):
        return "A02B"
    # Systemic antibacterials (beta-lactams, macrolides, cephalosporins, tetracyclines, quinolones)
    if atc.startswith("J01"):
        return "J01"
    # RAAS blockers (ACEi / ARB)
    if atc.startswith("C09"):
        return "C09"
    # Statins ONLY replace statins (never ezetimibe add-on!)
    if atc.startswith("C10AA"):
        return "C10AA"
    # Oral anticoagulants (VKA / DOAC) vs antiplatelets (keep strictly separate!)
    if atc.startswith(("B01AA", "B01AE", "B01AF")):
        return "B01A_ANTICOAG"
    if atc.startswith("B01AC"):
        return "B01AC"
    # Inhaled corticosteroids / LABA combos
    if atc.startswith(("R03BA", "R03AK")):
        return "R03B_ICS"
    if atc.startswith(("R06A", "N06A", "N03A", "C08", "C07", "C03", "M05B", "H03A", "M04A")):
        return atc[:4] if len(atc) >= 4 else atc
    # Split N02 strictly so triptans (N02CC), CGRP (N02CD), opioids (N02A), and non-opioid analgesics (N02B) never cross-replace!
    if atc.startswith("N02CC"):
        return "N02CC"
    if atc.startswith("N02CD"):
        return "N02CD"
    if atc.startswith("N02A"):
        return "N02A"
    if atc.startswith("N02B"):
        return "N02B"
    if atc.startswith("N02"):
        return atc[:5] if len(atc) >= 5 else atc
    # Oral antidiabetics & everything else: require exact 5-char pharmacological subgroup (e.g. A10BA != A10BK so SGLT2i never suspends Metformin!)
    return atc[:5] if len(atc) >= 5 else atc


_ACID_DEPENDENT_INNS: frozenset[str] = frozenset(
    {
        "dasatinib", "erlotinib", "gefitinib", "ketoconazole", "itraconazole",
        "atazanavir", "rilpivirine", "pazopanib", "bosutinib", "neratinib", "nilotinib",
    }
)
_ACID_SUPPRESSANT_INNS: frozenset[str] = frozenset(
    {
        "omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole",
        "dexlansoprazole", "famotidine", "fexuprazan", "vonoprazan", "tegoprazan",
    }
)


def evaluate_candidate_against_cube(
    cand_inn: str,
    active_inns_to_disp: dict[str, str],
    profile: PatientProfileInput | None,
    replaces_inns: set[str] | None = None,
) -> tuple[str, list[str], bool | None]:
    """Live Cube safety check for a single selectable MBE candidate chip.

    Returns `(chip_safety_status, reasons_es, public_formulary_friendly)`.
    Checks: curated DDI, dynamic CYP3A4/2C19 enzyme graph, PD tags (QT/RAAS/lithium/serotonergic/pH),
    Tier-1 posology renal/hepatic/pediatric contraindications, pregnancy/lactation alerts, ACB >= 2 in >=65y,
    live known CPIC genotype clashes, and allergy/excipient cross-checks.
    """
    from app.engine.duplication_resolver import _DRUG_COMPARATIVE_PROFILES

    inn_clean = (cand_inn or "").strip().lower()
    if not inn_clean or "+" in inn_clean:
        # Composite chip (FDC): evaluate individual constituents and merge worst status
        parts = [p.strip().lower() for p in inn_clean.split("+") if p.strip()]
        if not parts:
            return ("not_evaluated", [], None)
        worst = "compatible"
        all_reasons: list[str] = []
        pub_vals: list[bool] = []
        rank_map = {"not_evaluated": 0, "compatible": 1, "already_active": 1, "caution": 2, "avoid": 3}
        for part in parts:
            st, rs, pf = evaluate_candidate_against_cube(part, active_inns_to_disp, profile, replaces_inns)
            if rank_map.get(st, 0) > rank_map.get(worst, 0):
                worst = st
            for r in rs:
                if r not in all_reasons:
                    all_reasons.append(r)
            if pf is not None:
                pub_vals.append(pf)
        pub_out = all(pub_vals) if pub_vals else None
        return (worst, all_reasons[:4], pub_out)

    prof_comp = _DRUG_COMPARATIVE_PROFILES.get(inn_clean)
    pub_friendly: bool | None = (
        prof_comp.public_formulary_tier in ("universal", "wide") if prof_comp is not None else None
    )

    if inn_clean in active_inns_to_disp:
        return ("already_active", ["Ya presente en tu esquema actual."], pub_friendly)

    if profile is None and not active_inns_to_disp:
        return ("not_evaluated", [], pub_friendly)

    avoid_reasons: list[str] = []
    caution_reasons: list[str] = []
    rep_set = replaces_inns or set()
    cand_bucket = _atc_replacement_bucket(inn_clean)
    cand_tags = PD_RISK_TAGS.get(inn_clean, set())
    cand_roles = ENZYME_ROLES_BY_DRUG.get(inn_clean, ())
    pos_spec = POSOLOGY_CURATED_TIER1.get(inn_clean)

    # 1. Profile checks (Pregnancy, Lactation, Organ, Age/ACB, Allergy, Known PGx)
    if profile is not None:
        if profile.pregnant and inn_clean in PREGNANCY_ALERTS_ES:
            preg_msg = PREGNANCY_ALERTS_ES[inn_clean]
            if any(tok in preg_msg.lower() for tok in ("contraindic", "teratog", "evitar en embarazo")):
                avoid_reasons.append("Evitar / contraindicado en embarazo según ficha técnica.")
            else:
                caution_reasons.append("Cautela en embarazo: contrastar balance riesgo-beneficio.")
        if profile.lactating and inn_clean in LACTATION_ALERTS_ES:
            lact_msg = LACTATION_ALERTS_ES[inn_clean]
            if "contraindic" in lact_msg.lower() or "evitar" in lact_msg.lower():
                avoid_reasons.append("Evitar en lactancia según ficha técnica.")
            else:
                caution_reasons.append("Cautela en lactancia: revisar compatibilidad.")

        if profile.renal_status == "severe_ckd" and pos_spec is not None:
            if pos_spec.renal_contra_severe_ckd:
                avoid_reasons.append("Contraindicado o evitar en ERC avanzada (TFGe <30 mL/min).")
            elif pos_spec.renal_max_daily_severe_ckd is not None:
                caution_reasons.append(f"Requiere ajuste renal estricto en ERC avanzada (máx. {pos_spec.renal_max_daily_severe_ckd:g} {pos_spec.canonical_unit}/día).")
        elif profile.renal_status == "moderate_ckd" and pos_spec is not None and pos_spec.renal_max_daily_moderate_ckd is not None:
            caution_reasons.append("Requiere ajuste o vigilancia renal en ERC moderada.")

        if profile.has_known_hepatic_impairment and pos_spec is not None:
            if pos_spec.hepatic_contra_impaired:
                avoid_reasons.append("Evitar o contraindicado en insuficiencia hepática.")
            elif pos_spec.hepatic_max_daily_dose is not None:
                caution_reasons.append("Requiere ajuste o cautela hepática.")

        if profile.age_band == "0-17" and pos_spec is not None and pos_spec.pediatric_contra_note_es:
            avoid_reasons.append(pos_spec.pediatric_contra_note_es)

        if profile.age_band in ("65-79", "80+"):
            acb_val = ACB_SCORE_BY_INN.get(inn_clean, 0)
            if acb_val >= 3:
                avoid_reasons.append(f"Alta carga anticolinérgica (ACB {acb_val}) en adulto mayor ≥65 años.")
            elif acb_val == 2:
                caution_reasons.append(f"Carga anticolinérgica relevante (ACB {acb_val}) en ≥65 años.")

        if profile.allergies:
            entry = DRUG_BY_INN_EN.get(inn_clean)
            if entry is not None:
                probe_drug = NormalizedDrug(
                    input_query=inn_clean,
                    inn_en=entry.inn_en,
                    inn_es=entry.inn_es,
                    atc_code=entry.atc_code,
                    therapeutic_class_es=entry.therapeutic_class_es,
                    resolved=True,
                )
                al_hits = evaluate_allergies_and_excipients([probe_drug], profile)
                for ah in al_hits:
                    if ah.severity == "major":
                        avoid_reasons.append(f"Cruce con alergia declarada ({ah.label_es}).")
                    else:
                        caution_reasons.append(f"Posible sensibilidad cruzada ({ah.label_es}).")

        if profile.known_genotypes:
            geno_map: dict[str, tuple[str, bool]] = {}
            for g in profile.known_genotypes:
                ng = normalize_pgx_gene(g.gene)
                np = normalize_pgx_phenotype(ng, g.phenotype)
                if np:
                    geno_map[ng] = (np, g.evidence_status == "exploratory_raw_unconfirmed")
            for cpic_spec in CURATED_CPIC_BY_DRUG.get(inn_clean, ()):
                gene_key = normalize_pgx_gene(cpic_spec.gene)
                entry = geno_map.get(gene_key)
                if not entry:
                    continue
                known_pheno, is_exp = entry
                if known_pheno and known_pheno in cpic_spec.actionable_phenotypes:
                    if is_exp:
                        caution_reasons.append(
                            f"Señal exploratoria SIN CONFIRMAR {gene_key} ({known_pheno}): valorar confirmación con ensayo PGx clínico."
                        )
                        continue
                    guidance = get_pgx_action_guidance(inn_clean, gene_key, known_pheno)
                    msg = (
                        f"Genotipo confirmado {gene_key} ({known_pheno}): {guidance.dose_guidance_es}"
                        if guidance
                        else f"Genotipo confirmado {gene_key} ({known_pheno}): CPIC Nivel {cpic_spec.cpic_level}."
                    )
                    if cpic_spec.clinical_severity == "fatal_toxicity" or (
                        guidance and guidance.recommended_action_code in ("avoid_drug", "use_alternative")
                    ):
                        avoid_reasons.append(msg)
                    else:
                        caution_reasons.append(msg)

    # 2. Live Regimen Cross-Checks (skipping drugs this option explicitly replaces or same single-class replacement sibling)
    cand_is_3a4_sub = any(r.enzyme == "CYP3A4" and r.role == "substrate" and r.strength in ("sensitive", "major") for r in cand_roles)
    cand_is_2c19_inh = any(r.enzyme == "CYP2C19" and r.role == "inhibitor" and r.strength in ("strong", "moderate") for r in cand_roles)
    cand_is_acid_supp = "ppi" in cand_tags or inn_clean in _ACID_SUPPRESSANT_INNS

    for active_inn, active_disp in active_inns_to_disp.items():
        if active_inn == inn_clean or active_inn in rep_set:
            continue
        if cand_bucket and _atc_replacement_bucket(active_inn) == cand_bucket:
            continue
        clean_disp = active_disp.split(" (")[0].strip()
        active_tags = PD_RISK_TAGS.get(active_inn, set())
        active_roles = ENZYME_ROLES_BY_DRUG.get(active_inn, ())

        rule = find_curated_ddi(inn_clean, active_inn)
        if rule is not None and not rule.is_often_intentional:
            if rule.severity == "major":
                avoid_reasons.append(f"Interacción mayor con {clean_disp}.")
            elif rule.severity == "moderate":
                caution_reasons.append(f"Interacción moderada con {clean_disp} (vigilar).")

        # Dynamic CYP3A4 strong perpetrator vs sensitive/major substrate
        if cand_is_3a4_sub and any(
            r.enzyme == "CYP3A4" and r.role in ("inhibitor", "inducer") and r.strength == "strong"
            for r in active_roles
        ):
            avoid_reasons.append(f"Choque CYP3A4 mayor con {clean_disp}.")

        # Dynamic CYP2C19 prodrug activation clash (e.g. clopidogrel)
        if cand_is_2c19_inh and any(r.enzyme == "CYP2C19" and r.is_prodrug_activation for r in active_roles):
            avoid_reasons.append(f"Reduce activación CYP2C19 de {clean_disp}.")

        # Acid-dependent oncology/antifungal/HIV drugs + acid suppression (all PPIs, P-CABs & Famotidine)
        if active_inn in _ACID_DEPENDENT_INNS and cand_is_acid_supp:
            avoid_reasons.append(f"Contraindicado con {clean_disp}: la supresión ácida reduce su absorción.")

        # Mycophenolate mofetil (MMF) + ALL PPIs & P-CABs (ATC A02BC — Famotidine is compatible!)
        cand_entry_for_atc = DRUG_BY_INN_EN.get(inn_clean)
        cand_is_ppi_or_pcab = (
            ("ppi" in cand_tags or (inn_clean in _ACID_SUPPRESSANT_INNS and inn_clean != "famotidine"))
            or bool(cand_entry_for_atc and (cand_entry_for_atc.atc_code or "").upper().startswith("A02BC"))
        )
        if active_inn == "mycophenolate" and cand_is_ppi_or_pcab:
            avoid_reasons.append(
                f"Evitar con {clean_disp} (MMF): todos los IBP y P-CAB reducen su absorción por pH gástrico "
                f"(solo compatible si usa Myfortic®/EC-MPS; con MMF preferir Famotidina)."
            )
        if inn_clean == "mycophenolate":
            act_entry_for_atc = DRUG_BY_INN_EN.get(active_inn)
            act_is_ppi_or_pcab = (
                ("ppi" in active_tags or (active_inn in _ACID_SUPPRESSANT_INNS and active_inn != "famotidine"))
                or bool(act_entry_for_atc and (act_entry_for_atc.atc_code or "").upper().startswith("A02BC"))
            )
            if act_is_ppi_or_pcab:
                caution_reasons.append(
                    f"Cruce pH gástrico con {clean_disp}: usar sal entérica EC-MPS (Myfortic®) o cambiar {clean_disp} por Famotidina."
                )

        # Dual RAAS blockade
        if "raas_blocker" in cand_tags and "raas_blocker" in active_tags:
            avoid_reasons.append(f"Evitar doble bloqueo SRAA junto a {clean_disp} (solo sustituir).")

        # Additive QT prolongation
        if "qt_prolongation" in cand_tags and "qt_prolongation" in active_tags:
            caution_reasons.append(f"Riesgo aditivo de prolongación QTc junto a {clean_disp}.")

        # Lithium + diuretic / RAAS / NSAID
        if active_inn == "lithium" and ({"diuretic", "raas_blocker", "nsaid"} & cand_tags):
            caution_reasons.append(f"Puede elevar la litemia junto a {clean_disp}.")

        # Serotonergic clash with Tramadol / MAOI
        if (active_inn == "tramadol" and "serotonergic" in cand_tags) or (
            inn_clean == "tramadol" and "serotonergic" in active_tags
        ):
            caution_reasons.append(f"Riesgo serotoninérgico aditivo junto a {clean_disp}.")

    # Deduplicate keeping priority order
    dedup_avoid = list(dict.fromkeys(avoid_reasons))
    dedup_caution = list(dict.fromkeys(caution_reasons))
    if dedup_avoid:
        return ("avoid", (dedup_avoid + dedup_caution)[:4], pub_friendly)
    if dedup_caution:
        return ("caution", dedup_caution[:4], pub_friendly)
    return ("compatible", [], pub_friendly)


def _compute_mbe_replacement_targets(
    opt: ExploratoryOptionSpec,
    inns_map: dict[str, str],
) -> tuple[list[str], list[str]]:
    if not inns_map:
        return [], []
    # 1. Explicit spec-declared replacement targets always win (e.g. PPI replacement on Clopidogrel!)
    if opt.replaces_inns_en:
        rep_en = [inn for inn in inns_map if inn in opt.replaces_inns_en]
        rep_es = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in rep_en))
        return rep_en, rep_es
    # 2. Pure add-on options NEVER suspend any baseline medication!
    if "add_on_control" in opt.scenario_codes and not (
        set(opt.scenario_codes) & {"unavailable", "intolerance", "contraindication"}
    ):
        return [], []
    # 3. Same-therapeutic-bucket match ONLY (zero bystander suspension!)
    cand_buckets = {
        b for b in (_atc_replacement_bucket(inn) for inn in opt.example_inns_en) if b
    }
    if not cand_buckets:
        return [], []
    rep_en = [
        inn
        for inn in inns_map
        if _atc_replacement_bucket(inn) in cand_buckets
    ]
    rep_es = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in rep_en))
    return rep_en, rep_es


def _build_exploratory_alternatives(
    guideline_id: str,
    active_inns_to_disp: dict[str, str] | None = None,
    profile: PatientProfileInput | None = None,
    guideline_trigger_inns: tuple[str, ...] = (),
) -> list[ExploratoryAlternativeItem]:
    """Attach curated EBM exploratory alternatives with live profile & DDI safety cross-check."""
    specs = EXPLORATORY_ALTERNATIVES_BY_GUIDELINE.get(guideline_id, ())
    if not specs:
        return []
    inns_map = active_inns_to_disp or {}
    has_eval_context = profile is not None or bool(inns_map)
    items: list[ExploratoryAlternativeItem] = []

    for opt in specs:
        # Strict contextual clinical scoping for multi-condition umbrella guidelines (PGx, HIV/TB, HF/AF, AWaRe, Ambulatory Core):
        # In an active patient consultation (inns_map non-empty), NEVER show off-topic alternatives
        # (e.g. never show PPI/Clopidogrel, Paracetamol/Codeine, or Sertraline on an HIV Abacavir regimen!).
        # In standalone /guias catalog browsing (inns_map empty), keep all options visible for reference.
        if inns_map and (opt.relevant_when_inns or opt.relevant_when_profile_flags):
            inn_hit = bool(set(opt.relevant_when_inns) & set(inns_map.keys()))
            flag_hit = False
            if profile is not None and opt.relevant_when_profile_flags:
                if "older_adult_65" in opt.relevant_when_profile_flags and profile.age_band in ("65-79", "80+"):
                    flag_hit = True
                if "penicillin_allergy" in opt.relevant_when_profile_flags and "penicillin_betalactam" in profile.allergies:
                    flag_hit = True
                if "pregnant" in opt.relevant_when_profile_flags and profile.pregnant:
                    flag_hit = True
            if not inn_hit and not flag_hit:
                continue

        replaces_inns, replaces_disp = _compute_mbe_replacement_targets(opt, inns_map)
        rep_set = set(replaces_inns)

        # Build selectable chips FIRST with live per-chip Cube safety status!
        selectable_drugs: list[ExploratorySelectableDrug] = []
        seen_q: set[str] = set()
        for idx, raw_lbl in enumerate(opt.example_drugs_es):
            clean_tok = raw_lbl.split(" / ")[0].split(" (")[0].strip()
            q_val = clean_tok
            inn_val = opt.example_inns_en[idx] if idx < len(opt.example_inns_en) else ""
            chip_in_reg = False

            combo_hit = find_local_combo(clean_tok)
            if combo_hit is not None:
                q_val = clean_tok
                inn_val = "+".join(combo_hit.ingredients_en)
                chip_in_reg = all(ci in inns_map for ci in combo_hit.ingredients_en)
            else:
                drug_hit, _ = find_local_drug(clean_tok)
                if drug_hit is not None:
                    q_val = clean_tok
                    inn_val = drug_hit.inn_en
                    chip_in_reg = drug_hit.inn_en in inns_map
                elif inn_val and inn_val in DRUG_BY_INN_EN:
                    fallback_entry = DRUG_BY_INN_EN[inn_val]
                    q_val = fallback_entry.inn_es.split(" (")[0].strip()
                    chip_in_reg = fallback_entry.inn_en in inns_map

            q_key = q_val.lower()
            if q_key and q_key not in seen_q:
                seen_q.add(q_key)
                c_status, c_reasons, c_pub = evaluate_candidate_against_cube(
                    inn_val, inns_map, profile, replaces_inns=rep_set
                )
                if chip_in_reg:
                    c_status = "already_active"
                selectable_drugs.append(
                    ExploratorySelectableDrug(
                        label_es=raw_lbl,
                        query_value=q_val,
                        inn_en=inn_val,
                        already_in_regimen=chip_in_reg,
                        chip_safety_status=c_status,  # type: ignore[arg-type]
                        chip_safety_reasons_es=c_reasons,
                        public_formulary_friendly=c_pub,
                    )
                )

        # Preserve card-level already_in_regimen when any option drug is active, while tracking all_in_regimen
        # so intraclass stockout siblings (e.g., Irbesartán when Losartán is active, Beclometasona when Fluticasona is active) remain selectable!
        in_regimen = any(inn in inns_map for inn in opt.example_inns_en)
        all_in_regimen = (
            bool(selectable_drugs) and all(sd.already_in_regimen for sd in selectable_drugs)
            if selectable_drugs
            else all(inn in inns_map for inn in opt.example_inns_en)
        )
        notes: list[str] = []

        if has_eval_context:
            if profile is not None:
                if profile.pregnant and opt.avoid_in_pregnancy:
                    notes.append("Evitar en embarazo según tu perfil activo (consultar alternativa gestacional).")
                if (
                    opt.avoid_in_pediatric_u8
                    and profile.age_band == "0-17"
                    and profile.pediatric_sub_band in ("0-2", "3-5", None)
                ):
                    notes.append("CONTRAINDICADO en menores de 8 años (riesgo dental/óseo por tetraciclinas como doxiciclina).")
                if profile.has_known_ckd and opt.renal_caution_ckd:
                    notes.append("Requiere ajuste o cautela renal según tu perfil de función renal disminuida.")
                if profile.has_known_hepatic_impairment and opt.hepatic_caution:
                    notes.append("Requiere cautela hepática según tu perfil activo.")
                if opt.allergy_tags and set(profile.allergies) & set(opt.allergy_tags):
                    notes.append("Posible cruce con alergia declarada en tu perfil: evitar o confirmar con médico.")
                if profile.age_band in ("65-79", "80+") and opt.older_adult_caution:
                    notes.append("Precaución reforzada en adultos mayores (≥65 años).")

            # Aggregate live per-chip Cube safety reasons into card-level summary notes:
            # Always escalate hard "avoid" clashes; escalate moderate "caution" chips to card-level ONLY when no compatible chip exists
            # (so e.g. Azithromycin [compatible] + Cefuroxime [minor cross-sensitivity caution] stays compatible_basic at card level while Cefuroxime's chip shows its caution badge!)
            has_compatible_chip = any(sd.chip_safety_status == "compatible" for sd in selectable_drugs)
            for sd in selectable_drugs:
                should_escalate = sd.chip_safety_status == "avoid" or (
                    sd.chip_safety_status == "caution" and not has_compatible_chip
                )
                if should_escalate and sd.chip_safety_reasons_es:
                    for reason in sd.chip_safety_reasons_es[:2]:
                        tagged = f"{sd.query_value}: {reason}" if len(selectable_drugs) > 1 else reason
                        if tagged not in notes and reason not in notes:
                            notes.append(tagged)
            notes = notes[:4]

        if all_in_regimen and not notes:
            safety_status = "already_active"
            notes.append("Ya presente en tu esquema actual.")
        elif notes:
            safety_status = "caution_in_profile"
        elif has_eval_context:
            safety_status = "compatible_basic"
            notes.append(
                "Incluye otras opciones de esta familia disponibles ante falta de stock o ajuste (validar siempre en consulta)."
                if in_regimen
                else "Sin alertas mayores detectadas frente a tu esquema y perfil actuales (validar siempre en consulta)."
            )
        else:
            safety_status = "not_evaluated"

        if inns_map:
            if opt.relevant_when_inns:
                linked_inns = [inn for inn in inns_map if inn in opt.relevant_when_inns]
                if not linked_inns and guideline_trigger_inns:
                    linked_inns = [inn for inn in inns_map if inn in guideline_trigger_inns]
            elif guideline_trigger_inns:
                linked_inns = [inn for inn in inns_map if inn in guideline_trigger_inns]
            else:
                linked_inns = []
            linked_disp = list(dict.fromkeys(inns_map[inn].split(" (")[0].strip() for inn in linked_inns))
        else:
            linked_inns = []
            linked_disp = []

        items.append(
            ExploratoryAlternativeItem(
                option_id=opt.option_id,
                scenario_codes=list(opt.scenario_codes),  # type: ignore[arg-type]
                when_absent_or_needed_es=opt.when_absent_or_needed_es,
                drug_or_class_es=opt.drug_or_class_es,
                example_inns_en=list(opt.example_inns_en),
                example_drugs_es=list(opt.example_drugs_es),
                selectable_drugs=selectable_drugs,
                evidence_grade_es=opt.evidence_grade_es,
                evidence_certainty_tier=opt.evidence_certainty_tier,  # type: ignore[arg-type]
                evidence_scale_note_es=opt.evidence_scale_note_es,
                benefit_vs_first_line_es=opt.benefit_vs_first_line_es,
                usage_recommendations_es=list(opt.usage_recommendations_es),
                cautions_and_monitoring_es=list(opt.cautions_and_monitoring_es),
                patient_plain_es=opt.patient_plain_es,
                official_source_url=opt.official_source_url,
                already_in_regimen=in_regimen,
                profile_safety_status=safety_status,  # type: ignore[arg-type]
                profile_safety_notes_es=notes,
                linked_active_drugs_en=linked_inns,
                linked_active_drugs_es=linked_disp,
                replaces_active_drugs_en=replaces_inns,
                replaces_active_drugs_es=replaces_disp,
            )
        )
    return items


def _to_guideline_model(
    spec: InternationalGuidelineSpec,
    matched_drugs_es: list[str],
    country_iso2: str | None = None,
    include_local_delta: bool = False,
    lang: SupportedLang = "es",
    match_reason_es: str = "",
    active_inns_to_disp: dict[str, str] | None = None,
    profile: PatientProfileInput | None = None,
) -> ClinicalGuidelineRef:
    local_delta_model: ClinicalGuidelineLocalDelta | None = None
    if include_local_delta and country_iso2:
        country = get_country(country_iso2)
        delta = get_local_delta_for_guideline(spec.domain_code, country.iso2, region=country.region)
        local_delta_model = ClinicalGuidelineLocalDelta(
            country_iso2=delta.country_iso2,
            country_name_es=delta.country_name_es,
            authority_name_es=delta.authority_name_es,
            program_label_es=delta.program_label_es,
            formulary_alignment_es=delta.formulary_alignment_es,
            key_local_nuances_es=list(delta.key_local_nuances_es),
            official_portal_url=delta.official_portal_url,
            last_reviewed_iso=delta.last_reviewed_iso,
            license_class=delta.license_class,  # type: ignore[arg-type]
            verbatim_text_allowed=False,
            delta_specificity=delta.delta_specificity,
            divergence_summary_es=delta.divergence_summary_es,
            formulary_badges=[
                FormularyBadgeItem(
                    drug_or_class_label=b["drug_or_class_label"],
                    access_tier=b["access_tier"],  # type: ignore[arg-type]
                    program_tag=b["program_tag"],
                )
                for b in delta.formulary_badges
            ],
        )

    enrich = GUIDELINE_ENRICHMENT.get(spec.guideline_id)
    inns_map = active_inns_to_disp or {}
    treatment_lines: list[TreatmentLineStep] = []
    if enrich:
        for step in enrich.treatment_lines:
            step_hits = list(
                dict.fromkeys(inns_map[inn] for inn in step.member_inns if inn in inns_map)
            )
            treatment_lines.append(
                TreatmentLineStep(
                    line_code=step.line_code,  # type: ignore[arg-type]
                    line_label_es=step.line_label_es,
                    summary_es=step.summary_es,
                    example_agents_es=list(step.example_agents_es),
                    evidence_grade_es=step.evidence_grade_es,
                    matched_user_drugs_es=step_hits,
                )
            )

    base = ClinicalGuidelineRef(
        guideline_id=spec.guideline_id,
        domain_code=spec.domain_code,
        domain_label_es=spec.domain_label_es,
        title_es=spec.title_es,
        organization=spec.organization,
        evidence_year=spec.evidence_year,
        official_source_url=spec.official_source_url,
        license_class=spec.license_class,  # type: ignore[arg-type]
        verbatim_text_allowed=False,
        last_clinical_review_iso=spec.last_clinical_review_iso,
        is_umbrella=spec.is_umbrella,
        update_cadence_tier=spec.update_cadence_tier,
        matched_drugs_es=matched_drugs_es,
        first_line_summary_es=spec.first_line_summary_es,
        key_decision_anchors_es=list(spec.key_decision_anchors_es),
        avoid_or_caution_es=list(spec.avoid_or_caution_es),
        monitoring_anchors_es=list(spec.monitoring_anchors_es),
        related_exam_ids=list(spec.related_exam_ids),
        local_delta=local_delta_model,
        match_reason_es=match_reason_es,
        treatment_lines=treatment_lines,
        preferred_combinations_es=list(enrich.preferred_combinations_es) if enrich else [],
        avoid_combinations_es=list(enrich.avoid_combinations_es) if enrich else [],
        reference_goals_es=list(enrich.reference_goals_es) if enrich else [],
        patient_plain_summary_es=enrich.patient_plain_summary_es if enrich else "",
        patient_questions_es=list(enrich.patient_questions_es) if enrich else [],
        exploratory_alternatives=_build_exploratory_alternatives(
            spec.guideline_id,
            active_inns_to_disp=active_inns_to_disp,
            profile=profile,
            guideline_trigger_inns=spec.trigger_drug_inns,
        ),
    )
    return localize_guideline_ref(base, lang)


def _to_lab_model(
    spec: LabExamSpec,
    linked_drugs_es: list[str],
    linked_reason_es: str,
    lang: SupportedLang = "es",
) -> LabExamReferenceItem:
    base = LabExamReferenceItem(
        exam_id=spec.exam_id,
        category_code=spec.category_code,  # type: ignore[arg-type]
        category_label_es=spec.category_label_es,
        title_clinical_es=spec.title_clinical_es,
        title_patient_es=spec.title_patient_es,
        short_code=spec.short_code,
        typical_timing_es=spec.typical_timing_es,
        linked_drugs_es=linked_drugs_es,
        linked_reason_es=linked_reason_es,
        one_sentence_es=spec.one_sentence_es,
        what_it_is_es=spec.what_it_is_es,
        what_it_is_not_es=spec.what_it_is_not_es,
        hold_pill_until_after_draw=spec.hold_pill_until_after_draw,
        hold_pill_instruction_es=spec.hold_pill_instruction_es,
        fasting_required_es=spec.fasting_required_es,
        exam_day_prep_steps_es=list(spec.exam_day_prep_steps_es),
        expected_timeline_es=spec.expected_timeline_es,
        do_not_stop_reminder_es=spec.do_not_stop_reminder_es,
        doctor_questions_es=list(spec.doctor_questions_es),
        reference_brackets=[
            LabThresholdBracket(
                bracket_id=b.bracket_id,
                bracket_label_es=b.bracket_label_es,
                severity_tone=b.severity_tone,  # type: ignore[arg-type]
                clinical_meaning_es=b.clinical_meaning_es,
                drug_considerations_es=b.drug_considerations_es,
                source_citation_es=b.source_citation_es,
            )
            for b in spec.reference_brackets
        ],
        reference_source_label_es=spec.reference_source_label_es,
        reference_source_url=spec.reference_source_url,
        evidence_year=spec.evidence_year,
        no_samd_note_es=NO_SAMD_LAB_NOTICE_BY_LANG[lang],
    )
    return localize_lab_exam_item(base, lang)


def match_guidelines_for_regimen(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    country_iso2: str,
    include_local_delta: bool = True,
    max_items: int = 6,
    lang: SupportedLang = "es",
) -> list[ClinicalGuidelineRef]:
    """Match international + local guidelines with strict traceability (ZERO unattributed false positives)."""
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    inns_to_disp = {d.inn_en: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
    purposes = {d.purpose_code for d in active_drugs if d.purpose_code}

    scored: list[tuple[int, int, InternationalGuidelineSpec, list[str], str]] = []
    for idx, spec in enumerate(INTERNATIONAL_GUIDELINES):
        matched_disp = list(dict.fromkeys(inns_to_disp[inn] for inn in spec.trigger_drug_inns if inn in inns_to_disp))
        purpose_hit = bool(spec.trigger_indications and (purposes & set(spec.trigger_indications)))
        profile_reasons: list[str] = []

        score = len(matched_disp) * 10
        if purpose_hit and matched_disp:
            score += 6

        if spec.domain_code == "ckd_renal" and profile.has_known_ckd:
            score += 18
            profile_reasons.append(
                {
                    "es": "perfil clínico: función renal disminuida",
                    "en": "clinical profile: reduced kidney function",
                    "pt": "perfil clínico: função renal reduzida",
                }[lang]
            )
        if spec.domain_code == "ambulatory_core" and profile.age_band in ("65-79", "80+") and len(active_drugs) >= 4:
            score += 8
            profile_reasons.append(
                {
                    "es": "perfil clínico: polifarmacia en adulto mayor (≥65 años)",
                    "en": "clinical profile: older-adult polypharmacy (≥65 yrs)",
                    "pt": "perfil clínico: polifarmácia em idoso (≥65 anos)",
                }[lang]
            )
        if spec.domain_code == "h_pylori":
            has_hp_signature = (
                ("bismuth subcitrate" in inns_to_disp or "bismuth subsalicylate" in inns_to_disp)
                or ("clarithromycin" in inns_to_disp and "amoxicillin" in inns_to_disp)
                or "h_pylori" in purposes
            )
            non_ppi_hits = [
                inn for inn in ("bismuth subcitrate", "bismuth subsalicylate", "tetracycline", "metronidazole", "clarithromycin", "amoxicillin")
                if inn in inns_to_disp
            ]
            if has_hp_signature:
                score += 20
            elif len(non_ppi_hits) < 2:
                score = 0

        # Strict traceability invariant: NEVER return an unattributed card without matched drug(s) OR explicit profile reason!
        if not matched_disp and not profile_reasons:
            score = 0

        if score > 0:
            reason_parts: list[str] = []
            if matched_disp:
                prefix = {"es": "Asociada a", "en": "Matched to", "pt": "Associada a"}[lang]
                reason_parts.append(f"{prefix} {', '.join(matched_disp)}")
            if profile_reasons:
                p_prefix = {"es": "Activada por", "en": "Triggered by", "pt": "Ativada por"}[lang]
                reason_parts.append(f"{p_prefix} {', '.join(profile_reasons)}")
            scored.append((score, -idx, spec, matched_disp, " · ".join(reason_parts)))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [
        _to_guideline_model(
            spec=spec,
            matched_drugs_es=matched_disp,
            country_iso2=country_iso2,
            include_local_delta=include_local_delta,
            lang=lang,
            match_reason_es=reason_str,
            active_inns_to_disp=inns_to_disp,
            profile=profile,
        )
        for _, _, spec, matched_disp, reason_str in scored[:max_items]
    ]


def _rank_drug_roles(
    roles: list[DrugGuidelineRoleSpec],
    purpose_code: str | None = None,
    regimen_inns: set[str] | None = None,
) -> tuple[DrugGuidelineRoleSpec, list[DrugGuidelineRoleSpec], bool]:
    """Select best bibliographic role for a drug across 1+ guidelines, flagging No-SaMD multi-indication ambiguity."""
    if len(roles) == 1:
        return roles[0], [], False

    reg_set = regimen_inns or set()
    scored: list[tuple[int, int, DrugGuidelineRoleSpec]] = []
    purpose_matched_any = False
    for idx, role in enumerate(roles):
        g_spec = GUIDELINE_BY_ID.get(role.guideline_id)
        sc = 0
        if purpose_code and g_spec and purpose_code in g_spec.trigger_indications:
            sc += 30
            purpose_matched_any = True
        if g_spec and reg_set:
            # Count co-medications in the regimen that belong to the same guideline
            partner_hits = len((set(g_spec.trigger_drug_inns) & reg_set))
            sc += min(12, partner_hits * 3)
        if g_spec and not g_spec.is_umbrella:
            sc += 2
        scored.append((sc, -idx, role))

    scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
    primary = scored[0][2]
    others = [r for _, _, r in scored[1:]]
    ambiguous = (not purpose_matched_any) and len(roles) >= 2
    return primary, others, ambiguous


def build_single_drug_guideline_matches(
    inn_en: str,
    display_name: str,
    product_category: str = "medication",
    lang: SupportedLang = "es",
    purpose_code: str | None = None,
    regimen_inns: set[str] | None = None,
) -> list[DrugGuidelineMatchItem]:
    """Return exact Drug -> Guideline / Condition / Treatment Line / Official Grade match for 1 molecule."""
    key = inn_en.lower().strip()
    roles_list = DRUG_GUIDELINE_ROLES_MULTI.get(key)
    if not roles_list:
        single = DRUG_GUIDELINE_ROLES.get(key)
        roles_list = [single] if single is not None else []

    if roles_list:
        role, other_roles, ambiguous = _rank_drug_roles(roles_list, purpose_code=purpose_code, regimen_inns=regimen_inns)
        g_spec = GUIDELINE_BY_ID.get(role.guideline_id)
        secondary = list(role.secondary_matches_es)
        for o in other_roles:
            tag = f"{o.condition_label_es} · {o.guideline_short_es}"
            if tag not in secondary:
                secondary.append(tag)
        uncertainty_note: str | None = None
        if ambiguous:
            uncertainty_note = {
                "es": (
                    f"{display_name} figura en {len(roles_list)} guías clínicas distintas "
                    "(Pascal no deduce tu diagnóstico; selecciona el campo «¿Para qué?» si deseas priorizar una guía específica)."
                ),
                "en": (
                    f"{display_name} spans {len(roles_list)} distinct clinical guidelines "
                    "(Pascal never infers a diagnosis; select an optional indication to prioritize a specific guideline)."
                ),
                "pt": (
                    f"{display_name} aparece em {len(roles_list)} diretrizes clínicas distintas "
                    "(o Pascal não deduz diagnósticos; selecione a indicação opcional para priorizar uma diretriz)."
                ),
            }[lang]

        return [
            DrugGuidelineMatchItem(
                drug_inn_en=inn_en,
                drug_display_es=display_name,
                product_category=product_category,  # type: ignore[arg-type]
                matched=True,
                guideline_id=role.guideline_id,
                condition_label_es=role.condition_label_es,
                treatment_line_code=role.treatment_line_code,  # type: ignore[arg-type]
                treatment_line_label_es=role.treatment_line_label_es,
                guideline_short_es=role.guideline_short_es,
                recommendation_grade_es=role.recommendation_grade_es,
                grade_system_note_es=role.grade_system_note_es,
                clinical_rationale_es=role.clinical_rationale_es,
                patient_plain_es=role.patient_plain_es,
                official_source_url=g_spec.official_source_url if g_spec else None,
                secondary_matches_es=secondary,
                multi_indication_ambiguity=ambiguous,
                indication_uncertainty_note_es=uncertainty_note,
            )
        ]

    # Transparent honest fallback when drug/supplement is not in a structured first-line guideline
    g_count = len(INTERNATIONAL_GUIDELINES)
    if product_category == "supplement":
        cond = {
            "es": "Suplemento / Vitamina / Fitoterápico (no es fármaco de línea terapéutica)",
            "en": "Dietary Supplement / Vitamin / Herbal (not a first-line prescription drug)",
            "pt": "Suplemento / Vitamina / Fitoterápico (não é fármaco de linha terapêutica)",
        }[lang]
        line_lbl = {"es": "Suplemento nutricional", "en": "Nutritional supplement", "pt": "Suplemento nutricional"}[lang]
        patient_note = {
            "es": "Los suplementos no reemplazan tratamientos médicos de primera línea, aunque sí se revisan sus cruces con medicamentos y exámenes.",
            "en": "Supplements do not replace first-line medical therapies, though Pascal checks their drug and lab interactions.",
            "pt": "Suplementos não substituem terapias médicas de primeira linha, embora o Pascal verifique suas interações.",
        }[lang]
    else:
        cond = {
            "es": f"Sin guía terapéutica general asignada en las {g_count} áreas indexadas",
            "en": f"No general guideline assigned across the {g_count} indexed areas",
            "pt": f"Sem diretriz terapêutica geral atribuída nas {g_count} áreas indexadas",
        }[lang]
        line_lbl = {"es": "Uso según indicación médica", "en": "Use per clinical indication", "pt": "Uso conforme indicação médica"}[lang]
        patient_note = {
            "es": f"Este medicamento no corresponde a ninguna de las {g_count} guías clínicas indexadas aquí; consulta su Ficha rápida o confirma la indicación con tu médico.",
            "en": f"This medication is outside the {g_count} clinical guidelines indexed here; check its Quick Monograph or confirm its indication with your clinician.",
            "pt": f"Este medicamento está fora das {g_count} diretrizes clínicas indexadas aqui; consulte sua Ficha rápida ou confirme com seu médico.",
        }[lang]

    return [
        DrugGuidelineMatchItem(
            drug_inn_en=inn_en,
            drug_display_es=display_name,
            product_category=product_category,  # type: ignore[arg-type]
            matched=False,
            guideline_id=None,
            condition_label_es=cond,
            treatment_line_code="no_guideline_match",
            treatment_line_label_es=line_lbl,
            guideline_short_es="Ficha técnica oficial (AEMPS / FDA / EMA)",
            recommendation_grade_es="",
            grade_system_note_es="",
            clinical_rationale_es=f"Evaluado en interacciones, horarios y farmacovigilancia; sin mapa de línea terapéutica en las {g_count} guías indexadas.",
            patient_plain_es=patient_note,
            official_source_url=None,
            secondary_matches_es=[],
        )
    ]


def build_drug_guideline_matches(
    drugs: list[NormalizedDrug],
    lang: SupportedLang = "es",
) -> list[DrugGuidelineMatchItem]:
    """Build ordered Drug -> Guideline / Line / Grade list for every active drug in the query."""
    results: list[DrugGuidelineMatchItem] = []
    seen_inns: set[str] = set()
    active_inns = {d.inn_en.lower().strip() for d in drugs if not d.is_paused_by_md and d.resolved}
    for d in drugs:
        if d.is_paused_by_md or not d.resolved:
            continue
        inn = d.inn_en.lower().strip()
        if inn in seen_inns:
            continue
        seen_inns.add(inn)
        disp = get_drug_display_name(d.inn_en, d.inn_es, lang)
        results.extend(
            build_single_drug_guideline_matches(
                inn_en=d.inn_en,
                display_name=disp,
                product_category=d.product_category,
                lang=lang,
                purpose_code=d.purpose_code if d.purpose_user_declared else None,
                regimen_inns=active_inns,
            )
        )
    return results


def match_labs_for_regimen(
    drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
    max_items: int = 8,
    lang: SupportedLang = "es",
) -> list[LabExamReferenceItem]:
    """Match dual-lens No-SaMD laboratory guides relevant to the active regimen."""
    active_drugs = [d for d in drugs if not d.is_paused_by_md]
    inns_to_disp = {d.inn_en: get_drug_display_name(d.inn_en, d.inn_es, lang) for d in active_drugs}
    purposes = {d.purpose_code for d in active_drugs if d.purpose_code}
    chronic_inns = {d.inn_en for d in active_drugs if d.is_chronic}
    is_ckd = profile.has_known_ckd
    is_hepatic = profile.has_known_hepatic_impairment
    is_older_poly = profile.age_band in ("65-79", "80+") and len(active_drugs) >= 4

    # Map actionable PGx findings -> linked Dual-Lens laboratory exams so they surface with priority!
    pgx_linked_exams: dict[str, list[tuple[str, str, bool]]] = {}
    if profile.known_genotypes:
        known_geno_map: dict[str, tuple[str, bool]] = {}
        for g in profile.known_genotypes:
            ng = normalize_pgx_gene(g.gene)
            np = normalize_pgx_phenotype(ng, g.phenotype)
            if np:
                known_geno_map[ng] = (np, g.evidence_status == "exploratory_raw_unconfirmed")
        for d in active_drugs:
            disp_name = inns_to_disp[d.inn_en]
            for cpic_spec in CURATED_CPIC_BY_DRUG.get(d.inn_en, ()):
                gene_key = normalize_pgx_gene(cpic_spec.gene)
                entry = known_geno_map.get(gene_key)
                if not entry:
                    continue
                kp, is_exp = entry
                if kp not in cpic_spec.actionable_phenotypes:
                    continue
                guidance = get_pgx_action_guidance(d.inn_en, gene_key, kp)
                exam_ids = list(guidance.linked_lab_exam_ids) if guidance else []
                if gene_key == "G6PD" and "g6pd_hemolysis_screen" not in exam_ids:
                    exam_ids.append("g6pd_hemolysis_screen")
                for ex_id in exam_ids:
                    pgx_linked_exams.setdefault(ex_id, []).append((disp_name, f"{gene_key} {kp}", is_exp))

    matched: list[tuple[int, LabExamSpec, list[str], str]] = []
    for spec in LAB_EXAMS_CATALOG:
        linked_disp = list(dict.fromkeys(inns_to_disp[inn] for inn in spec.trigger_drug_inns if inn in inns_to_disp))
        pgx_hits = pgx_linked_exams.get(spec.exam_id, [])
        for p_drug_disp, _, _ in pgx_hits:
            if p_drug_disp not in linked_disp:
                linked_disp.append(p_drug_disp)
        purpose_hit = bool(purposes & set(spec.trigger_indications))

        if spec.exam_id == "h_pylori_eradication_test":
            has_hp_combo = (
                "h_pylori" in purposes
                or "bismuth subcitrate" in inns_to_disp
                or ("clarithromycin" in inns_to_disp and "amoxicillin" in inns_to_disp)
            )
            if not has_hp_combo:
                continue
            if not linked_disp:
                linked_disp = [inns_to_disp[d.inn_en] for d in active_drugs if d.purpose_code == "h_pylori"][:3]

        if spec.exam_id == "micronutrients_b12_mg_ferritin":
            has_long_risk = (
                "metformin" in inns_to_disp
                or bool(chronic_inns & {"omeprazole", "esomeprazole", "pantoprazole", "lansoprazole", "rabeprazole"})
                or bool(inns_to_disp.keys() & {"ferrous sulfate", "vitamin b12", "magnesium"})
                or (len(linked_disp) >= 2)
            )
            if not has_long_risk:
                continue

        if spec.exam_id == "qtc_ecg":
            # Derive QT-prolonging drugs dynamically from Cube PD_RISK_TAGS + core set so Wave 5-8 QT agents auto-trigger ECG!
            dynamic_qt_set = {
                inn for inn, tags in PD_RISK_TAGS.items() if "qt_prolongation" in tags
            }
            high_qt = dynamic_qt_set | {
                "amiodarone", "sotalol", "dronedarone", "flecainide", "propafenone", "ranolazine",
                "clarithromycin", "erythromycin", "levofloxacin", "moxifloxacin", "haloperidol",
                "ziprasidone", "citalopram", "escitalopram", "domperidone", "voriconazole",
                "hydroxychloroquine", "nilotinib", "ribociclib", "osimertinib", "fingolimod", "siponimod",
                "bedaquiline", "pretomanid",
            }
            dynamic_qt_hits = list(dict.fromkeys(inns_to_disp[inn] for inn in high_qt if inn in inns_to_disp))
            for h in dynamic_qt_hits:
                if h not in linked_disp:
                    linked_disp.append(h)
            if not (set(inns_to_disp.keys()) & high_qt) and len(linked_disp) < 2 and not purpose_hit:
                continue

        ckd_hit = spec.trigger_on_ckd and is_ckd
        hep_hit = spec.trigger_on_hepatic and is_hepatic
        older_hit = spec.trigger_on_older_adult_polypharmacy and is_older_poly and bool(linked_disp)

        if not linked_disp and not purpose_hit and not (ckd_hit or hep_hit or older_hit) and not pgx_hits:
            continue

        reason = localize_lab_reason(
            linked_drugs=linked_disp,
            has_ckd=ckd_hit,
            has_hepatic=hep_hit,
            has_older_poly=older_hit,
            lang=lang,
        )
        has_confirmed_pgx = any(not is_exp for _, _, is_exp in pgx_hits)
        if pgx_hits:
            pgx_tag_str = ", ".join(dict.fromkeys(tag for _, tag, _ in pgx_hits))
            if has_confirmed_pgx:
                pgx_suffix = (
                    f" · Prioritized by confirmed PGx ({pgx_tag_str})"
                    if lang == "en"
                    else f" · Priorizado por PGx confirmado ({pgx_tag_str})"
                    if lang == "pt"
                    else f" · Priorizado por genotipo confirmado ({pgx_tag_str})"
                )
            else:
                pgx_suffix = (
                    f" · Exploratory unconfirmed PGx signal ({pgx_tag_str})"
                    if lang == "en"
                    else f" · Sinal PGx exploratório não confirmado ({pgx_tag_str})"
                    if lang == "pt"
                    else f" · Señal PGx exploratoria sin confirmar ({pgx_tag_str})"
                )
            reason = f"{reason}{pgx_suffix}"
        pgx_boost = 15 if has_confirmed_pgx else (6 if pgx_hits else 0)
        effective_rank = spec.priority_rank - min(6, max(0, len(linked_disp) - 1) * 3) - pgx_boost
        matched.append((effective_rank, spec, linked_disp, reason))

    matched.sort(key=lambda item: (item[0], item[1].priority_rank))
    return [
        _to_lab_model(spec=spec, linked_drugs_es=linked_disp, linked_reason_es=reason, lang=lang)
        for _, spec, linked_disp, reason in matched[:max_items]
    ]


def _resolve_csv_tokens_to_inns(csv_str: str, country_iso2: str = "CL") -> set[str]:
    """Resolve comma-separated canonical INNs, commercial brands, or FDC combos into canonical lowercase INNs."""
    resolved: set[str] = set()
    for raw_tok in csv_str.split(","):
        tok = raw_tok.strip()
        if not tok:
            continue
        low = tok.lower()
        if low in DRUG_BY_INN_EN:
            resolved.add(low)
            continue
        combo = find_local_combo(tok)
        if combo is not None:
            resolved.update(ci.lower() for ci in combo.ingredients_en)
            continue
        hit, _ = find_local_drug(tok, country_iso2=country_iso2)
        if hit is not None:
            resolved.add(hit.inn_en.lower())
        else:
            resolved.add(low)
    return resolved


def get_guidelines_catalog_payload(
    country_iso2: str = "CL",
    domain: str | None = None,
    include_local_delta: bool = True,
    lang: SupportedLang = "es",
    drug_inns_csv: str | None = None,
) -> dict:
    """Return international clinical guidelines catalog + on-demand 34-country local deltas (ES/EN/PT)."""
    country = get_country(country_iso2)
    domain_clean = (domain or "").strip().lower() or None
    requested_inns = _resolve_csv_tokens_to_inns(drug_inns_csv, country_iso2=country.iso2) if drug_inns_csv else set()

    items: list[ClinicalGuidelineRef] = []
    for spec in INTERNATIONAL_GUIDELINES:
        if domain_clean and spec.domain_code != domain_clean and spec.guideline_id != domain_clean:
            continue
        matched_es: list[str] = []
        if requested_inns:
            hits = sorted(requested_inns & set(spec.trigger_drug_inns))
            if not hits:
                continue
            matched_es = [
                get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es if inn in DRUG_BY_INN_EN else inn.title(), lang)
                for inn in hits
            ]
        items.append(
            _to_guideline_model(
                spec=spec,
                matched_drugs_es=matched_es,
                country_iso2=country.iso2,
                include_local_delta=include_local_delta,
                lang=lang,
            )
        )

    supported_countries = localize_supported_local_countries(
        [
            {"iso2": iso, "name_es": name, "authority_short_es": auth}
            for iso, name, auth in SUPPORTED_LOCAL_DELTA_COUNTRIES
        ],
        lang=lang,
    )
    from app.i18n.catalog_i18n import get_country_display_name

    return {
        "lang": lang,
        "country_iso2": country.iso2,
        "country_name_es": get_country_display_name(country.iso2, country.name_es, lang),
        "include_local_delta": include_local_delta,
        "supported_local_countries": supported_countries,
        "guidelines": items,
    }


def get_lab_reference_catalog_payload(
    drug_inns_csv: str | None = None,
    lang: SupportedLang = "es",
    country_iso2: str = "CL",
) -> dict:
    """Return dual-lens No-SaMD laboratory guides (resolving INNs, commercial brands & FDCs) in ES/EN/PT."""
    general_reason = {
        "es": "Guía educativa y matriz de referencia de catálogo general (No-SaMD).",
        "en": "General catalog educational guide & bibliographic reference matrix (Non-SaMD).",
        "pt": "Guia educativo e matriz de referência bibliográfica do catálogo geral (Não-SaMD).",
    }[lang]
    match_reason = {
        "es": "Coincidencia directa con fármacos consultados.",
        "en": "Direct match with queried medications.",
        "pt": "Correspondência direta com os medicamentos consultados.",
    }[lang]

    if not drug_inns_csv or not drug_inns_csv.strip():
        exams = [
            _to_lab_model(
                spec=spec,
                linked_drugs_es=[],
                linked_reason_es=general_reason,
                lang=lang,
            )
            for spec in LAB_EXAMS_CATALOG
        ]
        return {
            "lang": lang,
            "no_samd_notice_es": NO_SAMD_LAB_NOTICE_BY_LANG[lang],
            "matched_only": False,
            "exams": exams,
        }

    requested = _resolve_csv_tokens_to_inns(drug_inns_csv, country_iso2=country_iso2)
    exams = [
        _to_lab_model(
            spec=spec,
            linked_drugs_es=[
                get_drug_display_name(inn, DRUG_BY_INN_EN[inn].inn_es if inn in DRUG_BY_INN_EN else inn.title(), lang)
                for inn in sorted(requested & set(spec.trigger_drug_inns))
            ],
            linked_reason_es=match_reason,
            lang=lang,
        )
        for spec in LAB_EXAMS_CATALOG
        if requested & set(spec.trigger_drug_inns)
    ]
    return {
        "lang": lang,
        "no_samd_notice_es": NO_SAMD_LAB_NOTICE_BY_LANG[lang],
        "matched_only": True,
        "exams": exams,
    }
