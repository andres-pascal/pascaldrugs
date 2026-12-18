"""Clean-Room 24-Gene PGx Confirmation Matrix, Qualitative Certainty Evaluator & Global Case Data Confidence.

GOVERNANCE & REGULATORY LOCK (v2.23.0 · 100% Clean-Room Commercial · 0% PHI · Strictly No-SaMD / Non-IVDR Class C):
- Derived exclusively from public-domain CPIC (CC0 1.0), AMP PGx Testing Recommendations (Tier 1/2),
  FDA Table of Pharmacogenetic Associations / DailyMed SPL (US Public Domain), AEMPS Biomarcadores
  (MUH 16/2024 · RISP) & SNS C-GEN (Spain).
- NEVER emits individual numerical diagnostic probabilities, PPV/NPV percentages, composite scores,
  or imperative test-ordering commands. Uses strictly qualitative certainty bands based on source origin,
  analytical coverage, and categorical technical modifiers.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.data.pgx_diplotype_tables import normalize_pgx_gene
from app.schemas import (
    DataConfidenceAssessment,
    DrugPosologyReference,
    DrugVigilanceSummary,
    GlobalConfidenceBand,
    GlobalPgxProfileStatus,
    KnownGenotypeInput,
    MissingContextCue,
    NormalizedDrug,
    PatientProfileInput,
    PgxAssayModality,
    PgxCertaintyBand,
    PgxConfidenceProfile,
    PgxFinding,
    PgxPatientThreeQuestions,
    PgxTestingGuidanceCode,
    SourceHealthItem,
)


@dataclass(frozen=True)
class GeneConfirmationSpec:
    gene: str
    targeted_test_name_es: str
    targeted_test_rationale_es: str
    typical_tat_es: str
    wgs_comparison_verdict_es: str
    patient_targeted_vs_wgs_es: str
    blind_modalities: tuple[str, ...] = ()
    common_snp_moderate_on_dtc: bool = False
    supports_clinical_biomarker_sufficiency: bool = False
    biomarker_label_es: str = ""
    female_x_inactivation_caveat: bool = False
    wgs_broader_indication_hint_es: str | None = None


PGX_CONFIRMATION_MATRIX: dict[str, GeneConfirmationSpec] = {
    # --- 1–4. HLA High-Resolution 4-Digit Typing (all DTC & standard VCFs are blind/proxy-only) ---
    "HLA-B*58:01": GeneConfirmationSpec(
        gene="HLA-B*58:01",
        targeted_test_name_es="Tipificación HLA-B*58:01 de alta resolución (4 dígitos · PCR-SSP/SSO/qPCR o NGS-HLA)",
        targeted_test_rationale_es=(
            "Resuelve directamente el alelo HLA-B*58:01 en el cromosoma 6 sin depender de tag SNPs ni ancestría; "
            "estándar clínico CPIC/ACR/AEMPS previo a alopurinol."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS para confirmar HLA-B*58:01: un VCF estándar de WGS no tipifica alelos HLA "
            "(región hiperpolimórfica), tarda 4–12 semanas y cuesta 5–15× más que la tipificación dirigida."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico gigante (WGS): existe un análisis clínico específico de HLA-B*58:01 "
            "que entrega respuesta definitiva en 2 a 5 días y es mucho más económico y preciso."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf", "clinical_wgs_vcf", "clinical_gvcf"),
    ),
    "HLA-B*57:01": GeneConfirmationSpec(
        gene="HLA-B*57:01",
        targeted_test_name_es="Tipificación HLA-B*57:01 de alta resolución (4 dígitos · PCR-SSP/SSO/qPCR o NGS-HLA)",
        targeted_test_rationale_es=(
            "Prueba clínica estandarizada obligatoria antes de iniciar abacavir para descartar hipersensibilidad "
            "inmunomediada; los tag SNPs en arrays o VCF no sustituyen tipificación de 4 dígitos."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "No conviene un WGS: la tipificación dirigida de HLA-B*57:01 es el estándar internacional en VIH, "
            "cuesta una fracción y ofrece resultado clínico en 2–5 días frente a 4–12 semanas de un WGS."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un estudio del genoma completo (WGS): la prueba dirigida de HLA-B*57:01 es rápida "
            "(2–5 días), específica y la única que se utiliza en consulta para decidir con seguridad."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf", "clinical_wgs_vcf", "clinical_gvcf"),
    ),
    "HLA-B*15:02": GeneConfirmationSpec(
        gene="HLA-B*15:02",
        targeted_test_name_es="Tipificación HLA-B*15:02 de alta resolución (4 dígitos · PCR-SSP/SSO/qPCR o NGS-HLA)",
        targeted_test_rationale_es=(
            "Identificación directa de HLA-B*15:02 (CPIC/FDA/AEMPS) para prevenir SJS/NET con carbamazepina, "
            "oxcarbazepina o fenitoína sin riesgo de falsos negativos por ligamiento."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "Un WGS estándar no resuelve alelos HLA de 4 dígitos desde VCF ni aporta rapidez clínica; "
            "la tipificación HLA dirigida es más fiable, económica y entrega resultado en 2–5 días."
        ),
        patient_targeted_vs_wgs_es=(
            "No conviene hacer un genoma completo (WGS): el análisis dirigido de HLA-B*15:02 responde justo "
            "lo que necesita tu médico en pocos días y a menor costo."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf", "clinical_wgs_vcf", "clinical_gvcf"),
    ),
    "HLA-A*31:01": GeneConfirmationSpec(
        gene="HLA-A*31:01",
        targeted_test_name_es="Tipificación HLA-A*31:01 de alta resolución (4 dígitos · PCR-SSP/SSO/qPCR o NGS-HLA)",
        targeted_test_rationale_es=(
            "Determinación directa de HLA-A*31:01 para riesgo de DRESS/SJS con carbamazepina; "
            "supera las limitaciones de tag SNPs de arrays de consumo."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "No se justifica un WGS para HLA-A*31:01: requiere tipificación HLA específica de 4 dígitos, "
            "disponible en 2–5 días a una fracción del costo de secuenciación completa."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico completo (WGS): la prueba específica de HLA-A*31:01 es mucho "
            "más rápida (2–5 días), económica y precisa para este medicamento."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf", "clinical_wgs_vcf", "clinical_gvcf"),
    ),
    # --- 5. DPYD ---
    "DPYD": GeneConfirmationSpec(
        gene="DPYD",
        targeted_test_name_es=(
            "Panel clínico dirigido DPYD (AMP Tier 1: *2A, *13, c.2846A>T, HapB3 c.1129-5923C>G, c.557A>G) ± uracilemia"
        ),
        targeted_test_rationale_es=(
            "Cubre las variantes de pérdida de función avaladas por CPIC/EMA/AEMPS/FDA (incluido HapB3 intrónico "
            "ciego en WES) con tiempos compatibles con el inicio oncológico."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "No se recomienda esperar un WGS en oncología: tarda 4–12 semanas (retraso inaceptable para quimioterapia) "
            "y un WES omite HapB3 (intrón 10). El panel clínico DPYD AMP Tier 1 (± uracilemia) es el estándar; "
            "solo ante toxicidad grado 3–4 inexplicable con panel negativo se valora secuenciación ampliada."
        ),
        patient_targeted_vs_wgs_es=(
            "No conviene esperar un genoma completo (WGS): existe un examen clínico dirigido para DPYD que "
            "responde en 2 a 5 días y está diseñado específicamente para cuidar la seguridad de este tratamiento."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=False,
    ),
    # --- 6–7. TPMT & NUDT15 ---
    "TPMT": GeneConfirmationSpec(
        gene="TPMT",
        targeted_test_name_es="Panel clínico combinado TPMT + NUDT15 y/o actividad enzimática TPMT en eritrocitos",
        targeted_test_rationale_es=(
            "Evalúa en conjunto ambos genes clave de tiopurinas y la actividad enzimática real resuelve la "
            "ambigüedad de fase (cis *1/*3A vs. trans *3B/*3C) que los arrays y VCF cortos no distinguen."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "No se requiere un WGS: el panel dirigido TPMT + NUDT15 (o actividad enzimática TPMT en sangre, "
            "si no hubo transfusión reciente) resuelve incluso la fase alélica en 3–7 días a menor costo."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico gigante (WGS): un examen de sangre dirigido de TPMT + NUDT15 "
            "(o medición directa de la enzima) es más rápido, económico y resuelve exactamente esta duda."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=False,
    ),
    "NUDT15": GeneConfirmationSpec(
        gene="NUDT15",
        targeted_test_name_es="Panel clínico combinado NUDT15 + TPMT (AMP Tier 1: *2, *3 y variantes clave)",
        targeted_test_rationale_es=(
            "Cubre NUDT15*3 y el indel *2 (frecuentes en Latinoamérica y Asia Oriental) junto a TPMT antes de "
            "tiopurinas, evitando los falsos positivos/negativos de arrays DTC en indels."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "No conviene un WGS: un panel dirigido TPMT + NUDT15 entrega cobertura clínica validada en 3–7 días "
            "por una fracción del costo de la secuenciación completa."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un estudio del genoma completo (WGS): el panel clínico dirigido de NUDT15 y TPMT "
            "responde en pocos días y está pensado justo para este grupo de medicamentos."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=False,
    ),
    # --- 8. CYP2D6 (structurally complex: CNVs & CYP2D7 hybrids) ---
    "CYP2D6": GeneConfirmationSpec(
        gene="CYP2D6",
        targeted_test_name_es=(
            "Panel PGx clínico dirigido CYP2D6 con cuantificación de copias (CNV *5/*xN) e híbridos CYP2D7 (qPCR/MLPA/LR-PCR)"
        ),
        targeted_test_rationale_es=(
            "Único ensayo rutinario capaz de detectar deleciones completas (*5), multiplicaciones (*1xN/*2xN → UM) "
            "y genes híbridos con el pseudogén homólogo CYP2D7."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "Ni arrays DTC ni WES ni un VCF estándar de WGS resuelven CNVs ni híbridos CYP2D6/CYP2D7 sin pipelines "
            "estructurales acreditados sobre BAM/CRAM. Un panel PGx dirigido con CNV es el estándar clínico y es "
            "notablemente más económico que un WGS."
        ),
        patient_targeted_vs_wgs_es=(
            "Incluso un examen genómico gigante (WGS estándar) suele fallar al leer CYP2D6 por su estructura compleja. "
            "El estudio adecuado es un panel farmacogenético clínico que mida copias del gen (CNV), listo en 5–10 días."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf", "clinical_wgs_vcf", "clinical_gvcf"),
        common_snp_moderate_on_dtc=False,
    ),
    # --- 9. G6PD (enzyme assay gold standard; X-inactivation in XX females) ---
    "G6PD": GeneConfirmationSpec(
        gene="G6PD",
        targeted_test_name_es="Cuantificación enzimática G6PD en sangre total (U/g Hb)",
        targeted_test_rationale_es=(
            "Mide directamente la actividad funcional de la enzima en glóbulos rojos; cubre las >200 variantes "
            "patogénicas y resuelve la inactivación aleatoria del cromosoma X (lionización) en mujeres (XX)."
        ),
        typical_tat_es="Mismo día – 48 h",
        wgs_comparison_verdict_es=(
            "El estándar definitivo para G6PD es la prueba enzimática en sangre (mismo día–48 h), NO un WGS: "
            "incluso un WGS completo no predice la proporción de inactivación del cromosoma X en mujeres heterocigotas "
            "y resulta mucho más lento y costoso."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un estudio genético costoso ni un WGS: la mejor prueba para G6PD es un análisis directo "
            "de la enzima en sangre que suele estar listo en horas o 1–2 días y mide cómo trabaja realmente la enzima."
        ),
        blind_modalities=("dtc_genotyping_array",),
        common_snp_moderate_on_dtc=False,
        female_x_inactivation_caveat=True,
    ),
    # --- 10. UGT1A1 (promoter TA repeat STR) ---
    "UGT1A1": GeneConfirmationSpec(
        gene="UGT1A1",
        targeted_test_name_es="Análisis clínico de fragmentos del promotor UGT1A1 (TA)n (*28/*36/*37) + genotipado *6",
        targeted_test_rationale_es=(
            "Cuantifica con precisión exacta el número de repeticiones dinucleotídicas (TA)n en el promotor "
            "e incluye *6 (relevante en ascendencia asiática y mestiza)."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS para UGT1A1: WES no cubre el promotor y el WGS de lectura corta presenta "
            "errores frecuentes en repeticiones cortas (TA)n. El análisis de fragmentos dirigido es más exacto y rápido."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un genoma completo (WGS): el estudio dirigido del promotor de UGT1A1 es más exacto "
            "para contar estas repeticiones cortas y tarda solo 3 a 7 días."
        ),
        blind_modalities=("dtc_genotyping_array", "clinical_wes_vcf"),
        common_snp_moderate_on_dtc=False,
    ),
    # --- 11. MT-RNR1 (mitochondrial DNA + heteroplasmy) ---
    "MT-RNR1": GeneConfirmationSpec(
        gene="MT-RNR1",
        targeted_test_name_es="Ensayo molecular mitocondrial dirigido MT-RNR1 (m.1555A>G, m.1494C>T) con detección de heteroplasmia",
        targeted_test_rationale_es=(
            "Evalúa directamente el ADN mitocondrial con sensibilidad para heteroplasmia (VAF ≥5 %) antes de "
            "aminoglucósidos; WES nuclear y arrays DTC omiten o pierden sensibilidad en heteroplasmia."
        ),
        typical_tat_es="2–5 días (<1 h POC neonatal)",
        wgs_comparison_verdict_es=(
            "No se requiere un WGS: el ensayo mitocondrial dirigido es más sensible para heteroplasmia baja, "
            "cuesta mucho menos y responde en 2–5 días (o en minutos en plataformas neonatales de punto de atención)."
        ),
        patient_targeted_vs_wgs_es=(
            "No conviene un genoma completo (WGS): el examen dirigido de ADN mitocondrial MT-RNR1 detecta mejor "
            "estas variantes y entrega resultado mucho más rápido."
        ),
        blind_modalities=("clinical_wes_vcf",),
        common_snp_moderate_on_dtc=False,
    ),
    # --- 12–15. High-impact SNP-driven pharmacogenes ---
    "CYP2C19": GeneConfirmationSpec(
        gene="CYP2C19",
        targeted_test_name_es="Prueba clínica dirigida CYP2C19 (AMP Tier 1: *2, *3, *17 + alelos multiancestría *35) o Panel PGx multigen",
        targeted_test_rationale_es=(
            "Valida en laboratorio acreditado alelos de pérdida (*2, *3, *35) y ganancia (*17 promotor ciego en WES) "
            "con tiempos rápidos (24–48 h en cardiología aguda o 5–10 días en panel multigen)."
        ),
        typical_tat_es="1–5 días (rápida) · 5–10 días (panel)",
        wgs_comparison_verdict_es=(
            "No se justifica un WGS para CYP2C19: una prueba dirigida rápida o un panel PGx multigen clínico "
            "cubre los alelos clave (incluyendo *17 promotor) en días y a ~10 % del costo de un WGS."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico gigante (WGS): una prueba farmacogenética dirigida de CYP2C19 "
            "(o un panel clínico de medicamentos) responde en pocos días a una fracción del costo."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
    ),
    "CYP2C9": GeneConfirmationSpec(
        gene="CYP2C9",
        targeted_test_name_es="Panel PGx clínico dirigido CYP2C9 (AMP Tier 1 multiancestría: *2, *3, *5, *6, *8, *11)",
        targeted_test_rationale_es=(
            "Incluye alelos de ancestría africana y latinoamericana (*5, *6, *8, *11) que los arrays de consumo "
            "suelen omitir, esencial para siponimod, warfarina, fenitoína y AINEs."
        ),
        typical_tat_es="3–7 días (5–10 días en panel)",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS: el panel dirigido CYP2C9 cubre los alelos clínicos relevantes en todas las "
            "ancestrías en 3–7 días; en warfarina crónica con INR estable, el control de INR sigue siendo prioritario."
        ),
        patient_targeted_vs_wgs_es=(
            "No conviene hacer un genoma completo (WGS): el análisis dirigido de CYP2C9 (o panel PGx) es mucho más "
            "rápido y económico; si ya llevas tiempo estable con controles de sangre (como INR), a veces basta ese seguimiento."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="control estable de INR / niveles clínicos y buena tolerabilidad crónica",
    ),
    "CYP2B6": GeneConfirmationSpec(
        gene="CYP2B6",
        targeted_test_name_es="Panel PGx clínico dirigido CYP2B6 (*4, *6, *9, *18 y promotor *22)",
        targeted_test_rationale_es=(
            "Cubre variantes codificantes y el promotor *22 (ausente en WES) para efavirenz o metadona, "
            "confirmando el fenotipo en laboratorio clínico."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "No se justifica un WGS: un panel PGx dirigido de CYP2B6 ofrece cobertura validada (incluyendo *18 y *22) "
            "en 5–10 días a una fracción del costo de un WGS."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un genoma completo (WGS): un panel farmacogenético clínico dirigido revisa CYP2B6 en pocos días "
            "y a menor costo."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
    ),
    "CYP3A5": GeneConfirmationSpec(
        gene="CYP3A5",
        targeted_test_name_es="Panel PGx clínico dirigido CYP3A5 (*3, *6, *7) junto a niveles valle (C0) de tacrolimus",
        targeted_test_rationale_es=(
            "Cubre los alelos intrónicos clave (*3, *6, *7, ciegos en WES) sin el sesgo de inversión GRCh37, "
            "complementando siempre la monitorización terapéutica de niveles valle (C0)."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "No conviene un WGS: WES no captura *3 intrónico y un WGS tarda semanas. El panel dirigido CYP3A5 es "
            "rápido y económico; si el paciente ya está estable con niveles valle (C0) en meta, el monitoreo de C0 prevalece."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un genoma completo (WGS): la prueba dirigida de CYP3A5 es rápida y económica, y si ya te miden "
            "niveles del medicamento en sangre (C0) en rango estable, ese control clínico suele ser lo más útil."
        ),
        blind_modalities=("clinical_wes_vcf",),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="niveles valle (C0) estables en rango terapéutico",
    ),
    # --- 16–21. Biomarker-monitored / statin / warfarin / adjunctive SNP pharmacogenes ---
    "VKORC1": GeneConfirmationSpec(
        gene="VKORC1",
        targeted_test_name_es="Panel PGx clínico de anticoagulación (VKORC1 -1639G>A + CYP2C9 + CYP4F2)",
        targeted_test_rationale_es=(
            "Evalúa en conjunto el promotor VKORC1 (ciego en WES) y CYP2C9 antes de iniciar warfarina/acenocumarol "
            "para estimar sensibilidad inicial junto al control de INR."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "No conviene un WGS: en pacientes ya estables con warfarina/acenocumarol, el INR clínico habitual es "
            "suficiente; al iniciar terapia, un panel PGx dirigido cuesta una fracción de un WGS."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un genoma completo (WGS): si ya llevas tiempo con INR estable en tus controles de sangre, "
            "ese seguimiento suele bastar; al inicio del tratamiento, un panel dirigido pequeño es suficiente."
        ),
        blind_modalities=("clinical_wes_vcf",),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="INR clínico estable en rango terapéutico",
    ),
    "CYP4F2": GeneConfirmationSpec(
        gene="CYP4F2",
        targeted_test_name_es="Panel PGx clínico de anticoagulación (CYP4F2*3 + VKORC1 + CYP2C9)",
        targeted_test_rationale_es=(
            "Modulador aditivo de sensibilidad a warfarina (CPIC); solo aporta valor junto a VKORC1/CYP2C9 "
            "al iniciar terapia y siempre subordinado al INR clínico."
        ),
        typical_tat_es="3–7 días",
        wgs_comparison_verdict_es=(
            "Nunca se justifica un WGS por CYP4F2: su efecto es modesto y en terapia crónica el control de INR "
            "clínico es completamente suficiente."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un WGS ni un estudio complejo por CYP4F2: el ajuste de dosis de este medicamento se guía "
            "siempre con tus controles habituales de INR."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="INR clínico estable en rango terapéutico",
    ),
    "SLCO1B1": GeneConfirmationSpec(
        gene="SLCO1B1",
        targeted_test_name_es="Panel PGx clínico dirigido SLCO1B1 (c.521T>C · *5/*15/*37) o Panel PGx multigen",
        targeted_test_rationale_es=(
            "Confirma en laboratorio acreditado la variante funcional c.521T>C (CPIC 2022 Estatinas) para guiar "
            "elección y tope de dosis de simvastatina/atorvastatina si se inicia o hay mialgias."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS: si el paciente ya tolera su estatina crónica sin dolor muscular ni elevación "
            "de CPK, el seguimiento clínico suele bastar; si se inicia estatina o hubo mialgias, un panel PGx dirigido "
            "resuelve SLCO1B1 + ABCG2 + CYP2C9 en días."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un genoma completo (WGS): si ya tomas esta estatina hace meses sin dolores musculares, "
            "suele bastar el control médico habitual; si vas a empezarla o tuviste molestias, un panel dirigido es más rápido y económico."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="tolerabilidad crónica sin mialgias y control habitual de lípidos/CPK si síntomas",
    ),
    "ABCG2": GeneConfirmationSpec(
        gene="ABCG2",
        targeted_test_name_es="Panel PGx clínico dirigido ABCG2 (c.421C>A · rs2231142) + SLCO1B1",
        targeted_test_rationale_es=(
            "Confirma la variante funcional de BCRP/ABCG2 asociada a mayor exposición a rosuvastatina o alopurinol "
            "dentro de un panel PGx clínico acreditado."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "No se justifica un WGS: si la estatina crónica se tolera sin mialgias, el control clínico habitual "
            "basta; de requerir confirmación, un panel PGx multigen es mucho más costo-efectivo."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico gigante (WGS): el seguimiento habitual o, si hay molestias, un panel "
            "farmacogenético dirigido es más práctico y económico."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="tolerabilidad crónica sin molestias musculares ni alteraciones en controles",
    ),
    "CYP3A4": GeneConfirmationSpec(
        gene="CYP3A4",
        targeted_test_name_es="Panel PGx clínico dirigido CYP3A4 (intrón 6 *22 · rs35599367) en panel multigen",
        targeted_test_rationale_es=(
            "Cubre la variante intrónica *22 (ciega en WES) junto a otros citocromos en un laboratorio acreditado "
            "(referencia AEMPS MUH 16/2024)."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS por CYP3A4: WES no captura *22 intrónico, y cuando se requiere confirmar "
            "basta un panel PGx clínico dirigido; en terapia crónica estable prima el control clínico."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un genoma completo (WGS): en la mayoría de los casos basta el seguimiento clínico o un "
            "panel farmacogenético dirigido si tu médico decide confirmarlo."
        ),
        blind_modalities=("clinical_wes_vcf",),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="buena tolerabilidad clínica en esquema crónico estable",
    ),
    "NAT2": GeneConfirmationSpec(
        gene="NAT2",
        targeted_test_name_es="Panel PGx clínico dirigido NAT2 (alelos *5, *6, *7, *14 de acetilación)",
        targeted_test_rationale_es=(
            "Confirma el perfil de acetilación lenta/rápida para isoniazida o hidralazina, siempre integrado con "
            "vigilancia clínica y de transaminasas."
        ),
        typical_tat_es="5–10 días",
        wgs_comparison_verdict_es=(
            "No se requiere un WGS para NAT2: un panel dirigido de acetilación y la vigilancia clínica/hepática "
            "cubren la seguridad con mucha mayor eficiencia."
        ),
        patient_targeted_vs_wgs_es=(
            "No hace falta un examen genómico completo (WGS): el seguimiento con tu médico y, si corresponde, "
            "una prueba dirigida de NAT2 son suficientes."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
        supports_clinical_biomarker_sufficiency=True,
        biomarker_label_es="control clínico y hepatograma en tratamiento estable",
    ),
    # --- 22. F5 (Factor V Leiden) ---
    "F5": GeneConfirmationSpec(
        gene="F5",
        targeted_test_name_es="PCR clínica dirigida Factor V Leiden (F5 c.1601G>A · rs6025)",
        targeted_test_rationale_es=(
            "Confirma directamente la variante Leiden sin el sesgo de inversión REF=T de archivos GRCh37; "
            "solo indicada ante sospecha clínica, antecedente trombótico personal/familiar o señal a confirmar."
        ),
        typical_tat_es="2–5 días",
        wgs_comparison_verdict_es=(
            "No se recomienda un WGS: una PCR clínica dirigida de Factor V Leiden tarda 2–5 días y es el estándar "
            "hematológico (tampoco se recomienda cribado poblacional sin antecedente tromboembólico)."
        ),
        patient_targeted_vs_wgs_es=(
            "No necesitas un genoma completo (WGS): existe un análisis clínico rápido y específico de Factor V "
            "Leiden (2–5 días) que tu médico puede valorar según tus antecedentes."
        ),
        blind_modalities=(),
        common_snp_moderate_on_dtc=True,
    ),
    # --- 23–24. Full-gene / Specialty genetics (CFTR & POLG) ---
    "CFTR": GeneConfirmationSpec(
        gene="CFTR",
        targeted_test_name_es="Secuenciación NGS clínica completa del gen CFTR + MLPA (deleciones/duplicaciones)",
        targeted_test_rationale_es=(
            "Requiere cobertura exhaustiva de cientos de variantes patogénicas y grandes reordenamientos para "
            "confirmar elegibilidad de moduladores CFTR; los arrays DTC son clínicamente ciegos para este gen."
        ),
        typical_tat_es="2–4 semanas",
        wgs_comparison_verdict_es=(
            "El estándar es secuenciación NGS completa de CFTR + MLPA (2–4 semanas), más focalizada y costo-efectiva "
            "que un WGS; solo se valora WES/WGS si existe sospecha diagnóstica sindrómica más amplia no aclarada."
        ),
        patient_targeted_vs_wgs_es=(
            "Para CFTR un test recreativo de ADN no sirve. El estudio adecuado es una secuenciación clínica específica "
            "del gen CFTR indicada por especialidad (2 a 4 semanas), no un WGS general salvo otra sospecha diagnóstica."
        ),
        blind_modalities=("dtc_genotyping_array",),
        common_snp_moderate_on_dtc=False,
        wgs_broader_indication_hint_es="sospecha diagnóstica de fibrosis quística atípica o enfermedad hereditaria más amplia",
    ),
    "POLG": GeneConfirmationSpec(
        gene="POLG",
        targeted_test_name_es="Secuenciación NGS clínica completa del gen POLG + MLPA (o panel de epilepsia/mitocondrial)",
        targeted_test_rationale_es=(
            "Evalúa variantes patogénicas raras y deleciones en POLG ante epilepsia/hepatopatía de sospecha "
            "mitocondrial antes de valproato; los arrays DTC son inadecuados para descartar enfermedad POLG."
        ),
        typical_tat_es="2–4 semanas",
        wgs_comparison_verdict_es=(
            "Si el objetivo es solo evaluar riesgo de POLG, el panel NGS dirigido/epilepsia (2–4 semanas) es preferible. "
            "En cambio, si existe una encefalopatía epiléptica pediátrica o sospecha mitocondrial compleja no aclarada, "
            "un WES/WGS clínico bajo genética/neurología SÍ puede tener indicación diagnóstica primaria."
        ),
        patient_targeted_vs_wgs_es=(
            "Si se estudia una enfermedad neurológica o mitocondrial compleja, el neurólogo o genetista puede valorar "
            "un panel de epilepsia o un estudio amplio (WES/WGS). Un test recreativo de ADN no sirve para evaluar POLG."
        ),
        blind_modalities=("dtc_genotyping_array",),
        common_snp_moderate_on_dtc=False,
        wgs_broader_indication_hint_es="encefalopatía epiléptica pediátrica o sospecha de trastorno mitocondrial primario",
    ),
}

_FALLBACK_GENE_SPEC = GeneConfirmationSpec(
    gene="PGX",
    targeted_test_name_es="Panel farmacogenético clínico dirigido acreditado (ISO 15189 / CLIA)",
    targeted_test_rationale_es=(
        "Confirma diplotipo y fenotipo en laboratorio clínico acreditado con cadena de custodia y reporte validado."
    ),
    typical_tat_es="5–10 días",
    wgs_comparison_verdict_es=(
        "Un panel farmacogenético clínico dirigido es más rápido, preciso y costo-efectivo que ordenar un WGS "
        "únicamente para orientar medicamentos."
    ),
    patient_targeted_vs_wgs_es=(
        "No hace falta un examen genómico gigante (WGS): un panel farmacogenético clínico dirigido responde "
        "más rápido y a menor costo."
    ),
)

_HIGH_PRIORITY_RENAL_INNS = frozenset(
    {
        "metformin", "enalapril", "ramipril", "lisinopril", "perindopril",
        "losartan", "valsartan", "olmesartan", "candesartan", "telmisartan", "irbesartan",
        "sacubitril/valsartan", "furosemide", "torasemide", "spironolactone", "eplerenone",
        "apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin", "digoxin",
        "colchicine", "allopurinol", "lithium", "methotrexate", "pregabalin", "gabapentin",
        "tacrolimus", "cyclosporine", "nirmatrelvir/ritonavir", "famotidine",
        "diclofenac", "ibuprofen", "naproxen", "dexketoprofen", "ketorolac", "vancomycin",
        "gentamicin", "amikacin", "acyclovir", "valacyclovir", "tenofovir disoproxil",
    }
)
_HIGH_PRIORITY_HEPATIC_INNS = frozenset(
    {
        "acetaminophen", "methotrexate", "valproic acid", "isoniazid", "rifampin",
        "amiodarone", "atorvastatin", "simvastatin", "rosuvastatin", "warfarin",
        "acenocoumarol", "clopidogrel", "carbamazepine", "phenytoin", "isotretinoin",
        "azathioprine", "mercaptopurine", "ketoconazole", "voriconazole", "fluconazole",
    }
)
_NTI_DOSE_SENSITIVE_INNS = frozenset(
    {
        "warfarin", "acenocoumarol", "lithium", "digoxin", "tacrolimus", "cyclosporine",
        "phenytoin", "carbamazepine", "methotrexate", "theophylline", "levothyroxine",
        "clozapine", "colchicine", "insulin glargine", "insulin lispro", "insulin aspart",
    }
)


def get_gene_confirmation_spec(gene: str) -> GeneConfirmationSpec:
    g_norm = normalize_pgx_gene(gene)
    return PGX_CONFIRMATION_MATRIX.get(g_norm, _FALLBACK_GENE_SPEC)


def build_pgx_confidence_profile(
    *,
    gene: str,
    drug_inn_es: str,
    drug_inn_en: str,
    profile: PatientProfileInput,
    known_entry: KnownGenotypeInput | None,
    effective_using_known: bool,
    is_exploratory: bool,
    is_exploratory_negative: bool,
    dominant_risk: str,
    clinical_severity: str,
    requires_pre_rx: bool,
    is_chronic_tolerated: bool,
    active_cpic_gene_count: int = 1,
) -> PgxConfidenceProfile:
    """Compute qualitative certainty band, adequacy, targeted-vs-WGS guidance & calm 3-question patient guide."""
    g_norm = normalize_pgx_gene(gene)
    spec = get_gene_confirmation_spec(g_norm)
    modifiers: list[str] = []

    has_known_input = known_entry is not None
    modality: PgxAssayModality | None = known_entry.assay_modality if known_entry else None
    is_blind_modality = bool(modality and modality in spec.blind_modalities)

    # 1. Determine qualitative certainty band strictly from origin + analytical coverage + categorical QC flags
    if not has_known_input:
        certainty_band: PgxCertaintyBand = "population_baseline_only"
        source_origin: PgxAssayModality | str = "population_reference"
        modifiers.append("Sin estudio farmacogenético individual cargado (referencia poblacional CPIC).")
    elif not is_exploratory:
        # Lane 1: Accredited clinical report or clinician record
        certainty_band = "high_clinical_validated"
        source_origin = "validated_pgx_report"
        if spec.female_x_inactivation_caveat and profile.sex == "female":
            modifiers.append(
                "Mujer (XX) en G6PD: la inactivación aleatoria del cromosoma X (lionización) puede producir "
                "actividad enzimática variable aunque exista genotipo; confirmar con ensayo enzimático sanguíneo."
            )
        if known_entry and known_entry.phasing_ambiguous:
            modifiers.append(
                "Ambigüedad de fase reportada: verificar en el informe original si las variantes están en cis o trans."
            )
    else:
        # Lane 2: Raw genomic file or unverified verbal recall
        source_origin = modality or "verbal_or_unknown"
        if modality == "verbal_or_unknown":
            certainty_band = "low_exploratory_marker"
            modifiers.append("Antecedente referido sin informe clínico físico verificado.")
        elif is_blind_modality:
            # e.g., HLA tag SNP in DTC/VCF, CYP2D6 in DTC/VCF, UGT1A1 in DTC/WES, VKORC1/CYP3A5 in WES, CFTR/POLG/G6PD in DTC
            if effective_using_known and g_norm.startswith("HLA-"):
                certainty_band = "low_exploratory_marker"
                modifiers.append(
                    "Señal basada en tag SNP indirecto (desequilibrio de ligamiento dependiente de ancestría): "
                    "no sustituye tipificación HLA de 4 dígitos."
                )
            else:
                certainty_band = "not_evaluable_for_gene"
                modifiers.append(
                    f"Esta técnica ({modality}) tiene un punto ciego estructural/analítico conocido para {g_norm}."
                )
        elif is_exploratory_negative:
            certainty_band = "population_baseline_only"
            modifiers.append(
                "Ausencia de variante en datos crudos (S3): no es excluyente ni descarta alelos raros o no cubiertos."
            )
        else:
            # Positive signal on a non-blind gene from DTC / WES / WGS / gVCF
            low_qc_reasons: list[str] = []
            if known_entry and known_entry.phasing_ambiguous:
                low_qc_reasons.append("Ambigüedad de fase (≥2 variantes sin faseado molecular).")
            if known_entry and known_entry.qc_borderline_depth_or_gq:
                low_qc_reasons.append("Cobertura o calidad de lectura límite en el archivo VCF.")
            if known_entry and known_entry.unfiltered_vcf:
                low_qc_reasons.append("VCF sin filtro de calidad aplicado (FILTER sin evaluar).")
            if known_entry and known_entry.skewed_vaf:
                low_qc_reasons.append("Balance alélico asimétrico en el sitio observado.")
            if known_entry and known_entry.used_proxy_tag:
                low_qc_reasons.append("Marcador indirecto (tag SNP proxy) dependiente de ancestría.")
            if known_entry and known_entry.rare_or_indel_dtc:
                low_qc_reasons.append(
                    "Variante poco frecuente o indel en array DTC (alta tasa histórica de falsos positivos en chips de consumo)."
                )
            if modality == "dtc_genotyping_array" and not spec.common_snp_moderate_on_dtc:
                low_qc_reasons.append(
                    f"Gen {g_norm} con variantes raras/indels o arquitectura compleja donde los chips DTC tienen precisión limitada."
                )

            if low_qc_reasons:
                certainty_band = "low_exploratory_marker"
                modifiers.extend(low_qc_reasons)
            else:
                certainty_band = "moderate_technical_unconfirmed"
                if modality == "clinical_gvcf":
                    modifiers.append(
                        "Señal técnica reproducible en gVCF clínico con bloques de referencia, pero sin validación "
                        "clínica PGx dedicada ni cadena de custodia."
                    )
                elif modality in ("clinical_wes_vcf", "clinical_wgs_vcf"):
                    modifiers.append(
                        "Señal exónica/SNP técnicamente clara en VCF, pero sin informe PGx acreditado ni verificación de sitios de referencia."
                    )
                else:
                    modifiers.append(
                        "SNP común de alta frecuencia detectado en microarray DTC: reproducibilidad técnica razonable, "
                        "pero sin cadena de custodia clínica ni cobertura de alelos raros."
                    )

        if spec.female_x_inactivation_caveat and profile.sex == "female":
            modifiers.append(
                "En mujeres (XX), la actividad real de G6PD depende de lionización del cromosoma X; requiere medición enzimática."
            )

    # 2. Adequacy & Testing Guidance Code (Current Adequate vs Targeted vs Multigene Panel vs WGS-only-if-broader)
    can_rely_on_clinical_biomarker = bool(
        spec.supports_clinical_biomarker_sufficiency
        and is_chronic_tolerated
        and not requires_pre_rx
        and clinical_severity != "fatal_toxicity"
    )
    has_female_g6pd_gap = bool(spec.female_x_inactivation_caveat and profile.sex == "female")

    is_current_adequate = False
    testing_code: PgxTestingGuidanceCode = "targeted_clinical_test_preferred"

    if certainty_band == "high_clinical_validated" and not has_female_g6pd_gap:
        is_current_adequate = True
        testing_code = "current_data_sufficient"
        adequacy_pro = (
            f"Dato clínico validado adecuado para orientar {drug_inn_es} en la vía {g_norm}; "
            "no requiere repetir examen genético ni ordenar WGS."
        )
    elif certainty_band == "high_clinical_validated" and has_female_g6pd_gap:
        is_current_adequate = False
        testing_code = "targeted_clinical_test_preferred"
        adequacy_pro = (
            "Aunque existe genotipo clínico G6PD, en mujeres (XX) se requiere cuantificación enzimática en sangre "
            "total para confirmar la actividad funcional real antes de fármacos oxidantes."
        )
    elif can_rely_on_clinical_biomarker and certainty_band in ("population_baseline_only", "moderate_technical_unconfirmed", "low_exploratory_marker"):
        is_current_adequate = True
        testing_code = "current_data_sufficient"
        adequacy_pro = (
            f"En tratamiento crónico estable y bien tolerado con {drug_inn_es}, el seguimiento clínico "
            f"({spec.biomarker_label_es}) suele ser adecuado sin necesidad de WGS ni estudio genético urgente."
        )
    elif spec.wgs_broader_indication_hint_es and (certainty_band in ("not_evaluable_for_gene", "population_baseline_only", "low_exploratory_marker")):
        is_current_adequate = False
        testing_code = "wgs_only_if_broader_indication"
        adequacy_pro = (
            f"El dato actual no es suficiente para {g_norm}. Valorar {spec.targeted_test_name_es}; "
            f"un WES/WGS solo se justifica si existe {spec.wgs_broader_indication_hint_es}."
        )
    elif active_cpic_gene_count >= 2 and not g_norm.startswith("HLA-") and g_norm not in ("G6PD", "DPYD", "MT-RNR1"):
        is_current_adequate = False
        testing_code = "multigene_pgx_panel_option"
        adequacy_pro = (
            f"Dato actual insuficiente para decisión clínica definitiva en {g_norm}. Al existir {active_cpic_gene_count} "
            f"farmacogenes activos en este esquema, valorar un panel PGx clínico multigen (incluyendo CYP2D6 CNV) "
            f"o {spec.targeted_test_name_es}."
        )
    else:
        is_current_adequate = False
        testing_code = "targeted_clinical_test_preferred"
        if certainty_band == "population_baseline_only" and not requires_pre_rx:
            adequacy_pro = (
                f"Actualmente solo se dispone de referencia poblacional para {g_norm}. No suele requerirse WGS; "
                f"si se desea individualizar o hubo mala respuesta/toxicidad con {drug_inn_es}, valorar {spec.targeted_test_name_es}."
            )
        else:
            adequacy_pro = (
                f"El dato actual ({_band_short_pro(certainty_band)}) NO es suficiente para modificar o descartar riesgo en {g_norm}. "
                f"Valorar confirmación clínica dirigida mediante {spec.targeted_test_name_es} (TAT típico: {spec.typical_tat_es})."
            )

    multigene_note: str | None = None
    if active_cpic_gene_count >= 2 and testing_code != "current_data_sufficient":
        multigene_note = (
            f"Opción costo-efectiva (esquema con {active_cpic_gene_count} farmacogenes activos): un único panel PGx "
            "clínico multigen acreditado (con CNV de CYP2D6) resuelve múltiples medicamentos de una sola vez, "
            "más rápido y económico que pedir pruebas aisladas o un WGS."
        )

    # 3. Qualitative Labels (Pro & Lay)
    label_pro = _band_label_pro(certainty_band, g_norm)
    label_lay = _band_label_lay(certainty_band)

    # 4. Calm 3-Question Patient / Caregiver Traffic-Light (green / amber / slate — NEVER panic red!)
    if certainty_band == "high_clinical_validated" and is_current_adequate:
        tone = "green"
        q1 = f"Alta: este dato proviene de un informe clínico validado para {g_norm}."
        q2 = f"Sí, con este informe alcanza para orientar {drug_inn_es} en esta vía; no hace falta repetirlo."
        q3 = "No necesitas ningún examen adicional ni un estudio genómico completo (WGS)."
    elif is_current_adequate and can_rely_on_clinical_biomarker:
        tone = "green"
        q1 = (
            f"Dato orientativo ({label_lay.lower()}): no es un informe genético clínico validado, "
            f"pero cuentas con seguimiento directo de tu tratamiento."
        )
        q2 = (
            f"Si ya tomas {drug_inn_es} de forma estable y bien tolerada ({spec.biomarker_label_es}), "
            "tu control médico habitual suele ser suficiente. Nunca suspendas ni cambies la dosis por tu cuenta."
        )
        q3 = spec.patient_targeted_vs_wgs_es
    elif certainty_band in ("moderate_technical_unconfirmed", "low_exploratory_marker", "not_evaluable_for_gene"):
        tone = "amber"
        if certainty_band == "moderate_technical_unconfirmed":
            q1 = (
                f"Media (sin confirmar en laboratorio clínico): tu archivo genómico detectó una señal en {g_norm}, "
                "pero estos archivos no reemplazan un informe médico validado."
            )
        elif certainty_band == "not_evaluable_for_gene":
            q1 = (
                f"No evaluable con el archivo actual: este tipo de archivo no puede leer correctamente {g_norm} "
                "(punto ciego técnico conocido)."
            )
        else:
            q1 = (
                f"Baja / exploratoria: el origen actual para {g_norm} puede dar falsos positivos o depender de "
                "marcadores indirectos y aún no está confirmado clínicamente."
            )
        q2 = (
            f"No alcanza por sí solo para cambiar ni suspender {drug_inn_es} en casa. "
            f"Conviene conversar con tu médico si corresponde confirmarlo con un examen clínico específico ({spec.typical_tat_es})."
        )
        q3 = spec.patient_targeted_vs_wgs_es
    else:
        # population_baseline_only or female G6PD gap
        tone = "amber" if (requires_pre_rx or has_female_g6pd_gap) else "slate"
        if has_female_g6pd_gap:
            q1 = "Incompleta para G6PD en mujeres: el ADN por sí solo no muestra cuánta enzima está activa hoy."
            q2 = f"Conviene confirmar la actividad de la enzima G6PD en sangre ({spec.typical_tat_es}) antes de usar {drug_inn_es}."
            q3 = spec.patient_targeted_vs_wgs_es
        elif requires_pre_rx:
            q1 = f"Referencia poblacional (sin examen individual cargado de {g_norm})."
            q2 = (
                f"Antes de iniciar {drug_inn_es} por primera vez, conviene preguntar a tu médico si corresponde "
                f"realizar la prueba clínica dirigida de {g_norm} ({spec.typical_tat_es})."
            )
            q3 = spec.patient_targeted_vs_wgs_es
        else:
            q1 = f"Solo contexto poblacional: todavía no hay un examen genético personal cargado para {g_norm}."
            q2 = (
                f"En muchos casos alcanza con el control clínico habitual; solo si tu médico lo considera útil "
                f"(por ejemplo, si hubo efectos inesperados o falta de efecto con {drug_inn_es}), puede valorar una prueba dirigida."
            )
            q3 = spec.patient_targeted_vs_wgs_es

    return PgxConfidenceProfile(
        certainty_band=certainty_band,
        source_origin_kind=source_origin,  # type: ignore[arg-type]
        testing_guidance_code=testing_code,
        certainty_label_pro_es=label_pro,
        certainty_label_lay_es=label_lay,
        certainty_modifiers_es=modifiers,
        is_current_data_adequate=is_current_adequate,
        adequacy_summary_pro_es=adequacy_pro,
        targeted_test_name_es=spec.targeted_test_name_es,
        targeted_test_rationale_es=spec.targeted_test_rationale_es,
        typical_tat_es=spec.typical_tat_es,
        multigene_panel_note_es=multigene_note,
        wgs_comparison_verdict_es=spec.wgs_comparison_verdict_es,
        patient_three_questions=PgxPatientThreeQuestions(
            traffic_tone=tone,  # type: ignore[arg-type]
            q1_certainty_today_es=q1,
            q2_enough_or_confirm_es=q2,
            q3_targeted_vs_wgs_es=q3,
        ),
    )


def _band_short_pro(band: PgxCertaintyBand) -> str:
    return {
        "high_clinical_validated": "Nivel 1 · Informe clínico validado",
        "moderate_technical_unconfirmed": "Nivel 2 · Señal técnica sin confirmar",
        "low_exploratory_marker": "Nivel 3 · Señal exploratoria baja",
        "not_evaluable_for_gene": "No evaluable en este origen",
        "population_baseline_only": "Nivel 4 · Solo contexto poblacional",
    }[band]


def _band_label_pro(band: PgxCertaintyBand, gene: str) -> str:
    return {
        "high_clinical_validated": f"Nivel 1 · Certeza alta (informe clínico validado {gene})",
        "moderate_technical_unconfirmed": f"Nivel 2 · Señal técnica moderada sin confirmar ({gene})",
        "low_exploratory_marker": f"Nivel 3 · Señal exploratoria de certeza baja ({gene})",
        "not_evaluable_for_gene": f"Punto ciego técnico · No evaluable para {gene}",
        "population_baseline_only": f"Nivel 4 · Referencia poblacional (sin test validado {gene})",
    }[band]


def _band_label_lay(band: PgxCertaintyBand) -> str:
    return {
        "high_clinical_validated": "Dato confirmado por laboratorio clínico",
        "moderate_technical_unconfirmed": "Señal preliminar de archivo genómico (por confirmar)",
        "low_exploratory_marker": "Dato exploratorio de baja certeza (requiere confirmación)",
        "not_evaluable_for_gene": "No evaluable con el archivo actual",
        "population_baseline_only": "Solo referencia poblacional (sin examen individual)",
    }[band]


def build_data_confidence_assessment(
    *,
    drug_summaries: list[DrugVigilanceSummary],
    active_drugs: list[NormalizedDrug],
    unresolved_inputs: list[str],
    posology_references: list[DrugPosologyReference],
    active_pgx_findings: list[PgxFinding],
    profile: PatientProfileInput,
    source_health: list[SourceHealthItem],
    knowledge_last_reviewed_iso: str,
) -> DataConfidenceAssessment:
    """Synthesize transparent global case data confidence (Cube + Posology + PGx origin + Missing context)."""
    curated_cnt = sum(1 for d in drug_summaries if d.data_coverage == "full_curated")
    partial_cnt = sum(1 for d in drug_summaries if d.data_coverage == "partial_live_only")
    unresolved_cnt = len(unresolved_inputs)
    total_entered = curated_cnt + partial_cnt + unresolved_cnt

    tier1_pos = sum(1 for p in posology_references if p.coverage_tier == "curated_v1")
    class_pos = sum(1 for p in posology_references if p.coverage_tier == "class_reference")

    # Classify PGx origin posture across all provided genotypes & findings
    has_confirmed = any(g.evidence_status == "clinical_confirmed" for g in profile.known_genotypes)
    has_raw = any(
        g.evidence_status == "exploratory_raw_unconfirmed" and g.assay_modality != "verbal_or_unknown"
        for g in profile.known_genotypes
    )
    has_verbal = any(g.assay_modality == "verbal_or_unknown" for g in profile.known_genotypes)
    unconfirmed_actionable_pgx = [
        p
        for p in active_pgx_findings
        if p.evidence_status == "exploratory_raw_unconfirmed"
        and p.recommended_action_code == "exploratory_confirm_in_clinical_lab"
    ]

    if has_confirmed and (has_raw or has_verbal):
        pgx_status: GlobalPgxProfileStatus = "mixed_confirmed_and_raw"
        pgx_pro = "PGx mixto: coexisten genes con informe clínico validado y señales exploratorias sin confirmar."
        pgx_lay = "Tienes resultados validados de laboratorio y también señales preliminares que conviene confirmar."
    elif has_confirmed:
        pgx_status = "clinical_confirmed_present"
        pgx_pro = "PGx con informe clínico validado cargado (Carril 1) en los genes declarados."
        pgx_lay = "Incluye resultados de laboratorio farmacogenético validados."
    elif has_raw:
        pgx_status = "exploratory_raw_present"
        pgx_pro = "PGx basado en archivo genómico crudo (Carril 2 · orientativo): requiere confirmación clínica dirigida."
        pgx_lay = "Incluye lectura preliminar de archivo de ADN crudo (pendiente de confirmación en laboratorio clínico)."
    elif has_verbal:
        pgx_status = "verbal_unverified_present"
        pgx_pro = "PGx referido verbalmente sin informe físico (Carril 2 · certeza baja): verificar informe original."
        pgx_lay = "El dato genético fue ingresado de memoria sin informe en mano; conviene confirmarlo."
    else:
        pgx_status = "population_only"
        pgx_pro = "Sin genotipo individual cargado: contexto PGx basado en frecuencias poblacionales CPIC (CC0)."
        pgx_lay = "Sin estudio genético personal cargado (se muestra orientación poblacional general)."

    # Actionable missing-context cues (max 3, clinically meaningful, zero spam)
    cues: list[MissingContextCue] = []
    if unresolved_cnt > 0:
        cues.append(
            MissingContextCue(
                cue_id="unresolved_drugs",
                field_hint="unresolved_drugs",
                impact_level="priority",
                label_pro_es=f"{unresolved_cnt} medicamento(s) sin identificar en catálogo",
                label_lay_es=f"Faltan por reconocer {unresolved_cnt} nombre(s) de tu lista",
                why_it_matters_es="No se pueden descartar interacciones ni duplicidades para medicamentos no reconocidos.",
            )
        )
    if unconfirmed_actionable_pgx:
        genes_txt = ", ".join(dict.fromkeys(p.gene for p in unconfirmed_actionable_pgx[:3]))
        cues.append(
            MissingContextCue(
                cue_id="pgx_confirmation",
                field_hint="pgx_confirmation",
                impact_level="priority",
                label_pro_es=f"Señal PGx sin confirmar ({genes_txt}): valorar prueba dirigida",
                label_lay_es=f"Señal genética preliminar ({genes_txt}) por confirmar con tu médico",
                why_it_matters_es="Los archivos crudos o recuerdos verbales pueden generar falsos positivos y no sustituyen laboratorio clínico.",
            )
        )
    active_inns = {d.inn_en for d in active_drugs}
    if profile.age_band == "0-17" and profile.weight_kg is None and active_drugs:
        cues.append(
            MissingContextCue(
                cue_id="pediatric_weight",
                field_hint="weight_kg",
                impact_level="priority",
                label_pro_es="Peso corporal (kg) no ingresado en paciente pediátrico",
                label_lay_es="Falta el peso en kilos del niño/adolescente",
                why_it_matters_es="En pediatría los topes seguros en mg/kg/día dependen directamente del peso actual.",
            )
        )
    if profile.renal_status == "unspecified" and (
        profile.age_band in ("65-79", "80+") or bool(active_inns & _HIGH_PRIORITY_RENAL_INNS)
    ):
        cues.append(
            MissingContextCue(
                cue_id="renal_unspecified",
                field_hint="renal_status",
                impact_level="moderate",
                label_pro_es="Función renal no verificada con fármacos renales o adulto mayor",
                label_lay_es="Función de los riñones marcada como «no verificada»",
                why_it_matters_es="Conocer si la función renal es normal o reducida cambia topes de dosis en varios fármacos de este esquema.",
            )
        )
    if profile.hepatic_status == "unspecified" and bool(active_inns & _HIGH_PRIORITY_HEPATIC_INNS):
        cues.append(
            MissingContextCue(
                cue_id="hepatic_unspecified",
                field_hint="hepatic_status",
                impact_level="moderate",
                label_pro_es="Función hepática no verificada con fármacos de metabolismo hepático",
                label_lay_es="Función del hígado marcada como «no verificada»",
                why_it_matters_es="La insuficiencia hepática modifica límites seguros en fármacos metabolizados por el hígado.",
            )
        )
    nti_without_dose = [d.inn_es for d in active_drugs if d.inn_en in _NTI_DOSE_SENSITIVE_INNS and not d.raw_dose_text]
    if nti_without_dose and len(cues) < 3:
        cues.append(
            MissingContextCue(
                cue_id="nti_missing_dose",
                field_hint="dose_text",
                impact_level="info",
                label_pro_es=f"Dosis inicial no declarada en fármaco(s) de estrecho margen ({', '.join(nti_without_dose[:2])})",
                label_lay_es=f"Falta indicar la dosis de {', '.join(nti_without_dose[:2])} (opcional)",
                why_it_matters_es="Indicar la dosis exacta permite verificar topes diarios y alertas posológicas al instante.",
            )
        )

    cues = cues[:3]

    # Global testing strategy summary when PGx findings exist
    unique_active_genes = list(dict.fromkeys(p.gene for p in active_pgx_findings if p.actionability_tier != "reference_only"))
    global_strategy: str | None = None
    if unconfirmed_actionable_pgx:
        if len(unique_active_genes) >= 2 and not all(g.startswith("HLA-") for g in unique_active_genes):
            global_strategy = (
                f"Estrategia confirmatoria sugerida: hay {len(unique_active_genes)} farmacogenes activos en el esquema "
                f"({', '.join(unique_active_genes[:4])}). Un panel PGx clínico multigen (con CNV de CYP2D6) "
                "+ tipificación HLA dirigida si aplica suele ser más rápido y económico que pruebas sueltas o un WGS."
            )
        else:
            p0 = unconfirmed_actionable_pgx[0]
            spec0 = get_gene_confirmation_spec(p0.gene)
            global_strategy = (
                f"Estrategia confirmatoria sugerida para {p0.gene}: priorizar prueba dirigida "
                f"({spec0.targeted_test_name_es} · TAT {spec0.typical_tat_es}) en lugar de un WGS."
            )
    elif len(unique_active_genes) >= 3 and pgx_status == "population_only":
        global_strategy = (
            f"Este esquema cruza {len(unique_active_genes)} farmacogenes CPIC ({', '.join(unique_active_genes[:4])}). "
            "Si el equipo clínico decide evaluar farmacogenética, un panel PGx clínico multigen acreditado es "
            "más costo-efectivo que solicitar pruebas aisladas o un WGS."
        )

    # Determine overall qualitative band (strictly deterministic, zero scores)
    if unresolved_cnt > 0 or len(drug_summaries) == 0:
        overall_band: GlobalConfidenceBand = "incomplete_blocking"
        head_pro = f"Certeza incompleta ({curated_cnt}/{total_entered} en Cubo · {unresolved_cnt} sin resolver)"
        head_lay = "Datos incompletos: faltan medicamentos por reconocer"
    elif has_raw or has_verbal or partial_cnt > 0:
        overall_band = "limited_unconfirmed_inputs"
        if has_raw or has_verbal:
            head_pro = f"Certeza limitada: PGx sin confirmar ({curated_cnt}/{total_entered} fármacos en Cubo)"
            head_lay = "Datos por confirmar: señal genética preliminar"
        else:
            head_pro = f"Certeza parcial ({curated_cnt}/{total_entered} en Cubo · {partial_cnt} cobertura en vivo)"
            head_lay = "Cobertura parcial: algunos medicamentos sin perfil completo"
    elif any(c.impact_level in ("priority", "moderate") for c in cues):
        overall_band = "moderate_context_gaps"
        head_pro = f"Certeza moderada ({curated_cnt}/{total_entered} en Cubo · faltan datos de contexto)"
        head_lay = "Buena base, pero faltan algunos datos de tu perfil"
    else:
        overall_band = "high_complete"
        head_pro = f"Certeza alta ({curated_cnt}/{total_entered} en Cubo curado · perfil completo)"
        head_lay = "Calidad de datos: completa para esta revisión"

    live_or_cached = [s.source for s in source_health if s.status in ("live", "cached")]
    if live_or_cached:
        sources_summary = (
            f"Cubo curado local (rev. {knowledge_last_reviewed_iso}) + fuentes oficiales activas: "
            + ", ".join(live_or_cached[:3])
        )
    else:
        sources_summary = (
            f"Cubo curado local determinístico (CPIC CC0, FDA SPL, AEMPS/CIMA · rev. {knowledge_last_reviewed_iso})."
        )

    return DataConfidenceAssessment(
        overall_band=overall_band,
        headline_pro_es=head_pro,
        headline_lay_es=head_lay,
        cube_curated_count=curated_cnt,
        cube_partial_live_count=partial_cnt,
        cube_unresolved_count=unresolved_cnt,
        posology_tier1_count=tier1_pos,
        posology_class_ref_count=class_pos,
        pgx_profile_status=pgx_status,
        pgx_status_summary_pro_es=pgx_pro,
        pgx_status_summary_lay_es=pgx_lay,
        missing_context_cues=cues,
        global_testing_strategy_es=global_strategy,
        official_sources_summary_es=sources_summary,
        knowledge_last_reviewed_iso=knowledge_last_reviewed_iso,
    )
