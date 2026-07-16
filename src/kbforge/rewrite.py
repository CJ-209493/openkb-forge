from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

from .providers.base import LLMProvider


ANSWER_LIKE_RE = re.compile(r"DOC-\d{5}|https?://|\n\s*[-*]|\n\s*\d+[.)]", re.IGNORECASE)
ASCII_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,}")


@dataclass(frozen=True)
class RewriteDecision:
    original: str
    question: str
    source: str


def load_rules(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    payload = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [item for item in payload.get("rules", []) if isinstance(item, dict)]


def apply_rules(question: str, rules: list[dict[str, str]]) -> str | None:
    for rule in rules:
        pattern, replacement = rule.get("pattern"), rule.get("replacement")
        if pattern and replacement and re.search(pattern, question, re.IGNORECASE):
            return str(replacement).strip()
    return None


def is_safe_rewrite(original: str, rewritten: str) -> bool:
    candidate = rewritten.strip()
    if not candidate or len(candidate) > 240 or "\n" in candidate or ANSWER_LIKE_RE.search(candidate):
        return False
    candidate_cf = candidate.casefold()
    return all(token.casefold() in candidate_cf for token in ASCII_TOKEN_RE.findall(original))


def _extract_query(text: str) -> str:
    try:
        payload = json.loads(text.strip())
        if isinstance(payload, dict):
            return str(payload.get("query", "")).strip()
    except json.JSONDecodeError:
        pass
    match = re.search(r'"query"\s*:\s*"([^"]+)"', text)
    return match.group(1).strip() if match else text.strip().strip('"')


def decide_rewrite(question: str, *, mode: str, rules: list[dict[str, str]], provider: LLMProvider) -> RewriteDecision:
    original = question.strip()
    if mode == "off":
        return RewriteDecision(original, original, "disabled")
    ruled = apply_rules(original, rules)
    if ruled and is_safe_rewrite(original, ruled):
        return RewriteDecision(original, ruled, "rules")
    if mode != "always" and not (mode == "auto" and len(original) <= 48):
        return RewriteDecision(original, original, "original")
    messages = [
        {"role": "system", "content": (
            "Rewrite the user's question into one concise knowledge-base search query. Preserve product names, "
            "acronyms, numbers, and intent. Do not answer, cite, invent facts, include URLs, or include document IDs. "
            "Return JSON: {\"query\":\"...\"}."
        )},
        {"role": "user", "content": original},
    ]
    try:
        candidate = _extract_query(provider.chat(messages, temperature=0, max_tokens=120))
    except Exception:
        candidate = ""
    if candidate and is_safe_rewrite(original, candidate):
        return RewriteDecision(original, candidate, "llm")
    return RewriteDecision(original, original, "original")
