import { useEffect, useState } from "react"
import { useParams } from "react-router-dom"
import ReactMarkdown from "react-markdown"
import { api, type TargetDetail as TargetDetailData, type Writeup } from "../api"
import StatusBadge from "../components/StatusBadge"

export default function TargetDetail() {
  const { id } = useParams()
  const [target, setTarget] = useState<TargetDetailData | null>(null)
  const [writeup, setWriteup] = useState<Writeup | null>(null)
  const [writeupError, setWriteupError] = useState<string | null>(null)
  const [tab, setTab] = useState<"evidence" | "writeup">("evidence")

  useEffect(() => {
    if (!id) return
    api.target(Number(id)).then(setTarget)
    api
      .writeup(Number(id))
      .then((w) => setWriteup(w))
      .catch(() => setWriteupError("작성된 Write-up 없음"))
  }, [id])

  if (!target) return <div className="mono text-[var(--text-dim)]">LOADING...</div>

  return (
    <div>
      <div className="mono mb-1 flex items-center gap-3">
        <h1 className="text-2xl text-[var(--primary)]">{target.name}</h1>
        <StatusBadge status={target.status} />
      </div>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        {target.folder_path} · {target.kind}
      </p>

      <div className="mono mb-4 flex gap-4 text-sm">
        <button
          onClick={() => setTab("evidence")}
          className={tab === "evidence" ? "text-[var(--primary)]" : "text-[var(--text-dim)]"}
        >
          EVIDENCE ({target.evidence.length})
        </button>
        <button
          onClick={() => setTab("writeup")}
          className={tab === "writeup" ? "text-[var(--primary)]" : "text-[var(--text-dim)]"}
        >
          WRITE-UP
        </button>
      </div>

      {tab === "evidence" && (
        <div className="overflow-x-auto rounded-lg border border-[var(--panel-border)]">
          <table className="w-full text-left text-xs">
            <thead className="bg-[var(--panel)] text-[var(--text-dim)]">
              <tr>
                <th className="mono px-3 py-2">ID</th>
                <th className="mono px-3 py-2">단계</th>
                <th className="mono px-3 py-2">명령/요청</th>
                <th className="mono px-3 py-2">핵심 확인 내용</th>
                <th className="mono px-3 py-2">상태</th>
              </tr>
            </thead>
            <tbody>
              {target.evidence.map((e) => (
                <tr key={e.evidence_id} className="border-t border-[var(--panel-border)]">
                  <td className="mono px-3 py-2 text-[var(--primary)]">{e.evidence_id}</td>
                  <td className="px-3 py-2 text-[var(--text-dim)]">{e.stage}</td>
                  <td className="mono px-3 py-2 text-[var(--text-dim)]">{e.command}</td>
                  <td className="px-3 py-2">{e.summary}</td>
                  <td className="px-3 py-2">{e.status}</td>
                </tr>
              ))}
              {target.evidence.length === 0 && (
                <tr>
                  <td colSpan={5} className="mono px-3 py-6 text-center text-[var(--text-dim)]">
                    evidence-index.md 없음 또는 비어 있음
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {tab === "writeup" && (
        <div className="rounded-lg border border-[var(--panel-border)] bg-[var(--panel)] p-6 prose-invert">
          {writeupError && <p className="mono text-[var(--text-dim)]">{writeupError}</p>}
          {writeup && (
            <article className="markdown-body text-sm leading-relaxed text-[var(--text)]">
              <ReactMarkdown>{writeup.content}</ReactMarkdown>
            </article>
          )}
        </div>
      )}
    </div>
  )
}
