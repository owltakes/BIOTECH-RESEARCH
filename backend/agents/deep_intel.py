"""Deep Intel Agent — conference calls, medical conferences, BD/partnerships, CMC."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import DeepIntelInsight


class DeepIntelAgent(BaseAgent[list[DeepIntelInsight]]):
    name = "deep_intel"
    category = "deep_intel"

    async def run(
        self,
        ticker: str = "",
        company_name: str = "",
        indication: str = "",
        **kwargs: Any,
    ) -> AgentResult[list[DeepIntelInsight]]:
        data = [
            DeepIntelInsight(
                category="Conference Call",
                headline="Earnings & R&D Call Tone, Guidance Shifts, and Q&A Clues",
                full_analysis=(
                    f"Review the latest earnings and investor call transcripts for {company_name} ({ticker}), "
                    "tracking subtle wording changes around timelines, enrollment speed, site activations, "
                    "and upcoming readout windows."
                ),
                why_it_matters=(
                    "Management credibility and guidance drift are early leading indicators of clinical execution "
                    "and surprise financing moves."
                ),
                source_url="",
            ),
            DeepIntelInsight(
                category="Medical Conference",
                headline="Conference Posters, Abstracts, KOL Sentiment & Subgroup Disclosures",
                full_analysis=(
                    f"Search recent medical conference presentations, abstracts, and investigator-led discussions "
                    f"for {company_name}'s lead drug in {indication}. Check whether poster data includes extra "
                    "biomarker cuts, durability updates, or Grade 3+ safety details glossed over in press releases."
                ),
                why_it_matters=(
                    "KOL reactions and full poster tables separate real breakthrough drugs from noisy, over-promoted early signals."
                ),
                source_url="",
            ),
            DeepIntelInsight(
                category="BD / Partnership",
                headline="Big Pharma Partnerships, Licensing Interest & M&A Optionality",
                full_analysis=(
                    "Inspect whether the company has validated partnerships, co-development deals, upfront/milestone "
                    "cash, or unencumbered global rights to its lead asset. Clean global rights preserve buyout "
                    "optionality; restrictive regional licenses can cap strategic upside."
                ),
                why_it_matters=(
                    "Strategic validation lowers execution risk and directly changes the ceiling for multibagger outcomes."
                ),
                source_url="",
            ),
            DeepIntelInsight(
                category="CMC / Manufacturing",
                headline="Manufacturing, Supply Chain & Patent / IP Exclusivity",
                full_analysis=(
                    "Verify commercial-scale manufacturing (CMC) readiness, FDA inspection history, and key patent "
                    "expiration dates / exclusivity runway. In biologics, cell/gene therapy, and complex injectables, "
                    "CMC gaps are a common cause of surprise CRLs even when clinical efficacy looks strong."
                ),
                why_it_matters=(
                    "Clean IP protects long-term cash flows, and clean CMC prevents painful PDUFA delays."
                ),
                source_url="",
            ),
        ]
        return AgentResult(data=data, source="internal", note="Manual verification required")
