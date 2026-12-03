"""Side-by-Side Same-Family Safe Alternative Comparator evaluated live against the patient's active regimen."""

from __future__ import annotations

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN
from app.schemas import (
    FamilyAlternativeComparison,
    FamilyAlternativeOption,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
)


def _active_inhibitors_for_enzyme(active_drugs: list[NormalizedDrug], enzyme: str) -> list[str]:
    out: list[str] = []
    for d in active_drugs:
        for role in ENZYME_ROLES_BY_DRUG.get(d.inn_en, []):
            if role.enzyme == enzyme and role.role == "inhibitor" and role.strength in ("strong", "moderate"):
                out.append(d.inn_es)
    return out


def build_family_comparisons(
    active_drugs: list[NormalizedDrug],
    interactions: list[InteractionFinding],
    profile: PatientProfileInput,
) -> list[FamilyAlternativeComparison]:
    """Generate up to 2 regimen-aware same-family alternative tables when a real DDI/ACB/renal trigger exists."""
    comparisons: list[FamilyAlternativeComparison] = []
    inns = {d.inn_en for d in active_drugs}
    major_or_mod_inns = {
        inn
        for inter in interactions
        if inter.actionability_tier in ("avoid_modify", "adjust_monitor")
        for inn in inter.involved_drugs_en
    }

    # 1. PPI / Gastroprotection Family (triggered by Clopidogrel + Omeprazole/Esomeprazole OR chronic PPI)
    ppi_present = [d for d in active_drugs if d.inn_en in ("omeprazole", "esomeprazole", "lansoprazole")]
    if ppi_present and ("clopidogrel" in inns or any(p.inn_en in major_or_mod_inns for p in ppi_present)):
        trig = ppi_present[0]
        has_clopi = "clopidogrel" in inns
        is_es = profile.country_iso2.upper() == "ES"
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_gastroprotection",
                family_label_es="Protectores gástricos (IBP y Famotidina)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=(
                    "Choque CYP2C19 con Clopidogrel: omeprazol y esomeprazol frenan su activación."
                    if has_clopi
                    else f"Alternativas de menor interacción metabólica frente a {trig.inn_es}."
                ),
                options=[
                    FamilyAlternativeOption(
                        inn_es="Omeprazol",
                        inn_en="omeprazole",
                        is_current_in_regimen="omeprazole" in inns,
                        has_cyp_clash=has_clopi,
                        cyp_note_es="Inhibidor CYP2C19 (evitar con clopidogrel)" if has_clopi else "Depende de CYP2C19",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Financiado SNS / Genérico universal",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Esomeprazol",
                        inn_en="esomeprazole",
                        is_current_in_regimen="esomeprazole" in inns,
                        has_cyp_clash=has_clopi,
                        cyp_note_es="Inhibidor CYP2C19 (evitar con clopidogrel)" if has_clopi else "Depende de CYP2C19",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Financiado SNS / Amplio en LATAM",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Pantoprazol",
                        inn_en="pantoprazole",
                        is_current_in_regimen="pantoprazole" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Mínima inhibición CYP2C19 (preferido con clopidogrel)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Financiado SNS / Genérico accesible" if is_es else "Genérico habitual en LATAM",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Rabeprazol",
                        inn_en="rabeprazole",
                        is_current_in_regimen="rabeprazole" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Vía mayoritariamente no enzimática (menor variabilidad CYP2C19)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Financiado SNS" if is_es else "Disponibilidad variable (menor cobertura pública)",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Famotidina",
                        inn_en="famotidine",
                        is_current_in_regimen="famotidine" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Sin choque CYP2C19 (útil en síntomas leves o desescalada de IBP)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Ajustar si ERC moderada/grave" if profile.renal_status != "normal" else "Habitual",
                        public_formulary_es="Genérico económico en España y LATAM",
                    ),
                ],
                shared_decision_note_es=(
                    "Tabla comparativa orientativa (CPIC/ESC) para conversar con tu médico o farmacéutico; no cambies tu protector gástrico sin confirmación."
                ),
            )
        )

    formulary_tag = (
        "Genérico universal (SNS)"
        if profile.country_iso2 == "ES"
        else ("Genérico universal (CESFAM / Red pública)" if profile.country_iso2 == "CL" else "Genérico universal en red pública")
    )

    # 2. Statins Family (triggered when Simvastatin or Atorvastatin hits a CYP3A4 inhibitor or Colchicine!)
    cyp3a4_inhibs = _active_inhibitors_for_enzyme(active_drugs, "CYP3A4")
    has_colchicine = "colchicine" in inns
    statin_present = [d for d in active_drugs if d.inn_en in ("simvastatin", "atorvastatin")]
    if statin_present and (cyp3a4_inhibs or has_colchicine or any(s.inn_en in major_or_mod_inns for s in statin_present)):
        trig = statin_present[0]
        partners = list(cyp3a4_inhibs[:2]) + (["Colchicina"] if has_colchicine else [])
        inh_txt = ", ".join(partners) if partners else "fármacos concomitantes"
        has_short_abx = "clarithromycin" in inns
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_statins",
                family_label_es="Estatinas (colesterol y protección cardiovascular)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"Interacción CYP3A4/SLCO1B1 con {inh_txt}: algunas estatinas evitan la vía CYP3A4.",
                options=[
                    FamilyAlternativeOption(
                        inn_es="Simvastatina",
                        inn_en="simvastatin",
                        is_current_in_regimen="simvastatin" in inns,
                        has_cyp_clash=bool(partners),
                        cyp_note_es=f"Sustrato CYP3A4 muy sensible (choque con {inh_txt})" if partners else "Vía CYP3A4 + SLCO1B1",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Genérico universal",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Atorvastatina",
                        inn_en="atorvastatin",
                        is_current_in_regimen="atorvastatin" in inns,
                        has_cyp_clash=bool(partners),
                        cyp_note_es=f"Sustrato CYP3A4 (vigilar/pausar con {inh_txt})" if partners else "Vía CYP3A4",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste renal (ventaja en función renal reducida)",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Rosuvastatina",
                        inn_en="rosuvastatin",
                        is_current_in_regimen="rosuvastatin" in inns,
                        has_cyp_clash=False,
                        cyp_note_es=f"NO depende de CYP3A4 (menor interferencia con {inh_txt})",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Limitar dosis máxima si función renal grave" if profile.renal_status == "severe_ckd" else "Habitual",
                        public_formulary_es="Genérico disponible en España y LATAM",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Pravastatina",
                        inn_en="pravastatin",
                        is_current_in_regimen="pravastatin" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Sin metabolismo CYP3A4 (perfil muy limpio en polimedicados)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Iniciar dosis baja si función renal grave" if profile.renal_status == "severe_ckd" else "Habitual",
                        public_formulary_es="Genérico accesible (potencia moderada)",
                    ),
                ],
                shared_decision_note_es=(
                    "En tratamientos antibióticos cortos (7–14 días) muchos médicos optan por una pausa temporal breve de la estatina en vez de cambiarla; consultar siempre."
                    if has_short_abx
                    else f"Comenta con tu médico si conviene mantener vigilancia muscular o valorar una estatina con menor interacción junto a {inh_txt}."
                ),
            )
        )

    # 3. SSRI Antidepressants Family (triggered by CYP2D6 clash, high ACB paroxetine, or QT risk)
    ssri_present = [d for d in active_drugs if d.inn_en in ("fluoxetine", "paroxetine", "citalopram", "escitalopram")]
    has_2d6_victim = bool(inns & {"tramadol", "codeine", "tamoxifen", "metoprolol"})
    has_other_qt = any("qt_prolongation" in PD_RISK_TAGS.get(d.inn_en, set()) and d.inn_en not in ("citalopram", "escitalopram") for d in active_drugs)
    if ssri_present and (has_2d6_victim or "paroxetine" in inns or has_other_qt):
        trig = ssri_present[0]
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_ssri",
                family_label_es="Antidepresivos ISRS (perfil de interacciones, QT y carga anticolinérgica)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es="Diferencias marcadas en inhibición CYP2D6, carga anticolinérgica (ACB) y efecto QT dentro de la misma familia.",
                options=[
                    FamilyAlternativeOption(
                        inn_es="Fluoxetina",
                        inn_en="fluoxetine",
                        is_current_in_regimen="fluoxetine" in inns,
                        has_cyp_clash=has_2d6_victim,
                        cyp_note_es="Inhibidor CYP2D6 potente + lavado 5 semanas" if has_2d6_victim else "Inhibidor CYP2D6 potente",
                        acb_score=ACB_SCORE_BY_INN.get("fluoxetine", 1),
                        qt_risk_es="Bajo-Moderado",
                        renal_note_es="Habitual",
                        public_formulary_es="Genérico universal",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Paroxetina",
                        inn_en="paroxetine",
                        is_current_in_regimen="paroxetine" in inns,
                        has_cyp_clash=has_2d6_victim,
                        cyp_note_es="Inhibidor CYP2D6 potente + ACB alto (evitar en mayores)" if has_2d6_victim else "Inhibidor CYP2D6 potente",
                        acb_score=ACB_SCORE_BY_INN.get("paroxetine", 3),
                        qt_risk_es="Bajo",
                        renal_note_es="Ajustar en ERC grave",
                        public_formulary_es="Genérico universal",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Escitalopram",
                        inn_en="escitalopram",
                        is_current_in_regimen="escitalopram" in inns,
                        has_cyp_clash=has_other_qt,
                        cyp_note_es="Bajo CYP2D6, pero suma riesgo QT (tope 10 mg en >60 años)" if has_other_qt else "Mínimo CYP2D6 (depende de CYP2C19)",
                        acb_score=ACB_SCORE_BY_INN.get("escitalopram", 1),
                        qt_risk_es="Moderado (dosis-dependiente)",
                        renal_note_es="Habitual",
                        public_formulary_es="Genérico amplio en ES y LATAM",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Sertralina",
                        inn_en="sertraline",
                        is_current_in_regimen="sertraline" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Perfil de interacciones CYP más limpio (preferido en polimedicados/cardiología)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste renal",
                        public_formulary_es=formulary_tag,
                    ),
                ],
                shared_decision_note_es=(
                    "NUNCA suspendas ni cambies un antidepresivo de golpe (requiere transición gradual supervisada por médico)."
                ),
            )
        )

    # 4. Analgesics / NSAIDs Family (triggered by Triple Whammy, GI bleed combo, CKD, or NSAID allergy)
    nsaid_present = [d for d in active_drugs if "nsaid" in PD_RISK_TAGS.get(d.inn_en, set())]
    has_bleed_or_renal = (
        profile.renal_status != "normal"
        or "nsaid_aspirin" in profile.allergies
        or any(n.inn_en in major_or_mod_inns for n in nsaid_present)
    )
    if nsaid_present and has_bleed_or_renal and len(comparisons) < 2:
        trig = nsaid_present[0]
        is_pediatric = profile.age_band == "0-17"
        is_migraine_like = (
            trig.purpose_code == "neuropathic_pain"
            or bool(inns & {"ergotamine", "sumatriptan"})
            or (trig.inn_en == "dexketoprofen" and bool(inns & {"olanzapine", "duloxetine", "zolpidem"}))
        )
        analgesic_opts = [
            FamilyAlternativeOption(
                inn_es=trig.inn_es,
                inn_en=trig.inn_en,
                is_current_in_regimen=True,
                has_cyp_clash=True,
                cyp_note_es="Sube presión, reduce flujo renal y aumenta riesgo de sangrado gástrico",
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Evitar en función renal reducida / Triple Whammy",
                public_formulary_es="Genérico / Farmacia",
            ),
            FamilyAlternativeOption(
                inn_es="Paracetamol",
                inn_en="acetaminophen",
                is_current_in_regimen="acetaminophen" in inns,
                has_cyp_clash=False,
                cyp_note_es=(
                    "Sin daño gástrico ni renal agudo; en menores calcular siempre la dosis en mg/kg según peso con pediatra"
                    if is_pediatric
                    else "Sin daño gástrico ni renal agudo; no sube la presión (respetar tope hepático ≤3 g/día en adultos)"
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Opción preferente para el riñón",
                public_formulary_es="Genérico universal",
            ),
        ]
        if not is_pediatric and not is_migraine_like:
            analgesic_opts.append(
                FamilyAlternativeOption(
                    inn_es="Analgésico tópico (gel local)",
                    inn_en="topical_nsaid",
                    is_current_in_regimen=False,
                    has_cyp_clash=False,
                    cyp_note_es="Absorción sistémica mínima en dolores articulares localizados (rodilla/manos)",
                    acb_score=0,
                    qt_risk_es="Bajo",
                    renal_note_es="Menor impacto renal que vía oral",
                    public_formulary_es="Disponible en farmacia (confirmar si hay alergia a AINEs)",
                )
            )
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_analgesics",
                family_label_es="Opciones para el dolor (balance estómago, riñón y presión arterial)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"{trig.inn_es} interactúa con tu perfil o medicación actual.",
                options=analgesic_opts,
                shared_decision_note_es=(
                    "Comenta con tu médico o farmacéutico el analgésico más seguro para tu tipo de dolor y confirma no duplicar paracetamol con antigripales."
                ),
            )
        )

    return comparisons[:2]
