import type {
  AuditDetail, AuditListResponse, AuditOptions, AuditSummary,
  Issue, AuditPage, HistoryEntry, CompareResult,
} from '../types/audit'

const BASE = '/api/v1'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json() as Promise<T>
}

// ── Audits ──────────────────────────────────────────────
export function createAudit(url: string, options?: AuditOptions) {
  return request<AuditSummary>('/audits/', {
    method: 'POST',
    body: JSON.stringify({ url, options: options ?? {} }),
  })
}

export function listAudits(params?: { page?: number; per_page?: number; domain?: string; status?: string }) {
  const q = new URLSearchParams()
  if (params?.page) q.set('page', String(params.page))
  if (params?.per_page) q.set('per_page', String(params.per_page))
  if (params?.domain) q.set('domain', params.domain)
  if (params?.status) q.set('status', params.status)
  return request<AuditListResponse>(`/audits/?${q}`)
}

export function getAudit(id: number) {
  return request<AuditDetail>(`/audits/${id}`)
}

export function getAuditIssues(id: number, params?: { severity?: string; category?: string }) {
  const q = new URLSearchParams()
  if (params?.severity) q.set('severity', params.severity)
  if (params?.category) q.set('category', params.category)
  q.set('limit', '500')
  return request<Issue[]>(`/audits/${id}/issues?${q}`)
}

export function getAuditPages(id: number) {
  return request<AuditPage[]>(`/audits/${id}/pages?limit=500`)
}

export function deleteAudit(id: number) {
  return request<void>(`/audits/${id}`, { method: 'DELETE' })
}

export async function uploadUptimeCSV(auditId: number, file: File) {
  const form = new FormData()
  form.append('file', file)
  const res = await fetch(`${BASE}/audits/${auditId}/uptime`, { method: 'POST', body: form })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

// ── Export ───────────────────────────────────────────────
export function getExportUrl(auditId: number, format: string) {
  return `${BASE}/export/${auditId}/${format}`
}

// ── History ──────────────────────────────────────────────
export function getDomainHistory(domain: string) {
  return request<HistoryEntry[]>(`/history/${encodeURIComponent(domain)}`)
}

export function compareAudits(domain: string, idA: number, idB: number) {
  return request<CompareResult>(
    `/history/${encodeURIComponent(domain)}/compare?audit_id_a=${idA}&audit_id_b=${idB}`
  )
}

// ── SSE Progress ──────────────────────────────────────────
export function streamProgress(auditId: number, onUpdate: (data: unknown) => void, onDone: () => void) {
  const url = `${BASE}/audits/${auditId}/progress/stream`
  const es = new EventSource(url)
  es.onmessage = (e) => {
    const data = JSON.parse(e.data)
    onUpdate(data)
    if (data.progress >= 100 || data.status === 'completed' || data.status === 'failed') {
      es.close()
      onDone()
    }
  }
  es.onerror = () => { es.close(); onDone() }
  return () => es.close()
}
