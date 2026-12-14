"""Shared vocabularies (SRS 4.19). Statuses are defaults; values are configurable (PAI-004)."""
from __future__ import annotations

TRACKS = ("Personal",)
CLASSIFICATIONS = ("Public", "Personal", "Confidential - work", "Confidential - client")
PROJECT_STATUSES = ("Idea", "Planned", "Active", "Paused", "Blocked", "Completed", "Abandoned")
PRIORITIES = ("Low", "Medium", "High", "Critical")
BOARD_STATUSES = ("Backlog", "Next", "In progress", "Blocked", "Done")
VERIFICATION_STATUSES = ("Not reviewed", "Reviewed", "Tested", "Accepted")
OUTPUT_TYPES = ("code", "document", "design", "dataset", "prompt", "other")
LINK_TYPES = (
    "conversation", "claude_project", "artifact", "repository", "folder", "deployment", "other",
)
TOOL_TYPES = ("chat assistant", "coding agent", "IDE assistant", "image/media", "API")
PERSONAL_MODULES = (
    "ai_sessions", "actions", "decisions", "lessons", "links", "outputs", "milestones",
)
DEFAULT_PERSONAL_MODULES = (
    "ai_sessions", "actions", "decisions", "lessons", "links", "outputs", "milestones",
)
ID_PREFIX = {"Personal": "PER"}
PROMPT_KINDS = (
    "prompt", "system instruction", "CLAUDE.md", "skill", "agent configuration",
)
MILESTONE_STATUSES = ("Planned", "In progress", "Achieved", "Missed")

MODULES_BY_TRACK = {"Personal": PERSONAL_MODULES}
