const STYLES: Record<string, string> = {
  완료: "text-[var(--verified)] border-[var(--verified)]/40 bg-[var(--verified)]/10",
  "완료(경고)": "text-[var(--warning)] border-[var(--warning)]/40 bg-[var(--warning)]/10",
  작성중: "text-[var(--warning)] border-[var(--warning)]/40 bg-[var(--warning)]/10",
  "작성중(판정 미인식)":
    "text-[var(--failed)] border-[var(--failed)]/40 bg-[var(--failed)]/10",
  진행중: "text-[var(--primary)] border-[var(--primary)]/40 bg-[var(--primary)]/10",
  미착수: "text-[var(--text-dim)] border-[var(--text-dim)]/30 bg-transparent",
  차단: "text-[var(--failed)] border-[var(--failed)]/40 bg-[var(--failed)]/10",
}

export default function StatusBadge({ status }: { status: string }) {
  const cls = STYLES[status] ?? STYLES["미착수"]
  return (
    <span
      className={`mono inline-block whitespace-nowrap rounded border px-2 py-0.5 text-xs tracking-wide ${cls}`}
    >
      {status}
    </span>
  )
}
