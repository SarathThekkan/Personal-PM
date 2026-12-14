from pathlib import Path

from app.config import SUBFOLDERS, Settings, ensure_data_folders, resolve_data_dir


def test_env_var_wins(tmp_path: Path):
    toml = tmp_path / "config.local.toml"
    toml.write_text(f'data_dir = "{(tmp_path / "fromtoml").as_posix()}"\n', encoding="utf-8")
    env = {"PERSONAL_PM_DATA_DIR": str(tmp_path / "fromenv")}
    assert resolve_data_dir(repo_root=tmp_path, env=env) == tmp_path / "fromenv"


def test_toml_used_when_no_env(tmp_path: Path):
    toml = tmp_path / "config.local.toml"
    toml.write_text(f'data_dir = "{(tmp_path / "fromtoml").as_posix()}"\n', encoding="utf-8")
    assert resolve_data_dir(repo_root=tmp_path, env={}) == tmp_path / "fromtoml"


def test_default_is_sibling_folder(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    assert resolve_data_dir(repo_root=repo, env={}) == (tmp_path / "PersonalPM_DATA").resolve()


def test_bad_toml_falls_back_to_default(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "config.local.toml").write_text("not = [valid", encoding="utf-8")
    assert resolve_data_dir(repo_root=repo, env={}) == (tmp_path / "PersonalPM_DATA").resolve()


def test_ensure_creates_folders(tmp_path: Path):
    settings = ensure_data_folders(tmp_path / "data")
    assert isinstance(settings, Settings)
    for sub in SUBFOLDERS:
        assert (tmp_path / "data" / sub).is_dir()
    assert settings.database_path == tmp_path / "data" / "database" / "personal_pm.sqlite"
    assert settings.inbox_dir == tmp_path / "data" / "inbox"
    assert settings.stale_days == 14


def test_ensure_is_idempotent(tmp_path: Path):
    ensure_data_folders(tmp_path / "d")
    ensure_data_folders(tmp_path / "d")


def test_auto_apply_defaults_and_toml_override(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    defaults = ensure_data_folders(tmp_path / "d1", repo_root=repo)
    assert defaults.auto_apply.sessions and defaults.auto_apply.actions
    (repo / "config.local.toml").write_text(
        "stale_days = 30\n[auto_apply]\nlessons = false\nbogus = true\nsessions = \"no\"\n",
        encoding="utf-8")
    custom = ensure_data_folders(tmp_path / "d2", repo_root=repo)
    assert custom.stale_days == 30
    assert custom.auto_apply.lessons is False
    assert custom.auto_apply.sessions is True  # non-bool value ignored
