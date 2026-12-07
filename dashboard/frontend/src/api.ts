export interface Overview {
  total: number
  completed: number
  in_progress: number
  not_started: number
  blocked: number
  total_evidence: number
}

export interface Target {
  id: number
  name: string
  kind: string
  status: string
  folder_path: string
  writeup_path: string | null
  evidence_count: number
  script_count: number
  last_synced_at: string | null
}

export interface Evidence {
  target_id?: number
  evidence_id: string
  timestamp: string | null
  stage: string | null
  command: string | null
  file_path: string | null
  summary: string | null
  sensitivity: string | null
  status: string | null
}

export interface TargetDetail extends Target {
  evidence: Evidence[]
}

export interface Writeup {
  name: string
  path: string
  content: string
}

export interface TimelineEvent {
  target_id: number
  source: "action_log" | "evidence"
  turn: number | null
  ts_raw: string | null
  tz_label: string | null
  stage: string | null
  action: string | null
  actor_target: string | null
  result: string | null
  evidence_id: string | null
  note: string | null
}

export interface OperationNode {
  id: number
  target_id: number
  stage_key: string
  label: string
  kind: "target" | "stage"
  status: string | null
  order_index: number | null
  folder_path: string | null
}

export interface OperationEdge {
  from_node_id: number
  to_node_id: number
  label: string | null
}

export interface OperationMap {
  nodes: OperationNode[]
  edges: OperationEdge[]
}

export interface StatusCount {
  status: string
  count: number
}

export interface Analytics {
  status_breakdown: StatusCount[]
  evidence_by_target: { target: string; count: number }[]
  evidence_by_sensitivity: StatusCount[]
  evidence_by_stage_status: StatusCount[]
}

export interface HarnessSession {
  session_id: string
  started_at: string | null
  last_event_at: string | null
  outcome: string
  duration_sec: number | null
  targets: string[]
  model: string | null
  event_count: number
  tool_calls: number
  tool_success: number
  tool_failure: number
  tool_blocked: number
  retries: number
  policy_blocks: number
  approval_requests: number
  approval_denied: number
  user_interventions: number
  has_session_end: boolean
}

export interface HarnessEvent {
  session_id: string
  event: string
  ts: string
  target: string | null
  model: string | null
  data: Record<string, unknown>
}

export interface HarnessSessionDetail extends HarnessSession {
  events: HarnessEvent[]
}

export interface HarnessToolBreakdown {
  tool: string
  success: number
  failure: number
  blocked: number
}

export interface HarnessAnalytics {
  sessions_total: number
  sessions_with_session_end: number
  sessions_without_session_end: number
  event_counts: StatusCount[]
  tool_breakdown: HarnessToolBreakdown[]
  token_cost_coverage: { tool_call_events: number; with_tokens: number; with_cost: number }
}

const PUBLIC_MODE_KEY = "htb-dashboard-public-mode"

export function getPublicMode(): boolean {
  return localStorage.getItem(PUBLIC_MODE_KEY) === "1"
}

export function setPublicMode(value: boolean): void {
  localStorage.setItem(PUBLIC_MODE_KEY, value ? "1" : "0")
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  // 공개 모드일 때 모든 GET에 public=1을 붙인다 — 백엔드가 모르는 엔드포인트는
  // FastAPI가 알 수 없는 쿼리 파라미터를 그냥 무시하므로 안전하다.
  const sep = path.includes("?") ? "&" : "?"
  const withMode = getPublicMode() ? `${path}${sep}public=1` : path
  const res = await fetch(`/api${withMode}`, init)
  if (!res.ok) {
    throw new Error(`${res.status} ${res.statusText}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  overview: () => req<Overview>("/overview"),
  targets: () => req<Target[]>("/targets"),
  target: (id: number) => req<TargetDetail>(`/targets/${id}`),
  evidence: (id: number) => req<Evidence[]>(`/targets/${id}/evidence`),
  writeup: (id: number) => req<Writeup>(`/targets/${id}/writeup`),
  allEvidence: () => req<Evidence[]>("/evidence"),
  sync: () => req<{ targets_synced: number }>("/sync", { method: "POST" }),
  timeline: (targetId?: number) =>
    req<TimelineEvent[]>(`/timeline${targetId ? `?target_id=${targetId}` : ""}`),
  operationMap: () => req<OperationMap>("/operation-map"),
  analytics: () => req<Analytics>("/analytics"),
  harnessSessions: () => req<HarnessSession[]>("/harness/sessions"),
  harnessSession: (sessionId: string) =>
    req<HarnessSessionDetail>(`/harness/sessions/${sessionId}`),
  harnessAnalytics: () => req<HarnessAnalytics>("/harness/analytics"),
}
