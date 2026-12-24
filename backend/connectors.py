from __future__ import annotations

import os
from typing import Any
import httpx

from backend.schemas import SourceLink, TrialSummary

SEC_USER_AGENT = os.getenv(
    "SEC_USER_AGENT", "BiotechResearchEngine/1.0 (contact@example.com)"
)


async def fetch_sec_company_and_filings(ticker: str) -> dict[str, Any]:
    """Resolve ticker -> CIK and fetch recent 10-K/10-Q/8-K/S-3 filings from SEC EDGAR."""
    ticker_upper = ticker.upper().strip()
    headers = {"User-Agent": SEC_USER_AGENT, "Accept": "application/json"}
    result: dict[str, Any] = {
        "ticker": ticker_upper,
        "company_name": ticker_upper,
        "cik": None,
        "filings": [],
        "error": None,
    }
    try:
        async with httpx.AsyncClient(timeout=10.0, headers=headers) as client:
            resp = await client.get("https://www.sec.gov/files/company_tickers.json")
            resp.raise_for_status()
            data = resp.json()
            cik_padded = None
            for entry in data.values():
                if str(entry.get("ticker", "")).upper() == ticker_upper:
                    cik_padded = str(entry["cik_str"]).zfill(10)
                    result["company_name"] = entry.get("title", ticker_upper)
                    result["cik"] = cik_padded
                    break

            if not cik_padded:
                return result

            sub_resp = await client.get(
                f"https://data.sec.gov/submissions/CIK{cik_padded}.json"
            )
            sub_resp.raise_for_status()
            sub_data = sub_resp.json()
            recent = sub_data.get("filings", {}).get("recent", {})
            forms = recent.get("form", [])
            dates = recent.get("filingDate", [])
            accessions = recent.get("accessionNumber", [])
            primary_docs = recent.get("primaryDocument", [])

            filings: list[SourceLink] = []
            for form, fdate, acc, doc in zip(forms, dates, accessions, primary_docs):
                if form in ("10-K", "10-Q", "8-K", "S-3", "S-3ASR"):
                    acc_nodash = acc.replace("-", "")
                    cik_int = str(int(cik_padded))
                    url = f"https://www.sec.gov/Archives/edgar/data/{cik_int}/{acc_nodash}/{doc}"
                    filings.append(
                        SourceLink(
                            label=f"SEC {form} ({fdate})",
                            url=url,
                            category="SEC",
                        )
                    )
                if len(filings) >= 6:
                    break
            result["filings"] = filings
    except Exception as exc:
        result["error"] = str(exc)
    return result


async def fetch_clinical_trials(query_term: str, max_results: int = 5) -> list[TrialSummary]:
    """Search ClinicalTrials.gov API v2 for active/recent studies matching company/drug."""
    trials: list[TrialSummary] = []
    params = {
        "query.term": query_term,
        "pageSize": max_results,
        "sort": "LastUpdatePostDate:desc",
    }
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get("https://clinicaltrials.gov/api/v2/studies", params=params)
            resp.raise_for_status()
            data = resp.json()
            for study in data.get("studies", []):
                proto = study.get("protocolSection", {})
                ident = proto.get("identificationModule", {})
                status_mod = proto.get("statusModule", {})
                design_mod = proto.get("designModule", {})
                cond_mod = proto.get("conditionsModule", {})
                arms_mod = proto.get("armsInterventionsModule", {})
                out_mod = proto.get("outcomesModule", {})

                nct_id = ident.get("nctId", "")
                title = ident.get("briefTitle", "Untitled Study")
                phases = design_mod.get("phases", [])
                phase_str = ", ".join(phases) if phases else "Phase N/A"
                status = status_mod.get("overallStatus", "UNKNOWN")
                enroll_info = design_mod.get("enrollmentInfo", {})
                enrollment = enroll_info.get("count")

                design_info = design_mod.get("designInfo", {})
                alloc = design_info.get("allocation", "")
                masking = design_info.get("maskingInfo", {}).get("masking", "")
                design_parts = [p for p in [alloc, masking] if p]
                study_design = " · ".join(design_parts) if design_parts else "Not specified"

                primary_outcomes = [
                    o.get("measure", "")
                    for o in out_mod.get("primaryOutcomes", [])[:3]
                    if o.get("measure")
                ]
                interventions = [
                    i.get("name", "")
                    for i in arms_mod.get("interventions", [])[:3]
                    if i.get("name")
                ]
                comp_struct = status_mod.get("primaryCompletionDateStruct", {})
                completion_date = comp_struct.get("date")

                trials.append(
                    TrialSummary(
                        nct_id=nct_id,
                        title=title,
                        phase=phase_str,
                        status=status,
                        conditions=cond_mod.get("conditions", [])[:3],
                        interventions=interventions,
                        enrollment=enrollment,
                        primary_endpoints=primary_outcomes,
                        completion_date=completion_date,
                        study_design=study_design,
                        url=f"https://clinicaltrials.gov/study/{nct_id}" if nct_id else "",
                    )
                )
    except Exception:
        pass
    return trials
