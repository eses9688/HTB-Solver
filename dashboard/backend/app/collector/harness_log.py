"""Reads harness-logs/*.jsonl (Phase 3 AI-harness execution log) read-only.

Malformed lines are skipped, never guessed at or repaired — see
dashboard/harness-log/SPEC.md §5/§7-2's decisive-value reporting gate, which
this collector mirrors: nothing here fabricates a value a log line doesn't
actually contain.
"""
import json
from pathlib import Path

from ..config import REPO_ROOT
from ..models import HarnessEvent

LOG_DIR = REPO_ROOT / "harness-logs"

REQUIRED_FIELDS = ("schema_version", "event", "ts", "session_id", "actor", "data")


def find_log_files() -> list[Path]:
    if not LOG_DIR.exists():
        return []
    return sorted(LOG_DIR.glob("*.jsonl"))


def parse_log_file(path: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return rows

    rel_name = path.name
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue  # malformed line — skip, don't guess its content
        if not isinstance(obj, dict):
            continue
        if any(f not in obj for f in REQUIRED_FIELDS):
            continue  # doesn't match the schema's required envelope — skip
        rows.append(
            {
                "session_id": str(obj.get("session_id", "")),
                "event": str(obj.get("event", "")),
                "ts": str(obj.get("ts", "")),
                "target": obj.get("target"),
                "model": obj.get("model"),
                "data_json": json.dumps(obj.get("data", {}), ensure_ascii=False),
                "source_file": rel_name,
            }
        )
    return rows


def sync_harness(db) -> dict:
    db.query(HarnessEvent).delete()
    total = 0
    for path in find_log_files():
        for row in parse_log_file(path):
            db.add(HarnessEvent(**row))
            total += 1
    db.commit()
    return {"harness_events_synced": total}
