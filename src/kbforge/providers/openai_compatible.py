from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from contextlib import contextmanager
from typing import Any, Iterator

from ..config import resolve_api_key
from ..models import ProviderConfig
from .base import LLMProvider


class OpenAICompatibleProvider(LLMProvider):
    def __init__(self, config: ProviderConfig):
        self.config = config

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json", **self.config.extra_headers}
        api_key = resolve_api_key(self.config)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def health_check(self) -> dict[str, Any]:
        if not self.config.base_url:
            return {"ok": False, "error": "base_url is required"}
        request = urllib.request.Request(
            self.config.base_url.rstrip("/") + "/models",
            headers=self._headers(),
        )
        try:
            with urllib.request.urlopen(request, timeout=min(self.config.timeout_seconds, 15)) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (OSError, urllib.error.URLError, json.JSONDecodeError) as exc:
            return {"ok": False, "error": str(exc), "model": self.config.model}
        models = [item.get("id") for item in payload.get("data", []) if isinstance(item, dict)]
        return {"ok": True, "model": self.config.model, "models": models}

    def chat(self, messages: list[dict[str, str]], **options: Any) -> str:
        if not self.config.base_url:
            raise RuntimeError("base_url is required")
        payload = {
            "model": self.config.model,
            "messages": messages,
            "temperature": options.pop("temperature", 0),
            **options,
        }
        request = urllib.request.Request(
            self.config.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.config.timeout_seconds) as response:
            result = json.loads(response.read().decode("utf-8"))
        return str(result["choices"][0]["message"].get("content") or "")

    def openkb_model(self) -> str:
        model = self.config.model.strip()
        known_prefixes = (
            "openai/", "azure/", "anthropic/", "gemini/", "ollama/",
            "bedrock/", "huggingface/",
        )
        if model.startswith(known_prefixes):
            return model
        return f"openai/{model}"

    @contextmanager
    def environment(self) -> Iterator[None]:
        values = {
            "OPENAI_API_BASE": self.config.base_url or "",
            "OPENAI_API_KEY": resolve_api_key(self.config) or "dummy",
            "LLM_API_KEY": resolve_api_key(self.config) or "dummy",
            "LITELLM_LOCAL_MODEL_COST_MAP": "True",
            **self.config.environment,
        }
        previous = {name: os.environ.get(name) for name in values}
        try:
            for name, value in values.items():
                os.environ[name] = value
            yield
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

