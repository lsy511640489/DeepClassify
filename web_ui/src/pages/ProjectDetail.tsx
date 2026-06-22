// DeepClassify — 工程详情页

import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import type { ProjectDetail as PD, ProjectDocument } from '../types'
import { fetchProject, fetchProjectDoc, deleteProject, reclassifyProject } from '../api/client'

export function ProjectDetail() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [project, setProject] = useState<PD | null>(null)
  const [doc, setDoc] = useState<ProjectDocument | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'doc' | 'info'>('doc')
  const [editing, setEditing] = useState(false)
  const [editContent, setEditContent] = useState('')
  const [saving, setSaving] = useState(false)

  const startEdit = () => {
    if (doc) { setEditContent(doc.content); setEditing(true) }
  }
  const cancelEdit = () => setEditing(false)

  const saveEdit = async () => {
    if (!id) return
    setSaving(true)
    try {
      await fetch(`/api/v1/projects/${id}/doc`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content: editContent }),
      })
      setDoc(prev => prev ? { ...prev, content: editContent, version: (prev.version || 0) + 1 } : null)
      setEditing(false)
    } catch (e) { alert('保存失败') }
    finally { setSaving(false) }
  }

  const downloadDoc = () => {
    if (!id) return
    window.open(`/api/v1/projects/${id}/doc/download`, '_blank')
  }

  useEffect(() => {
    if (!id) return
    setLoading(true)
    Promise.all([fetchProject(id), fetchProjectDoc(id).catch(() => null)])
      .then(([p, d]) => { setProject(p); setDoc(d) })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }, [id])

  const handleDelete = async () => {
    if (!id || !confirm('确定删除此工程？此操作不可撤销。')) return
    await deleteProject(id)
    navigate('/browse')
  }

  const handleReclassify = async () => {
    if (!id) return
    await reclassifyProject(id)
    alert('已提交重新分类，稍后刷新查看')
  }

  if (loading) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="h-8 w-48 bg-gray-100 rounded animate-pulse" />
        <div className="h-96 bg-gray-100 rounded-xl animate-pulse" />
      </div>
    )
  }

  if (error || !project) {
    return (
      <div className="max-w-4xl mx-auto text-center py-16">
        <span className="text-5xl">⚠️</span>
        <p className="mt-4 text-red-600">{error || '工程不存在'}</p>
        <Link to="/browse" className="text-blue-600 hover:underline text-sm mt-4 inline-block">
          返回浏览
        </Link>
      </div>
    )
  }

  let classPath: string[] = []
  try { classPath = JSON.parse(project.classification?.path || '[]') } catch { /* */ }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-[var(--color-text-secondary)]">
        <Link to="/" className="hover:text-[var(--color-text)]">首页</Link>
        <span>/</span>
        <Link to="/browse" className="hover:text-[var(--color-text)]">浏览</Link>
        <span>/</span>
        <span className="text-[var(--color-text)] font-medium truncate">{project.name}</span>
      </div>

      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0 flex-1">
          <h2 className="text-2xl font-bold truncate">{project.name}</h2>
          {classPath.length > 0 && (
            <div className="flex items-center gap-1.5 mt-2 flex-wrap">
              {classPath.map((seg, i) => (
                <span key={i} className="flex items-center gap-1.5">
                  {i > 0 && <span className="text-gray-300 text-xs">›</span>}
                  <span className="px-2 py-0.5 rounded-md bg-blue-50 dark:bg-blue-900/30
                                   text-blue-700 dark:text-blue-300 text-xs font-medium">
                    {seg}
                  </span>
                </span>
              ))}
              {project.classification?.confidence != null && (
                <span className="text-xs text-[var(--color-text-secondary)] ml-1">
                  ({(project.classification.confidence * 100).toFixed(0)}%)
                </span>
              )}
            </div>
          )}
          {project.classification?.reasoning && (
            <p className="text-xs text-[var(--color-text-secondary)] mt-1.5">
              {project.classification.reasoning}
            </p>
          )}
        </div>
        <div className="flex gap-2 shrink-0">
          <button onClick={handleReclassify}
            className="px-3 py-1.5 text-xs rounded-lg border border-blue-200 text-blue-600
                       hover:bg-blue-50 hover:border-blue-400 transition-all duration-150">
            🔄 重新分类
          </button>
          <button onClick={handleDelete}
            className="px-3 py-1.5 text-xs rounded-lg border border-red-200 text-red-600
                       hover:bg-red-50 transition-colors">
            删除
          </button>
        </div>
      </div>

      {/* Metadata tags */}
      {project.metadata && (
        <div className="flex flex-wrap gap-2">
          {(() => {
            try {
              const langs = JSON.parse(project.metadata.languages || '[]')
              return langs.map((l: string) => (
                <span key={l} className="px-2 py-0.5 rounded-md bg-gray-100 dark:bg-gray-800
                                         text-xs text-[var(--color-text-secondary)]">{l}</span>
              ))
            } catch { return null }
          })()}
          {project.metadata.file_count != null && (
            <span className="text-xs text-[var(--color-text-secondary)] self-center">
              {project.metadata.file_count} 个文件
            </span>
          )}
          {project.status === 'ready' && (
            <span className="px-2 py-0.5 rounded-md bg-green-100 text-green-700 text-xs font-medium">
              已完成
            </span>
          )}
        </div>
      )}

      {/* Tabs */}
      <div className="flex gap-0 border-b border-[var(--color-border)]">
        {(['doc', 'info'] as const).map((tab) => (
          <button key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors -mb-[1px] ${
              activeTab === tab
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-[var(--color-text-secondary)] hover:text-[var(--color-text)]'
            }`}
          >
            {tab === 'doc' ? '📄 文档' : '📋 详情'}
          </button>
        ))}
      </div>

      {/* Tab: Document */}
      {activeTab === 'doc' && (
        doc?.content ? (
          <div>
            {/* Toolbar */}
            <div className="flex gap-2 mb-3">
              {editing ? (
                <>
                  <button onClick={saveEdit} disabled={saving}
                    className="px-3 py-1.5 text-xs rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50">
                    {saving ? '保存中...' : '💾 保存'}
                  </button>
                  <button onClick={cancelEdit}
                    className="px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-bg)]">
                    取消
                  </button>
                </>
              ) : (
                <>
                  <button onClick={startEdit}
                    className="px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-bg)]">
                    ✏️ 编辑
                  </button>
                  <button onClick={downloadDoc}
                    className="px-3 py-1.5 text-xs rounded-lg border border-[var(--color-border)] hover:bg-[var(--color-bg)]">
                    📥 下载 MD
                  </button>
                  <span className="text-xs text-[var(--color-text-secondary)] self-center">
                    v{doc.version || 1}
                  </span>
                </>
              )}
            </div>
            {/* Content */}
            {editing ? (
              <textarea
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                className="w-full h-96 p-4 text-sm font-mono rounded-xl border border-[var(--color-border)] bg-[var(--color-surface)] focus:outline-none focus:ring-2 focus:ring-blue-500 resize-y"
              />
            ) : (
              <div className="p-8 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]">
                <div className="markdown-body prose prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {doc.content}
                  </ReactMarkdown>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="flex flex-col items-center py-16 text-[var(--color-text-secondary)]">
            <span className="text-4xl mb-3">📝</span>
            <p>文档生成中...</p>
          </div>
        )
      )}

      {/* Tab: Info */}
      {activeTab === 'info' && (
        <div className="p-6 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)] space-y-4">
          <InfoRow label="工程 ID" value={project.id} />
          <InfoRow label="状态" value={project.status} />
          <InfoRow label="原始路径" value={project.original_path || '-'} />
          <InfoRow label="存储路径" value={project.stored_path || '-'} />
          <InfoRow label="创建时间" value={project.created_at ? new Date(project.created_at).toLocaleString('zh-CN') : '-'} />
          <InfoRow label="分类方法" value={project.classification?.method || '-'} />
          {project.metadata && (
            <>
              <InfoRow label="文件数" value={String(project.metadata.file_count ?? '-')} />
            </>
          )}
        </div>
      )}
    </div>
  )
}

function InfoRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex gap-4 text-sm">
      <span className="w-20 shrink-0 text-[var(--color-text-secondary)]">{label}</span>
      <span className="text-[var(--color-text)] truncate font-mono text-xs">{value}</span>
    </div>
  )
}
