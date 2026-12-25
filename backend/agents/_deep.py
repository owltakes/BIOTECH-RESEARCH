"""Shared helpers for deep, equity-research-grade agent analysis."""

from __future__ import annotations

from typing import Any, Iterable


def fmt_m(v: float | None, digits: int = 1) -> str:
    """Format a USD-millions value."""
    if v is None:
        return "n/a"
    return f"${v:,.{digits}f}M"


def fmt_x(v: float | None, digits: int = 2) -> str:
    if v is None:
        return "n/a"
    return f"{v:,.{digits}f}x"


def _web_lines(results: Iterable[dict[str, Any]], limit: int = 5, snippet: int = 220) -> str:
    lines = []
    for w in list(results)[:limit]:
        title = w.get("title", "Untitled")
        link = w.get("link", "")
        snip = (w.get("snippet", "") or "")[:snippet]
        lines.append(f"- {title} — {snip} ({link})" if link else f"- {title} — {snip}")
    return "\n".join(lines) or "No web results (search not configured)."


def web_context(results: Iterable[dict[str, Any]], limit: int = 5) -> str:
    return _web_lines(results, limit=limit)


def pct(x: float | None, digits: int = 1) -> str:
    if x is None:
        return "n/a"
    return f"{x:,.{digits}f}%"


def num(x: float | None, digits: int = 0) -> str:
    if x is None:
        return "n/a"
    return f"{x:,.{digits}f}"
