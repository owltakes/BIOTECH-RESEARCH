"""Competitor Agent — rival drugs in the same indication from ClinicalTrials.gov."""

from __future__ import annotations

from typing import Any

from backend.connectors import fetch_clinical_trials
from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import CompetitorAnalysis


class CompetitorAgent(BaseAgent[list[CompetitorAnalysis]]):
    name = "competitors"
    category = "commercial"

    async def run(
        self,
        indication: str = "",
        target_asset: str = "",
        target_phase: str = "",
        **kwargs: Any,
    ) -> AgentResult[list[CompetitorAnalysis]]:
        competitors: list[CompetitorAnalysis] = []

        try:
            trials = await fetch_clinical_trials(indication, max_results=10) if indication else []
        except Exception:
            trials = []

        seen_assets: set[str] = set()
        for t in trials:
            for intervention in (t.interventions or []):
                if not intervention or intervention.lower() in seen_assets:
                    continue
                if target_asset and intervention.lower().strip() == target_asset.lower().strip():
                    continue
                seen_assets.add(intervention.lower())

                competitors.append(
                    CompetitorAnalysis(
                        name=f"{intervention} — sponsor {t.nct_id} (ClinicalTrials.gov)",
                        asset_name=intervention,
                        phase=t.phase,
                        indication=indication,
                        dosing_and_route=(
                            f"{intervention} is studied in {t.phase or 'unknown'} phase in {indication or 'the indication'} "
                            f"with design '{t.study_design or 'not listed'}' and enrollment n={t.enrollment or 'TBD'}. "
                            f"Dosing/route must be confirmed from the trial record or label."
                        ),
                        key_trial_results=_trial_results_summary(t),
                        upper_hand_vs_target=(
                            f"{intervention} is in {t.phase or 'unknown'} phase vs. target in {target_phase or 'unknown'}. "
                            f"Compare on efficacy (HR/ORR/PFS/OS), safety (Grade 3+ AE), dosing convenience, and "
                            f"route; the competitor's phase and readout timing set the competitive pressure window."
                        ),
                        if_then_vs_target=_if_then_vs_target(target_asset, intervention),
                        source_url=t.url,
                        category=_categorize_competitor(t.phase),
                    )
                )
                if len(competitors) >= 6:
                    break

        if not competitors:
            competitors.append(
                CompetitorAnalysis(
                    name="Standard-of-Care / Incumbent Benchmark",
                    asset_name="Standard of Care",
                    phase="Market",
                    indication=indication,
                    dosing_and_route="Varies by indication; typically established oral or injectable SOC.",
                    key_trial_results="Established real-world efficacy and safety data; comparator in most pivotal trials.",
                    upper_hand_vs_target=(
                        "Incumbent holds reimbursement, physician familiarity, and formulary position. "
                        "Target must show superior efficacy, better safety, or dosing convenience to displace."
                    ),
                    if_then_vs_target=(
                        f"IF {target_asset} matches SOC efficacy with worse safety/dosing, THEN adoption stalls. "
                        f"IF {target_asset} beats SOC on efficacy OR matches with better safety/dosing, THEN share-take."
                    ),
                    source_url="",
                    category="Standard of Care",
                )
            )

        return AgentResult(data=competitors, source="ClinicalTrials.gov")


def _categorize_competitor(phase: str) -> str:
    ph = (phase or "").upper()
    if "PHASE3" in ph or "MARKET" in ph:
        return "Big Pharma Incumbent"
    if "PHASE2" in ph:
        return "Direct Competitor"
    if "PHASE1" in ph:
        return "Emerging"
    return "Direct Competitor"


def _trial_results_summary(t: Any) -> str:
    parts = [f"{t.nct_id} ({t.phase}, {t.status})"]
    if t.enrollment:
        parts.append(f"n={t.enrollment}")
    if t.primary_endpoints:
        parts.append(f"primary endpoint: {t.primary_endpoints[0]}")
    if t.completion_date:
        parts.append(f"est. completion: {t.completion_date}")
    return "; ".join(parts)


def _if_then_vs_target(target_asset: str, competitor_asset: str = "") -> str:
    asset = target_asset or "target asset"
    comp = competitor_asset or "the competitor"
    return (
        f"IF {asset} only matches {comp} efficacy with similar safety and worse dosing, THEN commercial adoption stalls. "
        f"IF {asset} beats {comp} on efficacy OR matches efficacy with clearly better safety/dosing, THEN share-take. "
        f"IF {comp} reports a leading readout before {asset}, it can lock in formulary/payer position first."
    )
