"""Tests for the model-alone call, with a fake model."""

from pharmeazor.answer.llm_only import SYSTEM, ask_model_alone


class FakeLLM:
    def __init__(self, text):
        self.text = text
        self.seen = []

    def chat(self, prompt, system=None, max_tokens=800, temperature=0.0):
        self.seen.append((prompt, system))
        return {"text": self.text, "cached": True}


def test_question_goes_alone_and_result_is_never_verified() -> None:
    llm = FakeLLM("  une reponse  ")
    result = ask_model_alone("ma question", llm)
    assert llm.seen == [("ma question", SYSTEM)]
    assert result == {"answer": "une reponse", "cached": True, "verified": False}


def test_empty_reply_is_labelled() -> None:
    assert ask_model_alone("q", FakeLLM("   "))["answer"] == "(r\u00e9ponse vide)"
