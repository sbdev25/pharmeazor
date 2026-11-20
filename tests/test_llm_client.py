from unittest.mock import MagicMock, patch

import pytest

from pharmeazor.llm.cache import request_hash
from pharmeazor.llm.client import GroqClient, LLMError


def fake_response(status=200, text="OK", tokens=12, headers=None):
    r = MagicMock()
    r.status_code = status
    r.ok = status == 200
    r.content = b"x"
    r.headers = headers or {}
    r.text = "error body"
    r.json.return_value = {
        "choices": [{"message": {"content": text}}],
        "usage": {"total_tokens": tokens},
    }
    return r


@pytest.fixture
def client(tmp_path):
    return GroqClient(api_key="test-key", model="test-model", cache_dir=tmp_path, min_interval=0)


def test_second_identical_call_is_cached(client):
    with patch("pharmeazor.llm.client.requests.post", return_value=fake_response()) as post:
        first = client.chat("Reply only: OK")
        second = client.chat("Reply only: OK")
    assert first["cached"] is False
    assert second["cached"] is True
    assert second["text"] == "OK"
    assert post.call_count == 1


def test_call_counter(client):
    with patch("pharmeazor.llm.client.requests.post", return_value=fake_response(tokens=30)):
        client.chat("question A")
        client.chat("question B")
        client.chat("question A")  # cache hit, not counted
    stats = client.cache.stats()
    assert stats["calls_total"] == 2
    assert stats["tokens_total"] == 60


def test_429_is_retried_then_succeeds(client):
    responses = [fake_response(429), fake_response(200, text="done")]
    with (
        patch("pharmeazor.llm.client.requests.post", side_effect=responses),
        patch("pharmeazor.llm.client.time.sleep"),
    ):
        out = client.chat("hello")
    assert out["text"] == "done"


def test_429_gives_up_after_max_retries(client):
    with (
        patch("pharmeazor.llm.client.requests.post", return_value=fake_response(429)) as post,
        patch("pharmeazor.llm.client.time.sleep"),
    ):
        with pytest.raises(LLMError):
            client.chat("hello")
    assert post.call_count == client.max_retries + 1


def test_401_fails_immediately(client):
    with patch("pharmeazor.llm.client.requests.post", return_value=fake_response(401)) as post:
        with pytest.raises(LLMError):
            client.chat("hello")
    assert post.call_count == 1


def test_missing_key_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    c = GroqClient(api_key="", cache_dir=tmp_path, min_interval=0)
    c.api_key = ""
    with pytest.raises(LLMError):
        c.chat("hello")


def test_too_large_request_refused(client):
    with pytest.raises(ValueError):
        client.chat("x" * 20000)


def test_hash_ignores_key_order():
    assert request_hash({"a": 1, "b": 2}) == request_hash({"b": 2, "a": 1})
