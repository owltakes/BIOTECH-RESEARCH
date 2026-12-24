from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel

STORE_PATH = Path(__file__).resolve().parent.parent / "data" / "theses.json"


class SavedThesis(BaseModel):
    id: str
    company_name: str
    ticker: str
    status: Literal["accepted", "rejected"]
    note: str = ""
    decided_at: str
    rr_rating: str
    multibagger_score: int
    executive_summary: str
    dossier: dict[str, Any]


def _load_all() -> list[dict[str, Any]]:
    if not STORE_PATH.exists():
        return []
    try:
        return json.loads(STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_all(items: list[dict[str, Any]]) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STORE_PATH.write_text(json.dumps(items, indent=2), encoding="utf-8")


def list_theses(status: str | None = None) -> list[SavedThesis]:
    items = _load_all()
    if status in ("accepted", "rejected"):
        items = [x for x in items if x.get("status") == status]
    return [SavedThesis(**x) for x in items]


def save_decision(
    company_name: str,
    ticker: str,
    status: Literal["accepted", "rejected"],
    note: str,
    dossier: dict[str, Any],
) -> SavedThesis:
    items = _load_all()
    now = datetime.now(timezone.utc).isoformat()
    thesis_id = f"{ticker.upper()}-{int(datetime.now(timezone.utc).timestamp())}"
    entry = SavedThesis(
        id=thesis_id,
        company_name=company_name,
        ticker=ticker.upper(),
        status=status,
        note=note.strip(),
        decided_at=now,
        rr_rating=str(dossier.get("rr_rating", "Needs Data")),
        multibagger_score=int(dossier.get("multibagger_score", 50)),
        executive_summary=str(dossier.get("executive_summary", "")),
        dossier=dossier,
    )
    items.insert(0, entry.model_dump())
    _save_all(items)
    return entry


def delete_thesis(thesis_id: str) -> bool:
    items = _load_all()
    new_items = [x for x in items if x.get("id") != thesis_id]
    if len(new_items) == len(items):
        return False
    _save_all(new_items)
    return True
