"""Unified Clean-Room Wave Factory CLI for Concomitant Pascal (v2.11.2+ Fase 0.5).

Subcommands:
  - triage          : Inspect 0%-PHI demand queue (k>=3), classify into already_resolved / alias_gap /
                      combo_gap / net_new_inn / discarded_unverified via RxNorm+CIMA, and optionally prune.
  - scaffold        : Batch-prefill declarative JSON wave draft in backend/app/data/waves/<wave_id>/
                      from --inns, --file (CSV/JSON), or --from-triage using strictly public APIs
                      (RxNorm/RxClass, AEMPS CIMA by ATC, OpenFDA SPL §2/§4/§7/§8, CPIC CC0).
                      Auto-classifies candidates into Tier A/B/C and emits gitignored _dossier_review.json.
  - suggest-ddis    : Run 4 deterministic candidate engines (PK CYP/Transporter graph, PD risk matrix,
                      OpenFDA SPL §7 scan, and mandatory posology ddi_dose_caps symmetry) across all
                      existing 570+ INNs to emit prioritized _ddi_candidates.json (P0/P1/P2).
  - lint-wave       : Pre-flight validator on draft/approved waves: blocks TODO_, checks Clean-Room,
                      No-SaMD, RxCUI/ATC, LASA Levenshtein<=1 + phonetic ES, alias collisions, DCB PT/EN,
                      and Posology<->DDI symmetry BEFORE clinician review.
  - promote         : Generates _review_checklist.md grouped by Tier A/B/C with DailyMed/CIMA links;
                      with --confirm-md-signoff flips status to "approved", runs validate & build-artifacts.
  - validate        : Run all 6 Clean-Room / No-SaMD / RxCUI / ATC / DDI<->Posology / LASA CI gates.
  - build-artifacts : Regenerate frontend/src/data/seoCatalog.json AND frontend/src/data/catalogMetrics.json.
  - sync-cube       : Incrementally populate SQLite Knowledge Cube (CIMA/CPIC/OpenFDA) for newly added INNs.
"""

from __future__ import annotations

import argparse
import asyncio
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.clients.cima import fetch_cima_batch_metadata_by_atc
from app.clients.cpic import fetch_cpic_pairs
from app.clients.http_cache import close_http_client, init_http_client
from app.clients.openfda import fetch_openfda_curation_dossier
from app.clients.rxnorm import lookup_ingredients_by_name
from app.data.cyp_phenoconversion import ENZYME_ROLES_BY_DRUG, PD_RISK_TAGS
from app.data.ddi_curated import CURATED_DDI_MAP, _pair_key
from app.data.drugs_es import (
    COMBO_BY_ALIAS,
    COMBO_CATALOG,
    COUNTRY_SCOPED_BRANDS,
    DRUG_BY_ALIAS,
    DRUG_BY_INN_EN,
    DRUG_BY_PHONETIC,
    DRUG_CATALOG,
    _LASA_SILENT_DENYLIST,
    _levenshtein_bounded,
    _phonetic_es,
    find_local_combo,
    find_local_drug,
    normalize_text,
)
from app.data.wave_registry import (
    WAVES_DIR,
    WaveComboSpec,
    WaveDdiSpec,
    WaveDrugSpec,
    WaveManifest,
    WaveUpgradeSpec,
)
from app.db import _connect, get_top_unresolved_terms, init_db

RESTRICTED_COMMERCIAL_NC_RE = re.compile(
    r"\b("
    r"UpToDate|DynaMed|Lexicomp|Lexidrug|Micromedex|Sanford|BNF|BNFc|Martindale|"
    r"AHFS|Stockley|DrugBank|Medscape|Epocrates|ClinicalKey|DDInter|Liverpool|"
    r"Beers Criteria|CredibleMeds|DPWG|ClinPGx|PharmGKB|KNMP|PharmVar|PharmCAT|GeneSight|OneOme|Genomind|"
    r"SNPedia|Promethease|Stargazer|PyPGx|Aldy|Genetic\s+Genie|SelfDecode|"
    r"NCCN\s+Compendium|NCCN\s+Guidelines|NCCN\s+Clinical\s+Practice\s+Guidelines|"
    r"BMJ\s+Best\s+Practice|STOPP/START|VisualDx|Vademecum\.es|PR\s+Vademecum|Kairos"
    r")\b",
    re.IGNORECASE,
)

NOSAMD_IMPERATIVE_RE = re.compile(
    r"(?<!no\s)(?<!nunca\s)(?<!jam[áa]s\s)(?<!never\s)(?<!do\snot\s)(?<!n[ãa]o\s)"
    r"\b("
    r"suspenda\s+inmediatamente|debe\s+suspender\s+su|tome\s+exactamente|cambie\s+su\s+dosis\s+por|"
    r"stop\s+taking\s+immediately|change\s+your\s+dose\s+to|take\s+exactly|"
    r"pare\s+de\s+tomar\s+imediatamente|altere\s+sua\s+dose\s+para"
    r")\b",
    re.IGNORECASE,
)

WHO_ATC_RE = re.compile(r"^[A-Z][0-9]{2}[A-Z]([A-Z]([0-9]{2})?)?$")
_SPL_CRITICAL_ACTION_RE = re.compile(
    r"\b(contraindicated|avoid\s+concomitant|do\s+not\s+co-?administer|reduce\s+.*dose|maximum\s+.*dose|boxed\s+warning|serotonin\s+syndrome|torsades|rhabdomyolysis)\b",
    re.IGNORECASE,
)
_PT_ENGLISH_LEAK_RE = re.compile(r"(ine|ole|ide|ate|statin|pril|sartan|nib|mab|xib)$", re.IGNORECASE)

_STRONG_TIER_A_ATC_PREFIXES = (
    "A10A",  # Insulins
    "B01A",  # Antithrombotics
    "C01A", "C01B",  # Cardiac glycosides / antiarrhythmics
    "H03A", "H03B",  # Thyroid
    "J04", "J05A",  # TB / Antivirals
    "L01", "L02", "L04",  # Oncology / Immunosuppressants
    "N02A", "N03A", "N05AN",  # Opioids / AEDs / Lithium
    "V03AB", "V03AC",  # Antidotes / Iron chelators
)
_TIER_C_ATC_PREFIXES = ("D01A", "D02", "D03", "D04", "D06A", "D07", "D08", "D10", "S01A", "S01G", "S02")


def _rxcui_to_existing_inn() -> dict[str, str]:
    return {str(d.rxcui): d.inn_en for d in DRUG_CATALOG if d.rxcui}


def _auto_classify_tier(
    atc_code: str | None,
    cima: dict[str, Any] | None,
    openfda: dict[str, Any] | None,
    cpic_pairs: list[dict[str, Any]],
) -> str:
    atc = (atc_code or "").upper()
    if cpic_pairs:
        return "A"
    if openfda and (
        openfda.get("boxed_warning_present")
        or openfda.get("qt_signal")
        or openfda.get("teratogen_signal")
        or openfda.get("nti_signal")
    ):
        return "A"
    if atc.startswith(_STRONG_TIER_A_ATC_PREFIXES):
        return "A"
    if (cima and cima.get("is_topical_or_local")) or atc.startswith(_TIER_C_ATC_PREFIXES):
        # Escalate ophthalmic beta-blockers/alpha agonists with systemic absorption to B
        if atc.startswith(("S01ED", "S01EA", "S01EB", "S01FA")):
            return "B"
        return "C"
    return "B"


def _guess_dcb_pt(inn_en: str, inn_es: str) -> str:
    low = inn_en.strip().lower()
    if low.endswith(("nib", "mab", "xib")):
        return low.capitalize() + "e"
    if low.endswith("statin"):
        return low[:-6].capitalize() + "statina"
    if low.endswith("sartan"):
        return low.capitalize() + "a"
    if low.endswith("gliptin"):
        return low.capitalize() + "a"
    if low.endswith("gliflozin"):
        return low.capitalize() + "a"
    return inn_es


# ---------------------------------------------------------------------------
# 1. TRIAGE (0% PHI demand queue k>=3 -> 4 actionable buckets)
# ---------------------------------------------------------------------------


async def _cmd_triage(args: argparse.Namespace) -> int:
    init_db()
    rows = get_top_unresolved_terms(limit=args.limit, min_hits=args.min_hits)
    if not rows:
        print(f"[triage] No unresolved terms meeting k-anonymity threshold (min_hits={args.min_hits}).")
        return 0

    rxcui_map = _rxcui_to_existing_inn()
    buckets: dict[str, list[dict[str, Any]]] = {
        "already_resolved": [],
        "alias_gap": [],
        "combo_gap": [],
        "net_new_inn": [],
        "discarded_unverified": [],
    }
    pruned_terms: list[str] = []

    init_http_client()
    sem = asyncio.Semaphore(4)
    try:
        async def _inspect(row: dict[str, Any]) -> None:
            term = row["term"]
            hits = row["hits"]
            hit_d, _ = find_local_drug(term)
            hit_c = find_local_combo(term)
            if hit_d is not None or hit_c is not None:
                buckets["already_resolved"].append({"term": term, "hits": hits})
                pruned_terms.append(term)
                return
            if args.offline:
                buckets["discarded_unverified"].append({"term": term, "hits": hits, "reason": "offline"})
                return
            async with sem:
                ingredients, _ = await lookup_ingredients_by_name(term, use_live=True)
            if not ingredients:
                buckets["discarded_unverified"].append({"term": term, "hits": hits})
                return
            if len(ingredients) >= 2:
                resolved_inns = [rxcui_map.get(str(ing.get("rxcui") or "")) for ing in ingredients]
                if all(resolved_inns):
                    buckets["combo_gap"].append(
                        {"term": term, "hits": hits, "ingredients_en": resolved_inns}
                    )
                    return
                buckets["net_new_inn"].append(
                    {"term": term, "hits": hits, "ingredients": ingredients, "note": "multi_ingredient_with_missing_inn"}
                )
                return
            first = ingredients[0]
            cid = str(first.get("rxcui") or "")
            if cid and cid in rxcui_map:
                buckets["alias_gap"].append(
                    {"term": term, "hits": hits, "target_inn_en": rxcui_map[cid], "rxcui": cid}
                )
            else:
                buckets["net_new_inn"].append(
                    {
                        "term": term,
                        "hits": hits,
                        "inn_en": first.get("inn_en"),
                        "rxcui": cid or None,
                        "atc_code": first.get("atc_code"),
                    }
                )

        await asyncio.gather(*(_inspect(r) for r in rows))
    finally:
        await close_http_client()

    if args.prune_resolved and pruned_terms:
        with _connect() as conn:
            conn.executemany("DELETE FROM unresolved_term_counts WHERE term_norm = ?", [(t,) for t in pruned_terms])
            conn.commit()
        print(f"[triage] Pruned {len(pruned_terms)} already-resolved terms from unresolved_term_counts.")

    out_path = Path(args.out)
    out_path.write_text(json.dumps(buckets, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"[triage] Wrote {out_path} -> net_new_inn={len(buckets['net_new_inn'])}, "
        f"alias_gap={len(buckets['alias_gap'])}, combo_gap={len(buckets['combo_gap'])}, "
        f"already_resolved={len(buckets['already_resolved'])}, discarded={len(buckets['discarded_unverified'])}"
    )
    return 0


# ---------------------------------------------------------------------------
# 2. SCAFFOLD (Batch CSV/JSON/Triage + RxNorm + CIMA-by-ATC + OpenFDA + CPIC)
# ---------------------------------------------------------------------------


def _load_candidates_for_scaffold(args: argparse.Namespace) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    if args.inns:
        for t in args.inns.split(","):
            if t.strip():
                candidates.append({"inn_en": t.strip().lower()})
    if args.file:
        fpath = Path(args.file)
        if fpath.suffix.lower() == ".json":
            raw = json.loads(fpath.read_text(encoding="utf-8"))
            for item in raw:
                if isinstance(item, str):
                    candidates.append({"inn_en": item.strip().lower()})
                elif isinstance(item, dict) and item.get("inn_en"):
                    candidates.append({k: str(v).strip() for k, v in item.items() if v is not None})
        else:
            with fpath.open("r", encoding="utf-8-sig", newline="") as fh:
                for row in csv.DictReader(fh):
                    inn = (row.get("inn_en") or "").strip().lower()
                    if inn:
                        candidates.append({k: (v or "").strip() for k, v in row.items()})
    if args.from_triage:
        raw = json.loads(Path(args.from_triage).read_text(encoding="utf-8"))
        for item in raw.get("net_new_inn") or []:
            inn = (item.get("inn_en") or item.get("term") or "").strip().lower()
            if inn:
                candidates.append({"inn_en": inn})
    # Deduplicate preserving order
    seen: set[str] = set()
    uniq: list[dict[str, str]] = []
    for c in candidates:
        inn = c["inn_en"].strip().lower()
        if inn and inn not in seen:
            seen.add(inn)
            c["inn_en"] = inn
            uniq.append(c)
    return uniq


async def _cmd_scaffold(args: argparse.Namespace) -> int:
    candidates = _load_candidates_for_scaffold(args)
    if not candidates:
        print("[scaffold] Provide --inns, --file (CSV/JSON), or --from-triage.", file=sys.stderr)
        return 1

    wave_dir = WAVES_DIR / args.wave_id
    wave_dir.mkdir(parents=True, exist_ok=True)
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    drugs_draft: list[dict[str, Any]] = []
    dossier_records: list[dict[str, Any]] = []
    existing_rxcuis = _rxcui_to_existing_inn()

    init_http_client()
    sem = asyncio.Semaphore(4)
    try:
        async def _enrich_one(cand: dict[str, str]) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
            inn = cand["inn_en"]
            existing, _ = find_local_drug(inn)
            if existing is not None and existing.inn_en == inn:
                print(f"  [skip] '{inn}' already exists as '{existing.inn_en}'")
                return None, None

            rxcui: str | None = cand.get("rxcui") or None
            atc: str | None = cand.get("atc_code") or None
            cima: dict[str, Any] | None = None
            openfda: dict[str, Any] | None = None
            cpic_pairs: list[dict[str, Any]] = []

            if not args.offline:
                async with sem:
                    if not rxcui or not atc:
                        ings, _ = await lookup_ingredients_by_name(inn, use_live=True)
                        if ings:
                            rxcui = rxcui or ings[0].get("rxcui")
                            atc = atc or ings[0].get("atc_code")
                    if rxcui and str(rxcui) in existing_rxcuis:
                        print(f"  [warn] '{inn}' RxCUI {rxcui} already owned by '{existing_rxcuis[str(rxcui)]}' -> alias_gap!")
                        return None, None
                    cima_res, fda_res, cpic_res = await asyncio.gather(
                        fetch_cima_batch_metadata_by_atc(atc_code=atc, inn_es_hint=cand.get("inn_es_hint"), use_live=True),
                        fetch_openfda_curation_dossier(inn, use_live=True),
                        fetch_cpic_pairs(inn, rxcui=rxcui, use_live=True),
                    )
                    cima = cima_res[0]
                    openfda = fda_res[0]
                    cpic_pairs = cpic_res[0]

            tier = (cand.get("tier") or "").upper() or _auto_classify_tier(atc, cima, openfda, cpic_pairs)
            inn_es = (
                cand.get("inn_es_hint")
                or (cima.get("inn_es_official") if cima else None)
                or inn.capitalize()
            )
            display_pt = _guess_dcb_pt(inn, inn_es)

            aliases: list[str] = []
            for raw_a in (
                inn,
                inn_es.lower(),
                *(cand.get("brands_latam_hint", "").split("|") if cand.get("brands_latam_hint") else ()),
                *((cima or {}).get("brand_examples") or ()),
                *((openfda or {}).get("us_brands") or ()),
            ):
                tok = raw_a.strip().lower()
                if tok and tok not in aliases:
                    aliases.append(tok)

            draft_entry: dict[str, Any] = {
                "inn_en": inn,
                "inn_es": inn_es,
                "display_en": inn.title(),
                "display_pt": display_pt,
                "rxcui": rxcui,
                "atc_code": atc or "TODO_ATC7",
                "therapeutic_class_es": f"TODO_CLASE_TERAPEUTICA (Nivel {tier} · síntesis Clean-Room)",
                "product_category": "medication",
                "aliases": aliases[:12],
                "red_flag_symptoms_es": ["TODO_SINTOMAS_ALARMA"],
                "common_effects_es": ["TODO_EFECTOS_FRECUENTES"],
                "practical_tips_es": ["TODO_CONSEJO_PRACTICO"],
                "review_status": "needs_md_review",
            }
            if tier in ("A", "B"):
                draft_entry["transversal_meta"] = {
                    "patient_role_es": "TODO_ROL_PACIENTE",
                    "default_indications": [],
                    "discontinuation_class": "md_guided_pause_possible",
                    "discontinuation_note_es": "No suspendas ni cambies la dosis sin consultarlo con tu médico o farmacéutico.",
                    "preferred_slot": "with_breakfast",
                    "food_relation": "either",
                    "do_not_crush": bool(cima and cima.get("do_not_crush_hint")),
                }
            if tier == "A":
                draft_entry["posology_tier1"] = {
                    "canonical_unit": "mg",
                    "allowed_units": ["mg"],
                    "default_frequency_code": "q24h_am",
                    "allowed_frequencies": ["q24h_am", "q12h"],
                    "official_source": "FDA SPL §2 · AEMPS CIMA §4.2",
                    "official_reference_url_key": "AEMPS" if cima else "FDA",
                    "license_class": "risp_public_smpc",
                    "verbatim_text_allowed": False,
                    "last_reviewed_iso": today_iso,
                }

            dossier = {
                "inn_en": inn,
                "inn_es": inn_es,
                "auto_tier": tier,
                "rxcui": rxcui,
                "atc_code": atc,
                "cima": cima,
                "openfda": openfda,
                "cpic_pairs": [
                    {
                        "gene": p.get("genesymbol"),
                        "level": p.get("cpiclevel"),
                        "guideline_name": p.get("guideline_name"),
                        "guideline_url": p.get("guideline_url"),
                    }
                    for p in cpic_pairs
                ],
            }
            print(
                f"  [scaffold] {inn} [Tier {tier}]: rxcui={rxcui}, atc={atc}, "
                f"boxed={bool(openfda and openfda.get('boxed_warning_present'))}, "
                f"cyp={len((openfda or {}).get('cyp_mentions') or [])}, cpic={len(cpic_pairs)}"
            )
            return draft_entry, dossier

        results = await asyncio.gather(*(_enrich_one(c) for c in candidates))
        for entry, dossier in results:
            if entry is not None:
                drugs_draft.append(entry)
            if dossier is not None:
                dossier_records.append(dossier)
    finally:
        await close_http_client()

    manifest = {
        "wave_id": args.wave_id,
        "app_version": args.version,
        "reviewed_iso": today_iso,
        "license_attestation": "clean_room_commercial_no_samd_zero_phi",
        "status": "needs_md_review",
        "summary_es": f"Borrador generado por wave_cli para {len(drugs_draft)} activos nuevos (pendiente de revisión médica).",
    }
    (wave_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (wave_dir / "drugs.json").write_text(json.dumps(drugs_draft, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (wave_dir / "_dossier_review.json").write_text(
        json.dumps(dossier_records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for empty_name in ("combos.json", "ddis.json", "upgrades.json"):
        p = wave_dir / empty_name
        if not p.exists():
            p.write_text("[]\n", encoding="utf-8")
    print(f"[scaffold] Created draft wave pack ({len(drugs_draft)} drugs + _dossier_review.json) -> {wave_dir}")
    return 0


# ---------------------------------------------------------------------------
# 3. SUGGEST-DDIS (4 deterministic candidate engines -> _ddi_candidates.json)
# ---------------------------------------------------------------------------


def _cmd_suggest_ddis(args: argparse.Namespace) -> int:
    wave_dir = WAVES_DIR / args.wave_id
    if not (wave_dir / "manifest.json").exists():
        print(f"[suggest-ddis] Wave not found: {wave_dir}", file=sys.stderr)
        return 1

    draft_drugs = [WaveDrugSpec.model_validate(x) for x in json.loads((wave_dir / "drugs.json").read_text(encoding="utf-8"))]
    draft_ddis = [WaveDdiSpec.model_validate(x) for x in json.loads((wave_dir / "ddis.json").read_text(encoding="utf-8"))]
    dossier_path = wave_dir / "_dossier_review.json"
    dossier_by_inn: dict[str, dict[str, Any]] = {}
    if dossier_path.exists():
        for rec in json.loads(dossier_path.read_text(encoding="utf-8")):
            if isinstance(rec, dict) and rec.get("inn_en"):
                dossier_by_inn[rec["inn_en"].lower()] = rec

    already_curated = set(CURATED_DDI_MAP.keys()) | {_pair_key(d.drug_a, d.drug_b) for d in draft_ddis}

    # Combine existing + wave roles/tags so intra-wave pairs are also caught
    all_enzymes: dict[str, list[tuple[str, str, str]]] = {
        inn: [(r.enzyme.upper(), r.role, r.strength) for r in roles]
        for inn, roles in ENZYME_ROLES_BY_DRUG.items()
    }
    all_pd_tags: dict[str, set[str]] = {inn: set(tags) for inn, tags in PD_RISK_TAGS.items()}
    for d in draft_drugs:
        inn = d.inn_en.lower()
        all_enzymes[inn] = [(r.enzyme.upper(), r.role, r.strength) for r in d.enzyme_roles]
        all_pd_tags[inn] = set(d.pd_risk_tags)

    all_known_inns = set(DRUG_BY_INN_EN.keys()) | {d.inn_en.lower() for d in draft_drugs}
    candidates: dict[tuple[str, str], dict[str, Any]] = {}

    def _add_cand(a: str, b: str, priority: str, engine: str, reason: str) -> None:
        if a == b:
            return
        pk = _pair_key(a, b)
        if pk in already_curated:
            return
        rank = {"P0_MANDATORY": 0, "P0_CONTRAINDICATED_OR_CAP": 0, "P1_MAJOR_PK_OR_SPL": 1, "P2_MODERATE_PD_OR_SPACING": 2}
        prev = candidates.get(pk)
        if prev is None:
            candidates[pk] = {
                "drug_a": pk[0],
                "drug_b": pk[1],
                "priority": priority,
                "engines": [engine],
                "reasons": [reason],
            }
        else:
            if rank.get(priority, 9) < rank.get(prev["priority"], 9):
                prev["priority"] = priority
            if engine not in prev["engines"]:
                prev["engines"].append(engine)
            if reason not in prev["reasons"]:
                prev["reasons"].append(reason)

    # Engine 1: PK CYP / Transporter graph (strong/moderate perp x sensitive/major sub, both directions)
    perps_by_enz: dict[str, list[tuple[str, str, str]]] = {}
    subs_by_enz: dict[str, list[tuple[str, str]]] = {}
    for inn, roles in all_enzymes.items():
        for enz, role, strength in roles:
            if role in ("inhibitor", "inducer") and strength in ("strong", "moderate"):
                perps_by_enz.setdefault(enz, []).append((inn, role, strength))
            elif role == "substrate" and strength in ("sensitive", "major"):
                subs_by_enz.setdefault(enz, []).append((inn, strength))

    for d in draft_drugs:
        inn = d.inn_en.lower()
        for enz, role, strength in all_enzymes.get(inn, []):
            if role == "substrate" and strength in ("sensitive", "major"):
                for perp, p_role, p_str in perps_by_enz.get(enz, []):
                    prio = "P1_MAJOR_PK_OR_SPL" if p_str == "strong" else "P2_MODERATE_PD_OR_SPACING"
                    _add_cand(inn, perp, prio, "pk_graph", f"{perp} ({p_str} {enz} {p_role}) x {inn} ({strength} substrate)")
            elif role in ("inhibitor", "inducer") and strength in ("strong", "moderate"):
                for sub, s_str in subs_by_enz.get(enz, []):
                    prio = "P1_MAJOR_PK_OR_SPL" if (strength == "strong" and s_str == "sensitive") else "P2_MODERATE_PD_OR_SPACING"
                    _add_cand(inn, sub, prio, "pk_graph", f"{inn} ({strength} {enz} {role}) x {sub} ({s_str} substrate)")

    # Engine 2: High-risk PD contraindication / synergy pairs
    pd_critical_pairs = [
        ("qt_prolongation", "qt_prolongation", "P1_MAJOR_PK_OR_SPL", "Additive QTc / TdP risk"),
        ("serotonergic", "maoi", "P0_CONTRAINDICATED_OR_CAP", "Serotonin syndrome (MAOI + serotonergic)"),
        ("anticoagulant", "nsaid", "P1_MAJOR_PK_OR_SPL", "Major bleeding (anticoagulant + NSAID)"),
        ("nitrate", "pde5_inhibitor", "P0_CONTRAINDICATED_OR_CAP", "Severe hypotension (nitrate + PDE5i)"),
        ("nonselective_beta_blocker", "beta2_agonist", "P1_MAJOR_PK_OR_SPL", "Bronchospasm antagonism"),
        ("opioid", "benzo", "P1_MAJOR_PK_OR_SPL", "Respiratory depression (opioid + benzo)"),
    ]
    for d in draft_drugs:
        inn = d.inn_en.lower()
        tags = all_pd_tags.get(inn, set())
        for t1, t2, prio, desc in pd_critical_pairs:
            if t1 in tags:
                for other, otags in all_pd_tags.items():
                    if other != inn and t2 in otags:
                        _add_cand(inn, other, prio, "pd_matrix", desc)
            if t2 in tags and t1 != t2:
                for other, otags in all_pd_tags.items():
                    if other != inn and t1 in otags:
                        _add_cand(inn, other, prio, "pd_matrix", desc)

    # Engine 3: OpenFDA SPL §7 scan against all known INNs
    for d in draft_drugs:
        inn = d.inn_en.lower()
        spl_text = ((dossier_by_inn.get(inn) or {}).get("openfda") or {}).get("drug_interactions_full") or ""
        if not spl_text:
            continue
        low_spl = spl_text.lower()
        has_critical_word = bool(_SPL_CRITICAL_ACTION_RE.search(spl_text))
        for other in all_known_inns:
            if other == inn or len(other) < 5:
                continue
            if re.search(rf"\b{re.escape(other)}\b", low_spl):
                prio = "P1_MAJOR_PK_OR_SPL" if has_critical_word else "P2_MODERATE_PD_OR_SPACING"
                _add_cand(inn, other, prio, "openfda_spl_sec7", f"Explicitly mentioned in {inn} FDA SPL §7")

    # Engine 4: Mandatory Posology Tier-1 ddi_dose_caps symmetry check (Pre-Gate 5)
    for d in draft_drugs:
        if d.posology_tier1:
            for cap in d.posology_tier1.ddi_dose_caps:
                _add_cand(
                    d.inn_en.lower(),
                    cap.perpetrator_inn_en.lower(),
                    "P0_MANDATORY",
                    "posology_cap_symmetry",
                    f"Mandatory Gate-5 symmetry for posology cap ({cap.max_daily_dose} {cap.unit})",
                )

    ordered = sorted(
        candidates.values(),
        key=lambda x: (
            {"P0_MANDATORY": 0, "P0_CONTRAINDICATED_OR_CAP": 1, "P1_MAJOR_PK_OR_SPL": 2, "P2_MODERATE_PD_OR_SPACING": 3}.get(
                x["priority"], 9
            ),
            -len(x["engines"]),
            x["drug_a"],
            x["drug_b"],
        ),
    )
    out_path = wave_dir / "_ddi_candidates.json"
    out_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    p0 = sum(1 for x in ordered if x["priority"].startswith("P0"))
    p1 = sum(1 for x in ordered if x["priority"].startswith("P1"))
    p2 = sum(1 for x in ordered if x["priority"].startswith("P2"))
    print(f"[suggest-ddis] Wrote {out_path} -> total={len(ordered)} (P0={p0}, P1={p1}, P2={p2})")
    return 0


# ---------------------------------------------------------------------------
# 4. LINT-WAVE (Pre-flight validator on drafts: anti-TODO, LASA, EN/PT, Gates)
# ---------------------------------------------------------------------------


def _run_lint_wave(wave_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    manifest_path = wave_dir / "manifest.json"
    if not manifest_path.exists():
        return [f"Missing {manifest_path}"], warnings

    manifest = WaveManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    raw_texts: list[tuple[str, str]] = []
    for fname in ("manifest.json", "drugs.json", "combos.json", "ddis.json", "upgrades.json"):
        p = wave_dir / fname
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            raw_texts.append((fname, txt))
            if "TODO_" in txt:
                errors.append(f"{fname}: contains unresolved TODO_ placeholder(s)")
            cr_hits = sorted({m.group(0) for m in RESTRICTED_COMMERCIAL_NC_RE.finditer(txt)})
            if cr_hits:
                errors.append(f"{fname}: Gate 1 Clean-Room restricted term(s): {cr_hits}")
            samd_hits = sorted({m.group(0) for m in NOSAMD_IMPERATIVE_RE.finditer(txt)})
            if samd_hits:
                errors.append(f"{fname}: Gate 2 No-SaMD imperative wording: {samd_hits}")

    drugs = [WaveDrugSpec.model_validate(x) for x in json.loads((wave_dir / "drugs.json").read_text(encoding="utf-8"))]
    combos = [WaveComboSpec.model_validate(x) for x in json.loads((wave_dir / "combos.json").read_text(encoding="utf-8"))]
    ddis = [WaveDdiSpec.model_validate(x) for x in json.loads((wave_dir / "ddis.json").read_text(encoding="utf-8"))]
    upgrades = [WaveUpgradeSpec.model_validate(x) for x in json.loads((wave_dir / "upgrades.json").read_text(encoding="utf-8"))]

    # Track removed aliases from upgrades so replaced aliases don't trigger false collision errors
    removed_aliases: set[str] = {
        normalize_text(a) for u in upgrades for a in u.remove_aliases if normalize_text(a)
    }

    existing_rxcuis = _rxcui_to_existing_inn()
    wave_inns: set[str] = set()
    wave_rxcuis: dict[str, str] = {}
    all_inns_after = set(DRUG_BY_INN_EN.keys()) | {d.inn_en.lower() for d in drugs}

    for d in drugs:
        inn = d.inn_en.lower()
        if inn in wave_inns:
            errors.append(f"drugs.json: duplicate inn_en '{inn}'")
        wave_inns.add(inn)
        if d.rxcui:
            cid = str(d.rxcui)
            if cid in existing_rxcuis and existing_rxcuis[cid] != inn:
                errors.append(f"drugs.json: RxCUI {cid} on '{inn}' collides with existing '{existing_rxcuis[cid]}'")
            if cid in wave_rxcuis:
                errors.append(f"drugs.json: RxCUI {cid} duplicated between '{wave_rxcuis[cid]}' and '{inn}'")
            wave_rxcuis[cid] = inn
        if not WHO_ATC_RE.match(d.atc_code):
            errors.append(f"drugs.json: invalid WHO ATC '{d.atc_code}' on '{inn}'")
        if not d.display_pt.strip():
            errors.append(f"drugs.json: missing display_pt on '{inn}'")
        elif d.display_pt.strip().lower() == inn and _PT_ENGLISH_LEAK_RE.search(inn):
            warnings.append(f"drugs.json: display_pt='{d.display_pt}' matches English INN '{inn}' (check DCB Portuguese spelling)")

        # Alias collision & LASA detector
        denylist = _LASA_SILENT_DENYLIST | {normalize_text(t) for t in d.lasa_denylist_tokens}
        for tok in (inn, d.inn_es, *d.aliases):
            nt = normalize_text(tok)
            if not nt:
                continue
            if nt in DRUG_BY_ALIAS and DRUG_BY_ALIAS[nt].inn_en != inn and nt not in removed_aliases:
                errors.append(f"drugs.json: alias '{tok}' on '{inn}' collides with existing drug '{DRUG_BY_ALIAS[nt].inn_en}'")
            if nt in COMBO_BY_ALIAS and nt not in removed_aliases:
                warnings.append(f"drugs.json: alias '{tok}' on '{inn}' also exists in COMBO_BY_ALIAS")
            if nt in COUNTRY_SCOPED_BRANDS:
                warnings.append(f"drugs.json: alias '{tok}' on '{inn}' is in COUNTRY_SCOPED_BRANDS")
            # LASA phonetic + Levenshtein<=1 check on single tokens >=6 chars
            if " " not in nt and len(nt) >= 6 and nt not in denylist:
                phon_hits = [e.inn_en for e in DRUG_BY_PHONETIC.get(_phonetic_es(nt), []) if e.inn_en != inn]
                if phon_hits:
                    warnings.append(f"LASA phonetic near-match: '{tok}' ({inn}) ~ {phon_hits[:3]} -> consider lasa_denylist_tokens")
                for alias_key, other_entry in DRUG_BY_ALIAS.items():
                    if other_entry.inn_en == inn or " " in alias_key or len(alias_key) < 6 or alias_key[:2] != nt[:2]:
                        continue
                    if _levenshtein_bounded(nt, alias_key, 1) == 1:
                        warnings.append(
                            f"LASA dist=1 near-match: '{tok}' ({inn}) vs '{alias_key}' ({other_entry.inn_en}) -> add to lasa_denylist_tokens"
                        )
                        break

        # Posology bounds + symmetry preview
        if d.posology_tier1:
            p = d.posology_tier1
            if p.canonical_unit not in p.allowed_units:
                errors.append(f"drugs.json ({inn}): canonical_unit '{p.canonical_unit}' not in allowed_units")
            if p.default_frequency_code not in p.allowed_frequencies:
                errors.append(f"drugs.json ({inn}): default_frequency_code not in allowed_frequencies")
            if p.default_frequency_code in p.forbidden_frequencies:
                errors.append(f"drugs.json ({inn}): default_frequency_code is forbidden")
            draft_ddi_keys = set(CURATED_DDI_MAP.keys()) | {_pair_key(x.drug_a, x.drug_b) for x in ddis}
            for cap in p.ddi_dose_caps:
                perp = cap.perpetrator_inn_en.lower()
                if perp not in all_inns_after:
                    errors.append(f"drugs.json ({inn}): ddi_dose_cap perpetrator '{perp}' unknown")
                elif _pair_key(inn, perp) not in draft_ddi_keys:
                    errors.append(f"drugs.json ({inn}): ddi_dose_cap vs '{perp}' missing symmetric pair in ddis.json (Gate 5)")

    existing_combo_alias_owners: dict[str, set[str]] = {}
    for ec in COMBO_CATALOG:
        for ea in ec.aliases:
            nea = normalize_text(ea)
            if nea:
                existing_combo_alias_owners.setdefault(nea, set()).add(ec.brand_display)

    seen_wave_combo_aliases: dict[str, str] = {}
    for c in combos:
        if len(c.ingredients_en) < 2:
            errors.append(f"combos.json: FDC '{c.brand_display}' must have >=2 ingredients")
        for ing in c.ingredients_en:
            if ing.lower() not in all_inns_after:
                errors.append(f"combos.json: FDC '{c.brand_display}' references unknown ingredient '{ing}'")
        for alias in c.aliases:
            na = normalize_text(alias)
            if na in DRUG_BY_ALIAS and na not in removed_aliases:
                errors.append(
                    f"combos.json: alias '{alias}' on '{c.brand_display}' collides with mono-drug '{DRUG_BY_ALIAS[na].inn_en}' (add remove_aliases in upgrades.json!)"
                )
            other_owners = existing_combo_alias_owners.get(na, set()) - {c.brand_display}
            if other_owners:
                errors.append(
                    f"combos.json: alias '{alias}' on '{c.brand_display}' collides with existing combo(s) {sorted(other_owners)}"
                )
            if na in seen_wave_combo_aliases and seen_wave_combo_aliases[na] != c.brand_display:
                errors.append(
                    f"combos.json: alias '{alias}' duplicated inside wave between '{seen_wave_combo_aliases[na]}' and '{c.brand_display}'"
                )
            if na:
                seen_wave_combo_aliases[na] = c.brand_display

    for ddi in ddis:
        if ddi.drug_a.lower() not in all_inns_after or ddi.drug_b.lower() not in all_inns_after:
            errors.append(f"ddis.json: orphan INN in pair ({ddi.drug_a}, {ddi.drug_b})")

    _ = manifest
    return errors, warnings


def _cmd_lint_wave(args: argparse.Namespace) -> int:
    wave_dir = WAVES_DIR / args.wave_id
    errors, warnings = _run_lint_wave(wave_dir)
    for w in warnings:
        print(f"  [WARN] {w}")
    for e in errors:
        print(f"  [ERR ] {e}")
    print(f"[lint-wave] {args.wave_id}: {len(errors)} error(s), {len(warnings)} warning(s)")
    return 1 if errors else 0


# ---------------------------------------------------------------------------
# 5. PROMOTE (Checklist + Controlled MD Sign-off -> approved + validate + build)
# ---------------------------------------------------------------------------


def _cmd_promote(args: argparse.Namespace) -> int:
    wave_dir = WAVES_DIR / args.wave_id
    errors, warnings = _run_lint_wave(wave_dir)
    if errors:
        for e in errors:
            print(f"  [ERR ] {e}")
        print(f"[promote] Refusing promotion of {args.wave_id}: fix {len(errors)} lint error(s) first.", file=sys.stderr)
        return 1

    drugs = [WaveDrugSpec.model_validate(x) for x in json.loads((wave_dir / "drugs.json").read_text(encoding="utf-8"))]
    combos = [WaveComboSpec.model_validate(x) for x in json.loads((wave_dir / "combos.json").read_text(encoding="utf-8"))]
    ddis = [WaveDdiSpec.model_validate(x) for x in json.loads((wave_dir / "ddis.json").read_text(encoding="utf-8"))]
    upgrades = [WaveUpgradeSpec.model_validate(x) for x in json.loads((wave_dir / "upgrades.json").read_text(encoding="utf-8"))]

    # Emit clinical review checklist grouped by Tier
    lines = [
        f"# Clinical Sign-Off Checklist — `{args.wave_id}`",
        "",
        f"- **Drugs:** {len(drugs)} · **FDC Combos:** {len(combos)} · **DDIs:** {len(ddis)} · **Upgrades:** {len(upgrades)} · **Lint warnings:** {len(warnings)}",
        "",
        "## 1. Tier-1 Posology & High-Risk Drugs (1-by-1 Review)",
    ]
    for d in drugs:
        if d.posology_tier1 is not None or d.enzyme_roles or d.vaccine_immunosuppressant or d.vaccine_biologic_immuno:
            lines.append(
                f"- [ ] **{d.inn_es}** (`{d.inn_en}`, ATC `{d.atc_code}`, RxCUI `{d.rxcui}`) — "
                f"[DailyMed](https://dailymed.nlm.nih.gov/dailymed/search.cfm?labeltype=all&query={d.inn_en.replace(' ', '+')}) · "
                f"[AEMPS CIMA](https://cima.aemps.es/cima/publico/lista.html?texto={d.inn_es.split('(')[0].strip().replace(' ', '+')})"
            )
    lines.extend(["", "## 2. Major DDIs Added"])
    for ddi in ddis:
        if ddi.severity == "major":
            lines.append(f"- [ ] **{ddi.drug_a} + {ddi.drug_b}** (`{ddi.mechanism_type}`): {ddi.title_es} _(Source: {ddi.source})_")
    lines.extend(["", "## 3. FDC Combos & Alias Upgrades"])
    for c in combos:
        lines.append(f"- [ ] **{c.brand_display}** -> `{', '.join(c.ingredients_en)}`")
    for u in upgrades:
        lines.append(f"- [ ] Upgrade `{u.inn_en}` (+{len(u.add_aliases)} / -{len(u.remove_aliases)} aliases)")

    checklist_path = wave_dir / "_review_checklist.md"
    checklist_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[promote] Generated {checklist_path}")

    if not args.confirm_md_signoff:
        print("[promote] Dry-run complete. Re-run with --confirm-md-signoff after clinician review to approve.")
        return 0

    review_iso = args.date or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    manifest_raw = json.loads((wave_dir / "manifest.json").read_text(encoding="utf-8"))
    manifest_raw["status"] = "approved"
    manifest_raw["reviewed_iso"] = review_iso
    (wave_dir / "manifest.json").write_text(json.dumps(manifest_raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    for fname in ("drugs.json", "combos.json", "ddis.json", "upgrades.json"):
        p = wave_dir / fname
        items = json.loads(p.read_text(encoding="utf-8"))
        for item in items:
            if isinstance(item, dict):
                item["review_status"] = "approved"
                if "last_reviewed_iso" in item:
                    item["last_reviewed_iso"] = review_iso
                if isinstance(item.get("posology_tier1"), dict):
                    item["posology_tier1"]["last_reviewed_iso"] = review_iso
        p.write_text(json.dumps(items, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[promote] Approved {args.wave_id} ({review_iso}). Running 6 CI Governance Gates & build-artifacts...")
    rc_val = _cmd_validate(args)
    if rc_val != 0:
        return rc_val
    return _cmd_build_artifacts(args)


# ---------------------------------------------------------------------------
# 6. VALIDATE / BUILD-ARTIFACTS / SYNC-CUBE
# ---------------------------------------------------------------------------


def _cmd_validate(_args: argparse.Namespace) -> int:
    cmd = [sys.executable, "-m", "pytest", "-q", "tests/test_governance_ci_gates.py"]
    res = subprocess.run(cmd, cwd=str(BACKEND_DIR))
    return int(res.returncode)


def _cmd_build_artifacts(_args: argparse.Namespace) -> int:
    for script_name in ("export_seo_catalog.py", "export_local_lexicon.py"):
        script = BACKEND_DIR / "scripts" / script_name
        res = subprocess.run([sys.executable, str(script)], cwd=str(REPO_ROOT))
        if int(res.returncode) != 0:
            return int(res.returncode)
    return 0


def _cmd_sync_cube(_args: argparse.Namespace) -> int:
    script = BACKEND_DIR / "scripts" / "refresh_knowledge_cube.py"
    res = subprocess.run([sys.executable, str(script), "--all", "--missing-only"], cwd=str(BACKEND_DIR))
    return int(res.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(description="Concomitant Pascal Wave Factory CLI (Clean-Room v2.11.2).")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_tr = sub.add_parser("triage", help="Triage 0%%-PHI unresolved demand queue (k>=3)")
    p_tr.add_argument("--limit", type=int, default=40)
    p_tr.add_argument("--min-hits", type=int, default=3)
    p_tr.add_argument("--offline", action="store_true")
    p_tr.add_argument("--prune-resolved", action="store_true")
    p_tr.add_argument("--out", default=str(BACKEND_DIR / "wave_backlog.json"))

    p_sc = sub.add_parser("scaffold", help="Batch-generate declarative JSON wave draft from public APIs")
    p_sc.add_argument("--wave-id", required=True, help="e.g. wave_04_v2120")
    p_sc.add_argument("--version", required=True, help="e.g. 2.12.0")
    p_sc.add_argument("--inns", default="", help="Comma-separated canonical English INNs")
    p_sc.add_argument("--file", default="", help="Path to CSV or JSON candidates file")
    p_sc.add_argument("--from-triage", default="", help="Path to wave_backlog.json from triage")
    p_sc.add_argument("--offline", action="store_true")

    p_ddi = sub.add_parser("suggest-ddis", help="Generate prioritized DDI candidates across all 570+ INNs")
    p_ddi.add_argument("--wave-id", required=True)

    p_lint = sub.add_parser("lint-wave", help="Pre-flight lint (anti-TODO, LASA, EN/PT, Gates 1-5) on draft wave")
    p_lint.add_argument("--wave-id", required=True)

    p_pr = sub.add_parser("promote", help="Generate MD review checklist and optionally approve & build wave")
    p_pr.add_argument("--wave-id", required=True)
    p_pr.add_argument("--date", default="", help="Review ISO date YYYY-MM-DD")
    p_pr.add_argument("--confirm-md-signoff", action="store_true")

    sub.add_parser("validate", help="Run all 6 Governance & Clean-Room CI gates")
    sub.add_parser("build-artifacts", help="Regenerate seoCatalog.json and catalogMetrics.json")
    sub.add_parser("sync-cube", help="Incrementally populate SQLite Knowledge Cube for missing INNs")

    args = parser.parse_args()
    if args.cmd == "triage":
        return asyncio.run(_cmd_triage(args))
    if args.cmd == "scaffold":
        return asyncio.run(_cmd_scaffold(args))
    if args.cmd == "suggest-ddis":
        return _cmd_suggest_ddis(args)
    if args.cmd == "lint-wave":
        return _cmd_lint_wave(args)
    if args.cmd == "promote":
        return _cmd_promote(args)
    if args.cmd == "validate":
        return _cmd_validate(args)
    if args.cmd == "build-artifacts":
        return _cmd_build_artifacts(args)
    if args.cmd == "sync-cube":
        return _cmd_sync_cube(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
