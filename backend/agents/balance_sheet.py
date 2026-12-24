"""Balance Sheet Agent — SEC EDGAR filings, cash runway, dilution risk."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import BalanceSheetAnalysis, SourceLink


class BalanceSheetAgent(BaseAgent[BalanceSheetAnalysis]):
    name = "balance_sheet"
    category = "financials"

    async def run(self, sec_data: dict[str, Any], **kwargs: Any) -> AgentResult[BalanceSheetAnalysis]:
        filings: list[SourceLink] = sec_data.get("filings", [])
        has_s3 = any("S-3" in f.label for f in filings)
        has_10q = any("10-Q" in f.label for f in filings)
        has_8k = any("8-K" in f.label for f in filings)

        financing_options: list[str] = []
        if has_s3:
            financing_options.append("S-3 / Shelf Registration (enables ATM or secondary offerings)")
        if has_8k:
            financing_options.append("Recent 8-K filed — inspect for PIPE, registered direct, pre-funded warrants, or debt amendments")
        if not financing_options:
            financing_options.append("Check latest 10-K/10-Q Liquidity & Capital Resources section for ATM, PIPE, convertible notes, or royalty deals")

        observations = []
        if filings:
            observations.append(f"Found {len(filings)} recent SEC filings (10-K/10-Q/8-K/S-3).")
        else:
            observations.append("No SEC filings returned (ticker may be non-US, private, or offline).")
        if has_s3:
            observations.append("Active S-3 / shelf filing detected — check remaining ATM capacity and dilution overhang before catalysts.")
        if has_10q:
            observations.append("Latest 10-Q available — inspect cash, burn rate, basic vs. fully diluted shares, pre-funded warrants, and stock warrants.")
        observations.append("Verify Free Float and Short Interest to gauge squeeze potential vs. institutional overhang.")

        data = BalanceSheetAnalysis(
            ticker=sec_data["ticker"],
            company_name=sec_data["company_name"],
            cik=sec_data.get("cik"),
            recent_filings=filings,
            cash_runway_note=(
                f"Cash runway is the single most important survival metric for {sec_data['company_name']}. "
                "Compare cash plus marketable securities against the quarterly operating burn rate "
                "(cash used in operations, not just net loss) from the latest 10-Q/10-K. "
                "If runway ends before the next major clinical readout plus a 6-month buffer, "
                "assume management will raise capital into strength—or worse, before the data drops—which compresses "
                "per-share multibagger upside."
                if filings
                else f"No SEC filings were returned automatically for {sec_data['ticker']}. "
                "Check the company's investor relations page or configure SEC_USER_AGENT in .env."
            ),
            dilution_risk="Medium" if has_s3 else "Unknown",
            basic_shares=(
                "Basic shares are the common shares currently issued and outstanding on the latest 10-Q/10-K cover page. "
                "Treat basic shares only as a starting point before layering in pre-funded warrants, options, RSUs, "
                "and any active shelf offerings."
            ),
            fully_diluted_shares=(
                "Fully diluted shares represent the true denominator for per-share upside: basic shares plus "
                "pre-funded warrants, common warrants, employee stock options, RSUs, and convertible debt shares."
            ),
            pre_funded_warrants=(
                "Pre-funded warrants act almost identically to common stock because their exercise price is typically "
                "nominal ($0.0001 to $0.001 per share). Include them immediately in your effective share count "
                "and enterprise value math."
            ),
            warrants_summary=(
                "Standard warrants carry real strike prices and expiration dates. When the stock rallies toward "
                "or above those strike prices, warrant holders can exercise them for cash or cashless shares, "
                "creating a natural ceiling (supply overhang) on upside moves."
            ),
            free_float=(
                "Free float is the pool of shares actually available to trade after removing locked-up insider "
                "holdings, 10%+ institutional owners, and restricted stock. A tight float amplifies volatility "
                "in both directions."
            ),
            short_interest=(
                "Short interest shows how many shares are borrowed and sold short, typically expressed as a "
                "percentage of free float and in days to cover. Elevated short interest before a binary biotech "
                "readout signals skepticism but also creates fuel for a short squeeze."
            ),
            financing_options_availed=financing_options,
            key_observations=observations,
        )
        return AgentResult(data=data, source="SEC EDGAR")
