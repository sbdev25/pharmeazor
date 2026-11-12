# scripts/check_robots.py
"""Check a site's robots.txt for chosen paths and save dated evidence.

Usage:
    python -m scripts.check_robots --name ministry --base https://DOMAIN --paths /path1 /path2

This script only downloads robots.txt. It never fetches the tested pages.
It records the final URL, redirects and Content-Type, and refuses to treat
an HTML page as a robots.txt file ("allowed" would be misleading).
"""

import argparse
import logging
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.robotparser import RobotFileParser

import requests

AGENT = "PharmeazorStudentBot"
USER_AGENT = f"{AGENT}/0.1 (university student project, Constantine 2)"
EVIDENCE_DIR = Path("docs/evidence")
STANDARD_ROBOTS_PATH = "/robots.txt"

log = logging.getLogger("check_robots")


@dataclass
class FetchResult:
    status: int
    text: str
    final_url: str
    content_type: str
    redirects: list[tuple[int, str]] = field(default_factory=list)


def is_html(text: str) -> bool:
    """True if the text looks like an HTML page rather than a robots.txt file."""
    head = text.lstrip("\ufeff \t\r\n")[:500].lower()
    return head.startswith("<!doctype") or head.startswith("<html") or "<html" in head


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
    url = base.rstrip("/") + STANDARD_ROBOTS_PATH
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    return resp.status_code, resp.text if resp.status_code == 200 else ""


def fetch_robots_detailed(base: str, robots_path: str = STANDARD_ROBOTS_PATH) -> FetchResult:
    """One GET of the robots file, recording final URL, redirects, Content-Type."""
    url = base.rstrip("/") + robots_path
    resp = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
    return FetchResult(
        status=resp.status_code,
        text=resp.text if resp.status_code == 200 else "",
        final_url=resp.url,
        content_type=resp.headers.get("Content-Type", ""),
        redirects=[(h.status_code, h.headers.get("Location", "")) for h in resp.history],
    )


def save_evidence(
    name: str,
    base: str,
    status: int,
    text: str,
    *,
    robots_path: str = STANDARD_ROBOTS_PATH,
    final_url: str | None = None,
    content_type: str | None = None,
    redirects: list[tuple[int, str]] | None = None,
    valid: bool = True,
) -> Path:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()
    path = EVIDENCE_DIR / f"{name}_robots_{today}.txt"
    lines = [
        f"URL: {base.rstrip('/')}{robots_path}",
        f"Checked on: {today}",
        f"HTTP status: {status}",
    ]
    if final_url is not None:
        lines.append(f"Final URL: {final_url}")
    if content_type is not None:
        lines.append(f"Content-Type: {content_type}")
    if redirects:
        lines.append("Redirects: " + " -> ".join(f"{code} {loc}" for code, loc in redirects))
    body = text
    if not valid:
        lines.append("VALID ROBOTS.TXT: NO (HTML page or empty body returned; no rules found)")
        body = "[body not stored in full; first 200 characters follow]\n" + text[:200]
    header = "\n".join(lines) + f"\n{'-' * 40}\n"
    path.write_text(header + body, encoding="utf-8")
    return path


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="short source name, e.g. ministry")
    parser.add_argument("--base", required=True, help="site root, e.g. https://example.com")
    parser.add_argument("--paths", nargs="+", required=True, help="paths to test, start with /")
    parser.add_argument(
        "--robots-path",
        default=STANDARD_ROBOTS_PATH,
        help="NON-STANDARD location of a robots file, recorded as a note only",
    )
    args = parser.parse_args()

    if not args.base.startswith(("http://", "https://")):
        log.error("--base must start with http:// or https://")
        return 1

    try:
        res = fetch_robots_detailed(args.base, args.robots_path)
    except requests.RequestException as exc:
        log.error("Could not fetch robots.txt: %s", exc)
        return 1

    standard = args.robots_path == STANDARD_ROBOTS_PATH
    valid = not (res.status == 200 and (not res.text.strip() or is_html(res.text)))
    evidence = save_evidence(
        args.name,
        args.base,
        res.status,
        res.text,
        robots_path=args.robots_path,
        final_url=res.final_url,
        content_type=res.content_type,
        redirects=res.redirects,
        valid=valid,
    )

    log.info("HTTP status of robots file: %s", res.status)
    log.info("Final URL: %s", res.final_url)
    log.info("Content-Type: %s", res.content_type or "none")
    if res.redirects:
        log.info("Redirects: %s", " -> ".join(f"{c} {loc}" for c, loc in res.redirects))
    log.info("Evidence saved: %s", evidence)

    if not standard:
        log.warning(
            "NON-STANDARD location (%s): compliant crawlers read only %s. "
            "Recorded as a note, not as a verdict and not as permission.",
            args.robots_path,
            STANDARD_ROBOTS_PATH,
        )
        return 0
    if not valid:
        log.warning(
            "NO VALID robots.txt (HTML page or empty body, possibly after a redirect). "
            "No rules found. This is NOT permission: read the terms of use."
        )
        return 0

    results, delay = evaluate(res.text, args.base, args.paths, res.status)
    log.info("Crawl-delay for %s: %s", AGENT, delay if delay is not None else "none stated")
    log.info("%-50s %s", "PATH", "RESULT")
    for path, allowed in results:
        log.info("%-50s %s", path, "allowed by robots.txt" if allowed else "BLOCKED by robots.txt")
    log.info("Reminder: 'allowed' here is not permission. Read the terms of use too.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
