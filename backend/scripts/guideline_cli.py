"""Concomitant Pascal Guideline Factory & Bidirectional Cube Feedback CLI (Fase G0 · v2.17.0).

Subcommands:
- `audit-orphans`   : Measures Cube medication guideline coverage by ATC-1 and prints top unmapped INNs.
- `audit-cube-gaps` : Bidirectional Guidelines -> Cube feedback audit (flags guideline INNs missing
                      from `DRUGS_CATALOG`, missing Tier-1 posology, missing curated DDIs, or missing
                      duplication comparative profiles).
- `lint-pack <dir>` : Strictly validates a declarative guideline pack against Pydantic schemas,
                      Clean-Room rules, No-SaMD rules, and canonical Cube INNs.
- `validate`        : Runs full end-to-end coherence audit across all loaded guidelines, labs, vaccines,
                      and 34-country health systems.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def _load_universe():
    from app.data.drugs_es import DRUG_CATALOG
    from app.data.guidelines_catalog import INTERNATIONAL_GUIDELINES, GUIDELINE_BY_ID, LOCAL_GUIDELINE_DELTAS
    from app.data.guideline_treatment_lines import DRUG_GUIDELINE_ROLES, DRUG_GUIDELINE_ROLES_MULTI, GUIDELINE_ENRICHMENT
    from app.data.guideline_exploratory_ebm import EXPLORATORY_ALTERNATIVES_BY_GUIDELINE
    from app.data.lab_reference_catalog import LAB_EXAMS_CATALOG, LAB_EXAM_BY_ID
    from app.data.pack_v280_posology_reference import POSOLOGY_CURATED_TIER1
    from app.data.ddi_curated import CURATED_DDI_MAP
    from app.data.conditions_es import INDICATION_CATALOG
    from app.data.country_health_systems import COUNTRY_HEALTH_SYSTEMS
    from app.engine.duplication_resolver import SAME_CLASS_DUPLICATION_RULES, _DRUG_COMPARATIVE_PROFILES

    meds = {d.inn_en.lower(): d for d in DRUG_CATALOG if getattr(d, "product_category", "medication") == "medication"}
    all_inns = {d.inn_en.lower(): d for d in DRUG_CATALOG}
    ddi_inns: set[str] = set()
    for a, b in CURATED_DDI_MAP.keys():
        ddi_inns.add(a.lower())
        ddi_inns.add(b.lower())

    return {
        "meds": meds,
        "all_inns": all_inns,
        "guidelines": INTERNATIONAL_GUIDELINES,
        "guideline_by_id": GUIDELINE_BY_ID,
        "local_deltas": LOCAL_GUIDELINE_DELTAS,
        "roles": DRUG_GUIDELINE_ROLES,
        "roles_multi": DRUG_GUIDELINE_ROLES_MULTI,
        "enrichment": GUIDELINE_ENRICHMENT,
        "ebm": EXPLORATORY_ALTERNATIVES_BY_GUIDELINE,
        "labs": LAB_EXAMS_CATALOG,
        "lab_by_id": LAB_EXAM_BY_ID,
        "posology": POSOLOGY_CURATED_TIER1,
        "ddi_inns": ddi_inns,
        "indications": INDICATION_CATALOG,
        "countries": COUNTRY_HEALTH_SYSTEMS,
        "dup_rules": SAME_CLASS_DUPLICATION_RULES,
        "comp_profiles": _DRUG_COMPARATIVE_PROFILES,
    }


def cmd_audit_orphans(args: argparse.Namespace) -> int:
    u = _load_universe()
    meds = u["meds"]
    roles = u["roles"]
    covered = set(roles.keys()) & set(meds.keys())
    total = len(meds)
    pct = (len(covered) / total * 100.0) if total else 0.0
    print(f"=== GUIDELINE COVERAGE AUDIT (v2.17.0+) ===")
    print(f"Guidelines loaded : {len(u['guidelines'])}")
    print(f"Dual-lens labs    : {len(u['labs'])}")
    print(f"34-country systems: {len(u['countries'])}")
    print(f"Medications mapped: {len(covered)} / {total} ({pct:.1f}%)")
    print(f"Multi-indication  : {sum(1 for v in u['roles_multi'].values() if len(v) >= 2)} INNs with >=2 roles")

    by_atc_tot: Counter[str] = Counter()
    by_atc_cov: Counter[str] = Counter()
    orphans_by_atc: dict[str, list[str]] = {}
    for inn, d in sorted(meds.items()):
        atc1 = (d.atc_code or "?")[0].upper()
        by_atc_tot[atc1] += 1
        if inn in covered:
            by_atc_cov[atc1] += 1
        else:
            orphans_by_atc.setdefault(atc1, []).append(inn)

    print("\nCoverage by ATC-1:")
    for atc1 in sorted(by_atc_tot.keys()):
        c = by_atc_cov[atc1]
        t = by_atc_tot[atc1]
        p = (c / t * 100.0) if t else 0.0
        sample = ", ".join(orphans_by_atc.get(atc1, [])[:6])
        print(f"  ATC {atc1}: {c:3d}/{t:3d} ({p:5.1f}%) | sample orphans: {sample}")
    return 0


def cmd_audit_cube_gaps(args: argparse.Namespace) -> int:
    u = _load_universe()
    all_inns = u["all_inns"]
    posology = u["posology"]
    ddi_inns = u["ddi_inns"]
    comp_profiles = u["comp_profiles"]

    referenced_inns: set[str] = set(u["roles"].keys())
    for g in u["guidelines"]:
        referenced_inns.update(x.lower() for x in g.trigger_drug_inns)
    for opts in u["ebm"].values():
        for opt in opts:
            referenced_inns.update(x.lower() for x in opt.example_inns_en)

    missing_from_cube = sorted(x for x in referenced_inns if x not in all_inns)
    missing_posology = sorted(
        x for x in referenced_inns
        if x in all_inns and getattr(all_inns[x], "product_category", "medication") == "medication" and x not in posology
    )
    missing_ddi = sorted(
        x for x in referenced_inns
        if x in all_inns and getattr(all_inns[x], "product_category", "medication") == "medication" and x not in ddi_inns
    )
    unprofiled_dup_classes: list[str] = []
    for rule in u["dup_rules"]:
        if not any(m in comp_profiles for m in rule.members_en):
            unprofiled_dup_classes.append(rule.class_id)

    print("=== BIDIRECTIONAL GUIDELINES -> CUBE GAP REPORT ===")
    print(f"Total guideline-referenced INNs  : {len(referenced_inns)}")
    print(f"Missing from DRUGS_CATALOG       : {len(missing_from_cube)} -> {missing_from_cube[:15]}")
    print(f"Referenced meds without Tier-1   : {len(missing_posology)} -> {missing_posology[:20]}")
    print(f"Referenced meds with 0 DDI rows  : {len(missing_ddi)} -> {missing_ddi[:25]}")
    print(f"Duplication classes w/ 0 profiles: {len(unprofiled_dup_classes)} -> {unprofiled_dup_classes}")
    print(f"Comparative profiles loaded      : {len(comp_profiles)}")
    return 1 if missing_from_cube else 0


def cmd_lint_pack(args: argparse.Namespace) -> int:
    from app.data.guideline_registry import (
        GuidelinePackManifest,
        PackComparativeProfileSpec,
        PackDrugRoleSpec,
        PackExploratoryOptionSpec,
        PackGuidelineSpec,
        PackGuidelineUpgradeSpec,
        PackLabExamSpec,
        PackLabTriggerUpgradeSpec,
        PackLocalDeltaSpec,
    )

    pack_dir = Path(args.pack_dir).resolve()
    manifest_path = pack_dir / "manifest.json"
    if not manifest_path.exists():
        print(f"ERROR: manifest.json not found in {pack_dir}")
        return 1

    u = _load_universe()
    all_inns = u["all_inns"]
    indications = u["indications"]
    errors: list[str] = []

    manifest = GuidelinePackManifest.model_validate(json.loads(manifest_path.read_text(encoding="utf-8")))
    print(f"Linting pack: {manifest.pack_id} ({manifest.version}) status={manifest.status}")

    def _load(name: str):
        p = pack_dir / name
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    for raw in _load("guidelines.json") or []:
        g = PackGuidelineSpec.model_validate(raw)
        for inn in g.trigger_drug_inns:
            if inn.lower() not in all_inns:
                errors.append(f"guideline {g.guideline_id}: unknown trigger INN '{inn}'")
        for ind in g.trigger_indications:
            if ind not in indications:
                errors.append(f"guideline {g.guideline_id}: unknown indication '{ind}'")

    for raw in _load("upgrades.json") or []:
        upg = PackGuidelineUpgradeSpec.model_validate(raw)
        for inn in upg.add_trigger_drug_inns:
            if inn.lower() not in all_inns:
                errors.append(f"upgrade {upg.guideline_id}: unknown trigger INN '{inn}'")
        for ind in upg.add_trigger_indications:
            if ind not in indications:
                errors.append(f"upgrade {upg.guideline_id}: unknown indication '{ind}'")
        for lc, members in upg.add_line_members.items():
            for inn in members:
                if inn.lower() not in all_inns:
                    errors.append(f"upgrade {upg.guideline_id} line {lc}: unknown INN '{inn}'")

    for raw in _load("drug_roles.json") or []:
        r = PackDrugRoleSpec.model_validate(raw)
        for inn in r.inns:
            if inn.lower() not in all_inns:
                errors.append(f"drug_role {r.guideline_id}: unknown INN '{inn}'")

    for raw in _load("exploratory_ebm.json") or []:
        opt = PackExploratoryOptionSpec.model_validate(raw)
        for inn in opt.example_inns_en + opt.relevant_when_inns + opt.replaces_inns_en:
            if inn.lower() not in all_inns:
                errors.append(f"ebm {opt.option_id}: unknown INN '{inn}'")

    for raw in _load("local_deltas.json") or []:
        PackLocalDeltaSpec.model_validate(raw)

    labs_raw = _load("lab_exams.json")
    if isinstance(labs_raw, dict):
        for ex_r in labs_raw.get("exams", []):
            ex = PackLabExamSpec.model_validate(ex_r)
            for inn in ex.trigger_drug_inns:
                if inn.lower() not in all_inns:
                    errors.append(f"lab {ex.exam_id}: unknown INN '{inn}'")
        for up_r in labs_raw.get("upgrades", []):
            up = PackLabTriggerUpgradeSpec.model_validate(up_r)
            for inn in up.add_trigger_drug_inns:
                if inn.lower() not in all_inns:
                    errors.append(f"lab upgrade {up.exam_id}: unknown INN '{inn}'")
    elif isinstance(labs_raw, list):
        for ex_r in labs_raw:
            PackLabExamSpec.model_validate(ex_r)

    for raw in _load("comparative_profiles.json") or []:
        cp = PackComparativeProfileSpec.model_validate(raw)
        if cp.inn_en.lower() not in all_inns:
            errors.append(f"comparative_profile: unknown INN '{cp.inn_en}'")

    if errors:
        print(f"FAILED ({len(errors)} errors):")
        for e in errors[:40]:
            print(f"  - {e}")
        return 1
    print("OK: pack passed all schema and canonical Cube INN checks.")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    u = _load_universe()
    all_inns = u["all_inns"]
    lab_ids = set(u["lab_by_id"].keys())
    ind_ids = set(u["indications"].keys())
    errors: list[str] = []

    for g in u["guidelines"]:
        if g.verbatim_text_allowed is not False:
            errors.append(f"{g.guideline_id}: verbatim_text_allowed must be False")
        for inn in g.trigger_drug_inns:
            if inn.lower() not in all_inns:
                errors.append(f"{g.guideline_id}: trigger INN not in Cube -> {inn}")
        for ind in g.trigger_indications:
            if ind not in ind_ids:
                errors.append(f"{g.guideline_id}: trigger indication invalid -> {ind}")
        for ex_id in g.related_exam_ids:
            if ex_id not in lab_ids:
                errors.append(f"{g.guideline_id}: related_exam_id missing -> {ex_id}")
        enr = u["enrichment"].get(g.guideline_id)
        if enr is None:
            errors.append(f"{g.guideline_id}: missing GUIDELINE_ENRICHMENT")
        else:
            trig_set = {x.lower() for x in g.trigger_drug_inns}
            for tl in enr.treatment_lines:
                for inn in tl.member_inns:
                    if inn.lower() not in all_inns:
                        errors.append(f"{g.guideline_id} line {tl.line_code}: INN not in Cube -> {inn}")
                    if inn.lower() not in trig_set:
                        errors.append(f"{g.guideline_id} line {tl.line_code}: INN '{inn}' missing from trigger_drug_inns")

    for inn in u["roles"].keys():
        if inn.lower() not in all_inns:
            errors.append(f"DRUG_GUIDELINE_ROLES: unknown INN -> {inn}")

    for ex in u["labs"]:
        for inn in ex.trigger_drug_inns:
            if inn.lower() not in all_inns:
                errors.append(f"LAB {ex.exam_id}: trigger INN not in Cube -> {inn}")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} errors):")
        for e in errors[:50]:
            print(f"  - {e}")
        return 1

    print(
        f"VALIDATION PASSED: {len(u['guidelines'])} guidelines, {len(u['roles'])} mapped INNs, "
        f"{len(u['labs'])} dual-lens labs, {len(u['countries'])} countries, "
        f"{len(u['comp_profiles'])} duplication profiles."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Concomitant Pascal Guideline Factory CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("audit-orphans", help="Audit guideline medication coverage by ATC-1")
    sub.add_parser("audit-cube-gaps", help="Audit Guidelines -> Cube feedback gaps")
    p_lint = sub.add_parser("lint-pack", help="Validate a single declarative guideline pack directory")
    p_lint.add_argument("pack_dir", help="Path to pack_* directory")
    sub.add_parser("validate", help="Full coherence validation across guidelines, labs, and Cube")
    args = parser.parse_args()
    if args.command == "audit-orphans":
        return cmd_audit_orphans(args)
    if args.command == "audit-cube-gaps":
        return cmd_audit_cube_gaps(args)
    if args.command == "lint-pack":
        return cmd_lint_pack(args)
    if args.command == "validate":
        return cmd_validate(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
