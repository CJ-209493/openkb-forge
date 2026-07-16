from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml

from .models import AppConfig, PipelineConfig, ProviderConfig


ENV_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match[str]) -> str:
            name, default = match.group(1), match.group(2)
            if name in os.environ:
                return os.environ[name]
            if default is not None:
                return default
            return match.group(0)

        return ENV_RE.sub(replace, value)
    if isinstance(value, list):
        return [_expand_env(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _expand_env(item) for key, item in value.items()}
    return value


def load_config(path: str | Path) -> AppConfig:
    config_path = Path(path)
    payload: dict[str, Any] = {}
    if config_path.exists():
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    payload = _expand_env(payload)

    provider_payload = payload.get("provider") or {}
    pipeline_payload = payload.get("pipeline") or {}
    return AppConfig(
        data_dir=str(payload.get("data_dir", "./data")),
        provider=ProviderConfig(**provider_payload),
        pipeline=PipelineConfig(**pipeline_payload),
    )


def resolve_api_key(config: ProviderConfig) -> str:
    if config.api_key:
        return config.api_key
    return os.environ.get(config.api_key_env, "")


def default_config_text() -> str:
    return """# Secrets should be supplied through environment variables.
data_dir: ./data

provider:
  name: default
  type: openai_compatible
  model: ${KB_LLM_MODEL:-your-model-name}
  base_url: ${KB_LLM_BASE_URL:-https://api.openai.com/v1}
  api_key_env: KB_LLM_API_KEY
  timeout_seconds: 120
  response_format: auto
  extra_headers: {}
  environment: {}

pipeline:
  language: en
  pageindex_threshold: 20
  rewrite_mode: auto
  compile_concurrency: 1
  query_concurrency: 1
"""

