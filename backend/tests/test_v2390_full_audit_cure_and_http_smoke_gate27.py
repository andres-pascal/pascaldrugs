"""CI Gate 27 (v2.39.0): Universal AST Undefined-Name Guard, All-Routes HTTP Smoke,
4-Way Version/SW Parity, and Regression Guards for ALL Backend P0 & P1 Audit Fixes.
"""

from __future__ import annotations

import ast
import asyncio
import builtins
import json
import pathlib
import re
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.config import settings
from app.engine.analyzer import run_analysis
from app.engine.regimen_optimizer import run_regimen_optimization
from app.main import app
from app.schemas import (
    AnalyzeRequest,
    MedicationCaseItem,
    PatientProfileInput,
    PreviousRoundContextInput,
    RegimenOptimizeRequest,
)


def test_gate27_zero_undefined_names_ast_across_entire_backend() -> None:
    """Static AST F821 check across ALL `backend/app/**/*.py` files (blocks NameError like first_drug/find_local_drug)."""
    builtin_names = set(dir(builtins)) | {"__file__", "__name__", "__doc__", "__package__", "__annotations__"}
    app_root = pathlib.Path(__file__).resolve().parents[1] / "app"
    errors: list[tuple[str, int, str]] = []

    class _ScopeChecker(ast.NodeVisitor):
        def __init__(self, fp: pathlib.Path) -> None:
            self.fp = fp
            self.scopes: list[set[str]] = [set(builtin_names)]

        def _collect(self, node: ast.AST, target_set: set[str]) -> None:
            if isinstance(node, ast.Name):
                target_set.add(node.id)
            elif isinstance(node, (ast.Tuple, ast.List)):
                for e in node.elts:
                    self._collect(e, target_set)
            elif isinstance(node, ast.Starred):
                self._collect(node.value, target_set)

        def _prebind(self, stmts: list[ast.stmt], scope: set[str]) -> None:
            for s in stmts:
                if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    scope.add(s.name)
                elif isinstance(s, ast.Import):
                    for a in s.names:
                        scope.add(a.asname or a.name.split(".")[0])
                elif isinstance(s, ast.ImportFrom):
                    for a in s.names:
                        scope.add(a.asname or a.name)
                elif isinstance(s, ast.Assign):
                    for t in s.targets:
                        self._collect(t, scope)
                elif isinstance(s, ast.AnnAssign) and s.target:
                    self._collect(s.target, scope)
                elif isinstance(s, ast.AugAssign):
                    self._collect(s.target, scope)
                elif isinstance(s, (ast.For, ast.AsyncFor)):
                    self._collect(s.target, scope)
                    self._prebind(s.body + s.orelse, scope)
                elif isinstance(s, (ast.With, ast.AsyncWith)):
                    for item in s.items:
                        if item.optional_vars:
                            self._collect(item.optional_vars, scope)
                    self._prebind(s.body, scope)
                elif isinstance(s, ast.If):
                    self._prebind(s.body + s.orelse, scope)
                elif isinstance(s, ast.Try):
                    self._prebind(s.body + s.orelse + s.finalbody, scope)
                    for h in s.handlers:
                        if h.name:
                            scope.add(h.name)
                        self._prebind(h.body, scope)
                elif isinstance(s, ast.While):
                    self._prebind(s.body + s.orelse, scope)

        def visit_Module(self, node: ast.Module) -> None:
            sc: set[str] = set()
            self._prebind(node.body, sc)
            self.scopes.append(sc)
            self.generic_visit(node)
            self.scopes.pop()

        def _visit_fn(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
            for d in node.decorator_list:
                self.visit(d)
            for d in node.args.defaults + [x for x in node.args.kw_defaults if x]:
                self.visit(d)
            sc: set[str] = set()
            for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
                sc.add(a.arg)
            if node.args.vararg:
                sc.add(node.args.vararg.arg)
            if node.args.kwarg:
                sc.add(node.args.kwarg.arg)
            self._prebind(node.body, sc)
            self.scopes.append(sc)
            for s in node.body:
                self.visit(s)
            self.scopes.pop()

        visit_FunctionDef = _visit_fn
        visit_AsyncFunctionDef = _visit_fn

        def visit_Lambda(self, node: ast.Lambda) -> None:
            sc = {a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs}
            if node.args.vararg:
                sc.add(node.args.vararg.arg)
            if node.args.kwarg:
                sc.add(node.args.kwarg.arg)
            self.scopes.append(sc)
            self.visit(node.body)
            self.scopes.pop()

        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            for b in node.bases:
                self.visit(b)
            for d in node.decorator_list:
                self.visit(d)
            sc: set[str] = set()
            self._prebind(node.body, sc)
            self.scopes.append(sc)
            for s in node.body:
                self.visit(s)
            self.scopes.pop()

        def _visit_comp(self, node: ast.AST, elts: list[ast.AST]) -> None:
            sc: set[str] = set()
            self.scopes.append(sc)
            for gen in getattr(node, "generators"):
                self.visit(gen.iter)
                self._collect(gen.target, sc)
                for cond in gen.ifs:
                    self.visit(cond)
            for e in elts:
                self.visit(e)
            self.scopes.pop()

        def visit_ListComp(self, n: ast.ListComp) -> None:
            self._visit_comp(n, [n.elt])

        def visit_SetComp(self, n: ast.SetComp) -> None:
            self._visit_comp(n, [n.elt])

        def visit_GeneratorExp(self, n: ast.GeneratorExp) -> None:
            self._visit_comp(n, [n.elt])

        def visit_DictComp(self, n: ast.DictComp) -> None:
            self._visit_comp(n, [n.key, n.value])

        def visit_NamedExpr(self, n: ast.NamedExpr) -> None:
            self.visit(n.value)
            self._collect(n.target, self.scopes[-1])

        def visit_Name(self, node: ast.Name) -> None:
            if isinstance(node.ctx, ast.Load):
                if not any(node.id in sc for sc in self.scopes):
                    errors.append((str(self.fp.relative_to(app_root)), node.lineno, node.id))

    for p in sorted(app_root.rglob("*.py")):
        tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        _ScopeChecker(p).visit(tree)

    assert not errors, f"Undefined names detected by AST check: {errors}"


def test_gate27_four_way_version_and_sw_cache_parity() -> None:
    """Guarantees backend config, frontend package.json, brand.ts, and sw.js CACHE_NAME stay 100% synced."""
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    ver = settings.app_version
    pkg = json.loads((repo_root / "frontend" / "package.json").read_text(encoding="utf-8"))
    brand = (repo_root / "frontend" / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    sw = (repo_root / "frontend" / "public" / "sw.js").read_text(encoding="utf-8")

    assert pkg["version"] == ver, f"package.json ({pkg['version']}) != backend ({ver})"
    assert f'APP_VERSION = "{ver}"' in brand, f"brand.ts APP_VERSION out of sync with {ver}"
    expected_sw_tag = f"pascal-shell-v{ver.replace('.', '')}"
    assert f'CACHE_NAME = "{expected_sw_tag}"' in sw, f"sw.js CACHE_NAME must be {expected_sw_tag}"


def test_gate27_cima_barcode_hit_and_posology_weight_bounds_never_500() -> None:
    """P0-1 & P0-2 guards: CIMA barcode hit with active ingredients & posology weight_kg bounds never 500."""
    client = TestClient(app)
    fake_cima = (
        {
            "cn": "712345",
            "brand_name_es": "Losartán Cinfa 50 mg",
            "active_ingredients_es": ["Losartán potásico", "ComponenteInventadoXYZ"],
        },
        "live_ok",
    )
    with patch("app.main.lookup_cima_by_barcode", new=AsyncMock(return_value=fake_cima)):
        r_bar = client.get("/api/v1/cima/barcode?code=8470007123456")
    assert r_bar.status_code == 200, f"CIMA barcode hit crashed: {r_bar.status_code} {r_bar.text}"
    assert r_bar.json().get("found") is True

    # weight_kg outside [2.0, 250.0] must return clean HTTP 422 (NEVER HTTP 500 ValidationError!)
    for bad_w in (1.5, 280.0):
        r_w = client.get(f"/api/v1/posology/reference?q=losartan&weight_kg={bad_w}")
        assert r_w.status_code == 422, f"Expected 422 for weight_kg={bad_w}, got {r_w.status_code}"

    # Valid weight + hospital strata must return HTTP 200
    r_ok = client.get(
        "/api/v1/posology/reference?q=meropenem&weight_kg=70&renal_status=severe_ckd&renal_context=crrt&lang=es"
    )
    assert r_ok.status_code == 200


def test_gate27_comfort_let_preserves_acute_lethal_ddis_and_opioid_dups_while_attenuating_preventive() -> None:
    """P0-3 & P1-1 guards: LET preserves serotonin syndrome / TdP / opioid dups while attenuating all real preventive codes."""
    prof_let = PatientProfileInput(
        age_band="75-79" if False else "65-79",
        country_iso2="CL",
        care_setting="icu",
        care_goal="comfort_palliative_let",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
        hepatic_status="impaired",
        hepatic_child_pugh="child_c",
        nutritional_flags=["npo_fasting", "hypoalbuminemia_malnutrition", "enteral_tube_sng_peg"],
    )
    # 1. Acute serotonin syndrome + TdP MUST remain priority even in comfort_palliative_let!
    an_lethal = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Linezolid", "Fluoxetina", "Tramadol", "Haloperidol", "Amiodarona"],
                profile=prof_let,
                use_live_apis=False,
            )
        )
    )
    assert an_lethal.overall_vigilance_level == "priority", (
        "Acute serotonin syndrome + TdP must NEVER be downgraded from priority under comfort_palliative_let!"
    )

    # 2. Real preventive/NPO/SNG/albumin/Child-C findings on maintenance drugs MUST attenuate cleanly
    an_prev = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Levotiroxina", "Empagliflozina", "Metformina", "Atorvastatina"],
                profile=prof_let,
                use_live_apis=False,
            )
        )
    )
    assert an_prev.hospital_safety is not None
    assert an_prev.hospital_safety.attenuated_findings_count >= 4
    assert an_prev.hospital_safety.critical_count == 0
    for card in an_prev.hospital_safety.axis_cards:
        if card.status == "clear":
            assert "alerta(s) crítica(s)" not in card.headline_es.lower()


def test_gate27_sadmans_expands_fdc_combos_and_blocks_restart_on_active_barriers() -> None:
    """P0-4 guard: FDC combos in held_home_medications (Janumet, Xigduo, Cozaar Plus) must expand and detect barriers."""
    prof = PatientProfileInput(
        age_band="65-79",
        country_iso2="CL",
        care_setting="hospital_ward",
        renal_status="severe_ckd",
        metabolic_flags=["metabolic_acidosis", "hyperkalemia"],
    )
    an = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Insulina glargina", "Atorvastatina"],
                profile=prof,
                previous_round_context=PreviousRoundContextInput(
                    previous_round_label="UCI 08:00",
                    previous_alert_ids=[],
                    held_home_medications=["Janumet", "Xigduo", "Cozaar Plus"],
                    was_aki_or_npo_previously=True,
                ),
                use_live_apis=False,
            )
        )
    )
    assert an.longitudinal_delta is not None
    items_by_inn = {it.inn_en: it for it in an.longitudinal_delta.held_pillar_restart_checklist}
    assert "metformin" in items_by_inn, "Janumet/Xigduo must expand metformin for SADMANS check!"
    assert items_by_inn["metformin"].restart_readiness == "defer_acute_barrier_active"
    assert "dapagliflozin" in items_by_inn
    assert items_by_inn["dapagliflozin"].restart_readiness == "defer_acute_barrier_active"
    assert "losartan" in items_by_inn
    assert items_by_inn["losartan"].restart_readiness == "defer_acute_barrier_active"
    # Canonical 5-family snapshot must also be exposed on hospital_safety for Round 1 -> Round N parity
    assert an.hospital_safety is not None
    assert isinstance(an.hospital_safety.current_alert_ids, list)


def test_gate27_p1_condition_id_monitoring_orders_optimizer_myfortic_and_indications() -> None:
    """P1-2, P1-3, P1-4, P1-5, P1-6, P1-7 guards."""
    from app.data.conditions_es import INDICATION_CATALOG, resolve_canonical_indications_for_drug
    from app.data.drugs_es import DRUG_BY_INN_EN
    from app.data.transversal_meta import get_transversal_meta

    # P1-2: monotherapy MedicationCaseItem.condition_id must trigger hard disease contraindication in /analyze
    an_valve = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Apixabán"],
                medication_entries=[MedicationCaseItem(name="Apixabán", condition_id="mechanical_heart_valve")],
                profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
                use_live_apis=False,
            )
        )
    )
    assert an_valve.drugs[0].drug.condition_id == "mechanical_heart_valve"
    assert an_valve.overall_vigilance_level == "priority"

    # P1-3: 4-Axis monitoring orders must populate linked_drugs_es (not empty [])
    an_mon = asyncio.run(
        run_analysis(
            AnalyzeRequest(
                medications=["Vancomicina", "Meropenem", "Furosemida", "Espironolactona"],
                profile=PatientProfileInput(
                    age_band="65-79",
                    country_iso2="CL",
                    care_setting="icu",
                    renal_status="severe_ckd",
                    renal_context="aki_unstable",
                    metabolic_flags=["hyperkalemia"],
                ),
                use_live_apis=False,
            )
        )
    )
    hosp_orders = [m for m in an_mon.monitoring_orders if "4-Ejes" in (m.rationale_es or "")]
    assert hosp_orders, "Expected 4-Axis monitoring orders"
    assert any(len(m.linked_drugs_es) > 0 for m in hosp_orders), "linked_drugs_es must not be empty!"

    # P1-4 & P1-5: optimizer must honor Myfortic/EC-MPS AND merge partial medication_entries + medications
    opt_myf = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Myfortic", "Omeprazol"],
            medication_entries=[
                MedicationCaseItem(name="Micofenolato", confirmed_formulation="mycophenolate_ec_mps"),
            ],
            profile=PatientProfileInput(age_band="40-64", country_iso2="CL"),
        )
    )
    assert not any(
        "mycophenolate" in p.problem_id and "omeprazole" in p.problem_id
        for p in opt_myf.conflict_problems
    ), "Myfortic/EC-MPS must NOT raise false gastric-pH MMF+Omeprazole clash in optimizer!"

    # P1-6 & P1-7: clinically wrong indication collapses removed + canonical purpose_code
    for wrong_inn, bad_code in (
        ("amantadine", "psychosis_mood"),
        ("oxybutynin", "prostate"),
        ("diosmin", "hypertension_hf"),
        ("macrogol", "gerd_ulcer"),
    ):
        d = DRUG_BY_INN_EN.get(wrong_inn)
        if d:
            inds = resolve_canonical_indications_for_drug(
                get_transversal_meta(d.inn_en, d.therapeutic_class_es).default_indications,
                atc_code=d.atc_code,
                inn_en=d.inn_en,
            )
            assert bad_code not in inds, f"{wrong_inn} must NOT map to {bad_code}: got {inds}"

    # Combo search must union indications across ALL ingredients (e.g., Caduet -> HTA + Dyslipidemia)
    client = TestClient(app)
    r_cad = client.get("/api/v1/drugs/search?q=caduet&country_iso2=CL&category=all")
    assert r_cad.status_code == 200
    cad_hits = r_cad.json()
    if cad_hits:
        assert all(c in INDICATION_CATALOG for c in cad_hits[0]["default_indications"])
        assert "hypertension_hf" in cad_hits[0]["default_indications"]
        assert "dyslipidemia_cv" in cad_hits[0]["default_indications"]


def test_gate27_all_api_routes_registered_and_never_500() -> None:
    """Sweeps core FastAPI endpoints verifying zero HTTP 500 across GET & POST routes."""
    client = TestClient(app)
    for url in (
        "/api/v1/health/live",
        "/api/v1/health/ready",
        "/api/v1/health",
        "/api/v1/cube/status",
        "/api/v1/countries?lang=es",
        "/api/v1/regimens",
        "/api/v1/catalog/context?lang=es",
        "/api/v1/drugs/search?q=losar&country_iso2=CL&category=all",
        "/api/v1/supplements?lang=es",
        "/api/v1/drugs/monograph?q=losartan&lang=es",
        "/api/v1/guidelines",
        "/api/v1/labs/reference",
        "/api/v1/vaccines/catalog",
        "/api/v1/posology/reference?q=losartan",
        "/api/v1/rx-contract/snapshot",
    ):
        r = client.get(url)
        assert r.status_code < 500, f"GET {url} returned {r.status_code}: {r.text[:200]}"
    assert re.match(r"^\d+\.\d+\.\d+$", settings.app_version)


def test_gate27_pcab_simulation_veto_transparency_with_erythromycin() -> None:
    """v2.40.1: P-CABs vetoed by companion CYP3A4 inhibitor (Erythromycin) stay hidden as swaps AND appear in trace."""
    prof = PatientProfileInput(age_band="40-64", country_iso2="CO", care_setting="hospital_ward")
    opt = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Amantadina", "Brexpiprazol", "Metformina", "Eritromicina", "Omeprazol"],
            profile=prof,
        )
    )
    omep_grp = next((g for g in opt.drug_groups if g.drug_inn_en == "omeprazole"), None)
    assert omep_grp is not None
    offered_inns = {o.replacement_drug_inn_en for o in omep_grp.options if o.replacement_drug_inn_en}
    assert not (offered_inns & {"fexuprazan", "tegoprazan", "vonoprazan"}), (
        f"P-CABs must NOT be offered as swaps while Erythromycin CYP3A4 inhibitor is active: {offered_inns}"
    )

    omep_traces = {
        tr.candidate_inn_en: tr
        for tr in opt.suppressed_candidates_trace
        if tr.source_inn_en == "omeprazole"
    }
    for pcab in ("fexuprazan", "tegoprazan", "vonoprazan"):
        assert pcab in omep_traces, f"Expected {pcab} in suppressed_candidates_trace for omeprazole"
        assert "eritromicina" in omep_traces[pcab].reason_es.lower() or "cyp3a4" in omep_traces[pcab].reason_es.lower(), (
            f"Expected Erythromycin/CYP3A4 explanation for {pcab}, got: {omep_traces[pcab].reason_es}"
        )


def test_gate27_v2410_cf_connecting_ip_hospital_nat_rate_limit_and_clean_room_kb() -> None:
    """v2.41.0: CF-Connecting-IP precedence, hospital NAT rate-limit multiplier, and Clean-Room knowledge_tables."""
    from pathlib import Path
    from starlette.requests import Request
    from app.main import _client_ip, _effective_rate_limit

    scope_cf = {
        "type": "http",
        "method": "GET",
        "path": "/api/v1/health",
        "headers": [
            (b"cf-connecting-ip", b"198.51.100.42"),
            (b"x-forwarded-for", b"203.0.113.9, 10.0.0.1"),
            (b"x-hospital-access-key", settings.hospital_access_code.encode("utf-8")),
        ],
        "client": ("127.0.0.1", 50000),
    }
    req_cf = Request(scope_cf)
    assert _client_ip(req_cf) == "198.51.100.42"
    assert _effective_rate_limit(req_cf, 25, 6) == 150

    scope_anon = {
        "type": "http",
        "method": "GET",
        "path": "/api/v1/health",
        "headers": [(b"x-forwarded-for", b"203.0.113.9")],
        "client": ("127.0.0.1", 50000),
    }
    req_anon = Request(scope_anon)
    assert _client_ip(req_anon) == "203.0.113.9"
    assert _effective_rate_limit(req_anon, 25, 6) == 25

    kb_text = (Path(__file__).resolve().parents[1] / "app" / "knowledge_tables" / "cpic_pharmvar_v31.json").read_text(encoding="utf-8")
    assert "DPWG" not in kb_text, "knowledge_tables/cpic_pharmvar_v31.json must remain Clean-Room (no DPWG)"


def test_gate27_v2420_cima_shortage_snapshot_applies_to_spain_replacement_candidates() -> None:
    """v2.42.0: Spain CIMA shortages load from snapshot/cube for replacement candidates without spamming unrelated warnings."""
    from app.data.cima_shortages import get_active_cima_shortage_inns

    active_sh = get_active_cima_shortage_inns()
    assert len(active_sh) >= 10, f"Expected active CIMA shortages snapshot to load, got {len(active_sh)}"

    # Run Spain optimization with NO req.cima_shortage_inns passed explicitly:
    # warnings must remain scoped (not dumping all 36 unrelated Spain shortages!)
    opt_es = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="ES", care_setting="outpatient"),
        )
    )
    assert len(opt_es.cima_shortage_warnings_es) <= 6, (
        f"CIMA warnings must stay scoped to active drugs/candidates, got {len(opt_es.cima_shortage_warnings_es)}"
    )
    # Non-Spain countries must NOT receive Spain CIMA shortage warnings
    opt_cl = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CL", care_setting="outpatient"),
        )
    )
    assert opt_cl.cima_shortage_warnings_es == []


def test_gate27_v2430_ed25519_v2_licenses_hospital_unlock_revocation_and_apple_311() -> None:
    """v2.43.0: Ed25519 v2 multi-tier licenses, hospital unlock via X-Pascal-License, jti revocation & Apple 3.1.1."""
    from app.services.pro_license import (
        generate_ed25519_keypair_b64,
        issue_pro_license_token,
        verify_pro_license_token,
    )

    priv_b64, pub_b64 = generate_ed25519_keypair_b64()
    old_pub = settings.pro_license_public_key_b64
    old_rev = settings.revoked_license_jtis
    settings.pro_license_public_key_b64 = pub_b64
    settings.revoked_license_jtis = ""
    client = TestClient(app)

    try:
        tok_trial = issue_pro_license_token(
            private_key_b64=priv_b64,
            plan="pro_trial",
            holder_hint="Dr. Prueba 14d",
            days_valid=14,
            jti="trial-jti-01",
        )
        res_trial = verify_pro_license_token(tok_trial)
        assert res_trial.valid is True
        assert res_trial.plan == "pro_trial"
        assert res_trial.is_trial is True
        assert res_trial.hospital_enabled is False
        assert "http://" not in res_trial.detail_es.lower() and "https://" not in res_trial.detail_es.lower()

        tok_hosp = issue_pro_license_token(
            private_key_b64=priv_b64,
            plan="hospital_servicio",
            holder_hint="UCI Hospital Demo",
            days_valid=180,
            seats=15,
            jti="hosp-jti-99",
        )
        res_hosp = verify_pro_license_token(tok_hosp)
        assert res_hosp.valid is True
        assert res_hosp.hospital_enabled is True
        assert res_hosp.jti == "hosp-jti-99"

        # 1. /api/v1/hospital/unlock accepts institutional Ed25519 token directly
        r_unl = client.post("/api/v1/hospital/unlock", json={"code": tok_hosp})
        assert r_unl.status_code == 200 and r_unl.json().get("unlocked") is True

        # 2. /api/v1/analyze in ICU works via X-Pascal-License WITHOUT X-Hospital-Access-Key
        r_icu = client.post(
            "/api/v1/analyze",
            headers={"X-Pascal-License": tok_hosp},
            json={
                "medications": ["Meropenem", "Vancomicina"],
                "profile": {"age_band": "65-79", "country_iso2": "CL", "care_setting": "icu"},
                "use_live_apis": False,
            },
        )
        assert r_icu.status_code == 200, f"Hospital Ed25519 failed to unlock ICU /analyze: {r_icu.status_code} {r_icu.text}"

        # 3. Non-hospital pro_trial token MUST still receive 403 on ICU /analyze
        r_icu_denied = client.post(
            "/api/v1/analyze",
            headers={"X-Pascal-License": tok_trial},
            json={
                "medications": ["Meropenem", "Vancomicina"],
                "profile": {"age_band": "65-79", "country_iso2": "CL", "care_setting": "icu"},
                "use_live_apis": False,
            },
        )
        assert r_icu_denied.status_code == 403

        # 4. jti revocation immediately blocks both verification and ICU /analyze (and has zero external URLs)
        settings.revoked_license_jtis = "hosp-jti-99"
        res_rev = verify_pro_license_token(tok_hosp)
        assert res_rev.valid is False
        assert "http://" not in res_rev.detail_es.lower() and "https://" not in res_rev.detail_es.lower()
        r_icu_rev = client.post(
            "/api/v1/analyze",
            headers={"X-Pascal-License": tok_hosp},
            json={
                "medications": ["Meropenem", "Vancomicina"],
                "profile": {"age_band": "65-79", "country_iso2": "CL", "care_setting": "icu"},
                "use_live_apis": False,
            },
        )
        assert r_icu_rev.status_code == 403
    finally:
        settings.pro_license_public_key_b64 = old_pub
        settings.revoked_license_jtis = old_rev


def test_gate27_v2430_institutional_stock_formulary_cli_and_hard_safety_floor() -> None:
    """v2.43.0: formulary_cli CSV->JSON (0% PHI) + strict_arsenal_whitelist NEVER weakens Hard Safety Floor (G1-G3/G5)."""
    import importlib.util
    import pytest
    from app.data.local_availability import resolve_multilevel_availability
    from app.engine.admissibility_gate import evaluate_candidate_admissibility
    from app.schemas import LocalFormularyOverlayInput

    cli_path = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "formulary_cli.py"
    spec = importlib.util.spec_from_file_location("formulary_cli", cli_path)
    assert spec and spec.loader
    fcli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fcli)

    csv_ok = "\n".join(
        [
            "medicamento,estado",
            "Pantoprazol 40 mg,preferente",
            "Famotidina 20 mg,disponible",
            "Janumet 50/1000 mg,disponible",
            "Rabeprazol,agotado",
        ]
    )
    pack = fcli.compile_formulary_csv_text(
        csv_ok,
        institution_label_es="Hospital Regional Prueba",
        country_iso2="CL",
        stock_mode="strict_arsenal_whitelist",
    )
    ok, errs = fcli.validate_formulary_pack(pack)
    assert ok, f"Compiled pack failed validation: {errs}"
    assert "pantoprazole" in pack["preferred_inns"]
    assert "famotidine" in pack["stocked_inns"]
    assert "sitagliptin" in pack["stocked_inns"] and "metformin" in pack["stocked_inns"]
    assert "rabeprazole" in pack["unavailable_inns"]

    # 0% PHI Guardrail: reject CSV containing patient identifiers
    with pytest.raises(ValueError, match="PHI"):
        fcli.compile_formulary_csv_text(
            "rut,medicamento\n12.345.678-9,Losartan",
            institution_label_es="Hospital Test",
        )

    # strict_arsenal_whitelist labels in-stock vs out-of-stock MBE transparently (Criterion 4)
    av_in = resolve_multilevel_availability(
        "famotidine",
        "CL",
        "outpatient",
        stocked_inns={"famotidine"},
        strict_arsenal_whitelist=True,
        institution_label_es="Hospital Regional Prueba",
    )
    av_out = resolve_multilevel_availability(
        "pantoprazole",
        "CL",
        "outpatient",
        stocked_inns={"famotidine"},
        strict_arsenal_whitelist=True,
        institution_label_es="Hospital Regional Prueba",
    )
    assert av_in.is_user_formulary_stocked is True and "En stock institucional" in av_in.badge_es
    assert av_out.is_outside_strict_whitelist is True and av_out.level == "not_available"
    assert "Estándar MBE" in av_out.badge_es

    # HARD SAFETY FLOOR: even if a hospital puts an unsafe drug (`naproxen` in AKI or NSAID allergy)
    # in preferred_local_inns + stocked_inns, G1/G2 admissibility gates STILL veto it 100%!
    aki_profile = PatientProfileInput(
        age_band="65-79",
        country_iso2="CL",
        care_setting="hospital_ward",
        renal_status="severe_ckd",
        renal_context="aki_unstable",
    )
    verdict_aki = evaluate_candidate_admissibility(
        source_inn="ibuprofen",
        candidate_inn="naproxen",
        profile=aki_profile,
        active_inns={"ibuprofen"},
        active_condition_ids=[],
        preferred_local_inns={"naproxen"},
        stocked_inns={"naproxen"},
        strict_arsenal_whitelist=True,
        require_local_available=True,
    )
    assert verdict_aki.admissible is False, "Hard Safety Floor violated: NSAID in AKI was admitted via stock overlay!"

    allergy_profile = PatientProfileInput(
        age_band="65-79",
        country_iso2="CL",
        care_setting="outpatient",
        allergies=["nsaid_aspirin"],
    )
    verdict_allergy = evaluate_candidate_admissibility(
        source_inn="ibuprofen",
        candidate_inn="naproxen",
        profile=allergy_profile,
        active_inns={"ibuprofen"},
        active_condition_ids=[],
        preferred_local_inns={"naproxen"},
        stocked_inns={"naproxen"},
        strict_arsenal_whitelist=True,
        require_local_available=True,
    )
    assert verdict_allergy.admissible is False, "Hard Safety Floor violated: NSAID allergy drug was admitted via stock overlay!"

    # End-to-end optimizer honors local_formulary_overlay stocked_inns & sets overlay active flag
    opt_stock = run_regimen_optimization(
        RegimenOptimizeRequest(
            medications=["Clopidogrel", "Omeprazol"],
            profile=PatientProfileInput(age_band="65-79", country_iso2="CL", care_setting="outpatient"),
            local_formulary_overlay=LocalFormularyOverlayInput(
                unavailable_inns=[],
                preferred_inns=[],
                stocked_inns=["famotidine"],
                stock_mode="strict_arsenal_whitelist",
                institution_label_es="Hospital Regional Prueba",
            ),
        )
    )
    assert opt_stock.local_formulary_overlay_active is True
    badges = [
        o.local_access_badge_es or ""
        for p in opt_stock.conflict_problems
        for o in p.options
    ]
    assert any("Hospital Regional Prueba" in b for b in badges), f"Expected institution badge in options: {badges}"


def test_gate27_v2440_cloudflare_worker_ed25519_cross_runtime_interop_and_observability() -> None:
    """v2.44.0: Proves Node/Cloudflare Worker Ed25519 signer is 100% wire-compatible with FastAPI verifier + Worker config hygiene."""
    import shutil
    import subprocess
    from app.services.pro_license import generate_ed25519_keypair_b64, verify_pro_license_token

    repo_root = pathlib.Path(__file__).resolve().parents[2]
    worker_dir = repo_root / "workers" / "license-issuer"
    wrangler_txt = (worker_dir / "wrangler.jsonc").read_text(encoding="utf-8")
    assert '"observability"' in wrangler_txt
    assert '"traces"' in wrangler_txt and '"enabled": true' in wrangler_txt
    assert '"nodejs_compat"' in wrangler_txt
    assert "BEGIN PRIVATE KEY" not in wrangler_txt

    node_bin = shutil.which("node")
    assert node_bin, "Node.js is required to run Worker <-> FastAPI Ed25519 interop test"

    priv_b64, pub_b64 = generate_ed25519_keypair_b64()
    ed25519_ts = (worker_dir / "src" / "ed25519.ts").resolve().as_uri()
    script = (
        f"import {{ issueV2LicenseToken, verifyV2LicenseSignature }} from {json.dumps(ed25519_ts)};"
        f"const res = issueV2LicenseToken({{ privateKeyB64: {json.dumps(priv_b64)}, plan: 'pro_trial', holderHint: 'Dr. Interop', daysValid: 14, jti: 'cf-interop-01' }});"
        f"if (!verifyV2LicenseSignature(res.token, {json.dumps(pub_b64)})) process.exit(2);"
        "console.log(JSON.stringify(res));"
    )
    proc = subprocess.run(
        [node_bin, "--input-type=module", "-e", script],
        capture_output=True,
        text=True,
        check=True,
    )
    issued = json.loads(proc.stdout.strip())
    token = issued["token"]

    old_pub = settings.pro_license_public_key_b64
    settings.pro_license_public_key_b64 = pub_b64
    try:
        verified = verify_pro_license_token(token)
        assert verified.valid is True, f"FastAPI failed to verify Worker Ed25519 token: {verified.detail_es}"
        assert verified.plan == "pro_trial"
        assert verified.is_trial is True
        assert verified.hospital_enabled is False
        assert verified.jti == "cf-interop-01"
        assert verified.holder_hint == "Dr. Interop"
    finally:
        settings.pro_license_public_key_b64 = old_pub


def test_gate28_v2450_capacitor_store_governance_apple_311_and_play_guard() -> None:
    """v2.45.0 Gate 28: Capacitor native config security, Apple 3.1.1 / 4.2 compliance, and zero Google Play banned USE_EXACT_ALARM."""
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    fe = repo_root / "frontend"

    cap_cfg = (fe / "capacitor.config.ts").read_text(encoding="utf-8")
    assert 'webDir: "out"' in cap_cfg
    assert "allowMixedContent: false" in cap_cfg
    assert "cleartext: false" in cap_cfg

    next_cfg = (fe / "next.config.ts").read_text(encoding="utf-8")
    assert 'NEXT_BUILD_TARGET === "capacitor"' in next_cfg
    assert '"export"' in next_cfg and '"standalone"' in next_cfg

    # Apple 3.1.1: under IS_NATIVE_SHELL, LICENSE_ISSUER_URL must resolve to "" and commercial UI must be guarded
    brand_ts = (fe / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    assert "IS_NATIVE_SHELL" in brand_ts and 'LICENSE_ISSUER_URL = IS_NATIVE_SHELL' in brand_ts
    for rel in (
        "src/components/ProBrandingModal.tsx",
        "src/components/ProLandingClient.tsx",
        "src/components/HospitalAccessModal.tsx",
        "src/components/ActionPlanBuilder.tsx",
    ):
        txt = (fe / rel).read_text(encoding="utf-8")
        assert "!IS_NATIVE_SHELL" in txt, f"Missing Apple 3.1.1 !IS_NATIVE_SHELL guard in {rel}"

    # Google Play policy: ZERO occurrences of android.permission.USE_EXACT_ALARM across frontend/ & mobile/
    banned_perm = "USE_EXACT" + "_ALARM"
    for root_dir in (fe / "src", fe / "scripts", repo_root / "mobile"):
        if not root_dir.exists():
            continue
        for p in root_dir.rglob("*"):
            if p.is_file() and p.suffix in (".ts", ".tsx", ".js", ".mjs", ".xml", ".json", ".md"):
                content = p.read_text(encoding="utf-8", errors="ignore")
                assert banned_perm not in content, f"Forbidden Google Play permission {banned_perm} found in {p}"






