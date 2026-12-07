import { useEffect, useState } from "react"
import ReactECharts from "echarts-for-react"
import { api, type Analytics as AnalyticsData } from "../api"

const PALETTE = ["#9fef00", "#00d9a6", "#eab54c", "#e45d65", "#6c8577", "#4ea8ff"]

const baseOption = {
  backgroundColor: "transparent",
  textStyle: { color: "#cfe8d8", fontFamily: "JetBrains Mono, monospace" },
  tooltip: { trigger: "item" as const },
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

export default function Analytics() {
  const [data, setData] = useState<AnalyticsData | null>(null)

  useEffect(() => {
    api.analytics().then(setData)
  }, [])

  if (!data) return <div className="mono text-[var(--text-dim)]">LOADING...</div>

  const statusOption = {
    ...baseOption,
    color: PALETTE,
    series: [
      {
        type: "pie",
        radius: ["45%", "70%"],
        label: { color: "#cfe8d8" },
        data: data.status_breakdown.map((s) => ({ name: s.status, value: s.count })),
      },
    ],
  }

  const evidenceByTargetOption = {
    ...baseOption,
    grid: { left: 60, right: 20, top: 20, bottom: 30 },
    xAxis: {
      type: "category" as const,
      data: data.evidence_by_target.map((d) => d.target),
      axisLabel: { color: "#6c8577" },
    },
    yAxis: { type: "value" as const, axisLabel: { color: "#6c8577" } },
    series: [
      {
        type: "bar",
        data: data.evidence_by_target.map((d) => d.count),
        itemStyle: { color: "#9fef00" },
      },
    ],
  }

  const sensitivityOption = {
    ...baseOption,
    color: PALETTE,
    series: [
      {
        type: "pie",
        radius: "65%",
        label: { color: "#cfe8d8", fontSize: 10 },
        data: data.evidence_by_sensitivity.map((s) => ({ name: s.status, value: s.count })),
      },
    ],
  }

  const stageStatusOption = {
    ...baseOption,
    grid: { left: 140, right: 20, top: 10, bottom: 10 },
    xAxis: { type: "value" as const, axisLabel: { color: "#6c8577" } },
    yAxis: {
      type: "category" as const,
      data: data.evidence_by_stage_status.map((d) => d.status),
      axisLabel: { color: "#6c8577", fontSize: 10 },
    },
    series: [
      {
        type: "bar",
        data: data.evidence_by_stage_status.map((d) => d.count),
        itemStyle: { color: "#00d9a6" },
      },
    ],
  }

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">ANALYTICS</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        저장소 현재 상태 기준 집계 — 가상 데이터 아님
      </p>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Panel title="대상 상태 분포">
          <ReactECharts option={statusOption} style={{ height: 260 }} />
        </Panel>
        <Panel title="대상별 증적 건수">
          <ReactECharts option={evidenceByTargetOption} style={{ height: 260 }} />
        </Panel>
        <Panel title="증적 민감도 분포">
          <ReactECharts option={sensitivityOption} style={{ height: 280 }} />
        </Panel>
        <Panel title="증적 확인 상태 분포">
          <ReactECharts option={stageStatusOption} style={{ height: 280 }} />
        </Panel>
      </div>
    </div>
  )
}
