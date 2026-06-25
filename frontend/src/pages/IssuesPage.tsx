import { useState } from 'react'
import { useParams, useNavigate, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { ArrowLeft, Filter, Search, Loader2 } from 'lucide-react'
import { getAudit, getAuditIssues } from '../api/client'
import { IssueCard } from '../components/ui/IssueCard'
import type { Severity } from '../types/audit'

const SEVERITY_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todas severidades' },
  { value: 'critical', label: '🔴 Crítico' },
  { value: 'high', label: '🟠 Alto' },
  { value: 'medium', label: '🟡 Médio' },
  { value: 'low', label: '🟢 Baixo' },
]

const CATEGORY_OPTIONS: { value: string; label: string }[] = [
  { value: '', label: 'Todas categorias' },
  { value: 'seo', label: 'SEO' },
  { value: 'performance', label: 'Performance' },
  { value: 'security', label: 'Segurança' },
  { value: 'accessibility', label: 'Acessibilidade' },
  { value: 'html', label: 'HTML' },
  { value: 'css', label: 'CSS' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'links', label: 'Links' },
  { value: 'images', label: 'Imagens' },
  { value: 'best_practices', label: 'Boas Práticas' },
]

export function IssuesPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const auditId = Number(id)

  const [search, setSearch] = useState('')
  const severity = searchParams.get('severity') ?? ''
  const category = searchParams.get('category') ?? ''

  function setFilter(key: string, value: string) {
    const p = new URLSearchParams(searchParams)
    if (value) p.set(key, value)
    else p.delete(key)
    setSearchParams(p)
  }

  const { data: audit } = useQuery({
    queryKey: ['audit', auditId],
    queryFn: () => getAudit(auditId),
  })

  const { data: issues, isLoading } = useQuery({
    queryKey: ['issues', auditId, severity, category],
    queryFn: () => getAuditIssues(auditId, {
      severity: severity || undefined,
      category: category || undefined,
    }),
  })

  const filtered = issues?.filter(issue => {
    if (!search) return true
    const q = search.toLowerCase()
    return (
      issue.title.toLowerCase().includes(q) ||
      issue.description?.toLowerCase().includes(q) ||
      issue.code.toLowerCase().includes(q)
    )
  }) ?? []

  // Group by severity
  const bySeverity: Record<string, typeof filtered> = {}
  for (const issue of filtered) {
    if (!bySeverity[issue.severity]) bySeverity[issue.severity] = []
    bySeverity[issue.severity].push(issue)
  }

  const SEVERITY_ORDER: Severity[] = ['critical', 'high', 'medium', 'low', 'info']
  const SEVERITY_LABELS: Record<Severity, string> = {
    critical: 'Crítico', high: 'Alto', medium: 'Médio', low: 'Baixo', info: 'Info',
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => navigate(`/audit/${auditId}`)} className="p-2 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800">
          <ArrowLeft size={18} />
        </button>
        <div>
          <h1 className="text-xl font-bold text-slate-100">Problemas encontrados</h1>
          {audit && <p className="text-sm text-slate-500">{audit.domain}</p>}
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-2">
        <div className="relative flex-1 min-w-48">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            placeholder="Buscar problemas..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="w-full pl-8 pr-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
        </div>

        <select
          value={severity}
          onChange={e => setFilter('severity', e.target.value)}
          className="px-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-300 focus:outline-none focus:border-blue-500 cursor-pointer"
        >
          {SEVERITY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>

        <select
          value={category}
          onChange={e => setFilter('category', e.target.value)}
          className="px-3 py-2 bg-slate-900 border border-slate-700 rounded-lg text-sm text-slate-300 focus:outline-none focus:border-blue-500 cursor-pointer"
        >
          {CATEGORY_OPTIONS.map(o => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      </div>

      {/* Count */}
      <p className="text-xs text-slate-500">
        {isLoading ? 'Carregando...' : `${filtered.length} problema${filtered.length !== 1 ? 's' : ''} encontrado${filtered.length !== 1 ? 's' : ''}`}
      </p>

      {/* Issues grouped by severity */}
      {isLoading && (
        <div className="flex items-center justify-center py-12 text-slate-500">
          <Loader2 size={24} className="animate-spin mr-2" />
          Carregando problemas...
        </div>
      )}

      {!isLoading && filtered.length === 0 && (
        <div className="text-center py-12 text-slate-500">
          <Filter size={32} className="mx-auto mb-2 opacity-40" />
          <p className="text-sm">Nenhum problema encontrado com os filtros aplicados.</p>
        </div>
      )}

      {!isLoading && SEVERITY_ORDER.filter(s => bySeverity[s]?.length).map(sev => (
        <div key={sev}>
          <h2 className="text-sm font-semibold text-slate-400 mb-2 flex items-center gap-2">
            <span className={`severity-${sev}`}>●</span>
            {SEVERITY_LABELS[sev]} ({bySeverity[sev].length})
          </h2>
          <div className="space-y-2">
            {bySeverity[sev].map(issue => (
              <IssueCard key={issue.id} issue={issue} />
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
