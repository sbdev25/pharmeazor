"""Smoke test: python -m pharmeazor.llm  (add 'stats' to show the call counter)."""

from __future__ import annotations

import logging
import sys

from pharmeazor.llm.client import GroqClient

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


def main() -> None:
    client = GroqClient()
    if len(sys.argv) > 1 and sys.argv[1] == "stats":
        print(client.cache.stats())
        return
    for i in (1, 2):
        out = client.chat("Reply only: OK", max_tokens=300)
        print(f"call {i}: text={out['text']!r} cached={out['cached']}")
    print(client.cache.stats())


if __name__ == "__main__":
    main()
