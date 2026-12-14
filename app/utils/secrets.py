"""Detect values that resemble API keys, tokens or passwords (PAI-018, PAI-030)."""
from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any

PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Anthropic-style key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{16,}")),
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{24,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}\b")),
    ("bearer token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{20,}")),
    (
        "assigned secret",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|token|password|passwd|pwd)\b\s*[:=]\s*"
            r"[\"']?[^\s\"']{8,}"
        ),
    ),
]


def iter_strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from iter_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from iter_strings(v)


def find_secret_like(value: Any) -> list[str]:
    """Labels of secret-like patterns found anywhere in a JSON-like structure."""
    found: list[str] = []
    for text in iter_strings(value):
        for label, pattern in PATTERNS:
            if pattern.search(text) and label not in found:
                found.append(label)
    return found
