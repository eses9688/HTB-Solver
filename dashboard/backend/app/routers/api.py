import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from .. import schemas
from ..collector.parser import sync_all
from ..config import REPO_ROOT
from ..db import get_db
from ..mask import mask_text
from ..models import Evidence, Target, TimelineEvent, OperationNode, OperationEdge, HarnessEvent

router = APIRouter(prefix="/api")


@router.post("/sync", response_model=schemas.SyncOut)
def sync(db: Session = Depends(get_db)):
    return sync_all(db)


@router.get("/overview", response_model=schemas.OverviewOut)
def overview(db: Session = Depends(get_db)):
    targets = db.query(Target).all()
    total_evidence = db.query(func.count(Evidence.id)).scalar() or 0
    completed = sum(1 for t in targets if t.status.startswith("완료"))
    in_progress = sum(1 for t in targets if t.status in ("진행중", "작성중"))
    not_started = sum(1 for t in targets if t.status == "미착수")
    blocked = sum(1 for t in targets if t.status == "차단")
    return schemas.OverviewOut(
        total=len(targets),
        completed=completed,
        in_progress=in_progress,
        not_started=not_started,
        blocked=blocked,
        total_evidence=total_evidence,
    )


@router.get("/targets", response_model=list[schemas.TargetOut])
def list_targets(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Target)
    if status:
        q = q.filter(Target.status == status)
    return q.order_by(Target.name).all()


@router.get("/targets/{target_id}", response_model=schemas.TargetDetailOut)
def get_target(target_id: int, public: bool = False, db: Session = Depends(get_db)):
    target = db.query(Target).filter_by(id=target_id).one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="target not found")
    if not public:
        return target
    base = schemas.TargetOut.model_validate(target)
    return schemas.TargetDetailOut(
        **base.model_dump(), evidence=[_mask_evidence(e) for e in target.evidence]
    )


def _mask_evidence(e: Evidence) -> schemas.EvidenceOut:
    out = schemas.EvidenceOut.model_validate(e)
    out.command = mask_text(out.command)
    out.file_path = mask_text(out.file_path)
    out.summary = mask_text(out.summary)
    return out


@router.get("/targets/{target_id}/evidence", response_model=list[schemas.EvidenceOut])
def get_target_evidence(target_id: int, public: bool = False, db: Session = Depends(get_db)):
    target = db.query(Target).filter_by(id=target_id).one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="target not found")
    if not public:
        return target.evidence
    return [_mask_evidence(e) for e in target.evidence]


@router.get("/targets/{target_id}/writeup", response_model=schemas.WriteupOut)
def get_target_writeup(target_id: int, public: bool = False, db: Session = Depends(get_db)):
    target = db.query(Target).filter_by(id=target_id).one_or_none()
    if target is None:
        raise HTTPException(status_code=404, detail="target not found")
    if not target.writeup_path:
        raise HTTPException(status_code=404, detail="no writeup for this target")

    full_path = (REPO_ROOT / target.writeup_path).resolve()
    if REPO_ROOT.resolve() not in full_path.parents:
        raise HTTPException(status_code=400, detail="invalid path")
    if not full_path.exists():
        raise HTTPException(status_code=404, detail="writeup file missing on disk")

    content = full_path.read_text(encoding="utf-8", errors="ignore")
    if public:
        content = mask_text(content)
    return schemas.WriteupOut(name=target.name, path=target.writeup_path, content=content)


@router.get("/evidence", response_model=list[schemas.EvidenceOut])
def list_all_evidence(public: bool = False, db: Session = Depends(get_db)):
    rows = db.query(Evidence).order_by(Evidence.target_id, Evidence.evidence_id).all()
    if not public:
        return rows
    return [_mask_evidence(e) for e in rows]


@router.get("/timeline", response_model=list[schemas.TimelineEventOut])
def list_timeline(target_id: int | None = None, public: bool = False, db: Session = Depends(get_db)):
    q = db.query(TimelineEvent)
    if target_id is not None:
        q = q.filter(TimelineEvent.target_id == target_id)
    rows = q.all()
    # sort chronologically within the limits of mixed source timestamps/timezones
    # (each row carries its own tz_label so the UI can show the caveat)
    rows.sort(key=lambda r: (r.ts_raw or "", r.turn or 0))
    if not public:
        return rows
    out = []
    for r in rows:
        item = schemas.TimelineEventOut.model_validate(r)
        item.action = mask_text(item.action)
        item.note = mask_text(item.note)
        item.actor_target = mask_text(item.actor_target)
        out.append(item)
    return out


@router.get("/operation-map", response_model=schemas.OperationMapOut)
def operation_map(public: bool = False, db: Session = Depends(get_db)):
    nodes = db.query(OperationNode).all()
    edges = db.query(OperationEdge).all()
    if not public:
        return schemas.OperationMapOut(nodes=nodes, edges=edges)
    masked_nodes = []
    for n in nodes:
        item = schemas.OperationNodeOut.model_validate(n)
        item.label = mask_text(item.label) or item.label
        item.folder_path = mask_text(item.folder_path)
        masked_nodes.append(item)
    return schemas.OperationMapOut(nodes=masked_nodes, edges=edges)


@router.get("/analytics", response_model=schemas.AnalyticsOut)
def analytics(db: Session = Depends(get_db)):
    targets = db.query(Target).all()
    evidence = db.query(Evidence).all()

    def count_by(items, key):
        out: dict[str, int] = {}
        for it in items:
            k = key(it) or "미상"
            out[k] = out.get(k, 0) + 1
        return [schemas.StatusCount(status=k, count=v) for k, v in out.items()]

    status_breakdown = count_by(targets, lambda t: t.status)
    evidence_by_sensitivity = count_by(evidence, lambda e: e.sensitivity)
    evidence_by_stage_status = count_by(evidence, lambda e: e.status)

    target_name = {t.id: t.name for t in targets}
    evidence_counts: dict[str, int] = {}
    for e in evidence:
        name = target_name.get(e.target_id, "?")
        evidence_counts[name] = evidence_counts.get(name, 0) + 1
    evidence_by_target = [
        {"target": k, "count": v} for k, v in sorted(evidence_counts.items())
    ]

    return schemas.AnalyticsOut(
        status_breakdown=status_breakdown,
        evidence_by_target=evidence_by_target,
        evidence_by_sensitivity=evidence_by_sensitivity,
        evidence_by_stage_status=evidence_by_stage_status,
    )


def _summarize_session(session_id: str, rows: list[HarnessEvent]) -> dict:
    """Builds the HarnessSessionOut fields from one session's raw event rows.

    Never fabricates duration/outcome: those come only from an actual
    session_end line if one exists (AGENTS.md §6 decisive-value gate).
    """
    rows_sorted = sorted(rows, key=lambda r: r.ts)
    started_at = rows_sorted[0].ts if rows_sorted else None
    last_event_at = rows_sorted[-1].ts if rows_sorted else None

    # A session can span several Stop boundaries (resume/compact), so several
    # session_end lines may exist — the most recent one is the current summary.
    session_ends = [r for r in rows_sorted if r.event == "session_end"]
    session_end = session_ends[-1] if session_ends else None
    if session_end is not None:
        end_data = json.loads(session_end.data_json)
        outcome = end_data.get("outcome", "completed")
        duration_sec = end_data.get("duration_sec")
    else:
        outcome = "in_progress"
        duration_sec = None

    targets = sorted({r.target for r in rows_sorted if r.target})
    # model is only present on some hook events (observed: session_start carries
    # it, PostToolUse/PostToolUseFailure do not) — take whichever row has it.
    model = next((r.model for r in rows_sorted if r.model), None)

    tool_calls = [r for r in rows_sorted if r.event == "tool_call"]

    def tool_outcome_count(outcome_val: str) -> int:
        n = 0
        for r in tool_calls:
            if json.loads(r.data_json).get("outcome") == outcome_val:
                n += 1
        return n

    approval_rows = [r for r in rows_sorted if r.event == "approval_request"]
    approval_denied = sum(
        1 for r in approval_rows if json.loads(r.data_json).get("decision") == "denied"
    )

    return {
        "session_id": session_id,
        "started_at": started_at,
        "last_event_at": last_event_at,
        "outcome": outcome,
        "duration_sec": duration_sec,
        "targets": targets,
        "model": model,
        "event_count": len(rows_sorted),
        "tool_calls": len(tool_calls),
        "tool_success": tool_outcome_count("success"),
        "tool_failure": tool_outcome_count("failure"),
        "tool_blocked": tool_outcome_count("blocked"),
        "retries": sum(1 for r in rows_sorted if r.event == "retry"),
        "policy_blocks": sum(1 for r in rows_sorted if r.event == "policy_block"),
        "approval_requests": len(approval_rows),
        "approval_denied": approval_denied,
        "user_interventions": sum(1 for r in rows_sorted if r.event == "user_intervention"),
        "has_session_end": session_end is not None,
    }


@router.get("/harness/sessions", response_model=list[schemas.HarnessSessionOut])
def list_harness_sessions(db: Session = Depends(get_db)):
    rows = db.query(HarnessEvent).all()
    by_session: dict[str, list[HarnessEvent]] = {}
    for r in rows:
        by_session.setdefault(r.session_id, []).append(r)
    sessions = [_summarize_session(sid, rs) for sid, rs in by_session.items()]
    sessions.sort(key=lambda s: s["started_at"] or "", reverse=True)
    return sessions


def _mask_event_data(data: dict, public: bool) -> dict:
    if not public:
        return data
    out = dict(data)
    for key in ("summary", "reason", "action", "message", "claim"):
        if isinstance(out.get(key), str):
            out[key] = mask_text(out[key])
    return out


@router.get("/harness/sessions/{session_id}", response_model=schemas.HarnessSessionDetailOut)
def get_harness_session(session_id: str, public: bool = False, db: Session = Depends(get_db)):
    rows = db.query(HarnessEvent).filter_by(session_id=session_id).all()
    if not rows:
        raise HTTPException(status_code=404, detail="harness session not found")
    rows_sorted = sorted(rows, key=lambda r: r.ts)
    summary = _summarize_session(session_id, rows_sorted)
    events = [
        schemas.HarnessEventOut(
            session_id=r.session_id,
            event=r.event,
            ts=r.ts,
            target=r.target,
            model=r.model,
            data=_mask_event_data(json.loads(r.data_json), public),
        )
        for r in rows_sorted
    ]
    return schemas.HarnessSessionDetailOut(**summary, events=events)


@router.get("/harness/analytics", response_model=schemas.HarnessAnalyticsOut)
def harness_analytics(db: Session = Depends(get_db)):
    rows = db.query(HarnessEvent).all()

    by_session: dict[str, list[HarnessEvent]] = {}
    for r in rows:
        by_session.setdefault(r.session_id, []).append(r)
    sessions_with_end = sum(
        1 for rs in by_session.values() if any(r.event == "session_end" for r in rs)
    )

    event_counts: dict[str, int] = {}
    for r in rows:
        event_counts[r.event] = event_counts.get(r.event, 0) + 1

    tool_calls = [r for r in rows if r.event == "tool_call"]
    tool_stats: dict[str, dict[str, int]] = {}
    tokens_present = 0
    cost_present = 0
    for r in tool_calls:
        data = json.loads(r.data_json)
        tool = data.get("tool", "unknown")
        outcome = data.get("outcome", "unknown")
        stats = tool_stats.setdefault(tool, {"success": 0, "failure": 0, "blocked": 0})
        if outcome in stats:
            stats[outcome] += 1
        if data.get("tokens_in") is not None or data.get("tokens_out") is not None:
            tokens_present += 1
        if data.get("cost_usd") is not None:
            cost_present += 1

    return schemas.HarnessAnalyticsOut(
        sessions_total=len(by_session),
        sessions_with_session_end=sessions_with_end,
        sessions_without_session_end=len(by_session) - sessions_with_end,
        event_counts=[schemas.StatusCount(status=k, count=v) for k, v in event_counts.items()],
        tool_breakdown=[
            schemas.HarnessToolBreakdown(tool=tool, **stats) for tool, stats in tool_stats.items()
        ],
        token_cost_coverage={
            "tool_call_events": len(tool_calls),
            "with_tokens": tokens_present,
            "with_cost": cost_present,
        },
    )
