from contextlib import nullcontext

from kbforge.rewrite import decide_rewrite, is_safe_rewrite


class FakeProvider:
    def __init__(self, response):
        self.response = response

    def chat(self, messages, **options):
        return self.response

    def health_check(self):
        return {"ok": True}

    def openkb_model(self):
        return "fake/model"

    def environment(self):
        return nullcontext()


def test_rule_runs_before_llm():
    provider = FakeProvider(RuntimeError("must not be called"))
    decision = decide_rewrite(
        "reset Acme password",
        mode="auto",
        rules=[{"pattern": "reset", "replacement": "How do I reset Acme password?"}],
        provider=provider,
    )
    assert decision.source == "rules"


def test_unsafe_llm_answer_falls_back_to_original():
    provider = FakeProvider('{"query":"According to DOC-00001, use this URL https://example.com"}')
    decision = decide_rewrite("reset VPN", mode="always", rules=[], provider=provider)
    assert decision.question == "reset VPN"
    assert decision.source == "original"
    assert not is_safe_rewrite("reset VPN", "See DOC-00001")

