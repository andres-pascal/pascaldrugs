"""Generate the v0.9.5 Physician Clinical Validation Pack (40 real tracer cases across 4 batches).

Runs all 40 clinical vignettes against the live offline-first Pascal v0.9.0 engine
(`enable_live_apis=False`, Knowledge Cube SQLite) and exports:
  1. `backend/clinical_review_pack_v095.json` (structured audit snapshot)
  2. Markdown review dossier (optional `--md-out <path>`) for rapid physician sign-off.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.config import settings
from app.db import init_db
from app.engine.analyzer import run_analysis
from app.schemas import AnalyzeRequest


@dataclass
class TracerCase:
    case_id: str
    batch: int
    batch_title: str
    title: str
    clinical_focus: str
    expected_summary: str
    payload: dict[str, Any]
    min_expected_vigilance: str | None = None
    max_expected_vigilance: str | None = None
    expect_mood: str | None = None
    expect_passive_triage: str | None = None


def build_40_tracer_cases() -> list[TracerCase]:
    b1 = "Lote 1 — Contraindicaciones graves y seguridad crítica"
    b2 = "Lote 2 — Consulta ambulatoria cotidiana, embarazo y pediatría"
    b3 = "Lote 3 — Geriatría, farmacogenómica y módulo pasivo de RAM (texto libre)"
    b4 = "Lote 4 — Automedicación, revisión incompleta y controles negativos (anti-sobrealerta)"

    return [
        # ==================== LOTE 1 (C01 - C10) ====================
        TracerCase(
            case_id="C01",
            batch=1,
            batch_title=b1,
            title="Nitratos + PDE5 (sugerido en farmacia)",
            clinical_focus="Hipotensión fatal: dinitrato de isosorbida crónico + sildenafilo sugerido en farmacia.",
            expected_summary="Vigilancia priority, Pascal guardian, veredicto hold_and_confirm y sildenafilo en ranura hold_confirm.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Isosorbida", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "coronary_disease"},
                    {"name": "Sildenafilo", "status": "new_rx", "prescription_source": "pharmacy_suggested"},
                ],
                "profile": {"age_band": "65-79", "sex": "male", "country_iso2": "PE"},
            },
        ),
        TracerCase(
            case_id="C02",
            batch=1,
            batch_title=b1,
            title="Claritromicina + Ergotamina (ergotismo / isquemia)",
            clinical_focus="Inhibición potente CYP3A4 sobre alcaloide ergótico en paciente con migraña.",
            expected_summary="Vigilancia priority, interacción major con ergotismo/vasoespasmo y pausa previa.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Ergotamina", "status": "otc_supplement", "prescription_source": "self_or_other", "purpose_code": "migraine"},
                    {"name": "Claritromicina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "respiratory_infection"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "CO"},
            },
        ),
        TracerCase(
            case_id="C03",
            batch=1,
            batch_title=b1,
            title="Paxlovid (nirmatrelvir/ritonavir) + Atorvastatina + Apixabán",
            clinical_focus="Ritonavir como inhibidor potente CYP3A4/P-gp sobre anticoagulante directo y estatina crónica.",
            expected_summary="Vigilancia priority, alerta major sobre apixabán y atorvastatina, guía clara de pausa médica.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Apixabán", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "anticoagulation"},
                    {"name": "Atorvastatina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "dyslipidemia"},
                    {"name": "Paxlovid", "status": "new_rx", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "65-79", "sex": "male", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C04",
            batch=1,
            batch_title=b1,
            title="Triple Whammy en ERC moderada (Enalapril + HCTZ + Ibuprofeno)",
            clinical_focus="Riesgo agudo de lesión renal aguda (IECA + diurético + AINE) en enfermedad renal crónica.",
            expected_summary="Vigilancia priority, alerta Triple Whammy + ajuste renal y regla de días enfermos.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Enalapril", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Hidroclorotiazida", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Ibuprofeno", "status": "otc_supplement", "prescription_source": "pharmacy_suggested", "purpose_code": "pain_inflammation"},
                ],
                "profile": {"age_band": "65-79", "sex": "male", "country_iso2": "CL", "renal_status": "moderate_ckd"},
            },
        ),
        TracerCase(
            case_id="C05",
            batch=1,
            batch_title=b1,
            title="Sintrom (acenocumarol) + Pylera (H. pylori) + Omeprazol",
            clinical_focus="Expansión FDC 1->3 (bismuto/metronidazol/tetraciclina) + elevación de INR por metronidazol.",
            expected_summary="Vigilancia priority, expansión correcta de Pylera, alerta de sangrado/INR y sinergia H. pylori.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Sintrom", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "anticoagulation"},
                    {"name": "Pylera", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "h_pylori"},
                    {"name": "Omeprazol", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "h_pylori"},
                ],
                "profile": {"age_band": "65-79", "sex": "female", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C06",
            batch=1,
            batch_title=b1,
            title="Litio + Diclofenaco (farmacia) + Hidroclorotiazida",
            clinical_focus="Toxicidad por litio por doble reducción de aclaramiento renal (AINE + tiazida).",
            expected_summary="Vigilancia priority, alerta major de toxicidad por litio y recomendación de consultar antes de tomar AINE.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Litio", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Hidroclorotiazida", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Diclofenaco", "status": "otc_supplement", "prescription_source": "pharmacy_suggested", "purpose_code": "pain_inflammation"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "AR"},
            },
        ),
        TracerCase(
            case_id="C07",
            batch=1,
            batch_title=b1,
            title="Alergia a penicilina + Augmentine (amoxicilina/clavulánico)",
            clinical_focus="Detección inmediata de reactividad cruzada/directa betalactámica por antecedente declarado.",
            expected_summary="Vigilancia priority, alerta crítica de alergia a penicilina y bloqueo antes de la primera dosis.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Augmentine", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "respiratory_infection"},
                    {"name": "Paracetamol", "status": "otc_supplement", "prescription_source": "prescribed_md", "purpose_code": "fever"},
                ],
                "profile": {
                    "age_band": "18-39",
                    "sex": "female",
                    "country_iso2": "ES",
                    "allergies": ["penicillin_betalactam"],
                },
            },
        ),
        TracerCase(
            case_id="C08",
            batch=1,
            batch_title=b1,
            title="Síndrome de Reye pediátrico (Aspirina en niño de 7 años con fiebre)",
            clinical_focus="Contraindicación absoluta de salicilatos en cuadros febriles pediátricos sin marcar 'no suspender'.",
            expected_summary="Vigilancia priority, alerta Reye, Aspirina NO etiquetada 'never_stop_abruptly' y en pausa/evitar.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Aspirina", "status": "otc_supplement", "prescription_source": "self_or_other", "purpose_code": "fever"},
                    {"name": "Paracetamol", "status": "otc_supplement", "prescription_source": "prescribed_md", "purpose_code": "fever"},
                ],
                "profile": {
                    "age_band": "0-17",
                    "pediatric_sub_band": "6-11",
                    "weight_kg": 24.0,
                    "sex": "male",
                    "country_iso2": "MX",
                },
            },
        ),
        TracerCase(
            case_id="C09",
            batch=1,
            batch_title=b1,
            title="Colchicina + Claritromicina + Simvastatina en ERC moderada",
            clinical_focus="Toxicidad potencialmente fatal de colchicina y rabdomiólisis por simvastatina con inhibidor CYP3A4/P-gp.",
            expected_summary="Vigilancia priority, múltiples DDI major (colchicina+claritromicina y simvastatina+claritromicina).",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Simvastatina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "dyslipidemia"},
                    {"name": "Colchicina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gout"},
                    {"name": "Claritromicina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "respiratory_infection"},
                ],
                "profile": {"age_band": "65-79", "sex": "male", "country_iso2": "ES", "renal_status": "moderate_ckd"},
            },
        ),
        TracerCase(
            case_id="C10",
            batch=1,
            batch_title=b1,
            title="Riesgo severo de hiperpotasemia (Enalapril + Espironolactona + Bactrim)",
            clinical_focus="Tríada clásica de hiperkalemia (IECA + ARM + trimetoprim) más uso de sal de potasio.",
            expected_summary="Vigilancia priority, alerta major de hiperpotasemia y precaución por sal de potasio.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Enalapril", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "heart_failure"},
                    {"name": "Espironolactona", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "heart_failure"},
                    {"name": "Bactrim", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "uti"},
                ],
                "profile": {
                    "age_band": "65-79",
                    "sex": "male",
                    "country_iso2": "CL",
                    "renal_status": "moderate_ckd",
                    "exposures": ["potassium_salt"],
                },
            },
        ),

        # ==================== LOTE 2 (C11 - C20) ====================
        TracerCase(
            case_id="C11",
            batch=2,
            batch_title=b2,
            title="Gripe en hipertenso (Losartán + Tapsin Antigripal de farmacia)",
            clinical_focus="Descongestivo simpaticomimético en antigripal compuesto elevando PA y reduciendo eficacia de losartán.",
            expected_summary="Expansión FDC del antigripal, alerta de riesgo hipertensivo con pseudoefedrina/fenilefrina y origen no médico.",
            min_expected_vigilance="moderate",
            payload={
                "medication_entries": [
                    {"name": "Losartán", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Tapsin", "status": "otc_supplement", "prescription_source": "pharmacy_suggested", "purpose_code": "cold_flu"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "CL"},
            },
        ),
        TracerCase(
            case_id="C12",
            batch=2,
            batch_title=b2,
            title="GLP-1 semanal + Levotiroxina + Metformina (Ozempic)",
            clinical_focus="Pauta semanal en pastillero (`weekly_fixed`), retraso de vaciamiento gástrico y ajuste de TSH/ayunas.",
            expected_summary="Semaglutida en ranura semanal (`weekly_fixed`), separación en ayunas para levotiroxina, tono sereno/atento.",
            payload={
                "medication_entries": [
                    {"name": "Levotiroxina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypothyroidism"},
                    {"name": "Metformina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "diabetes_t2"},
                    {"name": "Semaglutida", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "diabetes_t2"},
                ],
                "profile": {"age_band": "40-64", "sex": "female", "country_iso2": "CL"},
            },
        ),
        TracerCase(
            case_id="C13",
            batch=2,
            batch_title=b2,
            title="ITU en mujer joven (Nitrofurantoína + Fenazopiridina + Anticonceptivo)",
            clinical_focus="Sin alarma exagerada por G6PD (nivel moderado), explicación de orina naranja esperada y sin falsa alarma anticonceptiva.",
            expected_summary="Vigilancia moderate/standard (NO priority exagerada), nota esperada de orina naranja y ciclo completo antibiótico.",
            max_expected_vigilance="moderate",
            payload={
                "medication_entries": [
                    {"name": "Etinilestradiol", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "contraception"},
                    {"name": "Nitrofurantoína", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "uti"},
                    {"name": "Fenazopiridina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "uti"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "CO"},
            },
        ),
        TracerCase(
            case_id="C14",
            batch=2,
            batch_title=b2,
            title="Lumbalgia aguda con receta (Enantyum + Ciclobenzaprina + Omeprazol)",
            clinical_focus="Esquema musculoesquelético esperado con gastroprotección; aviso de somnolencia/conducción y duración breve.",
            expected_summary="Reconoce gastroprotección coherente con omeprazol, advierte sedación de ciclobenzaprina y duración corta.",
            payload={
                "medication_entries": [
                    {"name": "Enantyum", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "pain_inflammation"},
                    {"name": "Ciclobenzaprina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "muscle_spasm"},
                    {"name": "Omeprazol", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gastroprotection"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C15",
            batch=2,
            batch_title=b2,
            title="Gota (Alopurinol + Colchicina) con consumo de alcohol",
            clinical_focus="Combinación terapéutica esperada en inicio de gota + aviso claro sobre alcohol y no suspender alopurinol de golpe.",
            expected_summary="Guía clara de evitar alcohol (gatilla brotes + toxicidad) y vigilancia gastrointestinal con colchicina.",
            payload={
                "medication_entries": [
                    {"name": "Alopurinol", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "gout"},
                    {"name": "Colchicina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gout"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "AR", "exposures": ["alcohol"]},
            },
        ),
        TracerCase(
            case_id="C16",
            batch=2,
            batch_title=b2,
            title="Embarazo: Levotiroxina + Hierro + Calcio + Ácido fólico",
            clinical_focus="Separación horaria crítica (quelación de levotiroxina por hierro y calcio) sin alarmar sobre seguridad gestacional.",
            expected_summary="Pastillero separa levotiroxina en ayunas de hierro y calcio (>=4 h), sin alertas teratogénicas falsas.",
            payload={
                "medication_entries": [
                    {"name": "Levotiroxina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypothyroidism"},
                    {"name": "Sulfato ferroso", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "anemia"},
                    {"name": "Calcio", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Ácido fólico", "status": "chronic", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "pregnant": True, "country_iso2": "CO"},
            },
        ),
        TracerCase(
            case_id="C17",
            batch=2,
            batch_title=b2,
            title="Pediatría segura con receta: Paracetamol + Ibuprofeno (niña 6 años)",
            clinical_focus="Manejo febril habitual recetado por pediatra; foco en dosis por peso (22 kg) y evitar duplicar marcas.",
            expected_summary="Tono atento/calmo sin falsa contraindicación, recordatorio de dosificación por peso en pediatría.",
            max_expected_vigilance="moderate",
            payload={
                "medication_entries": [
                    {"name": "Paracetamol", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "fever"},
                    {"name": "Ibuprofeno", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "fever"},
                ],
                "profile": {
                    "age_band": "0-17",
                    "pediatric_sub_band": "6-11",
                    "weight_kg": 22.0,
                    "sex": "female",
                    "country_iso2": "MX",
                },
            },
        ),
        TracerCase(
            case_id="C18",
            batch=2,
            batch_title=b2,
            title="Ansiedad: Escitalopram + Hierba de San Juan + CBD (herbolario)",
            clinical_focus="Riesgo serotoninérgico (ISRS + hipérico) e inhibición CYP2C19 por CBD en suplementación no médica.",
            expected_summary="Vigilancia priority, alerta clara de síndrome serotoninérgico con hipérico e interacción con CBD.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Escitalopram", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "anxiety"},
                ],
                "profile": {
                    "age_band": "18-39",
                    "sex": "male",
                    "country_iso2": "MX",
                    "exposures": ["st_johns_wort", "cbd"],
                },
            },
        ),
        TracerCase(
            case_id="C19",
            batch=2,
            batch_title=b2,
            title="Osteoporosis: Alendronato semanal + Calcio + Vitamina D + Omeprazol",
            clinical_focus="Ranura semanal en ayunas estrictas (postura erguida 30 min) separada del calcio + precaución fractura/IBP.",
            expected_summary="Alendronato separado del calcio y ubicado en toma semanal / ayunas estrictas con agua sola.",
            payload={
                "medication_entries": [
                    {"name": "Alendronato", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Calcio", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Vitamina D", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Omeprazol", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "gerd"},
                ],
                "profile": {"age_band": "65-79", "sex": "female", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C20",
            batch=2,
            batch_title=b2,
            title="Tabaco y CYP1A2 en salud mental (Olanzapina en fumador activo)",
            clinical_focus="Inducción CYP1A2 por hidrocarburos del tabaco: riesgo de toxicidad si deja de fumar sin ajustar dosis.",
            expected_summary="Guía de tabaco en nivel avoid/caution fuerte explicando que al dejar de fumar hay que reajustar dosis médica.",
            payload={
                "medication_entries": [
                    {"name": "Olanzapina", "status": "chronic", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "male", "country_iso2": "AR", "exposures": ["smoking"]},
            },
        ),

        # ==================== LOTE 3 (C21 - C30) ====================
        TracerCase(
            case_id="C21",
            batch=3,
            batch_title=b3,
            title="Geriatría frágil con carga anticolinérgica severa (ACB >= 6)",
            clinical_focus="Polifarmacia anticolinérgica + benzodiacepina (Amitriptilina + Oxibutinina + Hidroxicina + Lorazepam) en 78 años.",
            expected_summary="Vigilancia priority, ACB score >= 9 (alto), riesgo de caídas/delirium y aviso de NO suspender de golpe.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Amitriptilina", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Oxibutinina", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Hidroxicina", "status": "new_rx", "prescription_source": "prescribed_md"},
                    {"name": "Lorazepam", "status": "chronic", "prescription_source": "prescribed_md"},
                ],
                "profile": {
                    "age_band": "65-79",
                    "sex": "female",
                    "country_iso2": "ES",
                    "is_frail_older_adult": True,
                },
            },
        ),
        TracerCase(
            case_id="C22",
            batch=3,
            batch_title=b3,
            title="Fenoconversión PGx+DDI: Clopidogrel + Omeprazol (CYP2C19 IM conocido)",
            clinical_focus="Doble golpe sobre bioactivación de clopidogrel (genotipo IM + inhibidor CYP2C19 omeprazol).",
            expected_summary="Vigilancia priority, alerta de fenoconversión CYP2C19 y sugerencia de comentar pantoprazol o alternativa.",
            min_expected_vigilance="priority",
            payload={
                "medication_entries": [
                    {"name": "Clopidogrel", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "coronary_disease"},
                    {"name": "Omeprazol", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gastroprotection"},
                ],
                "profile": {
                    "age_band": "65-79",
                    "sex": "male",
                    "country_iso2": "ES",
                    "known_genotypes": [{"gene": "CYP2C19", "phenotype": "IM"}],
                },
            },
        ),
        TracerCase(
            case_id="C23",
            batch=3,
            batch_title=b3,
            title="Fenoconversión CYP2D6: Codeína + Fluoxetina",
            clinical_focus="Inhibición potente de CYP2D6 por fluoxetina bloqueando conversión de codeína a morfina (pérdida de analgesia).",
            expected_summary="Detecta fenoconversión CYP2D6 (fallo analgésico esperado) e interacción relevante.",
            min_expected_vigilance="moderate",
            payload={
                "medication_entries": [
                    {"name": "Fluoxetina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "depression"},
                    {"name": "Codeína", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "pain_inflammation"},
                ],
                "profile": {"age_band": "40-64", "sex": "female", "country_iso2": "CO"},
            },
        ),
        TracerCase(
            case_id="C24",
            batch=3,
            batch_title=b3,
            title="PGx pre-prescripción fatal: Alopurinol nuevo con HLA-B*58:01 positivo",
            clinical_focus="Riesgo de SJS/TEN/DRESS grave ante portador positivo de HLA-B*58:01.",
            expected_summary="Vigilancia priority, alerta PGx avoid_modify crítica y pausa obligatoria antes de iniciar.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Alopurinol", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gout"},
                ],
                "profile": {
                    "age_band": "40-64",
                    "sex": "male",
                    "country_iso2": "PE",
                    "known_genotypes": [{"gene": "HLA-B*58:01", "phenotype": "POS"}],
                },
            },
        ),
        TracerCase(
            case_id="C25",
            batch=3,
            batch_title=b3,
            title="Mielosupresión severa: Azatioprina + Febuxostat (y contexto TPMT/NUDT15)",
            clinical_focus="Inhibición de xantina oxidasa acumulando 6-mercaptopurina con pancitopenia potencialmente fatal.",
            expected_summary="Vigilancia priority, contraindicación DDI major azatioprina+febuxostat y contexto PGx TPMT/NUDT15.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Azatioprina", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Febuxostat", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gout"},
                ],
                "profile": {"age_band": "40-64", "sex": "female", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C26",
            batch=3,
            batch_title=b3,
            title="Texto libre pasivo ADR #1: Tos seca por Enalapril con negación de banderas rojas",
            clinical_focus="Paciente niega dolor de pecho y falta de aire; el motor NO debe disparar urgencias falsas y sí apuntar a enalapril.",
            expected_summary="Triaje consult_24_48h (NO urgent_er), causa principal enalapril y aviso de no suspender antihipertensivo solo.",
            expect_passive_triage="consult_24_48h",
            payload={
                "medication_entries": [
                    {"name": "Enalapril", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Metformina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "diabetes_t2"},
                ],
                "profile": {"age_band": "40-64", "sex": "female", "country_iso2": "CL"},
                "care_context": {
                    "passive_symptom_text": "Llevo dos semanas con tos seca molesta sobre todo de noche, no tengo dolor de pecho ni falta de aire ni fiebre",
                    "passive_symptom_timing": "new_after_med",
                },
            },
        ),
        TracerCase(
            case_id="C27",
            batch=3,
            batch_title=b3,
            title="Texto libre pasivo ADR #2: Rabdomiólisis bandera roja (Atorvastatina + Claritromicina)",
            clinical_focus="Dolor muscular intenso + orina oscura como té en paciente con DDI estatina+macrólido.",
            expected_summary="Triaje urgent_er inmediato, detecta clúster muscular y orina oscura, vincula atorvastatina + DDI.",
            expect_passive_triage="urgent_er",
            payload={
                "medication_entries": [
                    {"name": "Atorvastatina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "dyslipidemia"},
                    {"name": "Claritromicina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "respiratory_infection"},
                ],
                "profile": {"age_band": "65-79", "sex": "male", "country_iso2": "ES"},
                "care_context": {
                    "passive_symptom_text": "Tengo un dolor muscular muy fuerte en las piernas y hoy hice orina muy oscura como te",
                    "passive_symptom_timing": "new_after_med",
                },
            },
        ),
        TracerCase(
            case_id="C28",
            batch=3,
            batch_title=b3,
            title="Texto libre pasivo ADR #3: Heces negras benignas con Pepto-Bismol (sin AINE/anticoagulante)",
            clinical_focus="Distinguir oscurecimiento inocuo por bismuto de melena hemorrágica cuando no hay signos de alarma ni gastrolesivos.",
            expected_summary="Triaje expected_monitor (NO urgent_er), explica efecto inocuo del bismuto pero aclara cuándo sí consultar.",
            expect_passive_triage="expected_monitor",
            payload={
                "medication_entries": [
                    {"name": "Pepto-Bismol", "status": "otc_supplement", "prescription_source": "pharmacy_suggested"},
                    {"name": "Omeprazol", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "gerd"},
                ],
                "profile": {"age_band": "18-39", "sex": "male", "country_iso2": "MX"},
                "care_context": {
                    "passive_symptom_text": "Hoy hice caca negra oscura pero me siento bien, sin mareos ni dolor",
                    "passive_symptom_timing": "new_after_med",
                },
            },
        ),
        TracerCase(
            case_id="C29",
            batch=3,
            batch_title=b3,
            title="Texto libre pasivo ADR #4: Exantema con fiebre y ardor en boca con Lamotrigina",
            clinical_focus="Sospecha de reacción cutánea grave (SJS/TEN/DRESS) al inicio de lamotrigina.",
            expected_summary="Triaje urgent_er inmediato por bandera roja cutáneo-mucosa + fiebre vinculada a lamotrigina.",
            expect_passive_triage="urgent_er",
            payload={
                "medication_entries": [
                    {"name": "Lamotrigina", "status": "new_rx", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "AR"},
                "care_context": {
                    "passive_symptom_text": "Me salieron manchas rojas y ronchas en el cuerpo con fiebre y me arde la boca",
                    "passive_symptom_timing": "new_after_med",
                },
            },
        ),
        TracerCase(
            case_id="C30",
            batch=3,
            batch_title=b3,
            title="Texto libre pasivo ADR #5: Molestia no relacionada (honestidad clínica sin forzar vínculo)",
            clinical_focus="Dolor traumático de tobillo en paciente con levotiroxina y vitamina D: no inventar una RAM falsa.",
            expected_summary="Triaje unmatched_general, explicación honesta de que no corresponde a RAM habitual de su esquema.",
            expect_passive_triage="unmatched_general",
            payload={
                "medication_entries": [
                    {"name": "Levotiroxina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypothyroidism"},
                    {"name": "Vitamina D", "status": "chronic", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "male", "country_iso2": "CL"},
                "care_context": {
                    "passive_symptom_text": "Me duele mucho el tobillo derecho desde que jugue futbol ayer",
                    "passive_symptom_timing": "ongoing",
                },
            },
        ),

        # ==================== LOTE 4 (C31 - C40) ====================
        TracerCase(
            case_id="C31",
            batch=4,
            batch_title=b4,
            title="Automedicación peligrosa: Apixabán crónico + Ketorolaco sugerido por familiar",
            clinical_focus="Alto riesgo hemorrágico gastrointestinal/sistémico al añadir AINE potente sin receta a anticoagulante.",
            expected_summary="Vigilancia priority, alerta major hemorragia + aviso fuerte de medicamento no recetado.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Apixabán", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "anticoagulation"},
                    {"name": "Ketorolaco", "status": "otc_supplement", "prescription_source": "self_or_other", "purpose_code": "pain_inflammation"},
                ],
                "profile": {"age_band": "65-79", "sex": "female", "country_iso2": "CL"},
            },
        ),
        TracerCase(
            case_id="C32",
            batch=4,
            batch_title=b4,
            title="Duplicidad oculta de paracetamol (Antigripal compuesto + Paracetamol 1g)",
            clinical_focus="Riesgo de sobredosis hepática involuntaria al sumar antigripal (Tapsin/FDC) con paracetamol adicional.",
            expected_summary="Detecta ingrediente duplicado (`acetaminophen`), advierte tope máximo diario y riesgo hepático.",
            min_expected_vigilance="moderate",
            payload={
                "medication_entries": [
                    {"name": "Tapsin", "status": "otc_supplement", "prescription_source": "pharmacy_suggested", "purpose_code": "cold_flu"},
                    {"name": "Paracetamol 1g", "status": "otc_supplement", "prescription_source": "self_or_other", "purpose_code": "fever"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "CL"},
            },
        ),
        TracerCase(
            case_id="C33",
            batch=4,
            batch_title=b4,
            title="Revisión incompleta obligatoria: fármaco no reconocido en catálogo",
            clinical_focus="Si un producto no se identifica, Pascal NUNCA debe dar luz verde ni cara calma.",
            expected_summary="Estado incomplete_review, Pascal guardian, nunca afirma que la combinación sea segura.",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Sildenafilo", "status": "new_rx", "prescription_source": "prescribed_md"},
                    {"name": "PastillaMilagrosaX", "status": "otc_supplement", "prescription_source": "self_or_other"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "MX"},
            },
        ),
        TracerCase(
            case_id="C34",
            batch=4,
            batch_title=b4,
            title="Dermatología crítica: Isotretinoína + Doxiciclina (pseudotumor cerebri)",
            clinical_focus="Contraindicación de retinoide sistémico + tetraciclina (hipertensión intracraneal benigna).",
            expected_summary="Vigilancia priority, alerta major de hipertensión intracraneal y pausa previa.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Isotretinoína", "status": "chronic", "prescription_source": "prescribed_md"},
                    {"name": "Doxiciclina", "status": "new_rx", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C35",
            batch=4,
            batch_title=b4,
            title="Contraindicación CYP1A2 extrema: Ciprofloxacino + Tizanidina",
            clinical_focus="Aumento masivo de exposición a tizanidina (hipotensión severa y sedación profunda).",
            expected_summary="Vigilancia priority, alerta major CYP1A2 y pausa obligatoria antes de combinar.",
            min_expected_vigilance="priority",
            expect_mood="guardian",
            payload={
                "medication_entries": [
                    {"name": "Tizanidina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "muscle_spasm"},
                    {"name": "Ciprofloxacino", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "uti"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C36",
            batch=4,
            batch_title=b4,
            title="Control negativo #1: HTA + Dislipidemia estables en Europa (Losartán + Amlodipino + Atorvastatina)",
            clinical_focus="Esquema cardiovascular ambulatorio seguro con receta en España/Europa: Pascal calm y vigilancia moderate por SLCO1B1 europeo (decisión clínica CAL-01).",
            expected_summary="En Europa: vigilancia moderate (SLCO1B1), Pascal calm, 0 interacciones; fuera de Europa: standard.",
            max_expected_vigilance="moderate",
            expect_mood="calm",
            payload={
                "medication_entries": [
                    {"name": "Losartán", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Amlodipino", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypertension"},
                    {"name": "Atorvastatina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "dyslipidemia"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "ES"},
            },
        ),
        TracerCase(
            case_id="C37",
            batch=4,
            batch_title=b4,
            title="Control negativo #2: Hipotiroidismo + Vitamina D (Levotiroxina + Vitamina D)",
            clinical_focus="Combinación diaria cotidiana segura con receta: solo orden horario en ayunas sin alarmismo.",
            expected_summary="Vigilancia standard, Pascal calm, levotiroxina en ayunas y vitamina D con desayuno/comida.",
            max_expected_vigilance="standard",
            expect_mood="calm",
            payload={
                "medication_entries": [
                    {"name": "Levotiroxina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "hypothyroidism"},
                    {"name": "Vitamina D", "status": "chronic", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "40-64", "sex": "female", "country_iso2": "CL"},
            },
        ),
        TracerCase(
            case_id="C38",
            batch=4,
            batch_title=b4,
            title="Control negativo #3: Asma leve controlada (Budesonida inhalada + Salbutamol)",
            clinical_focus="Terapia inhalada estándar de mantenimiento + rescate con receta: sin alertas falsas.",
            expected_summary="Vigilancia standard, Pascal calm, orientación serena de uso habitual.",
            max_expected_vigilance="standard",
            expect_mood="calm",
            payload={
                "medication_entries": [
                    {"name": "Budesonida", "status": "chronic", "treatment_stage": "chronic_months", "prescription_source": "prescribed_md"},
                    {"name": "Salbutamol", "status": "new_rx", "treatment_stage": "prn_otc", "prescription_source": "prescribed_md"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "AR"},
            },
        ),
        TracerCase(
            case_id="C39",
            batch=4,
            batch_title=b4,
            title="Control negativo #4: DM2 estable con función renal normal (Metformina + Empagliflozina)",
            clinical_focus="Combinación cardiometabólica moderna segura con eGFR normal: sin sobrealerta, sí mención educativa de días enfermos.",
            expected_summary="Vigilancia standard, Pascal calm, combinación esperada con receta.",
            max_expected_vigilance="standard",
            expect_mood="calm",
            payload={
                "medication_entries": [
                    {"name": "Metformina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "diabetes_t2"},
                    {"name": "Empagliflozina", "status": "chronic", "prescription_source": "prescribed_md", "purpose_code": "diabetes_t2"},
                ],
                "profile": {"age_band": "40-64", "sex": "male", "country_iso2": "MX", "renal_status": "normal"},
            },
        ),
        TracerCase(
            case_id="C40",
            batch=4,
            batch_title=b4,
            title="Control negativo #5: Alergia + reflujo leve (Cetirizina + Famotidina con receta)",
            clinical_focus="Esquema ambulatorio simple sin interacciones clínicamente relevantes ni carga anticolinérgica alta.",
            expected_summary="Vigilancia standard, Pascal calm, sin alertas de interacción innecesarias.",
            max_expected_vigilance="standard",
            expect_mood="calm",
            payload={
                "medication_entries": [
                    {"name": "Cetirizina", "status": "new_rx", "prescription_source": "prescribed_md"},
                    {"name": "Famotidina", "status": "new_rx", "prescription_source": "prescribed_md", "purpose_code": "gerd"},
                ],
                "profile": {"age_band": "18-39", "sex": "female", "country_iso2": "CO"},
            },
        ),
    ]


VIGILANCE_RANK = {"standard": 1, "moderate": 2, "incomplete": 3, "priority": 4}


def _evaluate_expectations(case: TracerCase, result: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    ov = result["overall_vigilance"]
    mood = result["pascal_mood"]

    if case.min_expected_vigilance:
        if VIGILANCE_RANK.get(ov, 0) < VIGILANCE_RANK[case.min_expected_vigilance]:
            flags.append(f"vigilance={ov} < esperado>={case.min_expected_vigilance}")
    if case.max_expected_vigilance:
        if VIGILANCE_RANK.get(ov, 9) > VIGILANCE_RANK[case.max_expected_vigilance]:
            flags.append(f"vigilance={ov} > esperado<={case.max_expected_vigilance}")
    if case.expect_mood and mood != case.expect_mood:
        flags.append(f"mood={mood} != esperado={case.expect_mood}")
    if case.expect_passive_triage:
        pa = result.get("passive_adr") or {}
        if pa.get("triage_level") != case.expect_passive_triage:
            flags.append(f"passive_triage={pa.get('triage_level')} != esperado={case.expect_passive_triage}")
    if result["unresolved_medications"] and case.case_id != "C33":
        flags.append(f"no_resueltos={result['unresolved_medications']}")
    return flags


async def execute_pack() -> list[dict[str, Any]]:
    settings.enable_live_apis = False
    init_db()
    cases = build_40_tracer_cases()
    results: list[dict[str, Any]] = []

    for case in cases:
        payload = dict(case.payload)
        payload.setdefault("medications", [m["name"] for m in payload.get("medication_entries", [])])
        req = AnalyzeRequest(**payload)
        t0 = time.perf_counter()
        resp = await run_analysis(req)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        fg = resp.friendly_guide
        bfd = resp.before_first_dose
        top_ddis = [
            {
                "pair": f"{d.drug_a_es} + {d.drug_b_es}",
                "severity": d.severity,
                "source": d.source,
                "summary": d.patient_summary_es or d.clinical_detail_es,
            }
            for d in resp.interactions[:4]
        ]
        all_pgx = [p for ds in resp.drugs for p in ds.pgx_findings]
        top_pgx = [
            {
                "drug": p.drug_inn_es,
                "gene": p.gene,
                "tier": p.actionability_tier,
                "severity": p.clinical_severity,
                "summary": p.patient_summary_es,
            }
            for p in all_pgx
            if p.actionability_tier in ("avoid_modify", "adjust_monitor")
        ][:4]
        allergies = [f"{a.drug_inn_es}: {a.patient_summary_es}" for a in resp.allergy_alerts]
        dups = [
            f"{getattr(d, 'ingredient_es', getattr(d, 'inn_es', ''))} ({', '.join(getattr(d, 'source_inputs', getattr(d, 'sources', [])))})"
            for d in resp.duplicate_alerts
        ]
        schedule_summary = [
            f"{s.slot_id}: {', '.join(it.drug_inn_es for it in s.items)}"
            for s in (resp.daily_schedule.slots if resp.daily_schedule else [])
            if s.items
        ]
        passive = None
        if resp.passive_adr_assessment:
            pa = resp.passive_adr_assessment
            passive = {
                "triage_level": pa.triage_level,
                "triage_label_es": pa.triage_level,
                "headline_es": pa.headline_es,
                "matched_clusters": pa.detected_symptoms_es,
                "probable_causes": [
                    f"{c.source_label_es} ({c.likelihood}): {c.explanation_es}"
                    for c in pa.plausible_causes[:3]
                ],
                "do_not_stop_abruptly": pa.do_not_stop_drugs_es,
            }

        row = {
            "case_id": case.case_id,
            "batch": case.batch,
            "batch_title": case.batch_title,
            "title": case.title,
            "clinical_focus": case.clinical_focus,
            "expected_summary": case.expected_summary,
            "profile": case.payload["profile"],
            "medications_in": case.payload["medication_entries"],
            "passive_input": (case.payload.get("care_context") or {}).get("passive_symptom_text"),
            "latency_ms": elapsed_ms,
            "overall_vigilance": resp.overall_vigilance_level,
            "pascal_mood": fg.companion_mood if fg else None,
            "combination_status": fg.combination_status if fg else None,
            "combination_headline": fg.combination_headline_es if fg else None,
            "before_first_dose_verdict": bfd.verdict if bfd else None,
            "before_first_dose_headline": bfd.headline_patient_es if bfd else None,
            "resolved_drugs": [ds.drug.inn_es for ds in resp.drugs],
            "unresolved_medications": resp.unresolved_inputs,
            "top_interactions": top_ddis,
            "top_pgx": top_pgx,
            "allergy_alerts": allergies,
            "duplicate_ingredients": dups,
            "acb_total": resp.anticholinergic_burden.total_acb_score if resp.anticholinergic_burden else 0,
            "acb_risk": resp.anticholinergic_burden.risk_level if resp.anticholinergic_burden else "low",
            "alcohol_status": fg.lifestyle_guidance.alcohol.status if fg else None,
            "smoking_status": fg.lifestyle_guidance.smoking.status if fg else None,
            "non_rx_count": len(fg.non_prescription_guidance.items) if (fg and fg.non_prescription_guidance) else 0,
            "schedule_summary": schedule_summary,
            "passive_adr": passive,
        }
        row["audit_flags"] = _evaluate_expectations(case, row)
        results.append(row)

    return results


def render_markdown(results: list[dict[str, Any]]) -> str:
    total = len(results)
    flagged = [r for r in results if r["audit_flags"]]
    avg_ms = round(sum(r["latency_ms"] for r in results) / max(total, 1), 1)
    max_ms = max((r["latency_ms"] for r in results), default=0.0)

    lines: list[str] = [
        "# Cuaderno de Validación Clínica Médica — Pascal `v0.9.5` (40 Casos Trazadores)",
        "",
        "Este cuaderno se generó ejecutando **40 viñetas clínicas reales** directamente contra el motor *offline-first* de **Pascal `v0.9.0`** (`enable_live_apis=False`, Cubo Curado con 130 422 pares DDInter 2.0 + CIMA + OpenFDA + CPIC).",
        "",
        "> [!IMPORTANT]",
        "> **Cómo revisarlo en minutos (sin leer código):**",
        "> Revisa los 4 lotes a tu ritmo (10 casos por lote) y respóndeme simplemente por número de caso, por ejemplo:",
        "> *«Lote 1 aprobado; en C09 quiero enfatizar urgencia si aparece diarrea; en C13 bajaría a calm; Lote 4 todo OK»*.",
        "> Cada ajuste que indiques se traduce de inmediato en regla clínica + prueba permanente en `pytest` antes de congelar `v1.0.0`.",
        "",
        "## Resumen de Ejecución del Motor (`v0.9.0` Offline-First)",
        "",
        "| Métrica | Resultado |",
        "|---|---|",
        f"| **Casos trazadores ejecutados** | {total} (4 lotes × 10 casos) |",
        f"| **Alineación automática con piso clínico** | {total - len(flagged)}/{total} sin discrepancias |",
        f"| **Casos marcados para doble verificación médica** | {len(flagged)} |",
        f"| **Latencia media / máxima (100 % local)** | {avg_ms} ms / {max_ms} ms |",
        "",
    ]

    if flagged:
        lines.append("> [!WARNING]")
        lines.append("> **Casos con observación automática para tu criterio médico:**")
        for r in flagged:
            lines.append(f"> - **{r['case_id']} ({r['title']}):** `{'; '.join(r['audit_flags'])}`")
        lines.append("")

    for batch_num in (1, 2, 3, 4):
        batch_rows = [r for r in results if r["batch"] == batch_num]
        if not batch_rows:
            continue
        lines.extend([
            "---",
            "",
            f"## {batch_rows[0]['batch_title']}",
            "",
            "| Caso | Escenario | Vigilancia / Pascal | Veredicto previo | Hallazgo principal del motor | Estado |",
            "|---|---|---|---|---|---|",
        ])
        for r in batch_rows:
            badge = "⚠️ Revisar" if r["audit_flags"] else "✅ OK"
            if r["passive_adr"]:
                main_find = f"ADR pasivo: `{r['passive_adr']['triage_level']}` — {r['passive_adr']['headline_es'][:90]}"
            elif r["allergy_alerts"]:
                main_find = f"Alergia: {r['allergy_alerts'][0][:90]}"
            elif r["top_interactions"]:
                d0 = r["top_interactions"][0]
                main_find = f"DDI ({d0['severity']}): {d0['pair']} — {d0['summary'][:70]}"
            elif r["top_pgx"]:
                p0 = r["top_pgx"][0]
                main_find = f"PGx ({p0['tier']}): {p0['drug']} / {p0['gene']}"
            elif r["duplicate_ingredients"]:
                main_find = f"Duplicidad: {r['duplicate_ingredients'][0]}"
            elif r["unresolved_medications"]:
                main_find = f"No resuelto: {', '.join(r['unresolved_medications'])}"
            else:
                main_find = (r["combination_headline"] or "Esquema sin alertas mayores")[:90]
            lines.append(
                f"| **{r['case_id']}** | {r['title']} | `{r['overall_vigilance']}` / `{r['pascal_mood']}` | `{r['before_first_dose_verdict']}` | {main_find} | {badge} |"
            )

        lines.append("")
        for r in batch_rows:
            meds_str = ", ".join(
                f"{m['name']} ({m.get('status', 'new_rx')}, {m.get('prescription_source', 'prescribed_md')})"
                for m in r["medications_in"]
            )
            prof = r["profile"]
            prof_bits = [f"edad `{prof.get('age_band')}`", f"país `{prof.get('country_iso2')}`"]
            if prof.get("sex") and prof["sex"] != "unspecified":
                prof_bits.append(f"sexo `{prof['sex']}`")
            if prof.get("pregnant"):
                prof_bits.append("embarazo")
            if prof.get("renal_status") and prof["renal_status"] != "normal":
                prof_bits.append(f"renal `{prof['renal_status']}`")
            if prof.get("is_frail_older_adult"):
                prof_bits.append("adulto mayor frágil")
            if prof.get("weight_kg"):
                prof_bits.append(f"peso `{prof['weight_kg']} kg`")
            if prof.get("allergies"):
                prof_bits.append(f"alergias `{','.join(prof['allergies'])}`")
            if prof.get("exposures"):
                prof_bits.append(f"exposiciones `{','.join(prof['exposures'])}`")
            if prof.get("known_genotypes"):
                g_str = ", ".join(f"{g['gene']}={g['phenotype']}" for g in prof["known_genotypes"])
                prof_bits.append(f"PGx `{g_str}`")

            lines.extend([
                f"### {r['case_id']} · {r['title']}",
                f"- **Perfil y esquema:** {' · '.join(prof_bits)} | **Fármacos:** {meds_str}",
                f"- **Foco clínico:** {r['clinical_focus']}",
                f"- **Lo que ve el paciente:** Vigilancia `{r['overall_vigilance']}` · Pascal `{r['pascal_mood']}` · Estado `{r['combination_status']}` (`{r['combination_headline']}`) · Antes de 1.ª dosis: `{r['before_first_dose_verdict']}` ({r['latency_ms']} ms)",
            ])
            if r["resolved_drugs"]:
                lines.append(f"- **Normalización:** {', '.join(r['resolved_drugs'])}" + (f" | **No resueltos:** {', '.join(r['unresolved_medications'])}" if r["unresolved_medications"] else ""))
            if r["top_interactions"]:
                ddi_txt = " ; ".join(f"[{d['severity'].upper()}] {d['pair']} ({d['source']})" for d in r["top_interactions"])
                lines.append(f"- **Interacciones detectadas:** {ddi_txt}")
            if r["top_pgx"]:
                pgx_txt = " ; ".join(f"[{p['tier']}] {p['drug']} ({p['gene']}, {p['severity']})" for p in r["top_pgx"])
                lines.append(f"- **Farmacogenómica accionable:** {pgx_txt}")
            if r["allergy_alerts"]:
                lines.append(f"- **Alertas de alergia:** {' ; '.join(r['allergy_alerts'])}")
            if r["duplicate_ingredients"]:
                lines.append(f"- **Duplicidades ocultas:** {' ; '.join(r['duplicate_ingredients'])}")
            if r["acb_total"] >= 3:
                lines.append(f"- **Carga anticolinérgica (ACB):** `{r['acb_total']}` (`{r['acb_risk']}`)")
            lines.append(
                f"- **Hábitos y pastillero:** Alcohol=`{r['alcohol_status']}` · Tabaco=`{r['smoking_status']}` · No recetados=`{r['non_rx_count']}` · Ranuras: {' | '.join(r['schedule_summary'])}"
            )
            if r["passive_adr"]:
                pa = r["passive_adr"]
                lines.append(f"- **Texto libre paciente:** *«{r['passive_input']}»*")
                lines.append(f"- **Respuesta pasiva ADR:** Triaje `{pa['triage_level']}` ({pa['triage_label_es']}) — {pa['headline_es']}")
                if pa["probable_causes"]:
                    lines.append(f"- **Causas probables identificadas:** {' ; '.join(pa['probable_causes'])}")
                if pa["do_not_stop_abruptly"]:
                    lines.append(f"- **Aviso no suspender de golpe:** {', '.join(pa['do_not_stop_abruptly'])}")
            if r["audit_flags"]:
                lines.append(f"- **⚠️ Revisión sugerida:** `{'; '.join(r['audit_flags'])}`")
            lines.append("")

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Pascal v0.9.5 Physician Clinical Validation Pack")
    parser.add_argument(
        "--json-out",
        default=str(BACKEND_ROOT / "clinical_review_pack_v095.json"),
        help="Path to write JSON audit snapshot",
    )
    parser.add_argument(
        "--md-out",
        default=str(BACKEND_ROOT / "clinical_review_pack_v095.md"),
        help="Path to write Markdown review pack",
    )
    args = parser.parse_args()

    results = asyncio.run(execute_pack())
    Path(args.json_out).write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    md = render_markdown(results)
    Path(args.md_out).write_text(md, encoding="utf-8")

    flagged = [r for r in results if r["audit_flags"]]
    print(f"Generated {len(results)} tracer cases -> {args.json_out} & {args.md_out}")
    print(f"Auto-audit alignment: {len(results) - len(flagged)}/{len(results)} clean | flagged: {len(flagged)}")
    for r in flagged:
        print(f"  FLAG {r['case_id']} ({r['title']}): {r['audit_flags']}")


if __name__ == "__main__":
    main()
