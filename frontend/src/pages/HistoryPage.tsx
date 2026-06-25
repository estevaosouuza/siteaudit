import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { Search, Loader2 } from 'lucide-react'
import { format } from 'date-fns'
import { ptBR } from 'date-fns/locale'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from 'recharts'
import { getDomainHistory, listAudits } from '../api/client'

function getScoreColor(score: number | null): string {
  if (score == null) return '#475569'
  if (score >= 90) return '#34d399'
  if (score >= 70) return '#fbbf24'
  if (score >= 50) return '#fb923c'
  return '#f87171'
}

export function HistoryPage() {
  const navigate = useNavigate()
  const [domain, setDomain] = useState('')
  const [activeDomain, setActiveDomain] = useState('')

  const { data: audits } = useQuery({
    queryKey: ['audits'],
    queryFn: () => listAudits({ per_page: 100 }),
  })

  const domains = [...new Set(audits?.items.map(a => a.domain) ?? [])].sort()

  const { data: history, isLoading } = useQuery({
    queryKey: ['history', activeDomain],
    queryFn: () => getDomainHistory(activeDomain),
    enabled: !!activeDomain,
  })

  function handleSearch(e: React.FormEvent) {
    e.preventDefault()
    if (domain.trim()) setActiveDomain(domain.trim())
  }

  const chartData = history?.slice().reverse().map(h => ({
    date: format(new Date(h.created_at), 'dd/MM', { locale: ptBR }),
    overall: h.scores.overall != null ? Math.round(h.scores.overall) : null,
    seo: h.scores.seo != null ? Math.round(h.scores.seo) : null,
    performance: h.scores.performance != null ? Math.round(h.scores.performance) : null,
    security: h.scores.security != null ? Math.round(h.scores.security) : null,
    audit_id: h.audit_id,
  })) ?? []

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-100 mb-1">Histórico</h1>
        <p className="text-sm text-slate-500">Acompanhe a evolução das auditorias por domínio</p>
      </div>

      {/* Domain search */}
      <form onSubmit={handleSearch} className="flex gap-2 max-w-lg">
        <div className="relative flex-1">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500" />
          <input
            type="text"
            value={domain}
            onChange={e => setDomain(e.target.value)}
            placeholder="exemplo.com.br"
            list="domains-list"
            className="w-full pl-8 pr-3 py-2.5 bg-slate-900 border border-slate-700 rounded-xl text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
          <datalist id="domains-list">
            {domains.map(d => <option key={d} value={d} />)}
          </datalist>
        </div>
        <button
          type="submit"
          className="px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-sm font-semibold rounded-xl transition-colors"
        >
          Buscar
        </button>
      </form>

      {/* Domain list shortcuts */}
      {domains.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {domains.map(d => (
            <button
              key={d}
              onClick={() => { setDomain(d); setActiveDomain(d) }}
              className={`px-3 py-1 rounded-full text-xs transition-colors ${
                activeDomain === d
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
              }`}
            >
              {d}
            </button>
          ))}
        </div>
      )}

      {isLoading && (
        <div className="flex items-center justify-center py-12 text-slate-500">
          <Loader2 size={20} className="animate-spin mr-2" />
          Carregando histórico...
        </div>
      )}

      {history && history.length > 0 && (
        <div className="space-y-6">
          <h2 className="text-lg font-semibold text-slate-200">{activeDomain}</h2>

          {/* Evolution chart */}
          {chartData.length > 1 && (
            <div className="card p-5">
              <h3 className="text-sm font-semibold text-slate-300 mb-4">Evolução dos Scores</h3>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={chartData}>
                  <CartesianGrid stroke="#1e293b" strokeDasharray="3 3" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }}
                    cursor={{ stroke: '#334155' }}
                  />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line type="monotone" dataKey="overall" name="Geral" stroke="#3b82f6" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="seo" name="SEO" stroke="#8b5cf6" strokeWidth={1.5} dot={false} />
                  <Line type="monotone" dataKey="performance" name="Perf." stroke="#f59e0b" strokeWidth={1.5} dot={false} />
                  <Line type="monotone" dataKey="security" name="Seg." stroke="#10b981" strokeWidth={1.5} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          )}

          {/* History table */}
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-800 text-xs text-slate-500 uppercase tracking-wide">
                    <th className="text-left px-4 py-3">Data</th>
                    <th className="text-right px-4 py-3">Geral</th>
                    <th className="text-right px-4 py-3">SEO</th>
                    <th className="text-right px-4 py-3">Perf.</th>
                    <th className="text-right px-4 py-3">Seg.</th>
                    <th className="text-right px-4 py-3">Problemas</th>
                    <th className="text-right px-4 py-3">Críticos</th>
                    <th className="px-4 py-3"></th>
                  </tr>
                </thead>
                <tbody>
                  {history.map((h, i) => {
                    const delta = h.delta?.overall
                    return (
                      <tr
                        key={h.id}
                        className="border-b border-slate-800/50 hover:bg-slate-800/30 transition-colors cursor-pointer"
                        onClick={() => navigate(`/audit/${h.audit_id}`)}
                      >
                        <td className="px-4 py-3 text-slate-300">
                          {format(new Date(h.created_at), "dd/MM/yyyy HH:mm", { locale: ptBR })}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div className="flex items-center justify-end gap-1.5">
                            <span className="font-bold" style={{ color: getScoreColor(h.scores.overall ?? null) }}>
                              {h.scores.overall != null ? Math.round(h.scores.overall) : '—'}
                            </span>
                            {i > 0 && delta != null && (
                              <span className={`text-xs ${delta > 0 ? 'text-emerald-400' : delta < 0 ? 'text-red-400' : 'text-slate-500'}`}>
                                {delta > 0 ? '+' : ''}{delta}
                              </span>
                            )}
                          </div>
                        </td>
                        <td className="px-4 py-3 text-right text-slate-400">
                          {h.scores.seo != null ? Math.round(h.scores.seo) : '—'}
                        </td>
                        <td className="px-4 py-3 text-right text-slate-400">
                          {h.scores.performance != null ? Math.round(h.scores.performance) : '—'}
                        </td>
                        <td className="px-4 py-3 text-right text-slate-400">
                          {h.scores.security != null ? Math.round(h.scores.security) : '—'}
                        </td>
                        <td className="px-4 py-3 text-right text-slate-400">{h.total_issues ?? '—'}</td>
                        <td className="px-4 py-3 text-right">
                          {h.issues_critical != null && h.issues_critical > 0 ? (
                            <span className="text-red-400 font-semibold">{h.issues_critical}</span>
                          ) : <span className="text-slate-600">0</span>}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <span className="text-xs text-blue-400 hover:underline">Ver →</span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {activeDomain && history?.length === 0 && !isLoading && (
        <div className="text-center py-12 text-slate-500">
          <p className="text-sm">Nenhum histórico encontrado para <strong className="text-slate-400">{activeDomain}</strong>.</p>
        </div>
      )}
    </div>
  )
}
