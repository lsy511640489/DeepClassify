// DeepClassify — 浏览文档（data/projects 下的 MD 文件）

import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

interface TreeItem {
  name: string; type: 'dir' | 'file'; path?: string; children?: TreeItem[]
}

export function Browse() {
  const [tree, setTree] = useState<TreeItem[]>([])
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState<string | null>(null)
  const [content, setContent] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<Set<string>>(new Set())

  useEffect(() => {
    fetch('/api/v1/projects/docs/tree')
      .then(r => r.json())
      .then(d => { setTree(d.tree); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  const loadFile = async (path: string) => {
    setSelected(path)
    const r = await fetch(`/api/v1/projects/docs/read?path=${encodeURIComponent(path)}`)
    const d = await r.json()
    setContent(d.content)
  }

  const toggleDir = (name: string) => {
    setExpanded(prev => {
      const next = new Set(prev)
      if (next.has(name)) next.delete(name)
      else next.add(name)
      return next
    })
  }

  if (loading) return <div className="max-w-6xl mx-auto p-6 text-sm text-gray-400">加载中...</div>

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold">浏览文档</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          data/projects/ 下的工程总结 MD 文件
        </p>
      </div>

      <div className="flex gap-6">
        {/* File Tree */}
        <aside className="w-72 shrink-0 p-4 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)] max-h-[70vh] overflow-auto">
          {tree.length === 0 ? (
            <p className="text-sm text-gray-400">暂无文档</p>
          ) : (
            <TreeView items={tree} expanded={expanded} onToggle={toggleDir} onSelect={loadFile} selected={selected} />
          )}
        </aside>

        {/* Content */}
        <div className="flex-1 min-w-0">
          {content ? (
            <div>
              <button
                onClick={() => { setContent(null); setSelected(null) }}
                className="mb-3 px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-bg)] transition-colors"
              >
                ← 返回文件列表
              </button>
              <div className="p-6 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]">
                <div className="markdown-body prose prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {content}
                  </ReactMarkdown>
                </div>
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center py-20 text-[var(--color-text-secondary)]">
              <span className="text-5xl mb-4">📂</span>
              <p>选择左侧文档查看</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function TreeView({ items, expanded, onToggle, onSelect, selected, depth = 0 }: {
  items: TreeItem[]; expanded: Set<string>; onToggle: (name: string) => void
  onSelect: (path: string) => void; selected: string | null; depth?: number
}) {
  return (
    <ul className="space-y-0.5">
      {items.map(item => (
        <li key={item.name}>
          {item.type === 'dir' ? (
            <div>
              <button
                onClick={() => onToggle(item.name)}
                className="flex items-center gap-1.5 w-full text-left px-2 py-1 rounded text-sm hover:bg-gray-100"
                style={{ paddingLeft: `${8 + depth * 16}px` }}
              >
                <span className="text-xs">{expanded.has(item.name) ? '▼' : '▶'}</span>
                <span>📁 {item.name}</span>
              </button>
              {expanded.has(item.name) && item.children && (
                <TreeView items={item.children} expanded={expanded} onToggle={onToggle} onSelect={onSelect} selected={selected} depth={depth + 1} />
              )}
            </div>
          ) : (
            <button
              onClick={() => onSelect(item.path!)}
              className={`flex items-center gap-1.5 w-full text-left px-2 py-1 rounded text-sm hover:bg-gray-100 ${
                selected === item.path ? 'bg-blue-50 text-blue-700' : ''
              }`}
              style={{ paddingLeft: `${8 + depth * 16}px` }}
            >
              <span>📄 {item.name.replace('.md', '')}</span>
            </button>
          )}
        </li>
      ))}
    </ul>
  )
}
