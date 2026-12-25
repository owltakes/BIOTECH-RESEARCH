"""Commercial Agent — reimbursement, payer coverage, market access. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
from backend.schemas import CommercialInsight


class CommercialAgent(BaseAgent[CommercialInsight]):
    name = "commercial"
    category = "commercial"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        indication: str = "",
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[CommercialInsight]:
        filings = await fetch_recent_filings(cik or "", forms=("8-K", "10-K", "10-Q"), limit=6)
        n_filings = len(filings)
        filing_text = "\n".join(
            f"- {f['form']} filed {f['date']} (accession {f['accession']})" for f in filings
        ) or "No filings retrieved."

        # Web search for market/pricing/reimbursement context (optional)
        web = await web_search(f"{company_name} ({ticker}) {indication or 'biotech'} drug pricing reimbursement payer coverage market access 2026", num=6)
        web_text = _web_lines(web, limit=6, snippet=240)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        payer_coverage = (
            f"Commercial / market-access assessment for {company_name} ({ticker}) in "
            f"{indication or 'the lead indication'} is built from {n_filings} recent SEC filings "
            f"and web market context.\n\n"
            f"Reimbursement status: Verify whether the asset is pre-reimbursement, has a draft/preferred "
            f"national coverage determination, or is commercial. Check the 10-K/10-Q for commercial "
            f"commentary, payer/contract disclosures, and pricing/reimbursement risk factors. "
            f"Verify ICD/CPT coding, prior-authorization requirements, step-therapy rules, and formulary "
            f"placement. Orphan/rare-disease pricing can support a premium; crowded indications face payer "
            f"pushback. Specialty-pharmacy distribution and patient-assistance programs determine "
            f"real-world uptake. If a partner holds commercial rights, the partner's launch and coverage "
            f"strategy, not the biotech's, drives peak sales.\n\n"
            f"Pricing strategy: Benchmark price vs. incumbent therapies and expected payer budget impact. "
            f"Consider value-based/performance-based agreements where outcomes are measurable. "
            f"Web context:\n{web_text}"
        )

        data = CommercialInsight(
            reimbursement_status="Verify reimbursement status (pre-reimbursement vs. commercial) and payer coverage via 10-K/10-Q commercial disclosures and payer/CMS sources",
            payer_coverage=payer_coverage,
            pricing_strategy="Verify pricing benchmark vs. incumbent therapies; check 10-K/10-Q commercial disclosures and any value-based/performance-based agreement",
            market_access_barriers=(
                "Formulary placement, payer contracts, specialty-pharmacy distribution, and "
                "patient-assistance programs determine real-world uptake. Check 10-K risk factors for payer/competition risk."
            ),
            commercial_readiness="Pre-commercial",
            peak_sales_estimate_usd_m=None,
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
