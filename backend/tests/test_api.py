"""FastAPI endpoint contract and input-validation tests."""

from fastapi.testclient import TestClient

from app.main import app


def test_health_and_reference_endpoints():
    with TestClient(app) as client:
        assert client.get("/api/v1/health/live").status_code == 200
        r_health = client.get("/api/v1/health")
        assert r_health.status_code == 200
        assert r_health.json()["status"] == "ok"
        assert r_health.headers.get("X-Content-Type-Options") == "nosniff"
        assert r_health.headers.get("X-Request-ID")

        r_countries = client.get("/api/v1/countries")
        assert r_countries.status_code == 200
        body = r_countries.json()
        iso_codes = {c["iso2"] for c in body["countries"]}
        assert {"CL", "MX", "ES", "AR", "CO", "PE", "CU", "HN", "SV", "NI", "PR"}.issubset(iso_codes)
        assert len(body["biogeographical_groups"]) == 9
        assert any(g["gene"] == "NUDT15" for g in body["supported_genes"])

        r_regimens = client.get("/api/v1/regimens")
        assert r_regimens.status_code == 200
        assert len(r_regimens.json()) >= 6

        r_search = client.get("/api/v1/drugs/search", params={"q": "pylera", "include_live": False})
        assert r_search.status_code == 200
        hits = r_search.json()
        assert len(hits) >= 1
        assert hits[0]["is_combo"] is True
        assert len(hits[0]["combo_ingredients_es"]) == 3
        assert hits[0]["patient_role_es"]

        r_ctx = client.get("/api/v1/catalog/context")
        assert r_ctx.status_code == 200
        ctx_body = r_ctx.json()
        assert len(ctx_body["indications"]) >= 15
        assert len(ctx_body["observed_symptoms"]) >= 8
        assert ctx_body["emergency_numbers"]["ES"].startswith("112")
        assert ctx_body["emergency_numbers"]["CL"].startswith("131")


def test_analyze_endpoint_dual_mode_payload_and_validation():
    with TestClient(app) as client:
        # Whitespace-only drug must be rejected with 422!
        r_bad = client.post("/api/v1/analyze", json={"medications": ["   "]})
        assert r_bad.status_code == 422

        resp = client.post(
            "/api/v1/analyze",
            json={
                "medications": ["Omeprazol", "Claritromicina", "Amoxicilina", "Atorvastatina"],
                "chronic_medications": ["Atorvastatina"],
                "profile": {
                    "age_band": "65-79",
                    "country_iso2": "CL",
                    "sex": "female",
                },
                "use_live_apis": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["overall_vigilance_level"] == "priority"
        assert data["overall_headline_patient_es"]
        assert data["overall_headline_caregiver_es"]
        assert data["overall_headline_clinical_es"]
        assert len(data["drugs"]) == 4
        assert len(data["interactions"]) >= 1
        assert len(data["phenoconversions"]) >= 2
        assert len(data["pathway_map"]) >= 2
        assert len(data["source_health"]) == 4
        assert len(data["red_flag_checklist_es"]) >= 1
        assert data["before_first_dose"] is not None
        assert data["daily_schedule"] is not None
        assert len(data["daily_schedule"]["slots"]) >= 2
        assert data["clinical_brief_30s"] is not None
        assert data["regimen_coherence"] is not None
        assert len(data["regimen_coherence"]["goal_groups"]) >= 1
        assert len(data["teach_back_points_es"]) >= 2
