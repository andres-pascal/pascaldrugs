"""Clinically verified high-impact drug-drug interactions (FDA SPL / AEMPS CIMA / EMA SmPC aligned) + optional research importer."""

from contextlib import closing
import csv
import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from app.config import settings
from app.db import _connect, cache_get, cache_set

logger = logging.getLogger("pascal.ddi")


@dataclass(frozen=True)
class CuratedDdi:
    drug_a: str
    drug_b: str
    severity: str  # major | moderate | minor
    mechanism_type: str  # PK | PD | PK+PD
    shared_pathways: tuple[str, ...]
    title_es: str
    patient_summary_es: str
    clinical_detail_es: str
    red_flag_symptoms_es: tuple[str, ...]
    management_es: str
    source: str
    alternative_discussion_es: str | None = None
    patient_title_es: str = ""
    spacing_solvable: bool = False
    resolution_owner: str = "prescriber"  # prescriber | pharmacist | shared
    is_often_intentional: bool = False
    monitoring_labs_es: tuple[str, ...] = ()
    structured_alternatives: tuple[dict, ...] = ()


CURATED_DDIS: list[CuratedDdi] = [
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="atorvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "SLCO1B1 (OATP1B1)", "P-gp"),
        title_es="Acumulación de atorvastatina por bloqueo de CYP3A4 y SLCO1B1 (OATP1B1)",
        patient_title_es="El antibiótico puede hacer que el remedio del colesterol se acumule de más",
        patient_summary_es=(
            "La claritromicina frena temporalmente la eliminación de la atorvastatina, haciendo que se "
            "acumule más de lo esperado durante el tratamiento antibiótico y elevando el riesgo de dolor o daño muscular."
        ),
        clinical_detail_es=(
            "Claritromicina inhibe potentemente CYP3A4 y OATP1B1/P-gp, incrementando el AUC de atorvastatina "
            "~3–4 veces. El riesgo se amplifica con dosis ≥40 mg, edad ≥65 años o variantes SLCO1B1."
        ),
        red_flag_symptoms_es=("dolor, sensibilidad o debilidad muscular inusual", "calambres intensos", "orina oscura o color té"),
        management_es="Consultar al médico si conviene limitar atorvastatina a ≤20 mg/día, pausarla brevemente durante los 10–14 días del antibiótico o usar un esquema sin claritromicina.",
        alternative_discussion_es="Opciones frecuentes para conversar con el médico: pausa temporal de la estatina durante los 14 días (si el riesgo CV lo permite) o terapia cuádruple con bismuto sin claritromicina.",
        source="FDA Drug Label / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        monitoring_labs_es=("CPK (creatina quinasa) si aparece dolor muscular",),
        structured_alternatives=(
            {
                "option_id": "clari_atorv_pause",
                "action_type": "pause_temporary",
                "target_drug_es": "Atorvastatina",
                "label_es": "Pausar Atorvastatina durante los 10–14 días del antibiótico y reanudar al finalizar",
                "rationale_es": "Estrategia de costo cero y muy segura en prevención CV estable (evitar pausa si SCA reciente).",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
            {
                "option_id": "clari_atorv_cap20",
                "action_type": "dose_adjust",
                "target_drug_es": "Atorvastatina",
                "label_es": "Limitar temporalmente Atorvastatina a ≤20 mg/día con vigilancia muscular",
                "rationale_es": "Recomendación FDA Label si se requiere mantener estatina activa.",
                "public_formulary_friendly": True,
                "monitoring_labs": ["CPK si mialgia"],
            },
            {
                "option_id": "clari_atorv_quad",
                "action_type": "switch_drug",
                "target_drug_es": "Claritromicina",
                "label_es": "Cambiar a esquema sin claritromicina (ej. terapia cuádruple con bismuto)",
                "rationale_es": "Elimina la inhibición CYP3A4/OATP1B1 y mejora erradicación en zonas de alta resistencia a claritromicina.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "SLCO1B1 (OATP1B1)"),
        title_es="Combinación contraindicada: alto riesgo de miopatía/rabdomiólisis",
        patient_title_es="No tomar simvastatina junto con claritromicina (riesgo muscular alto)",
        patient_summary_es=(
            "La claritromicina bloquea casi por completo la eliminación de la simvastatina, lo que puede "
            "elevar peligrosamente sus niveles y causar lesión muscular severa."
        ),
        clinical_detail_es=(
            "Contraindicación formal en ficha FDA: inhibición potente de CYP3A4/OATP1B1 por claritromicina "
            "multiplica drásticamente la exposición a simvastatina (riesgo grave de rabdomiólisis e IRA)."
        ),
        red_flag_symptoms_es=("dolor o debilidad muscular fuerte", "orina marrón u oscura", "malestar general intenso"),
        management_es="Contactar al médico/farmacéutico antes de tomar ambas juntas: suele indicarse suspender temporalmente la simvastatina durante el antibiótico o cambiar de esquema.",
        alternative_discussion_es="Conversar pausa temporal de simvastatina durante el antibiótico o cambio a antibiótico sin inhibición CYP3A4.",
        source="FDA Boxed/Contraindications Label / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        monitoring_labs_es=("CPK y función renal si hubo co-exposición o mialgia",),
        structured_alternatives=(
            {
                "option_id": "clari_simv_pause",
                "action_type": "pause_temporary",
                "target_drug_es": "Simvastatina",
                "label_es": "Suspender temporalmente Simvastatina mientras dure Claritromicina y retomar 48 h tras finalizar",
                "rationale_es": "Contraindicación formal FDA; la pausa breve de 10–14 días es segura en la mayoría de los pacientes.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="colchicine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "P-gp"),
        title_es="CONTRAINDICADO / RIESGO FATAL: intoxicación grave por colchicina con claritromicina (CYP3A4 + P-gp)",
        patient_title_es="Combinación de riesgo vital: claritromicina puede hacer que la colchicina se acumule peligrosamente",
        patient_summary_es=(
            "Claritromicina bloquea las dos vías principales que eliminan la colchicina. Tomarlas juntas "
            "puede causar toxicidad grave o mortal, especialmente en adultos mayores o con función renal reducida."
        ),
        clinical_detail_es=(
            "Inhibición dual potente de CYP3A4 y P-gp con reportes fatales de toxicidad por colchicina "
            "(pancitopenia, neuropatía, falla multiorgánica). Contraindicada en insuficiencia renal o hepática."
        ),
        red_flag_symptoms_es=("diarrea acuosa intensa o vómitos", "dolor abdominal fuerte", "debilidad muscular o fiebre"),
        management_es="Evitar esta combinación; consultar de inmediato al médico para cambiar el antibiótico por uno sin inhibición CYP3A4/P-gp (o suspender colchicina si hay deterioro renal).",
        alternative_discussion_es="Elegir un antibiótico sin inhibición CYP3A4/P-gp según la infección (ej. betalactámico como amoxicilina o doxiciclina; si es H. pylori, terapia cuádruple con bismuto).",
        source="FDA Drug Label / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        monitoring_labs_es=("Hemograma y función renal si hubo co-exposición",),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="amlodipine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Riesgo de baja excesiva de presión arterial (hipotensión)",
        patient_title_es="El antibiótico puede potenciar demasiado el remedio de la presión",
        patient_summary_es=(
            "La claritromicina frena la eliminación del amlodipino, lo que puede bajar demasiado la presión "
            "arterial y causar mareos, debilidad o caídas (en especial en mayores de 65 años)."
        ),
        clinical_detail_es=(
            "Inhibición potente de CYP3A4 eleva concentraciones plasmáticas de bloqueadores de canales de calcio; "
            "estudios poblacionales documentan mayor riesgo de hospitalización por hipotensión y lesión renal aguda."
        ),
        red_flag_symptoms_es=("mareo intenso o sensación de desmayo al levantarse", "debilidad inusual", "disminución de orina"),
        management_es="Vigilar presión arterial y síntomas de hipotensión; consultar con el médico si conviene monitoreo o alternativa antibiótica.",
        source="FDA Drug Label / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        monitoring_labs_es=("Control domiciliario de presión arterial (sentado y de pie)",),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="apixaban",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "P-gp"),
        title_es="Aumento del riesgo de sangrado con apixabán",
        patient_summary_es="Claritromicina frena la eliminación de apixabán, aumentando su efecto anticoagulante y el riesgo de sangrados.",
        clinical_detail_es="Inhibición dual de CYP3A4 y P-gp eleva el AUC de apixabán (~60%) y aumenta sangrados clínicamente relevantes.",
        red_flag_symptoms_es=("moretones grandes", "sangrado de encías o nariz prolongado", "heces negras o sangre en orina"),
        management_es="Consultar al médico para vigilar signos de sangrado o considerar antibiótico alternativo durante la terapia.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="rivaroxaban",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "P-gp"),
        title_es="Aumento del riesgo de sangrado con rivaroxabán",
        patient_summary_es="Claritromicina dificulta la salida de rivaroxabán del organismo, incrementando el riesgo de hemorragia.",
        clinical_detail_es="Inhibición dual potente de CYP3A4 y P-gp eleva concentraciones de rivaroxabán (especialmente con deterioro renal).",
        red_flag_symptoms_es=("sangrado inusual", "moretones frecuentes", "heces oscuras o sangre en orina"),
        management_es="Consultar al médico sobre vigilancia estrecha de sangrado o alternativa terapéutica.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP3A4", "Microbiota Vitamina K"),
        title_es="Elevación importante del INR y riesgo de sangrado",
        patient_title_es="El antibiótico puede hacer que la warfarina actúe demasiado fuerte",
        patient_summary_es="La claritromicina potencia el efecto de la warfarina; puede elevar el INR en pocos días y producir sangrados.",
        clinical_detail_es="Inhibición del metabolismo de R-warfarina (CYP3A4) más alteración de flora intestinal productora de vitamina K.",
        red_flag_symptoms_es=("sangrado de encías/nariz", "moretones sin causa", "orina rojiza o heces negras"),
        management_es="Coordinar control anticipado de INR (3–5 días tras iniciar claritromicina) y consultar ajuste preventivo con el médico.",
        source="FDA Drug Label / AEMPS SmPC",
        monitoring_labs_es=("INR en 3–5 días tras iniciar antibiótico",),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP3A4", "Microbiota Vitamina K"),
        title_es="Elevación importante del INR con Sintrom y riesgo de sangrado",
        patient_title_es="El antibiótico puede potenciar demasiado el Sintrom (riesgo de sangrado)",
        patient_summary_es="La claritromicina aumenta el efecto anticoagulante del acenocumarol (Sintrom), pudiendo elevar bruscamente el INR.",
        clinical_detail_es="Inhibición metabólica y alteración de flora intestinal productora de vitamina K; requiere control precoz de INR.",
        red_flag_symptoms_es=("sangrado inusual o prolongado", "moretones extensos", "orina rojiza o heces negras"),
        management_es="Avisar al equipo de anticoagulación para controlar INR a los 3–5 días y valorar ajuste temporal de Sintrom.",
        source="AEMPS CIMA SmPC / EMA EPAR",
        monitoring_labs_es=("INR en 3–5 días tras iniciar antibiótico",),
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="amiodarone",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("Repolarización cardíaca (intervalo QT)", "CYP3A4"),
        title_es="Riesgo mayor de arritmia grave (prolongación del intervalo QT)",
        patient_title_es="Combinación riesgosa para el ritmo eléctrico del corazón",
        patient_summary_es="Tanto claritromicina como amiodarona pueden alterar el ritmo eléctrico del corazón; juntas aumentan el riesgo de arritmias graves.",
        clinical_detail_es="Prolongación aditiva del intervalo QT (Torsades de Pointes) más inhibición mutua CYP3A4; evitar co-administración salvo monitoreo estrecho ECG/electrolitos.",
        red_flag_symptoms_es=("palpitaciones rápidas o irregulares", "mareo súbito o desmayo"),
        management_es="Consultar al médico para valorar un antibiótico que no prolongue el intervalo QT ni inhiba CYP3A4.",
        source="FDA Drug Labels / AEMPS SmPC (Riesgo QT)",
        monitoring_labs_es=("ECG (intervalo QTc) y electrolitos (K+, Mg2+)",),
    ),
    CuratedDdi(
        drug_a="metronidazole",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9",),
        title_es="Fuerte aumento del efecto anticoagulante (inhibición CYP2C9)",
        patient_title_es="Metronidazol potencia mucho la warfarina (puede subir el INR rápido)",
        patient_summary_es="El metronidazol frena directamente la enzima que elimina la warfarina, elevando el INR y el riesgo de sangrado.",
        clinical_detail_es="Metronidazol inhibe CYP2C9 (vía principal de S-warfarina), produciendo incrementos marcados y rápidos del INR.",
        red_flag_symptoms_es=("moretones inusuales", "sangrado persistente", "heces oscuras o sangre en orina"),
        management_es="Imprescindible avisar al equipo de anticoagulación para control precoz de INR y eventual reducción temporal de dosis.",
        source="FDA Drug Label / AEMPS SmPC",
        monitoring_labs_es=("INR en 3 días tras iniciar metronidazol",),
        structured_alternatives=(
            {
                "option_id": "metro_warf_inr",
                "action_type": "dose_adjust",
                "target_drug_es": "Warfarina",
                "label_es": "Reducir preventivamente dosis de Warfarina (25–35%) y controlar INR a los 3 días",
                "rationale_es": "Previene sobredosificación rápida por inhibición CYP2C9 durante esquemas con metronidazol/Pylera.",
                "public_formulary_friendly": True,
                "monitoring_labs": ["INR a los 3 días y al finalizar antibiótico"],
            },
        ),
    ),
    CuratedDdi(
        drug_a="metronidazole",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9",),
        title_es="Fuerte aumento del efecto de acenocumarol (inhibición CYP2C9)",
        patient_title_es="Metronidazol potencia mucho el Sintrom (riesgo de subida brusca del INR)",
        patient_summary_es="Metronidazol frena la eliminación del acenocumarol (Sintrom), pudiendo elevar bruscamente el INR y provocar sangrados.",
        clinical_detail_es="Inhibición de CYP2C9 reduce el aclaramiento de acenocumarol; requiere monitoreo cercano de INR.",
        red_flag_symptoms_es=("sangrado inusual", "moretones espontáneos", "orina con sangre o heces negras"),
        management_es="Coordinar control de INR temprano (a los 3 días) durante la terapia antibiótica.",
        source="AEMPS CIMA SmPC / EMA EPAR",
        monitoring_labs_es=("INR en 3 días tras iniciar metronidazol",),
        structured_alternatives=(
            {
                "option_id": "metro_aceno_inr",
                "action_type": "dose_adjust",
                "target_drug_es": "Acenocumarol",
                "label_es": "Ajustar dosis semanal de Sintrom y controlar INR a los 3 días de iniciar Pylera/metronidazol",
                "rationale_es": "Evita picos peligrosos de INR por inhibición de CYP2C9.",
                "public_formulary_friendly": True,
                "monitoring_labs": ["INR a los 3 días"],
            },
        ),
    ),
    CuratedDdi(
        drug_a="sulfamethoxazole",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2C9",),
        title_es="Alto riesgo de sangrado por aumento brusco del INR (cotrimoxazol + warfarina)",
        patient_summary_es="Sulfametoxazol (presente en cotrimoxazol/Bactrim) frena la eliminación de warfarina y suele disparar el INR en pocos días.",
        clinical_detail_es="Inhibición potente de CYP2C9 + desplazamiento proteico; asociación bien documentada con hospitalizaciones por sangrado.",
        red_flag_symptoms_es=("sangrado inusual", "heces negras", "moretones grandes espontáneos"),
        management_es="Consultar alternativa antibiótica o coordinar reducción preventiva y control temprano de INR.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="sulfamethoxazole",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2C9",),
        title_es="Alto riesgo de sangrado con Sintrom (cotrimoxazol + acenocumarol)",
        patient_summary_es="Sulfametoxazol bloquea la enzima que elimina el acenocumarol, provocando subidas rápidas del INR y riesgo de sangrado.",
        clinical_detail_es="Inhibición de CYP2C9 por sulfametoxazol eleva exposición a acenocumarol; evitar si existe alternativa antibiótica.",
        red_flag_symptoms_es=("sangrado inusual", "moretones extensos", "orina rojiza o heces negras"),
        management_es="Avisar al médico/equipo de anticoagulación para valorar otro antibiótico o control muy cercano de INR.",
        source="AEMPS CIMA SmPC / EMA EPAR",
    ),
    CuratedDdi(
        drug_a="omeprazole",
        drug_b="clopidogrel",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C19",),
        title_es="Menor activación de clopidogrel por fenoconversión CYP2C19",
        patient_title_es="El omeprazol puede reducir el efecto protector del clopidogrel",
        patient_summary_es=(
            "El omeprazol bloquea la vía que necesita el clopidogrel para activarse, lo que "
            "puede disminuir la protección cardiovascular del clopidogrel. Separar los horarios NO evita este bloqueo."
        ),
        clinical_detail_es=(
            "FDA Warning & CPIC: omeprazol inhibe CYP2C19 y reduce ~40–45% la formación del metabolito activo "
            "de clopidogrel (fenoconversión funcional). Evitar co-administración incluso separando horarios."
        ),
        red_flag_symptoms_es=("dolor u opresión en el pecho", "falta de aire súbita"),
        management_es="No suspender clopidogrel por cuenta propia. Preguntar al médico si conviene cambiar omeprazol por pantoprazol, rabeprazol o famotidina manteniendo la protección gástrica.",
        alternative_discussion_es="Alternativa habitual a conversar con tu médico: cambiar omeprazol por pantoprazol, rabeprazol o famotidina (en atención primaria/CESFAM sin pantoprazol).",
        source="FDA Boxed/Drug Interactions Label / CPIC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        structured_alternatives=(
            {
                "option_id": "omep_clopi_panto",
                "action_type": "switch_drug",
                "target_drug_es": "Omeprazol",
                "label_es": "Cambiar Omeprazol por Pantoprazol 40 mg/día",
                "rationale_es": "Mínima inhibición de CYP2C19; IBP preferido por FDA y guías cardiológicas junto a clopidogrel.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
            {
                "option_id": "omep_clopi_famo",
                "action_type": "switch_drug",
                "target_drug_es": "Omeprazol",
                "label_es": "Alternativa de atención primaria (sin pantoprazol): valorar Famotidina",
                "rationale_es": "Bloqueador H2 sin inhibición CYP2C19, ampliamente disponible en formularios públicos de LATAM.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="esomeprazole",
        drug_b="clopidogrel",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C19",),
        title_es="Reducción de la activación de clopidogrel (inhibición CYP2C19)",
        patient_title_es="El esomeprazol puede reducir el efecto protector del clopidogrel",
        patient_summary_es="El esomeprazol interfiere con la activación del clopidogrel y puede disminuir su efecto protector. Separar las tomas no soluciona esta interacción.",
        clinical_detail_es="Al igual que omeprazol, esomeprazol inhibe CYP2C19; la FDA advierte evitar su uso concomitante con clopidogrel.",
        red_flag_symptoms_es=("dolor u opresión en el pecho", "falta de aire súbita"),
        management_es="No suspender clopidogrel por cuenta propia. Consultar cambio de protector gástrico a pantoprazol, rabeprazol o famotidina.",
        alternative_discussion_es="Alternativa habitual: pantoprazol, rabeprazol o famotidina.",
        source="FDA Drug Label / CPIC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        structured_alternatives=(
            {
                "option_id": "eso_clopi_panto",
                "action_type": "switch_drug",
                "target_drug_es": "Esomeprazol",
                "label_es": "Cambiar Esomeprazol por Pantoprazol (o Famotidina si no hay pantoprazol)",
                "rationale_es": "Evita la inhibición CYP2C19 sobre la bioactivación de clopidogrel.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="fluoxetine",
        drug_b="tramadol",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2D6", "Vía serotoninérgica (SNC)"),
        title_es="Doble riesgo: menos alivio del dolor + síndrome serotoninérgico",
        patient_title_es="Fluoxetina puede bloquear el alivio de tramadol y causar nerviosismo o temblor",
        patient_summary_es=(
            "Fluoxetina bloquea la vía que activa el tramadol (bajando su efecto analgésico) y, al mismo tiempo, "
            "ambos elevan serotonina, aumentando el riesgo de agitación, sudoración excesiva, temblor o convulsiones."
        ),
        clinical_detail_es=(
            "Interacción mixta crítica: (1) PK — fluoxetina es inhibidor fuerte CYP2D6 (fenoconversión → PM funcional, menor formación de O-desmetiltramadol); "
            "(2) PD — potenciación serotoninérgica y reducción del umbral convulsivo."
        ),
        red_flag_symptoms_es=("agitación, confusión o inquietud inusual", "temblores, rigidez muscular o sudoración excesiva", "latidos muy rápidos"),
        management_es="No suspender fluoxetina abruptamente. Consultar al médico para evaluar un analgésico alternativo que no dependa de CYP2D6 ni sume riesgo serotoninérgico.",
        alternative_discussion_es="Conversar con el médico alternativas analgésicas sin vía serotoninérgica ni dependencia de CYP2D6 (ej. paracetamol o manejo analgésico no serotoninérgico).",
        source="FDA Drug Label / CPIC / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
        structured_alternatives=(
            {
                "option_id": "fluox_tram_switch",
                "action_type": "switch_drug",
                "target_drug_es": "Tramadol",
                "label_es": "Sustituir Tramadol por analgésico sin activación CYP2D6 ni efecto serotoninérgico",
                "rationale_es": "Mantiene estabilidad antidepresiva sin riesgo de síndrome serotoninérgico ni fracaso analgésico.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="paroxetine",
        drug_b="tramadol",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2D6", "Vía serotoninérgica (SNC)"),
        title_es="Doble riesgo: menor activación de tramadol + riesgo serotoninérgico",
        patient_title_es="Paroxetina puede reducir el efecto de tramadol y causar temblor o sudoración",
        patient_summary_es="Paroxetina bloquea la activación del tramadol (reduciendo el alivio del dolor) y suma riesgo de exceso de serotonina.",
        clinical_detail_es="Inhibición fuerte de CYP2D6 por paroxetina (fenoconversión) más interacción farmacodinámica serotoninérgica y descenso del umbral convulsivo.",
        red_flag_symptoms_es=("temblor, sudoración profusa o confusión", "palpitaciones"),
        management_es="No suspender paroxetina de golpe. Conversar con el médico alternativas analgésicas más seguras.",
        source="FDA Drug Label / CPIC / AEMPS SmPC",
        spacing_solvable=False,
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="ondansetron",
        drug_b="tramadol",
        severity="moderate",
        mechanism_type="PD",
        shared_pathways=("Receptores 5-HT3 espinales",),
        title_es="Posible reducción del efecto analgésico de tramadol",
        patient_title_es="Ondansetrón puede hacer que tramadol calme menos el dolor",
        patient_summary_es="Ondansetrón puede disminuir parcialmente cuánto alivia el dolor el tramadol al bloquear receptores de serotonina en la médula.",
        clinical_detail_es="Antagonismo 5-HT3 espinal por ondansetrón atenúa el componente analgésico serotoninérgico de tramadol (requiriendo mayor rescate analgésico en ensayos clínicos).",
        red_flag_symptoms_es=("alivio insuficiente del dolor",),
        management_es="No aumentar la dosis de tramadol por cuenta propia; consultar con el médico si se requiere otro antiemético o analgésico.",
        source="FDA Drug Label / Farmacología Clínica",
        spacing_solvable=False,
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="fluoxetine",
        drug_b="codeine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2D6",),
        title_es="Pérdida de eficacia analgésica de codeína (fenoconversión CYP2D6)",
        patient_title_es="Fluoxetina puede impedir que la codeína alivie el dolor",
        patient_summary_es="Fluoxetina bloquea la vía que transforma la codeína en morfina, por lo que la codeína suele perder gran parte de su efecto.",
        clinical_detail_es="Inhibición fuerte y prolongada de CYP2D6 por fluoxetina/norfluoxetina impide la O-desmetilación de codeína a morfina.",
        red_flag_symptoms_es=("falta de control del dolor",),
        management_es="No aumentar dosis de codeína por cuenta propia; consultar al médico por un analgésico que no requiera activación CYP2D6.",
        source="CPIC Opioids Guideline / FDA Label",
        spacing_solvable=False,
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="fluoxetine",
        drug_b="tamoxifen",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2D6",),
        title_es="Pérdida potencial de eficacia de tamoxifeno (bloqueo CYP2D6)",
        patient_title_es="Fluoxetina puede restar eficacia protectora al tamoxifeno",
        patient_summary_es="Fluoxetina bloquea la enzima necesaria para activar el tamoxifeno, pudiendo reducir su eficacia protectora a largo plazo.",
        clinical_detail_es="Inhibidores fuertes de CYP2D6 (fluoxetina, paroxetina, bupropión) disminuyen drásticamente los niveles de endoxifeno.",
        red_flag_symptoms_es=(),
        management_es="No suspender ninguno por cuenta propia. Revisar con oncología/psiquiatría una alternativa antidepresiva con mínima inhibición CYP2D6 (ej. venlafaxina o escitalopram).",
        alternative_discussion_es="Antidepresivos con menor interferencia CYP2D6 suelen ser venlafaxina o escitalopram (decisión médica).",
        source="CPIC Tamoxifen Guideline / FDA Label",
        spacing_solvable=False,
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="paroxetine",
        drug_b="tamoxifen",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2D6",),
        title_es="Pérdida potencial de eficacia de tamoxifeno (bloqueo CYP2D6)",
        patient_title_es="Paroxetina puede restar eficacia protectora al tamoxifeno",
        patient_summary_es="Paroxetina inhibe fuertemente la enzima que activa el tamoxifeno y se recomienda planificar un cambio gradual con el médico.",
        clinical_detail_es="Inhibición fuerte de CYP2D6 reduce marcadamente endoxifeno (asociado a peor desenlace en estudios clínicos).",
        red_flag_symptoms_es=(),
        management_es="No suspender bruscamente paroxetina; coordinar transición gradual con el médico hacia otro antidepresivo.",
        source="CPIC Tamoxifen Guideline / FDA Label",
        spacing_solvable=False,
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="allopurinol",
        drug_b="azathioprine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Xantina oxidasa (XO)",),
        title_es="Riesgo crítico de toxicidad sanguínea grave (pancitopenia)",
        patient_title_es="Combinación de alto cuidado: puede bajar peligrosamente las defensas",
        patient_summary_es=(
            "El alopurinol bloquea la vía principal que desactiva la azatioprina, haciendo que se acumule en "
            "niveles muy altos y pueda bajar peligrosamente los glóbulos blancos y plaquetas."
        ),
        clinical_detail_es=(
            "Inhibición de xantina oxidasa por alopurinol multiplica los metabolitos activos (6-TGN) de azatioprina: "
            "riesgo potencialmente mortal de mielosupresión severa. Si es imprescindible co-administrar, reducir azatioprina a 25–33% y controlar hemograma semanal."
        ),
        red_flag_symptoms_es=("fiebre, dolor de garganta o infecciones inusuales", "moretones espontáneos o sangrado de encías", "fatiga extrema"),
        management_es="Contactar urgentemente al médico especialista para confirmar si ya se redujo drásticamente la dosis de azatioprina o cambiar hipouricemiante.",
        source="FDA Boxed/Drug Interactions Label / AEMPS SmPC",
        monitoring_labs_es=("Hemograma completo semanal durante el primer mes",),
    ),
    CuratedDdi(
        drug_a="allopurinol",
        drug_b="mercaptopurine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Xantina oxidasa (XO)",),
        title_es="Riesgo crítico de mielosupresión severa por inhibición de xantina oxidasa",
        patient_summary_es="Alopurinol frena la eliminación de mercaptopurina y puede causar una caída severa de las defensas sanguíneas.",
        clinical_detail_es="Requiere reducción obligatoria de mercaptopurina al 25–33% de la dosis habitual y monitoreo hematológico estrecho.",
        red_flag_symptoms_es=("fiebre o infecciones", "moretones espontáneos", "fatiga extrema"),
        management_es="Verificar de inmediato con oncología/especialista el ajuste de dosis.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="amiodarone",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9", "CYP3A4"),
        title_es="Aumento marcado y prolongado del efecto anticoagulante",
        patient_summary_es="Amiodarona frena la eliminación de warfarina de forma muy intensa y duradera, elevando el riesgo de hemorragia.",
        clinical_detail_es="Inhibición de CYP2C9 y CYP3A4 por amiodarona (vida media de semanas) suele requerir reducción de 30–50% de dosis de warfarina.",
        red_flag_symptoms_es=("moretones extensos", "sangrado de encías/nariz", "orina roja o heces negras"),
        management_es="Ajuste proactivo de dosis y controles seriados de INR durante varias semanas.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="amiodarone",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9", "CYP3A4"),
        title_es="Aumento marcado y prolongado del efecto de Sintrom (acenocumarol)",
        patient_summary_es="Amiodarona potencia fuertemente el acenocumarol durante semanas, elevando el INR y el riesgo de sangrado.",
        clinical_detail_es="Inhibición prolongada de CYP2C9 requiere reducir dosis de acenocumarol (25–50%) y monitorear INR seriamente.",
        red_flag_symptoms_es=("sangrado inusual", "moretones grandes", "orina rojiza o heces negras"),
        management_es="Coordinar ajuste preventivo y controles frecuentes de INR con cardiología/anticoagulación.",
        source="AEMPS CIMA SmPC / EMA EPAR",
    ),
    CuratedDdi(
        drug_a="amiodarone",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Mayor riesgo de lesión muscular (límite FDA simvastatina ≤20 mg)",
        patient_title_es="Revisar dosis de simvastatina junto a amiodarona (máximo 20 mg al día)",
        patient_summary_es="Amiodarona eleva los niveles de simvastatina, aumentando la probabilidad de dolor o daño muscular si la dosis supera 20 mg.",
        clinical_detail_es="FDA Drug Safety Communication: no exceder 20 mg/día de simvastatina con amiodarona (o cambiar a pravastatina/rosuvastatina).",
        red_flag_symptoms_es=("dolor o debilidad muscular inusual", "orina oscura"),
        management_es="Confirmar con tu médico que la simvastatina no exceda 20 mg/día o evaluar cambio de estatina.",
        source="FDA Drug Label / AEMPS SmPC",
        monitoring_labs_es=("CPK si aparece dolor muscular",),
        structured_alternatives=(
            {
                "option_id": "amio_simv_cap20",
                "action_type": "dose_adjust",
                "target_drug_es": "Simvastatina",
                "label_es": "Limitar Simvastatina a ≤20 mg/día o cambiar a Pravastatina/Rosuvastatina",
                "rationale_es": "Límite máximo FDA para prevenir rabdomiólisis con amiodarona.",
                "public_formulary_friendly": True,
                "monitoring_labs": ["CPK si mialgia"],
            },
        ),
    ),
    CuratedDdi(
        drug_a="amlodipine",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Límite de dosis de simvastatina (máx. 20 mg/día con amlodipino)",
        patient_title_es="Confirmar que la simvastatina no supere 20 mg al día junto a amlodipino",
        patient_summary_es="Amlodipino aumenta los niveles de simvastatina; si la dosis de simvastatina es mayor a 20 mg, sube el riesgo de dolor muscular.",
        clinical_detail_es="FDA Label: limitar simvastatina a ≤20 mg/día cuando se co-administra con amlodipino.",
        red_flag_symptoms_es=("dolor, sensibilidad o debilidad muscular", "orina oscura"),
        management_es="Revisar la dosis de simvastatina con tu médico o farmacéutico (máximo 20 mg/día o cambiar a atorvastatina/rosuvastatina).",
        source="FDA Drug Label / AEMPS SmPC",
        monitoring_labs_es=("CPK si aparece dolor muscular",),
        structured_alternatives=(
            {
                "option_id": "amlo_simv_cap20",
                "action_type": "dose_adjust",
                "target_drug_es": "Simvastatina",
                "label_es": "Mantener Simvastatina en ≤20 mg/día o cambiar a Atorvastatina/Rosuvastatina",
                "rationale_es": "Límite FDA establecido para co-administración con amlodipino.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="amiodarone",
        drug_b="digoxin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("P-gp",),
        title_es="Aumento de niveles de digoxina (riesgo de toxicidad cardíaca)",
        patient_title_es="Amiodarona hace que la digoxina se acumule de más",
        patient_summary_es="Amiodarona hace que la digoxina se acumule en el cuerpo, pudiendo provocar náuseas, visión alterada o latidos lentos/irregulares.",
        clinical_detail_es="Inhibición de P-gp por amiodarona aumenta niveles séricos de digoxina en 70–100%.",
        red_flag_symptoms_es=("náuseas o pérdida de apetito", "visión borrosa o amarillenta", "pulso muy lento o mareos"),
        management_es="Suele requerir reducir la dosis de digoxina al 50% y medir digoxinemia.",
        source="FDA Drug Label / AEMPS SmPC",
        monitoring_labs_es=("Digoxinemia sérica y electrolitos (K+)",),
    ),
    CuratedDdi(
        drug_a="furosemide",
        drug_b="digoxin",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Electrolitos (Potasio / Magnesio)",),
        title_es="Potasio bajo inducido por furosemida eleva toxicidad de digoxina",
        patient_summary_es="Furosemida hace perder potasio por la orina; cuando el potasio baja, la digoxina se vuelve mucho más tóxica para el corazón.",
        clinical_detail_es="Hipokalemia e hipomagnesemia inducidas por diuréticos de asa predisponen a arritmias graves por digoxina incluso con niveles séricos normales.",
        red_flag_symptoms_es=("náuseas o vómitos", "pulso lento o irregular", "calambres musculares o visión alterada"),
        management_es="Mantener controles periódicos de potasio y magnesio y consultar ante vómitos o diarrea.",
        source="FDA Drug Label / Farmacología Clínica",
    ),
    CuratedDdi(
        drug_a="hydrochlorothiazide",
        drug_b="digoxin",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Electrolitos (Potasio / Magnesio)",),
        title_es="Pérdida de potasio por hidroclorotiazida aumenta toxicidad de digoxina",
        patient_summary_es="Hidroclorotiazida puede bajar el potasio en sangre, aumentando el riesgo de arritmias por digoxina.",
        clinical_detail_es="Diuréticos tiazídicos inducen hipokalemia/hipomagnesemia que sensibilizan el miocardio a toxicidad digitálica.",
        red_flag_symptoms_es=("pulso irregular o lento", "náuseas", "calambres intensos"),
        management_es="Vigilar electrolitos séricos periódicamente.",
        source="FDA Drug Label / Farmacología Clínica",
    ),
    CuratedDdi(
        drug_a="ibuprofen",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2C9", "Hemostasia/Mucosa GI"),
        title_es="Riesgo elevado de sangrado gastrointestinal",
        patient_title_es="Evitar ibuprofeno junto a warfarina (riesgo alto de sangrado digestivo)",
        patient_summary_es="Combinar ibuprofeno con warfarina irrita la mucosa del estómago y potencia el riesgo de sangrado digestivo.",
        clinical_detail_es="Efecto antiagregante/lesivo gástrico del AINE sumado a anticoagulación y posible competencia por CYP2C9.",
        red_flag_symptoms_es=("heces negras o con sangre", "dolor intenso de estómago", "moretones inusuales"),
        management_es="Evitar AINEs con anticoagulantes siempre que sea posible; consultar alternativas analgésicas con el médico.",
        source="FDA Drug Label / AEMPS SmPC",
        resolution_owner="shared",
        monitoring_labs_es=("INR si hubo uso repetido de AINE",),
        structured_alternatives=(
            {
                "option_id": "ibu_warf_parac",
                "action_type": "switch_drug",
                "target_drug_es": "Ibuprofeno",
                "label_es": "Evitar Ibuprofeno y preferir Paracetamol a dosis moderadas (≤2 g/día)",
                "rationale_es": "Evita gastrolesividad y sinergia antiplaquetaria sobre warfarina.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="ibuprofen",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK+PD",
        shared_pathways=("CYP2C9", "Hemostasia/Mucosa GI"),
        title_es="Riesgo elevado de sangrado digestivo (Sintrom + ibuprofeno)",
        patient_title_es="Evitar ibuprofeno junto a Sintrom (riesgo alto de sangrado digestivo)",
        patient_summary_es="Combinar ibuprofeno con acenocumarol (Sintrom) irrita el estómago y eleva fuertemente el riesgo de hemorragia digestiva.",
        clinical_detail_es="Lesión mucosa gástrica + inhibición plaquetaria + competencia por CYP2C9.",
        red_flag_symptoms_es=("heces negras o con sangre", "dolor gástrico intenso", "moretones espontáneos"),
        management_es="Evitar AINEs mientras tomas Sintrom; consultar opciones más seguras (ej. paracetamol en dosis moderadas).",
        source="AEMPS CIMA SmPC / EMA EPAR",
        resolution_owner="shared",
        monitoring_labs_es=("INR si hubo uso repetido de AINE",),
        structured_alternatives=(
            {
                "option_id": "ibu_aceno_parac",
                "action_type": "switch_drug",
                "target_drug_es": "Ibuprofeno",
                "label_es": "Evitar Ibuprofeno y preferir Paracetamol a dosis moderadas (≤2 g/día)",
                "rationale_es": "Reduce riesgo de hemorragia digestiva con Sintrom.",
                "public_formulary_friendly": True,
                "monitoring_labs": [],
            },
        ),
    ),
    CuratedDdi(
        drug_a="fluconazole",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9",),
        title_es="Aumento importante del INR por bloqueo de CYP2C9",
        patient_summary_es="Fluconazol frena fuertemente la eliminación de warfarina, elevando el riesgo de sangrados incluso tras pocas dosis.",
        clinical_detail_es="Inhibición moderada-fuerte de CYP2C9 por fluconazol incrementa sustancialmente la exposición a S-warfarina.",
        red_flag_symptoms_es=("sangrado inusual", "moretones espontáneos", "heces oscuras"),
        management_es="Control de INR a los 3–5 días y ajuste preventivo con el equipo médico.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="fluconazole",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9",),
        title_es="Aumento importante del INR con Sintrom (bloqueo CYP2C9)",
        patient_summary_es="Fluconazol frena la enzima que elimina el acenocumarol y puede disparar el INR en pocos días.",
        clinical_detail_es="Inhibición de CYP2C9 eleva fuertemente exposición a acenocumarol.",
        red_flag_symptoms_es=("sangrado inusual", "moretones espontáneos", "heces negras"),
        management_es="Control precoz de INR y ajuste preventivo con el equipo médico.",
        source="AEMPS CIMA SmPC / EMA EPAR",
    ),
    CuratedDdi(
        drug_a="carbamazepine",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9", "CYP3A4"),
        title_es="Pérdida de efecto anticoagulante (caída del INR por inducción)",
        patient_summary_es="Carbamazepina acelera la eliminación de warfarina, lo que puede bajar el INR y reducir la protección contra coágulos.",
        clinical_detail_es="Inducción enzimática de CYP2C9 y CYP3A4 por carbamazepina disminuye niveles de warfarina; al suspender carbamazepina el INR puede subir peligrosamente.",
        red_flag_symptoms_es=("signos de coágulo (hinchazón en una pierna, falta de aire) o cambios bruscos de INR",),
        management_es="Monitoreo frecuente de INR al iniciar, ajustar o suspender carbamazepina.",
        source="FDA Drug Label / AEMPS SmPC",
    ),
    CuratedDdi(
        drug_a="carbamazepine",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9", "CYP3A4"),
        title_es="Pérdida de efecto de Sintrom (inducción enzimática)",
        patient_summary_es="Carbamazepina acelera la eliminación del acenocumarol, pudiendo bajar el INR.",
        clinical_detail_es="Inducción de CYP2C9/CYP3A4 reduce exposición a acenocumarol.",
        red_flag_symptoms_es=("desajuste del INR",),
        management_es="Controles estrechos de INR al iniciar o modificar carbamazepina.",
        source="AEMPS CIMA SmPC / EMA EPAR",
    ),
    CuratedDdi(
        drug_a="bismuth subsalicylate",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Salicilato / Hemostasia",),
        title_es="Aumento del riesgo de sangrado por contenido de salicilato",
        patient_summary_es="El subsalicilato de bismuto contiene salicilato (similar a la aspirina), que puede potenciar el efecto de la warfarina y favorecer sangrados.",
        clinical_detail_es="El salicilato desplaza warfarina de proteínas plasmáticas y suma efecto antiplaquetario/gastrolesivo.",
        red_flag_symptoms_es=("heces negras con olor fétido (diferenciar del oscurecimiento inofensivo por bismuto)", "sangrado de encías o nariz", "moretones"),
        management_es="Consultar al médico para controlar INR o preferir subcitrato de bismuto (sin salicilato).",
        source="FDA Drug Label / Farmacología Clínica",
    ),
    CuratedDdi(
        drug_a="bismuth subsalicylate",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Salicilato / Hemostasia",),
        title_es="Mayor riesgo de sangrado con Sintrom por contenido de salicilato",
        patient_summary_es="El subsalicilato de bismuto aporta salicilato y puede elevar el riesgo de sangrado junto al Sintrom.",
        clinical_detail_es="Efecto aditivo antihemostático por fracción salicilato.",
        red_flag_symptoms_es=("moretones inusuales", "sangrado prolongado", "control de INR elevado"),
        management_es="Consultar con el médico para seguimiento de INR o usar subcitrato de bismuto.",
        source="AEMPS / Farmacología Clínica",
    ),
    CuratedDdi(
        drug_a="bismuth subsalicylate",
        drug_b="tetracycline",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Absorción GI (quelación)",),
        title_es="El bismuto puede reducir la absorción de tetraciclina si se toman juntos",
        patient_title_es="Separar horarios entre bismuto y tetraciclina para que se absorba bien",
        patient_summary_es="El bismuto puede unirse a la tetraciclina en el estómago y reducir cuánto antibiótico pasa a la sangre.",
        clinical_detail_es="Quelación en tracto GI con sales de bismuto; cuando ambos integran una terapia cuádruple de H. pylori, seguir estrictamente el horario indicado.",
        red_flag_symptoms_es=(),
        management_es="Separar la toma 2 horas cuando son comprimidos separados (y evitar lácteos/calcio/antiácidos cerca de la toma).",
        source="FDA Drug Label / Guías Maastricht VI",
        spacing_solvable=True,
        resolution_owner="pharmacist",
    ),
    CuratedDdi(
        drug_a="bismuth subcitrate",
        drug_b="tetracycline",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Absorción GI (quelación)",),
        title_es="Interacción de absorción bismuto–tetraciclina (requiere horario ordenado)",
        patient_title_es="Separar horarios entre bismuto y tetraciclina si son cajas aparte",
        patient_summary_es="Cuando se toman en pastillas separadas, el bismuto y los lácteos/minerales pueden interferir con la absorción de tetraciclina si se dan al mismo tiempo.",
        clinical_detail_es="Quelación parcial en GI; separar 2 horas si son formulaciones separadas y evitar leche/antiácidos simultáneos.",
        red_flag_symptoms_es=(),
        management_es="Separar 2 horas si son comprimidos separados; tomar siempre con un vaso lleno de agua y sin lácteos/calcio/hierro simultáneos.",
        source="EMA/AEMPS Pylera SmPC / Guías Maastricht VI",
        spacing_solvable=True,
        resolution_owner="pharmacist",
    ),
    CuratedDdi(
        drug_a="omeprazole",
        drug_b="levothyroxine",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("pH gástrico / Absorción",),
        title_es="Posible menor absorción de levotiroxina en uso prolongado",
        patient_title_es="Ordenar la toma en ayunas de levotiroxina y omeprazol",
        patient_summary_es="El omeprazol reduce el ácido del estómago, lo que puede disminuir ligeramente la absorción de levotiroxina si se usa por varias semanas.",
        clinical_detail_es="El aumento del pH gástrico reduce disolución de tabletas de T4; relevante en uso crónico (>6 semanas).",
        red_flag_symptoms_es=(),
        management_es="Tomar levotiroxina en ayunas solo con agua y separar 30–60 min del protector gástrico; controlar TSH si el IBP se prolonga >6 semanas.",
        source="FDA Drug Label / AEMPS SmPC",
        spacing_solvable=True,
        resolution_owner="pharmacist",
        monitoring_labs_es=("TSH a las 6–8 semanas si el protector gástrico es continuo",),
    ),
    CuratedDdi(
        drug_a="esomeprazole",
        drug_b="levothyroxine",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("pH gástrico / Absorción",),
        title_es="Posible menor absorción de levotiroxina con esomeprazol prolongado",
        patient_title_es="Ordenar la toma en ayunas de levotiroxina y esomeprazol",
        patient_summary_es="Esomeprazol disminuye el ácido del estómago; conviene dar la levotiroxina primero al despertar y esperar 30–60 min antes de esomeprazol.",
        clinical_detail_es="Aumento del pH gástrico puede reducir absorción de levotiroxina; vigilar TSH en terapia prolongada.",
        red_flag_symptoms_es=(),
        management_es="Separar levotiroxina al despertar (solo agua) y esomeprazol 30–60 min después antes del desayuno (o antes de la cena según indicación).",
        source="FDA Drug Label / AEMPS SmPC",
        spacing_solvable=True,
        resolution_owner="pharmacist",
        monitoring_labs_es=("TSH si el IBP se mantiene >6 semanas",),
    ),
    CuratedDdi(
        drug_a="calcium carbonate",
        drug_b="levothyroxine",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Absorción GI (quelación con calcio)",),
        title_es="El calcio bloquea la absorción de levotiroxina si se toman juntos",
        patient_title_es="Separar el calcio al menos 4 horas de la levotiroxina",
        patient_summary_es="El carbonato de calcio se pega a la levotiroxina en el estómago e impide que se absorba bien; basta con mover el calcio al almuerzo o cena.",
        clinical_detail_es="Adsorción de levotiroxina por sales de calcio en pH gástrico reduce biodisponibilidad ~20–30%.",
        red_flag_symptoms_es=(),
        management_es="Resolvible hoy ajustando el horario: dar Levotiroxina al despertar en ayunas y mover el Calcio al almuerzo (separación ≥4 horas).",
        source="FDA Drug Label / ATA Guidelines",
        spacing_solvable=True,
        resolution_owner="pharmacist",
    ),
    CuratedDdi(
        drug_a="ferrous sulfate",
        drug_b="levothyroxine",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Absorción GI (quelación con hierro)",),
        title_es="El hierro bloquea la absorción de levotiroxina si se toman juntos",
        patient_title_es="Separar el hierro al menos 4 horas de la levotiroxina",
        patient_summary_es="El sulfato ferroso forma un complejo con la levotiroxina que impide su absorción; basta con darlos con al menos 4 horas de diferencia.",
        clinical_detail_es="Formación de quelatos insolubles Fe–T4 en tracto GI; separar ≥4 h y vigilar TSH.",
        red_flag_symptoms_es=(),
        management_es="Resolvible hoy en pastillero: Levotiroxina al despertar y Hierro al almuerzo o tarde (separación ≥4 horas).",
        source="FDA Drug Label / ATA Guidelines",
        spacing_solvable=True,
        resolution_owner="pharmacist",
    ),
    # --- v0.7.0 Curated High-Impact Clinical Pairs ---
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="ergotamine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4 (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: riesgo grave de ergotismo y vasoespasmo severo",
        patient_title_es="NO MEZCLAR NUNCA: Claritromicina + Ergotamina (Migranol) puede cortar la circulación",
        patient_summary_es="Claritromicina bloquea fuertemente la eliminación de ergotamina (Migranol/Cafergot), pudiendo provocar cierre peligroso de arterias en manos, pies o corazón (ergotismo). Separar las horas NO evita el peligro.",
        clinical_detail_es="Contraindicación absoluta (FDA/AEMPS): inhibición potente de CYP3A4 por claritromicina dispara niveles de ergotamina con riesgo de isquemia periférica/coronaria.",
        red_flag_symptoms_es=("dedos o pies fríos, pálidos, azulados o con hormigueo intenso", "dolor en el pecho o calambres súbitos"),
        management_es="NO combinar bajo ninguna circunstancia. Suspender ergotamina (Migranol) y consultar hoy por alternativa segura para migraña o antibiótico.",
        source="FDA Boxed Warning / AEMPS CIMA",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="clarithromycin",
        drug_b="oral contraceptive",
        severity="minor",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Claritromicina no reduce la eficacia anticonceptiva (salvo vómitos/diarrea severa)",
        patient_title_es="Claritromicina NO corta el efecto de tu anticonceptivo oral (solo vigila vómitos o diarrea fuerte)",
        patient_summary_es="A diferencia de la rifampicina, la claritromicina NO disminuye la protección anticonceptiva. Puede aumentar ligeramente los niveles de estrógeno; solo requerirías método de respaldo si presentas vómitos en las 3–4 h posteriores a la pastilla o diarrea líquida intensa >24–48 h.",
        clinical_detail_es="Inhibición CYP3A4 no reduce la eficacia anticonceptiva (CDC MEC / OMS); mantener toma habitual del anticonceptivo sin pausarlo y reforzar pauta ante intolerancia GI severa.",
        red_flag_symptoms_es=("vómitos repetidos o diarrea acuosa intensa >24–48 h (pueden impedir absorber la píldora)",),
        management_es="Mantener tu anticonceptivo oral sin pausas; usar preservativo solo si sufres vómitos o diarrea severa.",
        source="CDC US MEC / OMS Criterios Médicos de Elegibilidad",
        resolution_owner="pharmacist",
        is_often_intentional=True,
    ),
    CuratedDdi(
        drug_a="fluconazole",
        drug_b="oral contraceptive",
        severity="minor",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Fluconazol dosis única (150 mg) NO corta el efecto anticonceptivo",
        patient_title_es="Fluconazol no corta tu anticonceptivo oral (nunca pauses la píldora)",
        patient_summary_es="El fluconazol no disminuye la eficacia de las pastillas anticonceptivas (puede aumentar levemente los niveles de estrógeno en cursos repetidos). En dosis única de 150 mg para candidiasis suele ser compatible; también existen alternativas locales en óvulos (clotrimazol) sin interacción oral.",
        clinical_detail_es="Inhibición moderada CYP3A4 por fluconazol aumenta ligeramente AUC de etinilestradiol sin pérdida de eficacia anticonceptiva (CDC MEC categoría 1). No pausar anticonceptivo.",
        red_flag_symptoms_es=("náuseas marcadas o dolor de cabeza inusual si usas cursos repetidos de fluconazol",),
        management_es="NO suspender ni pausar el anticonceptivo oral; en candidiasis no complicada se puede valorar alternativa tópica (óvulos de clotrimazol).",
        source="CDC US MEC / AEMPS CIMA",
        resolution_owner="pharmacist",
        is_often_intentional=True,
    ),
    CuratedDdi(
        drug_a="calcium carbonate",
        drug_b="ferrous sulfate",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Absorción intestinal (competencia mineral)",),
        title_es="El calcio bloquea la absorción del hierro si se toman en la misma comida",
        patient_title_es="Separa el calcio del hierro por al menos 2 horas para que el hierro sí se absorba",
        patient_summary_es="Tomar carbonato de calcio y sulfato ferroso al mismo tiempo hace que el calcio impida absorber bien el hierro. Basta con darlos en horarios distintos (por ejemplo, hierro al almuerzo y calcio con la cena).",
        clinical_detail_es="Inhibición competitiva de la absorción duodenal de hierro no hemo por sales de calcio; resoluble separando tomas ≥2 horas.",
        red_flag_symptoms_es=(),
        management_es="Resolvible en casa: separar el suplemento de calcio y el hierro por al menos 2 horas (y ambos ≥4 horas lejos de levotiroxina).",
        source="Guías Clínicas de Obstetricia / Farmacología Clínica",
        spacing_solvable=True,
        resolution_owner="pharmacist",
    ),
    CuratedDdi(
        drug_a="semaglutide",
        drug_b="levothyroxine",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("Vaciamiento gástrico retardado (GLP-1)",),
        title_es="Semaglutida retrasa el vaciamiento gástrico y puede variar la absorción de levotiroxina",
        patient_title_es="Al iniciar Semaglutida (Ozempic/Rybelsus), controla tu tiroides (TSH) y respeta las ayunas de Levotiroxina",
        patient_summary_es="Semaglutida hace que el estómago se vacíe más lento, lo que puede aumentar o variar cuánta levotiroxina se absorbe (especialmente con Semaglutida oral Rybelsus). Mantén Levotiroxina en ayunas estrictas solo con agua y acuerda un control de TSH a las 6–8 semanas.",
        clinical_detail_es="El retraso del vaciamiento gástrico inducido por agonistas GLP-1 incrementa la exposición (AUC ~33% con semaglutida oral) de levotiroxina (índice terapéutico estrecho). Monitorizar TSH.",
        red_flag_symptoms_es=("palpitaciones, nerviosismo, temblor o cansancio extremo inusual",),
        management_es="Mantener levotiroxina en ayunas solo con agua (si usas Rybelsus oral, confirmar separación exacta con médico/farmacéutico) y repetir TSH a las 6–8 semanas.",
        monitoring_labs_es=("TSH a las 6–8 semanas tras iniciar o subir dosis de semaglutida",),
        source="FDA / EMA SmPC Ozempic & Rybelsus",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="tirzepatide",
        drug_b="oral contraceptive",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Vaciamiento gástrico retardado (GIP/GLP-1)",),
        title_es="Tirzepatida (Mounjaro) puede reducir la absorción de anticonceptivos orales",
        patient_title_es="Usa método anticonceptivo de respaldo durante 4 semanas al iniciar o subir dosis de Tirzepatida",
        patient_summary_es="Tirzepatida enlentece fuertemente el vaciamiento del estómago y puede bajar la eficacia de las pastillas anticonceptivas al empezar o tras cada aumento de dosis.",
        clinical_detail_es="FDA/EMA Mounjaro SmPC: reducción significativa de Cmax/AUC de anticonceptivos orales; se recomienda cambiar a método no oral o añadir barrera por 4 semanas tras inicio y cada titulación.",
        red_flag_symptoms_es=(),
        management_es="Añadir preservativo (o valorar método no oral) durante las 4 semanas posteriores al inicio y a cada aumento de dosis de tirzepatida.",
        source="FDA / EMA Mounjaro SmPC",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="semaglutide",
        drug_b="oral contraceptive",
        severity="minor",
        mechanism_type="PK",
        shared_pathways=("Vaciamiento gástrico retardado (GLP-1)",),
        title_es="Vigilar absorción de anticonceptivos si hay vómitos o diarrea intensa por semaglutida",
        patient_title_es="Semaglutida no corta la píldora por sí sola, pero sí debes cuidarte si tienes vómitos o diarrea",
        patient_summary_es="Estudios clínicos muestran que semaglutida no reduce de forma clínicamente relevante la eficacia de los anticonceptivos orales, salvo que las náuseas iniciales provoquen vómitos en las 3–4 h posteriores a la toma o diarrea severa.",
        clinical_detail_es="Sin pérdida demostrada de eficacia en estudios PK con semaglutida, pero aplicar regla de respaldo ante emesis/diarrea persistente durante la titulación.",
        red_flag_symptoms_es=("vómitos dentro de 3–4 horas tras tomar el anticonceptivo",),
        management_es="Mantener toma regular; usar preservativo de respaldo solo si aparecen vómitos o diarrea intensa.",
        source="EMA / FDA Ozempic SmPC",
        resolution_owner="pharmacist",
        is_often_intentional=True,
    ),
    CuratedDdi(
        drug_a="ergotamine",
        drug_b="sumatriptan",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Vasoconstricción arterial 5-HT1B/1D (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Ergotamina + Sumatriptán (riesgo de vasoespasmo coronario)",
        patient_title_es="NO combinar el mismo día Ergotamina con Sumatriptán (separar al menos 24 horas)",
        patient_summary_es="Ambos medicamentos contraen los vasos sanguíneos para la migraña; tomarlos con menos de 24 horas de diferencia puede provocar espasmo peligroso de las arterias del corazón o extremidades.",
        clinical_detail_es="Contraindicación absoluta de coadministración dentro de 24 horas (FDA/AEMPS): sinergia agonista 5-HT1B/1D.",
        red_flag_symptoms_es=("dolor u opresión en el pecho", "dedos fríos o adormecidos"),
        management_es="Esperar al menos 24 horas entre ergotamina y cualquier triptán; conversar un único plan de rescate de migraña con tu médico.",
        source="FDA Drug Label / AEMPS CIMA",
        resolution_owner="prescriber",
    ),
    # --- v0.8.0 High-Impact Outpatient Curated DDIs (Paxlovid, Tizanidine, Isotretinoin, Febuxostat, Diltiazem/Verapamil, Topiramate, Fenofibrate) ---
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4 (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Paxlovid + Simvastatina (riesgo grave de rabdomiólisis)",
        patient_title_es="NO tomar Simvastatina mientras uses Paxlovid (tu médico suele pausarla unos días)",
        patient_summary_es="Paxlovid bloquea totalmente la enzima que elimina la simvastatina, multiplicando peligrosamente el riesgo de daño muscular grave.",
        clinical_detail_es="NIH/FDA/AEMPS Paxlovid DDI: contraindicado; suspender simvastatina al menos 12 h antes de Paxlovid y reanudar 5 días después de terminar.",
        red_flag_symptoms_es=("dolor o debilidad muscular intensa", "orina color té o cola"),
        management_es="Confirmar hoy con tu médico pausar simvastatina durante los 5 días de Paxlovid y hasta 5 días después (o cambiar antiviral).",
        alternative_discussion_es="Pausar Simvastatina 12 h antes de Paxlovid hasta 5 días después de finalizar (o cambiar a Pravastatina/Rosuvastatina, o usar Remdesivir/Molnupiravir si hay otras DDI CYP3A4).",
        source="FDA / EMA Paxlovid SmPC",
        resolution_owner="prescriber",
        structured_alternatives=(
            {
                "option_id": "pax_simva_pause",
                "action_type": "pause_temporary",
                "target_drug_es": "Simvastatina",
                "label_es": "Pausar Simvastatina durante los 5 días de Paxlovid + 5 días tras finalizar (o cambiar antiviral si hay más DDI CYP3A4)",
                "rationale_es": "Recomendación formal FDA / EMA / NIH Paxlovid SmPC para evitar rabdomiólisis por inhibición CYP3A4.",
                "public_formulary_friendly": True,
            },
        ),
    ),
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="atorvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Paxlovid + Atorvastatina: pausar temporalmente atorvastatina durante el ciclo",
        patient_title_es="Confirmar pausa breve de Atorvastatina durante los 5 días de Paxlovid",
        patient_summary_es="Paxlovid eleva marcadamente los niveles de atorvastatina; lo más seguro suele ser pausarla temporalmente durante el tratamiento antiviral y 3 días después.",
        clinical_detail_es="FDA / EMA / NIH Paxlovid SmPC: inhibición potente CYP3A4 aumenta AUC de atorvastatina; pausar atorvastatina durante Paxlovid + 3 días tras finalizar.",
        red_flag_symptoms_es=("dolor muscular intenso", "debilidad en piernas", "orina oscura"),
        management_es="Consultar con tu médico para pausar atorvastatina durante el ciclo de 5 días de Paxlovid y reanudarla 3 días después.",
        source="NIH",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="rivaroxaban",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "P-gp"),
        title_es="CONTRAINDICADO / EVITAR: Paxlovid + Rivaroxabán (alto riesgo de hemorragia)",
        patient_title_es="NO iniciar Paxlovid junto a Rivaroxabán sin indicación médica urgente",
        patient_summary_es="Paxlovid frena la eliminación de rivaroxabán y multiplica fuertemente el riesgo de sangrado grave.",
        clinical_detail_es="Inhibición dual potente CYP3A4 + P-gp aumenta exposición de rivaroxabán >2.5x; evitar combinación y valorar antiviral alternativo.",
        red_flag_symptoms_es=("sangrado inusual", "heces negras u orina roja"),
        management_es="Contactar hoy al prescriptor antes de la primera dosis de Paxlovid para valorar un tratamiento COVID alternativo.",
        source="FDA",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="apixaban",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4", "P-gp"),
        title_es="Paxlovid + Apixabán: riesgo elevado de sangrado (requiere ajuste o antiviral alternativo)",
        patient_title_es="Confirmar hoy con tu médico antes de mezclar Paxlovid con Apixabán",
        patient_summary_es="Paxlovid duplica los niveles de apixabán en sangre, elevando el riesgo de hemorragias; requiere ajuste médico o cambiar el antiviral.",
        clinical_detail_es="Inhibición potente CYP3A4/P-gp: FDA / EMA SmPC Paxlovid indican reducir dosis de apixabán en 50% (si es 5 mg c/12 h) o evitar Paxlovid si ya está en 2.5 mg c/12 h.",
        red_flag_symptoms_es=("sangrado activo", "moretones extensos", "heces negras"),
        management_es="No cambiar apixabán por tu cuenta; confirmar ajuste o antiviral alternativo hoy mismo.",
        source="FDA",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="clopidogrel",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4 (Activación profármaco)",),
        title_es="Paxlovid reduce la activación de Clopidogrel (riesgo de pérdida de protección coronaria)",
        patient_title_es="Avisar a tu médico antes de tomar Paxlovid: puede restar efecto protector al Clopidogrel",
        patient_summary_es="Paxlovid bloquea la activación de clopidogrel en el hígado, lo cual es especialmente riesgoso si tienes un stent coronario reciente.",
        clinical_detail_es="Ritonavir reduce el metabolito activo de clopidogrel; en pacientes con alto riesgo trombótico/stent reciente evitar Paxlovid o cambiar antiagregante bajo cardiología.",
        red_flag_symptoms_es=("dolor de pecho", "falta de aire"),
        management_es="Confirmar hoy con cardiología/médico si conviene un tratamiento alternativo a Paxlovid.",
        source="NIH",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="nirmatrelvir/ritonavir",
        drug_b="tacrolimus",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4 (CONTRAINDICADO)", "P-gp"),
        title_es="CONTRAINDICADO: Paxlovid + Tacrolimus (toxicidad renal y neurológica potencialmente fatal)",
        patient_title_es="NO iniciar Paxlovid tomando Tacrolimus sin coordinación directa con tu equipo de trasplante",
        patient_summary_es="Paxlovid puede elevar más de 20 veces los niveles de tacrolimus en pocos días, provocando intoxicación grave. NUNCA suspendas Tacrolimus por tu cuenta para intentar tomar Paxlovid.",
        clinical_detail_es="Inhibición profunda CYP3A4/P-gp eleva tacrolimus de forma masiva y prolongada; contraindicado sin protocolo especializado de trasplante. Preferir Remdesivir IV (3 días ambulatorio) o Molnupiravir sin DDI CYP3A4.",
        red_flag_symptoms_es=("temblor intenso", "confusión", "subida brusca de presión", "orinar poco"),
        management_es="NO suspendas Tacrolimus por tu cuenta. Llama de inmediato a tu equipo de trasplante para evaluar alternativas antivirales sin ritonavir (Remdesivir IV ambulatorio o Molnupiravir).",
        alternative_discussion_es="Alternativas COVID-19 preferentes en trasplantados bajo tacrolimus (AST/NIH/IDSA): Remdesivir IV 3 días ambulatorio (sin DDI CYP3A4 y apto en ERC) o Molnupiravir.",
        source="FDA / AST Trasplante",
        resolution_owner="prescriber",
        monitoring_labs_es=("Niveles valle de tacrolimus (C0 / FK506)", "Creatinina/TFGe, K+ y Mg2+"),
        structured_alternatives=(
            {
                "option_id": "pax_tacro_remdesivir",
                "action_type": "switch_drug",
                "target_drug_es": "Paxlovid (Nirmatrelvir / Ritonavir)",
                "label_es": "Sustituir Paxlovid por Remdesivir IV (3 días ambulatorio) o Molnupiravir manteniendo Tacrolimus estable",
                "rationale_es": "Opción preferente AST/NIH en trasplantados con tacrolimus: cero inhibición CYP3A4/P-gp y apto en enfermedad renal.",
                "public_formulary_friendly": True,
                "monitoring_labs": ["Niveles valle de tacrolimus (C0)", "Creatinina/TFGe"],
            },
        ),
    ),
    CuratedDdi(
        drug_a="ciprofloxacin",
        drug_b="tizanidine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP1A2 (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Ciprofloxacino + Tizanidina (subida 10x con hipotensión y sedación graves)",
        patient_title_es="NO tomar juntos Ciprofloxacino y Tizanidina (riesgo de desmayo y sedación extrema)",
        patient_summary_es="Ciprofloxacino bloquea por completo la enzima que elimina la tizanidina, multiplicando hasta 10 veces su concentración y causando bajadas bruscas de presión y somnolencia severa.",
        clinical_detail_es="Contraindicación absoluta FDA/AEMPS: inhibición fuerte CYP1A2 por ciprofloxacino aumenta AUC de tizanidina ~10 veces.",
        red_flag_symptoms_es=("mareo severo o desmayo", "somnolencia extrema", "pulso lento"),
        management_es="Evitar combinación; pedir hoy al médico cambiar el antibiótico o pausar/sustituir tizanidina.",
        source="FDA Drug Label / AEMPS CIMA",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="isotretinoin",
        drug_b="doxycycline",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Hipertensión intracraneal (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Isotretinoína + Doxiciclina (riesgo de pseudotumor cerebri)",
        patient_title_es="NO combinar Isotretinoína con Doxiciclina (riesgo de presión alta en el cráneo y daño visual)",
        patient_summary_es="Mezclar isotretinoína con tetraciclinas como doxiciclina aumenta el riesgo de hipertensión intracraneal benigna (dolor de cabeza intenso y visión borrosa).",
        clinical_detail_es="Contraindicación formal AEMPS/FDA: efecto aditivo sobre hipertensión intracraneal (pseudotumor cerebri); evitar TODA tetraciclina (doxiciclina, minociclina, limeciclina).",
        red_flag_symptoms_es=("dolor de cabeza pulsátil severo", "visión borrosa o doble", "vómitos"),
        management_es="No usar ambos a la vez; confirmar hoy con dermatología sustituir la tetraciclina por un antibiótico compatible.",
        alternative_discussion_es="Para foliculitis/infección cutánea compatible con isotretinoína: cefadroxilo/cefalexina, amoxicilina-clavulánico, clindamicina o mupirocina tópica si es localizada.",
        source="AEMPS CIMA / FDA Isotretinoin Label",
        resolution_owner="prescriber",
        monitoring_labs_es=("Transaminasas (GOT/GPT), lípidos y β-hCG mensual en mujer en edad fértil",),
        structured_alternatives=(
            {
                "option_id": "iso_doxy_non_tetra",
                "action_type": "switch_drug",
                "target_drug_es": "Doxiciclina",
                "label_es": "Sustituir Doxiciclina por antibiótico no-tetraciclina (ej. Cefadroxilo/Cefalexina o Mupirocina tópica si localizada)",
                "rationale_es": "Elimina el riesgo de hipertensión intracraneal manteniendo la isotretinoína.",
                "public_formulary_friendly": True,
            },
        ),
    ),
    CuratedDdi(
        drug_a="isotretinoin",
        drug_b="tetracycline",
        severity="major",
        mechanism_type="PD",
        shared_pathways=("Hipertensión intracraneal (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Isotretinoína + Tetraciclina (riesgo de hipertensión intracraneal)",
        patient_title_es="NO combinar Isotretinoína con Tetraciclina",
        patient_summary_es="Esta combinación eleva el riesgo de hipertensión intracraneal con dolor de cabeza intenso y alteración de la vista.",
        clinical_detail_es="Contraindicación absoluta AEMPS/FDA: riesgo aditivo de pseudotumor cerebri.",
        red_flag_symptoms_es=("dolor de cabeza severo", "visión borrosa o doble"),
        management_es="Consultar de inmediato al médico para sustituir la tetraciclina o pausar isotretinoína.",
        source="AEMPS CIMA / FDA",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="febuxostat",
        drug_b="azathioprine",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("Xantina oxidasa (CONTRAINDICADO)",),
        title_es="CONTRAINDICADO: Febuxostat + Azatioprina (riesgo mortal de caída de defensas)",
        patient_title_es="NO combinar Febuxostat con Azatioprina (riesgo grave en médula ósea)",
        patient_summary_es="Febuxostat bloquea la eliminación de azatioprina y puede causar una caída peligrosa de glóbulos blancos y plaquetas.",
        clinical_detail_es="Contraindicación absoluta FDA/EMA: inhibición de xantina oxidasa produce mielosupresión severa.",
        red_flag_symptoms_es=("fiebre o infecciones", "moretones espontáneos", "fatiga extrema"),
        management_es="Contactar hoy con el especialista para suspender/reemplazar Febuxostat (o elegir alternativa hipouricemiante compatible) y vigilar hemograma.",
        alternative_discussion_es="Suspender Febuxostat (contraindicado con azatioprina); valorar manejo alternativo de hiperuricemia/gota (o cambio de inmunosupresor a micofenolato según indicación especialista) con hemograma estrecho.",
        source="FDA / EMA Adenuric SmPC",
        resolution_owner="prescriber",
        monitoring_labs_es=("Hemograma completo seriado (recuento de neutrófilos y plaquetas)",),
        structured_alternatives=(
            {
                "option_id": "febux_aza_stop_febux",
                "action_type": "switch_drug",
                "target_drug_es": "Febuxostat",
                "label_es": "Suspender Febuxostat (contraindicación absoluta con Azatioprina) y coordinar alternativa hipouricemiante o inmunosupresor con especialista",
                "rationale_es": "Evita la inhibición de xantina oxidasa y la pancitopenia/mielosupresión potencialmente mortal.",
                "public_formulary_friendly": True,
            },
        ),
    ),
    CuratedDdi(
        drug_a="diltiazem",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Límite de dosis FDA: Simvastatina máximo 10 mg/día con Diltiazem",
        patient_title_es="Confirmar que tu Simvastatina no supere 10 mg al día junto a Diltiazem",
        patient_summary_es="Diltiazem eleva los niveles de simvastatina en sangre y aumenta el riesgo de dolor o lesión muscular si la dosis supera 10 mg/día.",
        clinical_detail_es="FDA Drug Safety Communication: no exceder 10 mg/día de simvastatina con diltiazem (o cambiar a pravastatina/rosuvastatina).",
        red_flag_symptoms_es=("dolor o debilidad muscular inusual", "orina oscura"),
        management_es="Revisar dosis de simvastatina con tu médico (máx. 10 mg/día o cambiar a estatina sin cruce CYP3A4).",
        source="FDA Drug Label / AEMPS SmPC",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="verapamil",
        drug_b="simvastatin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP3A4",),
        title_es="Límite de dosis FDA: Simvastatina máximo 10 mg/día con Verapamilo",
        patient_title_es="Confirmar que tu Simvastatina no supere 10 mg al día junto a Verapamilo",
        patient_summary_es="Verapamilo eleva la concentración de simvastatina y sube el riesgo de miopatía si tomas más de 10 mg/día.",
        clinical_detail_es="FDA Label: límite estricto ≤10 mg/día de simvastatina con verapamilo.",
        red_flag_symptoms_es=("dolor o debilidad muscular", "orina oscura"),
        management_es="Confirmar con tu médico no superar 10 mg/día o valorar cambio a rosuvastatina/pravastatina.",
        source="FDA Drug Label / AEMPS SmPC",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="topiramate",
        drug_b="oral contraceptive",
        severity="moderate",
        mechanism_type="PK",
        shared_pathways=("CYP3A4 (Inducción dosis-dependiente)",),
        title_es="Topiramato (≥200 mg/día) puede reducir la eficacia de anticonceptivos orales",
        patient_title_es="Confirmar dosis de Topiramato: puede restar eficacia a las pastillas anticonceptivas",
        patient_summary_es="A dosis de 200 mg/día o más, el topiramato acelera la eliminación de los estrógenos de la píldora anticonceptiva.",
        clinical_detail_es="Inducción CYP3A4 dosis-dependiente reduce AUC de etinilestradiol (~18–30% a ≥200 mg/día); valorar método no hormonal/DIU o respaldo.",
        red_flag_symptoms_es=("sangrado intermenstrual inusual",),
        management_es="Conversar con tu médico/ginecología según tu dosis diaria de topiramato (además topiramato requiere evitar embarazo).",
        source="FDA / AEMPS Topamax SmPC",
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="fenofibrate",
        drug_b="warfarin",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9 / Desplazamiento proteico",),
        title_es="Fenofibrato potencia fuertemente la Warfarina (riesgo de sangrado / INR elevado)",
        patient_title_es="Necesitas control cercano de INR al iniciar o ajustar Fenofibrato con Warfarina",
        patient_summary_es="Fenofibrato aumenta el efecto anticoagulante de la warfarina y suele requerir reducir la dosis de warfarina y medir el INR pronto.",
        clinical_detail_es="Potenciación marcada de cumarínicos; controlar INR en 3–7 días tras iniciar o suspender fenofibrato.",
        red_flag_symptoms_es=("sangrados inusuales", "moretones grandes", "heces negras"),
        management_es="Avisar a tu clínica de anticoagulación para control precoz de INR y ajuste de dosis.",
        source="FDA Label / AEMPS SmPC",
        monitoring_labs_es=("INR en 3–7 días",),
        resolution_owner="prescriber",
    ),
    CuratedDdi(
        drug_a="fenofibrate",
        drug_b="acenocoumarol",
        severity="major",
        mechanism_type="PK",
        shared_pathways=("CYP2C9 / Desplazamiento proteico",),
        title_es="Fenofibrato potencia fuertemente el Sintrom (acenocumarol)",
        patient_title_es="Controlar el INR pronto al combinar Fenofibrato con Sintrom (acenocumarol)",
        patient_summary_es="Fenofibrato puede subir el INR de forma importante al combinarse con Sintrom; requiere control temprano.",
        clinical_detail_es="Potenciación de cumarínicos; vigilar INR en la primera semana y ajustar pauta semanal.",
        red_flag_symptoms_es=("sangrado de encías/nariz", "moretones extensos", "orina roja"),
        management_es="Coordinar control temprano de INR con tu equipo de anticoagulación.",
        source="AEMPS CIMA / AEMPS SmPC",
        monitoring_labs_es=("INR en 3–7 días",),
        resolution_owner="prescriber",
    ),
]


def _apply_v105_ddi_expansion() -> None:
    from app.data.vademecum_expansion_v105 import build_extra_curated_ddis_v105

    CURATED_DDIS.extend(build_extra_curated_ddis_v105(CuratedDdi))


def _apply_v110_ddi_expansion() -> None:
    from app.data.vademecum_expansion_v110 import build_extra_curated_ddis_v110

    CURATED_DDIS.extend(build_extra_curated_ddis_v110(CuratedDdi))


def _apply_v120_ddi_expansion() -> None:
    from app.data.vademecum_expansion_v120 import build_extra_curated_ddis_v120

    CURATED_DDIS.extend(build_extra_curated_ddis_v120(CuratedDdi))


def _apply_v230_supplements_ddi_expansion() -> None:
    from app.data.supplements_catalog import build_supplement_ddis_v230

    CURATED_DDIS.extend(build_supplement_ddis_v230(CuratedDdi))


def _apply_v260_youth_ddi_expansion() -> None:
    from app.data.pack_v260_youth_and_syrups import build_youth_ddis_v260

    CURATED_DDIS.extend(build_youth_ddis_v260(CuratedDdi))


def _apply_v282_clinical_safety_ddis() -> None:
    """High-impact P0 clinical safety DDIs audited in v2.8.2 (HIV boosted ICS, Dasatinib acid-suppression, HIV+TB alternatives, St John's Wort emergency pill)."""
    extra: list[CuratedDdi] = [
        # 1. Ritonavir / Cobicistat + Fluticasone / Budesonide / Mometasone / Salmeterol (Cushing / Adrenal suppression / QT)
        CuratedDdi(
            drug_a="ritonavir",
            drug_b="fluticasone",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (inhibición extrema — Cushing iatrogénico)",),
            title_es="CONTRAINDICADO: Ritonavir dispara los niveles sistémicos de Fluticasona (síndrome de Cushing / supresión suprarrenal)",
            patient_title_es="NO mezclar sin consultar: Ritonavir multiplica el efecto de Fluticasona y puede alterar tus hormonas",
            patient_summary_es=(
                "Ritonavir bloquea por completo la eliminación de fluticasona (incluso en inhalador o spray nasal), causando "
                "acumulación severa de corticoide en el cuerpo (síndrome de Cushing, debilidad, subida de presión y supresión suprarrenal)."
            ),
            clinical_detail_es=(
                "Inhibición potente CYP3A4 por ritonavir multiplica >100× la exposición sistémica de fluticasona inhalada/intranasal, "
                "provocando síndrome de Cushing iatrogénico e insuficiencia suprarrenal secundaria. Sustituir por beclometasona."
            ),
            red_flag_symptoms_es=("hinchazón facial redondeada o aumento rápido de peso", "debilidad muscular intensa o mareos al levantarse", "moretones fáciles o subida de presión/azúcar"),
            management_es="Evitar fluticasona junto a ritonavir; sustituir por Beclometasona inhalada/nasal (mínimo metabolismo CYP3A4) sin interrumpir el tratamiento antirretroviral.",
            alternative_discussion_es="Alternativa segura de elección en guías VIH (DHHS / EACS / FDA): Beclometasona (hidrolizada por esterasas, sin acumulación por ritonavir).",
            source="FDA SPL (Norvir / Flovent) · DHHS / EACS HIV Guidelines",
            structured_alternatives=(
                {
                    "option_id": "rtv_fluticasone_beclomethasone",
                    "action_type": "switch_drug",
                    "target_drug_es": "Fluticasona",
                    "label_es": "Sustituir Fluticasona por Beclometasona inhalada/nasal (sin cruce CYP3A4 con Ritonavir)",
                    "rationale_es": "Beclometasona se metaboliza por esterasas y evita síndrome de Cushing/supresión suprarrenal por ritonavir.",
                    "public_formulary_friendly": True,
                },
            ),
        ),
        CuratedDdi(
            drug_a="ritonavir",
            drug_b="budesonide",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (inhibición extrema — Cushing iatrogénico)",),
            title_es="EVITAR: Ritonavir eleva drásticamente la exposición sistémica de Budesonida (riesgo de Cushing / supresión suprarrenal)",
            patient_title_es="Ritonavir acumula Budesonida en el cuerpo: conviene cambiar de inhalador",
            patient_summary_es=(
                "Ritonavir bloquea la eliminación de budesonida inhalada u oral, elevando el riesgo de efectos de corticoide en todo el cuerpo "
                "(hinchazón facial, subida de azúcar/presión y supresión suprarrenal)."
            ),
            clinical_detail_es="Inhibición potente CYP3A4 por ritonavir incrementa drásticamente el AUC de budesonida. Preferir beclometasona inhalada.",
            red_flag_symptoms_es=("hinchazón de cara o aumento de peso rápido", "debilidad marcada o mareos", "moretones espontáneos"),
            management_es="Valorar sustitución de budesonida por Beclometasona inhalada manteniendo intacto el esquema antirretroviral.",
            alternative_discussion_es="Alternativa segura: Beclometasona (no dependiente de CYP3A4).",
            source="FDA SPL · DHHS / EACS HIV Guidelines",
            structured_alternatives=(
                {
                    "option_id": "rtv_budesonide_beclomethasone",
                    "action_type": "switch_drug",
                    "target_drug_es": "Budesonida",
                    "label_es": "Sustituir Budesonida por Beclometasona inhalada (sin choque CYP3A4)",
                    "rationale_es": "Evita acumulación sistémica de corticoide y supresión suprarrenal con ritonavir.",
                    "public_formulary_friendly": True,
                },
            ),
        ),
        CuratedDdi(
            drug_a="ritonavir",
            drug_b="mometasone",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (inhibición extrema — Cushing iatrogénico)",),
            title_es="EVITAR: Ritonavir eleva niveles sistémicos de Mometasona (riesgo de supresión suprarrenal)",
            patient_title_es="Ritonavir puede acumular Mometasona en el cuerpo",
            patient_summary_es="Ritonavir frena la eliminación de mometasona nasal/inhalada, elevando el riesgo de efectos hormonales de corticoide.",
            clinical_detail_es="Inhibición potente CYP3A4 sobre mometasona. Preferir beclometasona o medidas tópicas sin metabolismo CYP3A4.",
            red_flag_symptoms_es=("hinchazón facial", "debilidad marcada", "subida de presión o azúcar"),
            management_es="Sustituir mometasona por Beclometasona bajo indicación médica.",
            source="FDA SPL · DHHS HIV Guidelines",
        ),
        CuratedDdi(
            drug_a="ritonavir",
            drug_b="salmeterol",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (riesgo de taquicardia y prolongación QT)",),
            title_es="CONTRAINDICADO: Ritonavir dispara niveles de Salmeterol (riesgo de arritmia QT y taquicardia grave)",
            patient_title_es="NO combinar sin consultar: Ritonavir acumula Salmeterol y puede acelerar peligrosamente el corazón",
            patient_summary_es="Ritonavir impide eliminar salmeterol, aumentando el riesgo de palpitaciones graves, temblores intensos y arritmias cardíacas.",
            clinical_detail_es="Coadministración contraindicada en FDA/EMA SmPC por inhibición CYP3A4 de salmeterol (prolongación QTc y taquiarritmias). Preferir formoterol + beclometasona.",
            red_flag_symptoms_es=("palpitaciones rápidas o irregulares", "dolor de pecho o mareo súbito", "temblor intenso"),
            management_es="Sustituir salmeterol por un broncodilatador no dependiente de CYP3A4 (ej. Formoterol + Beclometasona).",
            source="FDA SPL · EMA EPAR · DHHS HIV Guidelines",
        ),
        CuratedDdi(
            drug_a="cobicistat",
            drug_b="budesonide",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (inhibición extrema — Cushing iatrogénico)",),
            title_es="EVITAR: Cobicistat eleva exposición sistémica de Budesonida (riesgo de Cushing / supresión suprarrenal)",
            patient_title_es="Cobicistat puede acumular Budesonida en el cuerpo",
            patient_summary_es="Cobicistat frena la eliminación de budesonida, aumentando el riesgo de efectos hormonales de corticoide.",
            clinical_detail_es="Inhibición potente CYP3A4 por cobicistat sobre budesonida. Preferir beclometasona.",
            red_flag_symptoms_es=("hinchazón facial", "debilidad muscular", "moretones fáciles"),
            management_es="Sustituir budesonida por Beclometasona sin interrumpir el tratamiento de VIH.",
            source="FDA SPL · DHHS / EACS HIV Guidelines",
        ),
        CuratedDdi(
            drug_a="cobicistat",
            drug_b="salmeterol",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (riesgo cardiovascular / QT)",),
            title_es="CONTRAINDICADO: Cobicistat acumula Salmeterol (riesgo de taquicardia y arritmia QT)",
            patient_title_es="NO combinar: Cobicistat puede hacer que Salmeterol acelere peligrosamente el corazón",
            patient_summary_es="Cobicistat bloquea la eliminación de salmeterol y aumenta el riesgo de palpitaciones graves y arritmias.",
            clinical_detail_es="Contraindicado en ficha técnica por inhibición CYP3A4 de salmeterol. Preferir formoterol.",
            red_flag_symptoms_es=("palpitaciones fuertes", "mareo o desmayo", "dolor torácico"),
            management_es="Cambiar salmeterol por Formoterol + Beclometasona con tu médico.",
            source="FDA SPL · EMA EPAR · DHHS HIV Guidelines",
        ),
        # 2. Dasatinib + ALL remaining PPIs & P-CABs (acid-dependent absorption abolished!)
        *[
            CuratedDdi(
                drug_a="dasatinib",
                drug_b=ppi_inn,
                severity="major",
                mechanism_type="PK",
                shared_pathways=("pH gástrico (anulación de absorción de Dasatinib)",),
                title_es=f"CONTRAINDICADO: {ppi_es} anula la absorción de Dasatinib (-60 % eficacia oncológica)",
                patient_title_es=f"NO tomar juntos: {ppi_es} impide que Dasatinib se absorba y pierda su efecto",
                patient_summary_es=(
                    f"Dasatinib necesita el ácido natural del estómago para absorberse. {ppi_es} bloquea el ácido durante todo el día "
                    f"(separar las horas NO sirve) y puede hacer que el tratamiento oncológico pierda eficacia."
                ),
                clinical_detail_es=(
                    f"La supresión ácida sostenida por {ppi_es} reduce el AUC de dasatinib ~43–61 % (FDA Boxed/Drug Interactions Label & EMA EPAR). "
                    f"Contraindicado coadministrar IBP, anti-H2 o P-CAB; si requiere alivio gástrico, usar antiácido local (hidróxido Al/Mg o almagato) separado ≥2 h."
                ),
                red_flag_symptoms_es=("pérdida de respuesta hematológica/molecular en controles",),
                management_es=f"Suspender {ppi_es} y, si se requiere alivio de acidez, usar un antiácido de acción local (Almagato / hidróxido de aluminio-magnesio) separado al menos 2 horas antes o después de Dasatinib.",
                alternative_discussion_es="Única alternativa gastroprotectora compatible con Dasatinib: antiácido local (Almagato / Al-Mg) separado ≥2 horas (NUNCA otro IBP, P-CAB ni Famotidina).",
                source="FDA SPL (Sprycel) · EMA EPAR · AEMPS CIMA",
                spacing_solvable=False,
                structured_alternatives=(
                    {
                        "option_id": f"dasatinib_{ppi_inn}_antacid",
                        "action_type": "switch_drug",
                        "target_drug_es": ppi_es,
                        "label_es": f"Suspender {ppi_es} y usar antiácido local (Almagato / Al-Mg) separado ≥2 h de Dasatinib",
                        "rationale_es": "Evita la supresión ácida prolongada que anula la absorción de Dasatinib (FDA/EMA).",
                        "public_formulary_friendly": True,
                    },
                ),
            )
            for ppi_inn, ppi_es in (
                ("rabeprazole", "Rabeprazol"),
                ("lansoprazole", "Lansoprazol"),
                ("fexuprazan", "Fexuprazán"),
                ("vonoprazan", "Vonoprazán"),
                ("tegoprazan", "Tegoprazán"),
                ("omeprazole", "Omeprazol"),
                ("esomeprazole", "Esomeprazol"),
                ("pantoprazole", "Pantoprazol"),
                ("famotidine", "Famotidina"),
            )
        ],
        # 3. Rifampin + Bictegravir with explicit WHO/DHHS structured alternatives (TLD + DTG 50 mg BID or Rifabutin)
        CuratedDdi(
            drug_a="rifampin",
            drug_b="bictegravir",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 / UGT1A1 (inducción potente — pérdida de eficacia VIH)",),
            title_es="CONTRAINDICADO: Rifampicina reduce en ~75 % los niveles de Bictegravir (fracaso virológico VIH)",
            patient_title_es="NO combinar así: Rifampicina reduce demasiado el efecto de Biktarvy (Bictegravir)",
            patient_summary_es=(
                "La rifampicina acelera drásticamente la eliminación de bictegravir (dentro de Biktarvy), lo que puede hacer que el virus "
                "del VIH vuelva a activarse o genere resistencia. Tu médico de VIH/TB debe ajustar el esquema hoy sin cortar tus tratamientos por tu cuenta."
            ),
            clinical_detail_es=(
                "Contraindicado en FDA SPL (Biktarvy) y guías OMS/DHHS: rifampicina reduce AUC de bictegravir ~75 % (aun duplicando dosis no compensa). "
                "Opciones estándar de guía: cambiar Biktarvy a TLD (TDF/3TC/Dolutegravir) + dosis adicional de Dolutegravir 50 mg a las 12 h, "
                "o sustituir rifampicina por Rifabutina según protocolo nacional de TB."
            ),
            red_flag_symptoms_es=("nunca abandonar TARV ni TB por cuenta propia", "consultar hoy al equipo de infectología"),
            management_es="Coordinar cambio inmediato con infectología/TB: esquema TLD + Dolutegravir 50 mg extra c/12 h durante toda la rifampicina (+2 semanas tras finalizarla), o valorar Rifabutina.",
            alternative_discussion_es="Opciones OMS/DHHS en coinfección VIH-TB: (1) TLD + Dolutegravir 50 mg adicional cada 12 h; (2) Efavirenz 600 mg + TDF/3TC; (3) valorar Rifabutina en lugar de Rifampicina.",
            source="FDA SPL (Biktarvy) · OMS Consolidated HIV/TB Guidelines · DHHS",
            monitoring_labs_es=("Carga viral VIH (ARN-VIH) y transaminasas (ALT/AST)",),
            structured_alternatives=(
                {
                    "option_id": "rif_bic_switch_tld_dtg_bid",
                    "action_type": "switch_drug",
                    "target_drug_es": "Bictegravir",
                    "label_es": "Sustituir Biktarvy por TLD (TDF/3TC/Dolutegravir) + Dolutegravir 50 mg adicional c/12 h mientras dure Rifampicina",
                    "rationale_es": "Esquema de primera línea OMS/DHHS para coinfección VIH-TB compatible con rifampicina.",
                    "public_formulary_friendly": True,
                },
                {
                    "option_id": "rif_bic_switch_rifabutin",
                    "action_type": "switch_drug",
                    "target_drug_es": "Rifampicina",
                    "label_es": "Valorar sustituir Rifampicina por Rifabutina (bajo programa de TB)",
                    "rationale_es": "Menor inducción CYP3A4/UGT1A1 que rifampicina cuando el esquema TARV no puede modificarse.",
                    "public_formulary_friendly": False,
                },
            ),
        ),
        # 4. Rifampin + Isoniazid (intentional TB cornerstone RHZE — hepatotoxicity monitoring, NOT "do not combine"!)
        CuratedDdi(
            drug_a="rifampin",
            drug_b="isoniazid",
            severity="moderate",
            mechanism_type="PK+PD",
            shared_pathways=("Hepatotoxicidad aditiva (esquema estándar antituberculoso RHZE)"),
            title_es="Combinación estándar de tuberculosis (Rifampicina + Isoniazida): vigilar función hepática",
            patient_title_es="Combinación habitual para tratar tuberculosis: cuidar el hígado y cero alcohol",
            patient_summary_es=(
                "Rifampicina e Isoniazida se indican juntas de forma intencional como base del tratamiento curativo de la tuberculosis. "
                "Como ambos se procesan en el hígado, es clave evitar el alcohol, completar las dosis y avisar ante ictericia o vómitos persistentes."
            ),
            clinical_detail_es=(
                "Sinergia terapéutica estándar OMS para TB (RHZE). Rifampicina induce hidrolasas que elevan metabolitos hepatotóxicos de isoniazida; "
                "monitorizar transaminasas (ALT/AST/bilirrubina) basal y ante síntomas, y añadir piridoxina (vitamina B6) según riesgo."
            ),
            red_flag_symptoms_es=("ojos o piel amarillos (ictericia)", "orina muy oscura tipo té", "náuseas, vómitos persistentes o dolor en parte superior derecha del abdomen"),
            management_es="Mantener esquema antituberculoso completo sin interrumpir por cuenta propia; evitar alcohol y paracetamol en exceso; realizar controles hepáticos programados.",
            source="OMS Consolidated TB Guidelines · FDA SPL · AEMPS CIMA",
            is_often_intentional=True,
            monitoring_labs_es=("Perfil hepático (ALT, AST, bilirrubina)",),
        ),
        # 4b. Rifampin + Warfarin (Extreme CYP2C9/3A4 induction + 7-14d post-discontinuation INR rebound bleeding!)
        CuratedDdi(
            drug_a="rifampin",
            drug_b="warfarin",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP2C9 / CYP3A4 / CYP1A2 (inducción extrema y rebote de des-inducción 7–14 días)"),
            title_es="ALTO RIESGO (Trombosis y Rebote Hemorrágico): Rifampicina reduce drásticamente el efecto de Warfarina",
            patient_title_es="Riesgo doble de coágulos y sangrado: Rifampicina altera fuertemente a la Warfarina",
            patient_summary_es=(
                "La rifampicina acelera la eliminación de warfarina, pudiendo hacer que el INR caiga peligrosamente (riesgo de coágulos). "
                "Además, cuando se termina la rifampicina el efecto tarda 1 a 2 semanas en desaparecer y el INR puede dispararse con riesgo de sangrado grave si no se ajusta la warfarina."
            ),
            clinical_detail_es=(
                "Inducción potente de CYP2C9 (S-warfarina) y CYP3A4/1A2: reduce AUC de warfarina en 60–85 %, obligando frecuentemente a duplicar o triplicar dosis durante el curso "
                "con alto riesgo de INR infraterapéutico. CRÍTICO al suspender rifampicina: la des-inducción tarda 7–14 días, generando rebote brusco de INR y hemorragia mayor si no se re-titula a la baja."
            ),
            red_flag_symptoms_es=(
                "sangrado de encías, orina rojiza, heces negras o hematomas espontáneos (especialmente 5–14 días tras terminar rifampicina)",
                "hinchazón o dolor súbito en una pierna o falta de aire (signos de trombosis durante el tratamiento)",
            ),
            management_es=(
                "Evitar si existe alternativa (ej. HBPM temporal o valorar rifabutina en protocolo TB). Si es imprescindible combinar, controlar INR 2–3 veces/semana al iniciar "
                "y mantener vigilancia estrecha durante las 2 semanas posteriores a suspender rifampicina para reducir warfarina ante el rebote de des-inducción."
            ),
            alternative_discussion_es="Valorar transición temporal a enoxaparina (HBPM) mientras dure la rifampicina, o sustituir rifampicina por rifabutina si el infectólogo lo aprueba.",
            source="FDA SPL (Coumadin / Rifadin) · ACCP Antithrombotic Guidelines · AEMPS CIMA",
            monitoring_labs_es=("INR seriado (al inicio y cada 48–72 h durante 14 días tras suspender rifampicina)", "Hemograma / signos de sangrado"),
        ),
        # 5. St John's Wort + Levonorgestrel (Emergency contraception failure!)
        CuratedDdi(
            drug_a="st johns wort",
            drug_b="levonorgestrel",
            severity="major",
            mechanism_type="PK",
            shared_pathways=("CYP3A4 (Inducción enzimática — falla anticoncepción de emergencia)"),
            title_es="FALLA ANTICONCEPTIVA: Hierba de San Juan reduce drásticamente la eficacia de Levonorgestrel",
            patient_title_es="LA PÍLDORA DE EMERGENCIA PUEDE FALLAR: Hierba de San Juan bloquea a Levonorgestrel",
            patient_summary_es=(
                "La Hierba de San Juan reduce en ~50 % los niveles de levonorgestrel (píldora del día después o anticonceptivo), "
                "con alto riesgo de embarazo no planificado. Suspende la Hierba de San Juan y consulta de inmediato en farmacia o ginecología (DIU de cobre o dosis ajustada)."
            ),
            clinical_detail_es=(
                "Inducción potente CYP3A4 por Hypericum perforatum reduce AUC de levonorgestrel ~50 % (AEMPS/MHRA/EMA alerta oficial). "
                "En anticoncepción de emergencia, la opción de mayor eficacia es DIU de cobre; si no es viable, guías EMA/FSRH recomiendan duplicar dosis a 3 mg (2 comprimidos de 1,5 mg)."
            ),
            red_flag_symptoms_es=("retraso menstrual >5–7 días (realizar test de embarazo)",),
            management_es="Suspender Hierba de San Juan; valorar DIU de cobre (opción más eficaz) o consultar sobre dosis doble de levonorgestrel (3 mg) según recomendación EMA/AEMPS.",
            source="EMA / AEMPS Alerta Oficial Levonorgestrel + Inductores CYP3A4",
        ),
    ]
    CURATED_DDIS.extend(extra)


def _pair_key(a: str, b: str) -> tuple[str, str]:
    x, y = sorted([a.strip().lower(), b.strip().lower()])
    return x, y


def _apply_v290_ddi_expansion() -> None:
    from app.data.pack_v290_ddis import build_extra_curated_ddis_v290

    existing = {_pair_key(item.drug_a, item.drug_b) for item in CURATED_DDIS}
    for ddi in build_extra_curated_ddis_v290(CuratedDdi):
        key = _pair_key(ddi.drug_a, ddi.drug_b)
        if key not in existing:
            CURATED_DDIS.append(ddi)
            existing.add(key)


def _apply_v2100_ddi_expansion() -> None:
    from app.data.pack_v2100_ddis import build_extra_curated_ddis_v2100

    existing = {_pair_key(item.drug_a, item.drug_b) for item in CURATED_DDIS}
    for ddi in build_extra_curated_ddis_v2100(CuratedDdi):
        key = _pair_key(ddi.drug_a, ddi.drug_b)
        if key not in existing:
            CURATED_DDIS.append(ddi)
            existing.add(key)


def _apply_v2110_ddi_expansion() -> None:
    from app.data.pack_v2110_ddis import build_extra_curated_ddis_v2110

    existing = {_pair_key(item.drug_a, item.drug_b) for item in CURATED_DDIS}
    for ddi in build_extra_curated_ddis_v2110(CuratedDdi):
        key = _pair_key(ddi.drug_a, ddi.drug_b)
        if key not in existing:
            CURATED_DDIS.append(ddi)
            existing.add(key)


def _apply_v2111_symmetry_ddis() -> None:
    """Close all 13 Tier-1 critical posology-cap <-> DDI symmetry gaps (v2.11.1 Fase 0)."""
    specs: list[tuple] = [
        (
            "lamotrigine", "valproic acid", "major", "PK",
            ("Inhibición potente de glucuronidación UGT1A4 (↑ niveles de lamotrigina >2× · riesgo de SSJ/NET)",),
            "ALTO RIESGO CUTÁNEO (BOXED WARNING): Ácido valproico duplica los niveles de Lamotrigina",
            "Ácido valproico duplica la Lamotrigina en sangre: requiere titulación muy lenta y tope reducido (riesgo de reacción grave en piel)",
            "El ácido valproico frena intensamente la eliminación de lamotrigina, multiplicando el riesgo de erupción cutánea grave (síndrome de Stevens-Johnson) si no se reduce la dosis a la mitad.",
            "FDA SPL Lamictal Boxed Warning §2·§7 / AEMPS CIMA: al combinar con valproato la titulación inicial y la dosis de mantenimiento habitual se reducen drásticamente (tope de referencia 100–200 mg/día).",
            ("erupción cutánea nueva, ampollas, fiebre o úlceras en boca/ojos", "inflamación de ganglios"),
            "Confirmar pauta de titulación lenta específica para valproato y consultar de inmediato ante cualquier sarpullido.",
            "FDA SPL Lamictal Boxed Warning §2·§7 · AEMPS CIMA", "prescriber", False,
            "Si se mantiene la combinación en epilepsia/bipolar, aplicar tabla estricta de dosis reducida o valorar antiepiléptico sin inhibición UGT1A4 (ej. levetiracetam).",
        ),
        (
            "rosuvastatin", "cyclosporine", "major", "PK",
            ("Inhibición potente OATP1B1 y BCRP (↑ AUC rosuvastatina ~7× · riesgo de rabdomiólisis)",),
            "ALTO RIESGO MUSCULAR: Ciclosporina multiplica ~7× la exposición a Rosuvastatina",
            "Ciclosporina dispara los niveles de Rosuvastatina: en EMA está contraindicada y en FDA el tope absoluto es 5 mg/día",
            "Ciclosporina bloquea los transportadores hepáticos OATP1B1/BCRP que eliminan la rosuvastatina, elevando marcadamente el riesgo de miopatía grave y rabdomiólisis.",
            "EMA EPAR Crestor §4.3 (contraindicado) / FDA SPL Crestor §2·§7 (tope absoluto 5 mg/día); preferir pravastatina o fluvastatina en trasplante.",
            ("dolor, sensibilidad o debilidad muscular inexplicables", "orina oscura color té"),
            "Reevaluar estatina con cardiología/trasplante (preferir pravastatina o ezetimiba; nunca superar 5 mg/día si se mantiene bajo protocolo FDA).",
            "EMA EPAR Crestor §4.3 · FDA SPL Crestor §2·§7", "prescriber", False,
            "Valorar pravastatina (o ezetimiba) como alternativa de menor riesgo de rabdomiólisis con ciclosporina.",
        ),
        (
            "ciprofibrate", "gemfibrozil", "major", "PD",
            ("Duplicidad terapéutica de fibratos (riesgo severo de rabdomiólisis y toxicidad renal/biliar)",),
            "DUPLICIDAD CONTRAINDICADA: Ciprofibrato + Gemfibrozilo → riesgo severo de rabdomiólisis",
            "NO combinar Ciprofibrato con Gemfibrozilo: son dos medicamentos de la misma familia para triglicéridos",
            "Tomar dos fibratos a la vez no aporta beneficio y dispara el riesgo de destrucción muscular severa (rabdomiólisis), cálculos biliares y daño renal.",
            "AEMPS CIMA §4.3·§4.5: contraindicada la asociación de dos derivados del ácido fíbrico.",
            ("dolor o debilidad muscular intensa", "orina oscura", "dolor abdominal superior derecho"),
            "Confirmar cuál es el único hipolipemiante prescrito y retirar el duplicado bajo supervisión médica.",
            "AEMPS CIMA §4.5 · MHRA SmPC", "prescriber", False,
            "Mantener únicamente un agente hipolipemiante según perfil lipídico y función renal.",
        ),
        (
            "ciprofibrate", "fenofibrate", "major", "PD",
            ("Duplicidad terapéutica de fibratos (riesgo severo de rabdomiólisis)",),
            "DUPLICIDAD CONTRAINDICADA: Ciprofibrato + Fenofibrato → riesgo severo de miopatía",
            "NO combinar Ciprofibrato con Fenofibrato: son dos medicamentos de la misma familia",
            "Ciprofibrato y fenofibrato actúan por el mismo mecanismo; usarlos juntos multiplica el riesgo de miopatía grave y elevación de transaminasas.",
            "AEMPS CIMA §4.3·§4.5: evitar estrictamente la duplicidad de fibratos.",
            ("dolor muscular generalizado", "orina oscura color té", "ictericia"),
            "Verificar con el prescriptor cuál es el fibrato activo vigente y retirar el duplicado.",
            "AEMPS CIMA §4.5 · MHRA SmPC", "prescriber", False,
            "Mantener exclusivamente un único fibrato.",
        ),
        (
            "nirmatrelvir/ritonavir", "rifampin", "major", "PK",
            ("Inducción potente CYP3A4/P-gp (pérdida de eficacia antiviral y resistencia — CONTRAINDICADO)",),
            "CONTRAINDICADO: Rifampicina anula el efecto de Nirmatrelvir/Ritonavir (Paxlovid)",
            "NO usar Paxlovid si tomas Rifampicina (la rifampicina anula el tratamiento contra COVID-19)",
            "Rifampicina acelera drásticamente la eliminación de nirmatrelvir/ritonavir (incluso semanas tras suspender rifampicina), impidiendo controlar la infección viral.",
            "FDA SPL Paxlovid Boxed Warning §4·§7 / EMA EPAR Paxlovid §4.3: contraindicación absoluta con inductores potentes CYP3A4 (rifampicina, carbamazepina, fenitoína, hierba de San Juan).",
            ("empeoramiento respiratorio por fracaso terapéutico COVID-19",),
            "Valorar alternativa antiviral frente a COVID-19 sin dependencia CYP3A4 según guía infectológica.",
            "FDA SPL Paxlovid §4·§7 · EMA EPAR §4.3", "prescriber", False,
            "Elegir alternativa antiviral COVID-19 compatible con rifampicina bajo control médico.",
        ),
        (
            "simvastatin", "cyclosporine", "major", "PK",
            ("Inhibición OATP1B1 + CYP3A4 (↑ exposición simvastatina >6× — CONTRAINDICADO)",),
            "CONTRAINDICADO: Ciclosporina + Simvastatina → alto riesgo de rabdomiólisis",
            "NO combinar Simvastatina con Ciclosporina (riesgo grave de daño muscular y renal)",
            "Ciclosporina bloquea las vías hepáticas que eliminan simvastatina, multiplicando peligrosamente su concentración y el riesgo de rabdomiólisis.",
            "FDA SPL Zocor §4·§7 / AEMPS CIMA Simvastatina §4.3: contraindicación absoluta con ciclosporina.",
            ("dolor o debilidad muscular intensa", "orina oscura", "cansancio extremo"),
            "Valorar cambio a pravastatina o ezetimiba en coordinación con el equipo de trasplante/cardiología.",
            "FDA SPL Zocor §4·§7 · AEMPS CIMA §4.3", "prescriber", False,
            "Sustituir simvastatina por pravastatina o ezetimiba (menor interacción OATP1B1/CYP3A4).",
        ),
        (
            "nortriptyline", "linezolid", "major", "PD",
            ("Inhibición MAO reversible + tricíclico serotoninérgico/noradrenérgico (crisis serotoninérgica/HTA)",),
            "CONTRAINDICADO: Nortriptilina + Linezolid → síndrome serotoninérgico y crisis hipertensiva",
            "Evitar Nortriptilina durante el tratamiento con Linezolid (riesgo grave neurológico y de presión arterial)",
            "Linezolid actúa como inhibidor MAO y potencia intensamente la serotonina y noradrenalina de nortriptilina, con riesgo de fiebre alta, rigidez, agitación y subida brusca de presión.",
            "FDA SPL Zyvox §4·§7 / AEMPS CIMA Zyvoxid §4.3: evitar antidepresivos tricíclicos salvo monitorización hospitalaria estricta sin alternativa antibiótica.",
            ("fiebre alta o sudoración profusa", "temblor, rigidez o confusión", "subida brusca de presión arterial"),
            "Valorar antibiótico anti-Gram+ sin actividad IMAO (ej. vancomicina o daptomicina según foco/antibiograma).",
            "FDA SPL Zyvox §4·§7 · AEMPS CIMA", "prescriber", False,
            "Preferir antibiótico sin inhibición MAO cuando el paciente requiere nortriptilina.",
        ),
        (
            "duloxetine", "linezolid", "major", "PD",
            ("Inhibición MAO reversible + IRSN (riesgo vital de síndrome serotoninérgico — CONTRAINDICADO)",),
            "CONTRAINDICADO: Duloxetina + Linezolid → síndrome serotoninérgico grave",
            "NO combinar Duloxetina con Linezolid (riesgo grave de fiebre alta, rigidez y agitación)",
            "Linezolid bloquea la enzima MAO que degrada la serotonina y noradrenalina acumuladas por duloxetina, pudiendo desencadenar un síndrome serotoninérgico potencialmente mortal.",
            "FDA SPL Cymbalta §4·§7 / Zyvox §4·§7: contraindicación por riesgo grave de síndrome serotoninérgico y crisis hipertensiva.",
            ("fiebre o sudoración excesiva", "rigidez muscular, temblor o mioclonías", "agitación o confusión"),
            "Elegir antibiótico sin actividad IMAO (o seguimiento hospitalario estrecho con protocolo de lavado si no existe alternativa).",
            "FDA SPL Cymbalta §4·§7 · Zyvox §4·§7", "prescriber", False,
            "Valorar alternativa antibiótica sin efecto IMAO según cultivo y foco infeccioso.",
        ),
        (
            "mirtazapine", "linezolid", "major", "PD",
            ("Inhibición MAO reversible + antidepresivo serotoninérgico (riesgo de síndrome serotoninérgico)",),
            "CONTRAINDICADO: Mirtazapina + Linezolid → riesgo grave de síndrome serotoninérgico",
            "Evitar Mirtazapina junto a Linezolid (riesgo alto de toxicidad serotoninérgica)",
            "Linezolid posee actividad inhibidora de la MAO y al combinarse con mirtazapina eleva el riesgo de fiebre, confusión, rigidez y alteraciones hemodinámicas.",
            "FDA SPL Remeron §4·§7 / Zyvox §4·§7: evitar combinación con inhibidores MAO (incluido linezolid).",
            ("fiebre alta", "agitación, temblor o rigidez muscular", "taquicardia o sudoración intensa"),
            "Valorar alternativa antibiótica sin inhibición MAO según antibiograma.",
            "FDA SPL Remeron §4·§7 · Zyvox §4·§7", "prescriber", False,
            "Elegir antibiótico sin actividad IMAO para evitar riesgo serotoninérgico.",
        ),
        (
            "ivabradine", "diltiazem", "major", "PK+PD",
            ("Inhibición CYP3A4 (↑ ivabradina ~2–3×) + bradicardia sinusal aditiva — CONTRAINDICADO",),
            "CONTRAINDICADO: Ivabradina + Diltiazem → bradicardia severa y bloqueo cardíaco",
            "NO combinar Ivabradina (Procoralan) con Diltiazem (bajan peligrosamente los latidos del corazón)",
            "Diltiazem duplica o triplica los niveles de ivabradina y además frena directamente el pulso cardíaco, disparando el riesgo de bradicardia grave y desmayos.",
            "EMA EPAR Procoralan §4.3 / FDA SPL Corlanor §7: contraindicado con calcioantagonistas reductores de frecuencia cardíaca (diltiazem y verapamilo).",
            ("pulso muy lento (<50 lpm)", "mareo intenso, debilidad súbita o desmayo"),
            "Valorar calcioantagonista dihidropiridínico (ej. amlodipino) que no reduzca la frecuencia cardíaca ni inhiba CYP3A4.",
            "EMA EPAR Procoralan §4.3 · FDA SPL Corlanor", "prescriber", False,
            "Sustituir diltiazem por amlodipino o ajustar estrategia antianginosa/antihipertensiva con cardiología.",
        ),
        (
            "ivabradine", "verapamil", "major", "PK+PD",
            ("Inhibición CYP3A4 (↑ ivabradina ~2–3×) + bradicardia sinusal aditiva — CONTRAINDICADO",),
            "CONTRAINDICADO: Ivabradina + Verapamilo → bradicardia severa y síncope",
            "NO combinar Ivabradina (Procoralan) con Verapamilo (riesgo alto de pulso peligrosamente lento)",
            "Verapamilo frena la eliminación hepática de ivabradina y suma un efecto bradicardizante directo sobre el nodo sinusal.",
            "EMA EPAR Procoralan §4.3 / FDA SPL Corlanor §7: asociación estrictamente contraindicada.",
            ("pulso muy lento (<50 lpm)", "mareo severo o síncope"),
            "Reevaluar con cardiología sustitución de verapamilo por calcioantagonista dihidropiridínico (amlodipino) u otra alternativa.",
            "EMA EPAR Procoralan §4.3 · FDA SPL Corlanor", "prescriber", False,
            "Preferir amlodipino (no frena pulso ni inhibe CYP3A4) si se necesita calcioantagonista.",
        ),
        (
            "dronedarone", "amiodarone", "major", "PD",
            ("Duplicidad antiarrítmica clase III + prolongación aditiva QTc/bradicardia — CONTRAINDICADO",),
            "CONTRAINDICADO: Dronedarona + Amiodarona → riesgo grave de Torsades de Pointes y bradicardia",
            "JAMÁS combinar Dronedarona (Multaq) con Amiodarona (duplicidad antiarrítmica peligrosa)",
            "Dronedarona y amiodarona son antiarrítmicos estrechamente emparentados; usarlos juntos (o sin lavado adecuado) dispara el riesgo de arritmias ventriculares graves y bloqueo cardíaco.",
            "FDA SPL Multaq §4 / EMA EPAR Multaq §4.3: contraindicado con otros antiarrítmicos clase I o III prolongadores de QT.",
            ("palpitaciones rápidas o irregulares", "mareo súbito o desmayo", "pulso muy lento"),
            "Confirmar cuál es el único antiarrítmico vigente en cardiología y respetar periodo de lavado al cambiar.",
            "FDA SPL Multaq §4 · EMA EPAR §4.3", "prescriber", False,
            "Mantener únicamente un antiarrítmico bajo control cardiológico y ECG.",
        ),
        (
            "dronedarone", "sotalol", "major", "PD",
            ("Duplicidad antiarrítmica clase III + prolongación sinérgica QTc — CONTRAINDICADO",),
            "CONTRAINDICADO: Dronedarona + Sotalol → prolongación peligrosa de QTc y Torsades",
            "JAMÁS combinar Dronedarona (Multaq) con Sotalol (riesgo grave de arritmia cardíaca)",
            "Ambos medicamentos prolongan intensamente el intervalo QTc y frenan el pulso cardíaco; su combinación está contraindicada por alto riesgo de Torsades de Pointes.",
            "FDA SPL Multaq §4 / EMA EPAR Multaq §4.3: contraindicación absoluta con sotalol y otros antiarrítmicos clase III.",
            ("palpitaciones sostenidas", "desmayo o mareo severo", "pulso muy lento"),
            "Confirmar con cardiología el único antiarrítmico activo y vigilar ECG y potasio/magnesio.",
            "FDA SPL Multaq §4 · EMA EPAR §4.3", "prescriber", False,
            "Mantener un único antiarrítmico bajo supervisión cardiológica.",
        ),
    ]
    existing = {_pair_key(item.drug_a, item.drug_b) for item in CURATED_DDIS}
    for (a, b, sev, mech, pathways, title, p_title, p_sum, clin, red_flags, mgmt, src, owner, spacing, alt_es) in specs:
        key = _pair_key(a, b)
        entry = CuratedDdi(
            drug_a=a,
            drug_b=b,
            severity=sev,
            mechanism_type=mech,
            shared_pathways=pathways,
            title_es=title,
            patient_title_es=p_title,
            patient_summary_es=p_sum,
            clinical_detail_es=clin,
            red_flag_symptoms_es=red_flags,
            management_es=mgmt,
            source=src,
            resolution_owner=owner,
            spacing_solvable=spacing,
            alternative_discussion_es=alt_es,
        )
        if key in existing:
            # Upgrade existing moderate entry to major while avoiding duplicates
            CURATED_DDIS[:] = [d for d in CURATED_DDIS if _pair_key(d.drug_a, d.drug_b) != key]
        CURATED_DDIS.append(entry)
        existing.add(key)


def _apply_registered_waves_ddi() -> None:
    from app.data.wave_registry import apply_waves_to_ddis

    apply_waves_to_ddis(CURATED_DDIS, CuratedDdi, _pair_key)


_apply_v105_ddi_expansion()
_apply_v110_ddi_expansion()
_apply_v120_ddi_expansion()
_apply_v230_supplements_ddi_expansion()
_apply_v260_youth_ddi_expansion()
_apply_v282_clinical_safety_ddis()
_apply_v290_ddi_expansion()
def _apply_v2250_graph_gap_ddis() -> None:
    """Cure clinically documented peripheral-node DDI gaps surfaced by the v2.25.0 Multilayer Graph Audit.
    Note: Methotrexate + Folic Acid is intentionally modeled as a protective synergy (`synergy_mtx_folate`)
    in regimen_coherence + schedule spacing guardrails rather than an alarming DDI card."""
    CURATED_DDIS.extend(
        [
            CuratedDdi(
                drug_a="folic acid",
                drug_b="phenytoin",
                severity="moderate",
                mechanism_type="PK",
                shared_pathways=("Folate cofactor / CYP2C9"),
                title_es="Descenso de niveles de fenitoína al iniciar dosis altas de ácido fólico",
                patient_title_es="El ácido fólico en dosis altas puede bajar el efecto de la fenitoína",
                patient_summary_es=(
                    "La fenitoína puede bajar tus reservas de ácido fólico, pero empezar suplementos en dosis altas "
                    "sin ajuste puede acelerar la eliminación de la fenitoína y facilitar crisis convulsivas."
                ),
                clinical_detail_es=(
                    "El folato actúa como cofactor en el metabolismo de fenitoína; suplementaciones ≥1–5 mg/día pueden reducir "
                    "concentraciones séricas de fenitoína entre 15–50 %, precipitando pérdida de control comicial."
                ),
                red_flag_symptoms_es=("reaparición o aumento de convulsiones", "auras o episodios de desconexión"),
                management_es="No iniciar ni suspender ácido fólico en dosis terapéuticas sin avisar a neurología; monitorizar niveles plasmáticos de fenitoína si se ajusta.",
                source="FDA Drug Label / AEMPS SmPC",
                resolution_owner="prescriber",
                monitoring_labs_es=("Niveles séricos de fenitoína (valle)",),
            ),
            CuratedDdi(
                drug_a="folic acid",
                drug_b="phenobarbital",
                severity="moderate",
                mechanism_type="PK",
                shared_pathways=("Folate cofactor / Hepatic metabolism"),
                title_es="Interacción bidireccional fenobarbital ↔ ácido fólico",
                patient_title_es="El ácido fólico en dosis altas puede modificar el nivel de fenobarbital",
                patient_summary_es=(
                    "El uso prolongado de fenobarbital puede bajar el ácido fólico, pero iniciar dosis altas de ácido fólico "
                    "sin control médico puede reducir ligeramente la concentración de fenobarbital."
                ),
                clinical_detail_es=(
                    "La suplementación con folato puede incrementar el aclaramiento metabólico del fenobarbital en algunos pacientes; "
                    "conviene mantener una dosis estable supervisada."
                ),
                red_flag_symptoms_es=("aumento de frecuencia de crisis",),
                management_es="Mantener una pauta estable acordada con neurología y vigilar control clínico si se inicia o modifica el suplemento.",
                source="FDA Drug Label / AEMPS SmPC",
                resolution_owner="prescriber",
                monitoring_labs_es=("Niveles de fenobarbital si cambia el control clínico",),
            ),
            CuratedDdi(
                drug_a="garlic extract",
                drug_b="warfarin",
                severity="moderate",
                mechanism_type="PD",
                shared_pathways=("Platelet aggregation", "Hemostasis"),
                title_es="Riesgo aumentado de sangrado por efecto antiagregante del ajo concentrado con warfarina",
                patient_title_es="El suplemento de ajo concentrado puede aumentar el riesgo de sangrado con warfarina",
                patient_summary_es=(
                    "El ajo en cápsulas o extracto concentrado (a diferencia del ajo usado normalmente para cocinar) "
                    "afina la sangre y sumado a warfarina puede favorecer moretones o sangrados."
                ),
                clinical_detail_es=(
                    "Los extractos concentrados de Allium sativum (alicina/ajoeno) inhiben la agregación plaquetaria "
                    "y pueden potenciar el riesgo hemorrágico en pacientes anticoagulados con antagonistas de vitamina K."
                ),
                red_flag_symptoms_es=("sangrado de encías o nariz que no cede", "moretones grandes sin golpe", "heces negras o con sangre", "orina rojiza"),
                management_es="Evitar suplementos concentrados de ajo mientras tomes warfarina o consultar antes de iniciar/suspender y vigilar INR.",
                source="FDA / NIH ODS / AEMPS SmPC",
                resolution_owner="pharmacist",
                monitoring_labs_es=("INR si hubo consumo reciente o suspensión",),
            ),
            CuratedDdi(
                drug_a="garlic extract",
                drug_b="acenocoumarol",
                severity="moderate",
                mechanism_type="PD",
                shared_pathways=("Platelet aggregation", "Hemostasis"),
                title_es="Riesgo aumentado de sangrado por ajo concentrado con acenocumarol",
                patient_title_es="El suplemento de ajo concentrado puede sumar riesgo de sangrado con acenocumarol",
                patient_summary_es=(
                    "Las cápsulas o extractos concentrados de ajo tienen efecto antiagregante y, junto a acenocumarol, "
                    "pueden aumentar el riesgo de hematomas o hemorragias."
                ),
                clinical_detail_es=(
                    "Inhibición plaquetaria aditiva por compuestos organosulfurados de extractos concentrados de ajo sobre anticoagulación con AVK."
                ),
                red_flag_symptoms_es=("sangrado inusual", "moretones extensos", "heces oscuras"),
                management_es="Evitar suplementos concentrados de ajo (el ajo culinario en comida habitual no suele ser problema) y vigilar INR ante cambios.",
                source="AEMPS SmPC / NIH ODS",
                resolution_owner="pharmacist",
                monitoring_labs_es=("INR",),
            ),
            CuratedDdi(
                drug_a="garlic extract",
                drug_b="clopidogrel",
                severity="moderate",
                mechanism_type="PD",
                shared_pathways=("Platelet aggregation",),
                title_es="Efecto antiagregante aditivo entre extracto concentrado de ajo y clopidogrel",
                patient_title_es="El suplemento de ajo concentrado suma efecto antiagregante al clopidogrel",
                patient_summary_es=(
                    "Tanto el clopidogrel como los suplementos concentrados de ajo reducen la agregación de las plaquetas; "
                    "combinarlos puede aumentar la aparición de moretones o sangrados."
                ),
                clinical_detail_es=(
                    "Sumación farmacodinámica antiplaquetaria (inhibición P2Y12 + inhibición de tromboxano/agregación por extracto concentrado de ajo)."
                ),
                red_flag_symptoms_es=("moretones frecuentes sin golpe", "sangrado nasal o gingival prolongado", "sangre en heces u orina"),
                management_es="Evitar suplementos concentrados de ajo (en especial antes de cirugías o procedimientos dentales) o consultarlo en farmacia/medicina.",
                source="NIH ODS / FDA Label",
                resolution_owner="pharmacist",
            ),
            CuratedDdi(
                drug_a="cranberry",
                drug_b="warfarin",
                severity="moderate",
                mechanism_type="PK+PD",
                shared_pathways=("CYP2C9 (possible)", "INR modulation"),
                title_es="Posible elevación del INR con extracto concentrado de arándano rojo y warfarina",
                patient_title_es="El arándano rojo concentrado puede descontrolar el INR con warfarina",
                patient_summary_es=(
                    "En dosis altas o cápsulas concentradas, el arándano rojo se ha asociado en reportes clínicos "
                    "a subidas del INR y mayor riesgo de sangrado en personas que toman warfarina."
                ),
                clinical_detail_es=(
                    "Reportes de farmacovigilancia (MHRA/FDA/AEMPS) describen elevación de INR con extractos concentrados o grandes volúmenes de jugo de arándano rojo."
                ),
                red_flag_symptoms_es=("sangrado inusual", "moretones nuevos", "orina rosada o heces negras"),
                management_es="Evitar cápsulas concentradas de arándano rojo durante el tratamiento con warfarina o controlar el INR si se inicia o suspende.",
                source="FDA Drug Label / AEMPS / MHRA",
                resolution_owner="pharmacist",
                monitoring_labs_es=("INR",),
            ),
            CuratedDdi(
                drug_a="cranberry",
                drug_b="acenocoumarol",
                severity="moderate",
                mechanism_type="PK+PD",
                shared_pathways=("CYP2C9 (possible)", "INR modulation"),
                title_es="Posible potenciación del efecto anticoagulante de acenocumarol con arándano rojo concentrado",
                patient_title_es="El arándano rojo concentrado puede elevar el INR con acenocumarol",
                patient_summary_es=(
                    "Los suplementos concentrados de arándano rojo pueden alterar el control del acenocumarol y favorecer sangrados."
                ),
                clinical_detail_es=(
                    "Potenciación potencial del efecto AVK descrita en fichas técnicas europeas de acenocumarol/warfarina."
                ),
                red_flag_symptoms_es=("sangrado de encías o nariz", "moretones espontáneos"),
                management_es="Evitar extractos concentrados de arándano rojo mientras tomes acenocumarol o realizar control de INR.",
                source="AEMPS SmPC / EMA",
                resolution_owner="pharmacist",
                monitoring_labs_es=("INR",),
            ),
            CuratedDdi(
                drug_a="green tea extract",
                drug_b="nadolol",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("OATP1A2 intestinal",),
                title_es="Bloqueo de absorción de nadolol por catequinas del té verde (EGCG) vía OATP1A2",
                patient_title_es="El extracto de té verde puede impedir que el nadolol se absorba y pierda su efecto",
                patient_summary_es=(
                    "Las catequinas concentradas del té verde (EGCG) bloquean el transportador intestinal que absorbe el nadolol, "
                    "reduciendo drásticamente la cantidad de medicamento que llega a la sangre."
                ),
                clinical_detail_es=(
                    "Estudios farmacocinéticos clínicos demostraron que el té verde/EGCG inhibe OATP1A2 intestinal y reduce el AUC de nadolol hasta en ~85 %, "
                    "atenuando su efecto antihipertensivo y antiarrítmico."
                ),
                red_flag_symptoms_es=("subida de presión arterial", "palpitaciones o pulso acelerado"),
                management_es="Evitar extractos concentrados de té verde (EGCG) mientras tomes nadolol y consultar con tu médico si notas pérdida de control.",
                source="NIH ODS / Clinical PK Literature (OATP1A2)",
                resolution_owner="pharmacist",
            ),
            CuratedDdi(
                drug_a="green tea extract",
                drug_b="atorvastatin",
                severity="moderate",
                mechanism_type="PK+PD",
                shared_pathways=("OATP1B1 / OATP1B3", "Hepatic safety"),
                title_es="Interferencia en transportadores OATP y riesgo hepático aditivo con extracto concentrado de té verde (EGCG)",
                patient_title_es="El extracto concentrado de té verde puede interferir con la atorvastatina y sobrecargar el hígado",
                patient_summary_es=(
                    "Los suplementos concentrados de té verde (cápsulas «quemagrasa» con EGCG alto) pueden alterar la absorción "
                    "de la atorvastatina y sumar estrés hepático, sobre todo si se toman en ayunas."
                ),
                clinical_detail_es=(
                    "Dosis altas de EGCG (≥800 mg/día, alerta EFSA) se asocian a elevación de transaminasas e inhibición de OATP1B1/1B3; "
                    "junto a estatinas incrementa la vigilancia de función hepática y mialgias."
                ),
                red_flag_symptoms_es=("color amarillento en piel u ojos", "orina oscura", "dolor abdominal superior derecho", "dolor muscular intenso"),
                management_es="Evitar suplementos concentrados de EGCG junto a estatinas (el té verde en infusión moderada tiene mucho menos riesgo) y revisar transaminasas si hubo consumo alto.",
                source="EFSA Safety Opinion / NIH LiverTox / AEMPS",
                resolution_owner="pharmacist",
                monitoring_labs_es=("Transaminasas (ALT/AST) si consumo concentrado o síntomas",),
            ),
            CuratedDdi(
                drug_a="hydroxocobalamin",
                drug_b="metformin",
                severity="minor",
                mechanism_type="PK",
                shared_pathways=("Ileal vitamin B12 absorption",),
                title_es="Uso complementario: metformina crónica reduce absorción de B12; hidroxocobalamina corrige el déficit",
                patient_title_es="La metformina a largo plazo puede bajar la vitamina B12 (esta combinación suele ser protectora)",
                patient_summary_es=(
                    "Tomar metformina durante años puede disminuir gradualmente la vitamina B12; la hidroxocobalamina "
                    "se utiliza precisamente para reponerla y evitar hormigueos o anemia."
                ),
                clinical_detail_es=(
                    "La metformina interfiere con la absorción ileal calcio-dependiente del complejo factor intrínseco-B12 (alerta MHRA/ADA); "
                    "la reposición con hidroxocobalamina parenteral u oral a dosis altas es compatible y frecuentemente intencional."
                ),
                red_flag_symptoms_es=("hormigueo en manos o pies", "cansancio persistente o palidez"),
                management_es="Combinación segura y habitualmente intencional; confirmar periódicamente niveles de vitamina B12 con tu médico.",
                source="ADA Standards of Care / MHRA / AEMPS SmPC",
                resolution_owner="shared",
                is_often_intentional=True,
                monitoring_labs_es=("Vitamina B12 sérica anual en uso crónico de metformina",),
            ),
        ]
    )


def _apply_v2361_pascal200_ddis() -> None:
    """High-impact clinical DDIs uncovered by the Pascal-200 adversarial benchmark (v2.36.1 · 100% Clean-Room)."""
    CURATED_DDIS.extend(
        [
            CuratedDdi(
                drug_a="imipenem",
                drug_b="valproic acid",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("Acylpeptide hydrolase (APEH) inhibition", "Valproate glucuronide hydrolysis"),
                title_es="Imipenem/Cilastatina desploma niveles de Ácido valproico (>60–80 %) con alto riesgo de estatus epiléptico",
                patient_title_es="Imipenem puede anular el efecto del ácido valproico y provocar convulsiones graves",
                patient_summary_es="El antibiótico imipenem hace caer rápidamente los niveles de ácido valproico en sangre; el equipo médico debe coordinar un anticonvulsivante alternativo.",
                clinical_detail_es=(
                    "Los carbapenémicos (imipenem, meropenem, ertapenem) inhiben la acilpéptido hidrolasa hepática y reducen >60–80 % la concentración sérica de valproato "
                    "en 24–48 h; el efecto persiste 7–14 días tras suspender el carbapenémico. En bacteriemia BLEE/choque séptico (ensayo MERINO), conservar el carbapenémico "
                    "y realizar puente antiepiléptico a levetiracetam o lacosamida."
                ),
                red_flag_symptoms_es=("convulsiones", "estatus epiléptico", "confusión aguda"),
                management_es=(
                    "Evitar coadministración. En infección grave/BLEE (MERINO) mantener el carbapenémico y cambiar/añadir puente con Levetiracetam o Lacosamida; "
                    "no intentar compensar subiendo valproato (la caída persiste 7–14 días post-carbapenémico)."
                ),
                source="FDA Valproate & Primaxin SPL · AEMPS CIMA · Ensayo MERINO (JAMA)",
                resolution_owner="prescriber",
                monitoring_labs_es=("Valproemia seriada si se mantiene", "Control clínico/EEG de crisis"),
            ),
            CuratedDdi(
                drug_a="carvedilol",
                drug_b="verapamil",
                severity="major",
                mechanism_type="PD",
                shared_pathways=("AV node conduction (sinus/AV block)", "Negative cardiac inotropy (HFrEF Class III harm)", "CYP3A4 / P-gp"),
                title_es="Carvedilol + Verapamilo: alto riesgo de bloqueo AV severo, bradicardia y descompensación de IC-FEr",
                patient_title_es="Combinar carvedilol con verapamilo puede frenar demasiado el corazón o empeorar la insuficiencia cardíaca",
                patient_summary_es="Ambos medicamentos enlentecen el ritmo cardíaco y reducen la fuerza de bombeo; juntos pueden causar mareo extremo, síncope o falta de aire.",
                clinical_detail_es=(
                    "La asociación betabloqueador + calcioantagonista no dihidropiridínico (verapamilo/diltiazem) suma efecto cronotrópico, dromotrópico e inotrópico negativo "
                    "(riesgo de bloqueo AV completo, bradicardia grave e hipotensión). En IC-FEr, verapamilo es recomendación Clase III (daño) en guías ESC/AHA."
                ),
                red_flag_symptoms_es=("mareo intenso o desmayo", "pulso muy lento (<50 lpm)", "falta de aire o hinchazón de piernas"),
                management_es=(
                    "Evitar verapamilo junto a carvedilol (especialmente en IC-FEr). Valorar sustitución de verapamilo por calcioantagonista dihidropiridínico seguro "
                    "(amlodipino) o estrategia de control de frecuencia compatible (digoxina/amiodarona según indicación)."
                ),
                source="ESC Heart Failure 2023 · AHA/ACC HF · FDA Coreg & Verapamil SPL",
                resolution_owner="prescriber",
                monitoring_labs_es=("ECG (PR, FC)", "Presión arterial y signos de congestión"),
            ),
            CuratedDdi(
                drug_a="methotrexate",
                drug_b="amoxicillin",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("Renal OAT3 tubular secretion competition",),
                title_es="Amoxicilina reduce la eliminación renal de Metotrexato (riesgo de mielosupresión y mucositis)",
                patient_title_es="La amoxicilina puede hacer que el metotrexato se acumule y cause toxicidad",
                patient_summary_es="Las penicilinas como amoxicilina pueden frenar la salida de metotrexato por el riñón; conviene consultar si requiere pausa breve, controles o antibiótico alternativo.",
                clinical_detail_es=(
                    "Las penicilinas (amoxicilina, ampicilina, piperacilina) compiten por la secreción tubular renal vía OAT1/OAT3, elevando el AUC de metotrexato "
                    "con riesgo de pancitopenia, mucositis y nefrotoxicidad (mayor en ERC o dosis altas). Valorar antibiótico sin choque OAT3 (azitromicina, clindamicina, doxiciclina) "
                    "o vigilancia estrecha con hemograma y creatinina."
                ),
                red_flag_symptoms_es=("llagas en la boca", "fiebre o escalofríos", "moretones o sangrado inusual", "cansancio extremo"),
                management_es=(
                    "Valorar antibiótico alternativo sin inhibición tubular de metotrexato (azitromicina, clindamicina o doxiciclina según foco); "
                    "si es imprescindible usar amoxicilina, vigilar hemograma, creatinina y signos de toxicidad mucosa (valorar pausa temporal semanal de MTX según criterio reumatológico)."
                ),
                source="FDA Methotrexate SPL §7 · AEMPS CIMA · ACR / EULAR",
                resolution_owner="prescriber",
                monitoring_labs_es=("Hemograma completo (CBC/RAN)", "Creatinina sérica / TFGe"),
            ),
            CuratedDdi(
                drug_a="levodopa",
                drug_b="haloperidol",
                severity="major",
                mechanism_type="PD",
                shared_pathways=("Central D2 dopaminergic receptor antagonism",),
                title_es="Haloperidol antagoniza directamente a Levodopa (empeoramiento grave de Parkinson / acinesia)",
                patient_title_es="Haloperidol bloquea el efecto de levodopa y puede empeorar gravemente la rigidez o el temblor",
                patient_summary_es="En enfermedad de Parkinson, los antipsicóticos típicos como haloperidol bloquean la dopamina y pueden desencadenar rigidez severa o inmovilidad.",
                clinical_detail_es=(
                    "Haloperidol ejerce un bloqueo potente de receptores D2 nigroestriatales que antagoniza la terapia dopaminérgica con levodopa, "
                    "precipitando crisis acinética, rigidez severa, disfagia o síndrome neuroléptico maligno. Guías NICE NG71 / MDS-ES recomiendan evitar antipsicóticos típicos "
                    "y preferir quetiapina a baja dosis, clozapina (con monitoreo hematológico) o pimavanserina."
                ),
                red_flag_symptoms_es=("rigidez muscular extrema", "incapacidad repentina para caminar o tragar", "fiebre con confusión"),
                management_es=(
                    "Evitar haloperidol en enfermedad de Parkinson tratada con levodopa. Valorar sustitución por Quetiapina (baja dosis), Clozapina (con hemograma) "
                    "o Pimavanserina según guías MDS-ES / NICE NG71."
                ),
                source="NICE NG71 Parkinson's Disease · MDS-ES Guidelines · FDA Haldol & Sinemet SPL",
                resolution_owner="prescriber",
                monitoring_labs_es=("Evaluación motora extrapiramidal", "ECG QTc si se usa antipsicótico alternativo"),
            ),
            CuratedDdi(
                drug_a="glimepiride",
                drug_b="clarithromycin",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("P-gp / OATP / CYP hepatic clearance", "Additive hypoglycemia risk"),
                title_es="Claritromicina potencia la hipoglucemia grave por Glimepirida (especialmente en adultos mayores)",
                patient_title_es="Claritromicina junto a glimepirida puede provocar bajadas graves de azúcar en sangre",
                patient_summary_es="Esta combinación aumenta el riesgo de hipoglucemia intensa y prolongada; conviene valorar otro antibiótico o reforzar el control de glucosa.",
                clinical_detail_es=(
                    "Claritromicina inhibe transportadores P-gp/OATP y vías metabólicas que elevan la exposición sistémica de sulfonilureas (glimepirida/glibenclamida), "
                    "con múltiples reportes de hipoglucemia severa hospitalaria en adultos mayores y ERC. Preferir azitromicina, amoxicilina o doxiciclina según foco, "
                    "o considerar transición de sulfonilurea a linagliptina/sitagliptina."
                ),
                red_flag_symptoms_es=("sudoración fría", "temblor o confusión súbita", "mareo o pérdida de conciencia"),
                management_es=(
                    "Preferir antibiótico alternativo sin inhibición P-gp/CYP (azitromicina, amoxicilina o doxiciclina) o valorar cambio de glimepirida a iDPP-4 "
                    "(linagliptina/sitagliptina) con monitoreo estrecho de glucemia capilar."
                ),
                source="FDA Clarithromycin SPL §7 · AEMPS CIMA · JAMA Intern Med Sulfonylurea-Macrolide Cohort",
                resolution_owner="prescriber",
                monitoring_labs_es=("Glucemia capilar frecuente durante el ciclo antibiótico",),
            ),
            CuratedDdi(
                drug_a="levothyroxine",
                drug_b="carbamazepine",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("Hepatic UGT / CYP3A4 enzyme induction (accelerated T4 clearance)",),
                title_es="Carbamazepina acelera el metabolismo de Levotiroxina (riesgo de hipotiroidismo / TSH elevada)",
                patient_title_es="Carbamazepina puede disminuir el efecto de la levotiroxina y descontrolar la tiroides",
                patient_summary_es="Carbamazepina hace que el hígado elimine más rápido la levotiroxina; suele requerir control de TSH y ajuste de dosis o antiepiléptico no inductor.",
                clinical_detail_es=(
                    "Carbamazepina induce glucuronidación hepática (UGT) y deiodinación de T4, reduciendo las concentraciones de tiroxina libre y elevando TSH. "
                    "Valorar antiepiléptico no inductor (levetiracetam o lacosamida) si está indicado, o monitorizar TSH/T4 libre a las 4–6 semanas para ajustar dosis de levotiroxina."
                ),
                red_flag_symptoms_es=("cansancio marcado", "intolerancia al frío", "aumento de peso o bradicardia"),
                management_es=(
                    "Controlar TSH y T4 libre a las 4–6 semanas tras iniciar o retirar carbamazepina y ajustar levotiroxina; en epilepsia valorar alternativa no inductora "
                    "(levetiracetam o lacosamida)."
                ),
                source="FDA Synthroid & Tegretol SPL §7 · ATA Hypothyroidism Guidelines · AEMPS CIMA",
                resolution_owner="prescriber",
                monitoring_labs_es=("TSH y T4 libre a las 4–6 semanas",),
            ),
            CuratedDdi(
                drug_a="alendronate",
                drug_b="naproxen",
                severity="major",
                mechanism_type="PD",
                shared_pathways=("Additive gastroesophageal mucosal injury & GI ulceration/bleeding",),
                title_es="Alendronato + Naproxeno: riesgo aditivo elevado de úlcera gastroesofágica y hemorragia digestiva",
                patient_title_es="Alendronato junto a naproxeno aumenta de forma importante el riesgo de irritación y úlcera gástrica",
                patient_summary_es="Tanto los bifosfonatos orales como los AINEs irritan la mucosa del esófago y estómago; conviene valorar un analgésico más seguro o alternativa parenteral en osteoporosis.",
                clinical_detail_es=(
                    "La coadministración de alendronato oral con AINEs sistémicos (naproxeno/ibuprofeno) potencia el daño tópico esofágico y gástrico con mayor riesgo de úlcera y HDA "
                    "(especialmente en ERC o antecedente erosivo). Preferir paracetamol para el dolor y valorar denosumab/zoledronato si existe intolerancia GI o ERC."
                ),
                red_flag_symptoms_es=("dolor al tragar o ardor retroesternal intenso", "dolor abdominal fuerte", "heces negras o vómito con sangre"),
                management_es=(
                    "Evitar AINEs crónicos junto a bifosfonatos orales: sustituir naproxeno por Paracetamol (o terapia tópica) y, si coexiste ERC o esofagitis grave, "
                    "valorar Denosumab con especialista y mantener gastroprotección con Pantoprazol si corresponde."
                ),
                source="FDA Fosamax SPL §7 · AEMPS CIMA · Endocrine Society Osteoporosis Guidelines",
                resolution_owner="prescriber",
                monitoring_labs_es=("Signos de alarma GI / hemoglobina si uso prolongado",),
            ),
            CuratedDdi(
                drug_a="ibrutinib",
                drug_b="rivaroxaban",
                severity="major",
                mechanism_type="PD",
                shared_pathways=("BTK-mediated platelet dysfunction + Factor Xa inhibition", "P-gp inhibition"),
                title_es="Ibrutinib + Rivaroxabán: alto riesgo de hemorragia mayor (disfunción plaquetaria + anticoagulación)",
                patient_title_es="Combinar ibrutinib con rivaroxabán eleva de forma importante el riesgo de sangrado",
                patient_summary_es="Ibrutinib altera la función plaquetaria y al sumarse con rivaroxabán aumenta el riesgo de hemorragia grave; requiere vigilancia estrecha o alternativa anticoagulante coordinada.",
                clinical_detail_es=(
                    "Ibrutinib inhibe la agregación plaquetaria dependiente de BTK/colágeno y ejerce inhibición sobre P-gp, incrementando significativamente el riesgo de hemorragia mayor "
                    "con anticoagulantes orales directos (rivaroxabán). En CAT (trombosis asociada a cáncer), guías ASCO/ESMO/ITAC recomiendan balance hematológico estrecho, "
                    "valorar HBPM (enoxaparina) o apixabán según perfil hemorrágico y evitar AINEs/antiagregantes adicionales."
                ),
                red_flag_symptoms_es=("sangrado nasal o gingival persistente", "heces negras o sangre en orina", "hematomas extensos o cefalea intensa"),
                management_es=(
                    "Evaluar con hematología/oncología: considerar transición a HBPM (enoxaparina) o apixabán según riesgo hemorrágico y perfil renal, "
                    "mantener recuento plaquetario >50.000/µL y evitar cualquier AINE o antiagregante añadido."
                ),
                source="FDA Imbruvica SPL §5/§7 · ASCO/ESMO/ITAC CAT Guidelines · AEMPS CIMA",
                resolution_owner="prescriber",
                monitoring_labs_es=("Hemograma completo (Hb y plaquetas)", "Signos clínicos de sangrado"),
            ),
            CuratedDdi(
                drug_a="ibrutinib",
                drug_b="apixaban",
                severity="major",
                mechanism_type="PD",
                shared_pathways=("BTK-mediated platelet dysfunction + Factor Xa inhibition", "CYP3A4 / P-gp"),
                title_es="Ibrutinib + Apixabán: riesgo elevado de sangrado mayor (monitoreo hematológico prioritario)",
                patient_title_es="Ibrutinib junto a apixabán aumenta el riesgo de sangrado y requiere vigilancia médica estrecha",
                patient_summary_es="La combinación de ibrutinib con apixabán suma efecto anticoagulante y antiplaquetario; mantener control estrecho de hemograma y señales de sangrado.",
                clinical_detail_es=(
                    "Ibrutinib induce disfunción plaquetaria (inhibición BTK/Tec) que potencia el sangrado con apixabán; aunque apixabán o enoxaparina suelen preferirse frente a warfarina "
                    "en trombosis asociada a cáncer, la combinación exige vigilancia estrecha de hemoglobina y plaquetas."
                ),
                red_flag_symptoms_es=("sangrado persistente", "hematomas extensos", "orina rojiza o heces negras"),
                management_es=(
                    "Confirmar balance trombótico/hemorrágico con hematología, vigilar Hb/plaquetas, valorar HBPM (enoxaparina) si trombocitopenia o sangrado GI y evitar AINEs."
                ),
                source="FDA Imbruvica SPL · ASCO/ESMO/ITAC CAT Guidelines",
                resolution_owner="prescriber",
                monitoring_labs_es=("Hemograma completo (Hb y plaquetas)",),
            ),
            CuratedDdi(
                drug_a="febuxostat",
                drug_b="mercaptopurine",
                severity="major",
                mechanism_type="PK",
                shared_pathways=("Inhibición de Xantina Oxidasa (acumulación tóxica de 6-mercaptopurina)",),
                title_es="Febuxostat + 6-Mercaptopurina: CONTRAINDICACIÓN ABSOLUTA (aplasia medular letal)",
                patient_title_es="Contraindicación absoluta: Febuxostat junto a Mercaptopurina causa toxicidad grave en sangre",
                patient_summary_es="Febuxostat bloquea la enzima que elimina la 6-mercaptopurina y multiplica varias veces su toxicidad sobre la médula ósea. Nunca sustituir alopurinol por febuxostat si tomas mercaptopurina.",
                clinical_detail_es=(
                    "FDA Boxed Warning / EMA EPAR Uloric®/Adenuric®: la coadministración de febuxostat con 6-mercaptopurina está CONTRAINDICADA "
                    "por inhibición potente de la xantina oxidasa, produciendo aumento drástico de metabolitos tioguanínicos y mielosupresión/pancitopenia potencialmente fatal. "
                    "Nunca reemplazar alopurinol por febuxostat en pacientes en tratamiento con tiopurinas (6-MP o azatioprina)."
                ),
                red_flag_symptoms_es=("fiebre o escalofríos", "hematomas o sangrados inusuales", "úlceras bucales o debilidad extrema"),
                management_es=(
                    "CONTRAINDICADO (FDA/EMA): evitar febuxostat junto a 6-mercaptopurina. Coordinar de inmediato con hematología/oncología "
                    "(valorar rasburicasa en síndrome de lisis tumoral aguda o alternativas hipouricemiantes no inhibidoras de XO según indicación)."
                ),
                source="FDA Uloric & Purinethol SPL §4/§7 · EMA EPAR Adenuric · ACR Gout Guidelines",
                resolution_owner="prescriber",
                monitoring_labs_es=("Hemograma completo urgente (neutrófilos/plaquetas)", "Ácido úrico sérico"),
            ),
        ]
    )


_apply_v2100_ddi_expansion()
_apply_v2110_ddi_expansion()
_apply_v2111_symmetry_ddis()
_apply_registered_waves_ddi()
_apply_v2250_graph_gap_ddis()
_apply_v2361_pascal200_ddis()

# Canonical deduplication: guarantees 1:1 parity between CURATED_DDIS and CURATED_DDI_MAP (latest pack wins)
CURATED_DDI_MAP: dict[tuple[str, str], CuratedDdi] = {
    _pair_key(item.drug_a, item.drug_b): item for item in CURATED_DDIS
}
CURATED_DDIS[:] = list(CURATED_DDI_MAP.values())


def find_curated_ddi(drug_a_en: str, drug_b_en: str) -> CuratedDdi | None:
    return CURATED_DDI_MAP.get(_pair_key(drug_a_en, drug_b_en))


_SEV_RANK = {"major": 3, "moderate": 2, "minor": 1}


def ingest_ddinter_csvs(csv_dir: Path | None = None) -> int:
    """Import DDInter 2.0 ATC CSVs into SQLite safely: preserves drug↔ID pairing, keeps max severity, skips unchanged files."""
    directory = csv_dir or settings.ddinter_csv_dir
    if not directory.exists():
        return 0
    csv_files = sorted(directory.glob("*.csv"))
    if not csv_files:
        return 0

    # Checksum fingerprint to skip redundant re-ingestion on every boot
    sig = hashlib.sha256(
        "|".join(f"{f.name}:{f.stat().st_size}:{int(f.stat().st_mtime)}" for f in csv_files).encode("utf-8")
    ).hexdigest()
    prev_sig = cache_get("ddinter:ingest_signature")
    if prev_sig == sig:
        return 0

    best_pairs: dict[tuple[str, str], tuple[str, str, str]] = {}
    for csv_file in csv_files:
        with csv_file.open("r", encoding="utf-8", errors="ignore", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                drug_a = (row.get("Drug_A") or "").strip().lower()
                drug_b = (row.get("Drug_B") or "").strip().lower()
                level = (row.get("Level") or "Unknown").strip().lower()
                if not drug_a or not drug_b or level not in _SEV_RANK:
                    continue
                id_a = (row.get("DDInterID_A") or "").strip()
                id_b = (row.get("DDInterID_B") or "").strip()
                # Keep (name, id) tuples paired before sorting!
                (first_name, first_id), (second_name, second_id) = sorted(
                    [(drug_a, id_a), (drug_b, id_b)], key=lambda t: t[0]
                )
                key = (first_name, second_name)
                existing = best_pairs.get(key)
                if not existing or _SEV_RANK[level] > _SEV_RANK[existing[0]]:
                    best_pairs[key] = (level, first_id, second_id)

    if not best_pairs:
        return 0

    rows = [(k[0], k[1], v[0], v[1], v[2]) for k, v in best_pairs.items()]
    with closing(_connect()) as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO ddinter_pairs VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()

    cache_set("ddinter:ingest_signature", "ddinter", sig, ttl_seconds=60 * 60 * 24 * 365)
    logger.info("Ingested %d deduplicated DDInter pairs from %d CSV files", len(rows), len(csv_files))
    return len(rows)
