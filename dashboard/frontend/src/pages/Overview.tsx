import { useEffect, useState } from "react"
import { api, type Overview as OverviewData, type Target } from "../api"
import StatCard from "../components/StatCard"
import StatusBadge from "../components/StatusBadge"
import { Link } from "react-router-dom"

export default function Overview() {
  const [overview, setOverview] = useState<OverviewData | null>(null)
  const [targets, setTargets] = useState<Target[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    Promise.all([api.overview(), api.targets()])
      .then(([o, t]) => {
        setOverview(o)
        setTargets(t)
      })
      .catch((e) => setError(String(e)))
  }, [])

  if (error) return <div className="mono text-[var(--failed)]">ERROR: {error}</div>
  if (!overview) return <div className="mono text-[var(--text-dim)]">LOADING...</div>

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">OVERVIEW</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        저장소 기준 실습 현황 — 마크다운/증적 파일에서 자동 집계
      </p>

      <div className="mb-8 grid grid-cols-2 gap-4 md:grid-cols-5">
        <StatCard label="TARGETS" value={overview.total} />
        <StatCard label="COMPLETED" value={overview.completed} accent="var(--verified)" />
        <StatCard label="IN PROGRESS" value={overview.in_progress} accent="var(--primary)" />
        <StatCard label="NOT STARTED" value={overview.not_started} accent="var(--text-dim)" />
        <StatCard label="EVIDENCE" value={overview.total_evidence} accent="var(--primary)" />
      </div>

      <h2 className="mono mb-3 text-sm text-[var(--text-dim)]">TARGET STATUS</h2>
      <div className="overflow-hidden rounded-lg border border-[var(--panel-border)]">
        <table className="w-full text-left text-sm">
          <thead className="bg-[var(--panel)] text-[var(--text-dim)]">
            <tr>
              <th className="mono px-4 py-2">TARGET</th>
              <th className="mono px-4 py-2">KIND</th>
              <th className="mono px-4 py-2">STATUS</th>
              <th className="mono px-4 py-2 text-right">EVIDENCE</th>
            </tr>
          </thead>
          <tbody>
            {targets.map((t) => (
              <tr
                key={t.id}
                className="border-t border-[var(--panel-border)] hover:bg-[var(--panel)]/60"
              >
                <td className="px-4 py-2">
                  <Link
                    to={`/targets/${t.id}`}
                    className="mono text-[var(--text)] hover:text-[var(--primary)]"
                  >
                    {t.name}
                  </Link>
                </td>
                <td className="mono px-4 py-2 text-[var(--text-dim)]">{t.kind}</td>
                <td className="px-4 py-2">
                  <StatusBadge status={t.status} />
                </td>
                <td className="mono px-4 py-2 text-right text-[var(--text-dim)]">
                  {t.evidence_count}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
