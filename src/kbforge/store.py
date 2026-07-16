from __future__ import annotations

import json
import re
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PROJECT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")


@dataclass(frozen=True)
class JobRecord:
    job_id: str
    project_id: str
    status: str
    created_at: str
    updated_at: str
    doc_id: str | None = None
    error: str | None = None


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ProjectStore:
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir).expanduser().resolve()
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def project_dir(self, project_id: str) -> Path:
        if not PROJECT_ID_RE.fullmatch(project_id):
            raise ValueError("project_id must use lowercase letters, digits, and hyphens")
        return self.data_dir / "projects" / project_id

    def create_project(self, project_id: str) -> Path:
        root = self.project_dir(project_id)
        for path in (
            root / "uploads" / "source",
            root / "uploads" / "markdown",
            root / "staging",
            root / "jobs",
            root / "kb" / "validation",
        ):
            path.mkdir(parents=True, exist_ok=True)
        metadata = root / "project.json"
        if not metadata.exists():
            self.write_json(metadata, {"project_id": project_id, "created_at": utc_now()})
        return root

    def require_project(self, project_id: str) -> Path:
        root = self.project_dir(project_id)
        if not (root / "project.json").exists():
            raise FileNotFoundError(f"Unknown project: {project_id}")
        return root

    def create_job(self, project_id: str) -> JobRecord:
        root = self.require_project(project_id)
        now = utc_now()
        job = JobRecord(str(uuid.uuid4()), project_id, "queued", now, now)
        self.write_json(root / "jobs" / f"{job.job_id}.json", asdict(job))
        return job

    def update_job(self, job: JobRecord, **changes: Any) -> JobRecord:
        payload = asdict(job)
        payload.update(changes)
        payload["updated_at"] = utc_now()
        updated = JobRecord(**payload)
        root = self.require_project(updated.project_id)
        self.write_json(root / "jobs" / f"{updated.job_id}.json", asdict(updated))
        return updated

    def get_job(self, project_id: str, job_id: str) -> JobRecord:
        path = self.require_project(project_id) / "jobs" / f"{job_id}.json"
        if not path.exists():
            raise FileNotFoundError(f"Unknown job: {job_id}")
        return JobRecord(**json.loads(path.read_text(encoding="utf-8")))

    @staticmethod
    def write_json(path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(path)

