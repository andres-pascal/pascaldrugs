"""End-to-end regression suite for Wave 7 (v2.15.0 · wave_07_v2150)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app

client = TestClient(app)


def test_v2150_wave7_scale_cpic_and_tier1_targets():
    assert len(DRUG_BY_INN_EN) >= 910
    assert len(COMBO_CATALOG) >= 281
    assert len(CURATED_DDI_MAP) >= 1165
    assert len(POSOLOGY_CURATED_TIER1) >= 715

    # 4 New CPIC Level A fatal-toxicity PGx drugs via Hub #11 (64 -> 68)
    assert len(CURATED_CPIC_BY_DRUG) >= 68
    assert any(p.gene == "TPMT" for p in CURATED_CPIC_BY_DRUG.get("thioguanine", []))
    assert any(p.gene == "NUDT15" for p in CURATED_CPIC_BY_DRUG.get("thioguanine", []))
    assert any(p.gene == "G6PD" for p in CURATED_CPIC_BY_DRUG.get("tafenoquine", []))
    assert any(p.gene == "G6PD" for p in CURATED_CPIC_BY_DRUG.get("methylthioninium chloride", []))
    assert any(p.gene == "G6PD" for p in CURATED_CPIC_BY_DRUG.get("rasburicase", []))

    # Representative Wave 7 new + 30 backfilled Tier-1 posology specs
    for inn in (
        "erlotinib", "gefitinib", "afatinib", "pazopanib", "cabozantinib",
        "lenvatinib", "sorafenib", "crizotinib", "lorlatinib", "dabrafenib",
        "trametinib", "zanubrutinib", "bosutinib", "ponatinib", "lapatinib",
        "tucatinib", "lomustine", "thioguanine", "darolutamide", "pirfenidone",
        "nintedanib", "golimumab", "certolizumab pegol", "ustekinumab", "abatacept",
        "anakinra", "ofatumumab", "ozanimod", "cladribine", "thalidomide",
        "chloroquine", "artemether", "lumefantrine", "atovaquone", "mefloquine",
        "tafenoquine", "pyrimethamine", "nifurtimox", "miltefosine",
        "meglumine antimoniate", "calcium acetate", "lanthanum carbonate",
        "deferiprone", "deferoxamine", "idarucizumab", "protamine",
        "methylthioninium chloride", "rasburicase", "andexanet alfa",
        # Legacy Tier-1 backfills in Wave 7
        "abiraterone", "apalutamide", "enzalutamide", "capecitabine", "everolimus",
        "ibrutinib", "nilotinib", "osimertinib", "ribociclib", "sirolimus",
        "leflunomide", "fingolimod", "siponimod", "infliximab", "rituximab",
        "deferasirox", "primaquine", "atazanavir", "itraconazole",
    ):
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 posology for {inn}"


def test_v2150_vitamin_b12_split_and_11_new_fdcs():
    # Clean split: vitamin b12 (cyanocobalamin) vs hydroxocobalamin (Cyanokit / IM depot)
    assert find_local_drug("Cianocobalamina")[0].inn_en == "vitamin b12"
    assert find_local_drug("Hidroxocobalamina")[0].inn_en == "hydroxocobalamin"
    assert find_local_drug("Cyanokit")[0].inn_en == "hydroxocobalamin"

    # LASA protection: Procrin (leuprorelin) vs Procrit (epoetin alfa)
    assert find_local_drug("Procrin")[0].inn_en == "leuprorelin"
    assert find_local_drug("Procrit")[0].inn_en == "epoetin alfa"

    for brand, expected in [
        ("Coartem", {"artemether", "lumefantrine"}),
        ("Malarone", {"atovaquone", "proguanil"}),
        ("Fansidar", {"pyrimethamine", "sulfadoxine"}),
        ("ASMQ", {"artesunate", "mefloquine"}),
        ("Lonsurf", {"trifluridine", "tipiracil"}),
        ("DuoDote", {"atropine", "pralidoxime"}),
        ("Suboxone", {"buprenorphine", "naloxone"}),
        ("Auvelity", {"dextromethorphan", "bupropion"}),
        ("Trizivir", {"abacavir", "lamivudine", "zidovudine"}),
        ("Metaglip", {"glipizide", "metformin"}),
        ("Osvaren", {"calcium acetate", "magnesium"}),
    ]:
        combo = find_local_combo(brand)
        assert combo is not None, f"Combo '{brand}' not found"
        assert set(combo.ingredients_en) == expected, f"Combo '{brand}' mismatch: {combo.ingredients_en}"


def test_v2150_wave7_high_impact_ddis_and_pgx_live_analyze():
    cases = [
        (["Erlotinib", "Omeprazol"], "major"),
        (["Lorlatinib", "Rifampicina"], "major"),
        (["Darolutamida", "Rosuvastatina"], "major"),
        (["Pirfenidona", "Fluvoxamina"], "major"),
        (["Ozanimod", "Linezolid"], "major"),
        (["Anakinra", "Etanercept"], "major"),
        (["Coartem", "Rifampicina"], "major"),
        (["Mefloquina", "Ácido valproico"], "major"),
        (["Tafenoquina", "Dofetilida"], "major"),
        (["Pirimetamina", "Metotrexato"], "major"),
        (["Azul de metileno", "Sertralina"], "major"),
        (["Deferiprona", "Clozapina"], "major"),
        (["Deferoxamina", "Vitamina C"], "major"),
        (["Andexanet alfa", "Heparina"], "major"),
        (["Acetato de calcio", "Levotiroxina"], "major"),
        (["Carbonato de lantano", "Ciprofloxacino"], "major"),
        (["Suboxone", "Alprazolam"], "major"),
        (["Auvelity", "Tranilcipromina"], "major"),
        (["Tucatinib", "Simvastatina"], "major"),
        (["Glucantime", "Amiodarona"], "major"),
    ]
    for drug_list, expected_sev in cases:
        resp = client.post("/api/v1/analyze", json={"medications": drug_list})
        assert resp.status_code == 200, f"Analyze failed for {drug_list}: {resp.text}"
        ddis = resp.json()["interactions"]
        assert any(d["severity"] == expected_sev for d in ddis), (
            f"Expected {expected_sev} DDI for {drug_list}, got {[(d['drug_a'], d['drug_b'], d['severity']) for d in ddis]}"
        )

    # All 4 new CPIC Level A drugs must serialize valid PgxFinding
    for drug in ("Tioguanina", "Tafenoquina", "Azul de metileno", "Rasburicasa"):
        resp = client.post("/api/v1/analyze", json={"medications": [drug]})
        assert resp.status_code == 200, f"PGx analyze failed for {drug}: {resp.text}"
        drugs = resp.json().get("drugs", [])
        assert drugs and drugs[0].get("pgx_findings"), f"Expected PGx findings for {drug}"
