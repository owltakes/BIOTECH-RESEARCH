# Biotech Multi-Agent Research Engine

Multi-agent biotech diligence engine that produces dynamic bull/base/bear valuations using PoS-based models across financials, clinical, safety, IP, management, commercial, catalysts, insiders, runway, deals, and residual value.


Minimal-UI multi-agent biotech research tool that pulls live **SEC EDGAR** filings and **ClinicalTrials.gov** protocols, then produces structured dossiers with:
- Multibagger & Risk/Reward (R/R) screening
- Balance Sheet & dilution (`S-3`/`ATM`/`10-Q`) analysis
- Clinical trial design & endpoint breakdowns
- Explicit **Assumptions Ledger**
- **If X → Then Y** conditional scenario trees
- **Red-Team / Skeptic** notes
- Plain-English **Jargon Glossary**
- Interactive **"What If"** follow-up questions
- Direct clickable source links

## Quick Start

```powershell
pip install -r requirements.txt
copy .env.example .env   # optional: add GEMINI_API_KEY or OPENAI_API_KEY
uvicorn backend.main:app --reload
```

Then open `http://127.0.0.1:8000` in your browser.
- Without an API key, the engine runs in **heuristic mode** using live SEC EDGAR + ClinicalTrials.gov metadata.
- With `GEMINI_API_KEY` or `OPENAI_API_KEY` set in `.env`, the orchestrator upgrades synthesis and follow-up Q&A to full LLM reasoning.
