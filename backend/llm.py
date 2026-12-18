"""Minimal LLM JSON completion wrapper (Gemini primary, Anthropic secondary)."""

import json
import os
import re
from typing import Any

import httpx

import config  # noqa: F401  # Ensure backend/.env is loaded once at startup without re-overwriting test envs.

_GEMINI_MODEL = "gemini-3.5-flash-lite"
_GEMINI_URL = (
    f"https://generativelanguage.googleapis.com/v1beta/models/{_GEMINI_MODEL}:generateContent"
)
_ANTHROPIC_MODEL = "claude-haiku-4-5-20251001"
_ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"

_TIMEOUT_SECONDS = 15.0
_MAX_OUTPUT_TOKENS = 256
_MAX_ATTEMPTS = 2  # Initial try + at most one retry.


def _strip_code_fences(raw: str) -> str:
    text = raw.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return text


def _parse_json_text(raw: str) -> Any:
    cleaned = _strip_code_fences(raw)
    return json.loads(cleaned)


def _call_gemini(system: str, user: str, api_key: str) -> Any:
    payload = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": _MAX_OUTPUT_TOKENS,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }

    last_error: Exception | None = None
    with httpx.Client(timeout=_TIMEOUT_SECONDS) as client:
        for attempt in range(_MAX_ATTEMPTS):
            try:
                resp = client.post(_GEMINI_URL, headers=headers, json=payload)
            except httpx.HTTPError as exc:
                last_error = exc
                continue

            if resp.status_code in (429, 500, 502, 503, 504) and attempt + 1 < _MAX_ATTEMPTS:
                last_error = RuntimeError(f"Gemini transient HTTP {resp.status_code}")
                continue
            if resp.status_code >= 400:
                raise RuntimeError(f"Gemini request failed with HTTP {resp.status_code}")

            body = resp.json()
            candidates = body.get("candidates") or []
            if not candidates:
                raise RuntimeError("Gemini returned no candidates")
            parts = candidates[0].get("content", {}).get("parts") or []
            text = "".join(str(p.get("text", "")) for p in parts if isinstance(p, dict))
            if not text.strip():
                raise RuntimeError("Gemini returned empty response text")
            return _parse_json_text(text)

    raise RuntimeError("Gemini request failed after retry") from last_error


def _call_anthropic(system: str, user: str, api_key: str) -> Any:
    payload = {
        "model": _ANTHROPIC_MODEL,
        "max_tokens": _MAX_OUTPUT_TOKENS,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    headers = {
        "Content-Type": "application/json",
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
    }

    last_error: Exception | None = None
    with httpx.Client(timeout=_TIMEOUT_SECONDS) as client:
        for attempt in range(_MAX_ATTEMPTS):
            try:
                resp = client.post(_ANTHROPIC_URL, headers=headers, json=payload)
            except httpx.HTTPError as exc:
                last_error = exc
                continue

            if resp.status_code in (429, 500, 502, 503, 504) and attempt + 1 < _MAX_ATTEMPTS:
                last_error = RuntimeError(f"Anthropic transient HTTP {resp.status_code}")
                continue
            if resp.status_code >= 400:
                raise RuntimeError(f"Anthropic request failed with HTTP {resp.status_code}")

            body = resp.json()
            blocks = body.get("content") or []
            text = "".join(
                str(b.get("text", ""))
                for b in blocks
                if isinstance(b, dict) and b.get("type") == "text"
            )
            if not text.strip():
                raise RuntimeError("Anthropic returned empty response text")
            return _parse_json_text(text)

    raise RuntimeError("Anthropic request failed after retry") from last_error


def complete_json(system: str, user: str) -> Any:
    """Call Gemini (primary) or Anthropic (secondary) and return parsed JSON."""
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        return _call_gemini(system, user, gemini_key)

    anthropic_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if anthropic_key:
        return _call_anthropic(system, user, anthropic_key)

    raise RuntimeError("No LLM API key configured")
