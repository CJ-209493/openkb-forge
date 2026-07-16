from __future__ import annotations

import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", ".pytest_tmp", "dist", "build"}
PRIVATE_DATA_DIRS = {"data", "projects", "uploads", ".openkb", "wiki", "raw"}
BINARY_DOCUMENT_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx",
}
FORBIDDEN_TERMS = (
    "dp" + "79-",
    "das" + "sault",
    ".3d" + "experience.3ds.com",
    "3ds china people",
)
SECRET_PATTERNS = (
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"(?i)(?:api[_-]?key|token|secret)\s*[:=]\s*['\"]?[A-Za-z0-9_-]{24,}"),
)


def main() -> int:
    failures: list[str] = []
    for path in ROOT.rglob("*"):
        relative = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in relative.parts):
            continue
        if path.is_dir():
            if path.name in PRIVATE_DATA_DIRS:
                failures.append(f"private runtime directory present: {relative}")
            continue
        if path.suffix.lower() in BINARY_DOCUMENT_EXTENSIONS:
            failures.append(f"binary knowledge document present: {relative}")
            continue
        if path == Path(__file__).resolve():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        lowered = text.casefold()
        for term in FORBIDDEN_TERMS:
            if term.casefold() in lowered:
                failures.append(f"organization-specific term in {relative}: {term}")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                failures.append(f"possible secret in {relative}: {pattern.pattern}")

    if failures:
        print("Public-repository check failed:", file=sys.stderr)
        for failure in sorted(set(failures)):
            print(f"- {failure}", file=sys.stderr)
        return 1
    print("Public-repository check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

