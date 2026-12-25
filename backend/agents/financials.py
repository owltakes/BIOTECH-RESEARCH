"""Financials Agent — SEC XBRL numeric extraction (cash, debt, shares, burn)."""

from __future__ import annotations

import os
from typing import Any

import httpx

from backend.agents.base import AgentResult, BaseAgent
from backend.schemas import NumericFinancials

SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "BiotechResearchEngine/1.0 (contact@example.com)")

CASH_TAGS = ("CashAndCashEquivalents", "CashAndCashEquivalentsAtCarryingValue")
SECURITIES_TAGS = ("MarketableSecurities", "ShortTermInvestments", "AvailableForSaleSecurities")
DEBT_TAGS = ("LongTermDebt", "LongTermDebtNoncurrent", "DebtCurrent", "ShortTermBorrowings")
SHARES_TAGS = ("CommonStockSharesOutstanding", "CommonStockSharesIssued", "WeightedAverageCommonSharesOutstandingBasic")
OPERATING_CASH_TAGS = (
    "NetCashProvidedByUsedInOperatingActivities",
    "NetCashProvidedByOperatingActivities",
    "NetCashUsedInOperatingActivities",
)


def _find_fact(facts: dict[str, Any], tag_candidates: tuple[str, ...]) -> tuple[float | None, str | None]:
    # SEC structure: facts['us-gaap'][tag]['units'][unit_key] = [entries]
    best: tuple[float, str] | None = None
    for tag in tag_candidates:
        tag_data = facts.get(tag, {})
        for unit_key in ("USD", "shares", "pure"):
            unit_series = tag_data.get("units", {}).get(unit_key, [])
            for entry in unit_series:
                if entry.get("form") in ("10-Q", "10-K", "10-Q/A", "10-K/A"):
                    end = entry.get("end") or ""
                    if best is None or end > best[1]:
                        best = (float(entry.get("val", 0)), end)
    if best is None:
        for tag in tag_candidates:
            tag_data = facts.get(tag, {})
            for unit_key in ("USD", "shares", "pure"):
                unit_series = tag_data.get("units", {}).get(unit_key, [])
                for entry in unit_series:
                    end = entry.get("end") or ""
                    if best is None or end > best[1]:
                        best = (float(entry.get("val", 0)), end)
    return (best[0], best[1]) if best else (None, None)


class FinancialsAgent(BaseAgent[NumericFinancials]):
    name = "financials"
    category = "financials"

    async def run(self, cik: str | None = None, **kwargs: Any) -> AgentResult[NumericFinancials]:
        result = NumericFinancials(source_filing="", extraction_note="")
        if not cik:
            result.extraction_note = "No CIK available; skipping SEC financials extraction."
            return AgentResult(data=result, source="SEC EDGAR", note="No CIK")

        cik_int = str(int(cik))
        headers = {"User-Agent": SEC_USER_AGENT, "Accept": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
                resp = await client.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_int}.json")
                if resp.status_code != 200:
                    result.extraction_note = f"SEC companyfacts returned HTTP {resp.status_code}"
                    return AgentResult(data=result, source="SEC EDGAR", note=result.extraction_note)

                data = resp.json()
                entity_name = data.get("entityName", "")
                us_gaap = data.get("facts", {}).get("us-gaap", {})

                cash_val, cash_date = _find_fact(us_gaap, CASH_TAGS)
                sec_val, sec_date = _find_fact(us_gaap, SECURITIES_TAGS)
                debt_val, debt_date = _find_fact(us_gaap, DEBT_TAGS)
                shares_val, shares_date = _find_fact(us_gaap, SHARES_TAGS)
                burn_val, burn_date = _find_fact(us_gaap, OPERATING_CASH_TAGS)

                result.cash_usd_m = (cash_val or 0) / 1_000_000 if cash_val else None
                result.marketable_securities_usd_m = (sec_val or 0) / 1_000_000 if sec_val else None
                result.total_debt_usd_m = (debt_val or 0) / 1_000_000 if debt_val else None
                result.basic_shares_m = shares_val / 1_000_000 if shares_val else None

                if burn_val is not None:
                    result.quarterly_burn_usd_m = abs(burn_val) / 1_000_000

                dates = [d for d in (cash_date, sec_date, debt_date, shares_date, burn_date) if d]
                result.source_filing_date = max(dates) if dates else ""
                result.source_filing = f"SEC EDGAR companyfacts CIK {cik_int} ({entity_name})"

                notes = ["Cash, debt, shares pulled from latest 10-Q/10-K XBRL."]
                total_liquidity = (result.cash_usd_m or 0) + (result.marketable_securities_usd_m or 0)
                net_cash = total_liquidity - (result.total_debt_usd_m or 0)
                if result.quarterly_burn_usd_m is not None and result.quarterly_burn_usd_m > 0:
                    implied_runway = round((total_liquidity / result.quarterly_burn_usd_m) * 3, 1)
                    notes.append(
                        f"Quarterly operating cash burn: ${result.quarterly_burn_usd_m:.1f}M (cash flow statement). "
                        f"Total liquidity ${total_liquidity:,.1f}M less ${result.total_debt_usd_m or 0:,.1f}M debt = "
                        f"net cash ${net_cash:,.1f}M; implied runway ~{implied_runway} months at current burn."
                    )
                else:
                    notes.append("Quarterly operating cash burn not found in XBRL; using estimate.")
                if result.basic_shares_m is not None:
                    notes.append(f"Basic shares outstanding: {result.basic_shares_m:,.1f}M (use fully diluted for per-share math).")
                result.extraction_note = " ".join(notes)

        except Exception as exc:
            result.extraction_note = f"SEC financials extraction failed: {exc}"

        return AgentResult(data=result, source="SEC EDGAR XBRL", note=result.extraction_note)
