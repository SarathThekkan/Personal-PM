"""Loading and validating pm-ai-update files against the JSON Schema (SRS 9.5)."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schemas" / "pm-ai-update-1.schema.json"
SUPPORTED_SCHEMAS = ("pm-ai-update/1",)


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    return Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))


def validation_errors(data: Any) -> list[str]:
    """Human-readable problems, empty when the document is valid."""
    if not isinstance(data, dict):
        return ["the file must contain a JSON object"]
    version = data.get("schema")
    if version not in SUPPORTED_SCHEMAS:
        return [f"unsupported schema {version!r}; supported: {', '.join(SUPPORTED_SCHEMAS)}"]
    errors = sorted(_validator().iter_errors(data), key=lambda e: list(e.path))
    return [f"{'/'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}" for e in errors]
