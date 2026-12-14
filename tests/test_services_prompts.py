import pytest

from app.services import projects as P
from app.services import prompts as PR
from app.services.errors import NotFoundError, ValidationError


def test_create_and_ids(session):
    a = PR.create_prompt(session, "Code review", "Review this diff for bugs.", tags=["Review", "code", "review"])
    b = PR.create_prompt(session, "Repo rules", "# Rules", kind="CLAUDE.md")
    assert (a.business_id, b.business_id) == ("PRM-001", "PRM-002")
    assert a.tags == ["review", "code"]  # lower-cased, de-duplicated


def test_validation(session):
    with pytest.raises(ValidationError):
        PR.create_prompt(session, " ", "x")
    with pytest.raises(ValidationError):
        PR.create_prompt(session, "n", " ")
    with pytest.raises(ValidationError):
        PR.create_prompt(session, "n", "x", kind="poem")
    PR.create_prompt(session, "n", "x")
    with pytest.raises(ValidationError, match="already exists"):
        PR.create_prompt(session, "n", "y")


def test_secret_like_content_refused(session):  # PAI-018
    with pytest.raises(ValidationError, match="secret"):
        PR.create_prompt(session, "Setup", "Use key sk-ant-" + "q" * 30)
    p = PR.create_prompt(session, "ok", "fine")
    with pytest.raises(ValidationError, match="secret"):
        PR.update_prompt(session, p.id, effectiveness_notes="password: hunter2hunter2")


def test_new_version_keeps_old_and_links(session):
    proj = P.create_project(session, name="p")
    v1 = PR.create_prompt(session, "Plan", "v1 text", tags=["plan"])
    PR.link_project(session, v1.id, proj.id)
    v2 = PR.new_version(session, v1.id, "2", "v2 text", effectiveness_notes="better")
    assert v1.body == "v1 text" and v2.body == "v2 text" and v2.version == "2"
    assert [link.project_id for link in PR.linked_projects(session, v2.id)] == [proj.id]
    assert [i.version for i in PR.search(session, "plan")] == ["1", "2"]
    assert [i.version for i in PR.search(session, "plan", latest_only=True)] == ["2"]
    with pytest.raises(ValidationError):
        PR.new_version(session, v1.id, "2", "dup")


def test_search_filters(session):
    p1 = P.create_project(session, name="p1")
    a = PR.create_prompt(session, "Code review", "Check edge cases", tags=["review"])
    PR.create_prompt(session, "Image style", "watercolour", kind="skill",
                     effectiveness_notes="works great for posters")
    PR.link_project(session, a.id, p1.id)
    assert [i.name for i in PR.search(session, "EDGE")] == ["Code review"]
    assert [i.name for i in PR.search(session, "posters")] == ["Image style"]
    assert [i.name for i in PR.search(session, kind="skill")] == ["Image style"]
    assert [i.name for i in PR.search(session, tag="Review")] == ["Code review"]
    assert [i.name for i in PR.search(session, project_id=p1.id)] == ["Code review"]
    assert PR.search(session, "nothing") == []


def test_archive_unlink_and_errors(session):
    proj = P.create_project(session, name="p")
    a = PR.create_prompt(session, "A", "x")
    PR.link_project(session, a.id, proj.id)
    PR.unlink_project(session, a.id, proj.id)
    assert PR.linked_projects(session, a.id) == []
    PR.link_project(session, a.id, proj.id)  # relink restores
    assert len(PR.linked_projects(session, a.id)) == 1
    PR.archive_prompt(session, a.id)
    assert PR.search(session) == [] and len(PR.search(session, include_archived=True)) == 1
    with pytest.raises(NotFoundError):
        PR.get_prompt(session, 99)
    with pytest.raises(ValidationError):
        PR.update_prompt(session, a.id, bogus=1)
