from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PASCAL_", env_file=".env", extra="ignore")

    app_name: str = "Concomitant Pascal API"
    app_version: str = "2.57.0"
    knowledge_last_reviewed_iso: str = "2026-12-24"
    cube_version: str = "2026.12.24-v2383-drug-scoped-indications-hospital-stability-1171-inns"
    admin_status_token: str | None = None
    hospital_access_code: str = "GRECO"
    allow_legacy_hospital_code: bool = True
    cube_refresh_cadence: str = "quincenal/mensual"
    sqlite_path: Path = BASE_DIR / "pascal_cache.db"
    ddinter_csv_dir: Path = BASE_DIR / "ddinter_data"
    enable_ddinter: bool = False  # Clean-Room Commercial default: DDInter (CC BY-NC-SA) disabled
    enable_docs: bool = True

    # Zero-PHI Ed25519 Public Key(s) & optional stateless JTI revocation list for Pascal Pro / Institutional licenses
    pro_license_public_key_b64: str = "l5FKV6LMgZEn1cupbmWcvigO_DQ02eqHgvvUMHgCrlc"
    pro_public_keys_json: str = '{"trial_cf_1":"aEJATNxZdsSIUbPeXSbqC1zgis8FIdIHWJpaz0YHasY"}'
    revoked_license_jtis: str = ""

    # External API base URLs (used by offline batch ETL refresh_knowledge_cube.py, NOT blocking live user queries)
    rxnav_base_url: str = "https://rxnav.nlm.nih.gov/REST"
    cpic_base_url: str = "https://api.cpicpgx.org/v1"
    openfda_base_url: str = "https://api.fda.gov"
    cima_base_url: str = "https://cima.aemps.es/cima/rest"
    openfda_api_key: str | None = None

    # Offline-First Curated Knowledge Cube mode (default: zero runtime dependency on 3rd-party APIs!)
    http_timeout_seconds: float = 8.0
    enable_live_apis: bool = False
    enable_cima_barcode_lookup: bool = True
    max_concurrent_openfda: int = 4
    max_concurrent_cpic: int = 6
    max_concurrent_rxnorm: int = 6
    max_concurrent_cima: int = 4
    max_cache_entries: int = 10000
    cache_ttl_rxnorm_seconds: int = 60 * 60 * 24 * 30  # 30 days
    cache_ttl_cpic_seconds: int = 60 * 60 * 24 * 30    # 30 days
    cache_ttl_openfda_seconds: int = 60 * 60 * 24 * 7  # 7 days
    cache_ttl_cima_seconds: int = 60 * 60 * 24 * 7     # 7 days

    # Inbound IP Rate Limits (requests per 60s window — raised in v2.53.0 for shared hospital/clinic NATs!)
    rate_limit_analyze_per_min: int = 60
    rate_limit_search_per_min: int = 180

    # CORS (includes Capacitor iOS & Android WebView origins + sister app Pascal Clínico)
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "capacitor://localhost",
        "https://localhost",
        "https://clinico.drugsconcomitant.com",
    ]


settings = Settings()
