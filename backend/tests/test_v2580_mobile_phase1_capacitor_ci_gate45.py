"""CI Gate 45 (v2.58.0): Phase 1 Native Capacitor Assembly (Android & iOS) + Cloud CI/CD Lock.

Verifies every Phase 1 mobile production invariant:
- 5-way version parity >= 2.58.0
- Capacitor 9 native plugins & scripts in frontend/package.json
- Zero-alpha 1024x1024 RGB App Store icon + adaptive & splash PNGs in frontend/resources/
- Hardened Android native project (AndroidManifest XML, FileProvider, allowBackup=false,
  data_extraction_rules.xml, monochrome ic_stat_pascal_pill.xml, SCHEDULE_EXACT_ALARM only,
  SDK >= 35, env-driven release signing)
- Hardened iOS native project (valid XML Info.plist with Camera/Photos/WKAppBoundDomains/ATS/URL scheme,
  PrivacyInfo.xcprivacy + App.entitlements copied AND registered in project.pbxproj, MARKETING_VERSION parity)
- Native UI wiring (NativeShellInitializer, NativeBottomTabBar, shareNativeDocumentFile)
- Windows -> Cloud CI/CD workflow (.github/workflows/mobile-release.yml), Fastlane & Store Checklist.

100 % Clean-Room · No-SaMD · 0 % PHI.
"""

from __future__ import annotations

import json
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

from app.config import settings

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"
MOBILE = REPO_ROOT / "mobile"


def _read_png_ihdr(png_path: Path) -> tuple[int, int, int]:
    data = png_path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"Invalid PNG header: {png_path}"
    width, height, _bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, color_type


def test_gate45a_version_2580_parity_and_capacitor9_scripts() -> None:
    ver = tuple(int(p) for p in settings.app_version.split(".")[:3])
    assert ver >= (2, 58, 0), f"Expected version >= 2.58.0, got {settings.app_version}"
    maj, min_, pat = ver

    pkg = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    assert pkg["version"] == settings.app_version

    deps = pkg.get("dependencies", {})
    for required_dep in (
        "@capacitor/core",
        "@capacitor/android",
        "@capacitor/ios",
        "@capacitor/app",
        "@capacitor/local-notifications",
        "@capacitor/camera",
        "@capacitor/filesystem",
        "@capacitor/share",
        "@capacitor/haptics",
        "@capacitor/status-bar",
        "@capacitor/splash-screen",
        "@capacitor-mlkit/barcode-scanning",
    ):
        assert required_dep in deps, f"Missing Capacitor dependency: {required_dep}"

    scripts = pkg.get("scripts", {})
    for req_script in ("build:capacitor", "cap:resources", "cap:assets", "cap:patch", "cap:sync"):
        assert req_script in scripts, f"Missing npm script: {req_script}"

    assert f'APP_VERSION = "{settings.app_version}"' in (FRONTEND / "src" / "lib" / "brand.ts").read_text(encoding="utf-8")
    assert f'CACHE_NAME = "pascal-shell-v{maj}{min_}{pat}"' in (FRONTEND / "public" / "sw.js").read_text(encoding="utf-8")
    assert f"v{settings.app_version}" in (FRONTEND / "capacitor.config.ts").read_text(encoding="utf-8")


def test_gate45b_mobile_icons_zero_alpha_and_generated_assets() -> None:
    res_dir = FRONTEND / "resources"
    for fname in ("icon-only.png", "icon-foreground.png", "icon-background.png", "splash.png", "splash-dark.png"):
        assert (res_dir / fname).exists(), f"Missing mobile source asset: {fname}"

    # Apple App Store rejects icons with an alpha channel (color_type 2 = opaque RGB)
    w, h, color_type = _read_png_ihdr(res_dir / "icon-only.png")
    assert (w, h) == (1024, 1024), f"Expected 1024x1024 icon-only.png, got {w}x{h}"
    assert color_type == 2, f"Apple App Store requires zero-alpha RGB (color_type=2), got {color_type}"

    sw, sh, _ = _read_png_ihdr(res_dir / "splash.png")
    assert (sw, sh) == (2732, 2732)

    # Generated native asset outputs
    assert (FRONTEND / "ios" / "App" / "App" / "Assets.xcassets" / "AppIcon.appiconset" / "AppIcon-512@2x.png").exists()
    assert (FRONTEND / "android" / "app" / "src" / "main" / "res" / "mipmap-xxxhdpi" / "ic_launcher.png").exists()


def test_gate45c_android_native_project_hardened_and_play_compliant() -> None:
    android_dir = FRONTEND / "android"
    main_dir = android_dir / "app" / "src" / "main"

    manifest_path = main_dir / "AndroidManifest.xml"
    assert manifest_path.exists(), "Missing scaffolded frontend/android/app/src/main/AndroidManifest.xml"
    manifest_raw = manifest_path.read_text(encoding="utf-8")
    ET.fromstring(manifest_raw)

    assert 'android:allowBackup="false"' in manifest_raw
    assert 'android:fullBackupContent="false"' in manifest_raw
    assert 'android:usesCleartextTraffic="false"' in manifest_raw
    assert 'android:dataExtractionRules="@xml/data_extraction_rules"' in manifest_raw
    assert "android.permission.SCHEDULE_EXACT_ALARM" in manifest_raw
    assert "androidx.core.content.FileProvider" in manifest_raw
    assert 'android:autoVerify="true"' in manifest_raw
    forbidden_perm = "USE_" + "EXACT_ALARM"
    assert forbidden_perm not in manifest_raw

    rules_path = main_dir / "res" / "xml" / "data_extraction_rules.xml"
    assert rules_path.exists()
    ET.fromstring(rules_path.read_text(encoding="utf-8"))

    icon_path = main_dir / "res" / "drawable" / "ic_stat_pascal_pill.xml"
    assert icon_path.exists()
    icon_raw = icon_path.read_text(encoding="utf-8")
    ET.fromstring(icon_raw)
    assert "#FFFFFF" in icon_raw

    gradle_raw = (android_dir / "app" / "build.gradle").read_text(encoding="utf-8")
    assert f'versionName "{settings.app_version}"' in gradle_raw
    assert "PASCAL_ENV_RELEASE_SIGNING" in gradle_raw

    vars_raw = (android_dir / "variables.gradle").read_text(encoding="utf-8")
    m = re.search(r"targetSdkVersion\s*=\s*(\d+)", vars_raw)
    assert m and int(m.group(1)) >= 35, f"Google Play requires targetSdkVersion >= 35: {vars_raw}"


def test_gate45d_ios_native_project_hardened_and_xcode_registered() -> None:
    ios_app_dir = FRONTEND / "ios" / "App" / "App"
    plist_path = ios_app_dir / "Info.plist"
    assert plist_path.exists(), "Missing scaffolded frontend/ios/App/App/Info.plist"
    plist_raw = plist_path.read_text(encoding="utf-8")
    # Strict XML parse catches any malformed/truncated plist tags before Xcode ever runs
    ET.fromstring(plist_raw)

    for key in (
        "NSCameraUsageDescription",
        "NSPhotoLibraryUsageDescription",
        "NSPhotoLibraryAddUsageDescription",
        "ITSAppUsesNonExemptEncryption",
        "WKAppBoundDomains",
        "CFBundleURLTypes",
        "NSAppTransportSecurity",
        "NSAllowsArbitraryLoads",
    ):
        assert f"<key>{key}</key>" in plist_raw, f"Missing iOS Info.plist key: {key}"
    assert "<string>pascal</string>" in plist_raw
    assert "<string>drugsconcomitant.com</string>" in plist_raw

    priv_path = ios_app_dir / "PrivacyInfo.xcprivacy"
    assert priv_path.exists()
    ET.fromstring(priv_path.read_text(encoding="utf-8"))

    ent_path = ios_app_dir / "App.entitlements"
    assert ent_path.exists()
    ent_raw = ent_path.read_text(encoding="utf-8")
    ET.fromstring(ent_raw)
    assert "applinks:drugsconcomitant.com" in ent_raw

    pbx_raw = (FRONTEND / "ios" / "App" / "App.xcodeproj" / "project.pbxproj").read_text(encoding="utf-8")
    assert f"MARKETING_VERSION = {settings.app_version};" in pbx_raw
    assert "PRODUCT_BUNDLE_IDENTIFIER = com.drugsconcomitant.pascal;" in pbx_raw
    assert "PrivacyInfo.xcprivacy in Resources" in pbx_raw
    assert "CODE_SIGN_ENTITLEMENTS = App/App.entitlements;" in pbx_raw


def test_gate45e_native_ui_wiring_and_cloud_cicd_fastlane() -> None:
    layout_raw = (FRONTEND / "src" / "app" / "layout.tsx").read_text(encoding="utf-8")
    assert "NativeShellInitializer" in layout_raw
    assert "NativeBottomTabBar" in layout_raw
    assert "IS_NATIVE_SHELL" in layout_raw

    radar_raw = (FRONTEND / "src" / "components" / "QuickRadarClient.tsx").read_text(encoding="utf-8")
    assert "shareNativeDocumentFile" in radar_raw
    assert "IS_NATIVE_SHELL" in radar_raw

    wf_path = REPO_ROOT / ".github" / "workflows" / "mobile-release.yml"
    assert wf_path.exists(), "Missing .github/workflows/mobile-release.yml"
    wf_raw = wf_path.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in wf_raw
    assert "mobile-v*" in wf_raw
    assert "branches: [main]" not in wf_raw, "Mobile workflow must NOT run on regular main pushes!"
    assert "runs-on: ubuntu-latest" in wf_raw
    assert "runs-on: macos-15" in wf_raw
    assert "npm run build:capacitor" in wf_raw
    assert "npm run cap:patch" in wf_raw

    fastfile_raw = (MOBILE / "fastlane" / "Fastfile").read_text(encoding="utf-8")
    assert "com.drugsconcomitant.pascal" in fastfile_raw
    assert "lane :beta" in fastfile_raw
    assert "lane :internal" in fastfile_raw
    assert (MOBILE / "fastlane" / "Appfile").exists()

    checklist_raw = (MOBILE / "STORE_RELEASE_SECRETS_CHECKLIST.md").read_text(encoding="utf-8")
    assert "ANDROID_KEYSTORE_BASE64" in checklist_raw
    assert "ASC_KEY_CONTENT_BASE64" in checklist_raw
    forbidden_perm = "USE_" + "EXACT_ALARM"
    assert forbidden_perm not in checklist_raw
    assert forbidden_perm not in wf_raw
