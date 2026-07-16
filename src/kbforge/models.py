from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class ProviderConfig:
    name: str = "default"
    type: str = "openai_compatible"
    model: str = ""
    base_url: str | None = None
    api_key: str | None = None
    api_key_env: str = "KB_LLM_API_KEY"
    timeout_seconds: float = 120.0
    response_format: str = "auto"
    extra_headers: dict[str, str] = field(default_factory=dict)
    environment: dict[str, str] = field(default_factory=dict)

    def public_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        if payload.get("api_key"):
            payload["api_key"] = "***"
        return payload


@dataclass(frozen=True)
class PipelineConfig:
    language: str = "en"
    pageindex_threshold: int = 20
    rewrite_mode: str = "auto"
    compile_concurrency: int = 1
    query_concurrency: int = 1


@dataclass(frozen=True)
class AppConfig:
    data_dir: str = "./data"
    provider: ProviderConfig = field(default_factory=ProviderConfig)
    pipeline: PipelineConfig = field(default_factory=PipelineConfig)


@dataclass(frozen=True)
class SourceReference:
    doc_id: str
    title: str
    source_filename: str
    markdown_filename: str
    source_label: str
    source_url: str
    source_path: str
    status: str


@dataclass(frozen=True)
class IngestResult:
    ok: bool
    status: str
    project_id: str
    job_id: str
    doc_id: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class QueryResult:
    ok: bool
    answer_markdown: str
    original_question: str
    effective_question: str
    rewrite_source: str
    error: str | None = None

