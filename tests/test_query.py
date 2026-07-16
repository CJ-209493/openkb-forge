import asyncio
from contextlib import nullcontext

from kbforge.models import PipelineConfig, SourceReference
from kbforge.query import QueryService
from kbforge.sources import SourceRegistry
from kbforge.store import ProjectStore


class FakeProvider:
    def chat(self, messages, **options):
        return '{"query":"Where is the fictional policy?"}'

    def health_check(self):
        return {"ok": True}

    def openkb_model(self):
        return "fake/model"

    def environment(self):
        return nullcontext()


class FakeAdapter:
    def __init__(self):
        self.calls = []

    async def query(self, question, kb_dir):
        self.calls.append(question)
        return "The policy allows two remote days. DOC-00001"


def test_query_appends_deterministic_source_table(tmp_path):
    store = ProjectStore(tmp_path)
    root = store.create_project("demo")
    SourceRegistry(root / "kb" / "validation" / "source_references.json").upsert(
        SourceReference(
            "DOC-00001", "Policy", "policy.txt", "policy.md", "Policy portal",
            "https://example.com/policy", "policy.txt", "available",
        )
    )
    service = QueryService(store, FakeAdapter(), FakeProvider(), PipelineConfig(rewrite_mode="off"))
    result = asyncio.run(service.answer("demo", "What is the policy?"))
    assert result.ok
    assert "https://example.com/policy" in result.answer_markdown
    assert result.answer_markdown.count("## Sources") == 1
