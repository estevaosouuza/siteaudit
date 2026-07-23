export type AuditStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'
export type Category =
  | 'seo' | 'performance' | 'security' | 'accessibility'
  | 'html' | 'css' | 'javascript' | 'links' | 'images'
  | 'infrastructure' | 'best_practices'

export interface Scores {
  overall: number | null
  seo: number | null
  performance: number | null
  security: number | null
  accessibility: number | null
  html: number | null
  css: number | null
  javascript: number | null
  best_practices: number | null
  infrastructure: number | null
}

export interface AuditOptions {
  max_pages?: number
  max_depth?: number
  respect_robots?: boolean
  render_javascript?: boolean
  run_lighthouse?: boolean
  run_ai_summary?: boolean
  check_traffic?: boolean
  modules?: string[]
}

export interface AuditSummary {
  id: number
  url: string
  domain: string
  status: AuditStatus
  created_at: string
  completed_at: string | null
  duration_seconds: number | null
  scores: Scores
  total_pages: number | null
  total_issues: number | null
  issues_critical: number | null
  issues_high: number | null
  issues_medium: number | null
  issues_low: number | null
}

export interface Issue {
  id: number
  page_url: string | null
  category: Category
  severity: Severity
  code: string
  title: string
  description: string | null
  impact: string | null
  how_to_fix: string | null
  fix_example: string | null
  effort: string | null
  doc_url: string | null
  evidence: Record<string, unknown> | null
  affected_count: number
}

export interface AuditPage {
  id: number
  url: string
  status_code: number | null
  title: string | null
  depth: number
  load_time_ms: number | null
  page_size_bytes: number | null
  is_indexable: boolean
  word_count: number | null
  inbound_links: number
  outbound_links: number
}

export interface AuditDetail extends AuditSummary {
  options: AuditOptions | null
  crawler_result: Record<string, unknown> | null
  seo_result: Record<string, unknown> | null
  performance_result: Record<string, unknown> | null
  security_result: Record<string, unknown> | null
  links_result: Record<string, unknown> | null
  images_result: Record<string, unknown> | null
  css_result: Record<string, unknown> | null
  js_result: Record<string, unknown> | null
  html_result: Record<string, unknown> | null
  accessibility_result: Record<string, unknown> | null
  technologies_result: Record<string, unknown> | null
  lighthouse_result: Record<string, unknown> | null
  traffic_result: Record<string, unknown> | null
  uptime_result: Record<string, unknown> | null
  ai_summary: Record<string, unknown> | null
  issues: Issue[]
}

export interface AuditListResponse {
  total: number
  page: number
  per_page: number
  items: AuditSummary[]
}

export interface AuditProgress {
  audit_id: number
  status: string
  progress: number
  current_step: string
  pages_found: number
  pages_crawled: number
  message: string
}

export interface HistoryEntry {
  id: number
  audit_id: number
  domain: string
  created_at: string
  scores: Partial<Scores>
  total_pages: number | null
  total_issues: number | null
  issues_critical: number | null
  delta: Record<string, number> | null
}

export interface CompareResult {
  audit_a: { id: number; url: string; date: string; scores: Scores }
  audit_b: { id: number; url: string; date: string; scores: Scores }
  score_deltas: Record<string, { before: number; after: number; delta: number; trend: string; change_pct: number }>
  issues_delta: { before: number; after: number; delta: number; trend: string }
  pages_delta: { before: number; after: number; delta: number }
  overall_trend: string
  summary: string
}
