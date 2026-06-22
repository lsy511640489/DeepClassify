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
  const scalingRatio = 10
  const gravity = 0
  const ks = scalingRatio * Math.sqrt(w * h / nodes.length)

  // 分类锚点按圆形分布
  const cats = [...new Set(nodes.map(n => n.category))]
  const catPos: Record<string, { x: number; y: number }> = {}
  const cx = w / 2, cy = h / 2
  const radius = Math.min(w, h) * 0.4  // 分类锚点所在圆的半径
  for (let i = 0; i < cats.length; i++) {
    const angle = (2 * Math.PI * i) / cats.length - Math.PI / 2
    catPos[cats[i]] = {
      x: cx + radius * Math.cos(angle),
      y: cy + radius * Math.sin(angle),
    }
  }
  if (cats.length === 1) catPos[cats[0]] = { x: cx, y: cy }

  // 初始化：围绕各自分类锚点散布
  for (const n of nodes) {
    const cp = catPos[n.category] || { x: w / 2, y: h / 2 }
    n.x = cp.x + (Math.random() - 0.5) * ks * 0.5
    n.y = cp.y + (Math.random() - 0.5) * ks * 0.5
    n.vx = 0; n.vy = 0
  }

  // 主模拟循环
  for (let iter = 0; iter < 600; iter++) {
    const alpha = Math.exp(-iter / 200)  // 指数衰减冷却

    for (let i = 0; i < nodes.length; i++) {
      for (let j = i + 1; j < nodes.length; j++) {
        const a = nodes[i], b = nodes[j]
        const dx = (b.x! - a.x!) || 1
        const dy = (b.y! - a.y!) || 1
        const dist = Math.sqrt(dx * dx + dy * dy) || 1
        const dirX = dx / dist, dirY = dy / dist

        // 库仑排斥 (1/dist²)，乘以散布系数
        const repForce = (ks * ks) / (dist * dist) * alpha * 0.8
        a.vx! -= dirX * repForce; a.vy! -= dirY * repForce
        b.vx! += dirX * repForce; b.vy! += dirY * repForce

        // 同类之间轻微吸引（形成聚类）
        if (a.category === b.category && dist > ks * 0.4) {
          const attForce = (dist - ks * 0.3) / ks * alpha * 0.01
          a.vx! += dirX * attForce; a.vy! += dirY * attForce
          b.vx! -= dirX * attForce; b.vy! -= dirY * attForce
        }
      }
    }

    // Strong gravity — 所有节点拉向各自分类锚点
    for (const n of nodes) {
      const cp = catPos[n.category] || { x: w / 2, y: h / 2 }
      n.vx! += (cp.x - n.x!) * alpha * gravity * 0.003
      n.vy! += (cp.y - n.y!) * alpha * gravity * 0.003
    }

    // 应用速度 + 阻尼
    for (const n of nodes) {
      n.vx! *= 0.85; n.vy! *= 0.85  // 高阻尼（类比 swinging 抑制）
      const spd = Math.sqrt(n.vx! ** 2 + n.vy! ** 2)
      if (spd > ks * 0.3) { const s = (ks * 0.3) / spd; n.vx! *= s; n.vy! *= s }
      n.x! += n.vx!
      n.y! += n.vy!
      n.x = Math.max(n.size, Math.min(w - n.size, n.x!))
      n.y = Math.max(n.size, Math.min(h - n.size, n.y!))
    }
  }
}

export function KnowledgeGraph() {
  const [data, setData] = useState<GraphData>({ nodes: [], edges: [] })
  const [loading, setLoading] = useState(true)
  const [simNodes, setSimNodes] = useState<GraphNode[]>([])
  const [viewBox, setViewBox] = useState({ x: 0, y: 0, w: 1200, h: 800 })
  const [tooltip, setTooltip] = useState<GraphNode | null>(null)
  const [legendOpen, setLegendOpen] = useState(true)
  const svgRef = useRef<SVGSVGElement>(null)
  const dragging = useRef(false)
  const dragStart = useRef({ x: 0, y: 0, vx: 0, vy: 0 })

  useEffect(() => {
    fetch('/api/v1/knowledge/graph')
      .then(r => r.json()).then(d => setData(d)).catch(() => {}).finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    if (data.nodes.length === 0) return
    const w = 4000, h = 3000
    const nodes = data.nodes.map(n => ({ ...n }))
    simulate(nodes, w, h)

    // 计算节点包围盒，自动居中
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity
    for (const n of nodes) {
      if (n.x! < minX) minX = n.x!; if (n.x! > maxX) maxX = n.x!
      if (n.y! < minY) minY = n.y!; if (n.y! > maxY) maxY = n.y!
    }
    const pad = 100
    setViewBox({
      x: minX - pad,
      y: minY - pad,
      w: Math.max(600, maxX - minX + pad * 2),
      h: Math.max(400, maxY - minY + pad * 2),
    })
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

  if (loading) return <div className="h-[500px] flex items-center justify-center text-gray-400 text-sm">加载中...</div>
  if (!simNodes.length) return <div className="h-[500px] flex items-center justify-center text-gray-400 text-sm">暂无工程</div>

  const cats = [...new Set(simNodes.map(n => n.category))]

  return (
    <div className="relative h-[500px] w-full rounded-lg border border-[var(--color-border)] bg-gray-50/50 select-none"
         style={{ touchAction: 'none' }}>
      <svg ref={svgRef} width="100%" height="100%" className="overflow-hidden rounded-lg"
           viewBox={`${viewBox.x} ${viewBox.y} ${viewBox.w} ${viewBox.h}`}
           onMouseDown={onMouseDown} onMouseMove={onMouseMove} onMouseUp={onMouseUp}
           onMouseLeave={onMouseUp} onWheel={onWheel}
           style={{ cursor: dragging.current ? 'grabbing' : 'grab' }}>
        {simNodes.map(n => {
          const isHover = tooltip?.id === n.id
          const r = n.size + (isHover ? 10 : 0)
          return (
            <g key={n.id}
               onClick={() => { window.location.hash = '/browse' }}
               onMouseEnter={() => setTooltip(n)}
               onMouseLeave={() => setTooltip(null)}
               style={{ cursor: 'pointer' }}>
              <circle cx={n.x} cy={n.y} r={r + 4} fill={n.color + '20'} />
              <circle cx={n.x} cy={n.y} r={r} fill={n.color} stroke="#fff" strokeWidth={2} />
              <text x={n.x!} y={n.y! + r + 30} textAnchor="middle"
                    fontSize={50} fill="#0f172a" fontFamily="system-ui" fontWeight={700}>
                {n.label.length > 14 ? n.label.slice(0, 12) + '..' : n.label}
              </text>
            </g>
          )
        })}
        {/* Tooltip */}
        {tooltip && (
          <g transform={`translate(${tooltip.x!}, ${tooltip.y! - tooltip.size - 20})`} pointerEvents="none">
            <rect x={-90} y={-30} width={180} height={34} rx={8} fill="#1e293b" opacity={0.9} />
            <text x={0} y={-8} textAnchor="middle" fontSize={16} fill="#fff" fontFamily="system-ui" fontWeight={500}>
              {tooltip.label}
            </text>
          </g>
        )}
      </svg>
      {/* Legend — 左上角可折叠 */}
      <div className="absolute top-3 left-3 z-10">
        <button
          onClick={() => setLegendOpen(!legendOpen)}
          className="bg-white/90 backdrop-blur rounded-lg px-3 py-2 shadow-md border border-gray-100 text-sm font-semibold text-gray-600 hover:bg-white transition-colors"
        >
          {legendOpen ? '▼ 图例' : '▶ 图例'}
        </button>
        {legendOpen && (
          <div className="mt-1 bg-white/90 backdrop-blur rounded-lg px-3 py-2 shadow-md border border-gray-100">
            <div className="flex flex-col gap-0.5">
              {cats.map((cat) => (
                <div key={cat} className="flex items-center gap-2 py-0.5">
                  <span className="w-3.5 h-3.5 rounded-full shrink-0 ring-1 ring-white/50"
                        style={{ background: simNodes.find(n => n.category === cat)?.color || '#999' }} />
                  <span className="text-xs font-semibold text-gray-700 whitespace-nowrap">
                    {CAT_LABELS[cat] || cat}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
