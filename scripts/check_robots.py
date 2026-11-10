# scripts/check_robots.py
"""Check a site's robots.txt for chosen paths and save dated evidence.

Usage:
    python scripts/check_robots.py --name ministry --base https://DOMAIN --paths /path1 /path2

This script only downloads robots.txt. It never fetches the tested pages.
"""
import argparse
import logging
import sys
from datetime import date
from pathlib import Path
from urllib.robotparser import RobotFileParser

import requests

AGENT = "PharmeazorStudentBot"
USER_AGENT = f"{AGENT}/0.1 (university student project, Constantine 2)"
EVIDENCE_DIR = Path("docs/evidence")

log = logging.getLogger("check_robots")


def evaluate(
    robots_text: str, base: str, paths: list[str], status: int = 200, agent: str = AGENT
) -> tuple[list[tuple[str, bool]], float | None]:
    """Return ([(path, allowed)], crawl_delay) for the given robots.txt text.

    Follows urllib.robotparser conventions: 401/403 on robots.txt means
    everything is treated as disallowed; other 4xx means no rules (allow all).
    Allow-all here is NOT permission: terms of use still apply.
    """
    rp = RobotFileParser()
    if status in (401, 403):
        rp.disallow_all = True
    elif 400 <= status < 500:
        rp.allow_all = True
    else:
        rp.parse(robots_text.splitlines())
    base = base.rstrip("/")
    results = [(p, rp.can_fetch(agent, base + p)) for p in paths]
    return results, rp.crawl_delay(agent)


def fetch_robots(base: str) -> tuple[int, str]:
    url = base.rstrip("/") + "/robots.txt"
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    return resp.status_code, resp.text if resp.status_code == 200 else ""


def save_evidence(name: str, base: str, status: int, text: str) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    path = EVIDENCE_DIR / f"{name}_robots_{today}.txt"
    header = (
        f"URL: {base.rstrip('/')}/robots.txt\n"
        f"Checked on: {today}\n"
        f"HTTP status: {status}\n"
        f"{'-' * 40}\n"
    )
    path.write_text(header + text, encoding="utf-8")
    return path


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="short source name, e.g. ministry")
    parser.add_argument("--base", required=True, help="site root, e.g. https://example.com")
    parser.add_argument("--paths", nargs="+", required=True, help="paths to test, start with /")
    args = parser.parse_args()

    if not args.base.startswith(("http://", "https://")):
        log.error("--base must start with http:// or https://")
        return 1

    try:
        status, text = fetch_robots(args.base)
    except requests.RequestException as exc:
        log.error("Could not fetch robots.txt: %s", exc)
        return 1

    evidence = save_evidence(args.name, args.base, status, text)
    results, delay = evaluate(text, args.base, args.paths, status)

    log.info("HTTP status of robots.txt: %s", status)
    log.info("Evidence saved: %s", evidence)
    log.info("Crawl-delay for %s: %s", AGENT, delay if delay is not None else "none stated")
    log.info("%-50s %s", "PATH", "RESULT")
    for path, allowed in results:
        log.info("%-50s %s", path, "allowed by robots.txt" if allowed else "BLOCKED by robots.txt")
    log.info("Reminder: 'allowed' here is not permission. Read the terms of use too.")
    return 0


if __name__ == "__main__":
    sys.exit(main())