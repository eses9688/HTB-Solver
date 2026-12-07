from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    target_id: int | None = None
    evidence_id: str
    timestamp: str | None = None
    stage: str | None = None
    command: str | None = None
    file_path: str | None = None
    summary: str | None = None
    sensitivity: str | None = None
    status: str | None = None


class TargetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    kind: str
    status: str
    folder_path: str
    writeup_path: str | None = None
    evidence_count: int
    script_count: int
    last_synced_at: datetime | None = None


class TargetDetailOut(TargetOut):
    evidence: list[EvidenceOut] = []


class OverviewOut(BaseModel):
    total: int
    completed: int
    in_progress: int
    not_started: int
    blocked: int
    total_evidence: int


class WriteupOut(BaseModel):
    name: str
    path: str
    content: str


class SyncOut(BaseModel):
    targets_synced: int
    harness_events_synced: int = 0


class TimelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    target_id: int
    source: str
    turn: int | None = None
    ts_raw: str | None = None
    tz_label: str | None = None
    stage: str | None = None
    action: str | None = None
    actor_target: str | None = None
    result: str | None = None
    evidence_id: str | None = None
    note: str | None = None


class OperationNodeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_id: int
    stage_key: str
    label: str
    kind: str
    status: str | None = None
    order_index: int | None = None
    folder_path: str | None = None


class OperationEdgeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    from_node_id: int
    to_node_id: int
    label: str | None = None


class OperationMapOut(BaseModel):
    nodes: list[OperationNodeOut]
    edges: list[OperationEdgeOut]


class StatusCount(BaseModel):
    status: str
    count: int


class AnalyticsOut(BaseModel):
    status_breakdown: list[StatusCount]
    evidence_by_target: list[dict]
    evidence_by_sensitivity: list[StatusCount]
    evidence_by_stage_status: list[StatusCount]


class HarnessEventOut(BaseModel):
    session_id: str
    event: str
    ts: str
    target: str | None = None
    model: str | None = None
    data: dict


class HarnessSessionOut(BaseModel):
    session_id: str
    started_at: str | None = None
    last_event_at: str | None = None
    outcome: str  # completed | paused | blocked | handoff | in_progress(추론 — session_end 없음)
    duration_sec: float | None = None  # session_end가 보고한 실측값만, 없으면 null(추정 금지)
    targets: list[str] = []
    model: str | None = None
    event_count: int
    tool_calls: int
    tool_success: int
    tool_failure: int
    tool_blocked: int
    retries: int
    policy_blocks: int
    approval_requests: int
    approval_denied: int
    user_interventions: int
    has_session_end: bool


class HarnessSessionDetailOut(HarnessSessionOut):
    events: list[HarnessEventOut] = []


class HarnessToolBreakdown(BaseModel):
    tool: str
    success: int
    failure: int
    blocked: int


class HarnessAnalyticsOut(BaseModel):
    sessions_total: int
    sessions_with_session_end: int
    sessions_without_session_end: int
    event_counts: list[StatusCount]
    tool_breakdown: list[HarnessToolBreakdown]
    token_cost_coverage: dict  # {"tool_call_events": n, "with_tokens": n, "with_cost": n} — 항상 실측 여부 표시, 추정 안 함
