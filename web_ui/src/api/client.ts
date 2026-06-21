// DeepClassify — API 客户端

import type {
  ProjectDetail,
  ProjectDocument,
  ProjectListResponse,
  SearchResponse,
  Stats,
  Taxonomy,
} from '../types'

const BASE = '/api/v1'

async function request<T>(url: string, opts?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// Projects
export async function fetchProjects(params?: {
  status?: string
  category?: string
  offset?: number
  limit?: number
}): Promise<ProjectListResponse> {
  const qs = new URLSearchParams()
  if (params?.status) qs.set('status', params.status)
  if (params?.category) qs.set('category', params.category)
  if (params?.offset !== undefined) qs.set('offset', String(params.offset))
  if (params?.limit !== undefined) qs.set('limit', String(params.limit))
  return request<ProjectListResponse>(`/projects?${qs.toString()}`)
}

export async function fetchProject(id: string): Promise<ProjectDetail> {
  return request<ProjectDetail>(`/projects/${id}`)
}

export async function fetchProjectDoc(id: string): Promise<ProjectDocument> {
  return request<ProjectDocument>(`/projects/${id}/doc`)
}

export async function deleteProject(id: string): Promise<void> {
  return request<void>(`/projects/${id}`, { method: 'DELETE' })
}

export async function reclassifyProject(id: string): Promise<void> {
  return request<void>(`/projects/${id}/reclassify`, { method: 'POST' })
}

// Search
export async function searchProjects(query: string): Promise<SearchResponse> {
  return request<SearchResponse>('/search', {
    method: 'POST',
    body: JSON.stringify({ query, top_k: 10 }),
  })
}

// System
export async function fetchStats(): Promise<Stats> {
  return request<Stats>('/system/stats')
}

export async function fetchHealth(): Promise<{ status: string; version: string }> {
  return request<{ status: string; version: string }>('/system/health')
}

// Taxonomy
export async function fetchTaxonomy(): Promise<Taxonomy> {
  return request<Taxonomy>('/taxonomy')
}
