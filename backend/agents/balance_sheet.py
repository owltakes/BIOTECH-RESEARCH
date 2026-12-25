"""Balance Sheet Agent — SEC EDGAR XBRL real data, deep cash runway analysis, dilution risk, LLM synthesis."""

from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResult, BaseAgent
from backend.agents.sec_helpers import fetch_recent_filings, fetch_xbrl_summary
from backend.llm import call_llm_text
from backend.schemas import BalanceSheetAnalysis, SourceLink


class BalanceSheetAgent(BaseAgent[BalanceSheetAnalysis]):
    name = "balance_sheet"
    category = "financials"

    async def run(self, sec_data: dict[str, Any], **kwargs: Any) -> AgentResult[BalanceSheetAnalysis]:
        filings: list[SourceLink] = sec_data.get("filings", [])
        cik = sec_data.get("cik")
        ticker = sec_data.get("ticker", "")
        company_name = sec_data.get("company_name", ticker or "Unknown")
        has_s3 = any("S-3" in f.label for f in filings)
        has_10q = any("10-Q" in f.label for f in filings)
        has_8k = any("8-K" in f.label for f in filings)

        # Fetch real XBRL financials (robust)
        xbrl = await fetch_xbrl_summary(cik or "")
        cash_usd_m = xbrl.get("cash_usd_m")
        sec_usd_m = xbrl.get("marketable_securities_usd_m")
        debt_usd_m = xbrl.get("total_debt_usd_m")
        shares_m = xbrl.get("basic_shares_m")
        burn_usd_m = xbrl.get("quarterly_burn_usd_m")
        source_date = xbrl.get("source_date", "")
        xbrl_ok = any(v is not None for v in (cash_usd_m, debt_usd_m, shares_m, burn_usd_m))

        # Compute real runway and net cash
        total_liquidity = (cash_usd_m or 0) + (sec_usd_m or 0)
        net_cash = total_liquidity - (debt_usd_m or 0)
        runway_months = None
        if burn_usd_m and burn_usd_m > 0:
            runway_months = round((total_liquidity / burn_usd_m) * 3, 1)

        # Compute real dilution risk from data
        dilution_risk = "Unknown"
        if xbrl_ok and runway_months is not None:
            if runway_months <= 6:
                dilution_risk = "High"
            elif runway_months <= 12:
                dilution_risk = "Medium"
            else:
                dilution_risk = "Low"
        elif has_s3:
            dilution_risk = "Medium"

        # Financing options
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
        if xbrl_ok:
            obs_parts = []
            if cash_usd_m is not None:
                obs_parts.append(f"cash & equivalents ${cash_usd_m:,.1f}M")
            if sec_usd_m is not None:
                obs_parts.append(f"marketable securities ${sec_usd_m:,.1f}M")
            if debt_usd_m is not None:
                obs_parts.append(f"total debt ${debt_usd_m:,.1f}M")
            if shares_m is not None:
                obs_parts.append(f"basic shares {shares_m:,.1f}M")
            if burn_usd_m is not None:
                obs_parts.append(f"quarterly operating burn ${burn_usd_m:,.1f}M")
            if runway_months is not None:
                obs_parts.append(f"implied runway ~{runway_months} months")
            observations.append("SEC XBRL financials: " + "; ".join(obs_parts) + ".")
        if has_s3:
            observations.append("Active S-3 / shelf filing detected — check remaining ATM capacity and dilution overhang before catalysts.")
        if has_10q:
            observations.append("Latest 10-Q available — inspect cash, burn rate, basic vs. fully diluted shares, pre-funded warrants, and stock warrants.")
        observations.append("Verify Free Float and Short Interest to gauge squeeze potential vs. institutional overhang.")

        # Deep, number-rich cash runway note (LLM-enhanced or heuristic)
        runway_note = ""
        if xbrl_ok and runway_months is not None:
            def _m(v: float | None) -> str:
                return f"${v:,.1f}M" if v is not None else "N/A"
            llm_note = await call_llm_text(
                "You are a biotech equity research analyst. Write a DEEP, professional cash runway "
                "assessment (5-8 sentences) using ONLY the provided numbers. Cover: total liquidity, "
                "burn rate, computed runway months, net cash, whether runway covers the next readout "
                "plus a 6-month buffer, dilution risk, and financing options. Include every number. "
                "No boilerplate, no invented data.",
                f"Company: {company_name} ({ticker})\n"
                f"Cash & cash equivalents: {_m(cash_usd_m)}\n"
                f"Marketable securities: {_m(sec_usd_m)}\n"
                f"Total liquidity: {_m(total_liquidity)}\n"
                f"Total debt: {_m(debt_usd_m)}\n"
                f"Net cash: {_m(net_cash)}\n"
                f"Basic shares outstanding: {shares_m:,.1f}M\n"
                f"Quarterly operating burn: {_m(burn_usd_m)}\n"
                f"Implied runway: ~{runway_months} months\n"
                f"Source period: {source_date or 'latest 10-Q/10-K'}\n"
                f"Active S-3 shelf: {'Yes' if has_s3 else 'No'}\n"
                f"Dilution risk: {dilution_risk}",
            )
            if llm_note:
                runway_note = llm_note.strip()

        if not runway_note and xbrl_ok and runway_months is not None:
            sec_safe = sec_usd_m or 0.0
            runway_note = (
                f"Based on SEC XBRL data for the latest 10-Q/10-K: the company holds ${cash_usd_m:,.1f}M in cash "
                f"and equivalents plus ${sec_safe:,.1f}M in marketable securities, for total liquidity of "
                f"${total_liquidity:,.1f}M. After ${debt_usd_m:,.1f}M in total debt, net cash is ${net_cash:,.1f}M. "
                f"Quarterly operating cash burn is approximately ${burn_usd_m:,.1f}M, which implies a runway of "
                f"~{runway_months} months at the current burn rate. With basic shares outstanding at "
                f"{shares_m:,.1f}M, this cash position and burn profile drive an estimated dilution risk of "
                f"{dilution_risk}. "
                + ("An active S-3 shelf enables ATM or secondary offerings, which could accelerate dilution "
                   "if capital is raised before the next readout plus a 6-month buffer."
                   if has_s3 else
                   "No S-3 shelf was detected; capital raise options would likely be limited to PIPE, "
                   "convertible notes, or registered direct offerings disclosed in recent filings.")
            )
        elif not runway_note and filings:
            runway_note = (
                f"No XBRL financials were retrievable for {ticker}, but {len(filings)} recent SEC filings "
                f"were located. Dilution risk is {dilution_risk} based on the filing mix "
                f"({'S-3 shelf present' if has_s3 else 'no S-3 shelf detected'}). "
                "Pull the latest 10-Q/10-K to compute exact cash, burn, and share count for a precise runway."
            )
        else:
            runway_note = (
                f"No SEC filings or XBRL data were returned automatically for {ticker}. "
                "Dilution risk is Unknown. Check the company's investor relations page or configure SEC_USER_AGENT in .env."
            )

        data = BalanceSheetAnalysis(
            ticker=ticker,
            company_name=company_name,
            cik=cik,
            recent_filings=filings,
            cash_runway_note=runway_note,
            dilution_risk=dilution_risk,
            basic_shares=(
                f"{shares_m:,.1f}M basic shares outstanding (SEC XBRL, {source_date or 'latest 10-Q/10-K'}). "
                "Treat basic shares only as a starting point before layering in pre-funded warrants, options, RSUs, and any active shelf offerings."
                if shares_m is not None else
                "Basic shares are the common shares currently issued and outstanding on the latest 10-Q/10-K cover page. "
                "Treat basic shares only as a starting point before layering in pre-funded warrants, options, RSUs, and any active shelf offerings."
            ),
            fully_diluted_shares=(
                f"Fully diluted shares = basic ({shares_m:,.1f}M) + pre-funded warrants + options + RSUs + convertible shares. "
                "This is the true denominator for per-share upside."
                if shares_m is not None else
                "Fully diluted shares represent the true denominator for per-share upside: basic shares plus "
                "pre-funded warrants, common warrants, employee stock options, RSUs, and convertible debt shares."
            ),
            pre_funded_warrants=(
                "Pre-funded warrants act almost identically to common stock because their exercise price is typically "
                "nominal ($0.0001 to $0.001 per share). Include them immediately in your effective share count."
            ),
            warrants_summary=(
                "Standard warrants carry real strike prices and expiration dates. When the stock rallies toward "
                "or above those strike prices, warrant holders can exercise them, creating a natural ceiling on upside."
            ),
            free_float=(
                "Free float is the pool of shares actually available to trade after removing locked-up insider "
                "holdings, 10%+ institutional owners, and restricted stock. A tight float amplifies volatility."
            ),
            short_interest=(
                "Short interest shows how many shares are borrowed and sold short, typically expressed as a "
                "percentage of free float and in days to cover. Elevated short interest before a binary readout "
                "signals skepticism but also creates fuel for a short squeeze."
            ),
            financing_options_availed=financing_options,
            key_observations=observations,
        )
        return AgentResult(data=data, source="SEC EDGAR XBRL" if xbrl_ok else "SEC EDGAR")
