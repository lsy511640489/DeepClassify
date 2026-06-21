// DeepClassify — 设置页

import { useEffect, useState } from 'react'
import { fetchHealth } from '../api/client'

export function Settings() {
  const [dark, setDark] = useState(() => document.documentElement.classList.contains('dark'))
  const [health, setHealth] = useState<Record<string, unknown> | null>(null)
  const [reindexing, setReindexing] = useState(false)
  const [toast, setToast] = useState<string | null>(null)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', dark)
  }, [dark])

  useEffect(() => {
    fetchHealth().then(setHealth).catch(console.error)
  }, [])

  const showToast = (msg: string) => {
    setToast(msg)
    setTimeout(() => setToast(null), 3000)
  }

  const handleReindex = async () => {
    setReindexing(true)
    try {
      const res = await fetch('/api/v1/system/reindex', { method: 'POST' })
      const data = await res.json()
      showToast(`索引重建完成: ${data.indexed}/${data.total} 成功`)
      fetchHealth().then(setHealth)
    } catch {
      showToast('索引重建失败')
    } finally {
      setReindexing(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <div>
        <h2 className="text-2xl font-bold">设置</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">系统配置与偏好</p>
      </div>

      {/* Appearance */}
      <Section title="外观">
        <ToggleRow label="暗色模式" desc="切换深色/浅色主题"
          checked={dark} onChange={setDark} />
      </Section>

      {/* System Status */}
      <Section title="系统状态">
        <div className="space-y-2 text-sm">
          <StatusRow label="版本" value={String(health?.version ?? '-')} />
          <StatusRow label="向量库" value={`${health?.vectordb_chunks ?? '-'} chunks`} />
          <StatusRow label="已注册事件" value={`${health?.registered_events ? Object.keys(health.registered_events as object).length : '-'} 种`} />
        </div>
      </Section>

      {/* Data Management */}
      <Section title="数据管理">
        <p className="text-sm text-[var(--color-text-secondary)] mb-4">
          重建所有工程的搜索索引。嵌入模型可用时将同时建立语义索引。
        </p>
        <div className="flex gap-3">
          <button onClick={handleReindex} disabled={reindexing}
            className="px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-medium
                       hover:bg-blue-700 transition-colors disabled:opacity-50">
            {reindexing ? '重建中...' : '重建全部索引'}
          </button>
          <button onClick={() => {
            fetchHealth().then(setHealth)
            showToast('状态已刷新')
          }}
            className="px-4 py-2 rounded-lg border border-[var(--color-border)] text-sm
                       hover:bg-[var(--color-bg)] transition-colors">
            刷新状态
          </button>
        </div>
      </Section>

      {/* Storage Info */}
      <Section title="存储路径">
        <div className="space-y-2 text-sm">
          <StatusRow label="监听目录" value="data/inbox/" />
          <StatusRow label="归档目录" value="data/projects/" />
          <StatusRow label="向量数据库" value="ChromaDB (data/vectordb/)" />
          <StatusRow label="元数据库" value="SQLite (data/database.sqlite)" />
        </div>
      </Section>

      {/* Toast */}
      {toast && (
        <div className="fixed bottom-6 right-6 px-4 py-3 rounded-lg bg-gray-900 text-white text-sm
                        shadow-lg animate-[slideUp_0.2s_ease-out] z-50">
          {toast}
        </div>
      )}
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="p-5 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]">
      <h3 className="font-semibold text-sm mb-3">{title}</h3>
      {children}
    </div>
  )
}

function ToggleRow({ label, desc, checked, onChange }: {
  label: string; desc: string; checked: boolean; onChange: (v: boolean) => void
}) {
  return (
    <div className="flex items-center justify-between py-2">
      <div>
        <p className="font-medium text-sm">{label}</p>
        <p className="text-xs text-[var(--color-text-secondary)]">{desc}</p>
      </div>
      <button onClick={() => onChange(!checked)}
        className={`relative w-11 h-6 rounded-full transition-colors ${
          checked ? 'bg-blue-600' : 'bg-gray-300'
        }`}>
        <span className={`absolute top-0.5 w-5 h-5 rounded-full bg-white shadow transition-transform ${
          checked ? 'translate-x-[22px]' : 'translate-x-0.5'
        }`} />
      </button>
    </div>
  )
}

function StatusRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-1">
      <span className="text-[var(--color-text-secondary)]">{label}</span>
      <code className="text-xs bg-gray-100 dark:bg-gray-800 px-2 py-0.5 rounded">{value}</code>
    </div>
  )
}
