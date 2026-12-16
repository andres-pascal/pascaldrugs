"""End-to-end regression suite for Wave 5 (v2.13.0 · wave_05_v2130)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app

client = TestClient(app)


def test_v2130_wave5_scale_cpic_and_tier1_targets():
    assert len(DRUG_BY_INN_EN) >= 740
    assert len(COMBO_CATALOG) >= 253
    assert len(CURATED_DDI_MAP) >= 845
    assert len(POSOLOGY_CURATED_TIER1) >= 480

    # New CPIC/PGx Level A pairs via Hub #11
    assert any(p.gene == "CYP2C9" for p in CURATED_CPIC_BY_DRUG.get("fluvastatin", []))
    assert any(p.gene == "SLCO1B1" for p in CURATED_CPIC_BY_DRUG.get("fluvastatin", []))
    assert any(p.gene == "CYP2C19" for p in CURATED_CPIC_BY_DRUG.get("mavacamten", []))

    # Representative Wave 5 new + backfilled Tier-1 posology specs
    for inn in (
        "dofetilide", "vericiguat", "mavacamten", "tolvaptan", "felodipine",
        "fluvastatin", "bemiparin", "nadroparin", "selexipag", "aliskiren",
        "fezolinetant", "vardenafil", "dapoxetine", "omalizumab", "benzonatate",
        "noscapine", "phentermine", "sibutramine", "naloxegol", "potassium citrate",
        "linaclotide", "eluxadoline", "olmesartan", "ramipril", "montelukast", "oxybutynin",
    ):
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 posology for {inn}"


def test_v2130_contraceptive_deaggregation_and_21_new_fdcs():
    # Clean splits from oral contraceptive / progestin only pill / potassium chloride
    assert find_local_drug("Cerazette")[0].inn_en == "desogestrel"
    assert find_local_drug("Slinda")[0].inn_en == "drospirenone"
    assert find_local_drug("Implanon")[0].inn_en == "etonogestrel"
    assert find_local_drug("Citrato de potasio")[0].inn_en == "potassium citrate"
    assert find_local_drug("Minipíldora")[0].inn_en == "progestin only pill"
    assert find_local_drug("Anticonceptivo oral")[0].inn_en == "oral contraceptive"

    for brand, expected in [
        ("Berodual", {"fenoterol", "ipratropium"}),
        ("Duaklir", {"aclidinium", "formoterol"}),
        ("Trikafta", {"elexacaftor", "tezacaftor", "ivacaftor"}),
        ("Yasmin", {"ethinyl estradiol", "drospirenone"}),
        ("Diane-35", {"ethinyl estradiol", "cyproterone"}),
        ("NuvaRing", {"ethinyl estradiol", "etonogestrel"}),
        ("Belara", {"ethinyl estradiol", "chlormadinone"}),
        ("Microgynon", {"ethinyl estradiol", "levonorgestrel"}),
        ("Zoely", {"estradiol", "nomegestrol"}),
        ("Angeliq", {"estradiol", "drospirenone"}),
        ("Femoston", {"estradiol", "dydrogesterone"}),
        ("Ryeqo", {"relugolix", "estradiol", "norethisterone"}),
        ("Qsymia", {"phentermine", "topiramate"}),
        ("Aggrenox", {"aspirin", "dipyridamole"}),
        ("Dyazide", {"triamterene", "hydrochlorothiazide"}),
        ("CitraFleet", {"sodium picosulfate", "magnesium"}),
    ]:
        combo = find_local_combo(brand)
        assert combo is not None, f"Combo '{brand}' not found"
        assert set(combo.ingredients_en) == expected, f"Combo '{brand}' ingredients mismatch: {combo.ingredients_en}"


def test_v2130_wave5_high_impact_ddis_live_analyze():
    cases = [
        (["Dofetilida", "Verapamilo"], "major"),
        (["Mavacamten", "Omeprazol"], "major"),
        (["Selexipag", "Gemfibrozilo"], "major"),
        (["Aliskireno", "Enalapril"], "major"),
        (["Fezolinetant", "Ciprofloxacino"], "major"),
        (["Yasmin", "Maviret"], "major"),
        (["Yasmin", "Lamotrigina"], "major"),
        (["Implanon", "Carbamazepina"], "major"),
        (["Vardenafilo", "Nitroglicerina"], "major"),
        (["Noscapina", "Warfarina"], "major"),
        (["Trikafta", "Rifampicina"], "major"),
        (["Fentermina", "Linezolid"], "major"),
        (["Sibutramina", "Sertralina"], "major"),
        (["Naloxegol", "Claritromicina"], "major"),
        (["Citrato potásico", "Espironolactona"], "major"),
        (["Berodual", "Propranolol"], "major"),
    ]
    for drug_list, expected_sev in cases:
        resp = client.post("/api/v1/analyze", json={"medications": drug_list})
        assert resp.status_code == 200, f"Analyze failed for {drug_list}: {resp.text}"
        ddis = resp.json()["interactions"]
        assert any(d["severity"] == expected_sev for d in ddis), (
            f"Expected {expected_sev} DDI for {drug_list}, got {[(d['drug_a'], d['drug_b'], d['severity']) for d in ddis]}"
        )
