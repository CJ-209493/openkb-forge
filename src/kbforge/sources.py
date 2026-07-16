from __future__ import annotations

import json
import re
from dataclasses import asdict
from pathlib import Path

import yaml

from .models import SourceReference


FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
SOURCE_LINK_RE = re.compile(
    r"(?:original\s+source|source|来源|原文)\s*[:：]\s*\[([^\]]+)\]\((https?://[^)\s]+)\)",
    re.IGNORECASE,
)
SOURCE_URL_RE = re.compile(
    r"(?:original\s+(?:source|url)|source\s+url|来源|原文)\s*[:：]\s*(https?://[^\s<>\]\)\"']+)",
    re.IGNORECASE,
)
DOC_RE = re.compile(r"DOC-\d{5}")


def extract_source_metadata(markdown: str) -> tuple[str, str]:
    match = FRONTMATTER_RE.search(markdown)
    if match:
        try:
            metadata = yaml.safe_load(match.group(1)) or {}
        except yaml.YAMLError:
            metadata = {}
        for key in ("source_url", "original_url", "url"):
            value = metadata.get(key)
            if isinstance(value, str) and value.startswith(("http://", "https://")):
                label = str(metadata.get("source_label") or metadata.get("title") or "Original source")
                return label, value
    source_match = SOURCE_LINK_RE.search(markdown)
    if source_match:
        return source_match.group(1).strip(), source_match.group(2).strip()
    url_match = SOURCE_URL_RE.search(markdown)
    if url_match:
        return "Original source", url_match.group(1).rstrip(".,;:，。；：")
    return "source", ""


class SourceRegistry:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> list[SourceReference]:
        if not self.path.exists():
            return []
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return [SourceReference(**item) for item in payload.get("source_references", [])]

    def upsert(self, reference: SourceReference) -> None:
        items = {item.doc_id: item for item in self.load()}
        items[reference.doc_id] = reference
        payload = {"source_references": [asdict(items[key]) for key in sorted(items)]}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)

    def by_id(self) -> dict[str, SourceReference]:
        return {item.doc_id: item for item in self.load()}


def doc_ids_from_answer(answer: str) -> list[str]:
    return sorted(set(DOC_RE.findall(answer)))


def source_table(doc_ids: list[str], references: dict[str, SourceReference]) -> str:
    if not doc_ids:
        return "\n\n## Sources\n\nNo DOC id was found in the answer.\n"
    lines = [
        "", "", "## Sources", "",
        "| DOC | Source | URL | Uploaded source | Status |",
        "| --- | --- | --- | --- | --- |",
    ]
    for doc_id in doc_ids:
        item = references.get(doc_id)
        if item is None:
            lines.append(f"| {doc_id} | source | missing_url |  | missing_source_ref |")
            continue
        label = item.source_label.replace("|", "\\|")
        url = item.source_url or "missing_url"
        filename = item.source_filename.replace("|", "\\|")
        lines.append(f"| {doc_id} | {label} | {url} | {filename} | {item.status} |")
    return "\n".join(lines)
