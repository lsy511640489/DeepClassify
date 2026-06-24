// DeepClassify — 侧边栏导航

import { NavLink } from 'react-router-dom'

const NAV_ITEMS = [
  { to: '/', label: '仪表盘', icon: '📊' },
  { to: '/browse', label: '浏览', icon: '📂' },
  { to: '/search', label: '搜索', icon: '🔍' },
  { to: '/settings', label: '设置', icon: '⚙️' },
]

export function Sidebar({ width = 224 }: { width?: number }) {
  return (
    <aside
      id="deepclassify-sidebar"
      className="bg-[var(--color-surface)] border-r border-[var(--color-border)] flex flex-col overflow-hidden"
      style={{ flex: `0 0 ${width}px` }}
    >
      {/* Logo */}
      <div className="p-5 border-b border-[var(--color-border)]">
        <h1 className="text-lg font-bold tracking-tight text-[var(--color-text)]">
          DeepClassify
        </h1>
        <p className="text-xs text-[var(--color-text-secondary)] mt-0.5">
          代码工程管家
        </p>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-3 space-y-1">
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300'
                  : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg)] hover:text-[var(--color-text)]'
              }`
            }
          >
            <span className="text-lg">{item.icon}</span>
            {item.label}
          </NavLink>
        ))}
      </nav>

      {/* Footer */}
      <div className="p-4 border-t border-[var(--color-border)]">
        <p className="text-xs text-[var(--color-text-secondary)]">v0.1.0</p>
      </div>
    </aside>
  )
}
