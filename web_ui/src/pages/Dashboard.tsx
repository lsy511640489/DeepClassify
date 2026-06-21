// DeepClassify — 仪表盘首页

import { useEffect, useState } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { useProjectStore } from '../stores/projectStore'
import { ProjectCard } from '../components/ProjectCard'
import { useWebSocket } from '../hooks/useWebSocket'
import type { WsEvent } from '../types'
import { KnowledgeGraph } from '../components/KnowledgeGraph'

const CAT_COLORS = ['#3b82f6', '#22c55e', '#f59e0b', '#8b5cf6', '#ef4444', '#06b6d4', '#ec4899', '#f97316']

export function Dashboard() {
  const { projects, stats, loading, loadProjects, loadStats } = useProjectStore()

  useEffect(() => {
    loadProjects()
    loadStats()
  }, [loadProjects, loadStats])

  // 实时更新
  useWebSocket((evt: WsEvent) => {
    if (evt.event.startsWith('project.')) {
      loadProjects()
      loadStats()
    }
  })

  const [regPath, setRegPath] = useState('')
  const [regMsg, setRegMsg] = useState('')
  const [browserOpen, setBrowserOpen] = useState(false)
  const [browseItems, setBrowseItems] = useState<any[]>([])
  const [browseCurrent, setBrowseCurrent] = useState('')
  const [browseParent, setBrowseParent] = useState<string | null>(null)

  const doRegister = async (path: string) => {
    if (!path.trim()) return
    setRegMsg('注册中...')
    try {
      const res = await fetch('/api/v1/projects/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ path }),
      })
      const data = await res.json()
      if (res.ok) {
        setRegMsg(`已注册: ${data.name}`)
        setRegPath('')
        loadProjects(); loadStats()
      } else {
        setRegMsg(`失败: ${data.detail}`)
      }
    } catch { setRegMsg('网络错误') }
    setTimeout(() => setRegMsg(''), 4000)
  }

  const loadBrowse = async (path: string) => {
    const res = await fetch(`/api/v1/system/browse?path=${encodeURIComponent(path)}`)
    const data = await res.json()
    setBrowseItems(data.items || [])
    setBrowseCurrent(data.current || '')
    setBrowseParent(data.parent ?? null)
  }

  const handleBrowse = () => {
    setBrowserOpen(true)
    loadBrowse('')
  }

  const selectFolder = (path: string) => {
    setRegPath(path)
    setBrowserOpen(false)
  }

  const recentProjects = projects.slice(0, 12)

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-[var(--color-text)]">仪表盘</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          输入工程文件夹路径即可自动分析
        </p>
        <div className="flex gap-2 mt-3 mb-6">
          <input
            value={regPath}
            onChange={(e) => setRegPath(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && doRegister(regPath)}
            placeholder="粘贴工程路径 或点击浏览选择..."
            className="flex-1 max-w-lg px-3 py-2 text-sm rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button onClick={handleBrowse}
            className="px-3 py-2 border border-[var(--color-border)] text-sm rounded-lg hover:bg-[var(--color-bg)] transition-colors shrink-0">
            浏览...
          </button>
          <button onClick={() => doRegister(regPath)}
            className="px-4 py-2 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700 transition-colors shrink-0">
            注册
          </button>
        </div>
        {regMsg && <p className="text-xs -mt-4 mb-6 text-[var(--color-text-secondary)]">{regMsg}</p>}

        {/* Folder browser modal */}
        {browserOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={() => setBrowserOpen(false)}>
            <div className="bg-[var(--color-surface)] rounded-xl shadow-xl border border-[var(--color-border)] w-[500px] max-h-[60vh] flex flex-col" onClick={e => e.stopPropagation()}>
              <div className="p-3 border-b border-[var(--color-border)] flex items-center justify-between">
                <span className="text-sm font-medium truncate">{browseCurrent || '此电脑'}</span>
                <button onClick={() => setBrowserOpen(false)} className="text-gray-400 hover:text-gray-600 text-lg">&times;</button>
              </div>
              <div className="flex-1 overflow-auto p-2">
                {browseParent !== null && (
                  <button onClick={() => loadBrowse(browseParent || '')}
                    className="flex items-center gap-2 w-full px-3 py-2 rounded-lg text-sm text-blue-600 hover:bg-blue-50">
                    📁 .. (上级目录)
                  </button>
                )}
                {browseItems.map((item: any) => (
                  <button key={item.path}
                    onClick={() => item.type === 'dir' || item.type === 'drive' || item.type === 'shortcut'
                      ? loadBrowse(item.path)
                      : null}
                    onDoubleClick={() => (item.type === 'dir' || item.type === 'drive') && selectFolder(item.path)}
                    className="flex items-center gap-2 w-full px-3 py-1.5 rounded-lg text-sm hover:bg-gray-100 text-left">
                    <span>{item.type === 'dir' || item.type === 'drive' ? '📁' : item.type === 'shortcut' ? '🔗' : '📄'}</span>
                    <span className="truncate">{item.name}</span>
                    {(item.type === 'dir' || item.type === 'drive') && (
                      <button onClick={(e) => { e.stopPropagation(); selectFolder(item.path) }}
                        className="ml-auto px-2 py-0.5 text-xs bg-blue-600 text-white rounded hover:bg-blue-700 shrink-0">
                        选择
                      </button>
                    )}
                  </button>
                ))}
              </div>
              <div className="p-2 border-t border-[var(--color-border)] text-xs text-gray-400 text-center">
                双击文件夹选择 · 单击进入子目录
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="总工程数" value={stats?.total_projects ?? '-'} color="blue" />
        <StatCard label="已完成" value={stats?.ready_projects ?? '-'} color="green" />
        <StatCard label="处理中" value={stats?.processing_projects ?? '-'} color="yellow" />
        <StatCard label="分类覆盖" value={stats ? Object.keys(stats.categories).length : '-'} color="purple" />
      </div>

      {/* Knowledge Graph */}
      <div className="p-5 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]">
        <h3 className="font-semibold text-sm mb-2">知识图谱</h3>
        <KnowledgeGraph />
      </div>

      {/* Category chart + project grid */}
      <div className="grid grid-cols-3 gap-6">
        {/* Pie chart */}
        {stats?.categories && Object.keys(stats.categories).length > 0 && (
          <div className="p-5 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]">
            <h3 className="font-semibold text-sm mb-3">分类分布</h3>
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie
                  data={Object.entries(stats.categories).map(([k, v]) => ({ name: k, value: v }))}
                  cx="50%" cy="50%" innerRadius={40} outerRadius={80}
                  dataKey="value" strokeWidth={2}
                >
                  {Object.keys(stats.categories).map((_, i) => (
                    <Cell key={i} fill={CAT_COLORS[i % CAT_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex flex-wrap gap-2 mt-2">
              {Object.entries(stats.categories).map(([cat, count], i) => (
                <span key={cat} className="flex items-center gap-1 text-xs">
                  <span className="w-2 h-2 rounded-full" style={{ background: CAT_COLORS[i % CAT_COLORS.length] }} />
                  {cat} ({count})
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Recent projects (wider) */}
        <div className={stats?.categories && Object.keys(stats.categories).length > 0 ? 'col-span-2' : 'col-span-3'}>
          <h3 className="font-semibold text-sm mb-4 text-[var(--color-text-secondary)]">最近工程</h3>
          {loading ? (
            <div className="grid grid-cols-2 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="h-24 rounded-xl bg-gray-100 animate-pulse" />
              ))}
            </div>
          ) : recentProjects.length === 0 ? (
            <EmptyState message="暂无工程，将工程文件夹拖入 data/inbox/ 开始使用" />
          ) : (
            <div className="grid grid-cols-2 gap-4">
              {recentProjects.map((p) => (
                <ProjectCard key={p.id} project={p} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function StatCard({ label, value, color }: { label: string; value: number | string; color: string }) {
  const colors: Record<string, string> = {
    blue: 'border-l-blue-500',
    green: 'border-l-green-500',
    yellow: 'border-l-yellow-500',
    purple: 'border-l-purple-500',
  }
  return (
    <div className={`p-4 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)] border-l-4 ${colors[color]}`}>
      <p className="text-xs text-[var(--color-text-secondary)]">{label}</p>
      <p className="text-2xl font-bold mt-0.5">{value}</p>
    </div>
  )
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-[var(--color-text-secondary)]">
      <span className="text-5xl mb-4">📁</span>
      <p>{message}</p>
    </div>
  )
}
