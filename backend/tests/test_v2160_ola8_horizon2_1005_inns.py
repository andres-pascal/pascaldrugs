"""End-to-end regression suite for Wave 8 (v2.16.0 · wave_08_v2160 · Horizonte 2 Cubo Completo 1,005 INNs)."""

from __future__ import annotations

import pytest

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.engine.analyzer import run_analysis
from app.schemas import AnalyzeRequest


def test_v2160_wave8_horizon2_scale_cpic_and_tier1_targets():
    # Horizonte 2 ("Cubo Completo") milestones crossed cleanly!
    assert len(DRUG_BY_INN_EN) >= 1005
    assert len(COMBO_CATALOG) >= 300
    assert len(CURATED_DDI_MAP) >= 1360
    assert len(POSOLOGY_CURATED_TIER1) >= 850

    # 6 New CPIC Level A drugs via Hub #11 (68 -> 74)
    assert len(CURATED_CPIC_BY_DRUG) >= 74
    assert any(p.gene == "MT-RNR1" for p in CURATED_CPIC_BY_DRUG.get("streptomycin", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("trimipramine", []))
    assert any(p.gene == "CYP2C19" for p in CURATED_CPIC_BY_DRUG.get("trimipramine", []))
    assert any(p.gene == "HLA-B*15:02" for p in CURATED_CPIC_BY_DRUG.get("fosphenytoin", []))
    assert any(p.gene == "CYP2C9" for p in CURATED_CPIC_BY_DRUG.get("fosphenytoin", []))
    assert any(p.gene == "CYP2C9" for p in CURATED_CPIC_BY_DRUG.get("phenprocoumon", []))
    assert any(p.gene == "VKORC1" for p in CURATED_CPIC_BY_DRUG.get("phenprocoumon", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("eliglustat", []))
    assert any(p.gene == "CYP2D6" for p in CURATED_CPIC_BY_DRUG.get("tropisetron", []))

    # Representative Wave 8 new + 65 backfilled Tier-1 posology rules
    for inn in (
        "talazoparib", "neratinib", "encorafenib", "binimetinib", "vemurafenib",
        "cobimetinib", "gilteritinib", "midostaurin", "asciminib", "selpercatinib",
        "sotorasib", "brigatinib", "pirtobrutinib", "fedratinib", "voclosporin",
        "bedaquiline", "delamanid", "clofazimine", "cycloserine", "maribavir",
        "flucytosine", "streptomycin", "trimipramine", "phenelzine", "pitolisant",
        "fosphenytoin", "fenfluramine", "fampridine", "ubrogepant", "lasmiditan",
        "phenprocoumon", "roxadustat", "danazol", "berotralstat", "disopyramide",
        "quinidine", "eliglustat", "obeticholic acid", "resmetirom", "quinine",
        "trientine",
        # High-priority legacy backfills in Wave 8
        "lisinopril", "perindopril", "irbesartan", "nifedipine", "lercanidipine",
        "pitavastatin", "gemfibrozil", "riociguat", "liraglutide", "repaglinide",
        "sucralfate", "rifaximin", "brivudine", "rilpivirine", "sofosbuvir",
        "glecaprevir", "brexpiprazole", "clobazam", "naltrexone", "thiocolchicoside",
        "terbinafine", "pseudoephedrine", "mirabegron",
    ):
        assert inn in POSOLOGY_CURATED_TIER1, f"Missing Tier-1 posology for {inn}"


def test_v2160_clean_splits_lasa_and_19_new_fdcs():
    # Clean splits: Vascepa -> icosapent ethyl (not omega 3); Pasiflora/Melisa separated from valerian
    assert find_local_drug("Vascepa")[0].inn_en == "icosapent ethyl"
    assert find_local_drug("Omega 3")[0].inn_en == "omega 3"
    assert find_local_drug("Pasiflora")[0].inn_en == "passionflower"
    assert find_local_drug("Melisa")[0].inn_en == "lemon balm"
    assert find_local_drug("Valeriana")[0].inn_en == "valerian"

    # LASA protection: Ancobon (flucytosine) vs Ancoron (amiodarone)
    assert find_local_drug("Ancobon")[0].inn_en == "flucytosine"
    assert find_local_drug("Ancoron")[0].inn_en == "amiodarone"

    for brand, expected in [
        ("Meteospasmyl", {"alverine", "simethicone"}),
        ("Tarka", {"trandolapril", "verapamil"}),
        ("Accuretic", {"quinapril", "hydrochlorothiazide"}),
        ("Nuedexta", {"dextromethorphan", "quinidine"}),
        ("Entadfi", {"finasteride", "tadalafil"}),
        ("Prandimet", {"repaglinide", "metformin"}),
        ("Tekturna HCT", {"aliskiren", "hydrochlorothiazide"}),
        ("Aerinaze", {"desloratadine", "pseudoephedrine"}),
        ("Beta-Micoter", {"clotrimazole", "betamethasone"}),
        ("Logimax", {"felodipine", "metoprolol"}),
        ("Lotensin HCT", {"benazepril", "hydrochlorothiazide"}),
        ("Byvalson", {"nebivolol", "valsartan"}),
        ("Krytantek", {"dorzolamide", "brimonidine", "timolol"}),
        ("Fotil", {"pilocarpine", "timolol"}),
        ("Cipro HC", {"ciprofloxacin", "hydrocortisone"}),
        ("Daktacort", {"miconazole", "hydrocortisone"}),
        ("Fucidin H", {"fusidic acid", "hydrocortisone"}),
        ("Diclofenaco + Orfenadrina", {"diclofenac", "orphenadrine"}),
        ("Coltrax-D", {"diclofenac", "thiocolchicoside"}),
    ]:
        combo = find_local_combo(brand)
        assert combo is not None, f"Combo '{brand}' not found"
        assert set(combo.ingredients_en) == expected, f"Combo '{brand}' mismatch: {combo.ingredients_en}"


@pytest.mark.asyncio
async def test_v2160_wave8_high_impact_ddis_herbs_and_pgx_live_analyze():
    cases = [
        (["Neratinib", "Omeprazol"], "major"),
        (["Sotorasib", "Pantoprazol"], "major"),
        (["Voclosporina", "Claritromicina"], "major"),
        (["Bedaquilina", "Moxifloxacino"], "major"),
        (["Maribavir", "Valganciclovir"], "major"),
        (["Maribavir", "Tacrolimus"], "major"),
        (["Brivudina", "Flucitosina"], "major"),
        (["Pivmecilinam", "Ácido valproico"], "major"),
        (["Fenelzina", "Sertralina"], "major"),
        (["Fenelzina", "Pseudoefedrina"], "major"),
        (["Ubrogepant", "Claritromicina"], "major"),
        (["Fampridina", "Trimetoprima"], "major"),
        (["Quinidina", "Digoxina"], "major"),
        (["Danazol", "Simvastatina"], "major"),
        (["Eliglustat", "Fluoxetina"], "major"),
        (["Resmetirom", "Clopidogrel"], "major"),
        (["Roxadustat", "Rosuvastatina"], "major"),
        (["Quinina", "Amiodarona"], "major"),
        (["Fenprocumona", "Ibuprofeno"], "major"),
        # High-DDI regional supplements / phytotherapeutics
        (["Esquisandra", "Tacrolimus"], "major"),
        (["Danshen", "Warfarina"], "major"),
        (["Dong Quai", "Warfarina"], "major"),
        (["Boldo", "Warfarina"], "major"),
        (["Chlorella", "Warfarina"], "major"),
        (["Guaraná", "Litio"], "major"),
        (["Yohimbina", "Clonidina"], "major"),
        (["Garcinia cambogia", "Sertralina"], "major"),
        (["L-Carnitina", "Levotiroxina"], "major"),
    ]
    for drug_list, expected_sev in cases:
        res = await run_analysis(AnalyzeRequest(medications=drug_list, use_live_apis=False))
        assert any(d.severity == expected_sev for d in res.interactions), (
            f"Expected {expected_sev} DDI for {drug_list}, got {[(d.drug_a_en, d.drug_b_en, d.severity) for d in res.interactions]}"
        )

    # All 6 new CPIC Level A drugs must serialize valid PgxFinding
    for drug in ("Estreptomicina", "Trimipramina", "Fosfenitoína", "Fenprocumona", "Eliglustat", "Tropisetrón"):
        res = await run_analysis(AnalyzeRequest(medications=[drug], use_live_apis=False))
        assert res.drugs and res.drugs[0].pgx_findings, f"Expected PGx findings for {drug}"
