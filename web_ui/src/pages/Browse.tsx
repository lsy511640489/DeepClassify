// DeepClassify — 分类浏览页

import { useEffect } from 'react'
import { useProjectStore } from '../stores/projectStore'
import { ProjectCard } from '../components/ProjectCard'

export function Browse() {
  const { projects, taxonomy, loading, selectedCategory, loadProjects, loadTaxonomy, setCategory } =
    useProjectStore()

  useEffect(() => {
    loadProjects()
    loadTaxonomy()
  }, [loadProjects, loadTaxonomy])

  const tax = taxonomy?.taxonomy ?? {}

  return (
    <div className="max-w-6xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold">浏览工程</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">按分类层级查看所有工程</p>
      </div>

      <div className="flex gap-6">
        {/* Category tree */}
        <aside className="w-56 shrink-0 space-y-1">
          <button
            onClick={() => setCategory(null)}
            className={`block w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
              !selectedCategory
                ? 'bg-blue-50 text-blue-700 font-medium'
                : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)]'
            }`}
          >
            📁 全部工程
          </button>
          {Object.entries(tax).map(([key, node]) => (
            <CategoryItem
              key={key}
              catKey={key}
              node={node}
              selected={selectedCategory}
              onSelect={setCategory}
            />
          ))}
        </aside>

        {/* Project grid */}
        <div className="flex-1">
          {loading ? (
            <div className="grid grid-cols-2 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <div key={i} className="h-24 rounded-xl bg-gray-100 animate-pulse" />
              ))}
            </div>
          ) : projects.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-[var(--color-text-secondary)]">
              <span className="text-5xl mb-4">📂</span>
              <p>{selectedCategory ? '该分类下暂无工程' : '暂无工程'}</p>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              {projects.map((p) => (
                <ProjectCard key={p.id} project={p} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

function CategoryItem({
  catKey,
  node,
  depth = 0,
  selected,
  onSelect,
}: {
  catKey: string
  node: { label: string; icon?: string; children?: Record<string, { label: string; children?: string[] }> }
  depth?: number
  selected: string | null
  onSelect: (key: string | null) => void
}) {
  const isSelected = selected === catKey
  const icon = node.icon ?? '📁'

  return (
    <div>
      <button
        onClick={() => onSelect(isSelected ? null : catKey)}
        className={`block w-full text-left px-3 py-1.5 rounded-lg text-sm transition-colors ${
          isSelected
            ? 'bg-blue-50 text-blue-700 font-medium'
            : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)]'
        }`}
        style={{ paddingLeft: `${12 + depth * 16}px` }}
      >
        <span className="mr-2">{icon}</span>
        {node.label}
      </button>
      {node.children &&
        Object.entries(node.children).map(([childKey, childNode]) => (
          <CategoryItem
            key={childKey}
            catKey={childKey}
            node={{ label: childNode.label ?? childKey, icon: childNode.icon }}
            depth={depth + 1}
            selected={selected}
            onSelect={onSelect}
          />
        ))}
    </div>
  )
}
