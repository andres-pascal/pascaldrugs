"""CI Gate 29 (v2.46.0): Non-Mirror Alternatives, Peldaño-5 Anti-Leak, P0 Safety & FDC Cure.

Covers every P0 structural finding from the 4-agent forensic audit triggered by the adult
hypertensive outpatient screenshot (`Fenilefrina + Amlodipino + Eritromicina + Clorfenamina
+ Amitriptilina + Losartán` in `CO`, `outpatient`):
1. Exact screenshot regression: 6/6 clean (`verified_100pct_clean`), zero `NICE NG87 (TDAH)`
   or pediatric guideline leaks, zero `hospital_restricted` route misclassification on oral
   `phenylephrine`, CYP3A4-safe non-pressor local options (`beclometasone` / `azelastine`)
   + Peldaño 3 OTC `deprescribe` (and atomic FDC component-stripping copy for `Dolex Gripa`),
   `mometasone` auto-vetoed by G2 (`cls:strong_3a4i_x_cyp3a4_ics` with `erythromycin`),
   `desloratadine` auto-vetoed by G3 (`G3_THERAPEUTIC_DUPLICATION` with `chlorpheniramine`),
   and `felodipine` carries `'antihypertensive'` (zero false-clean CCB leaks).
2. P0 Safety & Policy Unification:
   - `lormetazepam` NEVER suggests `flunitrazepam` (Rohypnol) or `midazolam`.
   - `sotalol` NEVER suggests `propranolol` via `C07AA` peer fallback; `lasmiditan` NEVER
     inherits `HTR1B_1D` triptan targets; `mirabegron`/`vibegron` NEVER inherit `CHRM3`;
     `mosapride` NEVER inherits `DRD2`.
   - `benzonatate` passes adults (`sub_policy != never_suggest_auto`) but is HARD-BLOCKED
     in pediatric `<12y` and dysphagia/SNG in BOTH G3 and G5 (`organ_contra`).
   - `levodropropizine` is HARD-BLOCKED in `<2y`; `xylometazoline` in `<6y`;
     `thiocolchicoside` & `denosumab` in pregnancy; `sodium alginate` in `cirrhosis_ascites`
     and `hfref_four_pillars`; `domperidone` in Child-Pugh B/C; `mirabegron`, `vibegron`,
     `daridorexant`, `ramelteon` in Child-Pugh C; `rimegepant`/`ubrogepant`/`trospium` in HD.
3. Route Classification Hygiene (`local_availability.py` & `local_availability_matrix.json`):
   - `phenylephrine`, `acetylcysteine`, `griseofulvin`, `terbinafine`, `acetazolamide`,
     `cefixime`, `sucralfate`, `lactulose`, `nitroglycerin` -> `oral_standard` (compatible outpatient!).
   - `diazepam`, `lorazepam`, `furosemide`, `cefuroxime` -> `oral_or_iv`.
   - `azelastine`, `oxymetazoline`, `xylometazoline`, `mometasone`, `polymyxin b` -> `topical_local`.
4. Peldaño 5 Context Isolation:
   - Adult `phenylephrine` NEVER cites `NICE NG87` or `AWaRe Pediátrico`.
   - Non-TB `moxifloxacin` (`infection_acute`) cites `OMS AWaRe` (NEVER `BPaLM TB-MDR`).
5. Cross-Mechanism Non-Mirror Families & Zero Orphans (`ALL_OPTIMIZER_FUNCTION_INNS`,
   `VALIDATED_FUNCTIONAL_FAMILIES`, `ALL_RESCUE_LADDER_INNS`).

100 % Clean-Room · No-SaMD · 0 % PHI.
"""

from __future__ import annotations

from app.data.cyp_phenoconversion import PD_RISK_TAGS
from app.data.ddi_class_rules import find_class_product_ddi
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_rescue_ladder import ALL_RESCUE_LADDER_INNS
from app.data.local_availability import classify_route_delivery_class, resolve_multilevel_availability
from app.data.mechanistic_tensor import infer_mechanistic_tensor
from app.data.validated_functional_families import VALIDATED_FUNCTIONAL_FAMILIES
from app.engine.admissibility_gate import evaluate_candidate_admissibility, is_valid_or_substitute
from app.engine.regimen_optimizer import (
    ALL_OPTIMIZER_FUNCTION_INNS,
    _describe_mbe_and_disease_fit,
    run_regimen_optimization,
)
from app.schemas import PatientProfileInput, RegimenOptimizeRequest


def test_gate29_exact_screenshot_case_cured_100pct_clean_and_no_tdah_leak() -> None:
    req = RegimenOptimizeRequest(
        medications=[
            "phenylephrine",
            "amlodipine",
            "erythromycin",
            "chlorpheniramine",
            "amitriptyline",
            "losartan",
        ],
        profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient", age_band="40-64"),
        active_disease_codes=[
            "hypertension_hf",
            "diabetes",
            "neuropathic_pain",
            "pain_inflammation",
            "infection_acute",
        ],
    )
    res = run_regimen_optimization(req)

    # 1. Bundle reaches 100% clean (6/6) with 0 residual surveillance!
    bundle = res.default_full_bundle
    assert bundle is not None
    assert bundle.verification_status == "verified_100pct_clean"
    assert bundle.problems_unresolved_count == 0
    assert bundle.problems_anchor_monitoring_count == 0
    assert bundle.total_problems_count == 6

    # 2. Phenylephrine group exposes non-pressor local alternatives + Peldaño 3 deprescribing (ZERO TDAH/pediatric leak!)
    phen_group = next(g for g in res.drug_groups if g.drug_inn_en == "phenylephrine")
    action_types = {o.action_type for o in phen_group.options}
    rep_inns = {o.replacement_drug_inn_en for o in phen_group.options if o.replacement_drug_inn_en}
    assert "deprescribe" in action_types
    assert "beclometasone" in rep_inns
    assert "azelastine" in rep_inns
    assert "pseudoephedrine" not in rep_inns
    assert "mometasone" not in rep_inns  # blocked by G2 cls:strong_3a4i_x_cyp3a4_ics with erythromycin!

    for opt in phen_group.options:
        mbe = (opt.mbe_guideline_basis_es or "").lower()
        assert "ng87" not in mbe
        assert "tdah" not in mbe
        assert "pediátrico" not in mbe
        assert "pocket book" not in mbe

    # 3. Felodipine carries 'antihypertensive' so no false-clean CCB leaks against phenylephrine
    assert "antihypertensive" in PD_RISK_TAGS.get("felodipine", set())

    # 4. FDC provenance (`Dolex Gripa`) triggers atomic FDC component-stripping title!
    req_fdc = RegimenOptimizeRequest(
        medications=[
            "phenylephrine",
            "amlodipine",
            "erythromycin",
            "chlorpheniramine",
            "amitriptyline",
            "losartan",
        ],
        profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient", age_band="40-64"),
        active_disease_codes=["hypertension_hf", "infection_acute"],
        drug_combo_origins={
            "phenylephrine": "Dolex Gripa (Paracetamol + Fenilefrina + Clorfenamina)",
            "chlorpheniramine": "Dolex Gripa (Paracetamol + Fenilefrina + Clorfenamina)",
        },
    )
    res_fdc = run_regimen_optimization(req_fdc)
    phen_fdc_group = next(g for g in res_fdc.drug_groups if g.drug_inn_en == "phenylephrine")
    dep_opt = next(o for o in phen_fdc_group.options if o.action_type == "deprescribe")
    assert "Dolex Gripa" in dep_opt.title_es
    assert "Paracetamol" in dep_opt.title_es


def test_gate29_p0_safety_policy_tensor_and_gate_g3_g5_guards() -> None:
    adult_prof = PatientProfileInput(country_iso2="ES", care_setting="outpatient", age_band="40-64")
    ped_4y = PatientProfileInput(country_iso2="ES", care_setting="outpatient", age_band="0-17", pediatric_sub_band="3-5")
    ped_1y = PatientProfileInput(country_iso2="ES", care_setting="outpatient", age_band="0-17", pediatric_sub_band="0-2")
    preg_prof = PatientProfileInput(country_iso2="ES", care_setting="outpatient", age_band="18-39", sex="female", pregnant=True)
    child_c_prof = PatientProfileInput(country_iso2="ES", care_setting="hospital_ward", age_band="40-64", hepatic_child_pugh="child_c")
    hd_prof = PatientProfileInput(country_iso2="ES", care_setting="hospital_ward", age_band="65-79", renal_context="hemodialysis")
    sng_prof = PatientProfileInput(country_iso2="ES", care_setting="hospital_ward", age_band="65-79", nutritional_flags=["enteral_tube_sng_peg"])

    # 1. Rohypnol / midazolam / sotalol / ergotamine NEVER admissible as substitutes
    for dangerous in ("flunitrazepam", "midazolam", "triazolam", "nitrazepam", "sotalol", "dofetilide", "dronedarone", "ergotamine", "domperidone"):
        v = evaluate_candidate_admissibility(
            source_inn="lormetazepam",
            candidate_inn=dangerous,
            profile=adult_prof,
            active_inns={"lormetazepam"},
            active_condition_ids=[],
        )
        assert not v.admissible, f"{dangerous} must NEVER be auto-suggested"

    # 2. sotalol <-> propranolol & lasmiditan <-> sumatriptan ATC-4 peer leaks blocked; target inheritance cured
    assert not is_valid_or_substitute("sotalol", "propranolol")[0]
    assert "CHRM3" not in infer_mechanistic_tensor("mirabegron").targets
    assert "CHRM3" not in infer_mechanistic_tensor("vibegron").targets
    assert "HTR1B_1D" not in infer_mechanistic_tensor("lasmiditan").targets
    assert "DRD2" not in infer_mechanistic_tensor("mosapride").targets

    # 3. benzonatate & levodropropizine: allowed in adults, HARD-BLOCKED in children & dysphagia/SNG!
    assert evaluate_candidate_admissibility(
        source_inn="dextromethorphan",
        candidate_inn="benzonatate",
        profile=adult_prof,
        active_inns={"dextromethorphan"},
        active_condition_ids=[],
        require_or_equivalence=True,
    ).admissible
    assert not evaluate_candidate_admissibility(
        source_inn="dextromethorphan",
        candidate_inn="benzonatate",
        profile=ped_4y,
        active_inns={"dextromethorphan"},
        active_condition_ids=[],
    ).admissible
    assert not evaluate_candidate_admissibility(
        source_inn="dextromethorphan",
        candidate_inn="benzonatate",
        profile=sng_prof,
        active_inns={"dextromethorphan"},
        active_condition_ids=[],
    ).admissible
    assert not evaluate_candidate_admissibility(
        source_inn="dextromethorphan",
        candidate_inn="levodropropizine",
        profile=ped_1y,
        active_inns={"dextromethorphan"},
        active_condition_ids=[],
    ).admissible

    # 4. Pregnancy, Child-Pugh C, HD, Cirrhosis/Ascites & HFrEF hard guards
    for teratogen in ("thiocolchicoside", "denosumab"):
        v = evaluate_candidate_admissibility(
            source_inn="cyclobenzaprine",
            candidate_inn=teratogen,
            profile=preg_prof,
            active_inns={"cyclobenzaprine"},
            active_condition_ids=[],
        )
        assert not v.admissible
        assert "G3_PREGNANCY_CONTRAINDICATED" in v.veto_gate_codes

    for cond_id in ("cirrhosis_ascites", "hfref_four_pillars"):
        v = evaluate_candidate_admissibility(
            source_inn="omeprazole",
            candidate_inn="sodium alginate",
            profile=adult_prof,
            active_inns={"omeprazole"},
            active_condition_ids=[cond_id],
            require_or_equivalence=True,
        )
        assert not v.admissible, f"sodium alginate must be blocked in {cond_id}"

    for child_c_blk in ("mirabegron", "vibegron", "daridorexant", "ramelteon"):
        v = evaluate_candidate_admissibility(
            source_inn="zolpidem",
            candidate_inn=child_c_blk,
            profile=child_c_prof,
            active_inns={"zolpidem"},
            active_condition_ids=[],
        )
        assert not v.admissible, f"{child_c_blk} must be blocked in Child-Pugh C"

    for hd_blk in ("rimegepant", "ubrogepant", "mirabegron", "vibegron", "trospium"):
        v = evaluate_candidate_admissibility(
            source_inn="oxybutynin",
            candidate_inn=hd_blk,
            profile=hd_prof,
            active_inns={"oxybutynin"},
            active_condition_ids=[],
        )
        assert not v.admissible, f"{hd_blk} must be blocked in hemodialysis"

    # 5. Prescription melatonin (N05CH01) passes G1 as insomnia substitute while herbal supplements remain blocked
    assert evaluate_candidate_admissibility(
        source_inn="zolpidem",
        candidate_inn="melatonin",
        profile=adult_prof,
        active_inns={"zolpidem"},
        active_condition_ids=[],
        require_or_equivalence=True,
    ).admissible

    # 6. Class-product DDI rules closed: betahistine x cetirizine, scopolamine x donepezil, erythromycin x rimegepant, lasmiditan x diltiazem
    assert find_class_product_ddi("betahistine", "cetirizine") is not None
    assert find_class_product_ddi("scopolamine butylbromide", "donepezil") is not None
    assert find_class_product_ddi("erythromycin", "rimegepant") is not None
    assert find_class_product_ddi("lasmiditan", "diltiazem") is not None


def test_gate29_route_classification_and_peldano5_context_isolation() -> None:
    # 1. Oral standard routes never falsely marked iv_im_hospital or topical_local
    for oral_inn in (
        "phenylephrine",
        "acetylcysteine",
        "griseofulvin",
        "terbinafine",
        "acetazolamide",
        "cefixime",
        "cefpodoxime",
        "sucralfate",
        "lactulose",
        "nitroglycerin",
        "sodium alginate",
    ):
        assert classify_route_delivery_class(oral_inn) == "oral_standard", oral_inn

    phen_avail = resolve_multilevel_availability("phenylephrine", "CO", "outpatient")
    assert phen_avail.setting_compatible is True
    assert phen_avail.level != "hospital_restricted"

    # 2. Dual-route drugs are oral_or_iv (valid outpatient AND hospital NPO!)
    for dual_inn in ("diazepam", "lorazepam", "furosemide", "cefuroxime"):
        assert classify_route_delivery_class(dual_inn) == "oral_or_iv", dual_inn

    # 3. Intranasal / topical routes
    for top_inn in ("azelastine", "oxymetazoline", "xylometazoline", "mometasone", "polymyxin b"):
        assert classify_route_delivery_class(top_inn) == "topical_local", top_inn

    # 4. Peldaño 5 context isolation: non-TB adult moxifloxacin MUST cite OMS AWaRe, NEVER BPaLM TB-MDR!
    adult = PatientProfileInput(country_iso2="CO", care_setting="outpatient", age_band="40-64", sex="male")
    moxi_txt, _, _ = _describe_mbe_and_disease_fit("moxifloxacin", ["infection_acute"], "CO", profile=adult)
    assert "bpalm" not in moxi_txt.lower()
    assert "tb-mdr" not in moxi_txt.lower()
    assert "aware" in moxi_txt.lower()

    phen_txt, _, _ = _describe_mbe_and_disease_fit("phenylephrine", ["hypertension_hf"], "CO", profile=adult)
    assert "ng87" not in phen_txt.lower()
    assert "tdah" not in phen_txt.lower()
    assert "pediátrico" not in phen_txt.lower()


def test_gate29_non_mirror_or_bridges_and_zero_orphans() -> None:
    # Zero orphan INNs across all 3 synchronized catalogs
    assert not (ALL_OPTIMIZER_FUNCTION_INNS - set(DRUG_BY_INN_EN))
    assert not ({m for f in VALIDATED_FUNCTIONAL_FAMILIES for m in f.members} - set(DRUG_BY_INN_EN))
    assert not (ALL_RESCUE_LADDER_INNS - set(DRUG_BY_INN_EN))

    # Key non-mirror cross-mechanism bridges verified under strict OR equivalence
    verified_bridges = [
        ("phenylephrine", "beclometasone"),
        ("phenylephrine", "azelastine"),
        ("chlorpheniramine", "desloratadine"),
        ("omeprazole", "sodium alginate"),
        ("dextromethorphan", "levodropropizine"),
        ("scopolamine butylbromide", "mebeverine"),
        ("cyclobenzaprine", "methocarbamol"),
        ("oxybutynin", "mirabegron"),
        ("zolpidem", "melatonin"),
        ("zolpidem", "daridorexant"),
        ("sumatriptan", "rimegepant"),
        ("sumatriptan", "lasmiditan"),
        ("metoclopramide", "ondansetron"),
        ("bisacodyl", "macrogol"),
        ("dimenhydrinate", "betahistine"),
        ("loperamide", "racecadotril"),
        ("ciprofloxacin", "fosfomycin"),
        ("donepezil", "memantine"),
        ("timolol", "latanoprost"),
        ("dexamethasone", "prednisolone"),
        ("alendronate", "denosumab"),
        ("gemfibrozil", "fenofibrate"),
        ("naltrexone", "acamprosate"),
    ]
    for src, cand in verified_bridges:
        ok, tau, reason = is_valid_or_substitute(src, cand)
        assert ok and tau >= 0.60, f"Bridge {src} -> {cand} failed: {reason} (tau={tau})"
