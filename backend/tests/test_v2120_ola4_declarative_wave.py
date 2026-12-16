"""End-to-end regression suite for Wave 4 (v2.12.0 · wave_04_v2120)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.data.cpic_fallback import CURATED_CPIC_BY_DRUG
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG
from app.data.ddi_curated import CURATED_DDI_MAP
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, find_local_combo, find_local_drug
from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
from app.main import app

client = TestClient(app)


def test_v2120_wave4_scale_and_backfill_targets():
    assert len(DRUG_BY_INN_EN) >= 655
    assert len(COMBO_CATALOG) >= 232
    assert len(CURATED_DDI_MAP) >= 710
    assert len(POSOLOGY_CURATED_TIER1) >= 360

    # 100% NTI, Syrups, TB J04, Top 10 HIV Tier-1 posology coverage
    must_have_tier1 = [
        "heparin", "amphotericin b",
        "cefadroxil", "oxcarbazepine", "levocetirizine", "loratadine", "desloratadine",
        "isoniazid", "pyrazinamide", "ethambutol", "rifabutin", "dapsone", "rifapentine",
        "dolutegravir", "bictegravir", "tenofovir disoproxil", "tenofovir alafenamide",
        "lamivudine", "emtricitabine", "abacavir", "efavirenz", "darunavir", "ritonavir",
        "insulin glargine", "insulin degludec", "calcifediol", "triamcinolone", "abrocitinib",
    ]
    missing = [inn for inn in must_have_tier1 if inn not in POSOLOGY_CURATED_TIER1]
    assert not missing, f"Missing Wave 4 Tier-1 posology: {missing}"


def test_v2120_specific_insulins_and_calcifediol_clean_splits():
    assert find_local_drug("Lantus")[0].inn_en == "insulin glargine"
    assert find_local_drug("Tresiba")[0].inn_en == "insulin degludec"
    assert find_local_drug("Humalog")[0].inn_en == "insulin lispro"
    assert find_local_drug("NovoRapid")[0].inn_en == "insulin aspart"
    assert find_local_drug("Insulina NPH")[0].inn_en == "insulin isophane"
    assert find_local_drug("Insulina regular")[0].inn_en == "insulin regular"
    assert find_local_drug("Insulina")[0].inn_en == "insulin"

    # Soliqua & Xultophy now expand to specific basal insulins
    soliqua = find_local_combo("Soliqua")
    assert soliqua is not None and set(soliqua.ingredients_en) == {"insulin glargine", "lixisenatide"}
    xultophy = find_local_combo("Xultophy")
    assert xultophy is not None and set(xultophy.ingredients_en) == {"insulin degludec", "liraglutide"}

    # Hidroferol resolves strictly to monthly high-alert calcifediol (not OTC vitamin d)
    hidro = find_local_drug("Hidroferol")[0]
    assert hidro is not None and hidro.inn_en == "calcifediol"
    assert hidro.product_category == "medication"
    calci_pos = POSOLOGY_CURATED_TIER1["calcifediol"]
    assert calci_pos.default_frequency_code == "monthly"
    assert "q24h_am" in calci_pos.forbidden_frequencies

    # Topical Nizoral maps to ketoconazole topical with ZERO systemic CYP3A4 DDI
    nizoral = find_local_drug("Nizoral")[0]
    assert nizoral is not None and nizoral.inn_en == "ketoconazole topical"
    assert not ENZYME_ROLES_BY_DRUG.get("ketoconazole topical")
    r_top = client.post("/api/v1/analyze", json={"medications": ["Nizoral", "Simvastatina"]})
    assert r_top.status_code == 200
    assert not any(
        d["severity"] == "major" for d in r_top.json()["interactions"]
    ), "Topical Nizoral must not trigger systemic ketoconazole + simvastatin major DDI"


def test_v2120_tobramycin_cpic_hub11_and_new_fdcs():
    assert any(p.gene == "MT-RNR1" for p in CURATED_CPIC_BY_DRUG.get("tobramycin", []))

    for brand, expected in [
        ("Trifamox IBL", {"amoxicillin", "sulbactam"}),
        ("Tobradex", {"tobramycin", "dexamethasone"}),
        ("Epiduo", {"adapalene", "benzoyl peroxide"}),
        ("Cetraxal Plus", {"ciprofloxacin", "fluocinolone acetonide"}),
        ("Harvoni", {"ledipasvir", "sofosbuvir"}),
        ("3HP", {"isoniazid", "rifapentine"}),
        ("Ryzodeg 70/30", {"insulin degludec", "insulin aspart"}),
        ("Simbrinza", {"brinzolamide", "brimonidine"}),
    ]:
        combo = find_local_combo(brand)
        assert combo is not None, f"Combo '{brand}' not found"
        assert set(combo.ingredients_en) == expected, f"Combo '{brand}' ingredients mismatch: {combo.ingredients_en}"


def test_v2120_wave4_high_impact_ddis_live_analyze():
    cases = [
        (["Kava", "Alprazolam"], "major"),
        (["Regaliz", "Digoxina"], "major"),
        (["Triamcinolona", "Ritonavir"], "major"),
        (["5-HTP", "Sertralina"], "major"),
        (["Sello de oro", "Tamoxifeno"], "major"),
        (["Carteolol", "Salbutamol"], "major"),
        (["Hidroferol", "Vitamina D"], "major"),
        (["Harvoni", "Amiodarona"], "major"),
        (["Bergamota", "Simvastatina"], "major"),
    ]
    for drug_list, expected_sev in cases:
        resp = client.post("/api/v1/analyze", json={"medications": drug_list})
        assert resp.status_code == 200, f"Analyze failed for {drug_list}: {resp.text}"
        ddis = resp.json()["interactions"]
        assert any(d["severity"] == expected_sev for d in ddis), (
            f"Expected {expected_sev} DDI for {drug_list}, got {[(d['drug_a'], d['drug_b'], d['severity']) for d in ddis]}"
        )
