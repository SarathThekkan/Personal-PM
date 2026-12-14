from datetime import date, datetime

import pytest

from app.config import AlertThresholds, ensure_data_folders
from app.integrations import backup as B
from app.services import alerts as A
from app.services import milestones as M
from app.services import projects as P
from app.services import registers as R
from app.services import spend as S

TODAY = date(2026, 12, 20)


@pytest.fixture
def settings(tmp_path):
    return ensure_data_folders(tmp_path / "data", repo_root=tmp_path)


def kinds(alerts):
    return sorted((a.kind, a.severity) for a in alerts)


def test_no_alerts_on_empty_database(session, settings):
    assert A.compute_alerts(session, TODAY, settings) == []


def test_stale_and_overdue_are_breaches(session, settings):
    p = P.create_project(session, name="Old", status="Active")
    p.created_at = datetime(2026, 1, 1)
    R.create_action(session, p.id, "late", due_date=date(2026, 12, 1)).updated_at = datetime(2026, 1, 2)
    got = kinds(A.compute_alerts(session, TODAY, settings))
    assert ("Stale project", "breach") in got and ("Overdue action", "breach") in got


def test_paused_project_not_stale(session, settings):
    p = P.create_project(session, name="Paused", status="Paused")
    p.created_at = datetime(2026, 1, 1)
    assert A.compute_alerts(session, TODAY, settings) == []


def test_unreviewed_output_reminder_respects_threshold(session, settings):
    p = P.create_project(session, name="p", status="Planned")
    o = R.create_output(session, p.id, "report")
    o.created_at = datetime(2026, 12, 10)  # 10 days old
    assert ("Review reminder", "warning") in kinds(A.compute_alerts(session, TODAY, settings))
    lenient = ensure_data_folders(settings.data_dir)
    lenient = type(lenient)(**{**lenient.__dict__, "alerts": AlertThresholds(output_review_days=30)})
    assert A.compute_alerts(session, TODAY, lenient) == []
    R.update_output(session, o.id, verification_status="Reviewed")
    assert A.compute_alerts(session, TODAY, settings) == []


def test_renewal_and_milestone_warnings(session, settings):
    p = P.create_project(session, name="p", status="Planned")
    R.create_tool(session, "Soon", renewal_date=date(2026, 12, 25))
    R.create_tool(session, "Far", renewal_date=date(2027, 6, 1))
    R.create_tool(session, "Past", renewal_date=date(2026, 12, 1))
    M.create_milestone(session, p.id, "Soon", target_date=date(2026, 12, 22))
    M.create_milestone(session, p.id, "Late", target_date=date(2026, 12, 1))
    M.create_milestone(session, p.id, "Far", target_date=date(2027, 3, 1))
    got = A.compute_alerts(session, TODAY, settings)
    assert kinds(got) == [("Overdue milestone", "breach"), ("Renewal reminder", "warning"),
                          ("Upcoming milestone", "warning")]
    assert "Soon" in next(a for a in got if a.kind == "Renewal reminder").message


def test_spend_over_budget_is_breach(session, settings):
    p = P.create_project(session, name="p", status="Planned")
    S.add_usage_cost(session, p.id, "2026-12", 30)
    S.set_budget(session, p.id, 20)
    S.set_budget(session, None, 25)
    got = A.compute_alerts(session, TODAY, settings)
    assert kinds(got) == [("AI spend warning", "breach")] * 2
    S.set_budget(session, p.id, 50)
    S.set_budget(session, None, 50)
    assert A.compute_alerts(session, TODAY, settings) == []


def test_inbox_alerts(session, settings):
    p = P.create_project(session, name="p", status="Planned")
    import json
    from pathlib import Path

    from app.integrations import inbox
    from app.services import update_import as U
    root = Path(__file__).resolve().parents[1]
    doc = json.loads((root / "sample_data" / "2026-12-09T1430_PER-001_claude-code.json").read_text("utf-8"))
    (settings.inbox_dir / "upd-a.json").write_text(json.dumps(doc | {"update_id": "upd-a"}), encoding="utf-8")
    other = json.loads(json.dumps(doc))
    other["update_id"] = "upd-b"
    other["project"]["project_id"] = "PER-404"
    (settings.inbox_dir / "upd-b.json").write_text(json.dumps(other), encoding="utf-8")
    (settings.inbox_dir / "upd-c.json").write_text("{bad", encoding="utf-8")
    inbox.scan_inbox(session, settings)
    msgs = [a.message for a in A.compute_alerts(session, TODAY, settings) if a.kind == "Inbox review"]
    assert any("wait for your confirmation" in m for m in msgs)
    assert any("held" in m for m in msgs) and any("rejected" in m for m in msgs)
    assert U.list_review_items(session) and p.id


def test_backup_failure_alert_and_recovery(session, settings):
    with pytest.raises(B.BackupError):
        B.create_backup(settings)  # no database yet -> failure is recorded
    assert ("Backup warning", "breach") in kinds(A.compute_alerts(session, TODAY, settings))
    settings.database_path.write_bytes(b"")  # not a database, but backup of empty file works
    import sqlite3
    sqlite3.connect(settings.database_path).close()
    B.create_backup(settings)
    assert A.compute_alerts(session, TODAY, settings) == []


def test_breaches_sorted_before_warnings(session, settings):
    p = P.create_project(session, name="p", status="Planned")
    R.create_tool(session, "Soon", renewal_date=date(2026, 12, 25))
    M.create_milestone(session, p.id, "Late", target_date=date(2026, 12, 1))
    got = A.compute_alerts(session, TODAY, settings)
    assert [a.severity for a in got] == ["breach", "warning"]


def test_thresholds_read_from_toml(tmp_path):
    (tmp_path / "config.local.toml").write_text("[alerts]\nrenewal_days = 3\nbogus = 1\nmilestone_days = 'x'\n", encoding="utf-8")
    s = ensure_data_folders(tmp_path / "d", repo_root=tmp_path)
    assert s.alerts.renewal_days == 3 and s.alerts.milestone_days == 7






