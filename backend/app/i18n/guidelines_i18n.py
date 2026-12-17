"""Complete English (EN) and Portuguese (PT) original editorial syntheses for all 12 Clinical Guidelines + Local Deltas.

STRICT GOVERNANCE (No-SaMD + Copyright Clean-Room):
- 100% original bibliographic synthesis (zero verbatim society guideline copying).
- Zero restricted commercial/NC source references.
- Zero imperative prescribing/stopping commands in EN or PT.
"""

from __future__ import annotations

from app.i18n.core import SupportedLang
from app.schemas import ClinicalGuidelineLocalDelta, ClinicalGuidelineRef


GUIDELINES_EN: dict[str, dict] = {
    "hypertension_esc_2024": {
        "domain_label_es": "Cardiometabolic · Blood Pressure",
        "title_es": "Hypertension and Elevated Blood Pressure",
        "organization": "ESC 2024 (with AHA/ACC comparative context)",
        "first_line_summary_es": (
            "International guidelines describe initial low-dose combination therapy in a single pill "
            "(ACE inhibitor or ARB paired with a dihydropyridine calcium-channel blocker or thiazide/thiazide-like diuretic) "
            "for most adults with confirmed hypertension, reserving monotherapy for frail adults, advanced age, or orthostatic hypotension."
        ),
        "key_decision_anchors_es": [
            "Confirming diagnosis with validated ambulatory (ABPM) or home blood pressure monitoring (HBPM) is recommended whenever available.",
            "In resistant hypertension (≥3 optimized agents including a diuretic), literature commonly considers spironolactone as a fourth-line option when eGFR and potassium allow.",
            "Beta-blockers are typically prioritized when a compelling comorbid indication exists (coronary disease, heart failure, AF rate control, or pregnancy with labetalol).",
        ],
        "avoid_or_caution_es": [
            "Avoid dual renin-angiotensin system blockade (ACE inhibitor + ARB together) due to higher hyperkalemia and renal risk without net benefit.",
            "Use caution with the 'triple whammy' (ACEi/ARB + diuretic + systemic NSAID such as ibuprofen/naproxen/ketorolac), particularly in older or dehydrated patients.",
            "ACE inhibitors and ARBs are contraindicated in pregnancy; international guidelines reference labetalol, extended-release nifedipine, or methyldopa during gestation.",
        ],
        "monitoring_anchors_es": [
            "Serum creatinine / eGFR and serum potassium (K+) at baseline and 2–4 weeks after starting or titrating ACEi, ARB, or mineralocorticoid antagonists.",
            "Serum sodium (Na+) and potassium after initiating or adjusting thiazide/thiazide-like diuretics.",
        ],
    },
    "heart_failure_af_esc": {
        "domain_label_es": "Cardiology · Heart Failure & Atrial Fibrillation",
        "title_es": "Heart Failure and Atrial Fibrillation",
        "organization": "ESC Heart Failure (2021/2023) & ESC AF (2024)",
        "first_line_summary_es": (
            "In heart failure with reduced ejection fraction (HFrEF), international evidence highlights four foundational disease-modifying pillars "
            "(ARNI or ACEi, evidence-based beta-blocker, mineralocorticoid receptor antagonist, and SGLT2 inhibitor) titrated to tolerance. "
            "In non-valvular atrial fibrillation, guidelines favor direct oral anticoagulants (DOACs) over vitamin K antagonists except for mechanical prosthetic valves or moderate-to-severe mitral stenosis."
        ),
        "key_decision_anchors_es": [
            "SGLT2 inhibitors (dapagliflozin, empagliflozin) carry evidence across the full ejection fraction spectrum (reduced, mildly reduced, and preserved).",
            "In AF, structured thromboembolic risk assessment (e.g., CHA2DS2-VA) and modifiable bleeding risk review guide anticoagulation; aspirin alone does not replace anticoagulation.",
            "Transitioning from an ACE inhibitor to sacubitril/valsartan requires a mandatory 36-hour washout window to prevent angioedema.",
        ],
        "avoid_or_caution_es": [
            "In HFrEF, guidelines advise avoiding non-dihydropyridine calcium-channel blockers (diltiazem, verapamil), thiazolidinediones (pioglitazone), and systemic NSAIDs due to fluid retention and decompensation risk.",
            "Combining oral anticoagulants with NSAIDs or unnecessary antiplatelets substantially increases major bleeding risk.",
            "Verify DOAC dosing against eGFR, body weight, age, and strong CYP3A4/P-gp inhibitors (e.g., clarithromycin, ketoconazole, ritonavir).",
        ],
        "monitoring_anchors_es": [
            "Renal function (eGFR), potassium (K+), and blood pressure following HF pillar titration or loop diuretic adjustments.",
            "Periodic INR for vitamin K antagonists (warfarin/acenocoumarol); periodic eGFR and hemoglobin for DOACs; ECG/QTc for antiarrhythmics; digoxin levels if symptomatic or renal decline occurs.",
        ],
    },
    "dyslipidemia_esc_eas_2025": {
        "domain_label_es": "Cardiometabolic · Lipids & CV Risk",
        "title_es": "Dyslipidemias and Cardiovascular Prevention",
        "organization": "ESC / EAS Dyslipidemias (2025 Update)",
        "first_line_summary_es": (
            "International guidance stratifies global cardiovascular risk and defines tiered LDL-C goals "
            "anchored on appropriately dosed statins, adding ezetimibe (and bempedoic acid or injectable options "
            "in selected scenarios) when targets are unmet or partial statin intolerance arises."
        ),
        "key_decision_anchors_es": [
            "In secondary prevention or very high CV risk, early combination therapy (high-intensity statin + ezetimibe) supports reaching stringent LDL-C targets.",
            "When partial statin intolerance or strong CYP3A4 co-medication occurs, guidelines consider statins with lower CYP3A4 dependence (rosuvastatin, pravastatin, pitavastatin) or lower-intensity statin plus ezetimibe.",
            "European guidelines accept non-fasting lipid panels for most routine follow-ups (unless marked hypertriglyceridemia is present).",
        ],
        "avoid_or_caution_es": [
            "Avoid gemfibrozil alongside any statin due to high rhabdomyolysis risk (fenofibrate carries lower PK interaction risk when a fibrate is needed).",
            "Watch for strong CYP3A4 inhibitors (clarithromycin, itraconazole, ritonavir/cobicistat) paired with simvastatin or atorvastatin; review temporary hold or alternative antimicrobial in consultation.",
            "Consider SLCO1B1 pharmacogenomic variability when recurrent myalgias occur with moderate-to-high dose simvastatin or atorvastatin.",
        ],
        "monitoring_anchors_es": [
            "Lipid profile 6–12 weeks after initiation or regimen change; baseline transaminases, and targeted CPK only if new muscle symptoms arise.",
        ],
    },
    "diabetes_t2_ada_2026": {
        "domain_label_es": "Endocrinology · Type 2 Diabetes",
        "title_es": "Standards of Care in Type 2 Diabetes",
        "organization": "ADA Standards of Care in Diabetes (2025/2026)",
        "first_line_summary_es": (
            "Modern standards integrate glycemic control with end-organ protection: metformin remains foundational for safety and access, "
            "while in people with atherosclerotic cardiovascular disease, heart failure, or chronic kidney disease, guidelines highlight "
            "incorporating SGLT2 inhibitors and/or GLP-1/GIP agonists with proven cardiorenal benefit independent of baseline HbA1c."
        ),
        "key_decision_anchors_es": [
            "Prioritize low-hypoglycemia agents in older, frail, or renally impaired adults (heightened caution with long-acting sulfonylureas such as glyburide/glibenclamide).",
            "Provide clear 'sick-day rules' education (dehydration, vomiting, prolonged fasting, or surgery) for metformin and SGLT2 inhibitor users.",
            "Review gastrointestinal tolerability and gastric emptying effects when titrating GLP-1/GIP agonists (semaglutide, tirzepatide, liraglutide).",
        ],
        "avoid_or_caution_es": [
            "Metformin requires eGFR vigilance: labeling typically prompts review/dose limits below 45 mL/min and avoidance below 30 mL/min due to lactic acidosis risk.",
            "Be vigilant for euglycemic ketoacidosis with SGLT2 inhibitors during acute illness, strict fasting, dehydration, or perioperative periods.",
            "Long-term metformin therapy (especially combined with chronic PPIs) is associated with progressive vitamin B12 depletion.",
        ],
        "monitoring_anchors_es": [
            "HbA1c every 3–6 months depending on stability; eGFR and urine albumin-to-creatinine ratio (uACR) at least annually; periodic vitamin B12 on long-term metformin.",
        ],
    },
    "ckd_kdigo_2024": {
        "domain_label_es": "Nephrology · Chronic Kidney Disease",
        "title_es": "CKD Evaluation, Nephroprotection & Drug Safety",
        "organization": "KDIGO 2024 Clinical Practice Guideline for CKD",
        "first_line_summary_es": (
            "KDIGO 2024 emphasizes combined eGFR and albuminuria (uACR) staging and tiered nephroprotection with RAS blockade (ACEi/ARB), "
            "SGLT2 inhibitors (initiatable down to eGFR ≥20 mL/min per labeling), and non-steroidal mineralocorticoid receptor antagonists "
            "(finerenone) in diabetic CKD with persistent albuminuria and controlled potassium."
        ),
        "key_decision_anchors_es": [
            "A modest, stable early eGFR dip after starting ACEi/ARB or SGLT2 inhibitors is hemodynamic and expected; guidelines distinguish this from progressive acute kidney injury.",
            "Always verify renal dose alignment for renally cleared drugs (metformin, DOACs, gabapentin/pregabalin, colchicine, allopurinol, lithium, digoxin, nitrofurantoin).",
            "Share clear 'sick-day' consultation rules (SADMANS mnemonic: Sulfonylureas, ACEi, Diuretics, Metformin, ARBs, NSAIDs, SGLT2i) for acute dehydration or vomiting.",
        ],
        "avoid_or_caution_es": [
            "Avoid systemic NSAIDs (ibuprofen, naproxen, diclofenac, ketorolac, etoricoxib) in moderate-to-severe CKD due to afferent vasoconstriction and acute eGFR decline.",
            "Avoid nitrofurantoin when eGFR <30 mL/min due to poor urinary concentration and systemic toxicity risk.",
            "Monitor hyperkalemia risk when combining ACEi/ARB with spironolactone, finerenone, trimethoprim, or potassium salt substitutes.",
        ],
        "monitoring_anchors_es": [
            "eGFR (serum creatinine), potassium (K+), and uACR at baseline and 2–4 weeks after initiating or modifying nephroprotective agents.",
        ],
    },
    "asthma_gina_2025": {
        "domain_label_es": "Respiratory · Asthma",
        "title_es": "Global Strategy for Asthma Management and Prevention",
        "organization": "GINA 2025 Global Strategy for Asthma",
        "first_line_summary_es": (
            "GINA emphasizes that asthma is an inflammatory airway condition: it advises against short-acting beta-agonist (SABA, e.g., salbutamol/albuterol) "
            "monotherapy and prioritizes inhaled corticosteroid (ICS)-containing therapy, ideally via Track 1 as-needed ICS-formoterol or MART to cut severe exacerbations."
        ),
        "key_decision_anchors_es": [
            "Check inhaler technique, spacer use when appropriate, and adherence before stepping up ICS doses.",
            "Rinse mouth with water and spit out after each ICS inhalation to reduce oral thrush and dysphonia.",
            "Frequent SABA reliever use (>2 times per week) signals uncontrolled airway inflammation warranting controller review.",
        ],
        "avoid_or_caution_es": [
            "Avoid non-selective beta-blockers (propranolol, timolol including eye drops) in asthma due to severe bronchospasm risk.",
            "Avoid NSAIDs/aspirin in patients with known NSAID-exacerbated respiratory disease (NERD).",
            "Monitor for neuropsychiatric events (mood shifts, nightmares, agitation) in montelukast users and review risk-benefit.",
        ],
        "monitoring_anchors_es": [
            "Symptom control, reliever frequency, inhaler technique, and periodic spirometry; monitor glucose and bone density if frequent systemic steroids are used.",
        ],
    },
    "copd_gold_2025": {
        "domain_label_es": "Respiratory · COPD",
        "title_es": "Global Strategy for Diagnosis and Management of COPD",
        "organization": "GOLD 2025/2026 Report",
        "first_line_summary_es": (
            "GOLD frames initial management in ABE groups based on symptom burden and exacerbation history: long-acting bronchodilators "
            "(LABA and LAMA, often dual LABA+LAMA therapy) form the cornerstone, reserving inhaled corticosteroid addition (triple therapy) "
            "primarily for frequent exacerbators with elevated blood eosinophils."
        ),
        "key_decision_anchors_es": [
            "Blood eosinophil count on CBC (e.g., reference threshold ≥300 cells/µL) helps gauge likelihood of ICS benefit versus pneumonia risk.",
            "Smoking cessation, up-to-date respiratory vaccinations, and pulmonary rehabilitation carry major prognostic impact.",
            "Confirm device compatibility and avoid unintentionally duplicating two LAMA or two LABA inhalers simultaneously.",
        ],
        "avoid_or_caution_es": [
            "Use caution with respiratory depressants (benzodiazepines, opioids) in advanced COPD due to hypoventilation and hypercapnia risk.",
            "Watch cumulative anticholinergic burden (dry mouth, urinary retention, narrow-angle glaucoma) when LAMA inhalers combine with systemic anticholinergics.",
        ],
        "monitoring_anchors_es": [
            "CBC with eosinophil count to inform ICS benefit; periodic spirometry and inhaler technique review at every visit.",
        ],
    },
    "h_pylori_maastricht_vi": {
        "domain_label_es": "Gastroenterology · H. pylori",
        "title_es": "Management and Eradication of Helicobacter pylori",
        "organization": "Maastricht VI / Florence Consensus (2022)",
        "first_line_summary_es": (
            "In regions with high or unknown clarithromycin resistance (>15%), international consensus favors bismuth quadruple therapy "
            "(PPI or P-CAB + bismuth + tetracycline + metronidazole) for 10–14 days or susceptibility-guided regimens, avoiding reuse of previously failed antibiotics."
        ),
        "key_decision_anchors_es": [
            "Potent, sustained acid suppression (e.g., esomeprazole/rabeprazole less affected by CYP2C19 UM, or P-CABs like vonoprazan where available) improves eradication rates.",
            "Full 10–14 day adherence is crucial; proactively explaining harmless expected effects (metallic taste, dark stools/tongue from bismuth) prevents early discontinuation.",
            "Confirm eradication after completion via non-invasive testing (urea breath test or stool antigen) strictly respecting washout windows.",
        ],
        "avoid_or_caution_es": [
            "Avoid alcohol during metronidazole therapy and for at least 48 hours after completion; separate tetracycline and bismuth from dairy, calcium, iron, and antacids.",
            "When regimens include clarithromycin, screen carefully for major CYP3A4/QTc interactions (simvastatin/atorvastatin, colchicine, amlodipine, anticoagulants, antiarrhythmics).",
            "Do not perform eradication testing while taking PPIs or recent antibiotics/bismuth, as false-negative results are frequent.",
        ],
        "monitoring_anchors_es": [
            "Urea breath test or stool antigen ≥4 weeks after finishing antibiotics/bismuth AND ≥14 days off proton pump inhibitors.",
        ],
    },
    "common_infections_who_aware_idsa": {
        "domain_label_es": "Outpatient Infectious Diseases · Stewardship",
        "title_es": "Common Outpatient Infections & WHO AWaRe Framework",
        "organization": "WHO AWaRe Antibiotic Book (2022/2024) & IDSA",
        "first_line_summary_es": (
            "The WHO AWaRe framework prioritizes Access-group narrow-spectrum antibiotics (e.g., nitrofurantoin or fosfomycin for uncomplicated cystitis; "
            "amoxicillin for streptococcal pharyngitis/otitis/mild CAP) and evidence-based short courses, reserving fluoroquinolones (Watch group) only when safer options are unsuitable."
        ),
        "key_decision_anchors_es": [
            "Always verify true beta-lactam or sulfonamide allergy history before empiric selection.",
            "In uncomplicated lower UTI, nitrofurantoin and fosfomycin offer high local efficacy with minimal collateral microbiome disruption.",
            "Screen chronic narrow-therapeutic-index drugs before adding macrolides (clarithromycin), azoles (fluconazole), or trimethoprim/sulfamethoxazole (warfarin, statins, colchicine, ACEi/ARBs).",
        ],
        "avoid_or_caution_es": [
            "Regulatory agencies (FDA/EMA) advise reserving fluoroquinolones (ciprofloxacin, levofloxacin, moxifloxacin) due to tendinopathy, neuropathy, QTc prolongation, and dysglycemia risks.",
            "Trimethoprim/sulfamethoxazole can raise serum potassium and sharply elevate INR in warfarin/acenocoumarol users.",
            "Separate fluoroquinolones and doxycycline by ≥2–4 hours from dairy, calcium, iron, magnesium, and zinc to avoid chelation failure.",
        ],
        "monitoring_anchors_es": [
            "Check INR within 3–5 days when adding antibiotics/azoles to warfarin/acenocoumarol; eGFR before nitrofurantoin; K+ if co-trimoxazole + ACEi/ARB/spironolactone.",
        ],
    },
    "hiv_tb_who_consolidated": {
        "domain_label_es": "Infectious Diseases · HIV & Tuberculosis",
        "title_es": "Antiretroviral Therapy (HIV / PrEP) and Tuberculosis",
        "organization": "WHO Consolidated HIV & TB Guidelines (2024–2025)",
        "first_line_summary_es": (
            "WHO consolidated guidelines establish second-generation integrase-inhibitor regimens (especially TLD: tenofovir disoproxil + lamivudine + dolutegravir, "
            "or bictegravir/TAF regimens) as first-line standard for high genetic barrier and tolerability; in TB co-infection, rifampin/rifampicin mandates strict interaction alignment."
        ),
        "key_decision_anchors_es": [
            "Dolutegravir and bictegravir chelate with polyvalent cations (calcium, iron, magnesium, aluminum, zinc): labeling specifies strict spacing or food-intake rules.",
            "In HIV-TB co-infection with rifampin, guidelines reference twice-daily dolutegravir adjustment and contraindication with bictegravir or boosted regimens (ritonavir/cobicistat).",
            "HLA-B*57:01 screening prior to initiating abacavir is mandatory to prevent potentially fatal hypersensitivity reactions.",
        ],
        "avoid_or_caution_es": [
            "Rifampin, ritonavir, and cobicistat are extreme CYP3A4/UGT/P-gp modifiers: reconcile every concomitant drug (contraceptives, statins, anticoagulants, anticonvulsants, inhaled fluticasone).",
            "Metformin co-administered with dolutegravir or bictegravir warrants tolerability and dose-cap vigilance due to renal OCT2/MATE1 inhibition.",
            "Rilpivirine requires gastric acidity and a meal: proton pump inhibitors are contraindicated with rilpivirine.",
        ],
        "monitoring_anchors_es": [
            "Renal function (creatinine/eGFR and phosphate on TDF), liver panel (ALT/AST/bilirubin on anti-TB drugs), viral load/CD4, and pre-abacavir HLA-B*57:01.",
        ],
    },
    "pgx_cpic_fda_aemps": {
        "domain_label_es": "Precision Medicine · Pharmacogenomics",
        "title_es": "Actionable Pharmacogenomic Biomarkers",
        "organization": "CPIC (CC0) · FDA PGx Table · AEMPS MUH 16/2024",
        "first_line_summary_es": (
            "CPIC guidelines (CC0 public domain), the FDA Table of Pharmacogenetic Associations, and Spain's SNS Biomarker Portfolio classify gene-drug pairs "
            "where pre-emptive testing prevents severe toxicity (DPYD-fluoropyrimidines, HLA-B*57:01-abacavir, HLA-B*58:01-allopurinol, HLA-B*15:02-carbamazepine, TPMT/NUDT15-thiopurines) "
            "or prevents therapeutic failure (CYP2C19-clopidogrel, CYP2D6-codeine/tramadol/tamoxifen)."
        ),
        "key_decision_anchors_es": [
            "Even without an individual genetic test, drug-induced phenoconversion by strong inhibitors (e.g., fluoxetine/paroxetine/bupropion on CYP2D6, or omeprazole/fluconazole on CYP2C19) can reversibly mimic a poor metabolizer.",
            "Allele frequencies vary widely across biogeographical groups, so population context informs vigilance without replacing personal genotyping.",
        ],
        "avoid_or_caution_es": [
            "A population profile never equals an individual genotype: for drugs carrying life-threatening toxicity (fluoropyrimidines, abacavir, thiopurines), regulatory labeling establishes prior genetic testing as the safety standard.",
            "In CYP2D6 ultrarapid metabolizers, codeine and tramadol carry heightened opioid toxicity risk; in poor metabolizers, they lose analgesic efficacy.",
        ],
        "monitoring_anchors_es": [
            "CBC with ANC on thiopurines and fluoropyrimidines; tacrolimus C0 trough; targeted CPK in SLCO1B1-associated myopathy; INR on warfarin.",
        ],
    },
    "ambulatory_thyroid_gout_geriatrics": {
        "domain_label_es": "Primary Care · Thyroid, Gout & Deprescribing",
        "title_es": "Hypothyroidism, Gout & Safe Polypharmacy Deprescribing",
        "organization": "ATA · ACR Gout · USPSTF · FDA/EMA Geriatric Safety",
        "first_line_summary_es": (
            "Brings together high-impact primary-care anchors: consistent levothyroxine timing separated from cations (ATA), treat-to-target urate lowering "
            "with gradual allopurinol titration plus flare prophylaxis in gout (ACR), and structured polypharmacy review in adults ≥65 to lower anticholinergic burden, fall risk, and prescribing cascades."
        ),
        "key_decision_anchors_es": [
            "Levothyroxine: consistent daily timing and ≥4-hour separation from calcium, iron, magnesium, and sucralfate; re-check TSH only after 6–8 weeks following any dose change.",
            "Gout (ACR): do not abruptly interrupt established chronic allopurinol during an acute flare; titrate gradually toward target serum urate adjusted for renal function.",
            "Deprescribing in older adults: periodically review benzodiazepines/Z-drugs, sedating antihistamines, bladder anticholinergics, and long-term PPIs without active indication using gradual guided tapering.",
        ],
        "avoid_or_caution_es": [
            "In adults ≥65 or frail patients, combining ≥3 CNS-active agents (benzodiazepines, opioids, sedating antidepressants, antipsychotics, gabapentinoids) multiplies fall and fracture risk.",
            "Avoid initiating aspirin for primary prevention in adults ≥60 without established cardiovascular disease (USPSTF), balancing bleeding risk.",
            "Watch for high-dose biotin supplements: they interfere with TSH and troponin immunoassays, producing misleading lab values.",
        ],
        "monitoring_anchors_es": [
            "TSH and free T4 6–8 weeks after levothyroxine adjustment; serum uric acid 4–6 weeks after urate-lowering titration; vitamin B12, magnesium, and ferritin on chronic PPIs.",
        ],
    },
    "allergic_rhinitis_urticaria_aria": {
        "domain_label_es": "Allergy · Allergic Rhinitis & Urticaria",
        "title_es": "Allergic Rhinitis & Chronic Urticaria Management",
        "organization": "ARIA (Allergic Rhinitis) & EAACI / GA²LEN (Urticaria · 2024)",
        "first_line_summary_es": (
            "International ARIA and EAACI guidelines position non-sedating second-generation oral H1 antihistamines "
            "(cetirizine, levocetirizine, loratadine, desloratadine, fexofenadine, bilastine, rupatadine) as first-line therapy "
            "for allergic rhinitis and chronic spontaneous urticaria, with intranasal corticosteroids as first-line anchor in persistent nasal congestion."
        ),
        "key_decision_anchors_es": [
            "Prefer second-generation non-sedating H1 antihistamines over sedating first-generation agents for daytime alertness and driving safety.",
            "Fexofenadine and bilastine show markedly reduced absorption with fruit juices (grapefruit, orange, apple); take with plain water.",
            "In persistent moderate-to-severe allergic rhinitis with congestion, daily intranasal corticosteroids provide superior local anti-inflammatory control.",
        ],
        "avoid_or_caution_es": [
            "Avoid routine use of first-generation sedating antihistamines (chlorpheniramine, diphenhydramine, hydroxyzine), especially in adults ≥65 due to sedation and anticholinergic burden.",
            "Avoid combining two different oral H1 antihistamines simultaneously without medical instruction.",
            "Limit topical nasal decongestants (oxymetazoline/xylometazoline) to a few days to avoid rebound rhinitis medicamentosa.",
        ],
        "monitoring_anchors_es": [
            "Clinical control of nasal/skin symptoms, daytime drowsiness, and renal dose adjustment for cetirizine or levocetirizine if eGFR is reduced.",
        ],
    },
}

GUIDELINES_PT: dict[str, dict] = {
    "hypertension_esc_2024": {
        "domain_label_es": "Cardiometabólico · Pressão Arterial",
        "title_es": "Hipertensão Arterial e Pressão Arterial Elevada",
        "organization": "ESC 2024 (com referência comparativa AHA/ACC)",
        "first_line_summary_es": (
            "As diretrizes internacionais descrevem o início habitual com terapia combinada em dose baixa em comprimido único "
            "(IECA ou BRA associado a bloqueador de canal de cálcio di-hidropiridínico ou diurético tiazídico/similar) para a maioria "
            "dos adultos com hipertensão confirmada, reservando monoterapia para idosos frágeis ou hipotensão ortostática."
        ),
        "key_decision_anchors_es": [
            "Recomenda-se confirmar o diagnóstico por MAPA ou MRPA validada sempre que disponível.",
            "Na hipertensão resistente (≥3 fármacos otimizados incluindo diurético), a literatura costuma considerar espironolactona como quarta linha quando TFGe e potássio permitem.",
            "Betabloqueadores são priorizados quando há indicação específica associada (doença coronariana, insuficiência cardíaca, controle de frequência na FA ou gestação com labetalol).",
        ],
        "avoid_or_caution_es": [
            "Evitar bloqueio duplo do sistema renina-angiotensina (IECA + BRA juntos) pelo maior risco de hipercalemia e piora renal sem benefício adicional.",
            "Cautela com o «triplo golpe renal» (IECA/BRA + diurético + AINE como ibuprofeno/naproxeno/cetorolaco), sobretudo em idosos ou desidratação.",
            "IECA e BRA são contraindicados na gestação; diretrizes referenciam labetalol, nifedipino de liberação prolongada ou metildopa.",
        ],
        "monitoring_anchors_es": [
            "Creatinina / TFGe e potássio sérico (K+) no início e em 2–4 semanas após iniciar ou titular IECA, BRA ou antagonistas mineralocorticoides.",
            "Sódio sérico (Na+) e potássio após iniciar ou ajustar tiazídicos.",
        ],
    },
    "heart_failure_af_esc": {
        "domain_label_es": "Cardiologia · Insuficiência Cardíaca e FA",
        "title_es": "Insuficiência Cardíaca e Fibrilação Atrial",
        "organization": "ESC Insuficiência Cardíaca (2021/2023) & ESC FA (2024)",
        "first_line_summary_es": (
            "Na insuficiência cardíaca com fração de ejeção reduzida (ICFEr), as evidências internacionais destacam quatro pilares "
            "modificadores de doença (ARNI ou IECA, betabloqueador com evidência em IC, antagonista mineralocorticoide e inibidor SGLT2). "
            "Na fibrilação atrial não valvar, priorizam-se anticoagulantes orais diretos (DOACs) frente a antagonistas de vitamina K, salvo prótese mecânica ou estenose mitral moderada-grave."
        ),
        "key_decision_anchors_es": [
            "Inibidores SGLT2 (dapagliflozina, empagliflozina) têm respaldo em todo o espectro de fração de ejeção.",
            "Na FA, a estratificação de risco tromboembólico (ex.: CHA2DS2-VA) e de sangramento modificável orienta a anticoagulação; AAS isolado não substitui anticoagulação.",
            "Na transição de IECA para sacubitril/valsartana exige-se período de lavagem obrigatório de 36 horas para prevenir angioedema.",
        ],
        "avoid_or_caution_es": [
            "Na ICFEr, diretrizes recomendam evitar diltiazem, verapamil, pioglitazona e AINEs pelo risco de retenção hídrica e descompensação.",
            "Associar anticoagulante oral com AINE ou antiagregante sem indicação vigente eleva substancialmente o risco de sangramento maior.",
            "Conferir doses de DOACs frente a TFGe, peso, idade e inibidores fortes de CYP3A4/P-gp (claritromicina, cetoconazol, ritonavir).",
        ],
        "monitoring_anchors_es": [
            "Função renal (TFGe), potássio (K+) e pressão arterial após titulação dos pilares da IC ou ajuste de diurético de alça.",
            "INR periódico em varfarina/acenocumarol; TFGe e hemoglobina periódicos em DOACs; ECG/QTc em antiarrítmicos; digoxinemia se sintomas ou declínio renal.",
        ],
    },
    "dyslipidemia_esc_eas_2025": {
        "domain_label_es": "Cardiometabólico · Lípides e Risco CV",
        "title_es": "Dislipidemias e Prevenção Cardiovascular",
        "organization": "ESC / EAS Dislipidemias (Atualização 2025)",
        "first_line_summary_es": (
            "A abordagem internacional estratifica o risco cardiovascular global e propõe metas escalonadas de LDL-c "
            "com estatinas de intensidade adequada como base, associando ezetimiba (e ácido bempedoico ou terapias injetáveis "
            "em cenários selecionados) quando as metas não são atingidas ou há intolerância."
        ),
        "key_decision_anchors_es": [
            "Na prevenção secundária ou risco muito alto, a combinação precoce (estatina de alta intensidade + ezetimiba) facilita alcançar metas rigorosas de LDL-c.",
            "Em intolerância parcial ou uso de inibidores de CYP3A4, diretrizes contemplam estatinas menos dependentes de CYP3A4 (rosuvastatina, pravastatina, pitavastatina) ou associação com ezetimiba.",
            "Diretrizes europeias admitem perfil lipídico sem jejum estrito na maioria dos controles de rotina (salvo hipertrigliceridemia acentuada).",
        ],
        "avoid_or_caution_es": [
            "Evitar genfibrozila junto a qualquer estatina pelo alto risco de rabdomiólise (fenofibrato apresenta menor interação PK quando um fibrato é necessário).",
            "Atenção a inibidores fortes de CYP3A4 (claritromicina, itraconazol, ritonavir/cobicistate) com sinvastatina ou atorvastatina.",
            "Considerar variabilidade farmacogenômica SLCO1B1 diante de mialgias recorrentes com sinvastatina ou atorvastatina.",
        ],
        "monitoring_anchors_es": [
            "Perfil lipídico em 6–12 semanas após início ou ajuste; transaminases basais e CPK direcionada apenas se surgirem sintomas musculares novos.",
        ],
    },
    "diabetes_t2_ada_2026": {
        "domain_label_es": "Endocrinologia · Diabetes Tipo 2",
        "title_es": "Padrões de Cuidado no Diabetes Mellitus Tipo 2",
        "organization": "ADA Standards of Care in Diabetes (2025/2026)",
        "first_line_summary_es": (
            "As diretrizes atuais integram controle glicêmico com proteção de órgão-alvo: metformina permanece fundamental pela segurança e acesso, "
            "enquanto em pessoas com doença cardiovascular aterosclerótica, insuficiência cardíaca ou doença renal crônica recomenda-se incluir "
            "inibidores SGLT2 e/ou agonistas GLP-1/GIP com benefício cardiorrenal comprovado independentemente da HbA1c basal."
        ),
        "key_decision_anchors_es": [
            "Priorizar fármacos com baixo risco de hipoglicemia em idosos, frágeis ou com DRC (cautela especial com sulfonilureias de longa ação como glibenclamida).",
            "Orientar sobre «regras de dias de doença» (desidratação, vômitos, jejum prolongado ou cirurgia) em usuários de metformina e inibidores SGLT2.",
            "Acompanhar tolerabilidade gastrointestinal ao titular agonistas GLP-1/GIP (semaglutida, tirzepatida, liraglutida).",
        ],
        "avoid_or_caution_es": [
            "Metformina exige vigilância da TFGe: bulas costumam apontar revisão/limite de dose abaixo de 45 mL/min e evitar abaixo de 30 mL/min por risco de acidose láctica.",
            "Atenção à cetoacidose euglicêmica com inibidores SGLT2 durante jejum estrito, desidratação aguda ou perioperatório.",
            "Uso prolongado de metformina (sobretudo junto a IBP crônico) associa-se à redução progressiva de vitamina B12.",
        ],
        "monitoring_anchors_es": [
            "HbA1c a cada 3–6 meses conforme estabilidade; TFGe e relação albumina/creatinina urinária anual; vitamina B12 periódica em uso prolongado de metformina.",
        ],
    },
    "ckd_kdigo_2024": {
        "domain_label_es": "Nefrologia · Doença Renal Crônica",
        "title_es": "Avaliação, Nefroproteção e Segurança Farmacológica na DRC",
        "organization": "KDIGO 2024 Clinical Practice Guideline for CKD",
        "first_line_summary_es": (
            "KDIGO 2024 propõe estadiamento conjunto por TFGe e albuminúria (RAC) e nefroproteção escalonada com bloqueio do SRAA (IECA/BRA), "
            "inibidores SGLT2 (iniciáveis até TFGe ≥20 mL/min conforme bula) e antagonistas mineralocorticoides não esteroidais (finerenona) "
            "na DRC diabética com albuminúria persistente e potássio controlado."
        ),
        "key_decision_anchors_es": [
            "Uma queda inicial discreta e estável da TFGe após iniciar IECA/BRA ou SGLT2 é hemodinâmica e esperada, diferenciando-se de lesão renal aguda progressiva.",
            "Revisar sempre ajuste renal de fármacos de eliminação crítica (metformina, DOACs, gabapentina/pregabalina, colchicina, alopurinol, lítio, digoxina, nitrofurantoína).",
            "Combinar orientações claras para «dias de doença» (regra SADMANS) para consultar precocemente em caso de diarreia ou vômitos intensos.",
        ],
        "avoid_or_caution_es": [
            "Evitar AINEs sistêmicos (ibuprofeno, naproxeno, diclofenaco, cetorolaco, etoricoxibe) na DRC moderada-grave pelo risco de piora aguda da TFGe.",
            "Evitar nitrofurantoína com TFGe <30 mL/min por baixa eficácia urinária e toxicidade sistêmica.",
            "Vigiar hipercalemia ao combinar IECA/BRA com espironolactona, finerenona, trimetoprima ou substitutos de sal com potássio.",
        ],
        "monitoring_anchors_es": [
            "TFGe (creatinina sérica), potássio (K+) e albuminúria (RAC) no início e 2–4 semanas após modificar nefroprotetores.",
        ],
    },
    "asthma_gina_2025": {
        "domain_label_es": "Respiratório · Asma",
        "title_es": "Estratégia Global para Manejo e Prevenção da Asma",
        "organization": "GINA 2025 Global Strategy for Asthma",
        "first_line_summary_es": (
            "A GINA reforça que a asma é uma doença inflamatória: desaconselha o uso isolado de SABA (salbutamol) e prioriza "
            "inaladores com corticoide inalatório (CI), preferencialmente na via CI-formoterol sob demanda ou terapia MART para reduzir exacerbações graves."
        ),
        "key_decision_anchors_es": [
            "Conferir técnica inalatória, uso de espaçador quando indicado e adesão antes de elevar a dose de corticoide inalatório.",
            "Enxaguar a boca com água e cuspir após cada inalação de CI para prevenir candidíase oral e rouquidão.",
            "Uso frequente de salbutamol de resgate (>2 vezes/semana) sinaliza inflamação não controlada.",
        ],
        "avoid_or_caution_es": [
            "Evitar betabloqueadores não seletivos (propranolol, timolol inclusive colírio) na asma por risco de broncoespasmo grave.",
            "Evitar AINEs/AAS em pacientes com histórico de doença respiratória exacerbada por AINE.",
            "Vigiar eventos neuropsiquiátricos (mudanças de humor, pesadelos, agitação) em usuários de montelucaste.",
        ],
        "monitoring_anchors_es": [
            "Controle clínico de sintomas, frequência de resgate, técnica inalatória e espirometria periódica.",
        ],
    },
    "copd_gold_2025": {
        "domain_label_es": "Respiratório · DPOC",
        "title_es": "Estratégia Global para Diagnóstico e Manejo da DPOC",
        "organization": "GOLD 2025/2026 Report",
        "first_line_summary_es": (
            "A GOLD organiza a abordagem inicial nos grupos ABE segundo sintomas e histórico de exacerbações: broncodilatadores "
            "de longa ação (LABA e LAMA, frequentemente em dupla broncodilatação LABA+LAMA) formam a base, reservando a adição de "
            "corticoide inalatório (terapia tripla) principalmente para exacerbadores frequentes com eosinófilos elevados."
        ),
        "key_decision_anchors_es": [
            "Contagem de eosinófilos no hemograma (ex.: referência ≥300 células/µL) ajuda a estimar o benefício de adicionar CI frente ao risco de pneumonia.",
            "Cessação do tabagismo, vacinação respiratória em dia e reabilitação pulmonar têm impacto prognóstico decisivo.",
            "Evitar duplicar dois dispositivos LAMA ou dois LABA simultaneamente.",
        ],
        "avoid_or_caution_es": [
            "Cautela com depressores respiratórios (benzodiazepínicos, opioides) na DPOC avançada pelo risco de hipoventilação e hipercapnia.",
            "Vigiar carga anticolinérgica acumulada ao somar LAMA a anticolinérgicos sistêmicos.",
        ],
        "monitoring_anchors_es": [
            "Hemograma com eosinófilos, espirometria periódica e revisão da técnica inalatória em cada consulta.",
        ],
    },
    "h_pylori_maastricht_vi": {
        "domain_label_es": "Gastroenterologia · H. pylori",
        "title_es": "Manejo e Erradicação de Helicobacter pylori",
        "organization": "Consenso Maastricht VI / Florença (2022)",
        "first_line_summary_es": (
            "Em regiões com resistência alta ou desconhecida à claritromicina (>15%), o consenso internacional favorece a terapia "
            "quádrupla com bismuto (IBP ou P-CAB + bismuto + tetraciclina + metronidazol) por 10–14 dias ou esquemas guiados por "
            "suscetibilidade, evitando repetir antibióticos já falhos."
        ),
        "key_decision_anchors_es": [
            "Supressão ácida potente e sustentada (esomeprazol/rabeprazol ou P-CAB como vonoprazana conforme disponibilidade) melhora as taxas de erradicação.",
            "Adesão completa aos 10–14 dias é crucial; antecipar efeitos benignos esperados (gosto metálico, fezes/língua escuras pelo bismuto) evita abandono precoce.",
            "Confirmar erradicação por teste não invasivo (teste respiratório ou antígeno fecal) respeitando rigorosamente os prazos de pausa.",
        ],
        "avoid_or_caution_es": [
            "Evitar álcool durante o metronidazol e por pelo menos 48 horas após o término; separar tetraciclina e bismuto de laticínios, cálcio, ferro e antiácidos.",
            "Quando o esquema inclui claritromicina, revisar interações maiores por CYP3A4/QTc (estatinas, colchicina, anlodipino, anticoagulantes, antiarrítmicos).",
            "Não realizar o exame de controle em uso de IBP ou antibióticos recentes: gera falsos negativos frequentes.",
        ],
        "monitoring_anchors_es": [
            "Teste respiratório ou antígeno fecal ≥4 semanas após antibióticos/bismuto E ≥14 dias sem IBP.",
        ],
    },
    "common_infections_who_aware_idsa": {
        "domain_label_es": "Infectologia Ambulatorial · Uso Racional",
        "title_es": "Infecções Ambulatoriais Frequentes e Guia AWaRe OMS",
        "organization": "OMS Livro AWaRe (2022/2024) & IDSA",
        "first_line_summary_es": (
            "O marco OMS AWaRe prioriza antibióticos do grupo Access (espectro estreito, menor pressão de resistência, ex.: nitrofurantoína "
            "ou fosfomicina em cistite não complicada; amoxicilina em faringite/otite/PAC leve) e ciclos curtos baseados em evidências, "
            "reservando fluoroquinolonas (grupo Watch) para situações sem alternativa mais segura."
        ),
        "key_decision_anchors_es": [
            "Confirmar sempre histórico verdadeiro de alergia a betalactâmicos ou sulfonamidas antes da escolha empírica.",
            "Na cistite não complicada, nitrofurantoína e fosfomicina oferecem alta eficácia local com menor impacto colateral na microbiota.",
            "Revisar fármacos crônicos de margem estreita antes de associar macrolídeos (claritromicina), azólicos (fluconazol) ou sulfametoxazol-trimetoprima.",
        ],
        "avoid_or_caution_es": [
            "Agências reguladoras (FDA/EMA/ANVISA) alertam para reservar fluoroquinolonas pelo risco de tendinopatia, neuropatia, prolongamento de QTc e alterações glicêmicas.",
            "Sulfametoxazol + trimetoprima pode elevar o potássio sérico e o INR em usuários de varfarina.",
            "Separar fluoroquinolonas e doxiciclina por ≥2–4 horas de laticínios, cálcio, ferro, magnésio e zinco.",
        ],
        "monitoring_anchors_es": [
            "INR em 3–5 dias ao associar antibiótico/azólico à varfarina; TFGe antes de nitrofurantoína; K+ se cotrimoxazol + IECA/BRA/espironolactona.",
        ],
    },
    "hiv_tb_who_consolidated": {
        "domain_label_es": "Infectologia Especializada · HIV e Tuberculose",
        "title_es": "Terapia Antirretroviral (HIV / PrEP) e Tuberculose",
        "organization": "OMS Diretrizes Consolidadas HIV & TB (2024–2025)",
        "first_line_summary_es": (
            "As diretrizes consolidadas da OMS estabelecem esquemas baseados em inibidores de integrase de segunda geração "
            "(especialmente TLD: tenofovir desoproxila + lamivudina + dolutegravir, ou bictegravir/TAF) como primeira linha por alta barreira genética; "
            "na coinfecção com tuberculose, a rifampicina exige conciliação rigorosa de interações."
        ),
        "key_decision_anchors_es": [
            "Dolutegravir e bictegravir sofrem quelação com cátions polivalentes (cálcio, ferro, magnésio, alumínio, zinco): bulas detalham regras específicas de separação ou administração com alimentos.",
            "Na coinfecção TB + HIV com rifampicina, a literatura referencia ajuste de dolutegravir (50 mg 12/12 h) e contraindicação com bictegravir ou potenciadores (ritonavir/cobicistate).",
            "Antes de iniciar abacavir, o teste farmacogenômico HLA-B*57:01 é mandatório para prevenir hipersensibilidade grave.",
        ],
        "avoid_or_caution_es": [
            "Rifampicina, ritonavir e cobicistate são modificadores extremos de CYP3A4/UGT/P-gp: conciliar toda medicação concomitante (anticoncepcionais, estatinas, anticoagulantes, fluticasona inalatória).",
            "Metformina junto a dolutegravir ou bictegravir requer atenção a limites de dose e tolerabilidade por inibição renal de OCT2/MATE1.",
            "Rilpivirina requer acidez gástrica e refeição: inibidores da bomba de prótons são contraindicados com rilpivirina.",
        ],
        "monitoring_anchors_es": [
            "Função renal (creatinina/TFGe e fosfato em TDF), perfil hepático (ALT/AST/bilirrubina em anti-TB), carga viral/CD4 e HLA-B*57:01 antes de abacavir.",
        ],
    },
    "pgx_cpic_fda_aemps": {
        "domain_label_es": "Medicina de Precisão · Farmacogenômica",
        "title_es": "Biomarcadores Farmacogenômicos Acionáveis",
        "organization": "CPIC (CC0) · FDA PGx Table · AEMPS MUH 16/2024",
        "first_line_summary_es": (
            "As diretrizes CPIC (domínio público CC0), a tabela FDA de associações farmacogenômicas e a Carteira Comum Europeia "
            "classificam pares gene-fármaco nos quais a genotipagem preventiva evita toxicidades graves (DPYD-fluoropirimidinas, "
            "HLA-B*57:01-abacavir, HLA-B*58:01-alopurinol, HLA-B*15:02-carbamazepina, TPMT/NUDT15-tiopurinas) ou falha terapêutica (CYP2C19-clopidogrel, CYP2D6-codeína/tramadol)."
        ),
        "key_decision_anchors_es": [
            "Mesmo sem teste genético individual, a fenoconversão por inibidores potentes (ex.: fluoxetina/paroxetina/bupropiona sobre CYP2D6 ou omeprazol/fluconazol sobre CYP2C19) pode converter um metabolizador normal em lento de forma reversível.",
            "Frequências alélicas variam bastante entre populações, portanto a referência populacional orienta vigilância sem substituir um teste genético pessoal.",
        ],
        "avoid_or_caution_es": [
            "Perfil populacional nunca equivale a genótipo individual: para fármacos de toxicidade potencialmente fatal (fluoropirimidinas, abacavir, tiopurinas), as bulas estabelecem testagem prévia como padrão de segurança.",
            "Em metabolizadores ultrarrápidos de CYP2D6, codeína e tramadol elevam o risco de toxicidade opioide; em metabolizadores lentos perdem eficácia analgésica.",
        ],
        "monitoring_anchors_es": [
            "Hemograma com neutrófilos (RAN) em tiopurinas e fluoropirimidinas; tacrolimo vale C0; CPK direcionada em miopatia associada a SLCO1B1; INR em varfarina.",
        ],
    },
    "ambulatory_thyroid_gout_geriatrics": {
        "domain_label_es": "Atenção Primária · Tireoide, Gota e Desprescrição",
        "title_es": "Hipotireoidismo, Gota e Desprescrição Segura na Polifarmácia",
        "organization": "ATA · ACR Gota · USPSTF · Segurança Geriátrica FDA/EMA",
        "first_line_summary_es": (
            "Reúne pilares de atenção primária: administração constante de levotiroxina separada de cátions (ATA), estratégia treat-to-target "
            "com titulação gradual de alopurinol e profilaxia anti-inflamatória na gota (ACR), e revisão periódica de polifarmácia em idosos ≥65 anos "
            "para reduzir carga anticolinérgica, risco de quedas e cascatas de prescrição."
        ),
        "key_decision_anchors_es": [
            "Levotiroxina: constância diária e separação ≥4 horas de cálcio, ferro, magnésio e sucralfato; reavaliar TSH apenas após 6–8 semanas de cada ajuste.",
            "Gota (ACR): não interromper alopurinol crônico durante uma crise aguda; titular gradualmente até a meta de ácido úrico considerando a função renal.",
            "Desprescrição em idosos: revisar periodicamente benzodiazepínicos/drogas Z, anti-histamínicos sedativos, anticolinérgicos urinários e IBPs sem indicação ativa, sempre com retirada gradual orientada.",
        ],
        "avoid_or_caution_es": [
            "Em idosos ≥65 anos ou frágeis, combinar ≥3 fármacos de ação no SNC multiplica o risco de quedas e fraturas.",
            "Evitar iniciar AAS para prevenção primária em adultos ≥60 anos sem doença cardiovascular estabelecida (USPSTF), ponderando risco hemorrágico.",
            "Atenção a suplementos de biotina em altas doses: interferem em imunoensaios de TSH e troponina simulando resultados falsos.",
        ],
        "monitoring_anchors_es": [
            "TSH e T4 livre 6–8 semanas após ajuste de levotiroxina; ácido úrico 4–6 semanas após titular alopurinol/febuxostate; B12, magnésio e ferritina em IBP crônico.",
        ],
    },
    "allergic_rhinitis_urticaria_aria": {
        "domain_label_es": "Alergia · Rinite Alérgica e Urticária",
        "title_es": "Manejo da Rinite Alérgica e Urticária Crônica",
        "organization": "ARIA (Rinite Alérgica) & EAACI / GA²LEN (Urticária · 2024)",
        "first_line_summary_es": (
            "As diretrizes internacionais ARIA e EAACI posicionam anti-histamínicos H1 orais de segunda geração não sedantes "
            "(cetirizina, levocetirizina, loratadina, desloratadina, fexofenadina, bilastina, rupatadina) como primeira linha em rinite "
            "alérgica e urticária crônica, reservando corticoide intranasal como pilar na rinite persistente com congestão."
        ),
        "key_decision_anchors_es": [
            "Preferir anti-histamínicos de 2.ª geração não sedantes em vez de 1.ª geração para preservar alerta diurno e segurança ao dirigir.",
            "Fexofenadina e bilastina têm absorção reduzida com sucos cítricos (toranja, laranja, maçã); tomar com água.",
            "Na rinite persistente moderada-grave com obstrução nasal, o corticoide intranasal diário oferece maior controle anti-inflamatório.",
        ],
        "avoid_or_caution_es": [
            "Evitar uso rotineiro de anti-histamínicos sedantes de 1.ª geração (clorfenamina, difenidramina, hidroxizina), especialmente em idosos ≥65 anos.",
            "Evitar duplicar dois anti-histamínicos orais simultaneamente sem orientação médica.",
            "Limitar descongestionantes nasais tópicos a poucos dias para evitar rinite medicamentosa de rebote.",
        ],
        "monitoring_anchors_es": [
            "Controle clínico dos sintomas nasais/cutâneos, sonolência diurna e ajuste renal de cetirizina/levocetirizina se TFGe reduzida.",
        ],
    },
}

from app.data.country_health_systems import COUNTRY_HEALTH_SYSTEMS as _CHS_34

_LOCAL_COUNTRY_NAMES_EN: dict[str, str] = {
    **{iso: s.country_name_en for iso, s in _CHS_34.items()},
    "RL": "Latin America (Regional Reference)",
    "GL": "International Reference",
}
_LOCAL_COUNTRY_NAMES_PT: dict[str, str] = {
    **{iso: s.country_name_pt for iso, s in _CHS_34.items()},
    "RL": "América Latina (Referência Regional)",
    "GL": "Referência Internacional",
}

_LOCAL_AUTHORITY_SHORT_EN: dict[str, str] = {
    **{iso: s.formulary_short for iso, s in _CHS_34.items()},
    "CL": "MINSAL / GES / Primary Care",
    "ES": "GuíaSalud / AEMPS IPT / PRAN / SNS",
    "MX": "CENETEC / GPC / CNIS",
    "CO": "MinSalud / RIAS / IETS / PBS",
    "AR": "MSAL / Remediar / PAMI",
    "PE": "MINSA / IETSI / PNUME",
    "BR": "CONITEC / PCDT / SUS / RENAME",
    "PT": "DGS / INFARMED / SNS",
    "GB": "NICE / NHS",
    "US": "ACC-AHA / ADA / USPSTF / FDA",
}

_LOCAL_AUTHORITY_SHORT_PT: dict[str, str] = {
    **{iso: s.formulary_short for iso, s in _CHS_34.items()},
    "CL": "MINSAL / GES / APS",
    "ES": "GuíaSalud / AEMPS IPT / PRAN / SNS",
    "MX": "CENETEC / GPC / CNIS",
    "CO": "MinSalud / RIAS / IETS / PBS",
    "AR": "MSAL / Remediar / PAMI",
    "PE": "MINSA / IETSI / PNUME",
    "BR": "CONITEC / PCDT / SUS / RENAME",
    "PT": "DGS / INFARMED / SNS",
    "GB": "NICE / NHS",
    "US": "ACC-AHA / ADA / USPSTF / FDA",
}


def _localize_delta(delta: ClinicalGuidelineLocalDelta, lang: SupportedLang) -> ClinicalGuidelineLocalDelta:
    if lang == "es":
        return delta
    iso = delta.country_iso2.upper()
    if lang == "en":
        c_name = _LOCAL_COUNTRY_NAMES_EN.get(iso, delta.country_name_es)
        if iso == "GB" and "NG136" in delta.program_label_es:
            return delta.model_copy(update={
                "country_name_es": c_name,
                "formulary_alignment_es": "NICE NG136 stratifies Step 1 by age/ancestry (<55y or T2DM: ACEi/ARB; ≥55y or African/Caribbean heritage without T2DM: CCB) and confirms diagnosis via ABPM/HBPM.",
                "key_local_nuances_es": ["Unlike ESC 2024 (broad initial dual therapy), NICE NG136 favors sequential step-up confirmed with ambulatory blood pressure monitoring."],
            })
        if iso == "GB" and "NG28" in delta.program_label_es:
            return delta.model_copy(update={
                "country_name_es": c_name,
                "formulary_alignment_es": "Metformin + early SGLT2 inhibitor in adults with established CVD, chronic heart failure, or high 10-year QRISK2/3 (≥10%).",
                "key_local_nuances_es": ["NICE integrates 10-year cardiovascular risk scoring to introduce SGLT2 inhibitors early alongside metformin."],
            })
        if iso == "US" and (
            "High Blood Pressure" in delta.program_label_es
            or "Presión Arterial" in delta.program_label_es
            or "ACC/AHA" in delta.program_label_es
        ):
            return delta.model_copy(update={
                "country_name_es": c_name,
                "program_label_es": "ACC/AHA High Blood Pressure Guideline · FDA DailyMed Labels",
                "formulary_alignment_es": "First-line thiazides (chlorthalidone/indapamide/HCTZ), CCB, ACEi, or ARB; Stage 1 hypertension threshold at ≥130/80 mmHg.",
                "key_local_nuances_es": ["Verify official FDA DailyMed SPL labeling for Boxed Warnings and renal dose guidance."],
            })
        if iso == "US" and "ADA" in delta.program_label_es:
            return delta.model_copy(update={
                "country_name_es": c_name,
                "formulary_alignment_es": "Broad adoption of cardiorenal SGLT2i and dual GLP-1/GIP agonists; verify insurance formulary / prior authorization coverage to avoid cost-related interruption.",
                "key_local_nuances_es": ["Consult FDA DailyMed labeling for perioperative cautions (GLP-1 delayed gastric emptying / SGLT2i ketoacidosis)."],
            })
        if iso == "RL":
            return delta.model_copy(update={
                "country_name_es": c_name,
                "authority_name_es": "PAHO / WHO · HEARTS in the Americas",
                "program_label_es": "HEARTS Clinical Pathway & WHO Essential Medicines List",
                "formulary_alignment_es": "Prioritizes proven essential generic agents (enalapril/losartan, amlodipine, hydrochlorothiazide, metformin, statins, budesonide, TLD) widely stocked in public systems.",
                "key_local_nuances_es": [
                    "For countries without a dedicated local delta in this edition, PAHO/WHO HEARTS provides a standardized primary-care framework.",
                    "Always verify national formulary coverage and regulatory availability in the selected country.",
                ],
            })
        if iso == "GL":
            return delta.model_copy(update={
                "country_name_es": c_name,
                "authority_name_es": "WHO · Model List of Essential Medicines (EML)",
                "program_label_es": "WHO Essential Medicines List & Global Clinical Reference",
                "formulary_alignment_es": "Harmonized global reference to reconcile therapeutic options against local regulatory registration and formulary access.",
                "key_local_nuances_es": [
                    "Cross-check international recommendations with national regulatory labeling, drug availability, and local clinical guidance.",
                ],
            })
        return delta.model_copy(update={
            "country_name_es": c_name,
            "program_label_es": f"{delta.program_label_es} ({c_name})",
            "formulary_alignment_es": (
                f"Local public-system context ({c_name} · {delta.authority_name_es}): apply the core international guideline while confirming local formulary availability, reimbursement criteria, and national health portal guidance."
            ),
            "key_local_nuances_es": [
                f"Consult the official portal of {delta.authority_name_es} for current national protocols, coverage criteria, and biosimilar/generic dispensing rules.",
            ],
        })

    # Portuguese (PT)
    c_name_pt = _LOCAL_COUNTRY_NAMES_PT.get(iso, delta.country_name_es)
    if iso == "BR":
        return delta.model_copy(update={
            "country_name_es": c_name_pt,
            "authority_name_es": "Ministério da Saúde (SUS) · CONITEC / RENAME",
            "formulary_alignment_es": (
                "Acesso gratuito via SUS / Farmácia Popular conforme RENAME e PCDT vigentes "
                "(ex.: anti-hipertensivos, antidiabéticos, estatinas e broncodilatadores da atenção primária)."
            ),
            "key_local_nuances_es": [
                "Consultar o portal da CONITEC (PCDT/SUS) e a lista RENAME para critérios clínicos de acesso gratuito na UBS e no componente especializado (CEAF).",
            ],
        })
    if iso == "PT":
        return delta.model_copy(update={
            "country_name_es": c_name_pt,
            "authority_name_es": "Direção-Geral da Saúde (DGS) · INFARMED / SNS",
            "formulary_alignment_es": (
                "Alinhamento direto com diretrizes europeias (ESC) e prescrição por Denominação Comum Internacional (DCI) com comparticipação no SNS."
            ),
            "key_local_nuances_es": [
                "Consultar o portal INFARMED (Infomed) e as Normas da DGS para confirmar RCM/FI oficiais e escalões de comparticipação.",
            ],
        })
    if iso == "RL":
        return delta.model_copy(update={
            "country_name_es": c_name_pt,
            "authority_name_es": "OPAS / OMS · Iniciativa HEARTS nas Américas",
            "program_label_es": "Via Clínica HEARTS & Lista Modelo OMS de Medicamentos Essenciais",
            "formulary_alignment_es": "Prioriza genéricos essenciais de eficácia comprovada disponíveis em redes públicas.",
            "key_local_nuances_es": [
                "Para países sem delta específico carregado nesta versão, a via clínica OPAS/OMS HEARTS oferece referência padronizada na atenção primária.",
                "Confirmar sempre a cobertura vigente na relação nacional de medicamentos essenciais do país selecionado.",
            ],
        })
    if iso == "GL":
        return delta.model_copy(update={
            "country_name_es": c_name_pt,
            "authority_name_es": "OMS · Lista Modelo de Medicamentos Essenciais (EML)",
            "program_label_es": "Lista OMS de Medicamentos Essenciais & Referência Global",
            "formulary_alignment_es": "Referência internacional harmonizada para conciliar alternativas conforme registro e acesso locais.",
            "key_local_nuances_es": [
                "Confrontar recomendações internacionais com o registro sanitário e protocolos clínicos oficiais vigentes no país.",
            ],
        })
    return delta.model_copy(update={
        "country_name_es": c_name_pt,
        "formulary_alignment_es": (
            f"Contexto sanitário local ({c_name_pt} · {delta.authority_name_es}): aplicar a diretriz internacional de base verificando disponibilidade no formulário oficial local e critérios de acesso."
        ),
        "key_local_nuances_es": [
            f"Consultar o portal oficial de {delta.authority_name_es} para confirmar protocolos vigentes e cobertura local.",
        ],
    })


def localize_guideline_ref(item: ClinicalGuidelineRef, lang: SupportedLang) -> ClinicalGuidelineRef:
    """Apply full EN or PT overlay to a ClinicalGuidelineRef (preserving ES cleanly when lang=='es')."""
    if lang == "es":
        return item
    table = GUIDELINES_EN if lang == "en" else GUIDELINES_PT
    override = table.get(item.guideline_id)
    updates: dict = {}
    if override:
        updates.update(override)
    if item.local_delta is not None:
        updates["local_delta"] = _localize_delta(item.local_delta, lang)
    return item.model_copy(update=updates)


def localize_supported_local_countries(items: list[dict[str, str]], lang: SupportedLang) -> list[dict[str, str]]:
    if lang == "es":
        return items
    name_map = _LOCAL_COUNTRY_NAMES_EN if lang == "en" else _LOCAL_COUNTRY_NAMES_PT
    auth_map = _LOCAL_AUTHORITY_SHORT_EN if lang == "en" else _LOCAL_AUTHORITY_SHORT_PT
    return [
        {
            "iso2": row["iso2"],
            "name_es": name_map.get(row["iso2"], row["name_es"]),
            "authority_short_es": auth_map.get(row["iso2"], row["authority_short_es"]),
        }
        for row in items
    ]


def _hydrate_guidelines_i18n_packs() -> None:
    from app.data.guideline_registry import apply_packs_to_guidelines_i18n

    apply_packs_to_guidelines_i18n(GUIDELINES_EN, GUIDELINES_PT)


_hydrate_guidelines_i18n_packs()
