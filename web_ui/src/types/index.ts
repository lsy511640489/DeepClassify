// DeepClassify — TypeScript 类型定义

export interface Project {
  id: string
  name: string
  status: ProjectStatus
  created_at: string
  updated_at: string
}

export type ProjectStatus =
  | 'detected'
  | 'scanning'
  | 'classifying'
  | 'documenting'
  | 'indexing'
  | 'ready'
  | 'error'

export interface ProjectDetail extends Project {
  original_path: string
  stored_path: string
  error_message: string | null
  metadata: ProjectMeta | null
  classification: ClassificationInfo | null
  tags: string[]
}

export interface ProjectMeta {
  languages: string | null    // JSON string
  frameworks: string | null   // JSON string
  file_count: number | null
}

export interface ClassificationInfo {
  path: string | null         // JSON string
  confidence: number | null
  method: string | null
  reasoning: string | null
}

export interface ProjectDocument {
  project_id: string
  content: string
  summary: string | null
  generated_at: string
  version: number
}

export interface SearchResult {
  project: {
    id: string
    name: string
    taxonomy_path: string[]
  }
  score: number
  matched_chunks: {
    text: string
    section: string
    score: number
  }[]
}

export interface SearchResponse {
  results: SearchResult[]
  total: number
  search_time_ms?: number
}

export interface ProjectListResponse {
  items: Project[]
  offset: number
  limit: number
  count: number
}

export interface Stats {
  total_projects: number
  ready_projects: number
  processing_projects: number
  categories: Record<string, number>
}

export interface TaxonomyNode {
  label: string
  icon?: string
  children?: Record<string, TaxonomyNode>
}

export interface Taxonomy {
  taxonomy: Record<string, TaxonomyNode>
}

// WebSocket 事件
export interface WsEvent {
  event: string
  data: Record<string, unknown>
}
