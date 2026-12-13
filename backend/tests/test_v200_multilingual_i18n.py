"""v2.0.0 Multilingual Global Platform (ES / EN / PT), Global Brands & No-SaMD CI Guardrails."""

import re

import pytest
from fastapi.testclient import TestClient

from app.data.drugs_es import COMBO_CATALOG, DRUG_CATALOG, search_local_drugs
from app.i18n.drug_names import get_drug_display_name
from app.i18n.guidelines_i18n import GUIDELINES_EN, GUIDELINES_PT
from app.i18n.labs_en_data import LABS_EN
from app.i18n.labs_pt_data import LABS_PT
from app.main import app


client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. Global Brands Overlay (Brazil, Portugal, US, UK, Canada, Australia, India)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "brand_query,expected_inn_en",
    [
        ("Glifage", "metformin"),
        ("Puran T4", "levothyroxine"),
        ("Aradois", "losartan"),
        ("Marevan", "warfarin"),
        ("Ben-u-ron", "acetaminophen"),
        ("Tylenol", "acetaminophen"),
        ("Dolo 650", "acetaminophen"),
        ("Synthroid", "levothyroxine"),
        ("Lipitor", "atorvastatin"),
        ("Eliquis", "apixaban"),
        ("Nurofen", "ibuprofen"),
        ("Ventolin", "salbutamol"),
        ("Albuterol", "salbutamol"),
        ("Zoloft", "sertraline"),
        ("Carbolitium", "lithium"),
        ("Prograf", "tacrolimus"),
    ],
)
def test_global_single_drug_brands_resolve_cleanly(brand_query: str, expected_inn_en: str):
    hits = search_local_drugs(brand_query, limit=3)
    assert hits, f"Expected search hit for global brand {brand_query}"
    top_obj = hits[0][0]
    assert getattr(top_obj, "inn_en", None) == expected_inn_en


@pytest.mark.parametrize(
    "combo_query,expected_ingredients",
    [
        ("Dorflex", {"metamizole", "orphenadrine", "caffeine"}),
        ("Tylex", {"acetaminophen", "codeine"}),
        ("Co-codamol", {"acetaminophen", "codeine"}),
        ("Co-amoxiclav", {"amoxicillin", "clavulanic acid"}),
        ("Excedrin", {"acetaminophen", "aspirin", "caffeine"}),
        ("Advil Dual Action", {"ibuprofen", "acetaminophen"}),
        ("Aradois H", {"losartan", "hydrochlorothiazide"}),
    ],
)
def test_global_fdc_combos_expand_accurately(combo_query: str, expected_ingredients: set[str]):
    res = client.post(
        "/api/v1/analyze",
        json={"medications": [combo_query], "lang": "en", "use_live_apis": False},
    )
    assert res.status_code == 200
    inns = {d["drug"]["inn_en"] for d in res.json()["drugs"]}
    assert expected_ingredients.issubset(inns)


def test_all_382_drugs_have_clean_en_and_pt_display_names():
    assert len(DRUG_CATALOG) == 382
    assert len(COMBO_CATALOG) >= 134
    for d in DRUG_CATALOG:
        en_name = get_drug_display_name(d.inn_en, d.inn_es, "en")
        pt_name = get_drug_display_name(d.inn_en, d.inn_es, "pt")
        assert en_name.strip() and pt_name.strip()
    assert get_drug_display_name("acetaminophen", "Paracetamol", "en") == "Acetaminophen (Paracetamol)"
    assert get_drug_display_name("salbutamol", "Salbutamol", "en") == "Salbutamol (Albuterol)"
    assert get_drug_display_name("simvastatin", "Simvastatina", "pt") == "Sinvastatina"
    assert get_drug_display_name("amlodipine", "Amlodipino", "pt") == "Anlodipino"


# ---------------------------------------------------------------------------
# 2. End-to-End Multilingual API Parity (ES / EN / PT)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lang,expected_country_es", [("es", "España"), ("en", "Spain"), ("pt", "Espanha")])
def test_countries_and_metadata_endpoints_localize_in_es_en_pt(lang: str, expected_country_es: str):
    c_res = client.get(f"/api/v1/countries?lang={lang}")
    assert c_res.status_code == 200
    body = c_res.json()
    assert body["lang"] == lang
    assert set(body["supported_languages"]) == {"es", "en", "pt"}
    assert set(body["planned_languages"]) == {"fr", "de", "it"}
    spain = next(c for c in body["countries"] if c["iso2"] == "ES")
    assert spain["name_es"] == expected_country_es

    r_res = client.get(f"/api/v1/regimens?lang={lang}")
    assert r_res.status_code == 200
    assert len(r_res.json()) >= 6

    ctx_res = client.get(f"/api/v1/catalog/context?lang={lang}")
    assert ctx_res.status_code == 200
    assert ctx_res.json()["lang"] == lang


@pytest.mark.parametrize("lang", ["es", "en", "pt"])
def test_guidelines_and_labs_have_100_percent_coverage_across_3_languages(lang: str):
    g_res = client.get(f"/api/v1/guidelines?country_iso2=GB&include_local_delta=true&lang={lang}")
    assert g_res.status_code == 200
    g_body = g_res.json()
    assert g_body["lang"] == lang
    assert len(g_body["guidelines"]) == 12

    l_res = client.get(f"/api/v1/labs/reference?lang={lang}")
    assert l_res.status_code == 200
    l_body = l_res.json()
    assert l_body["lang"] == lang
    assert len(l_body["exams"]) == 17

    if lang == "en":
        assert "Non-SaMD" in l_body["no_samd_notice_es"]
        hta = next(g for g in g_body["guidelines"] if g["domain_code"] == "hypertension")
        assert hta["title_es"] == "Hypertension and Elevated Blood Pressure"
        tsh = next(x for x in l_body["exams"] if x["exam_id"] == "tsh_ft4")
        assert "biotin" in " ".join(tsh["exam_day_prep_steps_es"]).lower()
    elif lang == "pt":
        assert "Não-SaMD" in l_body["no_samd_notice_es"]
        hta = next(g for g in g_body["guidelines"] if g["domain_code"] == "hypertension")
        assert "Hipertensão" in hta["title_es"]
        tsh = next(x for x in l_body["exams"] if x["exam_id"] == "tsh_ft4")
        assert "biotina" in " ".join(tsh["exam_day_prep_steps_es"]).lower()


def test_analyze_and_passive_adr_work_natively_in_english_and_portuguese():
    # English full analysis (US brands)
    r_en = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Synthroid", "Enalapril", "Aldactone", "Lipitor"],
            "profile": {"age_band": "65-79", "country_iso2": "US"},
            "lang": "en",
            "use_live_apis": False,
        },
    )
    assert r_en.status_code == 200
    b_en = r_en.json()
    assert b_en["lang"] == "en"
    assert "Non-SaMD" in b_en["disclaimer_es"]
    assert any(x["exam_id"] == "tsh_ft4" and x["hold_pill_until_after_draw"] for x in b_en["lab_exam_guides"])

    # Portuguese full analysis (Brazil brands)
    r_pt = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Puran T4", "Aradois", "Glifage", "Dorflex"],
            "profile": {"age_band": "65-79", "country_iso2": "BR"},
            "lang": "pt",
            "use_live_apis": False,
        },
    )
    assert r_pt.status_code == 200
    b_pt = r_pt.json()
    assert b_pt["lang"] == "pt"
    assert "Não-SaMD" in b_pt["disclaimer_es"]
    drug_names_pt = {d["drug"]["inn_es"] for d in b_pt["drugs"]}
    assert "Losartana" in drug_names_pt
    assert "Dipirona (Metamizol)" in drug_names_pt

    # Passive ADR in EN & PT detecting urgent rhabdomyolysis red flag
    adr_en = client.post(
        "/api/v1/passive-adr-check",
        json={"medications": ["simvastatin", "clarithromycin"], "symptom_text": "muscle pain and dark urine", "lang": "en"},
    )
    assert adr_en.status_code == 200
    assert adr_en.json()["triage_level"] == "urgent_er"
    assert "same-day" in adr_en.json()["headline_es"].lower()

    adr_pt = client.post(
        "/api/v1/passive-adr-check",
        json={"medications": ["sinvastatina", "claritromicina"], "symptom_text": "dor muscular e urina escura", "lang": "pt"},
    )
    assert adr_pt.status_code == 200
    assert adr_pt.json()["triage_level"] == "urgent_er"
    assert "hoje" in adr_pt.json()["headline_es"].lower()


# ---------------------------------------------------------------------------
# 3. MULTILINGUAL AUTOMATED NO-SaMD & CLEAN-ROOM CI GUARDRAILS (EN + PT)
# ---------------------------------------------------------------------------


RESTRICTED_SOURCE_RE = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)

FORBIDDEN_IMPERATIVE_MULTILINGUAL_RE = re.compile(
    r"(stop taking immediately|discontinue immediately|reduce your dose to \d+|take \d+\s*mg|"
    r"suspenda imediatamente|reduza sua dose para \d+|administre \d+\s*mg)",
    re.IGNORECASE,
)


def _flatten_strings(obj) -> list[str]:
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            out.extend(_flatten_strings(v))
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            out.extend(_flatten_strings(v))
    return out


def test_ci_guardrail_en_pt_overlays_100_percent_clean_and_non_prescriptive():
    assert len(GUIDELINES_EN) == 12
    assert len(GUIDELINES_PT) == 12
    assert len(LABS_EN) == 17
    assert len(LABS_PT) == 17

    for label, dataset in [
        ("GUIDELINES_EN", GUIDELINES_EN),
        ("GUIDELINES_PT", GUIDELINES_PT),
        ("LABS_EN", LABS_EN),
        ("LABS_PT", LABS_PT),
    ]:
        for key, entry in dataset.items():
            joined = " ".join(_flatten_strings(entry))
            m_src = RESTRICTED_SOURCE_RE.search(joined)
            assert not m_src, f"Clean-room violation in {label}[{key}]: {m_src.group(0)}"
            m_imp = FORBIDDEN_IMPERATIVE_MULTILINGUAL_RE.search(joined)
            assert not m_imp, f"No-SaMD imperative violation in {label}[{key}]: {m_imp.group(0)}"
