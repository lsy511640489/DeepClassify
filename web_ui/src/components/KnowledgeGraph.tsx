// DeepClassify — 知识图谱 (工程节点，按分类着色)

import { useEffect, useRef, useState, useCallback } from 'react'

interface GraphNode {
  id: string; label: string; category: string; color: string; size: number; fileCount: number
  x?: number; y?: number; vx?: number; vy?: number
}
interface GraphData { nodes: GraphNode[]; edges: never[] }

const CAT_LABELS: Record<string, string> = {
  embedded: '嵌入式', 'ai-ml': 'AI/ML', web: 'Web', mobile: '移动',
  fpga: 'FPGA', system: '系统', tool: '工具', library: '库', other: '其他',
}

function simulate(nodes: GraphNode[], w: number, h: number) {
  const cats = [...new Set(nodes.map(n => n.category))]
  const catPos: Record<string, { x: number; y: number }> = {}
  const margin = 800
  const cols = Math.ceil(Math.sqrt(cats.length))
  const rows = Math.ceil(cats.length / cols)
  for (let i = 0; i < cats.length; i++) {
    catPos[cats[i]] = {
      x: margin + ((w - 2 * margin) / Math.max(cols - 1, 1)) * (i % cols),
      y: margin + ((h - 2 * margin) / Math.max(rows - 1, 1)) * Math.floor(i / cols),
    }
  }

  for (const n of nodes) {
    const cp = catPos[n.category] || { x: w / 2, y: h / 2 }
    n.x = cp.x + (Math.random() - 0.5) * 600
    n.y = cp.y + (Math.random() - 0.5) * 600
    n.vx = 0; n.vy = 0
  }

  const repBase = w * h / nodes.length * 50

  let alpha = 1
  for (let iter = 0; iter < 1000; iter++) {
    alpha *= 0.9985

    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j]
        let dx = b.x! - a.x!
        let dy = b.y! - a.y!
        if (dx === 0 && dy === 0) { dx = Math.random() - 0.5; dy = Math.random() - 0.5 }
        const dist = Math.max(Math.sqrt(dx * dx + dy * dy), 5)

        if (a.category === b.category) {
          const ideal = 200
          const force = ((dist - ideal) / ideal) * alpha * 0.003
          const fx = (dx / dist) * force, fy = (dy / dist) * force
          a.vx! += fx; a.vy! += fy; b.vx! -= fx; b.vy! -= fy
        } else {
          const force = repBase / (dist * dist) * alpha
          const fx = (dx / dist) * force, fy = (dy / dist) * force
          a.vx! += fx; a.vy! += fy; b.vx! -= fx; b.vy! -= fy
        }
      }
    }

    for (const n of nodes) {
      const cp = catPos[n.category] || { x: w / 2, y: h / 2 }
      n.vx! += (cp.x - n.x!) * 0.0001 * alpha
      n.vy! += (cp.y - n.y!) * 0.0001 * alpha
    }

    for (const n of nodes) {
      const speed = Math.sqrt(n.vx! ** 2 + n.vy! ** 2)
      if (speed > 80) { n.vx! *= 80 / speed; n.vy! *= 80 / speed }
      n.x! += n.vx!
      n.y! += n.vy!
      n.x = Math.max(n.size + 20, Math.min(w - n.size - 20, n.x!))
      n.y = Math.max(n.size + 20, Math.min(h - n.size - 20, n.y!))
      n.vx! *= 0.9; n.vy! *= 0.9
    }
  }
}

export function KnowledgeGraph() {
  const [data, setData] = useState<GraphData>({ nodes: [], edges: [] })
  const [loading, setLoading] = useState(true)
  const [simNodes, setSimNodes] = useState<GraphNode[]>([])
  const [viewBox, setViewBox] = useState({ x: -200, y: -150, w: 3000, h: 2000 })
  const [tooltip, setTooltip] = useState<GraphNode | null>(null)
  const svgRef = useRef<SVGSVGElement>(null)
  const dragging = useRef(false)
  const dragStart = useRef({ x: 0, y: 0, vx: 0, vy: 0 })

  useEffect(() => {
    fetch('/api/v1/knowledge/graph')
      .then(r => r.json()).then(d => setData(d)).catch(() => {}).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (data.nodes.length === 0) return
    const w = 6000, h = 4000
    const nodes = data.nodes.map(n => ({ ...n }))
    simulate(nodes, w, h)
    setSimNodes(nodes)
  }, [data])

  const onMouseDown = useCallback((e: React.MouseEvent) => {
    if (e.target === svgRef.current || (e.target as Element).tagName === 'svg') {
      dragging.current = true
      dragStart.current = { x: e.clientX, y: e.clientY, vx: viewBox.x, vy: viewBox.y }
    }
  }, [viewBox])

  const onMouseMove = useCallback((e: React.MouseEvent) => {
    if (dragging.current) {
      const dx = (e.clientX - dragStart.current.x)
      const dy = (e.clientY - dragStart.current.y)
      setViewBox(v => ({
        ...v,
        x: dragStart.current.vx - dx * (v.w / 800),
        y: dragStart.current.vy - dy * (v.h / 500),
      }))
    }
  }, [])

  const onMouseUp = useCallback(() => { dragging.current = false }, [])
  const onWheel = useCallback((e: React.WheelEvent) => {
    e.preventDefault()
    const s = e.deltaY > 0 ? 1.12 : 0.89
    setViewBox(v => ({
      x: v.x + (v.w - v.w * s) / 2, y: v.y + (v.h - v.h * s) / 2,
      w: Math.max(200, Math.min(10000, v.w * s)),
      h: Math.max(150, Math.min(6000, v.h * s)),
    }))
  }, [])

  if (loading) return <div className="h-96 flex items-center justify-center text-gray-400 text-sm">加载中...</div>
  if (!simNodes.length) return <div className="h-96 flex items-center justify-center text-gray-400 text-sm">暂无工程</div>

  const cats = [...new Set(simNodes.map(n => n.category))]

  return (
    <div className="h-96 w-full rounded-lg overflow-hidden border border-[var(--color-border)] bg-gray-50/50 select-none"
         style={{ touchAction: 'none' }}>
      <svg ref={svgRef} width="100%" height="100%"
           viewBox={`${viewBox.x} ${viewBox.y} ${viewBox.w} ${viewBox.h}`}
           onMouseDown={onMouseDown} onMouseMove={onMouseMove} onMouseUp={onMouseUp}
           onMouseLeave={onMouseUp} onWheel={onWheel}
           style={{ cursor: dragging.current ? 'grabbing' : 'grab' }}>
        {simNodes.map(n => {
          const isHover = tooltip?.id === n.id
          const r = n.size + (isHover ? 10 : 0)
          return (
            <g key={n.id}
               onClick={() => { window.location.hash = `/project/${n.id}` }}
               onMouseEnter={() => setTooltip(n)}
               onMouseLeave={() => setTooltip(null)}
               style={{ cursor: 'pointer' }}>
              <circle cx={n.x} cy={n.y} r={r + 4} fill={n.color + '20'} />
              <circle cx={n.x} cy={n.y} r={r} fill={n.color} stroke="#fff" strokeWidth={2} />
              <text x={n.x!} y={n.y! + r + 14} textAnchor="middle"
                    fontSize={14} fill="#334155" fontFamily="system-ui" fontWeight={600}>
                {n.label.length > 18 ? n.label.slice(0, 16) + '..' : n.label}
              </text>
            </g>
          )
        })}
        {/* Tooltip */}
        {tooltip && (
          <g transform={`translate(${tooltip.x!}, ${tooltip.y! - tooltip.size - 20})`} pointerEvents="none">
            <rect x={-70} y={-24} width={140} height={28} rx={8} fill="#1e293b" opacity={0.9} />
            <text x={0} y={-6} textAnchor="middle" fontSize={13} fill="#fff" fontFamily="system-ui">
              {tooltip.label}
            </text>
          </g>
        )}
        {/* Legend */}
        <g transform={`translate(${viewBox.x + 20}, ${viewBox.y + 30})`}>
          {cats.map((cat, i) => (
            <g key={cat} transform={`translate(${i * 110}, 0)`}>
              <circle cx={0} cy={0} r={12} fill={simNodes.find(n => n.category === cat)?.color || '#999'} />
              <text x={18} y={6} fontSize={16} fontWeight={600} fill="#475569" fontFamily="system-ui">
                {CAT_LABELS[cat] || cat}
              </text>
            </g>
          ))}
        </g>
      </svg>
    </div>
  )
}
