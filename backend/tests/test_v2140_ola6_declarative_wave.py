"""End-to-end regression suite for Wave 6 (v2.14.0 · wave_06_v2140)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app

client = TestClient(app)


def test_v2140_wave6_scale_cpic_and_tier1_targets():
    assert len(DRUG_BY_INN_EN) >= 825
    assert len(COMBO_CATALOG) >= 270
    assert len(CURATED_DDI_MAP) >= 1000
    assert len(POSOLOGY_CURATED_TIER1) >= 600

    # 7 New CPIC / FDA PGx Level A drugs via Hub #11 (57 -> 64)
    assert len(CURATED_CPIC_BY_DRUG) >= 64
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("imipramine", []))
    assert any(p.gene == "CYP2C19" for p in CURATED_CPIC_BY_DRUG.get("imipramine", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("doxepin", []))
    assert any(p.gene == "CYP2C19" for p in CURATED_CPIC_BY_DRUG.get("doxepin", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("desipramine", []))
    assert any(p.gene == "CYP2C9" for p in CURATED_CPIC_BY_DRUG.get("lornoxicam", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("pimozide", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("tetrabenazine", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("deutetrabenazine", []))

    # Representative Wave 6 new + 30 backfilled Tier-1 posology specs
    for inn in (
        "atogepant", "zolmitriptan", "nefopam", "lidocaine", "benzocaine",
        "eslicarbazepine", "perampanel", "cenobamate", "zonisamide", "primidone",
        "selegiline", "safinamide", "opicapone", "apomorphine", "riluzole",
        "tetrabenazine", "deutetrabenazine", "valbenazine", "amisulpride", "pimozide",
        "pimavanserin", "triazolam", "daridorexant", "suvorexant", "lemborexant",
        "ramelteon", "moclobemide", "tranylcypromine", "viloxazine", "nalmefene",
        "lornoxicam", "dexibuprofen", "carisoprodol", "dantrolene", "romosozumab",
        "chondroitin", "strontium ranelate",
        # Legacy Tier-1 backfills in Wave 6
        "paroxetine", "trazodone", "zopiclone", "bromazepam", "desvenlafaxine",
        "vortioxetine", "lisdexamfetamine", "modafinil", "celecoxib", "meloxicam",
        "cyclobenzaprine", "baclofen", "febuxostat",
    ):
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 posology for {inn}"


def test_v2140_glucosamine_split_and_18_new_fdcs():
    # Clean split: glucosamine solo vs chondroitin solo vs Condroflex/Artrilase FDC
    assert find_local_drug("Glucosamina")[0].inn_en == "glucosamine"
    assert find_local_drug("Condroitín sulfato")[0].inn_en == "chondroitin"

    for brand, expected in [
        ("Torsilax", {"diclofenac", "carisoprodol", "acetaminophen", "caffeine"}),
        ("Beserol", {"carisoprodol", "acetaminophen", "caffeine"}),
        ("Soma Compound", {"carisoprodol", "aspirin"}),
        ("Naxodol", {"naproxen", "carisoprodol"}),
        ("Dolocam Plus", {"meloxicam", "carisoprodol"}),
        ("Parafon Forte Compuesto", {"chlorzoxazone", "acetaminophen"}),
        ("Mio-Dioxaflex", {"diclofenac", "cyclobenzaprine"}),
        ("Flexidol", {"ibuprofen", "cyclobenzaprine"}),
        ("Naxen Flex", {"naproxen", "methocarbamol"}),
        ("Seglentis", {"celecoxib", "tramadol"}),
        ("Duexis", {"ibuprofen", "famotidine"}),
        ("Consensi", {"amlodipine", "celecoxib"}),
        ("Symbravo", {"meloxicam", "rizatriptan"}),
        ("Condroflex", {"glucosamine", "chondroitin"}),
        ("Artrilase", {"glucosamine", "chondroitin"}),
        ("Limbitrol", {"amitriptyline", "chlordiazepoxide"}),
        ("Tepazepan", {"sulpiride", "diazepam"}),
        ("Xyloproct", {"lidocaine", "hydrocortisone"}),
        ("Duavee", {"estradiol", "bazedoxifene"}),
    ]:
        combo = find_local_combo(brand)
        assert combo is not None, f"Combo '{brand}' not found"
        assert set(combo.ingredients_en) == expected, f"Combo '{brand}' mismatch: {combo.ingredients_en}"


def test_v2140_wave6_high_impact_ddis_live_analyze():
    cases = [
        (["Tranilcipromina", "Sertralina"], "major"),
        (["Pimozida", "Claritromicina"], "major"),
        (["Apomorfina", "Ondansetrón"], "major"),
        (["Triazolam", "Ritonavir"], "major"),
        (["Viloxazina", "Tizanidina"], "major"),
        (["Ramelteón", "Fluvoxamina"], "major"),
        (["Nalmefeno", "Oxicodona"], "major"),
        (["Dantroleno", "Verapamilo"], "major"),
        (["Moclobemida", "Tramadol"], "major"),
        (["Selegilina", "Meperidina"], "major"),
        (["Zolmitriptán", "Ergotamina"], "major"),
        (["Eslicarbazepina", "Oxcarbazepina"], "major"),
        (["Cenobamato", "Clobazam"], "major"),
        (["Primidona", "Apixabán"], "major"),
        (["Benzocaína", "Dapsona"], "major"),
        (["Lornoxicam", "Warfarina"], "major"),
        (["Torsilax", "Oxicodona"], "major"),
        (["Condroflex", "Warfarina"], "moderate"),
        (["Ranelato de estroncio", "Carbonato de calcio"], "major"),
        (["Toxina botulínica", "Gentamicina"], "major"),
    ]
    for drug_list, expected_sev in cases:
        resp = client.post("/api/v1/analyze", json={"medications": drug_list})
        assert resp.status_code == 200, f"Analyze failed for {drug_list}: {resp.text}"
        ddis = resp.json()["interactions"]
        assert any(d["severity"] == expected_sev for d in ddis), (
            f"Expected {expected_sev} DDI for {drug_list}, got {[(d['drug_a'], d['drug_b'], d['severity']) for d in ddis]}"
        )


def test_v2140_all_wave5_and_wave6_cpic_drugs_analyze_cleanly():
    # Regression lock: every declarative Wave 5/6 CPIC drug must serialize valid PgxFinding (high_impact / fatal_toxicity)
    for drug in (
        "Fluvastatina",
        "Mavacamten",
        "Imipramina",
        "Doxepina",
        "Desipramina",
        "Lornoxicam",
        "Pimozida",
        "Tetrabenazina",
        "Deutetrabenazina",
    ):
        resp = client.post("/api/v1/analyze", json={"medications": [drug]})
        assert resp.status_code == 200, f"PGx analyze failed for {drug}: {resp.text}"
        drugs = resp.json().get("drugs", [])
        assert drugs and drugs[0].get("pgx_findings"), f"Expected PGx findings for {drug}"

