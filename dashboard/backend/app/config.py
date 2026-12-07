from pathlib import Path

# dashboard/backend/app/config.py -> repo root is 3 levels up
REPO_ROOT = Path(__file__).resolve().parents[3]
DASHBOARD_DIR = Path(__file__).resolve().parents[2]
DB_PATH = DASHBOARD_DIR / "dashboard.db"

# repo-root entries that are not HTB targets
EXCLUDE_DIRS = {
    "dashboard",
    ".git",
    ".claude",
    "attachments",
    "harness-logs",  # Phase 3 harness-log data, not an HTB target — see dashboard/harness-log/SPEC.md
}

# target folders that are multi-stage chains, not a single machine
MULTI_STAGE_TARGETS = {"CJ_CTF"}
