"""Disk cache and call log for LLM requests.

One JSON file per request, named by the SHA-256 of the request.
Every real network call is appended to a JSON Lines log (the call counter).
"""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def request_hash(payload: dict[str, Any]) -> str:
    """Stable SHA-256 of a request payload (key order does not matter)."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class LLMCache:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = Path(cache_dir)
        self.responses_dir = self.cache_dir / "llm_responses"
        self.calls_log = self.cache_dir / "llm_calls.jsonl"
        self.responses_dir.mkdir(parents=True, exist_ok=True)

    def get(self, key: str) -> dict[str, Any] | None:
        path = self.responses_dir / f"{key}.json"
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            logger.warning("Corrupted cache file ignored: %s", path.name)
            return None

    def put(self, key: str, response: dict[str, Any]) -> None:
        path = self.responses_dir / f"{key}.json"
        path.write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding="utf-8")

    def log_call(self, key: str, model: str, total_tokens: int, status: int) -> None:
        """Append one line per REAL network call (cache hits are not logged)."""
        entry = {
            "ts": datetime.now(UTC).isoformat(),
            "key": key,
            "model": model,
            "total_tokens": total_tokens,
            "status": status,
        }
        with self.calls_log.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def stats(self) -> dict[str, int]:
        """Counts for the report: calls today, calls total, tokens today, tokens total."""
        today = datetime.now(UTC).date().isoformat()
        calls_total = calls_today = tokens_total = tokens_today = 0
        if self.calls_log.exists():
            for line in self.calls_log.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                e = json.loads(line)
                if e.get("status") != 200:
                    continue
                calls_total += 1
                tokens_total += int(e.get("total_tokens", 0))
                if e["ts"].startswith(today):
                    calls_today += 1
                    tokens_today += int(e.get("total_tokens", 0))
        return {
            "calls_today": calls_today,
            "calls_total": calls_total,
            "tokens_today": tokens_today,
            "tokens_total": tokens_total,
        }
