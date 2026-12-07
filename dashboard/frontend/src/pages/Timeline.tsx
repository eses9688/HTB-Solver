import { useEffect, useState } from "react"
import { api, type Target, type TimelineEvent } from "../api"

const RESULT_COLOR: Record<string, string> = {
  성공: "var(--verified)",
  확인됨: "var(--verified)",
  실패: "var(--failed)",
  차단: "var(--failed)",
  부분성공: "var(--warning)",
  반증됨: "var(--warning)",
  가용성이슈: "var(--warning)",
}

export default function Timeline() {
  const [targets, setTargets] = useState<Target[]>([])
  const [targetId, setTargetId] = useState<number | null>(null)
  const [events, setEvents] = useState<TimelineEvent[]>([])

  useEffect(() => {
    api.targets().then((ts) => {
      setTargets(ts)
      const withData = ts.find((t) => t.evidence_count > 0)
      setTargetId(withData?.id ?? ts[0]?.id ?? null)
    })
  }, [])

  useEffect(() => {
    if (targetId == null) return
    api.timeline(targetId).then(setEvents)
  }, [targetId])

  const source = events[0]?.source

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">OPERATION TIMELINE</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        logs/action-log.md가 있으면 행동 단위, 없으면 evidence-index.md 시각 기준 대체 표시
      </p>

      <div className="mb-4 flex flex-wrap gap-2">
        {targets.map((t) => (
          <button
            key={t.id}
            onClick={() => setTargetId(t.id)}
            className={`mono rounded border px-3 py-1 text-xs ${
              targetId === t.id
                ? "border-[var(--primary)] text-[var(--primary)]"
                : "border-[var(--panel-border)] text-[var(--text-dim)]"
            }`}
          >
            {t.name}
          </button>
        ))}
      </div>

      {source && (
        <p className="mono mb-4 text-xs text-[var(--text-dim)]">
          출처: {source === "action_log" ? "logs/action-log.md (행동 타임라인)" : "notes/evidence-index.md (증적 시각 기반 대체)"}
          {events[0]?.tz_label ? ` · 시각 기준: ${events[0].tz_label}` : ""}
        </p>
      )}

      <div className="relative border-l border-[var(--panel-border)] pl-6">
        {events.map((e, i) => (
          <div key={i} className="mb-6 relative">
            <div
              className="absolute -left-[29px] top-1 h-2.5 w-2.5 rounded-full"
              style={{ background: RESULT_COLOR[e.result ?? ""] ?? "var(--text-dim)" }}
            />
            <div className="mono text-xs text-[var(--text-dim)]">
              {e.turn != null ? `#${e.turn} · ` : ""}
              {e.ts_raw}
              {e.actor_target ? ` · ${e.actor_target}` : ""}
            </div>
            <div className="mt-1 flex items-center gap-2">
              <span className="mono text-sm text-[var(--primary)]">{e.stage}</span>
              {e.result && (
                <span
                  className="mono rounded border px-2 py-0.5 text-xs"
                  style={{
                    color: RESULT_COLOR[e.result] ?? "var(--text-dim)",
                    borderColor: RESULT_COLOR[e.result] ?? "var(--text-dim)",
                  }}
                >
                  {e.result}
                </span>
              )}
            </div>
            <div className="mono mt-1 text-sm text-[var(--text)]">{e.action}</div>
            {e.note && <div className="mt-1 text-xs text-[var(--text-dim)]">{e.note}</div>}
            {e.evidence_id && (
              <div className="mono mt-1 text-xs text-[var(--verified)]">증적: {e.evidence_id}</div>
            )}
          </div>
        ))}
        {events.length === 0 && (
          <div className="mono text-sm text-[var(--text-dim)]">타임라인 데이터 없음</div>
        )}
      </div>
    </div>
  )
}
