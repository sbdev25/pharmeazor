"""Groq client for the common model (openai/gpt-oss-120b).

Rules (teacher): one model for everyone, no fallback to another model or
provider, only public texts, cache every answer, report the number of calls.
The API key is read from the GROQ_API_KEY environment variable only.
"""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

from pharmeazor.llm.cache import LLMCache, request_hash

logger = logging.getLogger(__name__)

API_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_PROMPT_TOKENS_ESTIMATE = 4000  # teacher: keep each call under ~4,000 tokens


class LLMError(RuntimeError):
    """Raised when the API call fails for good (no fallback model is tried)."""


def estimate_tokens(text: str) -> int:
    """Rough estimate (about 4 characters per token). Only a safety guard."""
    return max(1, len(text) // 4)


class GroqClient:
    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        cache_dir: str | Path | None = None,
        min_interval: float | None = None,
        max_retries: int | None = None,
        timeout: int = 60,
    ) -> None:
        load_dotenv()
        self.api_key = api_key or os.environ.get("GROQ_API_KEY", "")
        self.model = model or os.environ.get("LLM_MODEL", DEFAULT_MODEL)
        self.min_interval = (
            min_interval
            if min_interval is not None
            else float(os.environ.get("LLM_MIN_INTERVAL_SECONDS", "5"))
        )
        self.max_retries = (
            max_retries if max_retries is not None else int(os.environ.get("LLM_MAX_RETRIES", "3"))
        )
        self.timeout = timeout
        self.cache = LLMCache(Path(cache_dir or os.environ.get("LLM_CACHE_DIR", "data/cache")))
        self._last_call = 0.0

    def _pause(self) -> None:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)

    def chat(
        self,
        prompt: str,
        system: str | None = None,
        max_tokens: int = 800,
        temperature: float = 0.0,
    ) -> dict[str, Any]:
        """Send one prompt. Returns {"text", "cached", "total_tokens"}.

        An identical request is served from the disk cache (no network call).
        """
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        size = sum(estimate_tokens(m["content"]) for m in messages) + max_tokens
        if size > MAX_PROMPT_TOKENS_ESTIMATE:
            raise ValueError(
                f"Request too large (~{size} tokens). Split the text: limit is "
                f"~{MAX_PROMPT_TOKENS_ESTIMATE} tokens per call."
            )

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        key = request_hash(payload)

        hit = self.cache.get(key)
        if hit is not None:
            logger.info("Cache hit %s", key[:12])
            return {**hit, "cached": True}

        if not self.api_key:
            raise LLMError("GROQ_API_KEY is not set (put it in your local .env).")

        data = self._post_with_retries(payload, key)
        usage = data.get("usage", {})
        result = {
            "text": data["choices"][0]["message"]["content"],
            "total_tokens": int(usage.get("total_tokens", 0)),
        }
        self.cache.put(key, result)
        return {**result, "cached": False}

    def _post_with_retries(self, payload: dict[str, Any], key: str) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        attempts = self.max_retries + 1
        for attempt in range(1, attempts + 1):
            self._pause()
            try:
                r = requests.post(API_URL, headers=headers, json=payload, timeout=self.timeout)
            except requests.RequestException as exc:
                self._last_call = time.monotonic()
                logger.warning("Network error (attempt %d): %s", attempt, exc)
                if attempt == attempts:
                    raise LLMError(f"Network error after {attempt} attempts") from exc
                time.sleep(self.min_interval * attempt)
                continue

            self._last_call = time.monotonic()
            data = r.json() if r.content else {}
            tokens = int(data.get("usage", {}).get("total_tokens", 0)) if r.ok else 0
            self.cache.log_call(key, self.model, tokens, r.status_code)

            if r.status_code == 200:
                return data
            if r.status_code == 401:
                raise LLMError("401: wrong or revoked API key.")
            if r.status_code == 429 or r.status_code >= 500:
                logger.warning("HTTP %d (attempt %d/%d)", r.status_code, attempt, attempts)
                if attempt == attempts:
                    break
                retry_after = r.headers.get("retry-after")
                delay = float(retry_after) if retry_after else 10.0 * attempt
                time.sleep(delay)
                continue
            raise LLMError(f"HTTP {r.status_code}: {r.text[:200]}")

        raise LLMError(
            "Request failed after retries. Tell the teacher; do NOT switch model or provider."
        )
