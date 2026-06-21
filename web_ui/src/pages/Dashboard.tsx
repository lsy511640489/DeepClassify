// DeepClassify — 仪表盘首页

import { useEffect } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { useProjectStore } from '../stores/projectStore'
import { ProjectCard } from '../components/ProjectCard'
import { useWebSocket } from '../hooks/useWebSocket'
import type { WsEvent } from '../types'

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

  const recentProjects = projects.slice(0, 12)

  return (
    <div className="max-w-6xl mx-auto space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-bold text-[var(--color-text)]">仪表盘</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          拖入工程到 data/inbox/ 目录即可自动处理
        </p>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="总工程数" value={stats?.total_projects ?? '-'} color="blue" />
        <StatCard label="已完成" value={stats?.ready_projects ?? '-'} color="green" />
        <StatCard label="处理中" value={stats?.processing_projects ?? '-'} color="yellow" />
        <StatCard label="分类覆盖" value={stats ? Object.keys(stats.categories).length : '-'} color="purple" />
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
