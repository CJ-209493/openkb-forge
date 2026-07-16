from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .models import IngestResult, SourceReference
from .openkb_adapter import OpenKBAdapter
from .sources import SourceRegistry, extract_source_metadata
from .store import ProjectStore


SLUG_RE = re.compile(r"[^a-z0-9]+")


def _safe_filename(name: str) -> str:
    filename = Path(name).name
    if not filename or filename in {".", ".."}:
        raise ValueError("invalid filename")
    return filename


def _slug(value: str) -> str:
    result = SLUG_RE.sub("-", value.casefold()).strip("-")
    return result[:60] or "document"


class BuildPipeline:
    def __init__(self, store: ProjectStore, adapter: OpenKBAdapter):
        self.store = store
        self.adapter = adapter

    def ingest_pair(
        self,
        *,
        project_id: str,
        job_id: str,
        source_filename: str,
        source_bytes: bytes,
        markdown_filename: str,
        markdown_text: str,
        title: str | None = None,
    ) -> IngestResult:
        job = self.store.get_job(project_id, job_id)
        running_job = self.store.update_job(job, status="running")
        try:
            result = self._ingest(
                project_id=project_id,
                source_filename=source_filename,
                source_bytes=source_bytes,
                markdown_filename=markdown_filename,
                markdown_text=markdown_text,
                title=title,
            )
        except Exception as exc:
            self.store.update_job(running_job, status="failed", error=str(exc))
            return IngestResult(False, "failed", project_id, job_id, error=str(exc))
        self.store.update_job(running_job, status=result.status, doc_id=result.doc_id)
        return IngestResult(True, result.status, project_id, job_id, doc_id=result.doc_id)

    def _ingest(
        self,
        *,
        project_id: str,
        source_filename: str,
        source_bytes: bytes,
        markdown_filename: str,
        markdown_text: str,
        title: str | None,
    ) -> IngestResult:
        root = self.store.require_project(project_id)
        source_filename = _safe_filename(source_filename)
        markdown_filename = _safe_filename(markdown_filename)
        if not markdown_filename.lower().endswith((".md", ".markdown")):
            raise ValueError("markdown file must end in .md or .markdown")
        if not markdown_text.strip():
            raise ValueError("markdown file is empty")

        digest = hashlib.sha256(markdown_text.encode("utf-8")).hexdigest()
        manifest_path = root / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
        for existing_doc_id, item in manifest.items():
            if item.get("sha256") == digest:
                return IngestResult(True, "skipped", project_id, "", doc_id=existing_doc_id)

        registry = SourceRegistry(root / "kb" / "validation" / "source_references.json")
        next_number = max([int(item.doc_id.split("-")[1]) for item in registry.load()] or [0]) + 1
        doc_id = f"DOC-{next_number:05d}"
        display_title = (title or Path(markdown_filename).stem).strip()
        source_label, source_url = extract_source_metadata(markdown_text)

        source_target = root / "uploads" / "source" / f"{doc_id}__{source_filename}"
        markdown_target = root / "uploads" / "markdown" / f"{doc_id}__{markdown_filename}"
        source_target.write_bytes(source_bytes)
        markdown_target.write_text(markdown_text, encoding="utf-8")

        evidence_path = root / "staging" / f"{doc_id}__{_slug(display_title)}.md"
        header = (
            "---\n"
            f'doc_id: "{doc_id}"\n'
            f'title: {json.dumps(display_title, ensure_ascii=False)}\n'
            f'source_file: {json.dumps(source_filename, ensure_ascii=False)}\n'
            f'source_url: {json.dumps(source_url, ensure_ascii=False)}\n'
            "---\n\n"
        )
        evidence_path.write_text(header + markdown_text.lstrip(), encoding="utf-8")

        self.adapter.initialize(root / "kb")
        outcome = self.adapter.ingest(evidence_path, root / "kb")
        if outcome == "failed":
            raise RuntimeError("OpenKB failed to compile the document")

        registry.upsert(SourceReference(
            doc_id=doc_id,
            title=display_title,
            source_filename=source_filename,
            markdown_filename=markdown_filename,
            source_label=source_label,
            source_url=source_url,
            source_path=source_filename,
            status="available" if source_url else "missing_url",
        ))
        manifest[doc_id] = {
            "sha256": digest,
            "source_filename": source_filename,
            "markdown_filename": markdown_filename,
        }
        self.store.write_json(manifest_path, manifest)
        return IngestResult(True, outcome, project_id, "", doc_id=doc_id)

