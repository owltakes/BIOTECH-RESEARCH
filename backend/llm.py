"""LLM client abstraction — Gemini and OpenAI REST clients with deep/flash model routing."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

from backend.config import settings


async def call_llm_json(
    system_prompt: str,
    user_prompt: str,
    deep: bool = False,
) -> dict[str, Any] | None:
    """Call Gemini or OpenAI REST API and parse JSON response. Returns None if unavailable."""
    provider = settings.llm_provider()

    if provider == "gemini":
        out = await _call_gemini(system_prompt, user_prompt, deep)
        if not out and not deep:
            out = await _call_gemini(system_prompt, user_prompt, True)
        return out

    if provider == "openai":
        return await _call_openai(system_prompt, user_prompt)

    return None


async def _call_gemini(
    system_prompt: str,
    user_prompt: str,
    deep: bool,
) -> dict[str, Any] | None:
    key = settings.GEMINI_API_KEY or ""
    model = settings.GEMINI_DEEP_MODEL if deep else settings.GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return json.loads(text)
    except Exception:
        return None


async def _call_openai(
    system_prompt: str,
    user_prompt: str,
) -> dict[str, Any] | None:
    key = settings.OPENAI_API_KEY or ""
    model = settings.OPENAI_MODEL
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            text = r.json()["choices"][0]["message"]["content"]
            return json.loads(text)
    except Exception:
        return None


async def call_llm_text(
    system_prompt: str,
    user_prompt: str,
    deep: bool = False,
) -> str | None:
    """Call LLM and return raw text. Falls back to deep model if primary fails."""
    provider = settings.llm_provider()

    if provider == "gemini":
        out = await _call_gemini_text(system_prompt, user_prompt, deep)
        if not out and not deep:
            out = await _call_gemini_text(system_prompt, user_prompt, True)
        return out

    if provider == "openai":
        out = await _call_openai_text(system_prompt, user_prompt)
        return out

    return None


async def _call_gemini_text(
    system_prompt: str,
    user_prompt: str,
    deep: bool,
) -> str | None:
    key = settings.GEMINI_API_KEY or ""
    model = settings.GEMINI_DEEP_MODEL if deep else settings.GEMINI_MODEL
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2},
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, json=payload)
            r.raise_for_status()
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None


async def _call_openai_text(
    system_prompt: str,
    user_prompt: str,
) -> str | None:
    key = settings.OPENAI_API_KEY or ""
    model = settings.OPENAI_MODEL
    url = "https://api.openai.com/v1/chat/completions"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
    }
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
    except Exception:
        return None
