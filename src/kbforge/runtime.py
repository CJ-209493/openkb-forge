from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .config import load_config
from .models import AppConfig
from .openkb_adapter import OpenKBAdapter
from .pipeline import BuildPipeline
from .providers import LLMProvider, create_provider
from .query import QueryService
from .store import ProjectStore


@dataclass(frozen=True)
class Runtime:
    config: AppConfig
    store: ProjectStore
    provider: LLMProvider
    adapter: OpenKBAdapter
    pipeline: BuildPipeline
    query: QueryService


def build_runtime(config_path: str | Path | None = None) -> Runtime:
    path = Path(config_path or os.environ.get("KBFORGE_CONFIG", "config.yaml")).resolve()
    config = load_config(path)
    data_dir = Path(config.data_dir)
    if not data_dir.is_absolute():
        data_dir = path.parent / data_dir
    store = ProjectStore(data_dir)
    provider = create_provider(config.provider)
    adapter = OpenKBAdapter(provider, config.pipeline)
    pipeline = BuildPipeline(store, adapter)
    query = QueryService(store, adapter, provider, config.pipeline)
    return Runtime(config, store, provider, adapter, pipeline, query)

