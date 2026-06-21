// DeepClassify — 工程卡片

import { Link } from 'react-router-dom'
import type { Project } from '../types'

const STATUS_LABELS: Record<string, { text: string; color: string }> = {
  detected: { text: '待处理', color: 'bg-gray-100 text-gray-600' },
  scanning: { text: '扫描中', color: 'bg-blue-100 text-blue-600' },
  classifying: { text: '分类中', color: 'bg-purple-100 text-purple-600' },
  documenting: { text: '生成文档', color: 'bg-indigo-100 text-indigo-600' },
  indexing: { text: '索引中', color: 'bg-cyan-100 text-cyan-600' },
  ready: { text: '已完成', color: 'bg-green-100 text-green-600' },
  error: { text: '出错', color: 'bg-red-100 text-red-600' },
}

export function ProjectCard({ project }: { project: Project }) {
  const status = STATUS_LABELS[project.status] ?? STATUS_LABELS.detected

  return (
    <Link
      to={`/project/${project.id}`}
      className="block p-4 rounded-xl bg-[var(--color-surface)] border border-[var(--color-border)]
                 hover:shadow-md hover:border-blue-300 transition-all duration-150"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <h3 className="font-semibold text-[var(--color-text)] truncate">
            {project.name}
          </h3>
          <p className="text-xs text-[var(--color-text-secondary)] mt-1">
            {new Date(project.created_at).toLocaleDateString('zh-CN')}
          </p>
        </div>
        <span className={`shrink-0 text-xs px-2 py-0.5 rounded-full ${status.color}`}>
          {status.text}
        </span>
      </div>
    </Link>
  )
}
