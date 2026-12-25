"""Shared SEC data helpers for agents."""

from __future__ import annotations

import os
from typing import Any

import httpx

SEC_USER_AGENT = os.getenv("SEC_USER_AGENT", "BiotechResearchEngine/1.0 (contact@example.com)")


def _pad_cik(cik: str) -> str:
    """SEC requires the 10-digit padded CIK; preserve leading zeros."""
    return cik if len(cik) == 10 else str(int(cik)).zfill(10)


async def fetch_recent_filings(cik: str, forms: tuple[str, ...] = ("10-K", "10-Q", "8-K", "S-3", "S-3ASR", "4", "DEF 14A"), limit: int = 8) -> list[dict[str, Any]]:
    """Fetch recent filing metadata (form, date, accession, primary doc) from SEC submissions API."""
    if not cik:
        return []
    cik_padded = _pad_cik(cik)
    headers = {"User-Agent": SEC_USER_AGENT, "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=12.0, headers=headers) as client:
            resp = await client.get(f"https://data.sec.gov/submissions/CIK{cik_padded}.json")
            resp.raise_for_status()
            data = resp.json()
            recent = data.get("filings", {}).get("recent", {})
            forms_list = recent.get("form", [])
            dates = recent.get("filingDate", [])
            accessions = recent.get("accessionNumber", [])
            docs = recent.get("primaryDocument", [])
            out: list[dict[str, Any]] = []
            for form, fdate, acc, doc in zip(forms_list, dates, accessions, docs):
                if form in forms:
                    out.append({"form": form, "date": fdate, "accession": acc, "document": doc})
                if len(out) >= limit:
                    break
            return out
    except Exception:
        return []


async def fetch_xbrl_summary(cik: str) -> dict[str, Any]:
    """Fetch key XBRL financials from companyfacts API (robust tag matching)."""
    if not cik:
        return {}
    cik_padded = _pad_cik(cik)
    headers = {"User-Agent": SEC_USER_AGENT, "Accept": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=15.0, headers=headers) as client:
            resp = await client.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_padded}.json")
            resp.raise_for_status()
            data = resp.json()
            us_gaap = data.get("facts", {}).get("us-gaap", {})

            def _find(tag_candidates: tuple[str, ...]) -> tuple[float | None, str | None]:
                best: tuple[float, str] | None = None
                # SEC structure: facts['us-gaap'][tag]['units'][unit_key] = [entries]
                for tag in tag_candidates:
                    tag_data = us_gaap.get(tag, {})
                    for unit_key in ("USD", "shares", "pure"):
                        unit_series = tag_data.get("units", {}).get(unit_key, [])
                        for entry in unit_series:
                            if entry.get("form") not in ("10-K", "10-Q", "10-K/A", "10-Q/A"):
                                continue
                            end = entry.get("end") or ""
                            if best is None or end > best[1]:
                                best = (float(entry.get("val", 0)), end)
                if best is None:
                    # Fallback: any form, most recent
                    for tag in tag_candidates:
                        tag_data = us_gaap.get(tag, {})
                        for unit_key in ("USD", "shares", "pure"):
                            unit_series = tag_data.get("units", {}).get(unit_key, [])
                            for entry in unit_series:
                                end = entry.get("end") or ""
                                if best is None or end > best[1]:
                                    best = (float(entry.get("val", 0)), end)
                return (best[0], best[1]) if best else (None, None)

            cash_val, cash_date = _find(("CashAndCashEquivalentsAtCarryingValue", "CashAndCashEquivalents"))
            sec_val, _ = _find(("MarketableSecurities", "ShortTermInvestments", "AvailableForSaleSecurities"))
            debt_val, _ = _find(("LongTermDebt", "LongTermDebtNoncurrent", "DebtCurrent", "ShortTermBorrowings"))
            burn_val, burn_date = _find((
                "NetCashProvidedByUsedInOperatingActivities",
                "NetCashProvidedByOperatingActivities",
                "NetCashUsedInOperatingActivities",
            ))
            shares_val, shares_date = _find(("CommonStockSharesOutstanding",))

            def _m(v: float | None) -> float | None:
                return (v or 0) / 1_000_000 if v else None

            return {
                "cash_usd_m": _m(cash_val),
                "marketable_securities_usd_m": _m(sec_val),
                "total_debt_usd_m": _m(debt_val),
                "quarterly_burn_usd_m": abs(_m(burn_val)) if burn_val is not None else None,
                "basic_shares_m": _m(shares_val),
                "source_date": max([d for d in (cash_date, burn_date, shares_date) if d], default=""),
            }
    except Exception:
        return {}
