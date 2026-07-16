from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Any, Iterator

from ..config import resolve_api_key
from ..models import ProviderConfig
from .base import LLMProvider


class LiteLLMProvider(LLMProvider):
    def __init__(self, config: ProviderConfig):
        self.config = config

    def health_check(self) -> dict[str, Any]:
        try:
            self.chat([{"role": "user", "content": "Reply with OK."}], max_tokens=4)
        except Exception as exc:
            return {"ok": False, "model": self.config.model, "error": str(exc)}
        return {"ok": True, "model": self.config.model}

    def chat(self, messages: list[dict[str, str]], **options: Any) -> str:
        import litellm

        kwargs: dict[str, Any] = {
            "model": self.config.model,
            "messages": messages,
            "timeout": self.config.timeout_seconds,
            "temperature": options.pop("temperature", 0),
            **options,
        }
        api_key = resolve_api_key(self.config)
        if api_key:
            kwargs["api_key"] = api_key
        if self.config.base_url:
            kwargs["api_base"] = self.config.base_url
        if self.config.extra_headers:
            kwargs["extra_headers"] = self.config.extra_headers
        response = litellm.completion(**kwargs)
        return str(response.choices[0].message.content or "")

    def openkb_model(self) -> str:
        return self.config.model

    @contextmanager
    def environment(self) -> Iterator[None]:
        values = {"LLM_API_KEY": resolve_api_key(self.config), **self.config.environment}
        previous = {name: os.environ.get(name) for name in values}
        try:
            for name, value in values.items():
                if value:
                    os.environ[name] = value
            yield
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

