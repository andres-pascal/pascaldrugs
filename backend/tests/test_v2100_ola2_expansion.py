"""Comprehensive regression tests for v2.10.0 Ola 2 Complete Catalog Expansion (+64 INNs -> 527, +8 FDCs -> 160, +60 DDIs -> 486, +64 Tier-1 posologies -> 250)."""

from __future__ import annotations

import pathlib
import re

from fastapi.testclient import TestClient

from app.data.ddi_curated import CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app


client = TestClient(app)

RESTRICTED_PATTERN = re.compile(
    r"\b(UpToDate|DynaMed|Lexicomp|Micromedex|Sanford|BNF|BNFc|Martindale|AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|Beers|CredibleMeds|DPWG|ClinPGx|PharmGKB)\b",
    re.IGNORECASE,
)


def test_v2100_catalog_counts_duplicates_and_clean_room_sweep():
    assert len(DRUG_CATALOG) >= 527
    assert len(COMBO_CATALOG) >= 160
    assert len(CURATED_DDIS) >= 480
    assert len(POSOLOGY_CURATED_TIER1) >= 250

    # Zero duplicate INNs
    inns = [d.inn_en.lower() for d in DRUG_CATALOG]
    assert len(inns) == len(set(inns))

    # Every Tier-1 posology key must map to a valid catalog INN
    catalog_set = set(inns)
    missing = [k for k in POSOLOGY_CURATED_TIER1 if k not in catalog_set]
    assert missing == [], f"Tier-1 posology specs missing from DRUG_CATALOG: {missing}"

    # 100% Clean-Room sweep across all three new v2.10.0 data modules
    base = pathlib.Path(__file__).resolve().parent.parent / "app" / "data"
    for fname in (
        "pack_v2100_catalog_expansion.py",
        "pack_v2100_ddis.py",
        "pack_v2100_posology_expansion.py",
    ):
        text = (base / fname).read_text(encoding="utf-8")
        m = RESTRICTED_PATTERN.search(text)
        assert m is None, f"Restricted source '{m.group(0)}' leaked in {fname}"


def test_v2100_alias_splits_and_new_fdcs():
    # Isordil / dinitrato de isosorbida now cleanly maps to isosorbide dinitrate (NOT mononitrate)
    for alias in ("Isordil", "Dinitrato de isosorbida"):
        entry, _ = find_local_drug(alias)
        assert entry is not None and entry.inn_en == "isosorbide dinitrate", f"Alias split failed for {alias}"

    # Neo-Tomizol -> carbimazole; Resincalcio -> polystyrene sulfonate
    for alias, expected in (
        ("Neo-Tomizol", "carbimazole"),
        ("Resincalcio", "polystyrene sulfonate"),
        ("Ferinject", "ferric carboxymaltose"),
        ("Revolade", "eltrombopag"),
        ("Adempas", "riociguat"),
        ("Bonviva", "ibandronate"),
        ("MabThera", "rituximab"),
        ("Enbrel", "etanercept"),
        ("Olumiant", "baricitinib"),
        ("Jakavi", "ruxolitinib"),
    ):
        entry, _ = find_local_drug(alias)
        assert entry is not None and entry.inn_en == expected, f"Failed brand alias {alias} -> {expected}"

    # Combigan, BiDil, Seglentis, Ganfort FDC expansion
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Combigan", "BiDil", "Seglentis", "Ganfort"],
            "profile": {"age_band": "65-79", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    inns = {d["drug"]["inn_en"] for d in resp.json()["drugs"]}
    assert {
        "brimonidine",
        "timolol",
        "hydralazine",
        "isosorbide dinitrate",
        "celecoxib",
        "tramadol",
        "bimatoprost",
    }.issubset(inns)


def test_v2100_high_alert_ddis_and_posology_guardrails():
    # Key Ola-2 DDIs exist in curated cube
    for pair in (
        ("fusidic acid", "simvastatin"),
        ("fusidic acid", "atorvastatin"),
        ("riociguat", "nitroglycerin"),
        ("riociguat", "isosorbide dinitrate"),
        ("flucloxacillin", "acetaminophen"),
        ("ertapenem", "valproic acid"),
        ("disulfiram", "metronidazole"),
        ("praziquantel", "rifampin"),
        ("minocycline", "isotretinoin"),
        ("baricitinib", "probenecid"),
        ("meperidine", "linezolid"),
    ):
        assert find_curated_ddi(*pair) is not None, f"Missing Ola-2 curated DDI: {pair}"

    # End-to-end analyze: Fusidic acid + Simvastatin + Carbimazole (Neo-Tomizol)
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Ácido fusídico", "Simvastatina 40 mg", "Neo-Tomizol"],
            "profile": {"age_band": "40-64", "country_iso2": "ES"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    fus_sim = [
        ix for ix in data["interactions"]
        if {ix["drug_a_en"], ix["drug_b_en"]} == {"fusidic acid", "simvastatin"}
    ]
    assert len(fus_sim) == 1
    assert fus_sim[0]["severity"] == "major"
    assert len(fus_sim[0]["structured_alternatives"]) >= 1

    refs = {r["inn_en"]: r for r in data["posology_references"]}
    assert refs["carbimazole"]["coverage_tier"] == "curated_v1"

    # End-to-end analyze: Riociguat + Nitroglycerin + Ibandronate (monthly) + MabThera (Rituximab)
    resp2 = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Adempas", "Nitroglicerina", "Bonviva 150 mg", "MabThera"],
            "profile": {"age_band": "65-79", "renal_status": "severe_ckd", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp2.status_code == 200
    d2 = resp2.json()
    rio_ntg = [
        ix for ix in d2["interactions"]
        if {ix["drug_a_en"], ix["drug_b_en"]} == {"riociguat", "nitroglycerin"}
    ]
    assert len(rio_ntg) == 1 and rio_ntg[0]["severity"] == "major"

    refs2 = {r["inn_en"]: r for r in d2["posology_references"]}
    iba = refs2["ibandronate"]
    assert iba["coverage_tier"] == "curated_v1"
    assert iba["default_frequency_code"] == "monthly"
    assert "q24h_am" in iba["forbidden_frequencies"]
    assert iba["is_contraindicated_in_profile"] is True

    # Rituximab triggers live-vaccine contraindication block
    vax = d2.get("vaccine_guidance") or {}
    alert_ids = {a["alert_id"] for a in (vax.get("safety_alerts") or [])}
    assert "live_vaccine_contraindicated_immuno" in alert_ids


def test_v2100_tier1_upgrades_and_ddi_contraindication_caps():
    # Tizanidine + Ciprofloxacin (CYP1A2 fatal hypotension) & Finerenone + Clarithromycin & Tamoxifen + Paroxetine
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Tizanidina", "Ciprofloxacino", "Finerenona", "Claritromicina", "Tamoxifeno", "Paroxetina"],
            "profile": {"age_band": "40-64", "country_iso2": "CO"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    refs = {r["inn_en"]: r for r in resp.json()["posology_references"]}
    for inn in ("tizanidine", "finerenone", "tamoxifen"):
        assert refs[inn]["coverage_tier"] == "curated_v1"
        assert refs[inn]["is_contraindicated_in_profile"] is True, f"Expected DDI contraindication on {inn}"

    # Verify all 14 Tier-2 -> Tier-1 upgraded existing catalog INNs
    upgraded_14 = (
        "carvedilol",
        "tizanidine",
        "finerenone",
        "budesonide",
        "hydroxychloroquine",
        "nirmatrelvir/ritonavir",
        "clindamycin",
        "methylprednisolone",
        "silodosin",
        "finasteride",
        "haloperidol",
        "risperidone",
        "imatinib",
        "tamoxifen",
    )
    for inn in upgraded_14:
        assert inn in DRUG_BY_INN_EN
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 upgrade: {inn}"
