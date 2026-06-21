// DeepClassify — 工程列表状态管理

import { create } from 'zustand'
import type { Project, Stats, Taxonomy } from '../types'
import { fetchProjects, fetchStats, fetchTaxonomy } from '../api/client'

interface ProjectStore {
  projects: Project[]
  stats: Stats | null
  taxonomy: Taxonomy | null
  loading: boolean
  error: string | null
  selectedCategory: string | null
  loadProjects: (category?: string) => Promise<void>
  loadStats: () => Promise<void>
  loadTaxonomy: () => Promise<void>
  setCategory: (cat: string | null) => void
}

export const useProjectStore = create<ProjectStore>((set, get) => ({
  projects: [],
  stats: null,
  taxonomy: null,
  loading: false,
  error: null,
  selectedCategory: null,

  loadProjects: async (category?: string) => {
    set({ loading: true, error: null })
    try {
      const res = await fetchProjects({ category, limit: 100 })
      set({ projects: res.items, loading: false })
    } catch (e) {
      set({ error: (e as Error).message, loading: false })
    }
  },

  loadStats: async () => {
    try {
      const stats = await fetchStats()
      set({ stats })
    } catch (e) {
      console.error('Failed to load stats:', e)
    }
  },

  loadTaxonomy: async () => {
    try {
      const taxonomy = await fetchTaxonomy()
      set({ taxonomy })
    } catch (e) {
      console.error('Failed to load taxonomy:', e)
    }
  },

  setCategory: (cat) => {
    set({ selectedCategory: cat })
    get().loadProjects(cat ?? undefined)
  },
}))
