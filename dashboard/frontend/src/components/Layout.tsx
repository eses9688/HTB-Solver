import { NavLink, Outlet } from "react-router-dom"
import { useState } from "react"
import { api, getPublicMode, setPublicMode } from "../api"

const NAV = [
  { to: "/", label: "Overview" },
  { to: "/targets", label: "Targets" },
  { to: "/operation-map", label: "Operation Map" },
  { to: "/timeline", label: "Timeline" },
  { to: "/analytics", label: "Analytics" },
  { to: "/evidence", label: "Evidence" },
  { to: "/harness", label: "AI Harness" },
]

export default function Layout() {
  const [syncing, setSyncing] = useState(false)
  const [publicMode, setPublicModeState] = useState(getPublicMode())

  async function handleSync() {
    setSyncing(true)
    try {
      await api.sync()
      window.location.reload()
    } finally {
      setSyncing(false)
    }
  }

  function handleTogglePublic() {
    const next = !publicMode
    setPublicMode(next)
    setPublicModeState(next)
    window.location.reload()
  }

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-56 flex-col border-r border-[var(--panel-border)] bg-[var(--panel)] px-4 py-6">
        <div className="mono mb-8 text-sm tracking-widest text-[var(--primary)]">
          HTB // SOLVER
          <div className="text-[10px] text-[var(--text-dim)]">
            RED TEAM OPERATIONS CENTER
          </div>
        </div>
        {publicMode && (
          <div className="mono mb-4 rounded border border-[var(--warning)] px-2 py-1 text-[10px] text-[var(--warning)]">
            ⚠ 포트폴리오 공개 모드 — IP/플래그/자격증명 자동 마스킹 중 (정규식 기반, 완벽 보장 아님 — 공개 전 직접 검수 필요)
          </div>
        )}
        <nav className="flex flex-col gap-1">
          {NAV.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              className={({ isActive }) =>
                `mono rounded px-3 py-2 text-sm transition ${
                  isActive
                    ? "bg-[var(--primary)]/10 text-[var(--primary)]"
                    : "text-[var(--text-dim)] hover:text-[var(--text)]"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <button
          onClick={handleTogglePublic}
          className={`mono mt-auto rounded border px-3 py-2 text-xs ${
            publicMode
              ? "border-[var(--warning)] text-[var(--warning)]"
              : "border-[var(--panel-border)] text-[var(--text-dim)] hover:border-[var(--warning)] hover:text-[var(--warning)]"
          }`}
        >
          {publicMode ? "🔒 PUBLIC MODE ON" : "👁 공개 모드 OFF"}
        </button>
        <button
          onClick={handleSync}
          disabled={syncing}
          className="mono mt-2 rounded border border-[var(--panel-border)] px-3 py-2 text-xs text-[var(--text-dim)] hover:border-[var(--primary)] hover:text-[var(--primary)] disabled:opacity-50"
        >
          {syncing ? "SYNCING..." : "↻ SYNC REPO"}
        </button>
      </aside>
      <main className="flex-1 overflow-y-auto p-8">
        <Outlet />
      </main>
    </div>
  )
}
