import { useEffect, useState } from "react"
import { Link } from "react-router-dom"
import { api, type Target } from "../api"
import StatusBadge from "../components/StatusBadge"

export default function Targets() {
  const [targets, setTargets] = useState<Target[]>([])
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.targets().then(setTargets).catch((e) => setError(String(e)))
  }, [])

  if (error) return <div className="mono text-[var(--failed)]">ERROR: {error}</div>

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">TARGET DATABASE</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        {targets.length} RECORDS
      </p>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {targets.map((t) => (
          <Link
            key={t.id}
            to={`/targets/${t.id}`}
            className="rounded-lg border border-[var(--panel-border)] bg-[var(--panel)] p-4 transition hover:border-[var(--primary)]/50"
          >
            <div className="mono mb-2 flex items-start justify-between gap-2">
              <span className="truncate text-lg text-[var(--text)]">{t.name}</span>
              <span className="shrink-0">
                <StatusBadge status={t.status} />
              </span>
            </div>
            <div className="mono text-xs text-[var(--text-dim)]">{t.kind}</div>
            <div className="mono mt-3 flex gap-4 text-xs text-[var(--text-dim)]">
              <span>EVIDENCE {t.evidence_count}</span>
              <span>SCRIPTS {t.script_count}</span>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
