"""Read the same .env keys as the Claude lessons. Never print their values."""

import os
from pathlib import Path

from dotenv import dotenv_values

TASK_DIR = Path(__file__).resolve().parent
# Support both the original mine/task_12 layout and a task folder beside the repo.
REPO_DIR = next(
    (candidate for candidate in (TASK_DIR, *TASK_DIR.parents,
                                 TASK_DIR.parent / "TCS_FDE_Training")
     if (candidate / "Docs/Assessments/Day-12/it_sector.txt").is_file()),
    TASK_DIR.parent.parent,
)
KNOWLEDGE_FILE = REPO_DIR / "Docs/Assessments/Day-12/it_sector.txt"


def load_settings():
    # Read on every Streamlit rerun, so adding a key does not need a restart.
    # Blank entries in the task .env must not hide keys in the root .env.
    settings = {}
    for source in (dotenv_values(REPO_DIR / ".env", encoding="utf-8-sig"),
                   dotenv_values(TASK_DIR / ".env", encoding="utf-8-sig"), os.environ):
        settings.update({key: value.strip() for key, value in source.items() if value and value.strip()})
    settings.setdefault("CLAUDE_MODEL", "claude-haiku-5-5")
    settings.setdefault("VOYAGE_MODEL", "voyage-4-lite")
    settings.setdefault("MCP_SERVER_URL", "http://127.0.0.1:3001/mcp")
    return settings
