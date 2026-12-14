"""Configuration: where the real data lives (SRS 6.5, 8.3, CLAUDE.md)."""
from __future__ import annotations

import os
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, fields
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ENV_VAR = "PERSONAL_PM_DATA_DIR"
SUBFOLDERS = (
    "database",
    "projects",
    "inbox",
    "inbox/processed",
    "inbox/rejected",
    "backups",
    "exports",
)
DEFAULT_STALE_DAYS = 14


@dataclass(frozen=True)
class AutoApply:
    """Which update-file record types are applied without review (OD-015 defaults)."""

    sessions: bool = True
    links: bool = True
    lessons: bool = True
    actions: bool = True
    decisions: bool = True
    outputs: bool = True
    next_action: bool = True
    milestones: bool = True
    spend: bool = True
    profile: bool = True  # fills empty project fields only; changes are always reviewed


@dataclass(frozen=True)
class AlertThresholds:
    """Configurable alert thresholds (SRS Section 10)."""

    output_review_days: int = 7  # Not-reviewed output older than this
    renewal_days: int = 14  # subscription renewal within this many days
    milestone_days: int = 7  # milestone target within this many days
    client_review_days: int = 14  # client review open longer than this is overdue


@dataclass(frozen=True)
class AutoBackup:
    """Automatic backup at start-up (BAK-002, OD-007)."""

    enabled: bool = True
    retention: int = 14  # newest automatic backups to keep; manual backups are never pruned


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    stale_days: int = DEFAULT_STALE_DAYS
    auto_apply: AutoApply = AutoApply()
    alerts: AlertThresholds = AlertThresholds()
    backup: AutoBackup = AutoBackup()

    @property
    def database_path(self) -> Path:
        return self.data_dir / "database" / "personal_pm.sqlite"

    @property
    def inbox_dir(self) -> Path:
        return self.data_dir / "inbox"

    @property
    def processed_dir(self) -> Path:
        return self.inbox_dir / "processed"

    @property
    def rejected_dir(self) -> Path:
        return self.inbox_dir / "rejected"

    @property
    def backups_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"

    @property
    def projects_dir(self) -> Path:
        return self.data_dir / "projects"


def _data_dir_from_toml(repo_root: Path) -> Path | None:
    path = repo_root / "config.local.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return None
    value = data.get("data_dir")
    return Path(value) if isinstance(value, str) and value.strip() else None


def resolve_data_dir(
    repo_root: Path = REPO_ROOT, env: Mapping[str, str] | None = None
) -> Path:
    """Order: PERSONAL_PM_DATA_DIR, then config.local.toml `data_dir`, then ../PersonalPM_DATA."""
    env = os.environ if env is None else env
    from_env = env.get(ENV_VAR, "").strip()
    if from_env:
        return Path(from_env)
    from_toml = _data_dir_from_toml(repo_root)
    if from_toml is not None:
        return from_toml
    return (repo_root.parent / "PersonalPM_DATA").resolve()


def _read_toml(repo_root: Path) -> dict:
    try:
        return tomllib.loads((repo_root / "config.local.toml").read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def _auto_apply_from(data: dict) -> AutoApply:
    section = data.get("auto_apply")
    if not isinstance(section, dict):
        return AutoApply()
    known = {f.name for f in fields(AutoApply)}
    return AutoApply(**{k: v for k, v in section.items() if k in known and isinstance(v, bool)})


def _alerts_from(data: dict) -> AlertThresholds:
    section = data.get("alerts")
    if not isinstance(section, dict):
        return AlertThresholds()
    known = {f.name for f in fields(AlertThresholds)}
    return AlertThresholds(**{k: v for k, v in section.items()
                              if k in known and isinstance(v, int) and v > 0})


def _backup_from(data: dict) -> AutoBackup:
    section = data.get("backup")
    if not isinstance(section, dict):
        return AutoBackup()
    enabled, keep = section.get("auto", True), section.get("retention", 14)
    return AutoBackup(
        enabled=enabled if isinstance(enabled, bool) else True,
        retention=keep if isinstance(keep, int) and not isinstance(keep, bool) and keep > 0 else 14)


def ensure_data_folders(data_dir: Path, repo_root: Path = REPO_ROOT) -> Settings:
    for sub in SUBFOLDERS:
        (data_dir / sub).mkdir(parents=True, exist_ok=True)
    data = _read_toml(repo_root)
    stale = data.get("stale_days")
    return Settings(
        data_dir=data_dir,
        stale_days=stale if isinstance(stale, int) and stale > 0 else DEFAULT_STALE_DAYS,
        auto_apply=_auto_apply_from(data),
        alerts=_alerts_from(data),
        backup=_backup_from(data),
    )


def load_settings() -> Settings:
    return ensure_data_folders(resolve_data_dir())
