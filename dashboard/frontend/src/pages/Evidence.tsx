import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { api, type Evidence as EvidenceRow, type Target } from "../api"

export default function EvidencePage() {
  const [rows, setRows] = useState<EvidenceRow[]>([])
  const [targets, setTargets] = useState<Record<number, Target>>({})
  const [filter, setFilter] = useState("")

  useEffect(() => {
    Promise.all([api.allEvidence(), api.targets()]).then(([ev, ts]) => {
      setRows(ev)
      setTargets(Object.fromEntries(ts.map((t) => [t.id, t])))
    })
  }, [])

  const filtered = rows.filter((r) =>
    `${r.evidence_id} ${r.summary} ${r.command} ${r.stage}`
      .toLowerCase()
      .includes(filter.toLowerCase())
  )

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">EVIDENCE</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        전체 저장소 증적 인덱스 ({rows.length})
      </p>

      <input
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
        placeholder="검색: ID / 단계 / 명령 / 핵심 내용"
        className="mono mb-4 w-full rounded border border-[var(--panel-border)] bg-[var(--panel)] px-3 py-2 text-sm text-[var(--text)] outline-none focus:border-[var(--primary)]"
      />

      <div className="overflow-x-auto rounded-lg border border-[var(--panel-border)]">
        <table className="w-full text-left text-xs">
          <thead className="bg-[var(--panel)] text-[var(--text-dim)]">
            <tr>
              <th className="mono px-3 py-2">TARGET</th>
              <th className="mono px-3 py-2">ID</th>
              <th className="mono px-3 py-2">단계</th>
              <th className="mono px-3 py-2">핵심 확인 내용</th>
              <th className="mono px-3 py-2">민감도</th>
              <th className="mono px-3 py-2">상태</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r, i) => (
              <tr key={i} className="border-t border-[var(--panel-border)]">
                <td className="mono px-3 py-2">
                  {r.target_id && targets[r.target_id] ? (
                    <Link
                      to={`/targets/${r.target_id}`}
                      className="text-[var(--text)] hover:text-[var(--primary)]"
                    >
                      {targets[r.target_id].name}
                    </Link>
                  ) : (
                    "-"
                  )}
                </td>
                <td className="mono px-3 py-2 text-[var(--primary)]">{r.evidence_id}</td>
                <td className="px-3 py-2 text-[var(--text-dim)]">{r.stage}</td>
                <td className="px-3 py-2">{r.summary}</td>
                <td className="px-3 py-2 text-[var(--text-dim)]">{r.sensitivity}</td>
                <td className="px-3 py-2">{r.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
