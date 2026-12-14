"""Fail if the repository would publish real data, local config or secrets.

Usage: python scripts/check_public_safety.py [--all]
By default checks files tracked by git (and staged). With --all it scans
every file under the repository that is not ignored by .gitignore.
Exit code 0 = clean, 1 = problems found.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_NAMES = {".env", ".personal_pm.json", "config.local.toml"}
FORBIDDEN_SUFFIXES = (".sqlite", ".sqlite3", ".db", ".db-journal")
FORBIDDEN_DIRS = {"PersonalPM_DATA"}
TEXT_SUFFIXES = {
    ".py", ".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".cfg", ".ini",
    ".bat", ".csv", ".html", ".ps1", ".sh", "",
}
SKIP_SECRET_SCAN = {"scripts/check_public_safety.py", "tests/test_public_safety.py"}

SECRET_PATTERNS = [
    ("private key block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("Anthropic-style key", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("OpenAI-style key", re.compile(r"\bsk-[A-Za-z0-9]{32,}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b")),
    ("GitHub fine-grained token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("AWS access key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}\b")),
    (
        "assigned secret",
        re.compile(
            r"(?i)\b(?:api[_-]?key|secret|token|password|passwd)\b\s*[:=]\s*"
            r"[\"'][A-Za-z0-9/+_\-]{16,}[\"']"
        ),
    ),
]


def list_files(root: Path, include_untracked: bool) -> list[str]:
    cmd = ["git", "ls-files"]
    if include_untracked:
        cmd += ["--cached", "--others", "--exclude-standard"]
    out = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True)
    return [line for line in out.stdout.splitlines() if line.strip()]


def check_path(rel: str) -> str | None:
    p = Path(rel)
    is_env_variant = p.name.startswith(".env.") and p.name != ".env.example"
    if p.name in FORBIDDEN_NAMES or is_env_variant:
        return f"forbidden file: {rel}"
    if p.name.lower().endswith(FORBIDDEN_SUFFIXES):
        return f"database file: {rel}"
    if any(part in FORBIDDEN_DIRS for part in p.parts):
        return f"real-data folder: {rel}"
    return None


def scan_text(rel: str, text: str) -> list[str]:
    problems = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                problems.append(f"{rel}:{lineno}: looks like {label}")
    return problems


def check_files(root: Path, files: list[str]) -> list[str]:
    problems: list[str] = []
    for rel in files:
        bad = check_path(rel)
        if bad:
            problems.append(bad)
            continue
        norm = rel.replace("\\", "/")
        path = root / rel
        if norm in SKIP_SECRET_SCAN or not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        problems.extend(scan_text(norm, text))
    return problems


def main(argv: list[str]) -> int:
    root = Path(__file__).resolve().parents[1]
    files = list_files(root, include_untracked="--all" in argv)
    problems = check_files(root, files)
    if problems:
        print("Public-safety check FAILED:")
        for item in problems:
            print(f"  - {item}")
        return 1
    print(f"Public-safety check passed ({len(files)} files).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
