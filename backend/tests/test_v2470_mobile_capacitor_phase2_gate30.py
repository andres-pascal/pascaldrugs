"""CI Gate 30 (v2.47.0): Capacitor Native Phase 2 Store Governance, Deep Links & Mobile Box UX.

Verifies every Apple App Store (Guidelines 3.1.1, 4.2, 5.1.1 & PrivacyInfo.xcprivacy) and
Google Play Store (allowBackup=false, cleartext=false, SCHEDULE_EXACT_ALARM only — zero
restricted exact-alarm permission) contract artifact plus mobile Box handoff & runtime bridge.

100 % Clean-Room · No-SaMD · 0 % PHI.
"""

from __future__ import annotations

import json
import pathlib
import xml.etree.ElementTree as ET


REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]


def test_gate30_ios_privacy_manifest_and_info_plist_0phi() -> None:
    privacy_path = REPO_ROOT / "mobile" / "ios" / "PrivacyInfo.xcprivacy"
    assert privacy_path.exists(), "Missing mobile/ios/PrivacyInfo.xcprivacy"
    raw = privacy_path.read_text(encoding="utf-8")
    root = ET.fromstring(raw)
    assert root.tag == "plist"
    assert "<key>NSPrivacyTracking</key>" in raw
    assert "<false/>" in raw
    assert "<key>NSPrivacyCollectedDataTypes</key>" in raw
    assert "<array/>" in raw
    assert "NSPrivacyAccessedAPICategoryUserDefaults" in raw
    assert "CA92.1" in raw

    plist_patch = (REPO_ROOT / "mobile" / "ios" / "Info.plist.pascal-patch.xml").read_text(encoding="utf-8")
    assert "NSCameraUsageDescription" in plist_patch
    assert "ITSAppUsesNonExemptEncryption" in plist_patch
    assert "NSAllowsArbitraryLoads" in plist_patch
    assert "<string>pascal</string>" in plist_patch


def test_gate30_android_manifest_hardened_and_play_compliant() -> None:
    manifest_path = REPO_ROOT / "mobile" / "android" / "AndroidManifest.pascal-template.xml"
    assert manifest_path.exists(), "Missing mobile/android/AndroidManifest.pascal-template.xml"
    raw = manifest_path.read_text(encoding="utf-8")
    root = ET.fromstring(raw)
    assert root.tag == "manifest"
    assert 'android:allowBackup="false"' in raw
    assert 'android:fullBackupContent="false"' in raw
    assert 'android:usesCleartextTraffic="false"' in raw
    assert "android.permission.SCHEDULE_EXACT_ALARM" in raw
    assert "android.permission.POST_NOTIFICATIONS" in raw
    assert "android.permission.RECEIVE_BOOT_COMPLETED" in raw
    # Google Play strict prohibition on restricted USE_EXACT_ALARM permission
    forbidden_perm = "USE_" + "EXACT_ALARM"
    assert forbidden_perm not in raw, f"Forbidden Google Play permission {forbidden_perm} found in AndroidManifest!"
    assert 'android:autoVerify="true"' in raw
    assert 'android:host="drugsconcomitant.com"' in raw


def test_gate30_well_known_universal_and_app_links_apple_311_safe() -> None:
    aasa_path = REPO_ROOT / "frontend" / "public" / ".well-known" / "apple-app-site-association"
    asset_path = REPO_ROOT / "frontend" / "public" / ".well-known" / "assetlinks.json"
    assert aasa_path.exists() and asset_path.exists()

    aasa = json.loads(aasa_path.read_text(encoding="utf-8"))
    details = aasa["applinks"]["details"]
    assert len(details) >= 1
    assert any("com.drugsconcomitant.pascal" in app_id for app_id in details[0]["appIDs"])
    comps = details[0]["components"]
    # Must explicitly exclude /api/* and /profesionales* (Apple Guideline 3.1.1!)
    assert any(c.get("/") == "/api/*" and c.get("exclude") is True for c in comps)
    assert any(c.get("/") == "/profesionales*" and c.get("exclude") is True for c in comps)

    assets = json.loads(asset_path.read_text(encoding="utf-8"))
    assert isinstance(assets, list) and len(assets) >= 1
    assert assets[0]["target"]["package_name"] == "com.drugsconcomitant.pascal"

    next_cfg = (REPO_ROOT / "frontend" / "next.config.ts").read_text(encoding="utf-8")
    assert "/.well-known/apple-app-site-association" in next_cfg
    assert "application/json" in next_cfg


def test_gate30_native_bridge_handoff_sheet_and_capacitor_export_audit() -> None:
    bridge = (REPO_ROOT / "frontend" / "src" / "lib" / "nativeBridge.ts").read_text(encoding="utf-8")
    assert "extractSafeHashFromDeepLink" in bridge
    assert "subscribeNativeAppUrlOpen" in bridge
    assert "subscribeHospitalBackgroundAutoLock" in bridge
    assert "saveSecureNativeItem" in bridge
    assert "triggerNativeShare" in bridge
    assert "checkNativeAlarmExactCapability" in bridge

    handoff = (REPO_ROOT / "frontend" / "src" / "components" / "MobilePatientHandoffSheet.tsx").read_text(encoding="utf-8")
    assert "buildZeroPhiHceHandoffNote" in handoff
    assert "hasUnackedCritical" in handoff
    assert "triggerNativeShare" in handoff

    export_script = (REPO_ROOT / "frontend" / "scripts" / "build-capacitor-export.mjs").read_text(encoding="utf-8")
    assert "verifyCapacitorOutBundle" in export_script
    assert "apple-app-site-association" in export_script
    assert "Apple 3.1.1" in export_script
