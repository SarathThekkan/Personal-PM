"""P02: the AI-update inbox and AI-spend code are gone (database tables stay until P08)."""
from importlib.util import find_spec

import pytest

from app.config import Settings, ensure_data_folders


@pytest.mark.parametrize("module", [
    "app.services.update_import", "app.services.prompts", "app.services.spend",
    "app.calculations.spend", "app.integrations.inbox", "app.integrations.update_schema",
    "app.utils.notices",
])
def test_module_removed(module):
    package = module.rsplit(".", 1)[0]
    assert find_spec(package) is None or find_spec(module) is None


def test_data_folder_has_no_inbox(tmp_path):
    settings = ensure_data_folders(tmp_path / "data", repo_root=tmp_path)
    assert not (tmp_path / "data" / "inbox").exists()
    assert not hasattr(Settings, "inbox_dir") and not hasattr(settings, "auto_apply")
