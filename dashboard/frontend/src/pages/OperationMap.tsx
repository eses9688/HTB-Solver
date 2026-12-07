import { useEffect, useMemo, useState } from "react"
import ReactFlow, {
  Background,
  Controls,
  type Edge,
  type Node,
  Position,
} from "reactflow"
import "reactflow/dist/style.css"
import { api, type OperationMap as OperationMapData, type Target } from "../api"

const STATUS_COLOR: Record<string, string> = {
  완료: "var(--verified)",
  "완료(경고)": "var(--warning)",
  진행중: "var(--primary)",
  미착수: "var(--text-dim)",
  차단: "var(--failed)",
}

function colorFor(status: string | null): string {
  if (!status) return "var(--text-dim)"
  if (status.includes("COMPLETE") || status.includes("완료")) return "var(--verified)"
  if (status.includes("Blocked") || status.includes("차단") || status.includes("🔴"))
    return "var(--failed)"
  if (status.includes("Not done") || status.includes("순서 밖")) return "var(--text-dim)"
  return STATUS_COLOR[status] ?? "var(--primary)"
}

export default function OperationMap() {
  const [data, setData] = useState<OperationMapData | null>(null)
  const [targets, setTargets] = useState<Record<number, Target>>({})

  useEffect(() => {
    Promise.all([api.operationMap(), api.targets()]).then(([m, ts]) => {
      setData(m)
      setTargets(Object.fromEntries(ts.map((t) => [t.id, t])))
    })
  }, [])

  const { nodes, edges } = useMemo(() => {
    if (!data) return { nodes: [] as Node[], edges: [] as Edge[] }

    const byTarget = new Map<number, typeof data.nodes>()
    for (const n of data.nodes) {
      const arr = byTarget.get(n.target_id) ?? []
      arr.push(n)
      byTarget.set(n.target_id, arr)
    }

    const rfNodes: Node[] = []
    const rfEdges: Edge[] = []
    let col = 0
    const colWidth = 260

    for (const [targetId, group] of byTarget) {
      const targetName = targets[targetId]?.name ?? String(targetId)
      if (group.length === 1 && group[0].kind === "target") {
        rfNodes.push({
          id: `n${group[0].id}`,
          position: { x: col * colWidth, y: 0 },
          data: { label: targetName },
          sourcePosition: Position.Right,
          targetPosition: Position.Left,
          style: {
            background: "var(--panel)",
            border: `1px solid ${colorFor(group[0].status)}`,
            color: "var(--text)",
            borderRadius: 8,
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 12,
            padding: 8,
          },
        })
        col += 1
        continue
      }

      // multi-stage target: lay its stages out in a horizontal sub-row
      const ordered = [...group].sort(
        (a, b) => (a.order_index ?? 999) - (b.order_index ?? 999)
      )
      ordered.forEach((n, i) => {
        rfNodes.push({
          id: `n${n.id}`,
          position: { x: col * colWidth + i * colWidth, y: 120 },
          data: {
            label: `${targetName} / ${n.label}${n.order_index ? ` (#${n.order_index})` : " (미분류)"}`,
          },
          sourcePosition: Position.Right,
          targetPosition: Position.Left,
          style: {
            background: "var(--panel)",
            border: `1px solid ${colorFor(n.status)}`,
            color: "var(--text)",
            borderRadius: 8,
            fontFamily: "JetBrains Mono, monospace",
            fontSize: 11,
            padding: 8,
            width: 220,
          },
        })
      })
      col += ordered.length
    }

    for (const e of data.edges) {
      rfEdges.push({
        id: `e${e.from_node_id}-${e.to_node_id}`,
        source: `n${e.from_node_id}`,
        target: `n${e.to_node_id}`,
        animated: true,
        style: { stroke: "var(--primary)" },
      })
    }

    return { nodes: rfNodes, edges: rfEdges }
  }, [data, targets])

  return (
    <div>
      <h1 className="mono mb-1 text-2xl text-[var(--primary)]">OPERATION MAP</h1>
      <p className="mono mb-6 text-xs text-[var(--text-dim)]">
        단일 머신은 독립 노드, CJ_CTF는 PROCESS.md에 문서화된 피벗 순서를 그래프로 표현
        (추정 연결 아님 — 문서 밖 호스트는 미분류로 별도 표시)
      </p>
      <div
        className="rounded-lg border border-[var(--panel-border)] bg-[var(--panel)]"
        style={{ height: 520 }}
      >
        {data && (
          <ReactFlow nodes={nodes} edges={edges} fitView proOptions={{ hideAttribution: true }}>
            <Background color="#1c2b33" gap={24} />
            <Controls />
          </ReactFlow>
        )}
      </div>
    </div>
  )
}
