"""Reads HTB-Solver target folders and evidence-index.md tables; writes nothing back to the repo."""
import re
from datetime import datetime, timezone
from pathlib import Path

from ..config import REPO_ROOT, EXCLUDE_DIRS, MULTI_STAGE_TARGETS
from ..models import Target, Evidence, TimelineEvent, OperationNode, OperationEdge
from .timeline import build_timeline
from .operation_map import build_stage_nodes, is_multi_stage
from .harness_log import sync_harness

JUDGMENT_RE = re.compile(
    r"(?:종합\s*판정|상태)\s*[:：]\s*\*{0,2}(READY_WITH_WARNINGS|READY|BLOCKED)"
)
STATUS_LABELS = {
    "READY": "완료",
    "READY_WITH_WARNINGS": "완료(경고)",
    "BLOCKED": "차단",
}


def find_target_dirs() -> list[Path]:
    dirs = []
    for p in sorted(REPO_ROOT.iterdir()):
        if not p.is_dir():
            continue
        if p.name in EXCLUDE_DIRS:
            continue
        if p.name.startswith("."):
            continue
        dirs.append(p)
    return dirs


def find_writeup(target_dir: Path) -> Path | None:
    # multi-stage chains document overall progress in README.md; a per-stage
    # "*WRITEUP*.md" glob would arbitrarily pick one stage's file instead.
    if target_dir.name in MULTI_STAGE_TARGETS:
        readme = target_dir / "README.md"
        if readme.exists():
            return readme
    candidates = sorted(target_dir.glob("*[Ww]riteup*.md"))
    if candidates:
        return candidates[0]
    return None


def detect_status(target_dir: Path, writeup_path: Path | None) -> str:
    if writeup_path is not None:
        try:
            text = writeup_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            text = ""
        m = JUDGMENT_RE.search(text)
        if m:
            return STATUS_LABELS.get(m.group(1), "작성중")
        if target_dir.name in MULTI_STAGE_TARGETS:
            return "진행중"
        # writeup exists but neither known judgment pattern matched — could be a
        # genuine in-progress draft, or a writeup that uses a third judgment
        # format this parser doesn't recognize yet. Distinguish instead of
        # silently lumping both into "작성중" (AGENTS.md §9 judgment section
        # should be present once a writeup is substantially written).
        if "작성 전 증적 감사" in text or re.search(r"판정", text):
            return "작성중(판정 미인식)"
        return "작성중"

    # no writeup yet — did meaningful work happen?
    signal_dirs = ["scans", "http", "logs", "scripts", "notes", "loot", "artifacts"]
    for d in signal_dirs:
        sub = target_dir / d
        if sub.exists() and any(sub.iterdir()):
            return "진행중"
    return "미착수"


def count_files(target_dir: Path, subdir: str) -> int:
    sub = target_dir / subdir
    if not sub.exists():
        return 0
    return sum(1 for f in sub.rglob("*") if f.is_file())


EVIDENCE_ROW_RE = re.compile(r"^\|\s*(E\d+[a-z]?)\s*\|(.*)\|\s*$")


def parse_evidence_index(target_dir: Path) -> list[dict]:
    idx = target_dir / "notes" / "evidence-index.md"
    if not idx.exists():
        return []
    try:
        lines = idx.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return []

    rows = []
    header_cols: list[str] | None = None
    for line in lines:
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if header_cols is None and any("ID" in c for c in cells):
            header_cols = cells
            continue
        if header_cols and set(cells) <= {""} :
            continue
        if re.match(r"^:?-+:?$", cells[0] or "-"):
            continue
        m = EVIDENCE_ROW_RE.match(line)
        if not m:
            continue
        eid = m.group(1)
        rest = [c.strip().strip("*").strip() for c in m.group(2).split("|")]
        # expected order per AGENTS.md: 시각 | 단계 | 명령/요청 | 파일 경로 | 핵심 확인 내용 | 민감도 | 상태 | (카테고리)
        padded = rest + [""] * (7 - len(rest))
        rows.append(
            {
                "evidence_id": eid,
                "timestamp": padded[0],
                "stage": padded[1],
                "command": padded[2],
                "file_path": padded[3],
                "summary": padded[4],
                "sensitivity": padded[5],
                "status": padded[6],
            }
        )
    return rows


def sync_all(db) -> dict:
    synced = 0
    for target_dir in find_target_dirs():
        name = target_dir.name
        writeup = find_writeup(target_dir)
        status = detect_status(target_dir, writeup)
        kind = "multi-stage" if name in MULTI_STAGE_TARGETS else "machine"
        evidence_rows = parse_evidence_index(target_dir)
        script_count = count_files(target_dir, "scripts")

        target = db.query(Target).filter_by(name=name).one_or_none()
        if target is None:
            target = Target(name=name)
            db.add(target)

        target.kind = kind
        target.status = status
        target.folder_path = str(target_dir.relative_to(REPO_ROOT))
        target.writeup_path = (
            str(writeup.relative_to(REPO_ROOT)) if writeup else None
        )
        target.evidence_count = len(evidence_rows)
        target.script_count = script_count
        target.last_synced_at = datetime.now(timezone.utc)
        db.flush()

        db.query(Evidence).filter_by(target_id=target.id).delete()
        for row in evidence_rows:
            db.add(Evidence(target_id=target.id, **row))

        db.query(TimelineEvent).filter_by(target_id=target.id).delete()
        for row in build_timeline(target_dir):
            db.add(TimelineEvent(target_id=target.id, **row))

        db.query(OperationEdge).filter_by(target_id=target.id).delete()
        db.query(OperationNode).filter_by(target_id=target.id).delete()
        db.flush()
        if is_multi_stage(name):
            stage_nodes, stage_edges = build_stage_nodes(target_dir)
            key_to_id: dict[str, int] = {}
            for sn in stage_nodes:
                node = OperationNode(target_id=target.id, **sn)
                db.add(node)
                db.flush()
                key_to_id[sn["stage_key"]] = node.id
            for from_key, to_key in stage_edges:
                db.add(
                    OperationEdge(
                        target_id=target.id,
                        from_node_id=key_to_id[from_key],
                        to_node_id=key_to_id[to_key],
                    )
                )
        else:
            db.add(
                OperationNode(
                    target_id=target.id,
                    stage_key="self",
                    label=name,
                    kind="target",
                    status=status,
                    order_index=None,
                    folder_path=target.folder_path,
                )
            )

        synced += 1

    db.commit()
    harness_result = sync_harness(db)
    return {"targets_synced": synced, **harness_result}
