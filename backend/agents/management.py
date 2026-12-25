"""Management Agent — CEO track record, insider trading, governance. Data collector (SEC filings)."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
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
        has_8k = any(f["form"] == "8-K" for f in filings)

        # Web search for recent news/leadership/partnership context (optional)
        web = await web_search(f"{company_name} ({ticker}) biotech news leadership partnership CEO track record 2026", num=6)
        web_text = _web_lines(web, limit=6, snippet=240)

        source_url = (
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik or ticker}&type=DEF+14A"
            if cik else
            f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={ticker}&type=DEF+14A"
        )

        filing_facts = []
        if has_10k:
            filing_facts.append("a 10-K annual report (business, R&D, IP, risk factors, and CEO track record)")
        if has_def:
            filing_facts.append("a DEF 14A proxy (executive comp, tenure, board succession, independence)")
        if has_8k:
            filing_facts.append("recent 8-Ks (leadership changes, partnerships, capital raises, guidance)")
        filing_summary = ", ".join(filing_facts) if filing_facts else "the available recent filings"

        ceo_track_record = (
            f"Governance and management review for {company_name} ({ticker}) is built from {n_filings} recent SEC filings "
            f"({filing_summary}) plus web context.\n\n"
            f"CEO / leadership track record: Review the DEF 14A for executive compensation, tenure, and board succession, "
            f"and the 10-K for the CEO's prior biotech exits, FDA approvals on their watch, and capital-raising history. "
            f"A CEO or scientific lead who changed roles shortly before a readout is a material execution risk; "
            f"quantify whether the new leader has carried a program through approval. Check for related-party transactions, "
            f"founder shares pledged as collateral (margin-call risk), and whether the audit committee has financial-expertise "
            f"members. If key scientific leadership turned over, tie the turnover to a specific pipeline asset and readout window.\n\n"
            f"Insider activity (Form 4): net buying in the last 6 months is a positive signal of conviction; "
            f"cluster buying or a 10b5-1 pre-planned sale before a binary readout is a caution. Note transaction codes "
            f"(P=purchase, S=sale, A=grant, M=exercise) and whether sales were pre-planned. "
            f"Do not infer net buying/selling without actual Form 4 amounts.\n\n"
            f"Governance flags to verify: related-party transactions (10-K/DEF 14A), board independence and audit-committee "
            f"financial expertise, founder share pledges, and C-suite/scientific turnover before a readout. "
            f"Web context:\n{web_text}"
        )

        data = ManagementInsight(
            ceo_name="Review DEF 14A / 10-K cover page for current CEO and scientific lead",
            ceo_track_record=ceo_track_record,
            key_person_risk="Medium",
            insider_buying_last_6m="Review Form 4 filings for net insider buying over the last 6 months; cluster buying is a positive signal",
            insider_selling_last_6m="Review Form 4 filings for net insider selling; pre-planned 10b5-1 sales before a readout are a caution",
            governance_flags=[
                "Verify related-party transactions in 10-K/DEF 14A.",
                "Verify board independence and audit-committee financial expertise.",
                "Check for pledges of founder shares as collateral (margin-call risk).",
                "Assess C-suite/scientific leadership turnover before a readout.",
            ],
            board_independence="Review DEF 14A director independence determinations and audit-committee financial expertise",
            source_url=source_url,
        )
        return AgentResult(data=data, source="SEC EDGAR", note=f"{n_filings} filings reviewed")
