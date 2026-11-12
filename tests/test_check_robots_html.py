# tests/test_check_robots_html.py
from scripts import check_robots as cr


def test_is_html_detects_doctype_and_html_tag():
    assert cr.is_html("\n<!DOCTYPE html>\n<html lang='en'>")
    assert cr.is_html("  <html><head></head></html>")


def test_is_html_false_for_real_robots_text():
    assert not cr.is_html("User-agent: *\nDisallow: /archives/\n")


def test_save_evidence_valid_keeps_text(tmp_path, monkeypatch):
    monkeypatch.setattr(cr, "EVIDENCE_DIR", tmp_path)
    p = cr.save_evidence("x", "https://a.example", 200, "User-agent: *\nDisallow: /a/\n")
    content = p.read_text(encoding="utf-8")
    assert "Disallow: /a/" in content
    assert "VALID ROBOTS.TXT: NO" not in content


def test_save_evidence_invalid_html_is_truncated_and_flagged(tmp_path, monkeypatch):
    monkeypatch.setattr(cr, "EVIDENCE_DIR", tmp_path)
    html = "<!DOCTYPE html><html>" + "x" * 5000
    p = cr.save_evidence(
        "x",
        "https://a.example",
        200,
        html,
        final_url="https://a.example/home",
        content_type="text/html; charset=utf-8",
        redirects=[(302, "/home")],
        valid=False,
    )
    content = p.read_text(encoding="utf-8")
    assert "VALID ROBOTS.TXT: NO" in content
    assert "Final URL: https://a.example/home" in content
    assert "Redirects: 302 /home" in content
    assert len(content) < 1000


def test_save_evidence_nonstandard_path_in_url_line(tmp_path, monkeypatch):
    monkeypatch.setattr(cr, "EVIDENCE_DIR", tmp_path)
    p = cr.save_evidence(
        "x", "https://a.example", 200, "User-agent: *\n", robots_path="/app/robots.txt"
    )
    assert "URL: https://a.example/app/robots.txt" in p.read_text(encoding="utf-8")
