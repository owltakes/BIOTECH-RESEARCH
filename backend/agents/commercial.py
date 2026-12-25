"""Commercial Agent — reimbursement, payer coverage, market access. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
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
        web = await web_search(f"{company_name} ({ticker}) {indication or 'biotech'} drug pricing reimbursement market 2026", num=5)
        web_text = "\n".join(
            f"- {w['title']} — {w['snippet'][:200]} ({w['link']})" for w in web
        ) or "No web results (search not configured)."

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}"
        )

        payer_coverage = (
            f"SEC EDGAR returned {n_filings} recent filings for {company_name} ({ticker}) "
            f"for the lead indication: {indication or 'unknown'}. Web search context:\n{web_text}\n\n"
            "Assess reimbursement status, payer coverage, pricing strategy, and market access barriers. "
            "Check the 10-K/10-Q for commercial commentary, payer/contract disclosures, and any "
            "pricing or reimbursement risk factors. Verify ICD/CPT coding, prior-authorization requirements, "
            "step-therapy rules, and formulary placement. Orphan/rare-disease pricing can support a premium; "
            "crowded indications face payer pushback. Specialty-pharmacy distribution and patient-assistance "
            "programs determine real-world uptake."
        )

        data = CommercialInsight(
            reimbursement_status="TBD — verify payer policy & ICD/CPT coding",
            payer_coverage=payer_coverage,
            pricing_strategy="Verify pricing benchmark vs. incumbent therapies; check 10-K/10-Q commercial disclosures",
            market_access_barriers=(
                "Formulary placement, payer contracts, specialty-pharmacy distribution, and "
                "patient-assistance programs determine real-world uptake. Check 10-K risk factors for payer/competition risk."
            ),
            commercial_readiness="Pre-commercial",
            peak_sales_estimate_usd_m=None,
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
