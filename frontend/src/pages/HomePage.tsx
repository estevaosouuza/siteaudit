import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Search, ArrowRight, Trash2, ExternalLink, Loader2, Clock, CheckCircle, XCircle, AlertCircle } from 'lucide-react'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import { createAudit, listAudits, deleteAudit } from '../api/client'
import type { AuditSummary } from '../types/audit'

const STATUS_CONFIG = {
  pending:   { icon: Clock,        color: 'text-slate-400',   iconClass: '',              label: 'Na fila' },
  running:   { icon: Loader2,      color: 'text-blue-400',    iconClass: 'animate-spin',  label: 'Analisando' },
  completed: { icon: CheckCircle,  color: 'text-emerald-400', iconClass: '',              label: 'Concluído' },
  failed:    { icon: XCircle,      color: 'text-red-400',     iconClass: '',              label: 'Falhou' },
  cancelled: { icon: AlertCircle,  color: 'text-amber-400',   iconClass: '',              label: 'Cancelado' },
}

function getScoreColor(score: number | null): string {
  if (score == null) return '#475569'
  if (score >= 90) return '#34d399'
  if (score >= 70) return '#fbbf24'
  if (score >= 50) return '#fb923c'
  return '#f87171'
}

function AuditRow({ audit, onDelete, onClick }: {
  audit: AuditSummary
  onDelete: (id: number) => void
  onClick: (audit: AuditSummary) => void
}) {
  const st = STATUS_CONFIG[audit.status] ?? STATUS_CONFIG.pending
  const Icon = st.icon

  return (
    <div className="card-hover p-4 flex items-center gap-4">
      {/* Score circle */}
      <div
        className="w-12 h-12 rounded-full flex items-center justify-center text-sm font-bold shrink-0 border-2"
        style={{
          borderColor: getScoreColor(audit.scores.overall),
          color: getScoreColor(audit.scores.overall),
        }}
      >
        {audit.scores.overall != null ? Math.round(audit.scores.overall) : '—'}
      </div>

      {/* Main info */}
      <div className="flex-1 min-w-0 cursor-pointer" onClick={() => onClick(audit)}>
        <p className="text-sm font-medium text-slate-200 truncate">{audit.url}</p>
        <div className="flex items-center gap-3 mt-0.5">
          <span className={clsx('flex items-center gap-1 text-xs', st.color)}>
            <Icon size={12} className={st.iconClass} />
            {st.label}
          </span>
          <span className="text-xs text-slate-500">
            {formatDistanceToNow(new Date(audit.created_at), { addSuffix: true, locale: ptBR })}
          </span>
          {audit.total_pages != null && (
            <span className="text-xs text-slate-500">{audit.total_pages} págs</span>
          )}
        </div>
      </div>

      {/* Issue counts */}
      {audit.status === 'completed' && (
        <div className="hidden sm:flex items-center gap-2 shrink-0">
          {audit.issues_critical != null && audit.issues_critical > 0 && (
            <span className="text-xs px-1.5 py-0.5 rounded badge-critical">{audit.issues_critical}</span>
          )}
          {audit.issues_high != null && audit.issues_high > 0 && (
            <span className="text-xs px-1.5 py-0.5 rounded badge-high">{audit.issues_high}</span>
          )}
          {audit.issues_medium != null && audit.issues_medium > 0 && (
            <span className="text-xs px-1.5 py-0.5 rounded badge-medium">{audit.issues_medium}</span>
          )}
        </div>
      )}

      {/* Actions */}
      <div className="flex items-center gap-1 shrink-0">
        {audit.status === 'completed' && (
          <button
            onClick={() => onClick(audit)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-blue-400 hover:bg-blue-400/10 transition-colors"
            title="Ver relatório"
          >
            <ExternalLink size={14} />
          </button>
        )}
        {audit.status === 'running' && (
          <button
            onClick={() => onClick(audit)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-blue-400 hover:bg-blue-400/10 transition-colors"
            title="Acompanhar"
          >
            <ArrowRight size={14} />
          </button>
        )}
        <button
          onClick={(e) => { e.stopPropagation(); onDelete(audit.id) }}
          className="p-1.5 rounded-lg text-slate-600 hover:text-red-400 hover:bg-red-400/10 transition-colors"
          title="Excluir"
        >
          <Trash2 size={14} />
        </button>
      </div>
    </div>
  )
}

export function HomePage() {
  const navigate = useNavigate()
  const qc = useQueryClient()
  const [url, setUrl] = useState('')
  const [showOptions, setShowOptions] = useState(false)
  const [options, setOptions] = useState({
    max_pages: 100,
    render_javascript: false,
    run_lighthouse: true,
    run_ai_summary: false,
    check_traffic: false,
  })

  const { data, isLoading } = useQuery({
    queryKey: ['audits'],
    queryFn: () => listAudits({ per_page: 20 }),
    refetchInterval: (query) => {
      const hasRunning = query.state.data?.items.some(a => a.status === 'running' || a.status === 'pending')
      return hasRunning ? 3000 : false
    },
  })

  const createMutation = useMutation({
    mutationFn: () => createAudit(url, options),
    onSuccess: (audit) => {
      qc.invalidateQueries({ queryKey: ['audits'] })
      navigate(`/audit/${audit.id}/progress`)
    },
  })

  const deleteMutation = useMutation({
    mutationFn: deleteAudit,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['audits'] }),
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!url.trim()) return
    createMutation.mutate()
  }

  function handleAuditClick(audit: AuditSummary) {
    if (audit.status === 'completed') navigate(`/audit/${audit.id}`)
    else if (audit.status === 'running' || audit.status === 'pending') navigate(`/audit/${audit.id}/progress`)
  }

  return (
    <div className="space-y-8">
      {/* Hero */}
      <div className="text-center py-10">
        <div className="inline-flex items-center gap-2 bg-blue-600/10 border border-blue-600/20 rounded-full px-4 py-1.5 text-xs text-blue-400 font-medium mb-6">
          <span className="w-1.5 h-1.5 rounded-full bg-blue-400 animate-pulse" />
          Auditoria técnica completa em um clique
        </div>
        <h1 className="text-4xl font-bold text-slate-100 mb-3">
          Audite qualquer site
        </h1>
        <p className="text-slate-400 text-lg max-w-xl mx-auto">
          SEO · Performance · Segurança · Acessibilidade · 18 módulos · Relatórios profissionais
        </p>
      </div>

      {/* Search form */}
      <div className="max-w-2xl mx-auto">
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="flex gap-2">
            <div className="relative flex-1">
              <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
              <input
                type="text"
                value={url}
                onChange={e => setUrl(e.target.value)}
                placeholder="https://exemplo.com.br"
                className="w-full pl-9 pr-4 py-3 bg-slate-900 border border-slate-700 rounded-xl text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500/30 text-sm"
                required
              />
            </div>
            <button
              type="submit"
              disabled={createMutation.isPending || !url.trim()}
              className="flex items-center gap-2 px-5 py-3 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:cursor-not-allowed text-white text-sm font-semibold rounded-xl transition-colors"
            >
              {createMutation.isPending ? (
                <Loader2 size={16} className="animate-spin" />
              ) : (
                <ArrowRight size={16} />
              )}
              Auditar
            </button>
          </div>

          {/* Options toggle */}
          <div>
            <button
              type="button"
              onClick={() => setShowOptions(!showOptions)}
              className="text-xs text-slate-500 hover:text-slate-300 transition-colors"
            >
              {showOptions ? '▲' : '▼'} Opções avançadas
            </button>
            {showOptions && (
              <div className="mt-3 card p-4 grid grid-cols-2 sm:grid-cols-3 gap-3">
                <label className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                  <input
                    type="number"
                    value={options.max_pages}
                    onChange={e => setOptions(o => ({ ...o, max_pages: +e.target.value }))}
                    min={1} max={2000}
                    className="w-20 px-2 py-1 bg-slate-800 border border-slate-700 rounded text-xs text-slate-200 focus:outline-none focus:border-blue-500"
                  />
                  páginas máx.
                </label>
                {[
                  { key: 'render_javascript', label: 'Renderizar JS' },
                  { key: 'run_lighthouse', label: 'Lighthouse' },
                  { key: 'run_ai_summary', label: 'IA (Claude)' },
                  { key: 'check_traffic', label: 'Tráfego/APIs' },
                ].map(({ key, label }) => (
                  <label key={key} className="flex items-center gap-2 text-sm text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={options[key as keyof typeof options] as boolean}
                      onChange={e => setOptions(o => ({ ...o, [key]: e.target.checked }))}
                      className="w-4 h-4 rounded border-slate-600 bg-slate-800 text-blue-600 focus:ring-blue-500/30"
                    />
                    {label}
                  </label>
                ))}
              </div>
            )}
          </div>
        </form>

        {createMutation.isError && (
          <p className="mt-2 text-sm text-red-400 text-center">
            {(createMutation.error as Error).message}
          </p>
        )}
      </div>

      {/* Audit list */}
      <div className="max-w-4xl mx-auto space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wide">
            Auditorias recentes
          </h2>
          {data && <span className="text-xs text-slate-500">{data.total} no total</span>}
        </div>

        {isLoading && (
          <div className="flex items-center justify-center py-12 text-slate-500">
            <Loader2 size={20} className="animate-spin mr-2" />
            Carregando...
          </div>
        )}

        {data?.items.length === 0 && !isLoading && (
          <div className="text-center py-12 text-slate-500">
            <Search size={32} className="mx-auto mb-3 opacity-40" />
            <p className="text-sm">Nenhuma auditoria encontrada.</p>
            <p className="text-xs mt-1">Digite uma URL acima para começar.</p>
          </div>
        )}

        {data?.items.map(audit => (
          <AuditRow
            key={audit.id}
            audit={audit}
            onDelete={(id) => deleteMutation.mutate(id)}
            onClick={handleAuditClick}
          />
        ))}
      </div>
    </div>
  )
}
