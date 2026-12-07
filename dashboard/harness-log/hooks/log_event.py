#!/usr/bin/env python3
"""Claude Code hook -> harness-log JSONL writer.

Registered in .claude/settings.json for SessionStart, Stop, PostToolUse,
PostToolUseFailure and PermissionDenied. Reads the hook's stdin JSON, maps it
to one event line of dashboard/harness-log/SPEC.md's schema, and appends it
to harness-logs/<date>_<session>.jsonl at the repo root.

Must never block or fail the hosting tool call: every error path exits 0
silently. Never fabricates tokens/cost — those fields stay null unless a
future version sources them from a real usage query (see SPEC.md §5).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "1.0"
REPO_ROOT = Path(__file__).resolve().parents[3]
LOG_DIR = REPO_ROOT / "harness-logs"
NON_TARGET_DIRS = {"dashboard", ".git", ".claude", "harness-logs", "attachments"}


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def known_target_names() -> set[str]:
    try:
        return {
            p.name
            for p in REPO_ROOT.iterdir()
            if p.is_dir() and p.name not in NON_TARGET_DIRS and not p.name.startswith(".")
        }
    except OSError:
        return set()


def guess_target(payload: dict) -> str | None:
    names = known_target_names()
    if not names:
        return None
    haystacks = []
    cwd = payload.get("cwd")
    if cwd:
        haystacks.append(str(cwd))
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        haystacks.extend(str(v) for v in tool_input.values())
    for text in haystacks:
        for name in names:
            if name in text:
                return name
    return None


def summarize_tool_input(tool_input) -> str:
    if not isinstance(tool_input, dict):
        return ""
    for key in ("command", "file_path", "pattern", "url", "prompt"):
        if key in tool_input and tool_input[key]:
            val = str(tool_input[key])
            return val if len(val) <= 200 else val[:197] + "..."
    for v in tool_input.values():
        if v:
            val = str(v)
            return val if len(val) <= 200 else val[:197] + "..."
    return ""


def log_path(session_id: str) -> Path:
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    slug = (session_id or "unknown-session")[:8]
    return LOG_DIR / f"{date}_{slug}.jsonl"


def append_event(session_id: str, target: str | None, model, event: str, data: dict) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    line = {
        "schema_version": SCHEMA_VERSION,
        "event": event,
        "ts": now_iso(),
        "session_id": session_id or "unknown-session",
        "target": target,
        "model": model,
        "actor": "agent",
        "data": data,
    }
    with open(log_path(session_id), "a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")


def read_session_lines(session_id: str) -> list[dict]:
    path = log_path(session_id)
    if not path.exists():
        return []
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def handle_session_start(payload: dict) -> None:
    session_id = payload.get("session_id", "")
    append_event(
        session_id,
        guess_target(payload),
        payload.get("model"),
        "session_start",
        {"harness": "claude-code-cli", "goal": "", "target_scope": []},
    )


def handle_stop(payload: dict) -> None:
    session_id = payload.get("session_id", "")
    lines = read_session_lines(session_id)

    start_ts = None
    for row in lines:
        if row.get("event") == "session_start":
            start_ts = row.get("ts")
            break

    duration_sec = 0
    if start_ts:
        try:
            start_dt = datetime.strptime(start_ts, "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=timezone.utc
            )
            duration_sec = int((datetime.now(timezone.utc) - start_dt).total_seconds())
        except ValueError:
            duration_sec = 0

    def count(pred):
        return sum(1 for r in lines if pred(r))

    totals = {
        "actions": count(lambda r: r.get("event") == "tool_call"),
        "tokens_in": None,
        "tokens_out": None,
        "cost_usd": None,
        "retries": count(lambda r: r.get("event") == "retry"),
        "policy_blocks": count(lambda r: r.get("event") == "policy_block"),
        "approval_requests": count(lambda r: r.get("event") == "approval_request"),
        "user_interventions": count(lambda r: r.get("event") == "user_intervention"),
    }

    append_event(
        session_id,
        guess_target(payload),
        payload.get("model"),
        "session_end",
        {"outcome": "completed", "duration_sec": duration_sec, "totals": totals},
    )


def handle_tool_use(payload: dict, outcome: str) -> None:
    session_id = payload.get("session_id", "")
    tool_name = payload.get("tool_name", "unknown")
    tool_input = payload.get("tool_input")
    append_event(
        session_id,
        guess_target(payload),
        payload.get("model"),
        "tool_call",
        {
            "tool": tool_name,
            "outcome": outcome,
            "duration_ms": payload.get("duration_ms"),  # real value Claude Code measures
            "tokens_in": None,
            "tokens_out": None,
            "cost_usd": None,
            "summary": summarize_tool_input(tool_input),
        },
    )


def handle_permission_denied(payload: dict) -> None:
    session_id = payload.get("session_id", "")
    tool_input = payload.get("tool_input")
    action = summarize_tool_input(tool_input) or payload.get("tool_name", "")
    append_event(
        session_id,
        guess_target(payload),
        payload.get("model"),
        "approval_request",
        {
            "action": action,
            "decision": "denied",
            "reason": str(payload.get("reason", ""))[:300],
        },
    )


HANDLERS = {
    "SessionStart": handle_session_start,
    "Stop": handle_stop,
    "PostToolUse": lambda p: handle_tool_use(p, "success"),
    "PostToolUseFailure": lambda p: handle_tool_use(p, "failure"),
    "PermissionDenied": handle_permission_denied,
}


def main() -> int:
    hook_event = sys.argv[1] if len(sys.argv) > 1 else ""
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        return 0

    handler = HANDLERS.get(hook_event)
    if handler is None:
        return 0

    try:
        handler(payload)
    except Exception:
        # Logging must never break the tool call it rides on.
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
