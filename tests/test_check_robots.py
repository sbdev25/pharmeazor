# tests/test_check_robots.py
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "check_robots", Path(__file__).parents[1] / "scripts" / "check_robots.py"
)
check_robots = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_robots)

# Fictional robots.txt, same one used in our practice exercise
SAMPLE = """User-agent: *
Disallow: /admin/
Disallow: /search
Crawl-delay: 5

User-agent: BadBot
Disallow: /
"""


def test_blocked_and_allowed_paths():
    results, delay = check_robots.evaluate(
        SAMPLE, "https://example.com", ["/admin/users", "/search?q=x", "/medicines/list"]
    )
    assert dict(results) == {
        "/admin/users": False,
        "/search?q=x": False,
        "/medicines/list": True,
    }
    assert delay == 5


def test_404_means_no_rules():
    results, _ = check_robots.evaluate("", "https://example.com", ["/anything"], status=404)
    assert results == [("/anything", True)]


def test_403_means_everything_blocked():
    results, _ = check_robots.evaluate("", "https://example.com", ["/anything"], status=403)
    assert results == [("/anything", False)]


def test_other_bot_block_does_not_apply_to_us():
    results, _ = check_robots.evaluate(SAMPLE, "https://example.com", ["/medicines/list"])
    assert results[0][1] is True
