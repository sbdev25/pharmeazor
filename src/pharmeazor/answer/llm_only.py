"""Model alone: the same question sent to the model with no passages and no checks.

Used only to compare with the assistant. The answer has no source, no quote check
and no number check, so it must never be shown as verified.
"""

from __future__ import annotations

from typing import Any

SYSTEM = "Tu r\u00e9ponds en fran\u00e7ais, de fa\u00e7on concise, \u00e0 la question pos\u00e9e."
MAX_OUTPUT_TOKENS = 1500


def ask_model_alone(question: str, llm: Any) -> dict[str, Any]:
    reply = llm.chat(question, system=SYSTEM, max_tokens=MAX_OUTPUT_TOKENS)
    text = str(reply.get("text", "")).strip()
    return {
        "answer": text or "(r\u00e9ponse vide)",
        "cached": bool(reply.get("cached")),
        "verified": False,
    }
