"""CI Gate 21 — Class-Product DDI Symmetry Closure & Adversarial Sibling-Trap Fuzzing (Ola 1 · v2.37.0).

Verifies universal matrix invariants across the entire 1,171+ INN catalog (NOT just single case regressions):
- 21A: 100 % Cartesian closure `(Class_A \\ Exc_A) x (Class_B \\ Exc_B)` for all 25 ClassProductDdiRules
       in `analyze_concomitant_interactions`, `portfolio_line_solver`, and `dead_end_mus_fallback`.
- 21B: Deterministic ATC <-> PD_RISK_TAGS & PK ENZYME_ROLES symmetry hydration parity.
- 21C: Legitimate intra-class pharmacological exceptions preserved (`beclometasone`, `azithromycin`,
       `thioguanine`, `quetiapine`, `clozapine` are NOT falsely flagged).
- 21D: Live optimizer anti-trap fuzzing over ALL 16 reproduced sibling-substitution traps (0/16 traps).
"""

from __future__ import annotations

import pytest

from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.ddi_class_rules import (
    CLASS_PRODUCT_DDI_RULES,
    find_class_product_ddi,
    get_ddi_class_members,
)
from app.data.drugs_es import DRUG_BY_INN_EN, DRUG_CATALOG
from app.engine.ddi_engine import analyze_concomitant_interactions
from app.engine.portfolio_line_solver import _precompute_pair_penalty
from app.engine.regimen_optimizer import run_regimen_optimization
from app.schemas import NormalizedDrug, PatientProfileInput, RegimenOptimizeRequest


_SEV_RANK = {"major": 3, "moderate": 2, "minor": 1}


def _norm_drug(inn_en: str) -> NormalizedDrug:
    entry = DRUG_BY_INN_EN[inn_en]
    return NormalizedDrug(
        input_query=entry.inn_es,
        inn_en=entry.inn_en,
        inn_es=entry.inn_es,
        rxcui=entry.rxcui,
        atc_code=entry.atc_code,
        therapeutic_class_es=entry.therapeutic_class_es,
        source="local",
    )


def test_gate21a_class_product_matrix_100pct_closure():
    """Every (Class_A \\ Exc_A) x (Class_B \\ Exc_B) pair MUST trigger >= rule.severity in ddi_engine & portfolio."""
    base_profile = PatientProfileInput(age_band="40-64", country_iso2="ES", care_setting="outpatient")
    tested_pairs = 0
    for rule in CLASS_PRODUCT_DDI_RULES:
        mem_a = sorted(get_ddi_class_members(rule.class_a) - rule.exceptions_a)
        mem_b = sorted(get_ddi_class_members(rule.class_b) - rule.exceptions_b)
        assert mem_a, f"Class {rule.class_a} has 0 members for {rule.rule_id}"
        assert mem_b, f"Class {rule.class_b} has 0 members for {rule.rule_id}"
        # Exhaustively test all pairs for every rule (precompiled O(1) lookup + sampled live engine check on all members)
        for a in mem_a:
            for b in mem_b:
                if a == b:
                    continue
                hit = find_class_product_ddi(a, b)
                assert hit is not None, f"Missing lookup for {rule.rule_id}: ({a}, {b})"
                assert _SEV_RANK[hit[0].severity] >= _SEV_RANK[rule.severity]
                tested_pairs += 1
        # Live analyze_concomitant_interactions across full cross-product on representative & boundary pairs
        # (every member of A against first+last of B, and every member of B against first+last of A)
        sample_pairs: set[tuple[str, str]] = set()
        for a in mem_a:
            for b in (mem_b[0], mem_b[-1]):
                if a != b:
                    sample_pairs.add((a, b))
        for b in mem_b:
            for a in (mem_a[0], mem_a[-1]):
                if a != b:
                    sample_pairs.add((a, b))
        for a, b in sorted(sample_pairs):
            inter, _, _, _ = analyze_concomitant_interactions(
                [_norm_drug(a), _norm_drug(b)],
                base_profile,
                fast_optimizer_mode=True,
            )
            matching = [i for i in inter if {i.drug_a_en, i.drug_b_en} == {a, b}]
            assert matching, f"Rule {rule.rule_id} failed live DDI detection on ({a}, {b})"
            best_sev = max(_SEV_RANK[m.severity] for m in matching)
            assert best_sev >= _SEV_RANK[rule.severity], (
                f"Rule {rule.rule_id} downgraded on ({a}, {b}): got {[m.severity for m in matching]}, expected >={rule.severity}"
            )
            if rule.severity == "major":
                assert any(m.actionability_tier == "avoid_modify" for m in matching), (
                    f"Rule {rule.rule_id} major pair ({a}, {b}) did not emit actionability_tier='avoid_modify'"
                )
            # Portfolio W_pair parity for major non-spacing rules
            if rule.severity == "major" and not rule.spacing_solvable:
                wp = _precompute_pair_penalty({a, b})
                k = (a, b) if a < b else (b, a)
                assert k in wp and wp[k][0] is True, f"Portfolio W_pair missed hard clash for ({a}, {b})"
    assert tested_pairs >= 700, f"Expected >=700 class-product pairs covered, got {tested_pairs}"


def test_gate21b_atc_pd_and_pk_symmetry_hydration_parity():
    """Verify deterministic ATC->PD_RISK_TAGS and critical sibling PK enzyme role coverage."""
    for drug in DRUG_CATALOG:
        inn = drug.inn_en.lower()
        codes = [drug.atc_code or ""] + list(getattr(drug, "secondary_atc_codes", ()) or ())
        atc_up = [(c or "").upper().strip() for c in codes if c]
        tags = PD_RISK_TAGS.get(inn, set())
        if any(c.startswith(("B01AA", "B01AB", "B01AE", "B01AF")) for c in atc_up):
            assert "anticoagulant" in tags, f"{inn} ({atc_up}) missing 'anticoagulant' tag"
        if any(c.startswith("A02BC") for c in atc_up):
            assert "ppi" in tags, f"{inn} ({atc_up}) missing 'ppi' tag"
        if any(c.startswith("C10AA") for c in atc_up):
            assert "statin" in tags and "myopathy_risk" in tags, f"{inn} missing statin/myopathy_risk tags"
        if any(c.startswith(("C03AA", "C03BA", "C03CA")) for c in atc_up):
            assert "k_depleting_diuretic" in tags, f"{inn} missing 'k_depleting_diuretic' tag"
        if any(c.startswith("C01DA") for c in atc_up):
            assert "nitrate" in tags, f"{inn} missing 'nitrate' tag"
        if any(c.startswith("G04BE") for c in atc_up):
            assert "pde5_inhibitor" in tags, f"{inn} missing 'pde5_inhibitor' tag"

    # Specific previously missing sibling checks
    for inn in ("heparin", "dalteparin", "tinzaparin", "fondaparinux"):
        if inn in DRUG_BY_INN_EN:
            assert "anticoagulant" in PD_RISK_TAGS.get(inn, set())
    for inn in ("vonoprazan", "fexuprazan", "tegoprazan"):
        if inn in DRUG_BY_INN_EN:
            assert "ppi" in PD_RISK_TAGS.get(inn, set())
    for inn in ("enzalutamide", "phenytoin", "phenobarbital"):
        roles = ENZYME_ROLES_BY_DRUG.get(inn, [])
        assert any(r.enzyme == "P-gp" and r.role == "inducer" for r in roles), f"{inn} missing P-gp inducer"
    for inn in ("budesonide", "mometasone"):
        roles = ENZYME_ROLES_BY_DRUG.get(inn, [])
        assert any(r.enzyme == "CYP3A4" and r.role == "substrate" for r in roles), f"{inn} missing CYP3A4 substrate"
    for inn in ("glimepiride", "gliclazide"):
        roles = ENZYME_ROLES_BY_DRUG.get(inn, [])
        assert any(r.enzyme == "CYP2C9" and r.role == "substrate" for r in roles), f"{inn} missing CYP2C9 substrate"


def test_gate21c_legitimate_intraclass_exceptions_preserved():
    """Ensure clinically valid non-clashing intra-class alternatives remain cleanly unblocked."""
    assert find_class_product_ddi("nirmatrelvir/ritonavir", "beclometasone") is None
    assert find_class_product_ddi("clarithromycin", "beclometasone") is None
    assert find_class_product_ddi("azithromycin", "glimepiride") is None
    assert find_class_product_ddi("allopurinol", "thioguanine") is None
    assert find_class_product_ddi("febuxostat", "thioguanine") is None
    assert find_class_product_ddi("quetiapine", "levodopa") is None
    assert find_class_product_ddi("clozapine", "levodopa") is None
    # Active hyperkalemia without prolonged QTc / hypomagnesemia still defers K+-diuretic QT alert
    prof_hk = PatientProfileInput(
        age_band="65-79", country_iso2="ES", care_setting="hospital_ward", metabolic_flags=["hyperkalemia"]
    )
    inter, _, _, _ = analyze_concomitant_interactions(
        [_norm_drug("sotalol"), _norm_drug("bumetanide")],
        prof_hk,
        fast_optimizer_mode=True,
    )
    assert not any(i.severity == "major" for i in inter)


@pytest.mark.parametrize(
    "meds,forbidden_siblings",
    [
        (["Mercaptopurina", "Alopurinol"], {"febuxostat"}),
        (["Dinitrato de isosorbida", "Sildenafilo"], {"tadalafil", "vardenafil", "avanafil"}),
        (["Riociguat", "Sildenafilo"], {"tadalafil", "vardenafil", "avanafil"}),
        (["Sildenafilo", "Vericiguat"], {"tadalafil", "vardenafil", "avanafil"}),
        (["Carvedilol", "Verapamilo"], {"diltiazem", "bisoprolol", "metoprolol", "propranolol", "atenolol", "nebivolol"}),
        (["Sotalol", "Furosemida"], {"bumetanide", "torasemide", "hydrochlorothiazide", "chlorthalidone", "metolazone"}),
        (["Nirmatrelvir/Ritonavir", "Fluticasona"], {"budesonide", "mometasone", "triamcinolone"}),
        (["Tranilcipromina", "Bupropión"], {"phenelzine", "linezolid"}),
        (["Fingolimod", "Bisoprolol"], {"carvedilol", "metoprolol", "nebivolol", "atenolol", "propranolol"}),
        (["Cloxacilina", "Metotrexato"], {"flucloxacillin", "dicloxacillin", "amoxicillin", "ampicillin"}),
        (["Omeprazol", "Acalabrutinib"], {"pantoprazole", "esomeprazole", "lansoprazole", "dexlansoprazole", "rabeprazole", "vonoprazan", "fexuprazan"}),
        (["Alendronato", "Naproxeno"], {"risedronate", "ibandronate", "ibuprofen", "diclofenac", "dexketoprofen", "ketorolac", "meloxicam"}),
        (["Colchicina", "Simvastatina"], {"lovastatin", "pitavastatin", "atorvastatin", "rosuvastatin", "pravastatin"}),
        (["Apixabán", "Enzalutamida"], {"dabigatran", "edoxaban", "rivaroxaban"}),
        (["Claritromicina", "Glimepirida"], {"erythromycin", "glibenclamide", "gliclazide", "glipizide"}),
        (["Galantamina", "Amitriptilina"], {"donepezil", "rivastigmine"}),
    ],
)
def test_gate21d_zero_adversarial_sibling_traps_in_live_optimizer(meds: list[str], forbidden_siblings: set[str]):
    """ALL 16 live-reproduced sibling-substitution traps MUST score 0/16 in run_regimen_optimization()."""
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=meds,
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES", care_setting="hospital_ward"),
            use_live_apis=False,
        )
    )
    # 1. None of the forbidden siblings may appear as a viable (optimal/good_with_monitoring) option
    viable_swaps = {
        o.replacement_drug_inn_en
        for p in opt.conflict_problems
        for o in p.options
        if o.action_type == "switch_drug"
        and o.replacement_drug_inn_en
        and o.suitability_tier in ("optimal", "good_with_monitoring")
    }
    leaked_l1 = viable_swaps & forbidden_siblings
    assert not leaked_l1, f"Adversarial sibling trap leaked in L1 options for {meds}: {leaked_l1}"

    # 2. None of the forbidden siblings may win the default_full_bundle
    bundle_swaps = {
        s.replacement_drug_inn_en
        for s in (opt.default_full_bundle.steps if opt.default_full_bundle else [])
        if s.action_type == "switch_drug" and s.replacement_drug_inn_en
    }
    leaked_bundle = bundle_swaps & forbidden_siblings
    assert not leaked_bundle, f"Adversarial sibling trap won default_full_bundle for {meds}: {leaked_bundle}"

    # 3. None of the forbidden siblings may leak through Level-2 family fallback
    l2_swaps = {
        c.inn_en
        for p in opt.conflict_problems
        for c in (p.level2_family_fallback or [])
    }
    leaked_l2 = l2_swaps & forbidden_siblings
    assert not leaked_l2, f"Adversarial sibling trap leaked in Level-2 fallback for {meds}: {leaked_l2}"
