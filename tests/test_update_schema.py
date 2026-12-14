import json
from pathlib import Path

from app.integrations.update_schema import validation_errors

ROOT = Path(__file__).resolve().parents[1]


def sample() -> dict:
    path = ROOT / "sample_data" / "2026-12-09T1430_PER-001_claude-code.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_sample_file_is_valid():
    assert validation_errors(sample()) == []




def test_unsupported_schema_rejected_with_clear_message():
    doc = sample() | {"schema": "pm-ai-update/9"}
    (msg,) = validation_errors(doc)
    assert "unsupported schema" in msg


def test_missing_required_and_bad_values():
    doc = sample()
    del doc["project"]
    assert any("project" in e for e in validation_errors(doc))
    doc = sample()
    doc["session"]["duration_minutes"] = -5
    assert validation_errors(doc)
    doc = sample()
    doc["outputs"][0]["verification_status"] = "Great"
    assert validation_errors(doc)
    doc = sample()
    doc["project_status"]["proposed_status"] = "Done"
    assert validation_errors(doc)


def test_not_an_object():
    assert validation_errors([1, 2])


def test_null_values_allowed():
    doc = sample()
    doc["session"]["duration_minutes"] = None
    doc["project_status"]["proposed_status"] = None
    assert validation_errors(doc) == []


def test_update_id_must_be_safe_filename_text():
    doc = sample() | {"update_id": "../evil"}
    assert validation_errors(doc)
