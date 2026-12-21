"""Regression tests for v2.26.0 — Waves 9A–9E: 100% Non-Procedural Pharmacological Parity with Pascal Clínico v10.7.0."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.data.ddi_curated import CURATED_DDIS, find_curated_ddi
from app.data.drugs_es import COMBO_CATALOG, DRUG_BY_INN_EN, DRUG_CATALOG, find_local_combo, find_local_drug
from app.data.pack_v270_vaccines import VACCINE_CATALOG
from app.main import app


client = TestClient(app)


def test_v2260_catalog_scale_and_rabies_vaccine():
    assert len(DRUG_CATALOG) >= 1161
    assert len(COMBO_CATALOG) >= 303
    assert len(CURATED_DDIS) >= 1818
    assert len(VACCINE_CATALOG) >= 16
    vax_ids = {v.vaccine_id for v in VACCINE_CATALOG}
    assert {"meningococcal_acwy_b", "pneumococcal_conjugate", "rabies_inactivated"} <= vax_ids


@pytest.mark.parametrize(
    "query,expected_inn",
    [
        # Wave 9A snake_case & route/synonym bridge
        ("ferric_carboxymaltose", "ferric carboxymaltose"),
        ("insulin_regular", "insulin regular"),
        ("tacrolimus_topical", "tacrolimus topical"),
        ("benzathine_benzylpenicillin", "benzathine benzylpenicillin"),
        ("polyethylene_glycol_3350", "macrogol"),
        ("unfractionated_heparin", "heparin"),
        ("amphotericin_b_liposomal", "amphotericin b"),
        ("phytomenadione", "vitamin k"),
        ("acetylsalicylic_acid", "aspirin"),
        ("hydrocortisone_topical", "hydrocortisone"),
        ("fluticasone_nasal", "fluticasone"),
        ("prednisolone_ophthalmic", "prednisolone"),
        ("budesonide_swallowed", "budesonide"),
        ("moxifloxacin_ophthalmic", "moxifloxacin ophthalmic"),
        # Wave 9B Tier 1 Ambulatory / Specialty / Rare
        ("icatibant", "icatibant"),
        ("burosumab", "burosumab"),
        ("emicizumab", "emicizumab"),
        ("oral_phosphate_salts", "oral phosphate salts"),
        ("zinc_acetate", "zinc acetate"),
        ("amifampridine", "amifampridine"),
        ("bulevirtide", "bulevirtide"),
        ("givosiran", "givosiran"),
        ("iptacopan", "iptacopan"),
        ("omaveloxolone", "omaveloxolone"),
        ("sodium_oxybate", "sodium oxybate"),
        ("tafamidis", "tafamidis"),
        ("tecovirimat", "tecovirimat"),
        ("urea", "urea"),
        # Wave 9C Tier 3 Hospital / ICU / IV Antibiotics / Antidotes
        ("norepinephrine", "norepinephrine"),
        ("cefazolin", "cefazolin"),
        ("alteplase", "alteplase"),
        ("penicillin_g", "benzylpenicillin"),
        ("benzylpenicillin_crystalline_iv", "benzylpenicillin"),
        ("ceftazidime", "ceftazidime"),
        ("ceftazidime_avibactam", "ceftazidime/avibactam"),
        ("daptomycin", "daptomycin"),
        ("isoprenaline", "isoproterenol"),
        ("adenosine", "adenosine"),
        ("dimercaprol", "dimercaprol"),
        ("succimer", "succimer"),
        ("glucarpidase", "glucarpidase"),
        ("pegloticase", "pegloticase"),
        ("physostigmine", "physostigmine"),
        ("uridine_triacetate", "uridine triacetate"),
        # Wave 9D Tier 2 Oncology IV / ICI / ADC / Hematology
        ("carboplatin", "carboplatin"),
        ("cisplatin", "cisplatin"),
        ("paclitaxel", "paclitaxel"),
        ("pembrolizumab", "pembrolizumab"),
        ("doxorubicin_liposomal", "doxorubicin"),
        ("nivolumab", "nivolumab"),
        ("vincristine", "vincristine"),
        ("bortezomib", "bortezomib"),
        ("brentuximab_vedotin", "brentuximab vedotin"),
        ("belzutifan", "belzutifan"),
        ("pemetrexed", "pemetrexed"),
        ("selumetinib", "selumetinib"),
        ("trastuzumab", "trastuzumab"),
        ("pertuzumab", "pertuzumab"),
        ("ipilimumab", "ipilimumab"),
        # Wave 9E Critical Biologics / Coagulation / Sera / IV Pharmacological Electrolytes
        ("immune_globulin_iv", "human normal immunoglobulin"),
        ("ivig", "human normal immunoglobulin"),
        ("magnesium_sulfate", "magnesium sulfate"),
        ("calcium_gluconate_iv", "calcium gluconate"),
        ("sodium_bicarbonate", "sodium bicarbonate"),
        ("mannitol", "mannitol"),
        ("potassium_phosphate", "potassium phosphate"),
        ("prothrombin_complex_concentrate_4f", "prothrombin complex concentrate"),
        ("eptacog_alfa_activated", "eptacog alfa"),
        ("octocog_alfa_or_nonacog_alfa", "octocog alfa"),
        ("rho_d_immune_globulin", "anti-d immunoglobulin"),
        ("rabies_immune_globulin_human", "rabies immunoglobulin"),
        ("botulinum_immune_globulin_human", "botulinum immunoglobulin"),
        ("snake_venom_antiserum", "snake venom antiserum"),
        ("arthropod antivenom", "arthropod antivenom"),
    ],
)
def test_v2260_clinico_drug_resolution(query: str, expected_inn: str):
    entry, _ = find_local_drug(query)
    assert entry is not None, f"Expected local drug resolution for {query!r}"
    assert entry.inn_en == expected_inn


@pytest.mark.parametrize(
    "combo_query,expected_ingredients",
    [
        ("ampicillin_sulbactam", {"ampicillin", "sulbactam"}),
        ("budesonide_formoterol", {"budesonide", "formoterol"}),
        ("ciprofloxacin_dexamethasone_otic", {"ciprofloxacin", "dexamethasone"}),
        ("insulin_nph_lispro", {"insulin isophane", "insulin lispro"}),
        ("dolutegravir_tenofovir_emtricitabine", {"dolutegravir", "tenofovir disoproxil", "emtricitabine"}),
        ("tenofovir_disoproxil_emtricitabine", {"emtricitabine", "tenofovir disoproxil"}),
        ("lidocaine_prilocaine", {"lidocaine", "prilocaine"}),
    ],
)
def test_v2260_clinico_combo_resolution(combo_query: str, expected_ingredients: set[str]):
    combo = find_local_combo(combo_query)
    assert combo is not None, f"Expected FDC combo resolution for {combo_query!r}"
    assert set(combo.ingredients_en) == expected_ingredients


@pytest.mark.parametrize(
    "drug_a,drug_b,expected_severity",
    [
        # Wave 9B
        ("burosumab", "oral phosphate salts", "major"),
        ("sodium oxybate", "alprazolam", "major"),
        ("omaveloxolone", "clarithromycin", "major"),
        ("tecovirimat", "repaglinide", "major"),
        ("givosiran", "theophylline", "major"),
        ("urea", "tolvaptan", "major"),
        # Wave 9C
        ("daptomycin", "atorvastatin", "major"),
        ("adenosine", "dipyridamole", "major"),
        ("dimercaprol", "ferrous sulfate", "major"),
        ("foscarnet", "pentamidine", "major"),
        ("glucarpidase", "calcium folinate", "major"),
        ("pegloticase", "allopurinol", "major"),
        ("physostigmine", "amitriptyline", "major"),
        ("remdesivir", "hydroxychloroquine", "major"),
        ("prilocaine", "nitroglycerin", "major"),
        # Wave 9D
        ("doxorubicin", "trastuzumab", "major"),
        ("vincristine", "itraconazole", "major"),
        ("bleomycin", "brentuximab vedotin", "major"),
        ("pemetrexed", "ibuprofen", "major"),
        ("belzutifan", "ethinyl estradiol", "major"),
        ("bexarotene", "gemfibrozil", "major"),
        ("bendamustine", "allopurinol", "major"),
        ("bortezomib", "green tea extract", "major"),
        ("selumetinib", "warfarin", "major"),
        # Wave 9E
        ("calcium gluconate", "ceftriaxone", "major"),
        ("calcium gluconate", "digoxin", "major"),
        ("magnesium sulfate", "nifedipine", "major"),
        ("botulinum immunoglobulin", "gentamicin", "major"),
        ("snake venom antiserum", "metoprolol", "major"),
        ("human normal immunoglobulin", "furosemide", "major"),
    ],
)
def test_v2260_high_impact_clinical_ddis(drug_a: str, drug_b: str, expected_severity: str):
    rule = find_curated_ddi(drug_a, drug_b)
    assert rule is not None, f"Missing curated DDI for {drug_a} + {drug_b}"
    assert rule.severity == expected_severity


def test_v2260_procedural_non_pharmacological_items_excluded():
    """Procedural interventions, ventilation devices, bulk crystalloids & blood-bank products stay out of DRUG_CATALOG."""
    for procedural_key in (
        "therapeutic_plasma_exchange",
        "cpap_positive_airway_pressure",
        "bipap_noninvasive_ventilation",
        "balanced_crystalloid_iv",
        "packed_red_blood_cells",
        "hyperbaric_oxygen",
    ):
        assert procedural_key not in DRUG_BY_INN_EN
        entry, _ = find_local_drug(procedural_key)
        assert entry is None, f"Procedural/non-pharmacological key {procedural_key!r} should remain out of drug cube"


def test_v2260_end_to_end_analyze_oncology_and_icu_ddis():
    resp = client.post(
        "/api/v1/analyze",
        json={
            "medications": ["Pemetrexed", "Ibuprofeno", "Calcium_gluconate_iv", "Ceftriaxona"],
            "profile": {"age_band": "40-64", "country_iso2": "CL"},
            "lang": "es",
            "use_live_apis": False,
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    resolved_inns = {d["drug"]["inn_en"] for d in body["drugs"] if d["drug"]["resolved"]}
    assert {"pemetrexed", "ibuprofen", "calcium gluconate", "ceftriaxone"} <= resolved_inns
    pairs = {frozenset([i["drug_a_en"], i["drug_b_en"]]) for i in body["interactions"]}
    assert frozenset(["pemetrexed", "ibuprofen"]) in pairs
    assert frozenset(["calcium gluconate", "ceftriaxone"]) in pairs
