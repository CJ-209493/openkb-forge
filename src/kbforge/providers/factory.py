from __future__ import annotations

from ..models import ProviderConfig
from .base import LLMProvider
from .litellm_provider import LiteLLMProvider
from .openai_compatible import OpenAICompatibleProvider


def create_provider(config: ProviderConfig) -> LLMProvider:
    provider_type = config.type.strip().lower()
    if provider_type == "openai_compatible":
        return OpenAICompatibleProvider(config)
    if provider_type == "litellm":
        return LiteLLMProvider(config)
    raise ValueError(f"Unknown provider type: {config.type}")
