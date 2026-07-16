from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import asdict
from pathlib import Path

from .config import default_config_text
from .runtime import build_runtime


def _runtime(args: argparse.Namespace):
    return build_runtime(args.config)


def main() -> int:
    parser = argparse.ArgumentParser(prog="kbforge")
    parser.add_argument("--config", default="config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Write a starter config.yaml")
    create = sub.add_parser("create-project")
    create.add_argument("project_id")

    add = sub.add_parser("add")
    add.add_argument("project_id")
    add.add_argument("--source", required=True)
    add.add_argument("--markdown", required=True)
    add.add_argument("--title")

    query = sub.add_parser("query")
    query.add_argument("project_id")
    query.add_argument("question")

    sub.add_parser("provider-health")
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=18080)
    args = parser.parse_args()

    if args.command == "init":
        path = Path(args.config)
        if path.exists():
            parser.error(f"config already exists: {path}")
        path.write_text(default_config_text(), encoding="utf-8")
        print(path.resolve())
        return 0

    runtime = _runtime(args)
    if args.command == "create-project":
        print(runtime.store.create_project(args.project_id))
        return 0
    if args.command == "provider-health":
        print(json.dumps(runtime.provider.health_check(), ensure_ascii=False, indent=2))
        return 0
    if args.command == "add":
        source = Path(args.source)
        markdown = Path(args.markdown)
        job = runtime.store.create_job(args.project_id)
        result = runtime.pipeline.ingest_pair(
            project_id=args.project_id,
            job_id=job.job_id,
            source_filename=source.name,
            source_bytes=source.read_bytes(),
            markdown_filename=markdown.name,
            markdown_text=markdown.read_text(encoding="utf-8"),
            title=args.title,
        )
        print(json.dumps(asdict(result), ensure_ascii=False, indent=2))
        return 0 if result.ok else 1
    if args.command == "query":
        result = asyncio.run(runtime.query.answer(args.project_id, args.question))
        if result.ok:
            print(result.answer_markdown)
            return 0
        print(result.error or "query failed")
        return 1
    if args.command == "serve":
        import uvicorn

        uvicorn.run("kbforge.api:app", host=args.host, port=args.port)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
