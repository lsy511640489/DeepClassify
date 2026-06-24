// DeepClassify — 主布局（侧边栏可拖拽拉伸）

import { useState, useCallback, useEffect, useRef } from 'react'
import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'

const MIN_SIDEBAR = 180
const MAX_SIDEBAR = 480
const DEFAULT_SIDEBAR = 224
const STORAGE_KEY = 'deepclassify_sidebar_width'

function loadWidth(): number {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v) {
      const n = parseInt(v, 10)
      if (n >= MIN_SIDEBAR && n <= MAX_SIDEBAR) return n
    }
  } catch { /* noop */ }
  return DEFAULT_SIDEBAR
}

function saveWidth(w: number) {
  try { localStorage.setItem(STORAGE_KEY, String(w)) } catch { /* noop */ }
}

export function Layout() {
  const [sidebarWidth, setSidebarWidth] = useState(loadWidth)
  const dragging = useRef(false)
  const startX = useRef(0)
  const startW = useRef(0)
  const currentW = useRef(sidebarWidth)

  // 同步 ref，mouseup 时用于持久化
  useEffect(() => { currentW.current = sidebarWidth }, [sidebarWidth])

  const onMouseDown = useCallback((e: React.MouseEvent) => {
    dragging.current = true
    startX.current = e.clientX
    startW.current = currentW.current
    document.body.style.cursor = 'col-resize'
    document.body.style.userSelect = 'none'
  }, [])

  useEffect(() => {
    const onMouseMove = (e: MouseEvent) => {
      if (!dragging.current) return
      const delta = e.clientX - startX.current
      const next = Math.min(MAX_SIDEBAR, Math.max(MIN_SIDEBAR, startW.current + delta))
      currentW.current = next
      setSidebarWidth(next)
    }
    const onMouseUp = () => {
      if (!dragging.current) return
      dragging.current = false
      document.body.style.cursor = ''
      document.body.style.userSelect = ''
      saveWidth(currentW.current)
    }
    document.addEventListener('mousemove', onMouseMove)
    document.addEventListener('mouseup', onMouseUp)
    return () => {
      document.removeEventListener('mousemove', onMouseMove)
      document.removeEventListener('mouseup', onMouseUp)
    }
  }, [])

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar width={sidebarWidth} />
      {/* 拖拽手柄 — 6px 宽可点击区域，中间 2px 可见线 */}
      <div
        onMouseDown={onMouseDown}
        className="relative w-[6px] shrink-0 cursor-col-resize select-none"
        style={{ zIndex: 10 }}
      >
        <div className="absolute inset-y-0 left-[2px] w-[2px] bg-[var(--color-border)] hover:bg-blue-400 transition-colors" />
      </div>
      <main className="flex-1 overflow-auto p-6 bg-[var(--color-bg)]">
        <Outlet />
      </main>
    </div>
  )
}
