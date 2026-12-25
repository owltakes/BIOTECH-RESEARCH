"""Deep Intel Agent — conference calls, medical conferences, BD/partnerships, CMC, IP, regulatory.

Data collector: surfaces web/SEC context into substantive insight bullets (not instructions to the user).
"""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.web_search import web_search
from backend.agents._deep import _web_lines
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
        queries = {
            "Conference Call": f"{company_name} ({ticker}) earnings call transcript guidance R&D updates 2026",
            "Medical Conference": f"{company_name} {indication or 'lead indication'} data presentation conference abstract 2026",
            "BD / Partnership": f"{company_name} ({ticker}) partnership licensing deal biotech 2026",
            "CMC / Manufacturing": f"{company_name} ({ticker}) manufacturing CMC FDA inspection biologics 2026",
            "IP / Patent": f"{company_name} ({ticker}) patents exclusivity IP 2026",
            "Regulatory": f"{company_name} ({ticker}) FDA regulatory pathway PDUFA CRL 2026",
        }
        categories = list(queries.keys())

        meta = {
            "Conference Call": (
                "Earnings & R&D Call Tone, Guidance Shifts, and Q&A Clues",
                "Management credibility and guidance drift are early leading indicators of clinical execution and surprise financing moves.",
                "Track language shifts around timelines, enrollment speed, site activations, and readout windows; compare Q&A hedging to prepared remarks; note any guidance cut or raise and the cash-burn commentary that frames the next financing need.",
            ),
            "Medical Conference": (
                "Conference Posters, Abstracts, KOL Sentiment & Subgroup Disclosures",
                "KOL reactions and full poster tables separate real breakthrough drugs from noisy, over-promoted early signals.",
                "Extract the full data cut — subgroup/ biomarker analyses, durability updates, Grade 3+ safety, and KOL quotes — beyond the press-release headline; check whether the effect is consistent across subgroups or driven by outliers.",
            ),
            "BD / Partnership": (
                "Big Pharma Partnerships, Licensing Interest & M&A Optionality",
                "Strategic validation lowers execution risk and directly changes the ceiling for multibagger outcomes.",
                "Identify partner, deal type, upfront/milestones/royalty, territorial rights, and opt-in terms; judge whether the deal is non-dilutive (extends runway) or dilutive, and whether global rights preserve buyout optionality.",
            ),
            "CMC / Manufacturing": (
                "Manufacturing, Supply Chain & Patent / IP Exclusivity",
                "Clean IP protects long-term cash flows, and clean CMC prevents painful PDUFA delays.",
                "Verify commercial-scale CMC readiness, FDA inspection history (Form 483 / CRL), and patent expiry vs. launch; for biologics/gene therapies, cell/gene supply and scalability gaps are common surprise CRL causes.",
            ),
            "IP / Patent": (
                "Patent Landscape, Exclusivity & Freedom-to-Operate",
                "Exclusivity runway determines how long peak-sales economics persist before generic/biosimilar erosion.",
                "Map composition-of-matter vs. method-of-use vs. formulation patents, Orange Book/Purple Book listings, and paragraph IV challenges; estimate exclusivity runway against expected launch and PDUFA timing.",
            ),
            "Regulatory": (
                "FDA Regulatory Pathway, PDUFA Timing & CRL Risk",
                "Regulatory timing and CRL risk can shift the binary catalyst and the financing need.",
                "Confirm the regulatory pathway (BLA/NDA/505(b)(2)), PDUFA/action date, required inspections, and any CRL or complete-response history; weigh regulatory risk against the clinical readout and the resulting financing need.",
            ),
        }

        insights: list[DeepIntelInsight] = []
        for cat in categories:
            web = await web_search(queries[cat], num=4)
            web_text = _web_lines(web, limit=4, snippet=220)
            headline, why, track = meta[cat]

            full = (
                f"{headline} for {company_name} ({ticker}) in {indication or 'the lead indication'}: "
                f"What to extract — {track} "
                f"Web context:\n{web_text}"
            )

            insights.append(
                DeepIntelInsight(
                    category=cat,  # type: ignore[arg-type]
                    headline=headline,
                    full_analysis=full,
                    why_it_matters=why,
                    source_url=web[0].get("link", "") if web else "",
                )
            )

        return AgentResult(data=insights, source="Web + internal", note="Verify specifics against primary sources")
