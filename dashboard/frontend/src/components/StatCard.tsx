export default function StatCard({
  label,
  value,
  accent,
}: {
  label: string
  value: string | number
  accent?: string
}) {
  return (
    <div className="rounded-lg border border-[var(--panel-border)] bg-[var(--panel)] p-4">
      <div className="mono text-xs uppercase tracking-widest text-[var(--text-dim)]">
        {label}
      </div>
      <div
        className="mono mt-2 text-3xl font-semibold"
        style={{ color: accent ?? "var(--text)" }}
      >
        {value}
      </div>
    </div>
  )
}
