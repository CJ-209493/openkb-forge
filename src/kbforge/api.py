from __future__ import annotations

import asyncio
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .runtime import Runtime, build_runtime
from .sources import SourceRegistry


MAX_SOURCE_BYTES = 100 * 1024 * 1024
MAX_MARKDOWN_BYTES = 20 * 1024 * 1024


class ProjectCreate(BaseModel):
    project_id: str


class ChatRequest(BaseModel):
    question: str


def create_app(runtime: Runtime | None = None) -> FastAPI:
    active = runtime or build_runtime()
    app = FastAPI(title="OpenKB Forge", version="0.1.0")
    web_root = Path(__file__).with_name("web")

    @app.get("/health")
    async def health() -> dict[str, object]:
        return {"ok": True, "service": "openkb-forge"}

    @app.get("/v1/provider/health")
    async def provider_health() -> dict[str, object]:
        return await asyncio.to_thread(active.provider.health_check)

    @app.post("/v1/projects")
    async def create_project(payload: ProjectCreate) -> dict[str, object]:
        try:
            root = active.store.create_project(payload.project_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"ok": True, "project_id": payload.project_id, "path": str(root)}

    @app.get("/v1/projects/{project_id}/status")
    async def project_status(project_id: str) -> dict[str, object]:
        try:
            root = active.store.require_project(project_id)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        refs = SourceRegistry(root / "kb" / "validation" / "source_references.json").load()
        wiki = root / "kb" / "wiki"
        count = lambda sub: len(list((wiki / sub).glob("*.md"))) if (wiki / sub).exists() else 0
        return {
            "ok": True,
            "project_id": project_id,
            "documents": len(refs),
            "summaries": count("summaries"),
            "concepts": count("concepts"),
            "entities": count("entities"),
        }

    @app.post("/v1/projects/{project_id}/documents", status_code=202)
    async def upload_document_pair(
        project_id: str,
        background_tasks: BackgroundTasks,
        source_file: Annotated[UploadFile, File()],
        markdown_file: Annotated[UploadFile, File()],
        title: Annotated[str | None, Form()] = None,
    ) -> dict[str, object]:
        try:
            active.store.require_project(project_id)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        source_bytes = await source_file.read(MAX_SOURCE_BYTES + 1)
        markdown_bytes = await markdown_file.read(MAX_MARKDOWN_BYTES + 1)
        if len(source_bytes) > MAX_SOURCE_BYTES:
            raise HTTPException(status_code=413, detail="source file exceeds 100 MB")
        if len(markdown_bytes) > MAX_MARKDOWN_BYTES:
            raise HTTPException(status_code=413, detail="markdown file exceeds 20 MB")
        try:
            markdown_text = markdown_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(status_code=400, detail="markdown file must be UTF-8") from exc
        job = active.store.create_job(project_id)
        background_tasks.add_task(
            active.pipeline.ingest_pair,
            project_id=project_id,
            job_id=job.job_id,
            source_filename=source_file.filename or "source.bin",
            source_bytes=source_bytes,
            markdown_filename=markdown_file.filename or "document.md",
            markdown_text=markdown_text,
            title=title,
        )
        return {"ok": True, "project_id": project_id, "job_id": job.job_id, "status": "queued"}

    @app.get("/v1/projects/{project_id}/jobs/{job_id}")
    async def get_job(project_id: str, job_id: str) -> dict[str, object]:
        try:
            job = active.store.get_job(project_id, job_id)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return {"ok": True, **asdict(job)}

    @app.post("/v1/projects/{project_id}/chat")
    async def chat(project_id: str, payload: ChatRequest) -> dict[str, object]:
        try:
            result = await active.query.answer(project_id, payload.question)
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        if not result.ok:
            raise HTTPException(status_code=500, detail=result.error or "query failed")
        return {"ok": True, **asdict(result)}

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(web_root / "index.html")

    @app.get("/assets/{filename}")
    async def asset(filename: str) -> FileResponse:
        if filename not in {"app.js", "style.css"}:
            raise HTTPException(status_code=404)
        return FileResponse(web_root / filename)

    return app


app = create_app()

