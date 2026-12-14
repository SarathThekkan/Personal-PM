import pytest

from app.services import projects as P
from scripts import create_owner_project as owner
from scripts import seed_demo_data as demo


def test_demo_seed_creates_synthetic_projects_once(session):
    ids = demo.seed(session)
    assert ids == ["PER-001", "PER-002", "PER-003", "PER-004"]
    assert len(P.list_projects(session)) == 4
    with pytest.raises(RuntimeError, match="refusing"):
        demo.seed(session)


def test_owner_project_is_idempotent(session):
    assert owner.ensure_owner_project(session) == ("PER-001", True)
    assert owner.ensure_owner_project(session) == ("PER-001", False)
    assert len(P.list_projects(session)) == 1


def test_owner_project_refuses_when_slot_taken(session):
    p = P.create_project(session, name="other")
    p.business_id = "PER-002"
    session.flush()
    with pytest.raises(RuntimeError):
        owner.ensure_owner_project(session)


def test_scripts_cli_run_in_scratch_folder(tmp_path, capsys):
    assert demo.main(["--data-dir", str(tmp_path / "scratch")]) == 0
    assert demo.main(["--data-dir", str(tmp_path / "scratch")]) == 1  # second run refused
