from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from sqlalchemy.orm import relationship

from .db import Base


class Target(Base):
    __tablename__ = "targets"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    kind = Column(String, default="machine")  # machine | multi-stage | lab
    status = Column(String, default="미착수")  # 완료 | 완료(경고) | 진행중 | 미착수 | 차단
    folder_path = Column(String, nullable=False)
    writeup_path = Column(String, nullable=True)
    evidence_count = Column(Integer, default=0)
    script_count = Column(Integer, default=0)
    last_synced_at = Column(DateTime, nullable=True)

    evidence = relationship("Evidence", back_populates="target", cascade="all, delete-orphan")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    evidence_id = Column(String, nullable=False)  # E01, E02, ...
    timestamp = Column(String, nullable=True)
    stage = Column(String, nullable=True)
    command = Column(Text, nullable=True)
    file_path = Column(Text, nullable=True)
    summary = Column(Text, nullable=True)
    sensitivity = Column(String, nullable=True)
    status = Column(String, nullable=True)

    target = relationship("Target", back_populates="evidence")


class TimelineEvent(Base):
    __tablename__ = "timeline_events"

    id = Column(Integer, primary_key=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    source = Column(String, nullable=False)  # action_log | evidence
    turn = Column(Integer, nullable=True)
    ts_raw = Column(String, nullable=True)
    tz_label = Column(String, nullable=True)  # UTC | KST | None
    stage = Column(String, nullable=True)
    action = Column(Text, nullable=True)
    actor_target = Column(Text, nullable=True)
    result = Column(String, nullable=True)
    evidence_id = Column(String, nullable=True)
    note = Column(Text, nullable=True)


class OperationNode(Base):
    __tablename__ = "operation_nodes"

    id = Column(Integer, primary_key=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    stage_key = Column(String, nullable=False)  # unique within target, e.g. ip or "self"
    label = Column(String, nullable=False)
    kind = Column(String, default="target")  # target | stage
    status = Column(String, nullable=True)
    order_index = Column(Integer, nullable=True)  # None = unordered/extra
    folder_path = Column(String, nullable=True)


class OperationEdge(Base):
    __tablename__ = "operation_edges"

    id = Column(Integer, primary_key=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    from_node_id = Column(Integer, ForeignKey("operation_nodes.id"), nullable=False)
    to_node_id = Column(Integer, ForeignKey("operation_nodes.id"), nullable=False)
    label = Column(String, nullable=True)


class HarnessEvent(Base):
    """One line of harness-logs/*.jsonl — see dashboard/harness-log/SPEC.md."""

    __tablename__ = "harness_events"

    id = Column(Integer, primary_key=True)
    session_id = Column(String, nullable=False)
    event = Column(String, nullable=False)
    ts = Column(String, nullable=False)  # ISO 8601 UTC, kept as-is from the log line
    target = Column(String, nullable=True)
    model = Column(String, nullable=True)
    data_json = Column(Text, nullable=False)  # json.dumps of the line's "data" object
    source_file = Column(String, nullable=False)
