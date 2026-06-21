// DeepClassify — RAG 搜索页

import { useState, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { searchProjects } from '../api/client'

interface SearchResult {
  project_id: string
  project_name: string
  best_score: number
  source: string
  matched_chunks: { text: string; section: string; score: number }[]
}

export function Search() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<SearchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [elapsed, setElapsed] = useState(0)

  const handleSearch = useCallback(async () => {
    if (!query.trim()) return
    setLoading(true)
    setSearched(true)
    try {
      const res = await searchProjects(query)
      setResults(res.results as unknown as SearchResult[])
      setElapsed(res.search_time_ms ?? 0)
    } catch (e) {
      console.error('Search failed:', e)
      setResults([])
    } finally {
      setLoading(false)
    }
  }, [query])

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h2 className="text-2xl font-bold">搜索工程</h2>
        <p className="text-sm text-[var(--color-text-secondary)] mt-1">
          用自然语言描述你想找的工程，支持语义 + 关键词混合搜索
        </p>
      </div>

      {/* Search box */}
      <div className="flex gap-3">
        <div className="flex-1 relative">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            placeholder="描述你想找的工程，如：FOC 电机控制 STM32..."
            className="w-full px-4 py-3 pr-10 rounded-xl border border-[var(--color-border)]
                       bg-[var(--color-surface)] text-sm focus:outline-none focus:ring-2
                       focus:ring-blue-500 focus:border-transparent placeholder:text-gray-400"
          />
          {query && (
            <button
              onClick={() => { setQuery(''); setSearched(false) }}
              className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
            >
              ✕
            </button>
          )}
        </div>
        <button
          onClick={handleSearch}
          disabled={loading || !query.trim()}
          className="px-6 py-3 bg-blue-600 text-white rounded-xl text-sm font-medium
                     hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {loading ? '搜索中...' : '搜索'}
        </button>
      </div>

      {/* Results */}
      {loading && (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 rounded-xl bg-gray-100 animate-pulse" />
          ))}
        </div>
      )}

      {searched && !loading && (
        <>
          <div className="flex items-center justify-between text-sm text-[var(--color-text-secondary)]">
            <span>找到 {results.length} 个相关工程</span>
            {elapsed > 0 && <span>{elapsed}ms</span>}
          </div>

          {results.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-16 text-[var(--color-text-secondary)]">
              <span className="text-5xl mb-4">🔍</span>
              <p className="text-lg font-medium">未找到相关工程</p>
              <p className="text-sm mt-2">尝试用不同的关键词描述</p>
              <Link to="/browse" className="text-blue-600 hover:underline text-sm mt-4">
                浏览全部工程 →
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {results.map((item, i) => (
                <Link
                  key={item.project_id}
                  to={`/project/${item.project_id}`}
                  className="block p-4 rounded-xl bg-[var(--color-surface)] border
                             border-[var(--color-border)] hover:border-blue-300
                             hover:shadow-md transition-all duration-150"
                >
                  <div className="flex items-center justify-between mb-2">
                    <h3 className="font-semibold text-[var(--color-text)]">
                      {item.project_name}
                    </h3>
                    <div className="flex items-center gap-2">
                      {item.source && (
                        <span className="text-xs px-1.5 py-0.5 rounded bg-gray-100 text-[var(--color-text-secondary)]">
                          {item.source === 'hybrid' ? '混合' : item.source === 'semantic' ? '语义' : '关键词'}
                        </span>
                      )}
                      <span className="text-xs font-mono text-[var(--color-text-secondary)]">
                        {(item.best_score * 100).toFixed(0)}%
                      </span>
                    </div>
                  </div>
                  {item.matched_chunks.slice(0, 2).map((chunk, ci) => (
                    <div key={ci} className="text-sm text-[var(--color-text-secondary)] mt-1.5 line-clamp-2">
                      {chunk.section && (
                        <span className="font-medium text-[var(--color-text)]">{chunk.section}: </span>
                      )}
                      <HighlightMatch text={chunk.text} query={query} />
                    </div>
                  ))}
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}

function HighlightMatch({ text, query }: { text: string; query: string }) {
  const words = query.split(/\s+/).filter(Boolean)
  if (words.length === 0) return <span>{text.slice(0, 200)}</span>

  const pattern = new RegExp(`(${words.map(w => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|')})`, 'gi')
  const parts = text.slice(0, 200).split(pattern)

  return (
    <span>
      {parts.map((part, i) =>
        pattern.test(part) ? (
          <mark key={i} className="bg-yellow-200 rounded px-0.5">{part}</mark>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </span>
  )
}
