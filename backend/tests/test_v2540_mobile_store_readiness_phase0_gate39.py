"""CI Gate 39 (v2.54.0): App Store & Google Play Store Readiness — Phase 0 Hardening.

Verifies every Apple App Store (Guidelines 1.4.1, 2.1, 3.1.1, 4.2, 5.1.1) and Google Play
(Health Apps Declaration + Data Safety "Data Not Collected" + Android 12+ data_extraction_rules)
invariant before packaging Capacitor iOS/Android v1.0 ("Zero-IAP · 100 % Free").

100 % Clean-Room · No-SaMD · 0 % PHI.
"""

from __future__ import annotations

import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_db
from app.main import app, rate_limiter

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"
MOBILE = REPO_ROOT / "mobile"


def test_gate39_apple_311_and_21_zero_iap_native_purity() -> None:
    terminos_page = (FRONTEND / "src" / "app" / "terminos" / "page.tsx").read_text(encoding="utf-8")
    terminos_client = (FRONTEND / "src" / "components" / "TerminosClient.tsx").read_text(encoding="utf-8")
    assert "TerminosClient" in terminos_page
    assert "IS_NATIVE_SHELL" in terminos_page
    assert "!IS_NATIVE_SHELL" in terminos_client

    brief_src = (FRONTEND / "src" / "components" / "ClinicalBriefCard.tsx").read_text(encoding="utf-8")
    assert "IS_NATIVE_SHELL" in brief_src
    assert "!IS_NATIVE_SHELL && onOpenProModal" in brief_src

    pro_modal_src = (FRONTEND / "src" / "components" / "ProBrandingModal.tsx").read_text(encoding="utf-8")
    assert "sin suscripciones" in pro_modal_src.lower() or "sin compras ni" in pro_modal_src.lower()
    assert "Las suscripciones profesionales en dispositivos móviles se gestionan directamente" not in pro_modal_src
    assert "sin tope de 3/mes" not in pro_modal_src

    header_src = (FRONTEND / "src" / "components" / "Header.tsx").read_text(encoding="utf-8")
    assert "!IS_NATIVE_SHELL && onSelectHospitalMode" in header_src

    hosp_modal_src = (FRONTEND / "src" / "components" / "HospitalAccessModal.tsx").read_text(encoding="utf-8")
    assert "if (!open || IS_NATIVE_SHELL) return null;" in hosp_modal_src

    search_src = (FRONTEND / "src" / "components" / "DrugSearchInput.tsx").read_text(encoding="utf-8")
    assert "IS_NATIVE_SHELL" in search_src
    assert "!isProActive && !IS_NATIVE_SHELL && customProtocols.length >= 2" in search_src

    pro_lic_src = (FRONTEND / "src" / "lib" / "proLicense.ts").read_text(encoding="utf-8")
    assert "if (IS_NATIVE_SHELL) return true;" in pro_lic_src

    action_plan_src = (FRONTEND / "src" / "components" / "ActionPlanBuilder.tsx").read_text(encoding="utf-8")
    assert "{optimizerQuotaModalOpen && !IS_NATIVE_SHELL && (" in action_plan_src

    page_src = (FRONTEND / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
    assert "if (!IS_NATIVE_SHELL) {" in page_src
    assert 'hashFragment.toLowerCase().includes("pascal_key=")' in page_src

    priv_src = (FRONTEND / "src" / "components" / "PrivacidadClient.tsx").read_text(encoding="utf-8")
    assert "webOnly: true" in priv_src
    assert ".filter((b) => !IS_NATIVE_SHELL || !b.webOnly)" in priv_src

    export_script = (FRONTEND / "scripts" / "build-capacitor-export.mjs").read_text(encoding="utf-8")
    assert "stripWebOnlyCommercialRoutes" in export_script
    assert '"profesionales"' in export_script
    assert 'path.join("terminos", "index.html")' in export_script
    assert 'path.join("rapido", "index.html")' in export_script


def test_gate39_apple_141_citations_and_511_zero_native_telemetry() -> None:
    inter_src = (FRONTEND / "src" / "components" / "InteractionPanel.tsx").read_text(encoding="utf-8")
    assert "{(inter.source || inter.evidence_url) && (" in inter_src

    radar_src = (FRONTEND / "src" / "components" / "QuickRadarClient.tsx").read_text(encoding="utf-8")
    assert "detectInitialCountry" in radar_src
    assert 'country_iso2: "CO"' not in radar_src

    api_src = (FRONTEND / "src" / "lib" / "api.ts").read_text(encoding="utf-8")
    assert '"X-Pascal-Native-Shell"' in api_src

    footer_src = (FRONTEND / "src" / "components" / "Footer.tsx").read_text(encoding="utf-8")
    assert "if (IS_NATIVE_SHELL)" in footer_src

    # Live HTTP verification: native shell requests MUST NEVER persist rows to unresolved_term_counts
    init_db()
    rate_limiter.reset()
    probe_analyze = "zzznativeprobeanalyze"
    probe_mono = "zzznativeprobemono"
    probe_poso = "zzznativeprobeposo"

    with sqlite3.connect(settings.sqlite_path) as conn:
        conn.execute(
            "DELETE FROM unresolved_term_counts WHERE term_norm IN (?, ?, ?)",
            (probe_analyze, probe_mono, probe_poso),
        )
        conn.commit()

    with TestClient(app) as client:
        r_analyze = client.post(
            "/api/v1/analyze",
            headers={"X-Pascal-Native-Shell": "1"},
            json={
                "medications": ["Paracetamol", probe_analyze],
                "profile": {"country_iso2": "CL", "age_band": "40-64"},
                "use_live_apis": False,
            },
        )
        assert r_analyze.status_code == 200

        r_mono = client.get(
            f"/api/v1/drugs/monograph?q={probe_mono}",
            headers={"Origin": "capacitor://localhost"},
        )
        assert r_mono.status_code == 404

        r_poso = client.get(
            f"/api/v1/posology/reference?q={probe_poso}",
            headers={"Origin": "https://localhost"},
        )
        assert r_poso.status_code == 404

    with sqlite3.connect(settings.sqlite_path) as conn:
        rows = conn.execute(
            "SELECT term_norm FROM unresolved_term_counts WHERE term_norm IN (?, ?, ?)",
            (probe_analyze, probe_mono, probe_poso),
        ).fetchall()
    assert rows == [], f"Apple 5.1.1 / Google Data Safety breach: native shell wrote telemetry rows {rows}"


def test_gate39_native_wiring_hardened_manifests_and_version_2540_parity() -> None:
    # 1. Service Worker bypass in native shell
    sw_reg = (FRONTEND / "src" / "components" / "ServiceWorkerRegistrar.tsx").read_text(encoding="utf-8")
    assert "IS_NATIVE_SHELL" in sw_reg
    assert "getNativeRuntimeInfo().isCapacitorRuntime" in sw_reg

    # 2. Native atomic alarm reconciliation & Android 14+ exact alarm settings wired
    page_src = (FRONTEND / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
    assert "syncAtomicNativeSchedule" in page_src
    assert "loadTodayDominoShifts" in page_src

    alarms_src = (FRONTEND / "src" / "components" / "MedicationAlarmsCard.tsx").read_text(encoding="utf-8")
    assert "checkNativeAlarmExactCapability" in alarms_src
    assert "openNativeAlarmExactSettings" in alarms_src

    # 3. iOS Info.plist patch (Photos + WKAppBoundDomains)
    ios_plist = (MOBILE / "ios" / "Info.plist.pascal-patch.xml").read_text(encoding="utf-8")
    assert "NSPhotoLibraryUsageDescription" in ios_plist
    assert "NSPhotoLibraryAddUsageDescription" in ios_plist
    assert "WKAppBoundDomains" in ios_plist
    assert "<string>drugsconcomitant.com</string>" in ios_plist

    # 4. Android data_extraction_rules.xml + hardened AndroidManifest
    rules_path = MOBILE / "android" / "data_extraction_rules.xml"
    assert rules_path.exists(), "Missing mobile/android/data_extraction_rules.xml"
    rules_raw = rules_path.read_text(encoding="utf-8")
    rules_root = ET.fromstring(rules_raw)
    assert rules_root.tag == "data-extraction-rules"
    assert "<cloud-backup>" in rules_raw
    assert "<device-transfer>" in rules_raw

    manifest_raw = (MOBILE / "android" / "AndroidManifest.pascal-template.xml").read_text(encoding="utf-8")
    ET.fromstring(manifest_raw)
    assert 'android:dataExtractionRules="@xml/data_extraction_rules"' in manifest_raw
    assert 'android:path="/rapido"' in manifest_raw
    assert 'android:pathPrefix="/interacciones/"' in manifest_raw
    assert 'android:pathPrefix="/guias/"' in manifest_raw
    forbidden_perm = "USE_" + "EXACT_ALARM"
    assert forbidden_perm not in manifest_raw

    # 5. AASA includes /rapido and excludes /profesionales*
    aasa = json.loads(
        (FRONTEND / "public" / ".well-known" / "apple-app-site-association").read_text(encoding="utf-8")
    )
    comps = aasa["applinks"]["details"][0]["components"]
    assert any(c.get("/") == "/rapido" and not c.get("exclude") for c in comps)
    assert any(c.get("/") == "/profesionales*" and c.get("exclude") is True for c in comps)

    # 6. 5-way version >= 2.54.0 parity
    ver = tuple(int(p) for p in settings.app_version.split(".")[:3])
    assert ver >= (2, 54, 0)
    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == settings.app_version
    brand_src = (FRONTEND / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    assert f'APP_VERSION = "{settings.app_version}"' in brand_src
    sw_src = (FRONTEND / "public" / "sw.js").read_text(encoding="utf-8")
    assert 'CACHE_NAME = "pascal-shell-v254' in sw_src
    cap_src = (FRONTEND / "capacitor.config.ts").read_text(encoding="utf-8")
    assert f"v{settings.app_version}" in cap_src
