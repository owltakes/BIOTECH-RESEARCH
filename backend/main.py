"""FastAPI entry point for the Biotech Multi-Agent Research Engine."""

from __future__ import annotations

import asyncio
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from typing import Any, Literal
from pydantic import BaseModel

from backend.config import settings
from backend.pipeline import ResearchPipeline
from backend.schemas import Dossier, FollowUpRequest, FollowUpResponse, RunRequest
from backend.store import SavedThesis, delete_thesis, list_theses, save_decision

load_dotenv()

app = FastAPI(title=settings.APP_TITLE, version=settings.APP_VERSION)

pipeline = ResearchPipeline()

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


class ThesisDecisionRequest(BaseModel):
    company_name: str
    ticker: str
    status: Literal["accepted", "rejected"]
    note: str = ""
    dossier: dict[str, Any]


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "llm_provider": settings.llm_provider()}


@app.post("/api/run", response_model=list[Dossier])
async def run_engine(req: RunRequest) -> list[Dossier]:
    tickers = [t.strip().upper() for t in req.tickers if t.strip()][:10]
    tasks = [pipeline.run(t, mode=req.mode) for t in tickers]
    return await asyncio.gather(*tasks)


@app.post("/api/followup", response_model=FollowUpResponse)
async def follow_up(req: FollowUpRequest) -> FollowUpResponse:
    return await pipeline.follow_up(req.ticker, req.question, req.dossier)


@app.get("/api/theses", response_model=list[SavedThesis])
async def get_theses(status: str | None = None) -> list[SavedThesis]:
    return list_theses(status=status)


@app.post("/api/theses", response_model=SavedThesis)
async def create_thesis_decision(req: ThesisDecisionRequest) -> SavedThesis:
    return save_decision(
        company_name=req.company_name,
        ticker=req.ticker,
        status=req.status,
        note=req.note,
        dossier=req.dossier,
    )


@app.delete("/api/theses/{thesis_id}")
async def remove_thesis(thesis_id: str) -> dict[str, bool]:
    return {"deleted": delete_thesis(thesis_id)}


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))
