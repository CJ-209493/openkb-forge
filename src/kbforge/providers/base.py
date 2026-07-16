from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
from typing import Any


class LLMProvider(ABC):
    @abstractmethod
    def health_check(self) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def chat(self, messages: list[dict[str, str]], **options: Any) -> str:
        raise NotImplementedError

    @abstractmethod
    def openkb_model(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def environment(self) -> AbstractContextManager[None]:
        raise NotImplementedError

