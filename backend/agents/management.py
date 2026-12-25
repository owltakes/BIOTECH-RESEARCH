"""Management Agent — CEO track record, insider trading, governance. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.schemas import ManagementInsight


class ManagementAgent(BaseAgent[ManagementInsight]):
    name = "management"
    category = "governance"

    async def run(
        self,
        company_name: str = "",
        ticker: str = "",
        cik: str | None = None,
        deep: bool = False,
        **kwargs: Any,
    ) -> AgentResult[ManagementInsight]:
        filings = await fetch_recent_filings(cik or "", forms=("DEF 14A", "10-K", "10-Q", "8-K"), limit=8)
        filing_text = "\n".join(
            f"- {f['form']} filed {f['date']} (accession {f['accession']})" for f in filings
        ) or "No filings retrieved."
        n_filings = len(filings)
        has_def = any(f["form"] == "DEF 14A" for f in filings)
        has_10k = any(f["form"] == "10-K" for f in filings)

        # Web search for recent news/leadership/partnership context (optional)
        web = await web_search(f"{company_name} ({ticker}) biotech news leadership partnership 2026", num=5)
        web_text = "\n".join(
            f"- {w['title']} — {w['snippet'][:200]} ({w['link']})" for w in web
        ) or "No web results (search not configured)."

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}&type=DEF+14A"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}&type=DEF+14A"
        )

        ceo_track_record = (
            f"SEC EDGAR returned {n_filings} recent filings for {company_name} ({ticker})"
            + (", including a DEF 14A proxy" if has_def else "")
            + (f" and a 10-K annual report" if has_10k else "")
            + ". Web search context:\n" + web_text + "\n\n"
            "Review the DEF 14A for executive compensation, tenure, and board succession; "
            "the 10-K for CEO track record, prior biotech exits, FDA approvals on their watch, "
            "and capital-raising history. C-suite turnover immediately before a readout is a red flag. "
            "Check for related-party transactions, share pledges of founder shares as collateral "
            "(margin-call risk), and board independence/audit-committee financial expertise. "
            "If the CEO or key scientific leadership has changed recently, quantify the execution risk."
        )

        data = ManagementInsight(
            ceo_name="See DEF 14A / 10-K cover page",
            ceo_track_record=ceo_track_record,
            key_person_risk="Medium",
            insider_buying_last_6m="Review Form 4 filings on SEC EDGAR for net insider buying over 6 months",
            insider_selling_last_6m="Review Form 4 filings on SEC EDGAR for net insider selling over 6 months",
            governance_flags=[
                "Check related-party transactions in 10-K/DEF 14A.",
                "Verify board independence and audit committee financial expertise.",
                "Check for pledges of founder shares as collateral (margin-call risk).",
                "Assess C-suite/scientific leadership turnover before a readout.",
            ],
            board_independence="See DEF 14A director independence determinations",
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
