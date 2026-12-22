"""Side-by-Side Same-Family Safe Alternative Comparator evaluated live against the patient's active regimen."""

from __future__ import annotations

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.ddi_curated import find_curated_ddi
from app.data.drugs_es import DRUG_BY_INN_EN, find_local_drug
from app.engine.burden_and_allergies import ACB_SCORE_BY_INN
from app.schemas import (
    FamilyAlternativeComparison,
    FamilyAlternativeOption,
    InteractionFinding,
    NormalizedDrug,
    PatientProfileInput,
)


def _has_allergy(profile: PatientProfileInput, *tokens: str) -> bool:
    return any(any(tok in al.lower() for tok in tokens) for al in profile.allergies)


def _active_inhibitors_for_enzyme(active_drugs: list[NormalizedDrug], enzyme: str) -> list[str]:
    out: list[str] = []
    for d in active_drugs:
        for role in ENZYME_ROLES_BY_DRUG.get(d.inn_en, []):
            if role.enzyme == enzyme and role.role == "inhibitor" and role.strength in ("strong", "moderate"):
                out.append(d.inn_es)
    return out


_FORMULATION_SUFFIXES = (" tópico", " tópica", " oral", " gel", " nasal")

_THERAPEUTIC_FUNCTION_BY_FAMILY_ES: dict[str, str] = {
    "family_gastroprotection": "Supresión ácida / gastroprotección",
    "family_statins": "Control de colesterol LDL / prevención cardiovascular",
    "family_ssri": "Antidepresivo / ansiolítico serotoninérgico (ISRS)",
    "family_analgesics": "Analgesia / control del dolor",
    "family_antibiotics": "Terapia antibiótica (según foco infeccioso)",
    "family_ccb_bp": "Control de presión arterial / calcioantagonista",
    "family_antiepileptics": "Control antiepiléptico / estabilización neuronal",
    "family_antihistamines": "Alivio alérgico / bloqueo histaminérgico H1",
    "family_antifungals": "Tratamiento antifúngico (según localización)",
}

_MECHANISM_BY_INN_ES: dict[str, str] = {
    "fexuprazan": "Bloqueador ácido competitivo de potasio (P-CAB) · sin inhibición CYP2C19 (vía CYP3A4)",
    "rabeprazole": "IBP con metabolismo mayoritariamente no enzimático (mínima interacción CYP2C19)",
    "pantoprazole": "IBP de mínima inhibición CYP2C19",
    "famotidine": "Antagonista de receptores H2 · sin inhibición CYP2C19",
    "omeprazole": "IBP con inhibición significativa de CYP2C19",
    "esomeprazole": "IBP (S-isómero) con inhibición significativa de CYP2C19",
    "lansoprazole": "IBP metabolizado por CYP2C19/CYP3A4",
    "rosuvastatin": "Estatina hidrofílica (inhibidor HMG-CoA reductasa sin dependencia CYP3A4)",
    "pravastatin": "Estatina hidrofílica de eliminación no dependiente de CYP450",
    "pitavastatin": "Estatina con metabolismo CYP mínimo (vía glucuronidación)",
    "simvastatin": "Estatina lipofílica altamente dependiente de CYP3A4 y SLCO1B1",
    "atorvastatin": "Estatina lipofílica metabolizada por CYP3A4",
    "sertraline": "ISRS con perfil mínimo sobre CYP2D6 y bajo impacto en QT",
    "escitalopram": "ISRS selectivo de bajo impacto CYP2D6 (vigilar QT dosis-dependiente)",
    "fluoxetine": "ISRS inhibidor potente de CYP2D6 con vida media muy prolongada",
    "paroxetine": "ISRS inhibidor potente de CYP2D6 con alta carga anticolinérgica (ACB 3)",
    "acetaminophen": "Analgésico/antipirético central no AINE (respeta mucosa gástrica y flujo renal)",
    "topical_nsaid": "Antiinflamatorio tópico de acción local con mínima absorción sistémica",
    "azithromycin": "Macrólido azálido sin inhibición CYP3A4 (vigilar QT si hay otros fármacos QT)",
    "doxycycline": "Tetraciclina sin inhibición CYP3A4 ni prolongación QT",
    "amoxicillin": "Betalactámico (penicilina) sin inhibición CYP450 ni efecto QT",
    "amlodipine": "Calcioantagonista dihidropiridínico periférico (sin bloqueo AV ni inhibición CYP3A4/P-gp)",
    "losartan": "Antagonista de receptores AT1 de angiotensina II (ARA-II) sin inhibición CYP3A4",
    "levetiracetam": "Modulador de proteína vesicular sináptica SV2A (cero inducción/inhibición CYP450)",
    "lamotrigine": "Bloqueador de canales de sodio dependientes de voltaje sin inducción CYP3A4",
    "bilastine": "Antihistamínico H1 2.ª generación no sedante (sin metabolismo CYP ni carga ACB)",
    "cetirizine": "Antihistamínico H1 2.ª generación selectivo (sin vía CYP3A4 ni prolongación QT)",
    "fexofenadine": "Antihistamínico H1 2.ª generación periférico (sin paso BHE, sin CYP, ACB 0)",
    "clotrimazole": "Antifúngico tópico/local sin absorción sistémica (cero bloqueo CYP3A4/2C9)",
    "terbinafine": "Alilamina inhibidora de escualeno epoxidasa (sin bloqueo CYP3A4 ni CYP2C9)",
}


def _resolve_selectable_queries(opt: FamilyAlternativeOption) -> list[str]:
    """Return concrete, locally resolvable drug names for interactive re-analysis (zero unresolved inputs)."""
    if opt.inn_en in ("topical_nsaid",):
        return []
    resolved: list[str] = []
    seen_inns: set[str] = set()
    for raw_part in opt.inn_es.split("/"):
        cleaned = raw_part.split("(")[0].strip()
        low = cleaned.lower()
        for suf in _FORMULATION_SUFFIXES:
            if low.endswith(suf):
                cleaned = cleaned[: -len(suf)].strip()
                low = cleaned.lower()
                break
        if not cleaned:
            continue
        hit, _ = find_local_drug(cleaned)
        if hit is not None and hit.inn_en not in seen_inns:
            seen_inns.add(hit.inn_en)
            resolved.append(cleaned)
    if not resolved and opt.inn_en in DRUG_BY_INN_EN:
        fallback_es = DRUG_BY_INN_EN[opt.inn_en].inn_es.split(" (")[0].strip()
        if fallback_es:
            resolved.append(fallback_es)
    return resolved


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

    # 1. PPI / Gastroprotection Family (triggered by Clopidogrel + Omeprazole/Esomeprazole OR acid-dependent drugs like Dasatinib OR chronic PPI)
    _ACID_DEPENDENT_INNS = {
        "dasatinib",
        "erlotinib",
        "gefitinib",
        "ketoconazole",
        "itraconazole",
        "atazanavir",
        "rilpivirine",
        "pazopanib",
        "posaconazole",
    }
    acid_dep_hit = inns & _ACID_DEPENDENT_INNS
    has_mmf = "mycophenolate" in inns
    ppi_present = [d for d in active_drugs if d.inn_en in ("omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole")]
    if ppi_present and ("clopidogrel" in inns or bool(acid_dep_hit) or has_mmf or any(p.inn_en in major_or_mod_inns for p in ppi_present)):
        trig = ppi_present[0]
        has_clopi = "clopidogrel" in inns
        has_acid_dep = bool(acid_dep_hit)
        acid_dep_names = ", ".join(
            d.inn_es.split(" (")[0] for d in active_drugs if d.inn_en in acid_dep_hit
        )
        is_es = profile.country_iso2.upper() == "ES"
        gastro_options = [
            FamilyAlternativeOption(
                inn_es="Omeprazol",
                inn_en="omeprazole",
                is_current_in_regimen="omeprazole" in inns,
                has_cyp_clash=has_clopi or has_acid_dep or has_mmf,
                cyp_note_es=(
                    f"CONTRAINDICADO con {acid_dep_names}: bloquea ácido gástrico y anula su absorción"
                    if has_acid_dep
                    else (
                        "Reduce 30–50 % la absorción de Micofenolato mofetilo (MMF) por pH gástrico"
                        if has_mmf
                        else ("Inhibidor CYP2C19 (evitar con clopidogrel)" if has_clopi else "Depende de CYP2C19")
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Habitual",
                public_formulary_es="Financiado SNS / Genérico universal",
            ),
            FamilyAlternativeOption(
                inn_es="Esomeprazol",
                inn_en="esomeprazole",
                is_current_in_regimen="esomeprazole" in inns,
                has_cyp_clash=has_clopi or has_acid_dep or has_mmf,
                cyp_note_es=(
                    f"CONTRAINDICADO con {acid_dep_names}: bloquea ácido gástrico y anula su absorción"
                    if has_acid_dep
                    else (
                        "Persiste choque con Micofenolato mofetilo (MMF): cualquier IBP eleva el pH gástrico"
                        if has_mmf
                        else ("Inhibidor CYP2C19 (evitar con clopidogrel)" if has_clopi else "Depende de CYP2C19")
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Habitual",
                public_formulary_es="Financiado SNS / Amplio en LATAM",
            ),
            FamilyAlternativeOption(
                inn_es="Pantoprazol",
                inn_en="pantoprazole",
                is_current_in_regimen="pantoprazole" in inns,
                has_cyp_clash=has_acid_dep or has_mmf,
                cyp_note_es=(
                    f"CONTRAINDICADO con {acid_dep_names}: cualquier IBP eleva el pH gástrico >24 h"
                    if has_acid_dep
                    else (
                        "Persiste choque con Micofenolato mofetilo (MMF): el aumento de pH reduce su absorción"
                        if has_mmf
                        else "Mínima inhibición CYP2C19 (preferido con clopidogrel)"
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Habitual",
                public_formulary_es="Financiado SNS / Genérico accesible" if is_es else "Genérico habitual en LATAM",
            ),
            FamilyAlternativeOption(
                inn_es="Rabeprazol",
                inn_en="rabeprazole",
                is_current_in_regimen="rabeprazole" in inns,
                has_cyp_clash=has_acid_dep or has_mmf,
                cyp_note_es=(
                    f"CONTRAINDICADO con {acid_dep_names}: cualquier IBP eleva el pH gástrico >24 h"
                    if has_acid_dep
                    else (
                        "Persiste choque con Micofenolato mofetilo (MMF): supresión ácida sostenida de IBP"
                        if has_mmf
                        else "Vía mayoritariamente no enzimática (menor variabilidad CYP2C19)"
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Habitual",
                public_formulary_es="Financiado SNS" if is_es else "Disponibilidad variable (menor cobertura pública)",
            ),
            FamilyAlternativeOption(
                inn_es="Famotidina",
                inn_en="famotidine",
                is_current_in_regimen="famotidine" in inns,
                has_cyp_clash=has_acid_dep,
                cyp_note_es=(
                    f"EVITAR con {acid_dep_names}: anti-H2 reduce marcadamente su absorción (preferir antiácido local separado ≥2 h)"
                    if has_acid_dep
                    else (
                        "Alternativa anti-H2 sin impacto significativo sobre la disolución de Micofenolato (MMF)"
                        if has_mmf
                        else "Sin choque CYP2C19 (útil en síntomas leves o desescalada de IBP)"
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Ajustar si ERC moderada/grave" if profile.has_known_ckd else "Habitual",
                public_formulary_es="Genérico económico en España y LATAM",
            ),
            FamilyAlternativeOption(
                inn_es="Fexuprazán (P-CAB)",
                inn_en="fexuprazan",
                is_current_in_regimen="fexuprazan" in inns,
                has_cyp_clash=has_acid_dep or has_mmf or bool(_active_inhibitors_for_enzyme(active_drugs, "CYP3A4")),
                cyp_note_es=(
                    f"CONTRAINDICADO con {acid_dep_names}: supresión ácida potente (anula absorción dependiente de pH)"
                    if has_acid_dep
                    else (
                        "Persiste choque con Micofenolato mofetilo (MMF): supresión ácida P-CAB muy potente"
                        if has_mmf
                        else "Sin choque CYP2C19 (vía CYP3A4; no depende de ayunas estrictas; vigilar fármacos dependientes de pH ácido)"
                    )
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Habitual",
                public_formulary_es="Lanzamiento moderno LATAM (Fexuclue®)",
            ),
        ]
        # Double-check live DDI against all non-PPI partners so no gastro option slips past a real curated DDI
        non_gastro_partners = [
            d for d in active_drugs
            if d.inn_en not in ("omeprazole", "esomeprazole", "lansoprazole", "pantoprazole", "rabeprazole", "famotidine", "fexuprazan")
        ]
        for gopt in gastro_options:
            if gopt.has_cyp_clash or gopt.is_current_in_regimen:
                continue
            for od in non_gastro_partners:
                hit = find_curated_ddi(gopt.inn_en, od.inn_en)
                if hit and hit.severity in ("major", "moderate"):
                    gopt.has_cyp_clash = True
                    gopt.cyp_note_es = f"Cruce {hit.severity} con {od.inn_es.split(' (')[0]}: {hit.title_es}"
                    break
        if has_acid_dep:
            gastro_options.append(
                FamilyAlternativeOption(
                    inn_es="Antiácido local (Almagato / Al-Mg, separado ≥2 h)",
                    inn_en="almagate",
                    is_current_in_regimen=False,
                    has_cyp_clash=False,
                    cyp_note_es=f"Única opción gástrica compatible con {acid_dep_names}: administrar estrictamente ≥2 h antes o después",
                    acb_score=0,
                    qt_risk_es="Bajo",
                    renal_note_es="Precaución con magnesio/aluminio si ERC grave",
                    public_formulary_es="Farmacia / Genérico amplio en España y LATAM",
                )
            )
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_gastroprotection",
                family_label_es="Protectores gástricos (IBP, P-CAB, Famotidina y antiácido local)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=(
                    f"Fármaco dependiente de acidez gástrica ({acid_dep_names}): TODOS los IBP, P-CAB y anti-H2 están contraindicados."
                    if has_acid_dep
                    else (
                        "Choque de pH gástrico con Micofenolato mofetilo (MMF): todos los IBP y P-CAB reducen su absorción; Famotidina (anti-H2) o Micofenolato sódico (EC-MPS) evitan el choque."
                        if has_mmf
                        else (
                            "Choque CYP2C19 con Clopidogrel: omeprazol y esomeprazol frenan su activación."
                            if has_clopi
                            else f"Alternativas de menor interacción metabólica frente a {trig.inn_es}."
                        )
                    )
                ),
                options=gastro_options,
                shared_decision_note_es=(
                    "Tabla comparativa orientativa (FDA/EMA/CPIC) para conversar con tu médico o farmacéutico; no cambies tu protector gástrico sin confirmación."
                ),
            )
        )

    formulary_tag = (
        "Genérico universal (SNS)"
        if profile.country_iso2 == "ES"
        else ("Genérico universal (CESFAM / Red pública)" if profile.country_iso2 == "CL" else "Genérico universal en red pública")
    )

    # 2. Statins Family (triggered when Simvastatin or Atorvastatin hits a CYP3A4 inhibitor, Amlodipine, Ranolazine, or Colchicine!)
    cyp3a4_inhibs = _active_inhibitors_for_enzyme(active_drugs, "CYP3A4")
    has_colchicine = "colchicine" in inns
    has_ranolazine = "ranolazine" in inns
    has_amlodipine_simva = "amlodipine" in inns and "simvastatin" in inns
    statin_present = [d for d in active_drugs if d.inn_en in ("simvastatin", "atorvastatin")]
    if statin_present and (cyp3a4_inhibs or has_amlodipine_simva or has_colchicine or has_ranolazine or any(s.inn_en in major_or_mod_inns for s in statin_present)):
        trig = statin_present[0]
        partners = (
            list(cyp3a4_inhibs[:2])
            + (["Amlodipino (tope ≤20 mg/d)"] if has_amlodipine_simva and "Amlodipino" not in cyp3a4_inhibs else [])
            + (["Ranolazina"] if has_ranolazine and "Ranolazina" not in cyp3a4_inhibs else [])
            + (["Colchicina"] if has_colchicine else [])
        )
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
                        has_cyp_clash=True,
                        cyp_note_es=f"Sustrato CYP3A4 muy sensible (choque con {inh_txt})" if partners else "Vía CYP3A4 + SLCO1B1 (no sustituye a atorvastatina/rosuvastatina para evitar interacciones)",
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
                    FamilyAlternativeOption(
                        inn_es="Pitavastatina",
                        inn_en="pitavastatin",
                        is_current_in_regimen="pitavastatin" in inns,
                        has_cyp_clash="cyclosporine" in inns,
                        cyp_note_es="Evitar con ciclosporina (SLCO1B1)" if "cyclosporine" in inns else "Mínimo CYP3A4 (buena alternativa en polimedicados)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Ajustar tope si ERC grave" if profile.renal_status == "severe_ckd" else "Habitual",
                        public_formulary_es="Disponible en España (Livazo®) y LATAM (Livalo®)",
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
    has_2d6_victim = bool(inns & {"tramadol", "codeine", "tamoxifen", "metoprolol", "atomoxetine", "vortioxetine", "brexpiprazole", "propafenone", "flecainide", "risperidone"})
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
                        has_cyp_clash="tramadol" in inns,
                        cyp_note_es=(
                            "Resuelve CYP2D6 y QT, PERO mantiene riesgo serotoninérgico con Tramadol (valorar sustituir también el analgésico)"
                            if "tramadol" in inns
                            else "Perfil de interacciones CYP más limpio (preferido en polimedicados/cardiología)"
                        ),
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
        profile.has_known_ckd
        or "nsaid_aspirin" in profile.allergies
        or any(n.inn_en in major_or_mod_inns for n in nsaid_present)
    )
    if nsaid_present and has_bleed_or_renal and len(comparisons) < 4:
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

    # 5. Macrolide / Antibiotic CYP3A4 or QT Clash Family
    macrolide_present = [d for d in active_drugs if d.inn_en in ("clarithromycin", "erythromycin", "moxifloxacin", "ciprofloxacin")]
    if macrolide_present and any(m.inn_en in major_or_mod_inns for m in macrolide_present) and len(comparisons) < 4:
        trig = macrolide_present[0]
        has_qt_partner = any(
            "qt_prolongation" in PD_RISK_TAGS.get(d.inn_en, set()) and d.inn_en != trig.inn_en
            for d in active_drugs
        )
        pen_allergy = _has_allergy(profile, "penicillin", "betalactam")
        abx_opts = [
            FamilyAlternativeOption(
                inn_es=trig.inn_es,
                inn_en=trig.inn_en,
                is_current_in_regimen=True,
                has_cyp_clash=True,
                cyp_note_es="Inhibidor CYP3A4/CYP1A2 o riesgo QT con tu esquema actual",
                acb_score=0,
                qt_risk_es="Alto" if trig.inn_en in ("moxifloxacin", "clarithromycin", "erythromycin") else "Moderado",
                renal_note_es="Ajustar según TFG si procede",
                public_formulary_es=formulary_tag,
            ),
            FamilyAlternativeOption(
                inn_es="Azitromicina",
                inn_en="azithromycin",
                is_current_in_regimen="azithromycin" in inns,
                has_cyp_clash=has_qt_partner,
                cyp_note_es=(
                    "Sin bloqueo CYP3A4, PERO suma riesgo QT con tu esquema actual (evitar si hay QT alto)"
                    if has_qt_partner
                    else "Sin inhibición CYP3A4/1A2 (evita choques con estatinas, ACOD, colchicina o calcioantagonistas)"
                ),
                acb_score=0,
                qt_risk_es="Moderado (evitar si hay otros QT)" if has_qt_partner else "Moderado",
                renal_note_es="Sin ajuste renal habitual",
                public_formulary_es=formulary_tag,
            ),
            FamilyAlternativeOption(
                inn_es="Doxiciclina",
                inn_en="doxycycline",
                is_current_in_regimen="doxycycline" in inns,
                has_cyp_clash=profile.pregnant or profile.age_band == "0-17",
                cyp_note_es=(
                    "Evitar en embarazo o menores de 8 años"
                    if (profile.pregnant or profile.age_band == "0-17")
                    else "Sin inhibición CYP3A4 ni prolongación QT (útil en foco respiratorio/atípico; separar de calcio/hierro)"
                ),
                acb_score=0,
                qt_risk_es="Bajo",
                renal_note_es="Sin ajuste renal",
                public_formulary_es=formulary_tag,
            ),
        ]
        if not pen_allergy:
            abx_opts.append(
                FamilyAlternativeOption(
                    inn_es="Amoxicilina",
                    inn_en="amoxicillin",
                    is_current_in_regimen="amoxicillin" in inns,
                    has_cyp_clash=False,
                    cyp_note_es="Sin inhibición CYP3A4/1A2 ni efecto QT (valorar según bacteria/foco infeccioso)",
                    acb_score=0,
                    qt_risk_es="Bajo",
                    renal_note_es="Ajustar intervalo si ERC grave" if profile.renal_status == "severe_ckd" else "Habitual",
                    public_formulary_es=formulary_tag,
                )
            )
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_antibiotics",
                family_label_es="Antibióticos con menor riesgo de cruce metabólico o QT (según foco infeccioso)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"{trig.inn_es} genera cruce CYP o QT con tus medicamentos crónicos; la elección depende del foco infeccioso.",
                options=abx_opts,
                shared_decision_note_es="El antibiótico adecuado depende siempre del diagnóstico y alergias; consultar al prescriptor antes de cambiar.",
            )
        )

    # 6. Calcium Channel Blockers / Antihypertensives (Verapamil/Diltiazem/Lercanidipine clash OR Thiazide/RAAS clash with Lithium -> Amlodipine)
    # Do NOT trigger when the only clash involving the CCB is an OTC decongestant (Pseudoephedrine/Phenylephrine)!
    ccb_clash = [d for d in active_drugs if d.inn_en in ("verapamil", "diltiazem", "lercanidipine", "nifedipine")]
    lithium_bp_clash = (
        [
            d
            for d in active_drugs
            if d.inn_en in ("hydrochlorothiazide", "chlorthalidone", "indapamide", "enalapril", "losartan", "valsartan", "ramipril", "candesartan", "telmisartan")
        ]
        if "lithium" in inns
        else []
    )
    ccb_non_decong_clash = any(
        inter.actionability_tier in ("avoid_modify", "adjust_monitor")
        and bool(set(inter.involved_drugs_en) & {c.inn_en for c in ccb_clash})
        and not bool(set(inter.involved_drugs_en) & {"pseudoephedrine", "phenylephrine"})
        for inter in interactions
    )
    if ((ccb_clash and ccb_non_decong_clash) or lithium_bp_clash) and len(comparisons) < 4:
        trig = ccb_clash[0] if (ccb_clash and ccb_non_decong_clash) else lithium_bp_clash[0]
        is_lithium_trigger = "lithium" in inns and trig in lithium_bp_clash
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_ccb_bp",
                family_label_es="Calcioantagonistas y antihipertensivos (interacciones CYP3A4, litemia y ritmo cardíaco)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=(
                    f"{trig.inn_es} reduce la excreción renal de Litio y eleva el riesgo de intoxicación; Amlodipino no altera la litemia."
                    if is_lithium_trigger
                    else f"{trig.inn_es} interactúa por vía CYP3A4, P-gp o bloqueo AV con tu esquema actual."
                ),
                options=[
                    FamilyAlternativeOption(
                        inn_es=trig.inn_es,
                        inn_en=trig.inn_en,
                        is_current_in_regimen=True,
                        has_cyp_clash=True,
                        cyp_note_es=(
                            "Eleva litemia (riesgo de toxicidad por Litio)"
                            if is_lithium_trigger
                            else ("Inhibidor moderado CYP3A4/P-gp y frena conducción AV" if trig.inn_en in ("verapamil", "diltiazem") else "Sustrato CYP3A4 muy sensible")
                        ),
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Vigilar litemia y función renal" if is_lithium_trigger else "Habitual",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Amlodipino",
                        inn_en="amlodipine",
                        is_current_in_regimen="amlodipine" in inns,
                        has_cyp_clash="simvastatin" in inns,
                        cyp_note_es=(
                            "NO eleva niveles de Litio (elección antihipertensiva segura junto a Litio)"
                            if is_lithium_trigger
                            else ("NO frena el pulso ni inhibe fuertemente CYP3A4 (limitar simvastatina ≤20 mg)" if "simvastatin" in inns else "NO inhibe CYP3A4/P-gp ni produce bloqueo AV (perfil muy limpio en polimedicados)")
                        ),
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste renal",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Losartán / Candesartán (ARA-II)",
                        inn_en="losartan",
                        is_current_in_regimen="losartan" in inns or "candesartan" in inns,
                        has_cyp_clash=profile.pregnant or "lithium" in inns or bool(inns & {"enalapril", "lisinopril", "ramipril", "perindopril", "sacubitril/valsartan"}),
                        cyp_note_es=(
                            "Evitar con Litio (también eleva litemia)"
                            if "lithium" in inns
                            else ("Contraindicado en embarazo o si ya tomas IECA/Entresto" if (profile.pregnant or bool(inns & {"enalapril", "lisinopril", "ramipril", "perindopril", "sacubitril/valsartan"})) else "Alternativa antihipertensiva sin bloqueo CYP3A4 ni bradicardia")
                        ),
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Controlar potasio y creatinina",
                        public_formulary_es=formulary_tag,
                    ),
                ],
                shared_decision_note_es="La sustitución depende de si se indica para hipertensión, angina o control de frecuencia cardíaca; confirmar con cardiología/médico.",
            )
        )

    # 7. Antiepileptics (Strong Inducers OR Valproate in pregnancy -> Levetiracetam/Lamotrigine)
    aed_ind = [
        d
        for d in active_drugs
        if d.inn_en in ("carbamazepine", "phenytoin", "oxcarbazepine", "topiramate")
        or (profile.pregnant and d.inn_en == "valproic acid")
    ]
    if aed_ind and (any(a.inn_en in major_or_mod_inns for a in aed_ind) or (profile.pregnant and "valproic acid" in inns)) and len(comparisons) < 4:
        trig = aed_ind[0]
        is_valp_preg = profile.pregnant and trig.inn_en == "valproic acid"
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_antiepileptics",
                family_label_es="Antiepilépticos (perfil gestacional / sin inducción CYP)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=(
                    f"{trig.inn_es} conlleva riesgo teratogénico mayor en embarazo: valorar relevo urgente por neurología/obstetricia a Levetiracetam o Lamotrigina."
                    if is_valp_preg
                    else f"{trig.inn_es} acelera la eliminación de otros fármacos (anticoagulantes, anticonceptivos, terapias oncológicas)."
                ),
                options=[
                    FamilyAlternativeOption(
                        inn_es=trig.inn_es,
                        inn_en=trig.inn_en,
                        is_current_in_regimen=True,
                        has_cyp_clash=True,
                        cyp_note_es=(
                            "Teratógeno mayor en embarazo (coordinar transición urgente SIN cortar bruscamente)"
                            if is_valp_preg
                            else "Inductor CYP3A4/UGT (puede anular ACOD, warfarina, anticonceptivos y TKI)"
                        ),
                        acb_score=ACB_SCORE_BY_INN.get(trig.inn_en, 1),
                        qt_risk_es="Bajo",
                        renal_note_es="Vigilar sodio (Na+)" if not is_valp_preg else "Control hepático y ácido fólico alto",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Levetiracetam",
                        inn_en="levetiracetam",
                        is_current_in_regimen="levetiracetam" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="CERO inducción ni inhibición CYP (elección preferente en embarazo, polimedicados y anticoagulados)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Ajustar dosis según TFG" if profile.has_known_ckd else "Habitual",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Lamotrigina",
                        inn_en="lamotrigine",
                        is_current_in_regimen="lamotrigine" in inns,
                        has_cyp_clash=bool(inns & {"oral contraceptive"}) and not is_valp_preg,
                        cyp_note_es="Perfil gestacional favorable (requiere titulación lenta y ajuste de dosis durante embarazo/valproato)" if is_valp_preg else ("Requiere ajuste con estrógenos o valproato" if bool(inns & {"oral contraceptive", "valproic acid"}) else "No induce CYP3A4 (titulación muy lenta obligatoria por riesgo cutáneo)"),
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es=formulary_tag,
                    ),
                ],
                shared_decision_note_es="NUNCA suspender un antiepiléptico bruscamente; cualquier transición debe ser dirigida por neurología.",
            )
        )

    # 7B. Inhaled / Intranasal Corticosteroids (Fluticasone/Budesonide/Mometasone + CYP3A4 booster/inhibitor -> Beclomethasone!)
    ics_clash = [d for d in active_drugs if d.inn_en in ("fluticasone", "budesonide", "mometasone")]
    strong_3a4_ics = bool(inns & {"ritonavir", "cobicistat", "clarithromycin", "itraconazole", "ketoconazole", "voriconazole"})
    if ics_clash and strong_3a4_ics and len(comparisons) < 4:
        trig = ics_clash[0]
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_ics",
                family_label_es="Corticoides inhalados / nasales (evitar Cushing con inhibidores CYP3A4)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"{trig.inn_es} se acumula de forma peligrosa con inhibidores potentes CYP3A4 (riesgo de síndrome de Cushing y supresión suprarrenal).",
                options=[
                    FamilyAlternativeOption(
                        inn_es=trig.inn_es,
                        inn_en=trig.inn_en,
                        is_current_in_regimen=True,
                        has_cyp_clash=True,
                        cyp_note_es="Sustrato CYP3A4 crítico: riesgo grave de Cushing iatrogénico / supresión suprarrenal",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Beclometasona",
                        inn_en="beclomethasone",
                        is_current_in_regimen="beclomethasone" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Metabolizada por esterasas (NO depende de CYP3A4 — elección segura con Ritonavir/Cobicistat/Claritromicina)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste",
                        public_formulary_es=formulary_tag,
                    ),
                ],
                shared_decision_note_es="Confirmar el cambio de inhalador con tu médico sin suspender el tratamiento antirretroviral ni de base.",
            )
        )

    # 8. Antihistamines (High-ACB / CYP3A4 clash: Diphenhydramine, Hydroxyzine, Chlorpheniramine, Rupatadine -> Bilastine/Cetirizine)
    ah_clash = [d for d in active_drugs if d.inn_en in ("diphenhydramine", "hydroxyzine", "chlorpheniramine", "dexchlorpheniramine", "rupatadine", "ebastine")]
    if ah_clash and (
        profile.age_band in ("65-79", "80+")
        or any(a.inn_en in major_or_mod_inns for a in ah_clash)
    ) and len(comparisons) < 4:
        trig = ah_clash[0]
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_antihistamines",
                family_label_es="Antihistamínicos (carga anticolinérgica, somnolencia y vía CYP3A4)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"{trig.inn_es} añade carga anticolinérgica/sedación o interacción CYP3A4.",
                options=[
                    FamilyAlternativeOption(
                        inn_es=trig.inn_es,
                        inn_en=trig.inn_en,
                        is_current_in_regimen=True,
                        has_cyp_clash=True,
                        cyp_note_es="ACB alto / sedación o sustrato CYP3A4 sensible",
                        acb_score=ACB_SCORE_BY_INN.get(trig.inn_en, 0),
                        qt_risk_es="Moderado" if trig.inn_en in ("hydroxyzine", "rupatadine", "ebastine") else "Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Farmacia / Genérico",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Bilastina",
                        inn_en="bilastine",
                        is_current_in_regimen="bilastine" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Sin metabolismo CYP, sin sedación y sin prolongación QT (tomar lejos de comidas/jugos)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste renal",
                        public_formulary_es="Amplia disponibilidad en España y LATAM",
                    ),
                    FamilyAlternativeOption(
                        inn_es="Cetirizina / Levocetirizina",
                        inn_en="cetirizine",
                        is_current_in_regimen="cetirizine" in inns or "levocetirizine" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Sin interacción CYP3A4 ni QT (mínima somnolencia)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Reducir dosis si ERC moderada/grave" if profile.has_known_ckd else "Habitual",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Fexofenadina",
                        inn_en="fexofenadine",
                        is_current_in_regimen="fexofenadine" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Sin sedación, sin ACB y sin metabolismo CYP (separar de jugos de fruta/antiácidos)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Habitual",
                        public_formulary_es="Disponible en España y LATAM",
                    ),
                ],
                shared_decision_note_es="Opciones no sedantes y sin interacción CYP ideales en polimedicación o mayores de 65 años.",
            )
        )

    # 9. Antifungals (Azole CYP3A4/CYP2C9 clash -> Topical / Nystatin / Terbinafine depending on site)
    azole_clash = [d for d in active_drugs if d.inn_en in ("ketoconazole", "itraconazole", "voriconazole", "fluconazole", "miconazole")]
    if azole_clash and any(a.inn_en in major_or_mod_inns for a in azole_clash) and len(comparisons) < 4:
        trig = azole_clash[0]
        has_2d6_victim = bool(inns & {"tamoxifen", "codeine", "tramadol", "metoprolol", "propafenone", "atomoxetine", "vortioxetine", "brexpiprazole"})
        comparisons.append(
            FamilyAlternativeComparison(
                family_id="family_antifungals",
                family_label_es="Antifúngicos (reducción de bloqueos CYP3A4 y CYP2C9 según localización)",
                trigger_drug_es=trig.inn_es,
                trigger_reason_es=f"{trig.inn_es} inhibe intensamente CYP3A4/CYP2C9 afectando anticoagulantes, estatinas u otros fármacos crónicos.",
                options=[
                    FamilyAlternativeOption(
                        inn_es=trig.inn_es,
                        inn_en=trig.inn_en,
                        is_current_in_regimen=True,
                        has_cyp_clash=True,
                        cyp_note_es="Inhibidor potente CYP3A4 y/o CYP2C9",
                        acb_score=0,
                        qt_risk_es="Moderado-Alto",
                        renal_note_es="Revisar según molécula",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Clotrimazol tópico / Nistatina oral",
                        inn_en="clotrimazole",
                        is_current_in_regimen="clotrimazole" in inns,
                        has_cyp_clash=False,
                        cyp_note_es="Absorción sistémica nula: CERO choque con Sintrom/warfarina, estatinas ni inmunosupresores (candidiasis local)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Sin ajuste",
                        public_formulary_es=formulary_tag,
                    ),
                    FamilyAlternativeOption(
                        inn_es="Terbinafina",
                        inn_en="terbinafine",
                        is_current_in_regimen="terbinafine" in inns,
                        has_cyp_clash=has_2d6_victim,
                        cyp_note_es="Sin bloqueo CYP3A4/2C9, PERO inhibe CYP2D6 (vigilar con tu esquema)" if has_2d6_victim else "Sin bloqueo CYP3A4 ni CYP2C9 (elección en dermatofitos/uñas)",
                        acb_score=0,
                        qt_risk_es="Bajo",
                        renal_note_es="Vigilar hígado",
                        public_formulary_es=formulary_tag,
                    ),
                ],
                shared_decision_note_es="La alternativa depende de si la infección es bucal/vaginal (tópica) o sistémica/ungueal; confirmar con médico o farmacéutico.",
            )
        )

    # Append Graph-Powered Low-Clash Substitutes for active clashing drugs outside the 9 hand-curated families
    es_to_en = {d.inn_es.lower(): d.inn_en for d in active_drugs}
    already_covered_triggers: set[str] = set()
    for comp in comparisons:
        if comp.trigger_drug_en:
            already_covered_triggers.add(comp.trigger_drug_en)
        elif comp.trigger_drug_es.lower() in es_to_en:
            already_covered_triggers.add(es_to_en[comp.trigger_drug_es.lower()])
        for opt in comp.options:
            if opt.is_current_in_regimen:
                already_covered_triggers.add(opt.inn_en)

    remaining_slots = max(0, 4 - len(comparisons))
    if remaining_slots > 0 and interactions:
        from app.engine.pharmacological_graph import build_graph_substitute_comparisons

        graph_comps = build_graph_substitute_comparisons(
            active_drugs=active_drugs,
            interactions=interactions,
            profile=profile,
            already_covered_triggers_en=already_covered_triggers,
            max_new_tables=min(2, remaining_slots),
        )
        comparisons.extend(graph_comps)

    final_comps = comparisons[:4]
    for comp in final_comps:
        if not comp.therapeutic_function_es:
            comp.therapeutic_function_es = _THERAPEUTIC_FUNCTION_BY_FAMILY_ES.get(
                comp.family_id, comp.family_label_es
            )
        if not comp.trigger_drug_en:
            comp.trigger_drug_en = es_to_en.get(comp.trigger_drug_es.lower(), "")
            if not comp.trigger_drug_en:
                cur_opt = next((o for o in comp.options if o.is_current_in_regimen), None)
                if cur_opt is not None:
                    comp.trigger_drug_en = cur_opt.inn_en
        for opt in comp.options:
            opt.selectable_query_values = _resolve_selectable_queries(opt)
            if not opt.therapeutic_function_es:
                opt.therapeutic_function_es = comp.therapeutic_function_es
            if not opt.mechanism_of_action_es:
                opt.mechanism_of_action_es = _MECHANISM_BY_INN_ES.get(
                    opt.inn_en, opt.cyp_note_es
                )
    return final_comps


# ---------------------------------------------------------------------------
# Universal Regimen-Validated Alternative Suggester for EVERY Major/Moderate DDI
# ---------------------------------------------------------------------------
_CLASS_ALTERNATIVES: list[tuple[frozenset[str], str]] = [
    (frozenset({"omeprazole", "esomeprazole", "lansoprazole", "vonoprazan"}), "gastro"),
    (frozenset({"fexuprazan", "tegoprazan", "pantoprazole", "rabeprazole", "famotidine"}), "gastro_clean"),
    (frozenset({"simvastatin", "atorvastatin", "lovastatin"}), "statin_3a4"),
    (frozenset({"clarithromycin", "erythromycin"}), "macrolide_3a4"),
    (frozenset({"ciprofloxacin", "levofloxacin", "moxifloxacin"}), "fluoroquinolone"),
    (frozenset({"fluoxetine", "paroxetine", "fluvoxamine", "citalopram", "escitalopram", "clomipramine", "amitriptyline", "duloxetine", "venlafaxine", "vortioxetine"}), "antidepressant"),
    (frozenset({"ibuprofen", "naproxen", "diclofenac", "dexketoprofen", "ketorolac", "meloxicam", "piroxicam", "celecoxib", "etoricoxib", "aceclofenac"}), "nsaid"),
    (frozenset({"ketoconazole", "itraconazole", "voriconazole", "fluconazole", "miconazole"}), "azole"),
    (frozenset({"verapamil", "diltiazem", "lercanidipine", "nifedipine"}), "ccb"),
    (frozenset({"carbamazepine", "phenytoin", "oxcarbazepine", "topiramate"}), "aed_inducer"),
    (frozenset({"warfarin", "acenocoumarol"}), "vka"),
    (frozenset({"apixaban", "rivaroxaban", "dabigatran", "edoxaban"}), "doac"),
    (frozenset({"diphenhydramine", "hydroxyzine", "chlorpheniramine", "dexchlorpheniramine", "rupatadine", "ebastine"}), "antihistamine"),
    (frozenset({"spironolactone", "finerenone", "eplerenone"}), "mra"),
    (frozenset({"alprazolam", "diazepam", "clonazepam", "lorazepam", "bromazepam", "zolpidem", "zopiclone", "clobazam"}), "benzo_hypnotic"),
    (frozenset({"tramadol", "codeine", "morphine", "oxycodone", "hydrocodone", "buprenorphine", "fentanyl"}), "opioid"),
    (frozenset({"metoprolol", "propranolol", "carvedilol", "timolol", "sotalol", "labetalol", "bisoprolol", "atenolol"}), "beta_blocker"),
    (frozenset({"fluticasone", "budesonide", "mometasone"}), "ics_3a4"),
    (frozenset({"glibenclamide", "glimepiride", "gliclazide", "repaglinide"}), "secretagogue"),
    (frozenset({"enalapril", "lisinopril", "ramipril", "perindopril"}), "acei"),
    (frozenset({"haloperidol", "quetiapine", "olanzapine", "risperidone", "ziprasidone", "chlorpromazine", "levomepromazine", "brexpiprazole", "lurasidone", "aripiprazole", "clozapine", "paliperidone", "cariprazine", "levosulpiride"}), "antipsychotic"),
    (frozenset({"amiodarone", "dronedarone", "flecainide", "propafenone"}), "antiarrhythmic"),
    (frozenset({"sumatriptan", "rizatriptan", "ergotamine"}), "migraine"),
    (frozenset({"oxybutynin", "solifenacin", "tamsulosin", "silodosin", "mirabegron"}), "urology"),
]


def _drug_class_for_alt(inn: str) -> str | None:
    for members, cls in _CLASS_ALTERNATIVES:
        if inn in members:
            return cls
    return None


def suggest_alternatives_for_interaction(
    inter: InteractionFinding,
    active_drugs: list[NormalizedDrug],
    profile: PatientProfileInput,
) -> str | None:
    """Generate a regimen-validated, non-prescriptive alternative discussion for ANY major/moderate DDI lacking one."""
    if inter.alternative_discussion_es or inter.actionability_tier == "reference_only":
        return inter.alternative_discussion_es

    if inter.spacing_solvable:
        return (
            "Alternativa práctica sin cambiar medicamentos: separar estrictamente las tomas según el Pastillero "
            "(si el horario resulta difícil de cumplir en casa, consultar con el médico o farmacéutico por una opción sin quelación)."
        )

    inns = {d.inn_en for d in active_drugs}
    involved = set(inter.involved_drugs_en or [inter.drug_a_en, inter.drug_b_en])
    other_inns = inns - involved
    has_qt_other = any("qt_prolongation" in PD_RISK_TAGS.get(i, set()) for i in other_inns)
    has_3a4_inh = any(
        r.enzyme == "CYP3A4" and r.role == "inhibitor" and r.strength in ("strong", "moderate")
        for i in inns
        for r in ENZYME_ROLES_BY_DRUG.get(i, [])
    )
    has_2d6_inh = any(
        r.enzyme == "CYP2D6" and r.role == "inhibitor" and r.strength in ("strong", "moderate")
        for i in inns
        for r in ENZYME_ROLES_BY_DRUG.get(i, [])
    )
    has_pen_allergy = _has_allergy(profile, "penicillin", "betalactam")
    is_ckd = profile.renal_status in ("moderate_ckd", "severe_ckd")
    is_preg = profile.pregnant
    is_older = profile.age_band in ("65-79", "80+") or profile.is_frail_older_adult

    path_text = " ".join(inter.shared_pathways + [inter.title_es, inter.clinical_detail_es]).lower()
    cls_a = _drug_class_for_alt(inter.drug_a_en)
    cls_b = _drug_class_for_alt(inter.drug_b_en)
    classes = {cls_a, cls_b}

    suggestions: list[str] = []

    # High-specificity clinical overrides BEFORE generic class matching:
    # 1. Digoxin + K+-depleting diuretic (furosemide/HCTZ) -> K+/Mg2+ or K+-sparing diuretic (NEVER QT swap!)
    if "digoxin" in involved and bool(involved & {"furosemide", "hydrochlorothiazide", "torasemide", "chlorthalidone", "indapamide"}):
        return (
            "Opciones a valorar con el prescriptor: monitorizar estrechamente potasio (K+), magnesio (Mg2+) y digoxinemia, "
            "suplementar electrolitos si descienden o evaluar asociar un diurético ahorrador de potasio (p. ej. espironolactona/eplerenona si la función renal y el K+ lo permiten). "
            "Nunca suspendas tu tratamiento cardíaco sin confirmación médica."
        )
    # 2. Ophthalmic Timolol (glaucoma) + S1P modulator / bronchodilator / CCB -> Ophthalmic glaucoma swaps (NEVER oral HTN!)
    if "timolol" in involved and bool(involved & {"fingolimod", "siponimod", "salmeterol", "salbutamol", "verapamil", "diltiazem", "amiodarone", "digoxin"}):
        return (
            "Opciones oftálmicas para glaucoma sin betabloqueante a valorar con oftalmología: "
            "latanoprost en monoterapia (sin timolol), dorzolamida, brinzolamida o brimonidina (evitan el bloqueo bronquial y la bradicardia sistémica)."
        )

    if "gastro" in classes:
        if "dasatinib" in involved or "ketoconazole" in involved:
            suggestions.append("sustituir el supresor ácido por un antiácido de acción local (almagato) separado ≥2 horas")
        else:
            opts = ["pantoprazol", "rabeprazol", "famotidina"]
            if not has_3a4_inh:
                opts.append("fexuprazán (P-CAB sin choque CYP2C19)")
            suggestions.append(f"como protector gástrico con menos interacción CYP2C19, valorar {', '.join(opts)}")

    if "statin_3a4" in classes:
        statin_opts = ["pravastatina"]
        if "cyclosporine" not in inns:
            statin_opts.insert(0, "rosuvastatina")
            statin_opts.append("pitavastatina")
        suggestions.append(
            f"en estatinas sin vía CYP3A4, valorar {', '.join(statin_opts)} (o una pausa temporal breve de la estatina si el otro fármaco es un antibiótico corto)"
        )

    if "macrolide_3a4" in classes:
        abx_opts: list[str] = []
        if not has_qt_other and "qt" not in path_text:
            abx_opts.append("azitromicina (sin bloqueo CYP3A4)")
        if not is_preg and profile.age_band != "0-17":
            abx_opts.append("doxiciclina")
        if not has_pen_allergy:
            abx_opts.append("amoxicilina")
        if abx_opts:
            suggestions.append(f"según el foco infeccioso, valorar antibióticos sin inhibición CYP3A4 como {', '.join(abx_opts)}")

    if "fluoroquinolone" in classes:
        fq_opts: list[str] = []
        if not has_pen_allergy:
            fq_opts.append("amoxicilina-clavulánico o cefuroxima")
        fq_opts.append("fosfomicina o nitrofurantoína (si el foco es urinario no complicado)")
        suggestions.append(f"según infección y antibiograma, valorar alternativas sin riesgo QT/CYP1A2/disglucemia como {'; '.join(fq_opts)}")

    if "azole" in classes:
        af_opts = ["clotrimazol tópico o nistatina oral (si la micosis es mucosa/local, sin absorción sistémica)"]
        if not has_2d6_inh and not bool(inns & {"tamoxifen", "codeine", "tramadol", "metoprolol", "propafenone"}):
            af_opts.append("terbinafina (en dermatofitos/uñas, sin bloqueo CYP3A4/2C9)")
        suggestions.append(f"en antifúngicos, valorar {' o '.join(af_opts)}")

    if "nsaid" in classes:
        nsaid_opts = ["paracetamol respetando tope diario"]
        if not profile.age_band == "0-17":
            nsaid_opts.append("analgésico en gel tópico si el dolor es articular localizado")
        suggestions.append(f"para evitar daño renal, gástrico o sangrado por AINE, valorar {' o '.join(nsaid_opts)}")

    if "antidepressant" in classes:
        ad_opts: list[str] = []
        if "sertraline" not in involved:
            ad_opts.append("sertralina (perfil CYP más limpio y bajo riesgo QT)")
        if "desvenlafaxine" not in involved and "seroton" not in path_text and profile.age_band != "0-17":
            ad_opts.append("desvenlafaxina (mínima interacción CYP)")
        if "mirtazapine" not in involved and "qt" not in path_text and "sedac" not in path_text:
            ad_opts.append("mirtazapina")
        if ad_opts:
            suggestions.append(f"en antidepresivos con menor potencial de cruce, valorar {', '.join(ad_opts[:2])} (siempre con transición médica gradual)")

    if "ccb" in classes:
        if "amlodipine" not in involved:
            suggestions.append("en hipertensión/angina sin bloqueo AV ni inhibición CYP3A4, valorar amlodipino (o un ARA-II si no hay embarazo ni otro bloqueador SRAA)")

    if "aed_inducer" in classes:
        suggestions.append("como antiepiléptico sin inducción CYP3A4/2C9, valorar levetiracetam (ajustando a función renal) o lamotrigina bajo dirección neurológica")

    if "antihistamine" in classes:
        ah_opts = ["bilastina", "fexofenadina"]
        if not is_ckd:
            ah_opts.append("cetirizina/levocetirizina")
        suggestions.append(f"como antihistamínico sin efecto anticolinérgico ni cruce CYP3A4, valorar {', '.join(ah_opts)}")

    if "vka" in classes and not suggestions:
        if not is_ckd and "ibrutinib" not in involved and "enzalutamide" not in involved and "apalutamide" not in involved:
            suggestions.append("valorar si corresponde mantener monitoreo estrecho de INR o evaluar un anticoagulante directo (p. ej. apixabán) si no existe válvula mecánica ni contraindicación")
        else:
            suggestions.append("valorar ajuste guiado por INR frecuente o heparina de bajo peso molecular (enoxaparina) según indicación hematológica/cardiológica")

    if "doac" in classes and not suggestions:
        if "dabigatran" in involved:
            suggestions.append("valorar apixabán (menor dependencia de P-gp y función renal) o enoxaparina según criterio cardiológico")
        elif "enzalutamide" in involved or "apalutamide" in involved or "carbamazepine" in involved or "rifampin" in involved:
            suggestions.append("valorar enoxaparina (HBPM) o AVK con monitoreo muy estrecho de INR mientras exista inducción potente CYP3A4/P-gp")
        else:
            suggestions.append("valorar apixabán o ajuste de dosis según función renal/edad con cardiología o hematología")

    if "mra" in classes and not suggestions:
        if "abiraterone" in involved:
            suggestions.append("sustituir espironolactona por eplerenona (no estimula el receptor androgénico)")
        elif "hyperkal" in path_text or "potasio" in path_text:
            suggestions.append("evitar suplementos de potasio/sal potásica y valorar ajuste de dosis o alternativa antihipertensiva (p. ej. amlodipino o diurético tiazídico/asa según clínica)")

    if "benzo_hypnotic" in classes and not suggestions:
        if is_older or "opioid" in classes or "respirat" in path_text:
            suggestions.append("evitar sumar sedantes: para insomnio o ansiedad crónica valorar alternativas no benzodiacepínicas (melatonina, ISRS como sertralina o terapia cognitivo-conductual con descenso gradual)")
        elif "clobazam" not in involved:
            suggestions.append("si se requiere benzodiacepina en polimedicados/hepatopatía, lorazepam u oxazepam evitan oxidación CYP (siempre a dosis mínima y tiempo breve)")

    if "opioid" in classes and not suggestions:
        if "2d6" in path_text or "codeine" in involved or "tramadol" in involved:
            suggestions.append("para evitar fallos de activación CYP2D6 o síndrome serotoninérgico, valorar paracetamol, medidas locales o analgésico no dependiente de CYP2D6 (p. ej. morfina/hidromorfona o tapentadol según escalón y supervisión médica)")
        else:
            suggestions.append("valorar estrategias multimodales no opioides (paracetamol, fisioterapia, gabapentinoides sin sedantes duplicados) y reducir al mínimo la carga sedante")

    if "beta_blocker" in classes and not suggestions:
        if "2d6" in path_text or "metoprolol" in involved or "propranolol" in involved:
            suggestions.append("valorar bisoprolol o atenolol (dependencia mucho menor de CYP2D6; ajustar atenolol si hay ERC)")
        elif "bradicard" in path_text or "av" in path_text or "fingolimod" in involved or "siponimod" in involved:
            suggestions.append("si la indicación es hipertensión, valorar amlodipino o un IECA/ARA-II (sin frenar la conducción AV)")

    if "ics_3a4" in classes and not suggestions:
        suggestions.append("en corticoides inhalados/nasales con inhibidores fuertes de CYP3A4, preferir beclometasona (hidrolizada por esterasas, mínima acumulación sistémica)")

    if "secretagogue" in classes and not suggestions:
        suggestions.append("para reducir riesgo de hipoglucemia grave, valorar metformina, un inhibidor DPP-4 (linagliptina/sitagliptina) o un SGLT2 (empagliflozina/dapagliflozina) según función renal")

    if "acei" in classes and not suggestions:
        if "angioedema" in path_text or "sirolimus" in involved or "everolimus" in involved or "sacubitril/valsartan" in involved:
            suggestions.append("sustituir el IECA por un ARA-II (losartán/valsartán) o amlodipino para evitar angioedema mediado por bradicinina")

    if "antipsychotic" in classes and not suggestions:
        if "qt" in path_text:
            suggestions.append("valorar antipsicóticos con menor impacto QTc (como aripiprazol o lurasidona si no hay inhibidor CYP3A4) bajo seguimiento psiquiátrico y ECG")
        elif "2d6" in path_text or "3a4" in path_text:
            suggestions.append("valorar ajuste de dosis guiado por psiquiatría o alternativas con menor cruce metabólico (como paliperidona/amisulprida si la función renal y el QT lo permiten)")

    if "antiarrhythmic" in classes and not suggestions:
        suggestions.append("revisar con cardiología control de frecuencia (bisoprolol/metoprolol) o cambio de antiarrítmico guiado por ECG, QT y función renal")

    if "migraine" in classes and not suggestions:
        suggestions.append("valorar otro triptán sin el mismo cruce (p. ej. sumatriptán frente a propranolol; o un gepante como rimegepant si no hay inhibidor CYP3A4)")

    if "urology" in classes and not suggestions:
        if "oxybutynin" in involved or "solifenacin" in involved:
            suggestions.append("para vejiga hiperactiva sin carga anticolinérgica (ACB=0), valorar mirabegrón (vigilando presión arterial y CYP2D6)")
        else:
            suggestions.append("en hiperplasia prostática con cruce CYP3A4, valorar tamsulosina a dosis ajustada o revisión urológica para evitar síncope")

    if suggestions:
        joined = "; ".join(suggestions[:2])
        return f"Opciones con menor riesgo de cruce a valorar con el prescriptor: {joined}. Nunca cambies ni suspendas un tratamiento sin confirmación médica."

    # Universal safe clinical fallback for any DDInter / specialty pair outside the 18 major classes
    if "qt" in path_text or "arritmia" in path_text:
        return (
            "Opciones a valorar con el prescriptor: sustituir al menos uno de los fármacos por una alternativa terapéutica "
            "sin prolongación del intervalo QT, o realizar ECG de control y mantener potasio/magnesio normales."
        )
    if "cyp3a4" in path_text or "cyp2d6" in path_text or "cyp2c19" in path_text or "cyp2c9" in path_text or "cyp1a2" in path_text:
        return (
            "Opciones a valorar con el prescriptor: elegir un fármaco equivalente de la misma familia que utilice una vía "
            "metabólica distinta (sin depender de la enzima bloqueada/inducida) o ajustar dosis con seguimiento clínico."
        )
    return (
        "Opciones a valorar con el prescriptor o farmacéutico: evaluar si existe un medicamento equivalente en la misma clase "
        "con menor interacción frente a tu esquema actual, o definir un plan de vigilancia clínica/analítica."
    )

