"""Smoke test verifying live responses from RxNorm, CPIC API, and OpenFDA FAERS/Labels."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import init_db
from app.engine.analyzer import run_analysis
from app.schemas import AnalyzeRequest, PatientProfileInput


async def main() -> None:
    init_db()
    req = AnalyzeRequest(
        medications=["Omeprazol", "Claritromicina", "Atorvastatina", "voriconazole"],
        profile=PatientProfileInput(age_band="65-79", country_iso2="CL"),
        use_live_apis=True,
    )
    res = await run_analysis(req)
    print("Sources used:", res.data_sources_used)
    print("Overall:", res.overall_vigilance_level)
    for d in res.drugs:
        pv = d.pharmacovigilance
        pgx_sources = [(p.gene, p.data_source, len(p.cpic_recommendations_raw)) for p in d.pgx_findings]
        faers_summary = (
            f"{pv.data_source} | scope={pv.scope_used} | n={pv.total_reports_in_scope} | top={[r.term_es for r in pv.top_reactions[:3]]}"
            if pv
            else "none"
        )
        print(f" - {d.drug.inn_es} ({d.drug.rxcui}): PGx={pgx_sources} | PV={faers_summary}")


if __name__ == "__main__":
    asyncio.run(main())
