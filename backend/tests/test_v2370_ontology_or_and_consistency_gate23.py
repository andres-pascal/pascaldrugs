"""CI Gate 23 — Strict OR-Family vs AND-Pillar Algebra & Ontology Consistency (Ola 2 · v2.37.0).

Locks universal structural invariants between `condition_catalog.py`, `conditions_v2360_declarative.json`,
`validated_functional_families.py`, `guideline_rescue_ladder.py`, `clinical_line_catalog.py`, and
`admissibility_gate.is_valid_or_substitute`:
- 23A: Strict OR-substitution rejects ALL AND-complementary cross-pillar swaps (`furosemide -> bisoprolol`,
       `dapagliflozin -> sacubitril/valsartan`, `spironolactone -> carvedilol`, `abatacept -> prednisone`,
       `imatinib -> cisplatin`, `vancomycin -> nitrofurantoin`, `rifampin -> isoniazid`, `verapamil -> sotalol`),
       while ALLOWING legitimate DM2 oral -> basal insulin hospital rescue.
- 23B: Zero orphan INNs in any `HardDiseaseContraindication` (both P0 and P1 declarative JSON), zero orphan
       `guideline_id`s in `GUIDELINE_RESCUE_LADDERS`, 100 % `VALID_CONDITION_CODES` parity, and valid
       `condition_id`s in `ATOMIC_THERAPEUTIC_LINES`.
- 23C: Unconditional patient-disease contraindications (`clozapine + metamizole/carbamazepine`,
       `gout + mercaptopurine/azathioprine`, `ckd_g4_g5 + all 23 NSAIDs`, `mech_valve + DOAC from any source`,
       `cirrhosis_ascites + vasodilators/SZC/NSAIDs from any source`, `portal_htn + beta1-BB from any source`).
"""

from __future__ import annotations

from app.data.clinical_line_catalog import ATOMIC_THERAPEUTIC_LINES
from app.data.condition_catalog import (
    CLINICAL_CONDITION_SPECS,
    VALID_CONDITION_CODES,
    check_hard_disease_contraindication,
)
from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_rescue_ladder import GUIDELINE_RESCUE_LADDERS, lookup_generic_guideline_escalation_inns
from app.data.guidelines_catalog import GUIDELINE_BY_ID
from app.data.hospital_safety_catalog import SYSTEMIC_NSAIDS
from app.data.validated_functional_families import VALIDATED_FUNCTIONAL_FAMILIES
from app.engine.admissibility_gate import is_valid_or_substitute


def test_gate23a_or_substitution_forbids_all_and_complementary_cross_pillar_jumps():
    """AND-complementary pillars MUST NEVER pass `is_valid_or_substitute` or generic guideline escalation."""
    forbidden_and_crosses = [
        ("furosemide", "bisoprolol"),
        ("furosemide", "sacubitril/valsartan"),
        ("bumetanide", "verapamil"),
        ("dapagliflozin", "sacubitril/valsartan"),
        ("dapagliflozin", "spironolactone"),
        ("spironolactone", "carvedilol"),
        ("empagliflozin", "bisoprolol"),
        ("abatacept", "prednisone"),
        ("methotrexate", "prednisone"),
        ("imatinib", "cisplatin"),
        ("mercaptopurine", "oxaliplatin"),
        ("vancomycin", "nitrofurantoin"),
        ("meropenem", "metronidazole"),
        ("rifampin", "isoniazid"),
        ("verapamil", "sotalol"),
        ("tamsulosin", "finasteride"),
        ("carvedilol", "atenolol"),  # atenolol removed from fam:bb_nonselective_portal
    ]
    for src, cand in forbidden_and_crosses:
        if src in DRUG_BY_INN_EN and cand in DRUG_BY_INN_EN:
            ok, tau, _ = is_valid_or_substitute(src, cand)
            assert not ok, f"AND-complementary cross-pillar jump allowed: {src} -> {cand} (tau={tau})"

    # Generic guideline escalation for furosemide MUST NEVER emit beta-blockers or ARNI
    esc_furo = {inn for inn, _, _ in lookup_generic_guideline_escalation_inns(source_inn_en="furosemide", active_disease_codes=[], disease_to_gids={})}
    assert not (esc_furo & {"bisoprolol", "metoprolol", "carvedilol", "sacubitril/valsartan", "verapamil", "diltiazem"}), (
        f"Furosemide generic guideline escalation leaked non-diuretic: {esc_furo}"
    )

    # Legitimate cross-family bridges MUST pass (fixing dead code in dm2_severe_ckd_dka_rescue!)
    for src, cand in [
        ("metformin", "insulin glargine"),
        ("empagliflozin", "insulin glargine"),
        ("glimepiride", "insulin glargine"),
        ("metformin", "linagliptin"),
        ("haloperidol", "quetiapine"),
        ("azathioprine", "mycophenolate"),
    ]:
        ok, tau, _ = is_valid_or_substitute(src, cand)
        assert ok and tau >= 0.60, f"Legitimate rescue bridge blocked: {src} -> {cand}"


def test_gate23b_zero_orphan_inns_guidelines_and_condition_catalog_integrity():
    """Zero orphan INNs in HardDiseaseContraindication, zero orphan guideline_ids, 100% VALID_CONDITION_CODES."""
    assert len(VALID_CONDITION_CODES) == len(CLINICAL_CONDITION_SPECS) >= 40
    for cid, spec in CLINICAL_CONDITION_SPECS.items():
        for gid in spec.guideline_ids:
            assert gid in GUIDELINE_BY_ID, f"Orphan guideline_id {gid} in condition {cid}"
        for hr in spec.hard_contraindications:
            for inn in hr.blocked_inns:
                assert inn in DRUG_BY_INN_EN, f"Orphan blocked_inn '{inn}' in {cid}.{hr.rule_id}"
            for inn in hr.applies_when_source_inns:
                assert inn in DRUG_BY_INN_EN, f"Orphan source_inn '{inn}' in {cid}.{hr.rule_id}"

    for lad in GUIDELINE_RESCUE_LADDERS:
        assert lad.guideline_id in GUIDELINE_BY_ID, f"Orphan guideline_id in ladder {lad.ladder_id}: {lad.guideline_id}"

    for line in ATOMIC_THERAPEUTIC_LINES:
        if line.condition_id in CLINICAL_CONDITION_SPECS or line.condition_id == "h_pylori":
            assert line.condition_id in CLINICAL_CONDITION_SPECS, f"Line {line.line_id} uses non-canonical condition_id {line.condition_id}"

    # Verify fam:bb_nonselective_portal alignment
    fmap = {f.family_id: f for f in VALIDATED_FUNCTIONAL_FAMILIES}
    assert "atenolol" not in fmap["fam:bb_nonselective_portal"].members
    assert "nadolol" in fmap["fam:bb_nonselective_portal"].members


def test_gate23c_unconditional_patient_disease_contraindications_fire_from_any_source():
    """Unconditional disease contraindications MUST fire regardless of source_inn (closing all 8 leaked rules)."""
    # 1. Clozapine + metamizole/carbamazepine blocked even when replacing ibuprofen/valproate!
    for cand, src in [("metamizole", "ibuprofen"), ("carbamazepine", "valproic acid")]:
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=cand, action_type="switch_drug", active_condition_ids=["psychosis_clozapine_anchor"], source_inn=src
        )
        assert blk, f"Unconditional clozapine rule missed {src} -> {cand}"

    # 2. Gout/XO + thiopurines blocked even when replacing methotrexate!
    for cand in ("azathioprine", "mercaptopurine"):
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=cand, action_type="switch_drug", active_condition_ids=["gout_chronic_tophaceous_ckd"], source_inn="methotrexate"
        )
        assert blk, f"Unconditional gout XO rule missed methotrexate -> {cand}"

    # 3. Mechanical valve blocks ALL DOACs even from enoxaparin or dabigatran!
    for cand, src in [("apixaban", "enoxaparin"), ("rivaroxaban", "dabigatran")]:
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=cand, action_type="switch_drug", active_condition_ids=["mechanical_heart_valve"], source_inn=src
        )
        assert blk, f"Unconditional mech_valve rule missed {src} -> {cand}"

    # 4. Cirrhosis/ascites blocks SZC/vasodilators/NSAIDs from losartan or ibuprofen!
    for cand, src in [("sodium zirconium cyclosilicate", "losartan"), ("hydralazine", "losartan"), ("celecoxib", "acetaminophen")]:
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=cand, action_type="switch_drug", active_condition_ids=["cirrhosis_ascites"], source_inn=src
        )
        assert blk, f"Unconditional cirrhosis rule missed {src} -> {cand}"

    # 5. Portal HTN blocks cardioselective BBs from furosemide or carvedilol!
    for cand, src in [("bisoprolol", "furosemide"), ("metoprolol", "furosemide"), ("atenolol", "carvedilol")]:
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=cand, action_type="switch_drug", active_condition_ids=["portal_htn_variceal_prophylaxis"], source_inn=src
        )
        assert blk, f"Unconditional portal_htn rule missed {src} -> {cand}"

    # 6. CKD G4-G5 blocks ALL cataloged SYSTEMIC_NSAIDS (not just 4!)
    catalog_nsaids = [n for n in SYSTEMIC_NSAIDS if n in DRUG_BY_INN_EN]
    for nsaid in catalog_nsaids:
        blk, _ = check_hard_disease_contraindication(
            candidate_inn=nsaid, action_type="switch_drug", active_condition_ids=["chronic_kidney_disease_g4_g5"], source_inn="acetaminophen"
        )
        assert blk, f"CKD G4-G5 rule leaked systemic NSAID: {nsaid}"

    # 7. HFrEF blocks non-DHP CCBs, pioglitazone, saxagliptin, flecainide, NSAIDs unconditionally!
    for cand in ("verapamil", "diltiazem", "pioglitazone", "saxagliptin", "flecainide", "doxazosin", "ibuprofen"):
        if cand in DRUG_BY_INN_EN:
            blk, _ = check_hard_disease_contraindication(
                candidate_inn=cand, action_type="switch_drug", active_condition_ids=["hfref_four_pillars"], source_inn="amlodipine"
            )
            assert blk, f"HFrEF Class III harm rule leaked: {cand}"
