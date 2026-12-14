import copy
import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

from app.config import AutoApply, ensure_data_folders
from app.integrations import inbox
from app.services import projects as P
from app.services import registers as R
from app.services import update_import as U
from app.services.errors import ValidationError

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = json.loads(
    (ROOT / "sample_data" / "2026-12-09T1430_PER-001_claude-code.json").read_text("utf-8"))


@pytest.fixture
def settings(tmp_path):
    return ensure_data_folders(tmp_path / "data", repo_root=tmp_path)


@pytest.fixture
def project(session):
    p = P.create_project(session, name="Personal PM build", status="Planned",
                         next_action="Old next action")
    R.create_action(session, p.id, "Set up Alembic")
    return p


def drop(settings, doc: dict, name: str = "upd1") -> Path:
    doc = copy.deepcopy(doc)
    doc["update_id"] = name
    path = settings.inbox_dir / f"{name}.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return path


def run(session, settings):
    return inbox.scan_inbox(session, settings)


def test_valid_file_applied_and_review_items_queued(session, settings, project):  # AT-023
    drop(settings, SAMPLE)
    (out,) = run(session, settings)
    assert out.disposition == "applied", out.messages
    pid = project.id
    s = R.list_sessions(session, pid)
    assert len(s) == 1 and s[0].source_update_id == "upd1" and s[0].ai_generated
    assert s[0].source_tool == "Claude Code" and s[0].source_model == "claude-opus-5-5"
    assert s[0].duration_minutes is None  # null stays unknown
    assert len(R.list_links(session, pid)) == 1
    assert len(R.list_lessons(session, pid)) == 1
    assert [a.title for a in R.list_actions(session, pid)] == [
        "Set up Alembic", "Add archive flag to all core tables"]
    assert R.list_decisions(session, pid)[0].ai_input is True
    assert R.list_outputs(session, pid)[0].verification_status == "Tested"
    assert project.next_action == "Build the project creation page."
    # status change and closure wait for confirmation
    assert project.status == "Planned"
    kinds = sorted(i.kind for i in U.list_review_items(session))
    assert kinds == ["action_closure", "status_change"]
    assert R.list_actions(session, pid)[0].board_status == "Backlog"
    assert (settings.processed_dir / "upd1.json").exists()
    assert not (settings.inbox_dir / "upd1.json").exists()


def test_approve_review_items_applies_them(session, settings, project):
    drop(settings, SAMPLE)
    run(session, settings)
    for item in U.list_review_items(session):
        U.approve_review_item(session, item.id)
    assert project.status == "Active"
    alembic = R.list_actions(session, project.id)[0]
    assert alembic.board_status == "Done" and alembic.closure_evidence == "commit a1b2c3d"
    assert U.list_review_items(session) == []
    with pytest.raises(ValidationError):
        U.approve_review_item(session, 1)  # already approved


def test_reject_review_item_leaves_data_unchanged(session, settings, project):
    drop(settings, SAMPLE)
    run(session, settings)
    for item in U.list_review_items(session):
        U.reject_review_item(session, item.id)
    assert project.status == "Planned"
    assert R.list_actions(session, project.id)[0].board_status == "Backlog"


def test_reimport_same_update_id_creates_no_duplicates(session, settings, project):  # AT-024
    drop(settings, SAMPLE)
    run(session, settings)
    counts = (len(R.list_sessions(session, project.id)), len(R.list_actions(session, project.id)),
              len(U.list_review_items(session)))
    drop(settings, SAMPLE)  # same update_id again
    (out,) = run(session, settings)
    assert out.disposition == "duplicate"
    assert counts == (len(R.list_sessions(session, project.id)),
                      len(R.list_actions(session, project.id)), len(U.list_review_items(session)))
    assert len(list(settings.processed_dir.glob("upd1*.json"))) == 2  # both archived, none lost


def test_unknown_project_is_held_not_created(session, settings, project):  # AT-025
    doc = copy.deepcopy(SAMPLE)
    doc["project"]["project_id"] = "PER-999"
    path = drop(settings, doc)
    (out,) = run(session, settings)
    assert out.disposition == "held" and "unknown project" in out.messages[0]
    assert path.exists()  # stays in the inbox
    assert len(P.list_projects(session)) == 1  # never auto-created
    assert R.list_sessions(session, project.id) == []
    (held,) = U.list_held(session)
    # a second scan does not re-process or duplicate the held row
    (again,) = run(session, settings)
    assert again.disposition == "still_held"
    # owner maps it to an existing project
    released = inbox.release_held(session, settings, held.id, project_id=project.id)
    assert released.disposition == "applied"
    assert len(R.list_sessions(session, project.id)) == 1
    assert (settings.processed_dir / "upd1.json").exists() and not path.exists()
    assert U.list_held(session) == []


def test_secret_like_value_is_held(session, settings, project):  # AT-025
    doc = copy.deepcopy(SAMPLE)
    doc["lessons"][0]["lesson"] = "Use key sk-ant-" + "x" * 30 + " for the demo"
    drop(settings, doc)
    (out,) = run(session, settings)
    assert out.disposition == "held" and "resembling" in out.messages[0]
    assert R.list_lessons(session, project.id) == []
    assert R.list_sessions(session, project.id) == []
    (held,) = U.list_held(session)
    assert "sk-ant" not in (held.error_report or "")  # the secret itself is not echoed
    with pytest.raises(ValidationError):
        inbox.release_held(session, settings, held.id)  # needs explicit confirmation
    inbox.release_held(session, settings, held.id, allow_secrets=True)
    assert len(R.list_sessions(session, project.id)) == 1


def test_confidential_flag_on_personal_project_is_held(session, settings, project):  # PAI-030
    doc = copy.deepcopy(SAMPLE)
    doc["confidential_data_included"] = True
    drop(settings, doc)
    (out,) = run(session, settings)
    assert out.disposition == "held" and "confidential" in out.messages[0]


def test_confidential_flag_ok_on_confidential_project(session, settings, project):
    P.update_project(session, project.id, data_classification="Confidential - work")
    doc = copy.deepcopy(SAMPLE)
    doc["confidential_data_included"] = True
    drop(settings, doc)
    assert run(session, settings)[0].disposition == "applied"


def test_malformed_file_moved_to_rejected_with_report(session, settings, project):  # AT-025
    (settings.inbox_dir / "broken.json").write_text("{not json", encoding="utf-8")
    (out,) = run(session, settings)
    assert out.disposition == "rejected"
    assert (settings.rejected_dir / "broken.json").exists()
    report = (settings.rejected_dir / "broken.json.error.txt").read_text("utf-8")
    assert "malformed JSON" in report


def test_unsupported_schema_and_schema_violation_rejected(session, settings, project):
    drop(settings, SAMPLE | {"schema": "pm-ai-update/7"}, "bad1")
    bad = copy.deepcopy(SAMPLE)
    bad["session"]["duration_minutes"] = "ninety"
    drop(settings, bad, "bad2")
    outs = run(session, settings)
    assert [o.disposition for o in outs] == ["rejected", "rejected"]
    text = (settings.rejected_dir / "bad1.json.error.txt").read_text("utf-8")
    assert "unsupported schema" in text
    assert R.list_sessions(session, project.id) == []


def test_corrected_resubmission_of_rejected_file_is_accepted(session, settings, project):
    bad = copy.deepcopy(SAMPLE)
    bad["session"]["duration_minutes"] = "x"
    drop(settings, bad, "fixme")
    assert run(session, settings)[0].disposition == "rejected"
    drop(settings, SAMPLE, "fixme")  # same update_id, corrected
    assert run(session, settings)[0].disposition == "applied"


def test_null_never_overwrites_known_values(session, settings, project):  # PAI-031
    doc = copy.deepcopy(SAMPLE)
    doc["project_status"]["next_action"] = None
    doc["project_status"]["proposed_status"] = None
    doc["session"]["duration_minutes"] = None
    drop(settings, doc)
    run(session, settings)
    assert project.next_action == "Old next action"
    assert project.status == "Planned"
    assert U.list_review_items(session)[0].kind == "action_closure"


def test_auto_apply_off_sends_records_to_review(session, settings, project):  # PAI-025
    off = replace(settings, auto_apply=AutoApply(sessions=False, lessons=False))
    drop(off, SAMPLE)
    inbox.scan_inbox(session, off)
    assert R.list_sessions(session, project.id) == []
    assert R.list_lessons(session, project.id) == []
    for item in U.list_review_items(session):
        if item.kind in ("session", "lesson"):
            U.approve_review_item(session, item.id)
    assert len(R.list_sessions(session, project.id)) == 1
    assert R.list_sessions(session, project.id)[0].source_update_id == "upd1"
    assert len(R.list_lessons(session, project.id)) == 1


def test_accepted_output_is_stored_reviewed_and_queued(session, settings, project):  # PAI-026
    doc = copy.deepcopy(SAMPLE)
    doc["outputs"][0]["verification_status"] = "Accepted"
    drop(settings, doc)
    run(session, settings)
    assert R.list_outputs(session, project.id)[0].verification_status == "Reviewed"
    accepted = next(i for i in U.list_review_items(session) if i.kind == "output_accepted")
    U.approve_review_item(session, accepted.id)
    assert R.list_outputs(session, project.id)[0].verification_status == "Accepted"


def test_second_update_does_not_duplicate_links_or_outputs(session, settings, project):
    drop(settings, SAMPLE, "upd-a")
    drop(settings, SAMPLE, "upd-b")
    run(session, settings)
    assert len(R.list_links(session, project.id)) == 1
    assert len(R.list_outputs(session, project.id)) == 1
    assert len(R.list_lessons(session, project.id)) == 1
    assert len(R.list_sessions(session, project.id)) == 2  # sessions are distinct events


def test_missing_session_summary_skips_session(session, settings, project):
    doc = copy.deepcopy(SAMPLE)
    doc["session"]["outcome_summary"] = None
    drop(settings, doc)
    run(session, settings)
    assert R.list_sessions(session, project.id) == []
    assert len(R.list_links(session, project.id)) == 1


def test_session_uses_file_date_when_session_date_missing(session, settings, project):
    doc = copy.deepcopy(SAMPLE)
    doc["session"]["date"] = None
    drop(settings, doc)
    run(session, settings)
    assert R.list_sessions(session, project.id)[0].session_date == date(2026, 12, 9)


def test_discard_held_file(session, settings, project):
    doc = copy.deepcopy(SAMPLE)
    doc["project"]["project_id"] = "PER-404"
    drop(settings, doc)
    run(session, settings)
    (held,) = U.list_held(session)
    inbox.discard_held(session, settings, held.id)
    assert (settings.rejected_dir / "upd1.json").exists()
    assert U.list_held(session) == []


def test_milestones_and_spend_imported(session, settings, project):  # T23
    doc = copy.deepcopy(SAMPLE)
    doc["milestones"] = [{"name": "Prototype", "status": "Achieved"},
                         {"name": "Beta", "status": None},
                         {"name": "Odd", "status": "Wobbly"}]
    doc["spend"] = {"amount": 12.5, "currency": "EUR", "basis": "reported"}
    drop(settings, doc)
    (out,) = run(session, settings)
    assert out.disposition == "applied", out.messages
    from app.services import milestones as M
    from app.services import spend as S
    ms = {m.name: m for m in M.list_milestones(session, project.id)}
    assert ms["Prototype"].status == "Achieved" and ms["Prototype"].ai_generated
    assert ms["Beta"].status == "Planned" and ms["Odd"].status == "Planned"
    assert any("unknown status" in m for m in out.messages)
    (usage,) = S.list_usage_costs(session, project.id)
    assert (usage.amount, usage.month, usage.currency) == (12.5, "2026-12", "EUR")
    assert usage.source_update_id == "upd1"


def test_milestone_update_changes_status_but_null_does_not(session, settings, project):
    from app.services import milestones as M
    drop(settings, SAMPLE | {"milestones": [{"name": "Beta", "status": "In progress"}]}, "upd-m1")
    drop(settings, SAMPLE | {"milestones": [{"name": "beta", "status": None}]}, "upd-m2")
    run(session, settings)
    (m,) = M.list_milestones(session, project.id)
    assert m.status == "In progress"


def test_spend_with_unknown_basis_is_not_stored(session, settings, project):
    from app.services import spend as S
    doc = copy.deepcopy(SAMPLE)
    doc["spend"] = {"amount": 99, "currency": "EUR", "basis": "unknown"}
    drop(settings, doc)
    (out,) = run(session, settings)
    assert S.list_usage_costs(session, project.id) == []
    assert any("basis" in m for m in out.messages)


def test_spend_goes_to_review_when_auto_apply_off(session, settings, project):
    from app.services import spend as S
    off = replace(settings, auto_apply=AutoApply(spend=False, milestones=False))
    doc = copy.deepcopy(SAMPLE)
    doc["spend"] = {"amount": 5, "currency": "EUR", "basis": "reported"}
    doc["milestones"] = [{"name": "M", "status": "Planned"}]
    drop(off, doc)
    inbox.scan_inbox(session, off)
    assert S.list_usage_costs(session, project.id) == []
    for item in U.list_review_items(session):
        if item.kind in ("spend", "milestone"):
            U.approve_review_item(session, item.id)
    assert len(S.list_usage_costs(session, project.id)) == 1


def test_approve_all_applies_every_pending_item(session, settings, project):
    drop(settings, SAMPLE)
    run(session, settings)
    assert U.pending_count(session) == 2 and U.pending_count(session, project.id) == 2
    approved, failures = U.approve_all_review_items(session)
    assert (approved, failures) == (2, [])
    assert project.status == "Active" and U.pending_count(session) == 0


def test_approve_all_keeps_a_failing_item_pending(session, settings, project, monkeypatch):
    drop(settings, SAMPLE)
    run(session, settings)

    def boom(*_args):
        raise ValidationError("nope")

    monkeypatch.setitem(U._APPLIERS, "status_change", boom)
    approved, failures = U.approve_all_review_items(session)
    assert approved == 1 and len(failures) == 1 and "nope" in failures[0]
    assert [i.kind for i in U.list_review_items(session)] == ["status_change"]


# --- full dashboard data: profile, blockers, action state, no duplicates ----------------------

def doc_with(**extra) -> dict:
    return {"schema": "pm-ai-update/1", "update_id": "x", "project":
            {"project_id": "PER-001"}, **extra}


PROFILE = {"goal": "Ship it", "definition_of_done": "v1 released", "category": "Software",
           "priority": "High", "start_date": "2026-12-01", "target_date": "2027-03-01"}


def test_profile_fills_empty_fields_and_asks_before_overwriting(session, settings, project):
    P.update_project(session, project.id, category="Owner's category")
    drop(settings, doc_with(project_profile=PROFILE))
    (out,) = run(session, settings)
    assert out.disposition == "applied", out.messages
    assert (project.goal, project.definition_of_done) == ("Ship it", "v1 released")
    assert (project.start_date, project.target_date) == (date(2026, 12, 1), date(2027, 3, 1))
    assert (project.category, project.priority) == ("Owner's category", "Medium")
    (item,) = U.list_review_items(session)
    assert item.kind == "profile_change"
    assert item.payload == {"category": "Software", "priority": "High"}
    U.approve_review_item(session, item.id)
    assert (project.category, project.priority) == ("Software", "High")


def test_blockers_and_progress_note_are_kept_on_the_session(session, settings, project):
    drop(settings, doc_with(
        session={"date": "2026-12-11", "outcome_summary": "did things"},
        project_status={"blockers": ["No API key", "Waiting for review"],
                        "progress_note": "Half done."}))
    run(session, settings)
    assert R.list_sessions(session, project.id)[0].follow_up == (
        "Progress: Half done.\nBlockers: No API key; Waiting for review")


def test_action_state_and_due_date_are_stored_and_updated(session, settings, project):
    drop(settings, doc_with(actions={"created": [
        {"title": "Set up Alembic", "status": "In progress", "due_date": "2026-12-20"},
        {"title": "New one", "status": "Next"}]}))
    run(session, settings)
    got = {a.title: (a.board_status, a.due_date) for a in R.list_actions(session, project.id)}
    assert got == {"Set up Alembic": ("In progress", date(2026, 12, 20)),
                   "New one": ("Next", None)}


def test_reporting_the_same_facts_again_creates_no_duplicates(session, settings, project):
    body = doc_with(decisions=[{"decision": "Use SQLite"}],
                    actions={"completed": [{"title": "Set up Alembic"}]})
    drop(settings, body, "dup-1")
    run(session, settings)
    for item in U.list_review_items(session):
        U.approve_review_item(session, item.id)
    drop(settings, body, "dup-2")
    run(session, settings)
    assert len(R.list_decisions(session, project.id)) == 1
    assert [a.title for a in R.list_actions(session, project.id)] == ["Set up Alembic"]
    assert U.list_review_items(session) == []


def test_milestone_target_date_is_updated_when_stated(session, settings, project):
    from app.services import milestones as M
    M.create_milestone(session, project.id, "v1", target_date=date(2027, 1, 1))
    drop(settings, doc_with(milestones=[{"name": "v1", "status": None,
                                         "target_date": "2027-02-01"}]), "mile-1")
    run(session, settings)
    drop(settings, doc_with(milestones=[{"name": "v1", "target_date": None}]), "mile-2")
    run(session, settings)
    assert M.list_milestones(session, project.id)[0].target_date == date(2027, 2, 1)


def test_imported_milestones_switch_the_module_on(session, settings, project):
    P.set_modules(session, project.id, ["actions"])
    drop(settings, doc_with(milestones=[{"name": "v1"}]), "mile-on")
    run(session, settings)
    assert P.enabled_modules(project) == ["actions", "milestones"]


def test_milestone_start_date_is_imported_and_a_bad_one_is_ignored(session, settings, project):
    from app.services import milestones as M
    drop(settings, doc_with(milestones=[
        {"name": "ok", "start_date": "2027-01-01", "target_date": "2027-02-01"},
        {"name": "bad", "start_date": "2027-03-01", "target_date": "2027-02-01"}]), "start-1")
    (out,) = run(session, settings)
    assert out.disposition == "applied", out.messages
    got = {m.name: (m.start_date, m.target_date) for m in M.list_milestones(session, project.id)}
    assert got == {"ok": (date(2027, 1, 1), date(2027, 2, 1)), "bad": (None, date(2027, 2, 1))}
