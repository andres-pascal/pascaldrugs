"""CI Gates 42 & 43 — Capa de Escalada MBE / Pascal Clínico + Desbloqueo Total de Ladders (Olas 1–2 · v2.56.0–v2.56.1).

Locks permanently:
- Gate 42A: `external_condition_lines` propagate directly into `conflict_problems`, `default_full_bundle`,
            and `mbe_escalation_layer` (never trapped 0/60 in read-only Portfolio), and `claimed_inns`
            NEVER silently shadows explicit Pascal Clínico lines.
- Gate 42B: 5 clinical safety catches surfaced by the 60-case live benchmark (`H3` pregnancy thiazide,
            `AC3` outpatient IV argatroban, `DL4` chronic outpatient AF SC enoxaparin, `NP4` pure depression
            SSRIs in neuropathic pain, `DM4` pioglitazone Class III harm in declared HFrEF) remain 100 % cured.
- Gate 42C: `line:hpylori:bismuth_quadruple_doxy` does NOT hijack community clarithromycin without `h_pylori_active_eradication`.
- Gate 42D: OpenAPI 0 % PHI & No-SaMD schema lock on `MbeEscalationLayerSummary` and `MbeEscalationSummaryItem`.
- Gate 43A: ZERO dead `switch_drug` steps across ALL 13 `GUIDELINE_RESCUE_LADDERS` (every ladder step passes
            Gate G1 `is_valid_or_substitute` for its applicable triggers/conditions).
- Gate 43B: ZERO orphan INNs or broken family IDs in `VALIDATED_FUNCTIONAL_FAMILIES` / `ALLOWED_CROSS_FAMILY_BRIDGES`,
            `finerenone` blocked for steroidal MRA in `hfref_four_pillars`, and 12-domain MBE bridges live.
"""

from __future__ import annotations

from app.data.drugs_es import DRUG_BY_INN_EN
from app.data.guideline_rescue_ladder import GUIDELINE_RESCUE_LADDERS
from app.data.validated_functional_families import (
    ALLOWED_CROSS_FAMILY_BRIDGES,
    VALIDATED_FUNCTIONAL_FAMILIES,
)
from app.engine.admissibility_gate import is_valid_or_substitute
from app.engine.regimen_optimizer import run_regimen_optimization
from app.main import app
from app.schemas import (
    DeclaredConditionContext,
    ExternalConditionAlternativeLineInput,
    PatientProfileInput,
    RegimenOptimizeRequest,
)


def test_gate42a_pascal_clinico_external_lines_propagate_into_main_graph_and_never_shadowed():
    """Pascal Clínico 2L/3L lines MUST propagate into ConflictProblemItem.options & mbe_escalation_layer."""
    req = RegimenOptimizeRequest(
        medications=["Enalapril", "Tenoxicam", "Clopidogrel"],
        profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient"),
        excluded_candidate_inns=["amlodipine", "lercanidipine", "nifedipine", "felodipine"],
        clinician_anchor_inns=["tenoxicam"],
        external_condition_lines=[
            ExternalConditionAlternativeLineInput(
                line_id="pc_hta_2l_nebivolol",
                line_tier="2L",
                line_label_es="Betabloqueador vasodilatador 2.ª línea ESC-ESH: Nebivolol",
                required_inns_en=["nebivolol"],
                replaces_inns_en=["enalapril"],
                guideline_citation_es="ESC Hipertensión 2024 (2.ª línea)",
            ),
            ExternalConditionAlternativeLineInput(
                line_id="pc_hta_3l_doxazosin",
                line_tier="3L",
                line_label_es="Bloqueador alfa-1 3.ª línea ESC-ESH: Doxazosina",
                required_inns_en=["doxazosin"],
                replaces_inns_en=["enalapril"],
                guideline_citation_es="ESC Hipertensión 2024 (3.ª línea)",
            ),
        ],
        use_live_apis=False,
    )
    resp = run_regimen_optimization(req)
    assert resp.mbe_escalation_layer is not None
    assert resp.mbe_escalation_layer.activated is True
    assert resp.mbe_escalation_layer.external_bridge_lines_received == 2
    assert resp.mbe_escalation_layer.external_bridge_lines_promoted_to_graph >= 1

    graph_ext_reps = {
        opt.replacement_drug_inn_en
        for p in resp.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.escalation_source == "pascal_clinico_bridge" and opt.replacement_drug_inn_en
    }
    assert graph_ext_reps & {"nebivolol", "doxazosin"}, (
        f"Expected Pascal Clínico 2L/3L lines in main Graph, got: {graph_ext_reps}"
    )

    # Portfolio must evaluate external lines WITHOUT built-in `claimed_inns` shadowing them
    assert resp.portfolio_optimization is not None
    ext_line_ids = [
        tr.line_id
        for pf in resp.portfolio_optimization.portfolios
        for tr in pf.transitions
        if tr.line_id.startswith("ext_pc:")
    ]
    assert ext_line_ids, "External Pascal Clínico lines must not be shadowed in portfolio_line_solver"


def test_gate42b_five_clinical_safety_catches_from_60_case_benchmark():
    # 1. H3: Pregnancy T2 + Enalapril -> MUST NOT suggest thiazides; MUST propose gestational HTN standard!
    res_h3 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Enalapril"],
            profile=PatientProfileInput(
                country_iso2="CO",
                care_setting="outpatient",
                sex="female",
                age_band="18-39",
                pregnant=True,
                pregnancy_trimester="t2",
            ),
            use_live_apis=False,
        )
    )
    h3_reps = {
        opt.replacement_drug_inn_en
        for p in res_h3.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.replacement_drug_inn_en
    }
    assert not (h3_reps & {"hydrochlorothiazide", "chlorthalidone", "indapamide"}), (
        f"H3 regression: thiazide proposed in pregnancy T2: {h3_reps}"
    )
    assert h3_reps & {"nifedipine", "labetalol", "methyldopa"}, (
        f"H3 regression: missing gestational HTN alternative: {h3_reps}"
    )

    # 2. AC3: Dabigatran + Verapamil + severe CKD outpatient -> MUST NEVER propose IV ICU argatroban!
    res_ac3 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Dabigatrán", "Verapamilo", "Atorvastatina"],
            profile=PatientProfileInput(
                country_iso2="CO",
                care_setting="outpatient",
                renal_status="severe_ckd",
                has_known_ckd=True,
            ),
            use_live_apis=False,
        )
    )
    ac3_reps = {
        opt.replacement_drug_inn_en
        for p in res_ac3.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.replacement_drug_inn_en
    }
    assert "argatroban" not in ac3_reps, f"AC3 regression: IV ICU argatroban leaked in outpatient: {ac3_reps}"

    # 3. DL4: Apixaban + Amiodarone + Diltiazem + 80+ outpatient AF -> MUST NOT propose SC enoxaparin!
    res_dl4 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Atorvastatina", "Amiodarona", "Diltiazem", "Apixabán"],
            profile=PatientProfileInput(
                country_iso2="ES",
                care_setting="outpatient",
                age_band="80+",
            ),
            use_live_apis=False,
        )
    )
    dl4_oac_reps = {
        opt.replacement_drug_inn_en
        for p in res_dl4.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.source_drug_inn_en == "apixaban" and opt.replacement_drug_inn_en
    }
    assert "enoxaparin" not in dl4_oac_reps, f"DL4 regression: SC enoxaparin leaked for chronic outpatient AF: {dl4_oac_reps}"

    # 4. NP4: Duloxetine + Child B + severe CKD + neuropathic_pain -> MUST NOT propose pure depression SSRIs!
    res_np4 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Duloxetina", "Espironolactona", "Furosemida"],
            active_disease_codes=["neuropathic_pain"],
            profile=PatientProfileInput(
                country_iso2="CO",
                care_setting="outpatient_complex",
                renal_status="severe_ckd",
                has_known_ckd=True,
                hepatic_status="impaired",
                hepatic_child_pugh="child_b",
            ),
            use_live_apis=False,
        )
    )
    np4_dul_reps = {
        opt.replacement_drug_inn_en
        for p in res_np4.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.source_drug_inn_en == "duloxetine" and opt.replacement_drug_inn_en
    }
    assert not (np4_dul_reps & {"fluoxetine", "fluvoxamine", "vortioxetine", "citalopram", "escitalopram", "sertraline", "paroxetine"}), (
        f"NP4 regression: pure depression SSRI offered for neuropathic pain: {np4_dul_reps}"
    )

    # 5. DM4: Pioglitazone + declared HFrEF -> MUST catch Class III harm and offer SGLT2i / DPP-4!
    res_dm4 = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Pioglitazona", "Furosemida", "Enalapril"],
            declared_conditions=[DeclaredConditionContext(condition_id="hfref_four_pillars", source="clinician_selected")],
            profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient"),
            use_live_apis=False,
        )
    )
    assert res_dm4.conflict_problems, "DM4 regression: Pioglitazone Class III harm in HFrEF produced 0 problems!"
    dm4_pio_reps = {
        opt.replacement_drug_inn_en
        for p in res_dm4.conflict_problems
        for opt in (*p.options, *p.extended_viable_options)
        if opt.source_drug_inn_en == "pioglitazone" and opt.replacement_drug_inn_en
    }
    assert dm4_pio_reps & {"empagliflozin", "dapagliflozin", "linagliptin"}, (
        f"DM4 regression: missing safe DM2 replacement for pioglitazone in HFrEF: {dm4_pio_reps}"
    )


def test_gate42c_hpylori_bismuth_quadruple_never_hijacks_non_hpylori_clarithromycin():
    res = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Claritromicina", "Simvastatina"],
            profile=PatientProfileInput(country_iso2="CO", care_setting="outpatient"),
            use_live_apis=False,
        )
    )
    if res.portfolio_optimization:
        for pf in res.portfolio_optimization.portfolios:
            assert not any(t.line_id == "line:hpylori:bismuth_quadruple_doxy" for t in pf.transitions), (
                "H. pylori bismuth quadruple hijacked non-H. pylori clarithromycin!"
            )


def test_gate42d_openapi_zero_phi_and_nosamd_lock_on_mbe_escalation_layer():
    openapi = app.openapi()
    schemas = openapi.get("components", {}).get("schemas", {})
    forbidden = {
        "posterior_probability",
        "disease_probability",
        "diagnostic_probability",
        "patient_diagnosis_free_text",
        "raw_disease_name",
        "clinical_score_0_100",
        "egfr",
        "creatinine",
        "inr",
    }
    for model_name in ("MbeEscalationLayerSummary", "MbeEscalationSummaryItem"):
        assert model_name in schemas, f"Missing OpenAPI schema: {model_name}"
        props = set(schemas[model_name].get("properties", {}).keys())
        assert not (props & forbidden), f"Forbidden No-SaMD/PHI keys in {model_name}: {props & forbidden}"


def test_gate43a_zero_dead_switch_steps_across_all_13_guideline_rescue_ladders():
    """Structural invariant: EVERY switch_drug step in GUIDELINE_RESCUE_LADDERS MUST pass Gate G1 is_valid_or_substitute."""
    dead_steps: list[tuple[str, str, str]] = []
    for lad in GUIDELINE_RESCUE_LADDERS:
        for st in lad.steps:
            if st.action_type != "switch_drug" or not st.candidate_inn_en:
                continue
            # Condition-scoped steps (e.g. DOAC -> Warfarin requires mechanical_heart_valve or chronic_kidney_disease_g4_g5;
            # apixaban requires non-mechanical valve CKD G4-G5)
            conds = []
            if lad.ladder_id == "af_dialysis_valve_rescue":
                conds = ["mechanical_heart_valve"] if st.candidate_inn_en == "warfarin" else ["chronic_kidney_disease_g4_g5"]
            passed = [
                t
                for t in lad.trigger_inns
                if t != st.candidate_inn_en and is_valid_or_substitute(t, st.candidate_inn_en, conds)[0]
            ]
            if not passed:
                dead_steps.append((lad.ladder_id, st.step_id, st.candidate_inn_en))
    assert not dead_steps, f"Gate 43A FAILED — dead self-vetoed rescue ladder steps: {dead_steps}"


def test_gate43b_vff_zero_orphans_finerenone_hfref_lock_and_12_domain_mbe_bridges():
    fam_ids = {f.family_id for f in VALIDATED_FUNCTIONAL_FAMILIES}
    for fam in VALIDATED_FUNCTIONAL_FAMILIES:
        for inn in fam.members:
            assert inn in DRUG_BY_INN_EN, f"Orphan INN '{inn}' in {fam.family_id}"
    for br in ALLOWED_CROSS_FAMILY_BRIDGES:
        assert br.from_family_id in fam_ids, f"Unknown from_family_id: {br.from_family_id}"
        assert br.to_family_id in fam_ids, f"Unknown to_family_id: {br.to_family_id}"

    # Finerenone MUST NEVER substitute spironolactone in HFrEF
    ok_fin, _, _ = is_valid_or_substitute("spironolactone", "finerenone", ["hfref_four_pillars"])
    assert not ok_fin, "Gate 43B FAILED: finerenone allowed as 1:1 substitute for spironolactone in HFrEF!"

    # Key 12-domain MBE bridges unlocked cleanly
    expected_bridges = [
        ("metformin", "semaglutide", []),
        ("duloxetine", "gabapentin", []),
        ("gabapentin", "duloxetine", []),
        ("duloxetine", "lidocaine", []),
        ("amantadine", "rasagiline", []),
        ("mercaptopurine", "mycophenolate", []),
        ("vonoprazan", "sodium alginate", []),
        ("colchicine", "prednisolone", []),
        ("rosuvastatin", "fluvastatin", []),
        ("verapamil", "bisoprolol", []),
        ("enalapril", "labetalol", ["obstetric_vte_pregnancy"]),
        ("dabigatran", "warfarin", ["mechanical_heart_valve"]),
        ("pioglitazone", "empagliflozin", ["hfref_four_pillars"]),
    ]
    for src, cand, conds in expected_bridges:
        ok, tau, reason = is_valid_or_substitute(src, cand, conds)
        assert ok and tau >= 0.60, f"Gate 43B FAILED — expected MBE bridge blocked: {src} -> {cand} ({reason})"


def test_gate44_frontend_mbe_escalation_ux_parity_and_version_2570() -> None:
    """Gate 44: OpenAPI↔TS parity, MbeEscalationDrawer + 3-Corner Rescue Card, bidirectional bridge & 5-way >= v2.57.0."""
    import json
    from pathlib import Path
    from app.config import settings

    root = Path(__file__).resolve().parents[2]
    fe = root / "frontend"

    ver = tuple(int(p) for p in settings.app_version.split(".")[:3])
    assert ver >= (2, 57, 0)
    pkg = json.loads((fe / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == settings.app_version
    assert f'APP_VERSION = "{settings.app_version}"' in (fe / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    major, minor, patch = ver
    assert f'CACHE_NAME = "pascal-shell-v{major}{minor}{patch}"' in (fe / "public" / "sw.js").read_text(encoding="utf-8")
    assert f"v{settings.app_version}" in (fe / "capacitor.config.ts").read_text(encoding="utf-8")

    drawer_src = (fe / "src" / "components" / "MbeEscalationDrawer.tsx").read_text(encoding="utf-8")
    for tok in (
        "MbeEscalationDrawer",
        "buildPascalClinicoReturnUrl",
        "getGuidelinesCatalog",
        "pascal-clinico-return-link",
        "ALL_40_CLINICAL_CONDITIONS",
    ):
        assert tok in drawer_src, f"Missing '{tok}' in MbeEscalationDrawer.tsx"

    card_src = (fe / "src" / "components" / "DeadEndRescueThreeCornerCard.tsx").read_text(encoding="utf-8")
    for tok in ("DeadEndRescueThreeCornerCard", "dead-end-three-corner-card", "Escalar 2.ª–3.ª línea"):
        assert tok in card_src, f"Missing '{tok}' in DeadEndRescueThreeCornerCard.tsx"

    types_src = (fe / "src" / "lib" / "types.ts").read_text(encoding="utf-8")
    for tok in ("MbeEscalationLayerSummary", "MbeEscalationSummaryItem", "mbe_escalation_layer"):
        assert tok in types_src, f"Missing '{tok}' in types.ts"

    bridge_src = (fe / "src" / "lib" / "pascalDxBridge.ts").read_text(encoding="utf-8")
    assert "pascal_dx=" in bridge_src and "buildPascalClinicoReturnUrl" in bridge_src

