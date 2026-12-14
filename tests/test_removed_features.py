"""P02: the old AI-update and AI-spend code are gone (database tables stay until P08)."""
from importlib.util import find_spec

import pytest

from app.config import ensure_data_folders


@pytest.mark.parametrize("module", [
    "app.services.update_import", "app.services.prompts", "app.services.spend",
    "app.calculations.spend", "app.integrations.inbox", "app.integrations.update_schema",
    "app.utils.notices",
])
def test_module_removed(module):
    package = module.rsplit(".", 1)[0]
    assert find_spec(package) is None or find_spec(module) is None


def test_the_old_auto_apply_settings_stay_gone(tmp_path):
    assert not hasattr(ensure_data_folders(tmp_path / "data", repo_root=tmp_path), "auto_apply")
