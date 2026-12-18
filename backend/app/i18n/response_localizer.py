"""Deterministic post-assembly localizer for AnalyzeResponse & PassiveAdrAssessment (ES / EN / PT).

Preserves 100% of existing JSON contract keys (`*_es`) for full backwards compatibility
across Web, PWA, iOS/Android Capacitor/RN clients, and all existing tests.
"""

from __future__ import annotations

import re

from app.i18n.catalog_i18n import (
    get_biogeog_label,
    get_country_display_name,
    get_phenotype_label,
    localize_admixture_note,
)
from app.i18n.core import SupportedLang
from app.i18n.drug_names import get_drug_display_name, localize_drug_class_or_role
from app.schemas import (
    AnalyzeResponse,
    DataConfidenceAssessment,
    PassiveAdrAssessment,
    PgxConfidenceProfile,
)

DISCLAIMER_BY_LANG: dict[SupportedLang, str] = {
    "es": (
        "Concomitant Pascal es una herramienta de referencia farmacológica e información poblacional basada en fuentes públicas y regulatorias "
        "(CPIC CC0, FDA/OpenFDA, AEMPS CIMA, EMA y RxNorm). No constituye un dispositivo médico (No-SaMD), no realiza diagnósticos ni "
        "reemplaza el criterio clínico individualizado. Nunca suspendas ni modifiques la dosis de un medicamento sin consultarlo con tu médico o farmacéutico."
    ),
    "en": (
        "Concomitant Pascal is a pharmacologic bibliographic reference and population-context tool built on public regulatory sources "
        "(CPIC CC0, FDA/OpenFDA, AEMPS CIMA, EMA, and RxNorm). It is NOT a medical device (Non-SaMD), does not diagnose conditions, and never "
        "replaces individualized clinical judgment. Never stop or change a medication dose without consulting your doctor or pharmacist."
    ),
    "pt": (
        "O Concomitant Pascal é uma ferramenta de referência farmacológica e contexto populacional baseada em fontes públicas e regulatórias "
        "(CPIC CC0, FDA/OpenFDA, AEMPS CIMA, EMA e RxNorm). Não é um dispositivo médico (Não-SaMD), não realiza diagnósticos nem substitui "
        "o critério clínico individualizado. Nunca interrompa nem altere a dose de um medicamento sem consultar seu médico ou farmacêutico."
    ),
}

_SLOT_LABELS_EN: dict[str, str] = {
    "fasting_early": "Early morning fasting",
    "before_breakfast": "Before breakfast (30–60 min)",
    "with_breakfast": "With breakfast / morning",
    "midday": "Midday / lunch",
    "with_dinner": "With dinner / evening",
    "bedtime": "At bedtime",
    "weekly_fixed": "Once weekly (fixed day)",
    "single_dose": "Single dose",
    "prn_as_needed": "As needed (PRN)",
    "hold_confirm": "Confirm before first dose",
}

_SLOT_LABELS_PT: dict[str, str] = {
    "fasting_early": "Em jejum (cedo pela manhã)",
    "before_breakfast": "Antes do café da manhã (30–60 min)",
    "with_breakfast": "Com o café da manhã",
    "midday": "Meio-dia / almoço",
    "with_dinner": "Com o jantar / noite",
    "bedtime": "Ao deitar",
    "weekly_fixed": "1 vez por semana (dia fixo)",
    "single_dose": "Dose única",
    "prn_as_needed": "Se necessário (S/N)",
    "hold_confirm": "Confirmar antes da primeira dose",
}

_FOOD_RULE_EN: dict[str, str] = {
    "empty_stomach": "Take on an empty stomach with plain water",
    "before_meal_30_60m": "Take 30–60 minutes before eating",
    "with_food_required": "Take with food / meal (improves absorption or tolerance)",
    "with_food_preferred": "Preferably with food to protect the stomach",
    "either": "With or without food",
}

_FOOD_RULE_PT: dict[str, str] = {
    "empty_stomach": "Tomar em jejum com água pura",
    "before_meal_30_60m": "Tomar 30–60 minutos antes da refeição",
    "with_food_required": "Tomar junto com refeição (melhora absorção ou tolerância)",
    "with_food_preferred": "Preferencialmente com alimento para proteger o estômago",
    "either": "Com ou sem alimentos",
}

_EN_PHRASE_MAP: tuple[tuple[str, str], ...] = (
    ("1 vez al día", "Once daily"),
    ("2 veces al día", "Twice daily"),
    ("3 veces al día", "3 times daily"),
    ("4 veces al día", "4 times daily"),
    ("1 vez por semana", "Once weekly"),
    ("Según indicación médica", "As directed by your prescriber"),
    ("Tratamiento crónico habitual", "Ongoing chronic therapy"),
    ("Ciclo corto habitual", "Typical short course"),
    ("Uso puntual", "As-needed use"),
    ("En ayunas", "Fasting"),
    ("Separar ≥4 h", "Separate ≥4 h"),
    ("Separar ≥2 h", "Separate ≥2 h"),
    ("NO triturar", "Do NOT crush"),
    ("Confirmar hoy", "Confirm today"),
    ("Habitual", "Chronic"),
    ("Nuevo", "New"),
    ("Puntual", "As-needed"),
    ("Con comida", "With food"),
    ("Antes de comer", "Before meals"),
    ("Sustrato", "Substrate"),
    ("Inhibidor", "Inhibitor"),
    ("Inductor", "Inducer"),
    ("Fuerte", "Strong"),
    ("Moderado", "Moderate"),
    ("Débil", "Weak"),
    ("Sensible", "Sensitive"),
    ("Principal", "Major"),
    ("Menor", "Minor"),
    ("Bajo", "Low"),
    ("Moderado", "Moderate"),
    ("Alto", "High"),
    ("Disponible genérico", "Generic available"),
    ("Curación local / Cubo", "Local Curated Cube"),
    ("Consulta al médico", "Check with your doctor"),
    ("Consulta al farmacéutico", "Check with your pharmacist"),
    ("Conversable con tu médico (posible ajuste o pausa temporal)", "Discussable with your doctor (possible temporary pause or adjustment)"),
    ("Nunca suspender de golpe sin indicación médica", "Never stop abruptly without medical guidance"),
    ("Completar el ciclo completo indicado", "Complete the full prescribed course"),
    ("Uso puntual según síntomas", "As-needed symptom relief"),
    ("Alivio de síntomas", "Symptom relief"),
    ("Curar infección / causa", "Treat infection / root cause"),
    ("Prevención silenciosa", "Silent long-term protection"),
    ("Proteger frente a otro remedio", "Protective co-therapy"),
    ("Reemplazar o regular hormona/función", "Hormone / physiologic replacement"),
    ("Sin interacciones mayores ni moderadas detectadas", "No major or moderate interactions detected"),
    ("Confirmar antes de iniciar", "Confirm before starting"),
    ("Revisar con tu médico o farmacéutico", "Review with your doctor or pharmacist"),
    ("Mantén los controles habituales", "Keep your regular follow-ups"),
    ("No suspendas tus medicamentos crónicos por tu cuenta", "Do not stop chronic medications on your own"),
    ("sin suspender el tratamiento de base", "without stopping baseline therapy"),
    ("riesgo de sangrado", "bleeding risk"),
    ("riesgo de hiperkalemia", "hyperkalemia risk"),
    ("riesgo de hipoglucemia", "hypoglycemia risk"),
    ("riesgo de miopatía", "myopathy risk"),
    ("prolongación del intervalo QTc", "QTc interval prolongation"),
    ("prolongación QTc", "QTc prolongation"),
    ("función renal", "kidney function"),
    ("función hepática", "liver function"),
    ("potasio sérico", "serum potassium"),
    ("presión arterial", "blood pressure"),
    ("carga anticolinérgica", "anticholinergic burden"),
    ("efectos sedantes", "sedating effects"),
    ("riesgo de caídas", "fall risk"),
    ("dolor muscular", "muscle pain"),
    ("orina oscura", "dark urine"),
    ("sangrado", "bleeding"),
    ("mareo", "dizziness"),
    ("palpitaciones", "palpitations"),
    ("desmayo", "fainting"),
    ("fiebre", "fever"),
    ("sarpullido", "skin rash"),
    ("diarrea acuosa", "watery diarrhea"),
    ("sabor metálico", "metallic taste"),
    ("heces oscuras", "dark stools"),
    ("heces negras", "black tarry stools"),
    ("embarazo", "pregnancy"),
    ("lactancia", "breastfeeding"),
    ("adultos mayores", "older adults"),
    ("separar al menos", "separate by at least"),
    ("Genotipo confirmado", "Confirmed genotype"),
    ("Genotipo conocido", "Confirmed genotype"),
    ("Hallazgo exploratorio en datos crudos — SIN CONFIRMAR", "Exploratory finding in raw genomic data — UNCONFIRMED"),
    ("Señal exploratoria SIN CONFIRMAR", "Unconfirmed exploratory signal"),
    ("Lectura exploratoria en datos crudos — NO EXCLUYENTE", "Exploratory raw-data readout — NON-EXCULPATORY"),
    ("Test farmacogenético clínico confirmatorio", "Confirmatory clinical pharmacogenetic test"),
    ("Microarray DTC (genotipado de marcadores comunes)", "DTC microarray (common SNP genotyping)"),
    ("Exoma clínico (WES VCF)", "Clinical exome (WES VCF)"),
    ("Genoma completo (WGS VCF solo-variantes)", "Whole genome (variant-only WGS VCF)"),
    ("gVCF clínico (con bloques de referencia)", "Clinical gVCF (with reference blocks)"),
    ("Constancia PGx:", "PGx Record:"),
    ("Resultado confirmado compatible con pauta estándar", "Confirmed compatible with standard dosing"),
    ("Fenoconversión por", "Phenoconversion via"),
    ("Metabolizador Lento", "Poor Metabolizer"),
    ("Metabolizador Intermedio", "Intermediate Metabolizer"),
    ("Metabolizador Normal", "Normal Metabolizer"),
    ("Metabolizador Rápido", "Rapid Metabolizer"),
    ("Metabolizador Ultrarrápido", "Ultrarapid Metabolizer"),
    ("Función Pobre", "Poor Function"),
    ("Función Disminuida", "Decreased Function"),
    ("Función Normal", "Normal Function"),
    ("Portador Positivo", "Positive Carrier"),
    ("No Portador", "Non-Carrier"),
    ("Alta Sensibilidad", "High Sensitivity"),
    ("Sin examen genético", "Without individual genetic test"),
    ("horas", "hours"),
    ("semanas", "weeks"),
    ("días", "days"),
    ("meses", "months"),
)

_PT_PHRASE_MAP: tuple[tuple[str, str], ...] = (
    ("1 vez al día", "1 vez ao dia"),
    ("2 veces al día", "2 vezes ao dia"),
    ("3 veces al día", "3 vezes ao dia"),
    ("4 veces al día", "4 vezes ao dia"),
    ("1 vez por semana", "1 vez por semana"),
    ("Según indicación médica", "Conforme orientação médica"),
    ("Tratamiento crónico habitual", "Tratamento crônico contínuo"),
    ("Ciclo corto habitual", "Ciclo curto habitual"),
    ("Uso puntual", "Uso pontual"),
    ("En ayunas", "Em jejum"),
    ("NO triturar", "NÃO triturar"),
    ("Confirmar hoy", "Confirmar hoje"),
    ("Nuevo", "Novo"),
    ("Puntual", "Pontual"),
    ("Con comida", "Com alimento"),
    ("Antes de comer", "Antes de comer"),
    ("Sustrato", "Substrato"),
    ("Inhibidor", "Inibidor"),
    ("Inductor", "Indutor"),
    ("Fuerte", "Forte"),
    ("Débil", "Fraco"),
    ("Sensible", "Sensível"),
    ("Disponible genérico", "Genérico disponível"),
    ("Conversable con tu médico (posible ajuste o pausa temporal)", "Conversável com seu médico (possível ajuste ou pausa temporária)"),
    ("Nunca suspender de golpe sin indicación médica", "Nunca interromper de repente sem orientação médica"),
    ("Completar el ciclo completo indicado", "Completar todo o ciclo prescrito"),
    ("Uso puntual según síntomas", "Uso pontual conforme sintomas"),
    ("Alivio de síntomas", "Alívio de sintomas"),
    ("Prevención silenciosa", "Prevenção silenciosa"),
    ("Proteger frente a otro remedio", "Proteção junto a outro medicamento"),
    ("Reemplazar o regular hormona/función", "Reposição ou regulação hormonal"),
    ("función renal", "função renal"),
    ("función hepática", "função hepática"),
    ("presión arterial", "pressão arterial"),
    ("riesgo de sangrado", "risco de sangramento"),
    ("riesgo de caídas", "risco de quedas"),
    ("dolor muscular", "dor muscular"),
    ("orina oscura", "urina escura"),
    ("mareo", "tontura"),
    ("desmayo", "desmaio"),
    ("fiebre", "febre"),
    ("sarpullido", "manchas na pele"),
    ("diarrea acuosa", "diarreia aquosa"),
    ("sabor metálico", "gosto metálico"),
    ("heces oscuras", "fezes escuras"),
    ("heces negras", "fezes pretas"),
    ("embarazo", "gestação"),
    ("lactancia", "amamentação"),
    ("adultos mayores", "idosos"),
    ("Genotipo confirmado", "Genótipo confirmado"),
    ("Genotipo conocido", "Genótipo confirmado"),
    ("Hallazgo exploratorio en datos crudos — SIN CONFIRMAR", "Achado exploratório em dados brutos — NÃO CONFIRMADO"),
    ("Señal exploratoria SIN CONFIRMAR", "Sinal exploratório NÃO CONFIRMADO"),
    ("Lectura exploratoria en datos crudos — NO EXCLUYENTE", "Leitura exploratória em dados brutos — NÃO EXCLUDENTE"),
    ("Test farmacogenético clínico confirmatorio", "Exame farmacogenético clínico confirmatório"),
    ("Microarray DTC (genotipado de marcadores comunes)", "Microarray DTC (genotipagem de SNPs comuns)"),
    ("Exoma clínico (WES VCF)", "Exoma clínico (WES VCF)"),
    ("Genoma completo (WGS VCF solo-variantes)", "Genoma completo (WGS VCF somente variantes)"),
    ("gVCF clínico (con bloques de referencia)", "gVCF clínico (com blocos de referência)"),
    ("Constancia PGx:", "Registro PGx:"),
    ("Resultado confirmado compatible con pauta estándar", "Resultado confirmado compatível com dose padrão"),
    ("Fenoconversión por", "Fenoconversão por"),
    ("Metabolizador Intermedio", "Metabolizador Intermediário"),
    ("Metabolizador Rápido", "Metabolizador Rápido"),
    ("Metabolizador Ultrarrápido", "Metabolizador Ultrarrápido"),
    ("Función Pobre", "Função Pobre"),
    ("Función Disminuida", "Função Diminuída"),
    ("Función Normal", "Função Normal"),
    ("No Portador", "Não Portador"),
    ("Alta Sensibilidad", "Alta Sensibilidade"),
    ("Sin examen genético", "Sem exame genético individual"),
    ("días", "dias"),
    ("semanas", "semanas"),
    ("horas", "horas"),
)


def _translate_phrase_light(text: str, lang: SupportedLang) -> str:
    if lang == "es" or not text:
        return text
    out = text
    table = _EN_PHRASE_MAP if lang == "en" else _PT_PHRASE_MAP
    for src, dst in table:
        if src in out:
            out = out.replace(src, dst)
    return out


def _replace_drug_names(text: str, name_map: dict[str, str]) -> str:
    if not text or not name_map:
        return text
    out = text
    for old_es, new_disp in name_map.items():
        if old_es != new_disp and old_es in out:
            out = out.replace(old_es, new_disp)
    return out


def localize_passive_adr_assessment(
    assessment: PassiveAdrAssessment | None,
    lang: SupportedLang,
    drug_name_map: dict[str, str] | None = None,
) -> PassiveAdrAssessment | None:
    if assessment is None or lang == "es":
        return assessment
    dmap = drug_name_map or {}

    if lang == "en":
        headlines = {
            "urgent_er": "Warning signal detected: seek same-day medical or urgent evaluation",
            "consult_24_48h": "Relevant discomfort detected: contact your doctor or clinic within 24–48 h",
            "expected_monitor": "Known, commonly mild or expected effect with this regimen",
            "unmatched_general": "No specific severe warning signal matched your description",
        }
        explanations = {
            "urgent_er": "Your description matches warning signs that warrant prompt medical evaluation rather than waiting at home. Do not stop essential chronic medications on your own unless advised by a clinician.",
            "consult_24_48h": "This discomfort may relate to one of your active medications or a combination effect. Share it with your prescriber or pharmacist within 24–48 hours to review options.",
            "expected_monitor": "This symptom is commonly reported and often mild or temporary when starting these medicines. Monitor calmly and mention it at your next follow-up—or sooner if it worsens.",
            "unmatched_general": "No classic high-risk adverse reaction matched these words. If the discomfort persists or feels concerning, review it with your doctor or pharmacist.",
        }
        next_steps = {
            "urgent_er": [
                "Seek same-day medical evaluation (bring your medication list or Emergency Wallet card).",
                "Do NOT abruptly stop essential chronic drugs unless a physician instructs you to.",
            ],
            "consult_24_48h": [
                "Contact your clinic or pharmacist within 24–48 hours to review possible adjustments.",
                "Note when the discomfort started relative to any new medication or dose change.",
            ],
            "expected_monitor": [
                "Stay hydrated and continue your prescribed schedule unless symptoms worsen.",
                "Mention the discomfort at your next visit if it does not settle.",
            ],
            "unmatched_general": [
                "Keep a brief note of when it occurs and discuss it with your doctor or pharmacist.",
            ],
        }
    else:
        headlines = {
            "urgent_er": "Sinal de alerta identificado: procure avaliação médica hoje mesmo",
            "consult_24_48h": "Desconforto relevante: converse com seu médico ou farmacêutico em 24–48 h",
            "expected_monitor": "Efeito conhecido e frequentemente leve ou esperado com este esquema",
            "unmatched_general": "Nenhum sinal grave específico coincidiu com a descrição",
        }
        explanations = {
            "urgent_er": "Sua descrição coincide com sinais de alerta que merecem avaliação médica presencial hoje, sem aguardar em casa. Não suspenda medicamentos crônicos essenciais por conta própria.",
            "consult_24_48h": "Este desconforto pode estar ligado a um dos seus remédios ou à combinação entre eles. Comunique ao médico ou farmacêutico em 24–48 horas para avaliar ajustes.",
            "expected_monitor": "Este sintoma costuma ser relatado e frequentemente é passageiro ao iniciar esses medicamentos. Observe com calma e avise se piorar.",
            "unmatched_general": "Não houve correspondência com sinais graves clássicos. Se o sintoma persistir ou incomodar, revise com seu médico ou farmacêutico.",
        }
        next_steps = {
            "urgent_er": [
                "Procure atendimento médico hoje levando sua lista de medicamentos.",
                "NÃO suspenda remédios crônicos essenciais de golpe sem orientação médica.",
            ],
            "consult_24_48h": [
                "Contate sua clínica ou farmacêutico em 24–48 horas para revisar opções.",
                "Anote quando o desconforto começou em relação ao início de cada medicamento.",
            ],
            "expected_monitor": [
                "Mantenha hidratação e siga o esquema prescrito salvo piora.",
                "Comente na próxima consulta se o desconforto continuar.",
            ],
            "unmatched_general": [
                "Anote quando ocorre e converse com seu médico ou farmacêutico.",
            ],
        }

    lvl = assessment.triage_level
    return assessment.model_copy(
        update={
            "detected_symptoms_es": [_translate_phrase_light(s, lang) for s in assessment.detected_symptoms_es],
            "headline_es": headlines.get(lvl, assessment.headline_es),
            "explanation_es": explanations.get(lvl, assessment.explanation_es),
            "do_not_stop_drugs_es": [_replace_drug_names(d, dmap) for d in assessment.do_not_stop_drugs_es],
            "next_steps_es": next_steps.get(lvl, assessment.next_steps_es),
            "plausible_causes": [
                c.model_copy(
                    update={
                        "source_label_es": _replace_drug_names(c.source_label_es, dmap),
                        "explanation_es": _translate_phrase_light(_replace_drug_names(c.explanation_es, dmap), lang),
                    }
                )
                for c in assessment.plausible_causes
            ],
        }
    )


def _localize_pgx_confidence_profile(
    cp: PgxConfidenceProfile | None,
    gene: str,
    drug_disp: str,
    lang: SupportedLang,
    loc_fn,
) -> PgxConfidenceProfile | None:
    if cp is None or lang == "es":
        return cp
    band = cp.certainty_band
    if lang == "en":
        pro_labels = {
            "high_clinical_validated": f"Level 1 · High certainty (validated clinical lab report · {gene})",
            "moderate_technical_unconfirmed": f"Level 2 · Moderate technical signal — unconfirmed ({gene})",
            "low_exploratory_marker": f"Level 3 · Low exploratory certainty ({gene})",
            "not_evaluable_for_gene": f"Technical blind spot · Not evaluable for {gene}",
            "population_baseline_only": f"Level 4 · Population reference only (no validated {gene} test)",
        }
        lay_labels = {
            "high_clinical_validated": "Confirmed by an accredited clinical laboratory",
            "moderate_technical_unconfirmed": "Preliminary raw genomic signal (needs confirmation)",
            "low_exploratory_marker": "Low-certainty exploratory data (requires clinical confirmation)",
            "not_evaluable_for_gene": "Not evaluable from the current file",
            "population_baseline_only": "Population reference only (no personal genetic test)",
        }
        q1_map = {
            "high_clinical_validated": f"High: this result comes from a validated clinical lab report for {gene}.",
            "moderate_technical_unconfirmed": f"Moderate (unconfirmed in clinical lab): your raw file flagged a signal in {gene}, which does not replace a validated clinical report.",
            "low_exploratory_marker": f"Low / exploratory: the current data source for {gene} can produce false positives or relies on indirect markers and is not clinically confirmed.",
            "not_evaluable_for_gene": f"Not evaluable with this file: this technology has a known blind spot for {gene}.",
            "population_baseline_only": f"Population reference only: no personal clinical genetic test is loaded for {gene}.",
        }
        if cp.is_current_data_adequate:
            q2_txt = (
                f"Yes — your current validated report or ongoing clinical monitoring is generally sufficient for {drug_disp}. "
                "Never change or stop doses on your own."
            )
            q3_txt = "No whole-genome sequencing (WGS) or repeat genetic testing is needed."
        else:
            q2_txt = (
                f"Not enough on its own to change or stop {drug_disp}. Discuss with your doctor whether a targeted "
                f"clinical test ({loc_fn(cp.typical_tat_es)}) is appropriate."
            )
            q3_txt = (
                f"A full whole-genome test (WGS) is NOT usually needed: a targeted clinical test for {gene} "
                f"is faster ({loc_fn(cp.typical_tat_es)}), more accurate for this gene, and far more affordable."
            )
        adequacy_txt = (
            f"Current data is adequate to inform {drug_disp} via {gene}; WGS is not required."
            if cp.is_current_data_adequate
            else f"Current data ({pro_labels[band]}) is NOT sufficient for clinical confirmation of {gene}. Consider targeted clinical testing ({loc_fn(cp.typical_tat_es)}) rather than WGS."
        )
        wgs_txt = (
            f"Routine WGS is NOT recommended to confirm {gene}: targeted clinical assay ({loc_fn(cp.typical_tat_es)}) "
            "provides faster turnaround, validated clinical coverage, and avoids standard VCF blind spots at a fraction of the cost."
            if cp.testing_guidance_code != "wgs_only_if_broader_indication"
            else f"Targeted gene sequencing/panel ({loc_fn(cp.typical_tat_es)}) is preferred for {gene}; WES/WGS is considered only when a broader primary genetic diagnosis is suspected."
        )
        mg_note = (
            "Cost-effective option: because multiple active CPIC pharmacogenes are involved in this regimen, a single accredited multigene PGx panel (with CYP2D6 CNV) is faster and far less costly than isolated tests or WGS."
            if cp.multigene_panel_note_es
            else None
        )
    else:
        pro_labels = {
            "high_clinical_validated": f"Nível 1 · Alta certeza (laudo clínico validado · {gene})",
            "moderate_technical_unconfirmed": f"Nível 2 · Sinal técnico moderado não confirmado ({gene})",
            "low_exploratory_marker": f"Nível 3 · Sinal exploratório de baixa certeza ({gene})",
            "not_evaluable_for_gene": f"Ponto cego técnico · Não avaliável para {gene}",
            "population_baseline_only": f"Nível 4 · Apenas referência populacional (sem exame validado {gene})",
        }
        lay_labels = {
            "high_clinical_validated": "Dado confirmado por laboratório clínico acreditado",
            "moderate_technical_unconfirmed": "Sinal preliminar de arquivo genômico (a confirmar)",
            "low_exploratory_marker": "Dado exploratório de baixa certeza (requer confirmação clínica)",
            "not_evaluable_for_gene": "Não avaliável com o arquivo atual",
            "population_baseline_only": "Apenas referência populacional (sem exame genético pessoal)",
        }
        q1_map = {
            "high_clinical_validated": f"Alta: este dado vem de um laudo clínico validado para {gene}.",
            "moderate_technical_unconfirmed": f"Moderada (sem confirmação clínica): seu arquivo bruto detectou um sinal em {gene}, mas não substitui um laudo médico validado.",
            "low_exploratory_marker": f"Baixa / exploratória: a origem atual para {gene} pode gerar falsos positivos ou usar marcadores indiretos e ainda não foi confirmada.",
            "not_evaluable_for_gene": f"Não avaliável neste arquivo: este método possui um ponto cego técnico conhecido para {gene}.",
            "population_baseline_only": f"Apenas referência populacional: não há exame genético pessoal validado para {gene}.",
        }
        if cp.is_current_data_adequate:
            q2_txt = (
                f"Sim — o laudo atual ou o acompanhamento clínico estável costuma ser suficiente para {drug_disp}. "
                "Nunca suspenda nem altere doses por conta própria."
            )
            q3_txt = "Não é necessário fazer sequenciamento de genoma completo (WGS) nem repetir o exame."
        else:
            q2_txt = (
                f"Não basta sozinho para alterar ou suspender {drug_disp}. Converse com seu médico sobre confirmar "
                f"com um exame clínico dirigido ({loc_fn(cp.typical_tat_es)})."
            )
            q3_txt = (
                f"Não é necessário fazer um genoma completo (WGS): um exame clínico específico para {gene} "
                f"é mais rápido ({loc_fn(cp.typical_tat_es)}), mais preciso para este gene e muito mais acessível."
            )
        adequacy_txt = (
            f"O dado atual é adequado para orientar {drug_disp} na via {gene}; não requer WGS."
            if cp.is_current_data_adequate
            else f"O dado atual ({pro_labels[band]}) NÃO basta para confirmação clínica em {gene}. Avaliar teste clínico dirigido ({loc_fn(cp.typical_tat_es)}) em vez de WGS."
        )
        wgs_txt = (
            f"Não se recomenda WGS de rotina para confirmar {gene}: o ensaio clínico dirigido ({loc_fn(cp.typical_tat_es)}) "
            "entrega resposta mais rápida, cobertura clínica validada e custo muito menor, evitando pontos cegos de VCF padrão."
            if cp.testing_guidance_code != "wgs_only_if_broader_indication"
            else f"Para {gene}, prefere-se painel/sequenciamento dirigido ({loc_fn(cp.typical_tat_es)}); WES/WGS só se justifica diante de suspeita diagnóstica genética primária mais ampla."
        )
        mg_note = (
            "Opção custo-efetiva: como o esquema envolve múltiplos farmacogenes CPIC ativos, um único painel PGx clínico multigênico acreditado (com CNV de CYP2D6) resolve vários medicamentos de uma só vez, mais rápido e econômico do que testes isolados ou WGS."
            if cp.multigene_panel_note_es
            else None
        )

    return cp.model_copy(
        update={
            "certainty_label_pro_es": pro_labels.get(band, loc_fn(cp.certainty_label_pro_es)),
            "certainty_label_lay_es": lay_labels.get(band, loc_fn(cp.certainty_label_lay_es)),
            "certainty_modifiers_es": [loc_fn(m) for m in cp.certainty_modifiers_es],
            "adequacy_summary_pro_es": adequacy_txt,
            "targeted_test_name_es": loc_fn(cp.targeted_test_name_es),
            "targeted_test_rationale_es": loc_fn(cp.targeted_test_rationale_es),
            "typical_tat_es": loc_fn(cp.typical_tat_es),
            "multigene_panel_note_es": mg_note,
            "wgs_comparison_verdict_es": wgs_txt,
            "patient_three_questions": cp.patient_three_questions.model_copy(
                update={
                    "q1_certainty_today_es": q1_map.get(band, loc_fn(cp.patient_three_questions.q1_certainty_today_es)),
                    "q2_enough_or_confirm_es": q2_txt,
                    "q3_targeted_vs_wgs_es": q3_txt,
                }
            ),
        }
    )


def _localize_data_confidence(
    dc: DataConfidenceAssessment | None,
    lang: SupportedLang,
    loc_fn,
) -> DataConfidenceAssessment | None:
    if dc is None or lang == "es":
        return dc
    tot = dc.cube_curated_count + dc.cube_partial_live_count + dc.cube_unresolved_count
    if lang == "en":
        head_pro_map = {
            "high_complete": f"High data certainty ({dc.cube_curated_count}/{tot} curated Cube · complete context)",
            "moderate_context_gaps": f"Moderate data certainty ({dc.cube_curated_count}/{tot} Cube · context gaps)",
            "limited_unconfirmed_inputs": f"Limited certainty: unconfirmed PGx or partial coverage ({dc.cube_curated_count}/{tot} Cube)",
            "incomplete_blocking": f"Incomplete certainty ({dc.cube_curated_count}/{tot} Cube · {dc.cube_unresolved_count} unresolved)",
        }
        head_lay_map = {
            "high_complete": "Data quality: complete for this review",
            "moderate_context_gaps": "Good baseline — a few profile details are missing",
            "limited_unconfirmed_inputs": "Data needs confirmation: preliminary genetic signal or partial match",
            "incomplete_blocking": "Incomplete data: unrecognized medication names",
        }
        pgx_pro_map = {
            "clinical_confirmed_present": "Validated clinical PGx report loaded (Lane 1) for declared genes.",
            "exploratory_raw_present": "Exploratory raw genomic file (Lane 2): targeted clinical confirmation needed.",
            "mixed_confirmed_and_raw": "Mixed PGx: both validated clinical results and unconfirmed exploratory signals.",
            "verbal_unverified_present": "Verbal/recalled PGx without physical report (Lane 2 · low certainty): verify original lab report.",
            "population_only": "No personal genotype entered: PGx reflects CPIC (CC0) population reference frequencies.",
        }
        pgx_lay_map = {
            "clinical_confirmed_present": "Includes validated clinical pharmacogenetic lab results.",
            "exploratory_raw_present": "Includes preliminary raw DNA reading (pending clinical lab confirmation).",
            "mixed_confirmed_and_raw": "Includes both validated lab results and preliminary findings to confirm.",
            "verbal_unverified_present": "Genetic info was entered from memory without a report — verify with your lab document.",
            "population_only": "No personal genetic test entered (showing general population context).",
        }
        note_txt = (
            "Qualitative source-traceability and analytical coverage bands (Non-SaMD / Non-IVDR). "
            "They never represent individual diagnostic probabilities or replace accredited laboratory validation."
        )
        src_txt = f"Deterministic curated Cube (CPIC CC0, FDA SPL, AEMPS/CIMA · rev. {dc.knowledge_last_reviewed_iso})."
    else:
        head_pro_map = {
            "high_complete": f"Certeza alta ({dc.cube_curated_count}/{tot} no Cubo curado · perfil completo)",
            "moderate_context_gaps": f"Certeza moderada ({dc.cube_curated_count}/{tot} no Cubo · lacunas de contexto)",
            "limited_unconfirmed_inputs": f"Certeza limitada: PGx não confirmado ou cobertura parcial ({dc.cube_curated_count}/{tot} no Cubo)",
            "incomplete_blocking": f"Certeza incompleta ({dc.cube_curated_count}/{tot} no Cubo · {dc.cube_unresolved_count} não resolvido(s))",
        }
        head_lay_map = {
            "high_complete": "Qualidade dos dados: completa para esta revisão",
            "moderate_context_gaps": "Boa base — faltam alguns dados do seu perfil",
            "limited_unconfirmed_inputs": "Dados a confirmar: sinal genético preliminar ou cobertura parcial",
            "incomplete_blocking": "Dados incompletos: nomes de medicamentos não reconhecidos",
        }
        pgx_pro_map = {
            "clinical_confirmed_present": "Laudo clínico PGx validado carregado (Faixa 1) nos genes informados.",
            "exploratory_raw_present": "Arquivo genômico bruto exploratório (Faixa 2): requer confirmação clínica dirigida.",
            "mixed_confirmed_and_raw": "PGx misto: coexistem resultados clínicos validados e sinais exploratórios não confirmados.",
            "verbal_unverified_present": "PGx relatado verbalmente sem laudo físico (Faixa 2 · baixa certeza): verificar laudo original.",
            "population_only": "Sem genótipo pessoal carregado: contexto PGx baseado em frequências populacionais CPIC (CC0).",
        }
        pgx_lay_map = {
            "clinical_confirmed_present": "Inclui resultados validados de laboratório farmacogenético.",
            "exploratory_raw_present": "Inclui leitura preliminar de DNA bruto (pendente de confirmação em laboratório clínico).",
            "mixed_confirmed_and_raw": "Inclui resultados validados e também sinais preliminares a confirmar.",
            "verbal_unverified_present": "O dado genético foi informado de memória sem laudo; vale confirmar o documento.",
            "population_only": "Sem exame genético pessoal carregado (mostra orientação populacional geral).",
        }
        note_txt = (
            "Faixas qualitativas de rastreabilidade de origem e cobertura técnica (Não-SaMD / Não-IVDR). "
            "Não representam probabilidades diagnósticas individuais nem substituem validação laboratorial acreditada."
        )
        src_txt = f"Cubo curado determinístico local (CPIC CC0, FDA SPL, AEMPS/CIMA · rev. {dc.knowledge_last_reviewed_iso})."

    return dc.model_copy(
        update={
            "headline_pro_es": head_pro_map.get(dc.overall_band, loc_fn(dc.headline_pro_es)),
            "headline_lay_es": head_lay_map.get(dc.overall_band, loc_fn(dc.headline_lay_es)),
            "pgx_status_summary_pro_es": pgx_pro_map.get(dc.pgx_profile_status, loc_fn(dc.pgx_status_summary_pro_es)),
            "pgx_status_summary_lay_es": pgx_lay_map.get(dc.pgx_profile_status, loc_fn(dc.pgx_status_summary_lay_es)),
            "missing_context_cues": [
                c.model_copy(
                    update={
                        "label_pro_es": loc_fn(c.label_pro_es),
                        "label_lay_es": loc_fn(c.label_lay_es),
                        "why_it_matters_es": loc_fn(c.why_it_matters_es),
                    }
                )
                for c in dc.missing_context_cues
            ],
            "global_testing_strategy_es": loc_fn(dc.global_testing_strategy_es) if dc.global_testing_strategy_es else None,
            "official_sources_summary_es": src_txt,
            "no_samd_certainty_note_es": note_txt,
        }
    )


def localize_analyze_response(resp: AnalyzeResponse, lang: SupportedLang) -> AnalyzeResponse:
    """Localize AnalyzeResponse cleanly into EN or PT while keeping ES untouched."""
    if lang == "es":
        return resp.model_copy(update={"lang": "es"})

    # 1. Build canonical old_es -> localized display name map
    drug_name_map: dict[str, str] = {}
    for ds in resp.drugs:
        disp = get_drug_display_name(ds.drug.inn_en, ds.drug.inn_es, lang)
        drug_name_map[ds.drug.inn_es] = disp
        base = ds.drug.inn_es.split("(")[0].strip()
        if base and base not in drug_name_map:
            drug_name_map[base] = disp

    def _loc(s: str) -> str:
        return _translate_phrase_light(_replace_drug_names(s, drug_name_map), lang)

    def _loc_opt(s: str | None) -> str | None:
        return _loc(s) if s else s

    # 2. Overall headlines by vigilance level (native EN / PT)
    lvl = resp.overall_vigilance_level
    if lang == "en":
        overall_pat_map = {
            "priority": "Important items to confirm with your doctor or pharmacist before the next dose. Do not stop chronic essential medicines abruptly.",
            "moderate": "Your regimen has key details to organize (timing, follow-up labs, or clinical review) so everything works safely together.",
            "standard": "No major interactions or high-impact alerts were found for these medications. Keep routine follow-ups and an organized pillbox.",
            "incomplete": "Partial review: one or more names were not found in the local catalog; verify the exact active ingredients with your pharmacist.",
        }
        overall_cg_map = {
            "priority": "Priority check before giving the next dose: review the highlighted pair(s) with the prescriber or pharmacist.",
            "moderate": "Manageable precautions detected: follow the pillbox spacing and watch the listed signs calmly at home.",
            "standard": "No major clashes detected in this medication list; keep the daily pillbox schedule and routine checkups.",
            "incomplete": "Some entries could not be matched locally; double-check the box labels with a pharmacist.",
        }
        overall_clin_map = {
            "priority": "Tier 1 high-impact interaction, allergy, organ-function, or pre-prescribing alert detected—clinical reconciliation recommended.",
            "moderate": "Moderate PK/PD interaction, scheduling separation, or monitoring anchor identified; review Tier 2 findings and lab reference matrix.",
            "standard": "No major PK/PD interactions or high-impact PGx/age alerts detected in this regimen.",
            "incomplete": "Incomplete coverage: verify unresolved medication names before completing reconciliation.",
        }
    else:
        overall_pat_map = {
            "priority": "Há pontos importantes para confirmar com seu médico ou farmacêutico antes da próxima dose. Não suspenda remédios crônicos essenciais por conta própria.",
            "moderate": "Seu esquema tem detalhes importantes para organizar (horários, exames ou revisão clínica) para que tudo funcione com segurança.",
            "standard": "Não foram identificados alertas maiores para estes medicamentos. Mantenha o porta-comprimidos organizado e os controles habituais.",
            "incomplete": "Revisão parcial: algum nome não foi reconhecido no catálogo local; confirme o princípio ativo exato com seu farmacêutico.",
        }
        overall_cg_map = {
            "priority": "Conferência prioritária antes da próxima dose: valide os cruzamentos destacados com o médico ou farmacêutico.",
            "moderate": "Cuidados manejáveis identificados: siga os horários separados do porta-comprimidos e observe os sinais com tranquilidade.",
            "standard": "Sem choques maiores detectados nesta lista; mantenha os horários e consultas de rotina.",
            "incomplete": "Alguns nomes não foram localizados; confira as caixas com um farmacêutico.",
        }
        overall_clin_map = {
            "priority": "Alerta Tier 1 de alto impacto detectado (interação maior, alergia, função orgânica ou pré-prescrição) — recomendada conciliação clínica.",
            "moderate": "Interação moderada PK/PD, ajuste de horários ou ponto de monitorização identificado; revisar achados Tier 2 e matriz de exames.",
            "standard": "Sem interações maiores PK/PD nem alertas PGx/etários de alto impacto detectados neste esquema.",
            "incomplete": "Cobertura incompleta: confirmar princípios ativos não reconhecidos antes de encerrar a conciliação.",
        }

    # 3. Localize CountryContext
    c_ctx = resp.country_context
    c_name = get_country_display_name(c_ctx.iso2, c_ctx.country_name_es, lang)
    pg_label = get_biogeog_label(c_ctx.primary_biogeographical_group, c_ctx.primary_biogeographical_group_es, lang)
    loc_country = c_ctx.model_copy(
        update={
            "country_name_es": c_name,
            "primary_biogeographical_group_es": pg_label,
            "admixture_note_es": localize_admixture_note(c_name, pg_label, c_ctx.admixture_note_es, lang),
            "formulary_note_es": _loc(c_ctx.formulary_note_es),
        }
    )

    # 4. Localize Drugs summaries
    loc_drugs = []
    for ds in resp.drugs:
        disp = drug_name_map.get(ds.drug.inn_es, ds.drug.inn_es)
        loc_drug = ds.drug.model_copy(
            update={
                "inn_es": disp,
                "therapeutic_class_es": localize_drug_class_or_role(ds.drug.therapeutic_class_es, lang),
                "patient_role_es": localize_drug_class_or_role(ds.drug.patient_role_es, lang),
                "discontinuation_label_es": _loc(ds.drug.discontinuation_label_es),
                "discontinuation_note_es": _loc(ds.drug.discontinuation_note_es),
                "therapeutic_goal_label_es": _loc(ds.drug.therapeutic_goal_label_es),
                "onset_short_es": _loc(ds.drug.onset_short_es),
                "how_to_know_works_es": _loc(ds.drug.how_to_know_works_es),
                "expected_harmless_es": [_loc(x) for x in ds.drug.expected_harmless_es],
            }
        )
        loc_drugs.append(
            ds.model_copy(
                update={
                    "drug": loc_drug,
                    "reasons_patient_es": [_loc(r) for r in ds.reasons_patient_es],
                    "reasons_caregiver_es": [_loc(r) for r in ds.reasons_caregiver_es],
                    "reasons_clinical_es": [_loc(r) for r in ds.reasons_clinical_es],
                    "enzyme_roles": [
                        er.model_copy(update={"role_es": _loc(er.role_es), "strength_es": _loc(er.strength_es), "note_es": _loc_opt(er.note_es)})
                        for er in ds.enzyme_roles
                    ],
                    "red_flag_symptoms_es": [_loc(s) for s in ds.red_flag_symptoms_es],
                    "common_effects_es": [_loc(s) for s in ds.common_effects_es],
                    "symptoms_to_watch_es": [_loc(s) for s in ds.symptoms_to_watch_es],
                    "practical_tips_es": [_loc(s) for s in ds.practical_tips_es],
                    "pgx_findings": [
                        p.model_copy(
                            update={
                                "drug_inn_es": disp,
                                "reference_population_es": get_biogeog_label(p.reference_population, p.reference_population_es, lang),
                                "patient_summary_es": _loc(p.patient_summary_es),
                                "caregiver_summary_es": _loc(p.caregiver_summary_es),
                                "how_to_monitor_without_test_es": _loc(p.how_to_monitor_without_test_es),
                                "clinical_detail_es": _loc(p.clinical_detail_es),
                                "dose_guidance_summary_es": _loc_opt(p.dose_guidance_summary_es),
                                "constancy_note_es": _loc_opt(p.constancy_note_es),
                                "technique_limitations_es": _loc_opt(p.technique_limitations_es),
                                "phenoconverted_by_es": _loc_opt(p.phenoconverted_by_es),
                                "confidence_profile": _localize_pgx_confidence_profile(
                                    p.confidence_profile, p.gene, disp, lang, _loc
                                ),
                                "phenotype_distribution": [
                                    pb.model_copy(
                                        update={
                                            "label_es": get_phenotype_label(pb.phenotype, pb.label_es, lang, gene=p.gene),
                                            "patient_label_es": _loc(pb.patient_label_es) if pb.patient_label_es else pb.patient_label_es,
                                        }
                                    )
                                    for pb in p.phenotype_distribution
                                ],
                                "population_comparison": [
                                    pc.model_copy(
                                        update={
                                            "label_es": get_biogeog_label(pc.biogeographical_group, pc.label_es, lang),
                                            "phenotypes": [
                                                pf_item.model_copy(
                                                    update={
                                                        "label_es": get_phenotype_label(pf_item.phenotype, pf_item.label_es, lang, gene=p.gene),
                                                        "patient_label_es": _loc(pf_item.patient_label_es) if pf_item.patient_label_es else pf_item.patient_label_es,
                                                    }
                                                )
                                                for pf_item in pc.phenotypes
                                            ],
                                        }
                                    )
                                    for pc in p.population_comparison
                                ],
                                "structured_alternatives": [
                                    alt.model_copy(
                                        update={
                                            "target_drug_es": drug_name_map.get(alt.target_drug_es, _loc(alt.target_drug_es)),
                                            "label_es": _loc(alt.label_es),
                                            "rationale_es": _loc(alt.rationale_es),
                                            "monitoring_labs": [_loc(lb) for lb in alt.monitoring_labs],
                                            "replacement_drug_es": (
                                                get_drug_display_name(
                                                    alt.replacement_drug_inn_en,
                                                    alt.replacement_drug_es or alt.replacement_drug_inn_en,
                                                    lang,
                                                )
                                                if alt.replacement_drug_inn_en
                                                else _loc_opt(alt.replacement_drug_es)
                                            ),
                                            "evidence_grade_label_es": _loc_opt(alt.evidence_grade_label_es),
                                        }
                                    )
                                    for alt in p.structured_alternatives
                                ],
                            }
                        )
                        for p in ds.pgx_findings
                    ],
                }
            )
        )

    # 5. Localize Friendly Guide (native greetings & status headlines!)
    loc_fg = resp.friendly_guide
    if loc_fg is not None:
        mood = loc_fg.companion_mood
        if lang == "en":
            greet_map = {
                "calm": "Hi! I'm Pascal. I checked your medications calmly: no urgent clashes turned up—here is how to organize them clearly.",
                "attentive": "Hi, I'm Pascal. I reviewed your list carefully: there are a few practical points (timing, labs, or questions) worth checking with your doctor or pharmacist.",
                "guardian": "Hi, I'm Pascal in Guardian mode. I spotted an important combination to verify before your next dose—stay calm and never stop chronic pills on your own.",
            }
            status_head = {
                "expected_well_known": "Well-known combination with no major clashes detected",
                "expected_with_follow_up": "Common combination — keep simple timing & follow-up checks",
                "needs_doctor_review": "Worth reviewing with your doctor or pharmacist soon",
                "priority_pause_and_ask": "Confirm this combination with your doctor/pharmacist before the next dose",
                "incomplete_review": "Partial review — verify unrecognized medication names",
            }
            ask_sum = {
                "routine_next_visit": "Bring these brief questions to your next scheduled visit.",
                "ask_more_info": "Ask your doctor or pharmacist to review these points calmly.",
                "confirm_before_next_dose": "Confirm the highlighted point with your doctor or pharmacist before taking the next dose.",
            }
        else:
            greet_map = {
                "calm": "Olá! Sou o Pascal. Revisei seus medicamentos com tranquilidade: não apareceram choques urgentes — veja como organizar tudo com clareza.",
                "attentive": "Olá, sou o Pascal. Analisei sua lista com atenção: há alguns detalhes práticos (horários, exames ou perguntas) que valem conversar com seu médico ou farmacêutico.",
                "guardian": "Olá, sou o Pascal em modo Guardião. Encontrei uma combinação importante para confirmar antes da próxima dose — mantenha a calma e nunca pare remédios crônicos por conta própria.",
            }
            status_head = {
                "expected_well_known": "Combinação conhecida sem choques maiores detectados",
                "expected_with_follow_up": "Combinação habitual — manter horários e controles simples",
                "needs_doctor_review": "Vale revisar com seu médico ou farmacêutico em breve",
                "priority_pause_and_ask": "Confirme esta combinação com seu médico/farmacêutico antes da próxima dose",
                "incomplete_review": "Revisão parcial — confirme os nomes não reconhecidos",
            }
            ask_sum = {
                "routine_next_visit": "Leve estas perguntas breves para sua próxima consulta de rotina.",
                "ask_more_info": "Converse com seu médico ou farmacêutico sobre estes detalhes com calma.",
                "confirm_before_next_dose": "Confirme o ponto destacado com seu médico ou farmacêutico antes da próxima dose.",
            }

        lg = loc_fg.lifestyle_guidance
        loc_lg = lg.model_copy(
            update={
                "food": lg.food.model_copy(
                    update={
                        "headline_es": _loc(lg.food.headline_es),
                        "general_tip_es": _loc(lg.food.general_tip_es),
                        "items": [it.model_copy(update={"drug_inn_es": drug_name_map.get(it.drug_inn_es, it.drug_inn_es), "advice_es": _loc(it.advice_es)}) for it in lg.food.items],
                    }
                ),
                "alcohol": lg.alcohol.model_copy(
                    update={
                        "headline_es": _loc(lg.alcohol.headline_es),
                        "general_tip_es": _loc(lg.alcohol.general_tip_es),
                        "items": [it.model_copy(update={"drug_inn_es": drug_name_map.get(it.drug_inn_es, it.drug_inn_es), "advice_es": _loc(it.advice_es)}) for it in lg.alcohol.items],
                    }
                ),
                "smoking": lg.smoking.model_copy(
                    update={
                        "headline_es": _loc(lg.smoking.headline_es),
                        "general_tip_es": _loc(lg.smoking.general_tip_es),
                        "items": [it.model_copy(update={"drug_inn_es": drug_name_map.get(it.drug_inn_es, it.drug_inn_es), "advice_es": _loc(it.advice_es)}) for it in lg.smoking.items],
                    }
                ),
                "other_daily_notes_es": [_loc(n) for n in lg.other_daily_notes_es],
            }
        )
        loc_fg = loc_fg.model_copy(
            update={
                "companion_greeting_es": greet_map.get(mood, loc_fg.companion_greeting_es),
                "combination_headline_es": status_head.get(loc_fg.combination_status, _loc(loc_fg.combination_headline_es)),
                "combination_explanation_es": _loc(loc_fg.combination_explanation_es),
                "ask_doctor_summary_es": ask_sum.get(loc_fg.ask_doctor_level, _loc(loc_fg.ask_doctor_summary_es)),
                "ask_doctor_questions_es": [_loc(q) for q in loc_fg.ask_doctor_questions_es],
                "pregnancy_banner_es": _loc_opt(loc_fg.pregnancy_banner_es),
                "pediatric_note_es": _loc_opt(loc_fg.pediatric_note_es),
                "lifestyle_guidance": loc_lg,
                "duration_assessments": [
                    da.model_copy(
                        update={
                            "drug_inn_es": drug_name_map.get(da.drug_inn_es, da.drug_inn_es),
                            "current_stage_label_es": _loc(da.current_stage_label_es),
                            "expected_window_es": _loc(da.expected_window_es),
                            "friendly_note_es": _loc(da.friendly_note_es),
                        }
                    )
                    for da in loc_fg.duration_assessments
                ],
            }
        )

    # 6. Localize Daily Schedule Plan
    loc_sched = resp.daily_schedule
    if loc_sched is not None:
        slot_labels = _SLOT_LABELS_EN if lang == "en" else _SLOT_LABELS_PT
        food_labels = _FOOD_RULE_EN if lang == "en" else _FOOD_RULE_PT
        loc_sched = loc_sched.model_copy(
            update={
                "slots": [
                    sl.model_copy(
                        update={
                            "label_es": slot_labels.get(sl.slot_id, _loc(sl.label_es)),
                            "suggested_time_es": _loc(sl.suggested_time_es),
                            "items": [
                                it.model_copy(
                                    update={
                                        "drug_inn_es": drug_name_map.get(it.drug_inn_es, it.drug_inn_es),
                                        "food_instruction_es": food_labels.get(it.food_rule_code, _loc(it.food_instruction_es)),
                                        "frequency_label_es": _loc(it.frequency_label_es),
                                        "duration_label_es": _loc(it.duration_label_es),
                                        "interaction_note_es": _loc_opt(it.interaction_note_es),
                                        "recommendation_es": _loc_opt(it.recommendation_es),
                                        "badges_es": [_loc(b) for b in it.badges_es],
                                        "swallowing_note_es": _loc_opt(it.swallowing_note_es),
                                    }
                                )
                                for it in sl.items
                            ],
                        }
                    )
                    for sl in loc_sched.slots
                ],
                "spacing_conflicts_resolved_es": [_loc(x) for x in loc_sched.spacing_conflicts_resolved_es],
                "pillbox_warnings_es": [_loc(x) for x in loc_sched.pillbox_warnings_es],
                "cannot_fix_by_spacing_es": [_loc(x) for x in loc_sched.cannot_fix_by_spacing_es],
                "preloaded_interactions_es": [_loc(x) for x in loc_sched.preloaded_interactions_es],
                "preloaded_recommendations_es": [_loc(x) for x in loc_sched.preloaded_recommendations_es],
            }
        )

    # 7. Localize Interactions, Phenoconversions, Alerts, Monitoring, Questions, Brief & Passive ADR
    loc_interactions = [
        inter.model_copy(
            update={
                "drug_a_es": drug_name_map.get(inter.drug_a_es, inter.drug_a_es),
                "drug_b_es": drug_name_map.get(inter.drug_b_es, inter.drug_b_es),
                "title_es": _loc(inter.title_es),
                "patient_title_es": _loc(inter.patient_title_es),
                "patient_summary_es": _loc(inter.patient_summary_es),
                "caregiver_summary_es": _loc(inter.caregiver_summary_es),
                "clinical_detail_es": _loc(inter.clinical_detail_es),
                "management_es": _loc(inter.management_es),
                "spacing_note_es": _loc_opt(inter.spacing_note_es),
                "alternative_discussion_es": _loc_opt(inter.alternative_discussion_es),
                "red_flag_symptoms_es": [_loc(s) for s in inter.red_flag_symptoms_es],
                "symptoms_to_watch_es": [_loc(s) for s in inter.symptoms_to_watch_es],
                "monitoring_labs_es": [_loc(s) for s in inter.monitoring_labs_es],
            }
        )
        for inter in resp.interactions
    ]

    loc_phenoconversions = [
        pc.model_copy(
            update={
                "victim_es": drug_name_map.get(pc.victim_es, pc.victim_es),
                "perpetrator_es": drug_name_map.get(pc.perpetrator_es, pc.perpetrator_es),
                "baseline_phenotype_example": _loc(pc.baseline_phenotype_example),
                "effective_phenotype_shift": _loc(pc.effective_phenotype_shift),
                "shifted_population_note_es": _loc_opt(pc.shifted_population_note_es),
                "patient_summary_es": _loc(pc.patient_summary_es),
                "caregiver_summary_es": _loc(pc.caregiver_summary_es),
                "clinical_detail_es": _loc(pc.clinical_detail_es),
            }
        )
        for pc in resp.phenoconversions
    ]

    loc_bfd = resp.before_first_dose
    if loc_bfd is not None:
        loc_bfd = loc_bfd.model_copy(
            update={
                "headline_patient_es": overall_pat_map.get(lvl, _loc(loc_bfd.headline_patient_es)),
                "headline_caregiver_es": overall_cg_map.get(lvl, _loc(loc_bfd.headline_caregiver_es)),
                "clashing_pairs_es": [_loc(p) for p in loc_bfd.clashing_pairs_es],
                "patient_quick_questions_es": [_loc(q) for q in loc_bfd.patient_quick_questions_es],
                "pharmacist_quick_questions_es": [_loc(q) for q in loc_bfd.pharmacist_quick_questions_es],
            }
        )

    loc_monitoring = [
        m.model_copy(
            update={
                "test_name_es": _loc(m.test_name_es),
                "timing_es": _loc(m.timing_es),
                "rationale_es": _loc(m.rationale_es),
                "linked_drugs_es": [drug_name_map.get(d, d) for d in m.linked_drugs_es],
            }
        )
        for m in resp.monitoring_orders
    ]

    loc_questions = [
        q.model_copy(
            update={
                "question_es": _loc(q.question_es),
                "question_caregiver_es": _loc(q.question_caregiver_es),
                "rationale_es": _loc(q.rationale_es),
            }
        )
        for q in resp.consultation_questions
    ]

    loc_brief = resp.clinical_brief_30s
    if loc_brief is not None:
        loc_brief = loc_brief.model_copy(
            update={
                "reconciliation_summary_es": _loc(loc_brief.reconciliation_summary_es),
                "key_bullets_es": [_loc(b) for b in loc_brief.key_bullets_es],
                "prm_need_bullets_es": [_loc(b) for b in loc_brief.prm_need_bullets_es],
                "prm_effectiveness_bullets_es": [_loc(b) for b in loc_brief.prm_effectiveness_bullets_es],
                "prm_safety_bullets_es": [_loc(b) for b in loc_brief.prm_safety_bullets_es],
                "ehr_copy_text_es": _loc(loc_brief.ehr_copy_text_es),
                "pharmacist_referral_sbar_es": _loc(loc_brief.pharmacist_referral_sbar_es),
            }
        )

    loc_acb = resp.anticholinergic_burden
    if loc_acb is not None:
        loc_acb = loc_acb.model_copy(
            update={
                "items": [it.model_copy(update={"drug_inn_es": drug_name_map.get(it.drug_inn_es, it.drug_inn_es)}) for it in loc_acb.items],
                "patient_summary_es": _loc(loc_acb.patient_summary_es),
                "clinical_detail_es": _loc(loc_acb.clinical_detail_es),
            }
        )

    loc_passive = localize_passive_adr_assessment(resp.passive_adr_assessment, lang, drug_name_map)
    loc_data_conf = _localize_data_confidence(resp.data_confidence, lang, _loc)

    return resp.model_copy(
        update={
            "lang": lang,
            "disclaimer_es": DISCLAIMER_BY_LANG[lang],
            "overall_headline_patient_es": overall_pat_map.get(lvl, resp.overall_headline_patient_es),
            "overall_headline_caregiver_es": overall_cg_map.get(lvl, resp.overall_headline_caregiver_es),
            "overall_headline_clinical_es": overall_clin_map.get(lvl, resp.overall_headline_clinical_es),
            "country_context": loc_country,
            "drugs": loc_drugs,
            "friendly_guide": loc_fg,
            "before_first_dose": loc_bfd,
            "daily_schedule": loc_sched,
            "interactions": loc_interactions,
            "phenoconversions": loc_phenoconversions,
            "anticholinergic_burden": loc_acb,
            "monitoring_orders": loc_monitoring,
            "consultation_questions": loc_questions,
            "clinical_brief_30s": loc_brief,
            "passive_adr_assessment": loc_passive,
            "data_confidence": loc_data_conf,
            "teach_back_points_es": [_loc(t) for t in resp.teach_back_points_es],
            "red_flag_checklist_es": [_loc(t) for t in resp.red_flag_checklist_es],
            "symptoms_checklist_es": [_loc(t) for t in resp.symptoms_checklist_es],
            "practical_tips_summary_es": [_loc(t) for t in resp.practical_tips_summary_es],
        }
    )
