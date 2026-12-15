# Declarative Clean-Room Wave Packs (`wave_04_v2120`, `wave_05_v2130`, ...)

Starting with **Wave 4 (`v2.12.0`)**, every new catalog expansion lives as a self-contained declarative JSON directory here—requiring **zero edits** to the 10 backend hub files (`drugs_es.py`, `cyp_phenoconversion.py`, `ddi_curated.py`, `transversal_meta.py`, `pack_v280_posology_reference.py`, `pack_v260_youth_and_syrups.py`, `pack_v270_vaccines.py`, `burden_and_allergies.py`, `schedule_engine.py`, `i18n/drug_names.py`).

## Directory Structure
```
waves/
  wave_04_v2120/
    manifest.json   # WaveManifest (status: "needs_md_review" -> "approved")
    drugs.json      # list[WaveDrugSpec] (1 drug = 1 self-contained clinical record)
    combos.json     # list[WaveComboSpec] (FDC combinations + APAP mg/unit)
    ddis.json       # list[WaveDdiSpec] (curated DDIs with named fields)
    upgrades.json   # list[WaveUpgradeSpec] (Tier-2 -> Tier-1 upgrades & alias splits)
```

## Workflow
1. **Triage demand (0 % PHI, `k >= 3`):** `python backend/scripts/wave_cli.py triage`
2. **Scaffold draft from public APIs (RxNorm / CIMA / OpenFDA / CPIC):**
   `python backend/scripts/wave_cli.py scaffold --wave-id wave_04_v2120 --version 2.12.0 --inns "insulin glargine,travoprost,benzoyl peroxide"`
3. **Clinical review & approval:** complete clinical prose, verify `license_class`, set `"review_status": "approved"` and manifest `"status": "approved"`.
4. **Run all 6 Governance Gates:** `python backend/scripts/wave_cli.py validate`
5. **Rebuild SEO & automatic metrics (`seoCatalog.json` + `catalogMetrics.json`):**
   `python backend/scripts/wave_cli.py build-artifacts`
