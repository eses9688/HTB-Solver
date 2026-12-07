import { useEffect, useState } from "react"
import ReactECharts from "echarts-for-react"
import {
  api,
  type HarnessAnalytics,
  type HarnessSession,
  type HarnessSessionDetail,
} from "../api"
import StatCard from "../components/StatCard"

const PALETTE = ["#9fef00", "#00d9a6", "#eab54c", "#e45d65", "#6c8577", "#4ea8ff"]

const baseOption = {
  backgroundColor: "transparent",
  textStyle: { color: "#cfe8d8", fontFamily: "JetBrains Mono, monospace" },
  tooltip: { trigger: "item" as const },
}

const OUTCOME_COLOR: Record<string, string> = {
  completed: "var(--verified)",
  in_progress: "var(--warning)",
  paused: "var(--warning)",
  blocked: "var(--failed)",
  handoff: "var(--text-dim)",
}

const EVENT_COLOR: Record<string, string> = {
  tool_call: "var(--text-dim)",
  session_start: "var(--verified)",
  session_end: "var(--verified)",
  retry: "var(--warning)",
  policy_block: "var(--failed)",
  approval_request: "var(--warning)",
  user_intervention: "var(--warning)",
  verification: "var(--primary)",
  error: "var(--failed)",
}

function fmtDuration(sec: number | null): string {
  if (sec == null) return "미확인"
  const m = Math.floor(sec / 60)
  const s = Math.round(sec % 60)
  return m > 0 ? `${m}분 ${s}초` : `${s}초`
}

function Panel({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-[var(--panel-border)] bg-[var(--panel)] p-4">
      <h2 className="mono mb-2 text-xs uppercase tracking-widest text-[var(--text-dim)]">
        {title}
      </h2>
      {children}
    </div>
  )
}

export default function Harness() {
  const [sessions, setSessions] = useState<HarnessSession[]>([])
  const [analytics, setAnalytics] = useState<HarnessAnalytics | null>(null)
  const [selected, setSelected] = useState<HarnessSessionDetail | null>(null)
  const [loadingDetail, setLoadingDetail] = useState(false)

  useEffect(() => {
    api.harnessSessions().then(setSessions)
    api.harnessAnalytics().then(setAnalytics)
  }, [])

  function openSession(sessionId: string) {
    setLoadingDetail(true)
    api
      .harnessSession(sessionId)
      .then(setSelected)
      .finally(() => setLoadingDetail(false))
  }

  const totalToolCalls = sessions.reduce((n, s) => n + s.tool_calls, 0)
  const totalFailures = sessions.reduce((n, s) => n + s.tool_failure, 0)

  const toolOption = analytics && {
    ...baseOption,
    grid: { left: 90, right: 20, top: 10, bottom: 10 },
    legend: { textStyle: { color: "#6c8577" }, top: 0 },
    xAxis: { type: "value" as const, axisLabel: { color: "#6c8577" } },
    yAxis: {
      type: "category" as const,
      data: analytics.tool_breakdown.map((t) => t.tool),
      axisLabel: { color: "#6c8577", fontSize: 10 },
    },
    series: [
      {
        name: "성공",
        type: "bar",
        stack: "total",
        itemStyle: { color: "#9fef00" },
        data: analytics.tool_breakdown.map((t) => t.success),
      },
      {
        name: "실패",
        type: "bar",
        stack: "total",
        itemStyle: { color: "#e45d65" },
        data: analytics.tool_breakdown.map((t) => t.failure),
      },
      {
        name: "차단",
        type: "bar",
        stack: "total",
        itemStyle: { color: "#eab54c" },
        data: analytics.tool_breakdown.map((t) => t.blocked),
      },
    ],
  }

  const eventOption = analytics && {
    ...baseOption,
    color: PALETTE,
    series: [
      {
        type: "pie",
        radius: ["45%", "70%"],
        label: { color: "#cfe8d8", fontSize: 10 },
        data: analytics.event_counts.map((e) => ({ name: e.status, value: e.count })),
      },
    ],
  }

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">AI HARNESS</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        Claude Code 훅(.claude/settings.json)이 harness-logs/*.jsonl에 자동 기록한 에이전트 실행
        로그 — 대상에 보낸 네트워크 행동(action-log.md)과는 별개
      </p>

      <div className="mb-4 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="세션 수" value={sessions.length} />
        <StatCard label="총 툴 호출" value={totalToolCalls} accent="var(--verified)" />
        <StatCard
          label="실패한 호출"
          value={totalFailures}
          accent={totalFailures > 0 ? "var(--failed)" : undefined}
        />
        <StatCard
          label="토큰/비용 실측 비율"
          value={
            analytics
              ? `${analytics.token_cost_coverage.with_tokens}/${analytics.token_cost_coverage.tool_call_events}`
              : "…"
          }
          accent="var(--warning)"
        />
      </div>

      {analytics && analytics.token_cost_coverage.tool_call_events > 0 &&
        analytics.token_cost_coverage.with_tokens === 0 && (
          <p className="mono mb-6 text-xs text-[var(--warning)]">
            [확인됨] 현재 Claude Code 훅 payload는 토큰/비용 필드를 제공하지 않음 — 추정값을
            채우지 않고 전부 미확인(null)으로 남겨둠 (AGENTS.md 결정적 값 보고 게이트).
          </p>
        )}

      {analytics && (
        <div className="mb-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Panel title="툴별 성공/실패/차단">
            {toolOption && <ReactECharts option={toolOption} style={{ height: 240 }} />}
          </Panel>
          <Panel title="이벤트 타입 분포">
            {eventOption && <ReactECharts option={eventOption} style={{ height: 240 }} />}
          </Panel>
        </div>
      )}

      <Panel title="세션 목록">
        <div className="overflow-x-auto">
          <table className="mono w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[var(--panel-border)] text-[var(--text-dim)]">
                <th className="py-2 pr-4">세션 ID</th>
                <th className="py-2 pr-4">시작</th>
                <th className="py-2 pr-4">상태</th>
                <th className="py-2 pr-4">소요</th>
                <th className="py-2 pr-4">모델</th>
                <th className="py-2 pr-4">툴 호출(성공/실패/차단)</th>
                <th className="py-2 pr-4">사용자 개입</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr
                  key={s.session_id}
                  onClick={() => openSession(s.session_id)}
                  className="cursor-pointer border-b border-[var(--panel-border)]/50 hover:bg-[var(--primary)]/5"
                >
                  <td className="py-2 pr-4 text-[var(--text)]">{s.session_id.slice(0, 8)}</td>
                  <td className="py-2 pr-4 text-[var(--text-dim)]">{s.started_at ?? "미확인"}</td>
                  <td className="py-2 pr-4">
                    <span style={{ color: OUTCOME_COLOR[s.outcome] ?? "var(--text-dim)" }}>
                      {s.outcome}
                      {!s.has_session_end && " (추론 — session_end 없음)"}
                    </span>
                  </td>
                  <td className="py-2 pr-4 text-[var(--text-dim)]">{fmtDuration(s.duration_sec)}</td>
                  <td className="py-2 pr-4 text-[var(--text-dim)]">{s.model ?? "미확인"}</td>
                  <td className="py-2 pr-4 text-[var(--text-dim)]">
                    {s.tool_calls} ({s.tool_success}/{s.tool_failure}/{s.tool_blocked})
                  </td>
                  <td className="py-2 pr-4 text-[var(--text-dim)]">{s.user_interventions}</td>
                </tr>
              ))}
              {sessions.length === 0 && (
                <tr>
                  <td colSpan={7} className="py-4 text-[var(--text-dim)]">
                    세션 로그 없음
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Panel>

      {(selected || loadingDetail) && (
        <div
          className="fixed inset-0 z-10 flex justify-end bg-black/50"
          onClick={() => setSelected(null)}
        >
          <div
            className="h-full w-full max-w-2xl overflow-y-auto border-l border-[var(--panel-border)] bg-[var(--bg)] p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              onClick={() => setSelected(null)}
              className="mono mb-4 text-xs text-[var(--text-dim)] hover:text-[var(--primary)]"
            >
              ✕ 닫기
            </button>
            {loadingDetail && !selected && (
              <div className="mono text-[var(--text-dim)]">LOADING...</div>
            )}
            {selected && (
              <>
                <h2 className="mono mb-1 text-lg text-[var(--primary)]">
                  {selected.session_id.slice(0, 8)}
                </h2>
                <p className="mono mb-4 text-xs text-[var(--text-dim)]">
                  {selected.started_at} → {selected.last_event_at} ·{" "}
                  {fmtDuration(selected.duration_sec)}
                </p>
                <div className="relative border-l border-[var(--panel-border)] pl-6">
                  {selected.events.map((e, i) => (
                    <div key={i} className="mb-5 relative">
                      <div
                        className="absolute -left-[29px] top-1 h-2.5 w-2.5 rounded-full"
                        style={{ background: EVENT_COLOR[e.event] ?? "var(--text-dim)" }}
                      />
                      <div className="mono text-xs text-[var(--text-dim)]">{e.ts}</div>
                      <div className="mt-1 flex items-center gap-2">
                        <span
                          className="mono rounded border px-2 py-0.5 text-xs"
                          style={{
                            color: EVENT_COLOR[e.event] ?? "var(--text-dim)",
                            borderColor: EVENT_COLOR[e.event] ?? "var(--text-dim)",
                          }}
                        >
                          {e.event}
                        </span>
                        {typeof e.data.tool === "string" && (
                          <span className="mono text-xs text-[var(--text)]">{e.data.tool}</span>
                        )}
                        {typeof e.data.outcome === "string" && (
                          <span className="mono text-xs text-[var(--text-dim)]">
                            {e.data.outcome}
                          </span>
                        )}
                      </div>
                      {typeof e.data.summary === "string" && e.data.summary && (
                        <div className="mono mt-1 break-all text-xs text-[var(--text)]">
                          {e.data.summary}
                        </div>
                      )}
                      {typeof e.data.reason === "string" && e.data.reason && (
                        <div className="mono mt-1 text-xs text-[var(--warning)]">
                          {e.data.reason}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
