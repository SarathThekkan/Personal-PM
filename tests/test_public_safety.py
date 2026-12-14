from pathlib import Path

from scripts.check_public_safety import check_files, check_path, scan_text


def test_forbidden_paths():
    assert check_path("PersonalPM_DATA/database/personal_pm.sqlite")
    assert check_path("data/app.db")
    assert check_path(".env")
    assert check_path(".personal_pm.json")
    assert check_path("config.local.toml")
    assert check_path("app/main.py") is None
    assert check_path(".personal_pm.example.json") is None


def test_detects_secret_like_strings():
    fake = "sk-ant-" + "a" * 30
    assert scan_text("x.py", f'KEY = "{fake}"')
    assert scan_text("x.py", 'password = "' + "abcdefgh12345678" + '"')
    assert not scan_text("x.py", "password = None")


def test_check_files_clean_and_dirty(tmp_path: Path):
    (tmp_path / "ok.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "bad.py").write_text("t = 'ghp_" + "A" * 36 + "'\n", encoding="utf-8")
    assert check_files(tmp_path, ["ok.py"]) == []
    assert check_files(tmp_path, ["bad.py"])
