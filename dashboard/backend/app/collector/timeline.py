"""Builds a per-target timeline from logs/action-log.md (richer) or, when absent,
from notes/evidence-index.md timestamps (coarser fallback). Read-only."""
import re
from pathlib import Path

TS_HEADER_RE = re.compile(r"시각\s*\(?\s*(UTC|KST)\s*\)?")


def _split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _is_separator(cells: list[str]) -> bool:
    return all(re.match(r"^:?-+:?$", c or "-") for c in cells)


def parse_action_log(target_dir: Path) -> list[dict]:
    path = target_dir / "logs" / "action-log.md"
    if not path.exists():
        return []
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    rows = []
    header_seen = False
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if not header_seen and any("Turn" in c for c in cells):
            header_seen = True
            continue
        if not header_seen or _is_separator(cells):
            continue
        padded = cells + [""] * (8 - len(cells))
        turn_raw = padded[0]
        try:
            turn = int(re.sub(r"\D", "", turn_raw)) if turn_raw else None
        except ValueError:
            turn = None
        rows.append(
            {
                "source": "action_log",
                "turn": turn,
                "ts_raw": padded[1],
                "tz_label": "KST",
                "stage": padded[2],
                "action": padded[3],
                "actor_target": padded[4],
                "result": padded[5],
                "evidence_id": padded[6] if padded[6] != "—" else None,
                "note": padded[7],
            }
        )
    return rows


def parse_evidence_as_timeline(target_dir: Path) -> list[dict]:
    """Fallback: synthesize coarse timeline entries from evidence-index.md when
    there's no action-log.md for this target."""
    idx = target_dir / "notes" / "evidence-index.md"
    if not idx.exists():
        return []
    try:
        lines = idx.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    tz_label = None
    rows = []
    header_seen = False
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = _split_row(line)
        if not header_seen and any("ID" in c for c in cells):
            header_seen = True
            m = TS_HEADER_RE.search(" ".join(cells))
            tz_label = m.group(1) if m else None
            continue
        if not header_seen or _is_separator(cells):
            continue
        if not re.match(r"^E\d+[a-z]?$", cells[0] or ""):
            continue
        padded = cells + [""] * (7 - len(cells))
        rows.append(
            {
                "source": "evidence",
                "turn": None,
                "ts_raw": padded[1],
                "tz_label": tz_label,
                "stage": padded[2],
                "action": padded[3],
                "actor_target": None,
                "result": padded[6],
                "evidence_id": padded[0],
                "note": padded[4],
            }
        )
    return rows


def build_timeline(target_dir: Path) -> list[dict]:
    action_log_rows = parse_action_log(target_dir)
    if action_log_rows:
        return action_log_rows
    return parse_evidence_as_timeline(target_dir)
