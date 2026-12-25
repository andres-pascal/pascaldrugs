"""CI Gate 37 (v2.53.0): Quick 5-Layer Radar Module (/rapido), Raised Pro/Hospital Quotas
& Unified Bilingual Legal/Contact Footers.

Verifies:
  1. Raised Hospital & Professional API rate limits (`rate_limit_analyze_per_min >= 60`,
     `rate_limit_search_per_min >= 180` → 360 analyze/min and 900 search/min under hospital NAT).
  2. Raised `DEFAULT_PLAN_DAILY_QUOTA` across Pro & Hospital Ed25519 plans (100 to 5,000/day).
  3. Raised `FREE_ANON_OPTIMIZER_RUNS = 30` in `proLicense.ts` and dynamic usage in `ProBrandingModal.tsx`
     (no stale hardcoded "3 resoluciones").
  4. Unified bilingual legal & contact footers across `Footer.tsx`, `AvisoClinicoClient.tsx`,
     `PrivacidadClient.tsx`, and `terminos/page.tsx` exposing both official emails
     (`soporte@drugsconcomitant.com` & `contacto@drugsconcomitant.com`) with Apple 3.1.1 `!IS_NATIVE_SHELL` guard.
  5. New `/rapido` Quick 5-Layer Radar route (`rapido/page.tsx` + `QuickRadarClient.tsx`),
     direct entry CTA in `page.tsx`, SW precache allowlist in `sw.js`, sitemap entry, and version `2.53.0`.
"""

from __future__ import annotations

from pathlib import Path

from app.config import settings
from app.services.pro_license import DEFAULT_PLAN_DAILY_QUOTA

REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND = REPO_ROOT / "frontend"


def test_gate37_raised_professional_and_hospital_quotas_and_rate_limits() -> None:
    major, minor, _patch = (int(p) for p in settings.app_version.split(".")[:3])
    assert (major, minor) >= (2, 53)
    assert settings.rate_limit_analyze_per_min >= 60
    assert settings.rate_limit_search_per_min >= 180

    assert DEFAULT_PLAN_DAILY_QUOTA["pro_trial"] >= 100
    assert DEFAULT_PLAN_DAILY_QUOTA["residente"] >= 300
    assert DEFAULT_PLAN_DAILY_QUOTA["pro_clinico"] >= 500
    assert DEFAULT_PLAN_DAILY_QUOTA["farmacia"] >= 800
    assert DEFAULT_PLAN_DAILY_QUOTA["hospital_pilot"] >= 1000
    assert DEFAULT_PLAN_DAILY_QUOTA["hospital_servicio"] >= 2000
    assert DEFAULT_PLAN_DAILY_QUOTA["hospital_institucional"] >= 5000

    pro_ts = (FRONTEND / "src" / "lib" / "proLicense.ts").read_text(encoding="utf-8")
    assert "export const FREE_ANON_OPTIMIZER_RUNS = 30;" in pro_ts

    branding_tsx = (FRONTEND / "src" / "components" / "ProBrandingModal.tsx").read_text(encoding="utf-8")
    assert "FREE_ANON_OPTIMIZER_RUNS" in branding_tsx
    assert "3 resoluciones complejas/mes gratis" not in branding_tsx


def test_gate37_unified_legal_and_contact_footers_apple311_safe() -> None:
    for rel in (
        "src/components/Footer.tsx",
        "src/components/AvisoClinicoClient.tsx",
        "src/components/PrivacidadClient.tsx",
        "src/app/terminos/page.tsx",
    ):
        src = (FRONTEND / rel).read_text(encoding="utf-8")
        assert "soporte@drugsconcomitant.com" in src, f"Missing soporte email in {rel}"
        assert "contacto@drugsconcomitant.com" in src, f"Missing contacto email in {rel}"
        assert "/rapido" in src, f"Missing /rapido link in {rel}"
        if rel != "src/app/terminos/page.tsx":
            assert "!IS_NATIVE_SHELL" in src, f"Missing Apple 3.1.1 IS_NATIVE_SHELL guard in {rel}"

    footer_src = (FRONTEND / "src" / "components" / "Footer.tsx").read_text(encoding="utf-8")
    assert "BAP-Rx" in footer_src
    assert "SmPC §4.8" in footer_src
    assert "© 2025–2026" in footer_src


def test_gate37_quick_5layer_radar_module_and_routing_wiring() -> None:
    page_path = FRONTEND / "src" / "app" / "rapido" / "page.tsx"
    client_path = FRONTEND / "src" / "components" / "QuickRadarClient.tsx"
    assert page_path.exists()
    assert client_path.exists()

    client_src = client_path.read_text(encoding="utf-8")
    for token in (
        "analyzeMedications",
        "optimizeRegimen",
        "filterAndRecrownProblemOptions",
        "Capa 1",
        "Capa 2",
        "Capa 3",
        "Capa 4",
        "Capa 5",
        "No-SaMD",
        "/?meds=",
    ):
        assert token in client_src, f"Missing '{token}' in QuickRadarClient.tsx"

    home_src = (FRONTEND / "src" / "app" / "page.tsx").read_text(encoding="utf-8")
    assert 'href="/rapido"' in home_src

    sw_src = (FRONTEND / "public" / "sw.js").read_text(encoding="utf-8")
    assert '"pascal-shell-v253' in sw_src
    assert '"/rapido"' in sw_src

    sitemap_src = (FRONTEND / "src" / "app" / "sitemap.ts").read_text(encoding="utf-8")
    assert "/rapido" in sitemap_src
