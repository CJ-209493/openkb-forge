from __future__ import annotations

import asyncio
import re
from pathlib import Path

from .models import PipelineConfig, QueryResult
from .openkb_adapter import OpenKBAdapter
from .providers.base import LLMProvider
from .rewrite import decide_rewrite, load_rules
from .sources import SourceRegistry, doc_ids_from_answer, source_table
from .store import ProjectStore


SOURCE_SECTION_RE = re.compile(r"\n#{1,3}\s*(?:Sources?|References?|来源|引用来源)\b[\s\S]*$", re.IGNORECASE)
SOURCE_REQUIREMENT = """

Answer requirements:
- Use only this OpenKB knowledge base.
- Read the relevant summary and full-text source before answering.
- Include the exact DOC-00000 id for every document used.
- Do not invent document IDs or source URLs.
"""


class QueryService:
    def __init__(
        self,
        store: ProjectStore,
        adapter: OpenKBAdapter,
        provider: LLMProvider,
        pipeline: PipelineConfig,
    ):
        self.store = store
        self.adapter = adapter
        self.provider = provider
        self.pipeline = pipeline
        self._lock = asyncio.Lock()

    async def answer(self, project_id: str, question: str) -> QueryResult:
        original = question.strip()
        if not original:
            return QueryResult(False, "", original, original, "original", "question is required")
        root = self.store.require_project(project_id)
        decision = decide_rewrite(
            original,
            mode=self.pipeline.rewrite_mode,
            rules=load_rules(root / "rewrite_rules.yaml"),
            provider=self.provider,
        )
        try:
            async with self._lock:
                answer, effective = await self._query_with_fallback(
                    original=original,
                    effective=decision.question,
                    kb_dir=root / "kb",
                )
        except Exception as exc:
            return QueryResult(False, "", original, decision.question, decision.source, str(exc))

        references = SourceRegistry(root / "kb" / "validation" / "source_references.json").by_id()
        cleaned = SOURCE_SECTION_RE.sub("", answer).rstrip()
        final_answer = cleaned + source_table(doc_ids_from_answer(answer), references)
        return QueryResult(True, final_answer, original, effective, decision.source)

    async def _query_with_fallback(self, *, original: str, effective: str, kb_dir: Path) -> tuple[str, str]:
        try:
            answer = await self.adapter.query(effective + SOURCE_REQUIREMENT, kb_dir)
        except Exception as exc:
            if effective == original or exc.__class__.__name__ != "MaxTurnsExceeded":
                raise
            return await self.adapter.query(original + SOURCE_REQUIREMENT, kb_dir), original

        if effective == original or doc_ids_from_answer(answer):
            return answer, effective
        fallback = await self.adapter.query(original + SOURCE_REQUIREMENT, kb_dir)
        if doc_ids_from_answer(fallback):
            return fallback, original
        return answer, effective
