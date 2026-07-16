from pathlib import Path

from kbforge.pipeline import BuildPipeline
from kbforge.sources import SourceRegistry
from kbforge.store import ProjectStore


class FakeAdapter:
    def initialize(self, kb_dir: Path) -> None:
        (kb_dir / ".openkb").mkdir(parents=True, exist_ok=True)
        (kb_dir / ".openkb" / "config.yaml").write_text("model: fake\n", encoding="utf-8")

    def ingest(self, evidence_path: Path, kb_dir: Path) -> str:
        assert evidence_path.read_text(encoding="utf-8").startswith("---\n")
        return "added"


def test_ingest_pair_assigns_doc_id_and_registers_source(tmp_path):
    store = ProjectStore(tmp_path)
    store.create_project("demo")
    job = store.create_job("demo")
    pipeline = BuildPipeline(store, FakeAdapter())
    result = pipeline.ingest_pair(
        project_id="demo",
        job_id=job.job_id,
        source_filename="policy.pdf",
        source_bytes=b"fake-pdf",
        markdown_filename="policy.md",
        markdown_text="Source: [Portal](https://example.com/policy)\n\n# Policy\n",
    )
    assert result.ok
    assert result.doc_id == "DOC-00001"
    root = store.project_dir("demo")
    refs = SourceRegistry(root / "kb" / "validation" / "source_references.json").load()
    assert refs[0].source_url == "https://example.com/policy"
    assert store.get_job("demo", job.job_id).status == "added"


def test_duplicate_markdown_is_skipped(tmp_path):
    store = ProjectStore(tmp_path)
    store.create_project("demo")
    pipeline = BuildPipeline(store, FakeAdapter())
    kwargs = dict(
        project_id="demo",
        source_filename="policy.txt",
        source_bytes=b"source",
        markdown_filename="policy.md",
        markdown_text="# Same content\n",
    )
    first = pipeline.ingest_pair(job_id=store.create_job("demo").job_id, **kwargs)
    second = pipeline.ingest_pair(job_id=store.create_job("demo").job_id, **kwargs)
    assert first.doc_id == second.doc_id
    assert second.status == "skipped"

