"""PreToolUse hook: allow at most two GitHub sync windows per day.

A sync window is every remote git/gh command run within WINDOW_MINUTES
of the first remote command of that window. Local git (commit, log,
diff, ...) is never limited.

Owner override for one day: create `.claude/allow_extra_sync` containing
today's date (YYYY-MM-DD).

Exit 0 = allow (normal permission rules still apply), exit 2 = block.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

MAX_WINDOWS_PER_DAY = 2
WINDOW_MINUTES = 30

REMOTE_GIT = re.compile(r"\bgit\b[^;&|\n]*?\s(push|pull|fetch|clone|ls-remote)\b")
GH_CMD = re.compile(r"(^|[;&|\s(])gh\s+(?!auth\s+status)(?!help)\S+")


def project_dir() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR", Path(__file__).resolve().parents[2]))


def is_remote(command: str) -> bool:
    return bool(REMOTE_GIT.search(command) or GH_CMD.search(command))


def load_log(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if not is_remote(command):
        return 0
    if re.search(r"\bgit\b[^;&|\n]*\spush\b[^;&|\n]*(\s--force\S*|\s-f\b|\s\+\S)", command):
        print("Blocked by git_sync_guard: force-push is never allowed in this repository.", file=sys.stderr)
        return 2

    root = project_dir()
    now = datetime.now()
    today = now.strftime("%Y-%m-%d")

    override = root / ".claude" / "allow_extra_sync"
    if override.exists() and override.read_text(encoding="utf-8").strip() == today:
        return 0

    log_path = root / ".claude" / "sync_log.json"
    log = load_log(log_path)
    windows = [datetime.fromisoformat(w) for w in log.get(today, [])]

    if windows and now - windows[-1] <= timedelta(minutes=WINDOW_MINUTES):
        return 0  # still inside the current window

    if len(windows) >= MAX_WINDOWS_PER_DAY:
        print(
            f"Blocked by git_sync_guard: the {MAX_WINDOWS_PER_DAY} GitHub sync windows "
            f"for {today} are used ({', '.join(w.strftime('%H:%M') for w in windows)}). "
            "Keep committing locally and push in tomorrow's first window. "
            "Do not work around this guard.",
            file=sys.stderr,
        )
        return 2

    windows.append(now)
    log = {today: [w.isoformat(timespec="minutes") for w in windows]}  # keep today only
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")
    print(
        f"git_sync_guard: sync window {len(windows)}/{MAX_WINDOWS_PER_DAY} for {today} "
        f"opened at {now:%H:%M}; it stays open for {WINDOW_MINUTES} minutes.",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
