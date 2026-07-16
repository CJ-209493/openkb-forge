from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Callable

from .models import PipelineConfig
from .providers.base import LLMProvider


CommandRunner = Callable[..., subprocess.CompletedProcess[str]]


class OpenKBAdapter:
    def __init__(
        self,
        provider: LLMProvider,
        pipeline: PipelineConfig,
        command_runner: CommandRunner = subprocess.run,
    ):
        self.provider = provider
        self.pipeline = pipeline
        self.command_runner = command_runner

    def initialize(self, kb_dir: Path) -> None:
        if (kb_dir / ".openkb" / "config.yaml").exists():
            return
        kb_dir.mkdir(parents=True, exist_ok=True)
        completed = self.command_runner(
            [sys.executable, "-m", "openkb", "init", "--model", self.provider.openkb_model(),
             "--language", self.pipeline.language],
            cwd=str(kb_dir), input="\n", text=True, capture_output=True,
        )
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or completed.stdout.strip() or "openkb init failed")

    def ingest(self, evidence_path: Path, kb_dir: Path) -> str:
        with self.provider.environment():
            from openkb.agent import compiler
            from openkb.cli import add_single_file

            compiler.DEFAULT_COMPILE_CONCURRENCY = max(1, self.pipeline.compile_concurrency)
            provider_config = getattr(self.provider, "config", None)
            if provider_config and provider_config.response_format == "text":
                compiler._JSON_RESPONSE_FORMAT = {"type": "text"}
            return add_single_file(evidence_path.resolve(), kb_dir.resolve())

    async def query(self, question: str, kb_dir: Path) -> str:
        with self.provider.environment():
            from openkb.agent.query import run_query

            return await run_query(question, kb_dir.resolve(), self.provider.openkb_model(), stream=False, raw=True)

