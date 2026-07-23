import { useState, useEffect, useRef } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import {
  ArrowLeft, Download, Shield, Zap, Search, Eye,
  Code, FileCode, Cpu, ChevronRight,
  AlertTriangle, CheckCircle, Info, Loader2, Upload, Activity,
} from 'lucide-react'
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, Tooltip, Cell,
} from 'recharts'
import { getAudit, getExportUrl, uploadUptimeCSV } from '../api/client'
import { ScoreRing } from '../components/ui/ScoreRing'
import { ScoreBar } from '../components/ui/ScoreBar'
import { StatCard } from '../components/ui/StatCard'
import type { AuditDetail, Severity } from '../types/audit'


const SCORE_CATEGORIES = [
  { key: 'seo', label: 'SEO', icon: <Search size={14} /> },
  { key: 'performance', label: 'Performance', icon: <Zap size={14} /> },
  { key: 'security', label: 'Segurança', icon: <Shield size={14} /> },
  { key: 'accessibility', label: 'Acessibilidade', icon: <Eye size={14} /> },
  { key: 'html', label: 'HTML', icon: <Code size={14} /> },
  { key: 'css', label: 'CSS', icon: <FileCode size={14} /> },
  { key: 'javascript', label: 'JavaScript', icon: <Cpu size={14} /> },
  { key: 'best_practices', label: 'Boas Práticas', icon: <CheckCircle size={14} /> },
]

const EXPORT_FORMATS = [
  { id: 'pdf', label: 'PDF Executivo' },
  { id: 'docx', label: 'Word (DOCX)' },
  { id: 'xlsx', label: 'Excel (XLSX)' },
  { id: 'html', label: 'HTML' },
  { id: 'json', label: 'JSON' },
  { id: 'csv', label: 'CSV' },
  { id: 'markdown', label: 'Markdown' },
]

type Tab = 'overview' | 'uptime' | 'seo' | 'performance' | 'security' | 'accessibility' | 'technologies' | 'ai'

function SeverityCount({ count, severity, label }: { count: number | null; severity: Severity; label: string }) {
  if (!count) return null
  const colors: Record<Severity, string> = {
    critical: '#ef4444', high: '#f97316', medium: '#fbbf24', low: '#22c55e', info: '#60a5fa',
  }
  return (
    <div className="flex items-center gap-1.5">
      <span className="text-xl font-bold" style={{ color: colors[severity] }}>{count}</span>
      <span className="text-xs text-slate-500">{label}</span>
    </div>
  )
}

export function AuditPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const auditId = Number(id)
  const [tab, setTab] = useState<Tab>('overview')
  const [showExport, setShowExport] = useState(false)

  const { data: audit, isLoading, error } = useQuery({
    queryKey: ['audit', auditId],
    queryFn: () => getAudit(auditId),
    enabled: !!auditId,
    refetchInterval: (query) => {
      const s = query.state.data?.status
      return s === 'running' || s === 'pending' ? 3000 : false
    },
  })

  useEffect(() => {
    if (audit?.status === 'pending' || audit?.status === 'running') {
      navigate(`/progress/${auditId}`, { replace: true })
    }
  }, [audit?.status, navigate, auditId])

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Loader2 size={32} className="animate-spin text-blue-400" />
      </div>
    )
  }

  if (error || !audit) {
    return (
      <div className="text-center py-20 text-slate-400">
        <AlertTriangle size={40} className="mx-auto mb-3 opacity-50" />
        <p>Auditoria não encontrada.</p>
        <button onClick={() => navigate('/')} className="mt-4 text-blue-400 hover:underline text-sm">
          Voltar ao início
        </button>
      </div>
    )
  }

  if (audit.status === 'failed') {
    return (
      <div className="text-center py-20 text-slate-400">
        <AlertTriangle size={40} className="mx-auto mb-3 text-red-400" />
        <p className="text-slate-200 font-semibold">Auditoria falhou</p>
        <p className="text-sm mt-1">{audit.domain}</p>
        <button onClick={() => navigate('/')} className="mt-4 text-blue-400 hover:underline text-sm">
          Voltar ao início
        </button>
      </div>
    )
  }

  const radarData = SCORE_CATEGORIES
    .filter(c => audit.scores[c.key as keyof typeof audit.scores] != null)
    .map(c => ({
      subject: c.label,
      score: Math.round(audit.scores[c.key as keyof typeof audit.scores] ?? 0),
    }))

  const barData = [
    { name: 'Críticos', value: audit.issues_critical ?? 0, color: '#ef4444' },
    { name: 'Altos', value: audit.issues_high ?? 0, color: '#f97316' },
    { name: 'Médios', value: audit.issues_medium ?? 0, color: '#fbbf24' },
    { name: 'Baixos', value: audit.issues_low ?? 0, color: '#22c55e' },
  ].filter(d => d.value > 0)

  const TABS: { id: Tab; label: string; dot?: boolean }[] = [
    { id: 'overview', label: 'Visão Geral' },
    { id: 'uptime', label: '📡 Disponibilidade', dot: !audit.uptime_result },
    { id: 'seo', label: 'SEO' },
    { id: 'performance', label: 'Performance' },
    { id: 'security', label: 'Segurança' },
    { id: 'accessibility', label: 'Acessibilidade' },
    { id: 'technologies', label: 'Tecnologias' },
    ...(audit.ai_summary?.available ? [{ id: 'ai' as Tab, label: '✨ IA' }] : []),
  ]

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-start gap-4">
        <button onClick={() => navigate('/')} className="p-2 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 mt-0.5">
          <ArrowLeft size={18} />
        </button>
        <div className="flex-1 min-w-0">
          <h1 className="text-xl font-bold text-slate-100 truncate">{audit.domain}</h1>
          <a href={audit.url} target="_blank" rel="noopener noreferrer"
            className="text-sm text-slate-500 hover:text-blue-400 truncate flex items-center gap-1">
            {audit.url}
            <ChevronRight size={12} />
          </a>
        </div>
        <div className="flex items-center gap-2 shrink-0">
          <Link
            to={`/audit/${auditId}/issues`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-sm rounded-lg transition-colors"
          >
            <AlertTriangle size={14} />
            {audit.total_issues} problemas
          </Link>
          <div className="relative">
            <button
              onClick={() => audit.status === 'completed' && setShowExport(!showExport)}
              disabled={audit.status !== 'completed'}
              title={audit.status !== 'completed' ? 'Aguarde a auditoria concluir' : 'Exportar relatório'}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-sm rounded-lg transition-colors disabled:opacity-40 disabled:cursor-not-allowed disabled:hover:bg-blue-600"
            >
              <Download size={14} />
              Exportar
            </button>
            {showExport && (
              <div className="absolute right-0 top-full mt-1 bg-slate-900 border border-slate-700 rounded-xl shadow-xl z-10 overflow-hidden min-w-36">
                {EXPORT_FORMATS.map(f => (
                  <a
                    key={f.id}
                    href={getExportUrl(auditId, f.id)}
                    download
                    onClick={() => setShowExport(false)}
                    className="block px-4 py-2 text-sm text-slate-300 hover:bg-slate-800 hover:text-white transition-colors"
                  >
                    {f.label}
                  </a>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Score hero */}
      <div className="card p-6">
        <div className="flex flex-col lg:flex-row items-center gap-8">
          {/* Overall ring */}
          <div className="shrink-0">
            <ScoreRing score={audit.scores.overall} size={120} strokeWidth={10} label="Score Geral" />
          </div>

          {/* Category bars */}
          <div className="flex-1 w-full space-y-1">
            {SCORE_CATEGORIES.map(cat => (
              <ScoreBar
                key={cat.key}
                label={cat.label}
                score={audit.scores[cat.key as keyof typeof audit.scores] ?? null}
                icon={cat.icon}
                onClick={() => setTab(cat.key as Tab)}
              />
            ))}
          </div>

          {/* Radar */}
          <div className="shrink-0 hidden xl:block">
            <ResponsiveContainer width={200} height={160}>
              <RadarChart data={radarData}>
                <PolarGrid stroke="#1e293b" />
                <PolarAngleAxis dataKey="subject" tick={{ fontSize: 9, fill: '#64748b' }} />
                <Radar dataKey="score" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.15} strokeWidth={1.5} />
              </RadarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Stats row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <StatCard label="Páginas" value={audit.total_pages} />
        <StatCard label="Problemas" value={audit.total_issues} />
        <StatCard
          label="Duração"
          value={audit.duration_seconds != null ? `${Math.round(audit.duration_seconds)}s` : '—'}
        />
        <div className="card p-4">
          <p className="text-xs text-slate-500 font-medium uppercase tracking-wide mb-2">Por severidade</p>
          <div className="flex flex-wrap gap-x-3 gap-y-1">
            <SeverityCount count={audit.issues_critical} severity="critical" label="críticos" />
            <SeverityCount count={audit.issues_high} severity="high" label="altos" />
            <SeverityCount count={audit.issues_medium} severity="medium" label="médios" />
            <SeverityCount count={audit.issues_low} severity="low" label="baixos" />
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="border-b border-slate-800 overflow-x-auto">
        <div className="flex gap-1 pb-0 min-w-max">
          {TABS.map(t => (
            <button
              key={t.id}
              onClick={() => setTab(t.id)}
              className={`relative px-4 py-2.5 text-sm font-medium transition-colors border-b-2 -mb-px ${
                tab === t.id
                  ? 'text-blue-400 border-blue-500'
                  : 'text-slate-500 border-transparent hover:text-slate-300'
              }`}
            >
              {t.label}
              {t.dot && (
                <span className="absolute top-1.5 right-1 w-1.5 h-1.5 rounded-full bg-amber-400" title="Dados não carregados" />
              )}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div>
        {tab === 'overview' && <OverviewTab audit={audit} barData={barData} auditId={auditId} />}
        {tab === 'uptime' && <UptimeTab data={audit.uptime_result} auditId={auditId} />}
        {tab === 'seo' && <SEOTab data={audit.seo_result} />}
        {tab === 'performance' && <PerformanceTab data={audit.performance_result} />}
        {tab === 'security' && <SecurityTab data={audit.security_result} />}
        {tab === 'accessibility' && <AccessibilityTab data={audit.accessibility_result} />}
        {tab === 'technologies' && <TechTab data={audit.technologies_result} />}
        {tab === 'ai' && <AITab data={audit.ai_summary} />}
      </div>
    </div>
  )
}

// ── Sub-tabs ────────────────────────────────────────────────────────────────

// ── Uptime Tab ───────────────────────────────────────────────────────────────

interface UptimeDurationStats {
  avg_seconds: number
  median_seconds: number
  p95_seconds: number
  min_seconds: number
  max_seconds: number
  total_seconds: number
}

interface UptimeData {
  total_incidents: number
  date_range: { start: string; end: string; days: number }
  causes: Record<string, number>
  duration_stats: UptimeDurationStats
  peak_days: { date: string; count: number }[]
  peak_hours: { hour: number; label: string; count: number }[]
  monitors: { name: string; url: string }[]
  uptime_pct: number
}

function fmtSeconds(s: number): string {
  if (s < 60) return `${s}s`
  if (s < 3600) return `${(s / 60).toFixed(1)} min`
  return `${(s / 3600).toFixed(1)}h`
}

function UptimeStatCard({ label, value, sub, color }: { label: string; value: string; sub?: string; color?: string }) {
  return (
    <div className="card p-4">
      <p className="text-xs text-slate-500 font-medium uppercase tracking-wide mb-1">{label}</p>
      <p className="text-2xl font-bold" style={{ color: color ?? '#e2e8f0' }}>{value}</p>
      {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
    </div>
  )
}

function UptimeTab({ data, auditId }: { data: Record<string, unknown> | null; auditId: number }) {
  const qc = useQueryClient()
  const fileRef = useRef<HTMLInputElement>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [dragging, setDragging] = useState(false)

  async function handleFile(file: File) {
    if (!file.name.toLowerCase().endsWith('.csv')) {
      setUploadError('Apenas arquivos .csv são aceitos.')
      return
    }
    setUploading(true)
    setUploadError(null)
    try {
      await uploadUptimeCSV(auditId, file)
      qc.invalidateQueries({ queryKey: ['audit', auditId] })
    } catch (e: unknown) {
      setUploadError(e instanceof Error ? e.message : 'Erro ao processar o arquivo.')
    } finally {
      setUploading(false)
    }
  }

  if (!data) {
    return (
      <div className="space-y-4">
        <div className="card p-8 text-center">
          <Activity size={40} className="mx-auto mb-4 text-slate-600" />
          <h3 className="text-base font-semibold text-slate-300 mb-2">Dados de Disponibilidade (UptimeRobot)</h3>
          <p className="text-sm text-slate-500 mb-6 max-w-md mx-auto">
            Importe o CSV de incidentes exportado do UptimeRobot para visualizar métricas de uptime, padrões de queda e análise no relatório PDF.
          </p>
          <div
            className={`border-2 border-dashed rounded-xl p-8 transition-colors cursor-pointer ${
              dragging ? 'border-blue-500 bg-blue-500/5' : 'border-slate-700 hover:border-slate-500'
            }`}
            onClick={() => fileRef.current?.click()}
            onDragOver={e => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={e => {
              e.preventDefault()
              setDragging(false)
              const f = e.dataTransfer.files[0]
              if (f) handleFile(f)
            }}
          >
            {uploading ? (
              <div className="flex flex-col items-center gap-2 text-blue-400">
                <Loader2 size={28} className="animate-spin" />
                <p className="text-sm">Processando CSV...</p>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-2 text-slate-500">
                <Upload size={28} />
                <p className="text-sm font-medium text-slate-300">Arraste o arquivo CSV aqui</p>
                <p className="text-xs">ou clique para selecionar</p>
                <p className="text-xs text-slate-600 mt-2">Formato: export do UptimeRobot (.csv)</p>
              </div>
            )}
          </div>
          <input ref={fileRef} type="file" accept=".csv" className="hidden" onChange={e => {
            const f = e.target.files?.[0]
            if (f) handleFile(f)
            e.target.value = ''
          }} />
          {uploadError && (
            <p className="mt-3 text-sm text-red-400">{uploadError}</p>
          )}
        </div>
        <div className="card p-4">
          <p className="text-xs text-slate-500 font-semibold uppercase tracking-wide mb-2">Como exportar do UptimeRobot</p>
          <ol className="text-sm text-slate-400 space-y-1 list-decimal list-inside">
            <li>Acesse seu painel no UptimeRobot</li>
            <li>Vá em <span className="text-slate-300">Logs → My Logs</span></li>
            <li>Selecione o período desejado</li>
            <li>Clique em <span className="text-slate-300">Export → CSV</span></li>
          </ol>
        </div>
      </div>
    )
  }

  const u = data as unknown as UptimeData
  const uptimeColor = u.uptime_pct >= 99.5 ? '#34d399' : u.uptime_pct >= 95 ? '#fbbf24' : '#f87171'
  const topCauses = Object.entries(u.causes).sort(([, a], [, b]) => b - a)

  return (
    <div className="space-y-6">
      {/* Key metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <UptimeStatCard
          label="Uptime"
          value={`${u.uptime_pct.toFixed(3)}%`}
          sub={`${u.date_range.days} dias monitorados`}
          color={uptimeColor}
        />
        <UptimeStatCard
          label="Total de incidentes"
          value={String(u.total_incidents)}
          sub={`${u.date_range.start} – ${u.date_range.end}`}
        />
        <UptimeStatCard
          label="Tempo total em queda"
          value={fmtSeconds(u.duration_stats.total_seconds)}
          sub={`${u.duration_stats.total_seconds.toLocaleString()} segundos`}
        />
        <UptimeStatCard
          label="Duração média"
          value={fmtSeconds(Math.round(u.duration_stats.avg_seconds))}
          sub={`Mediana: ${fmtSeconds(Math.round(u.duration_stats.median_seconds))}`}
        />
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* Causes breakdown */}
        {topCauses.length > 0 && (
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Causas dos Incidentes</h3>
            <div className="space-y-2">
              {topCauses.map(([cause, count]) => {
                const pct = (count / u.total_incidents) * 100
                return (
                  <div key={cause}>
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">{cause}</span>
                      <span className="text-slate-500">{count} ({pct.toFixed(1)}%)</span>
                    </div>
                    <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-blue-500 rounded-full" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )}

        {/* Duration stats */}
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Duração dos Incidentes</h3>
          <div className="space-y-2">
            {[
              { label: 'Menor incidente', value: fmtSeconds(u.duration_stats.min_seconds) },
              { label: 'Duração mediana', value: fmtSeconds(Math.round(u.duration_stats.median_seconds)) },
              { label: 'Duração média', value: fmtSeconds(Math.round(u.duration_stats.avg_seconds)) },
              { label: 'Percentil 95 (p95)', value: fmtSeconds(Math.round(u.duration_stats.p95_seconds)) },
              { label: 'Maior incidente', value: fmtSeconds(u.duration_stats.max_seconds), color: '#f87171' },
            ].map(row => (
              <div key={row.label} className="flex justify-between items-center py-1.5 border-b border-slate-800 last:border-0">
                <span className="text-xs text-slate-400">{row.label}</span>
                <span className="text-sm font-semibold" style={{ color: row.color ?? '#e2e8f0' }}>{row.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Peak days */}
        {u.peak_days.length > 0 && (
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Dias com Mais Incidentes</h3>
            <div className="space-y-2">
              {u.peak_days.map((d, i) => (
                <div key={d.date} className="flex items-center gap-3">
                  <span className="text-xs text-slate-600 w-4">{i + 1}.</span>
                  <div className="flex-1">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">{d.date}</span>
                      <span className="text-slate-500">{d.count} incidentes</span>
                    </div>
                    <div className="h-1 bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-orange-500 rounded-full"
                        style={{ width: `${(d.count / u.peak_days[0].count) * 100}%` }} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Peak hours */}
        {u.peak_hours.length > 0 && (
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-slate-300 mb-4">Horários de Pico (UTC)</h3>
            <div className="space-y-2">
              {u.peak_hours.map((h, i) => (
                <div key={h.hour} className="flex items-center gap-3">
                  <span className="text-xs text-slate-600 w-4">{i + 1}.</span>
                  <div className="flex-1">
                    <div className="flex justify-between text-xs mb-1">
                      <span className="text-slate-300">{h.label}</span>
                      <span className="text-slate-500">{h.count} incidentes</span>
                    </div>
                    <div className="h-1 bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-amber-500 rounded-full"
                        style={{ width: `${(h.count / u.peak_hours[0].count) * 100}%` }} />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Monitors + re-upload */}
      <div className="flex flex-col sm:flex-row gap-4">
        {u.monitors.length > 0 && (
          <div className="card p-4 flex-1">
            <p className="text-xs text-slate-500 font-semibold uppercase tracking-wide mb-2">Monitor(es)</p>
            {u.monitors.map(m => (
              <div key={m.url} className="text-sm text-slate-300">
                <span className="font-medium">{m.name}</span>
                <span className="text-slate-500 ml-2 text-xs">{m.url}</span>
              </div>
            ))}
          </div>
        )}
        <div className="card p-4 flex items-center gap-3">
          <button
            onClick={() => fileRef.current?.click()}
            className="flex items-center gap-2 px-4 py-2 text-sm bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg transition-colors"
          >
            <Upload size={14} />
            Substituir CSV
          </button>
          <input ref={fileRef} type="file" accept=".csv" className="hidden" onChange={e => {
            const f = e.target.files?.[0]
            if (f) handleFile(f)
            e.target.value = ''
          }} />
          {uploading && <Loader2 size={16} className="animate-spin text-blue-400" />}
          {uploadError && <p className="text-xs text-red-400">{uploadError}</p>}
        </div>
      </div>
    </div>
  )
}

function OverviewTab({ audit, barData, auditId }: { audit: AuditDetail; barData: { name: string; value: number; color: string }[]; auditId: number }) {
  return (
    <div className="grid lg:grid-cols-2 gap-6">
      {/* Issues distribution chart */}
      {barData.length > 0 && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Distribuição de Problemas</h3>
          <ResponsiveContainer width="100%" height={160}>
            <BarChart data={barData} barCategoryGap="30%">
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8, fontSize: 12 }}
                cursor={{ fill: '#1e293b' }}
              />
              <Bar dataKey="value" radius={[4, 4, 0, 0]}>
                {barData.map((entry, i) => <Cell key={i} fill={entry.color} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Crawler summary */}
      {audit.crawler_result && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-4">Rastreamento</h3>
          <div className="grid grid-cols-2 gap-3">
            {[
              { label: 'Páginas', value: audit.crawler_result.total_pages },
              { label: 'Links quebrados', value: audit.crawler_result.broken_urls_count, color: '#f87171' },
              { label: 'Links externos', value: audit.crawler_result.external_links_count },
              { label: 'Páginas órfãs', value: audit.crawler_result.orphan_pages_count, color: '#fbbf24' },
              { label: 'Redirecionamentos', value: audit.crawler_result.redirect_chains_count },
              { label: 'Sitemap', value: audit.crawler_result.sitemap_urls_found ? 'Encontrado' : 'Não encontrado', color: audit.crawler_result.sitemap_urls_found ? '#34d399' : '#f87171' },
            ].map(item => (
              <div key={item.label} className="bg-slate-800/50 rounded-lg p-3">
                <p className="text-xs text-slate-500">{item.label}</p>
                <p className="text-lg font-bold mt-0.5" style={{ color: item.color ?? '#e2e8f0' }}>
                  {String(item.value ?? '—')}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Quick links */}
      <div className="card p-5 lg:col-span-2">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">Ações rápidas</h3>
        <div className="flex flex-wrap gap-2">
          <Link
            to={`/audit/${auditId}/issues?severity=critical`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-red-950/30 border border-red-800/30 text-red-400 text-sm rounded-lg hover:bg-red-950/50 transition-colors"
          >
            <AlertTriangle size={13} />
            Ver críticos
          </Link>
          <Link
            to={`/audit/${auditId}/issues?category=seo`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 text-slate-300 text-sm rounded-lg hover:bg-slate-700 transition-colors"
          >
            <Search size={13} />
            Problemas de SEO
          </Link>
          <Link
            to={`/audit/${auditId}/issues?category=security`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 text-slate-300 text-sm rounded-lg hover:bg-slate-700 transition-colors"
          >
            <Shield size={13} />
            Problemas de Segurança
          </Link>
          <Link
            to={`/audit/${auditId}/issues?category=performance`}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 text-slate-300 text-sm rounded-lg hover:bg-slate-700 transition-colors"
          >
            <Zap size={13} />
            Problemas de Performance
          </Link>
        </div>
      </div>
    </div>
  )
}

function Check({ ok, label, detail }: { ok: boolean; label: string; detail?: string }) {
  return (
    <div className="flex items-start gap-2 py-1.5">
      <span className={`mt-0.5 shrink-0 text-base ${ok ? 'text-emerald-400' : 'text-red-400'}`}>{ok ? '✓' : '✗'}</span>
      <div>
        <span className={`text-sm ${ok ? 'text-slate-300' : 'text-slate-300'}`}>{label}</span>
        {detail && <p className="text-xs text-slate-500 mt-0.5 break-all">{detail}</p>}
      </div>
    </div>
  )
}

function SEOTab({ data }: { data: Record<string, unknown> | null }) {
  if (!data) return <p className="text-sm text-slate-500 py-4">Módulo SEO não executado.</p>

  const hp = data.homepage as Record<string, any> ?? {}
  const title = hp.title as Record<string, any> ?? {}
  const desc = hp.description as Record<string, any> ?? {}
  const canonical = hp.canonical as Record<string, any> ?? {}
  const headings = hp.headings as Record<string, any> ?? {}
  const og = hp.open_graph as Record<string, any> ?? {}
  const tw = hp.twitter_card as Record<string, any> ?? {}
  const schema = hp.schema_org as Record<string, any> ?? {}
  const content = hp.content as Record<string, any> ?? {}
  const images = hp.images as Record<string, any> ?? {}
  const sitemap = data.sitemap as Record<string, any> ?? {}
  const robots = data.robots as Record<string, any> ?? {}

  function titleStatus() {
    if (title.missing) return { color: 'text-red-400', text: 'Ausente', bg: 'bg-red-950/30 border-red-800/30' }
    if (title.too_short) return { color: 'text-amber-400', text: 'Muito curto', bg: 'bg-amber-950/30 border-amber-800/30' }
    if (title.too_long) return { color: 'text-amber-400', text: 'Muito longo', bg: 'bg-amber-950/30 border-amber-800/30' }
    return { color: 'text-emerald-400', text: 'Ótimo', bg: 'bg-emerald-950/30 border-emerald-800/30' }
  }

  function descStatus() {
    if (desc.missing) return { color: 'text-red-400', text: 'Ausente', bg: 'bg-red-950/30 border-red-800/30' }
    if (desc.too_short) return { color: 'text-amber-400', text: 'Muito curto', bg: 'bg-amber-950/30 border-amber-800/30' }
    if (desc.too_long) return { color: 'text-amber-400', text: 'Muito longo', bg: 'bg-amber-950/30 border-amber-800/30' }
    return { color: 'text-emerald-400', text: 'Ótimo', bg: 'bg-emerald-950/30 border-emerald-800/30' }
  }

  const ts = titleStatus()
  const ds = descStatus()

  return (
    <div className="space-y-4">
      {/* Title + Meta */}
      <div className="grid sm:grid-cols-2 gap-4">
        <div className={`card p-4 border ${ts.bg}`}>
          <div className="flex items-center justify-between mb-2">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Title Tag</p>
            <span className={`text-xs font-bold ${ts.color}`}>{ts.text} · {title.length ?? 0} chars</span>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed break-words">{title.value || <span className="italic text-slate-600">Não encontrado</span>}</p>
          <div className="mt-2 h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div className={`h-full rounded-full transition-all ${title.optimal ? 'bg-emerald-500' : title.too_long ? 'bg-red-500' : 'bg-amber-500'}`}
              style={{ width: `${Math.min(((title.length ?? 0) / 70) * 100, 100)}%` }} />
          </div>
          <div className="flex justify-between text-xs text-slate-600 mt-1"><span>0</span><span>30</span><span>70</span></div>
        </div>

        <div className={`card p-4 border ${ds.bg}`}>
          <div className="flex items-center justify-between mb-2">
            <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">Meta Description</p>
            <span className={`text-xs font-bold ${ds.color}`}>{ds.text} · {desc.length ?? 0} chars</span>
          </div>
          <p className="text-sm text-slate-200 leading-relaxed break-words">{desc.value || <span className="italic text-slate-600">Não encontrada</span>}</p>
          <div className="mt-2 h-1.5 bg-slate-800 rounded-full overflow-hidden">
            <div className={`h-full rounded-full transition-all ${desc.optimal ? 'bg-emerald-500' : desc.too_long ? 'bg-red-500' : 'bg-amber-500'}`}
              style={{ width: `${Math.min(((desc.length ?? 0) / 160) * 100, 100)}%` }} />
          </div>
          <div className="flex justify-between text-xs text-slate-600 mt-1"><span>0</span><span>70</span><span>160</span></div>
        </div>
      </div>

      {/* Checklist + Content */}
      <div className="grid sm:grid-cols-2 gap-4">
        <div className="card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">Elementos Técnicos</h3>
          <Check ok={!canonical.missing && canonical.present !== false} label="Canonical tag" detail={canonical.url || undefined} />
          <Check ok={!!hp.language && !hp.language?.missing} label="Atributo lang" detail={hp.language?.value} />
          <Check ok={!!hp.viewport?.present} label="Viewport meta tag" />
          <Check ok={!!hp.charset?.present} label="Charset declarado" />
          <Check ok={!robots?.blocks_googlebot} label="Googlebot permitido" />
          <Check ok={!!sitemap?.found} label="Sitemap XML" detail={sitemap?.found ? `${sitemap.pages_count ?? 0} URLs indexadas` : undefined} />
          <Check ok={!!robots?.found} label="Robots.txt" />
        </div>

        <div className="card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">Social & Structured Data</h3>
          <Check ok={!!og?.present} label="Open Graph tags" detail={og?.og_image ? 'Imagem OG configurada' : undefined} />
          <Check ok={!!tw?.present} label="Twitter Card" />
          <Check ok={!!schema?.present} label="Schema.org (JSON-LD)" detail={schema?.types?.join(', ') || undefined} />
          {content.word_count != null && (
            <div className="mt-3 pt-3 border-t border-slate-800">
              <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">Conteúdo</h3>
              <div className="grid grid-cols-2 gap-2">
                <div><p className="text-xs text-slate-500">Palavras</p><p className="text-lg font-bold text-slate-200">{content.word_count}</p></div>
                <div><p className="text-xs text-slate-500">Leitura</p><p className="text-lg font-bold text-slate-200">{content.reading_time_minutes} min</p></div>
                <div><p className="text-xs text-slate-500">Imagens sem ALT</p><p className={`text-lg font-bold ${(images.without_alt ?? 0) > 0 ? 'text-red-400' : 'text-emerald-400'}`}>{images.without_alt ?? 0}</p></div>
                <div><p className="text-xs text-slate-500">Total imagens</p><p className="text-lg font-bold text-slate-200">{images.total ?? 0}</p></div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Headings */}
      {headings && (
        <div className="card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">Estrutura de Headings</h3>
          <div className="flex gap-3 flex-wrap mb-3">
            {(['h1','h2','h3','h4','h5','h6'] as const).map(h => {
              const hdata = headings[h] as Record<string, any>
              const count = hdata?.count ?? 0
              return (
                <div key={h} className={`text-center px-3 py-2 rounded-lg ${count === 0 ? 'bg-slate-800/40 text-slate-600' : 'bg-slate-800 text-slate-200'}`}>
                  <p className="text-xs font-mono font-bold">{h.toUpperCase()}</p>
                  <p className="text-xl font-bold">{count}</p>
                </div>
              )
            })}
          </div>
          {headings.h1?.texts?.slice(0, 3).map((t: string, i: number) => (
            <p key={i} className="text-sm text-slate-300 bg-slate-800/50 px-3 py-1.5 rounded mb-1 truncate">
              <span className="text-xs font-mono text-purple-400 mr-2">H1</span>{t}
            </p>
          ))}
          {headings.h2?.texts?.slice(0, 3).map((t: string, i: number) => (
            <p key={i} className="text-sm text-slate-400 bg-slate-800/30 px-3 py-1 rounded mb-1 ml-3 truncate">
              <span className="text-xs font-mono text-blue-400 mr-2">H2</span>{t}
            </p>
          ))}
        </div>
      )}
    </div>
  )
}

function AccessibilityTab({ data }: { data: Record<string, unknown> | null }) {
  if (!data) return <p className="text-sm text-slate-500 py-4">Módulo Acessibilidade não executado.</p>

  const headingStructure = data.heading_structure as Array<{ level: number; text: string }> ?? []
  const ariaIssues = data.aria_issues as string[] ?? []

  const counters = [
    { label: 'Imagens sem ALT', value: data.images_no_alt as number ?? 0, icon: '🖼️', bad: true },
    { label: 'Inputs sem label', value: data.inputs_no_label as number ?? 0, icon: '📝', bad: true },
    { label: 'Botões sem texto', value: data.buttons_no_text as number ?? 0, icon: '🔘', bad: true },
    { label: 'Links sem texto', value: data.links_no_text as number ?? 0, icon: '🔗', bad: true },
    { label: 'Tabindex positivo', value: data.positive_tabindex_count as number ?? 0, icon: '⌨️', bad: true },
  ]

  return (
    <div className="space-y-4">
      {/* Issue counters */}
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
        {counters.map(c => (
          <div key={c.label} className={`card p-4 text-center ${c.bad && c.value > 0 ? 'border border-red-800/30 bg-red-950/10' : ''}`}>
            <p className="text-xl mb-1">{c.icon}</p>
            <p className={`text-2xl font-bold ${c.bad && c.value > 0 ? 'text-red-400' : 'text-emerald-400'}`}>{c.value}</p>
            <p className="text-xs text-slate-500 mt-1 leading-tight">{c.label}</p>
          </div>
        ))}
      </div>

      {/* WCAG checklist */}
      <div className="grid sm:grid-cols-2 gap-4">
        <div className="card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">WCAG 2.1 — Estrutura</h3>
          <Check ok={!!data.has_lang} label="Idioma declarado (lang)" />
          <Check ok={!!data.has_main_landmark} label="Landmark <main> presente" />
          <Check ok={!!data.has_skip_link} label="Skip link (pular navegação)" />
          <Check ok={(data.buttons_no_text as number ?? 0) === 0} label="Todos os botões têm texto" />
          <Check ok={(data.links_no_text as number ?? 0) === 0} label="Todos os links têm texto" />
          <Check ok={(data.images_no_alt as number ?? 0) === 0} label="Todas as imagens têm ALT" />
          <Check ok={(data.inputs_no_label as number ?? 0) === 0} label="Todos os inputs têm label" />
          <Check ok={(data.positive_tabindex_count as number ?? 0) === 0} label="Sem tabindex positivo" />
        </div>

        {/* Heading structure */}
        {headingStructure.length > 0 && (
          <div className="card p-4">
            <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-3">Estrutura de Headings</h3>
            <div className="space-y-1 max-h-52 overflow-y-auto pr-1">
              {headingStructure.slice(0, 20).map((h, i) => (
                <div key={i} className="flex items-start gap-2"
                  style={{ paddingLeft: `${(h.level - 1) * 12}px` }}>
                  <span className={`text-xs font-mono shrink-0 px-1 rounded ${
                    h.level === 1 ? 'bg-purple-900/50 text-purple-300' :
                    h.level === 2 ? 'bg-blue-900/50 text-blue-300' :
                    'bg-slate-800 text-slate-400'
                  }`}>H{h.level}</span>
                  <span className="text-xs text-slate-400 truncate">{h.text}</span>
                </div>
              ))}
              {headingStructure.length > 20 && (
                <p className="text-xs text-slate-600 pl-1">+{headingStructure.length - 20} mais...</p>
              )}
            </div>
          </div>
        )}
      </div>

      {/* ARIA issues */}
      {ariaIssues.length > 0 && (
        <div className="card p-4">
          <h3 className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">Problemas ARIA</h3>
          <ul className="space-y-1">
            {ariaIssues.map((issue, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-red-300">
                <span className="text-red-400 shrink-0 mt-0.5">✗</span>{issue}
              </li>
            ))}
          </ul>
        </div>
      )}

      {ariaIssues.length === 0 && (data.total_issues as number ?? 0) <= 1 && (
        <div className="card p-5 text-center">
          <p className="text-2xl mb-2">✅</p>
          <p className="text-sm font-semibold text-emerald-400">Boa acessibilidade detectada!</p>
          <p className="text-xs text-slate-500 mt-1">Poucos problemas encontrados na análise estática.</p>
        </div>
      )}
    </div>
  )
}

function PerformanceTab({ data }: { data: Record<string, unknown> | null }) {
  if (!data) return <p className="text-sm text-slate-500 py-4">Módulo Performance não executado.</p>
  const timing = data.timing as Record<string, unknown> ?? {}
  const opts = data.optimizations as Record<string, unknown> ?? {}
  const resources = data.resources as Record<string, unknown> ?? {}

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { label: 'TTFB', value: timing.ttfb_ms != null ? `${Math.round(Number(timing.ttfb_ms))}ms` : '—', color: Number(timing.ttfb_ms) > 800 ? '#f87171' : '#34d399' },
          { label: 'Carga total', value: timing.load_time_ms != null ? `${Math.round(Number(timing.load_time_ms))}ms` : '—', color: Number(timing.load_time_ms) > 3000 ? '#f87171' : '#34d399' },
          { label: 'Requests', value: resources.total_requests },
          { label: 'Peso total', value: resources.total_size_bytes != null ? `${Math.round(Number(resources.total_size_bytes) / 1024)}KB` : '—' },
        ].map(item => <StatCard key={item.label} label={item.label} value={String(item.value ?? '—')} color={item.color} />)}
      </div>

      <div className="card p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">Otimizações</h3>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {Object.entries(opts).map(([key, val]) => (
            <div key={key} className="flex items-center gap-2">
              <span className={val ? 'text-emerald-400' : 'text-red-400'}>{val ? '✓' : '✗'}</span>
              <span className="text-xs text-slate-400 capitalize">{key.replace(/_/g, ' ')}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function SecurityTab({ data }: { data: Record<string, unknown> | null }) {
  if (!data) return <p className="text-sm text-slate-500 py-4">Módulo Segurança não executado.</p>
  const ssl = data.ssl as Record<string, unknown> ?? {}
  const headers = data.headers as Record<string, unknown> ?? {}
  const dns = data.dns as Record<string, unknown> ?? {}

  return (
    <div className="space-y-4">
      <div className="card p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">SSL/TLS</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          <div>
            <p className="text-xs text-slate-500">Status</p>
            <p className={`text-sm font-semibold mt-0.5 ${ssl.valid ? 'text-emerald-400' : 'text-red-400'}`}>
              {ssl.valid ? 'Válido' : 'Inválido'}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Emissor</p>
            <p className="text-sm text-slate-300 mt-0.5">{String(ssl.issuer ?? '—')}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Expira em</p>
            <p className={`text-sm font-semibold mt-0.5 ${Number(ssl.days_remaining) < 30 ? 'text-amber-400' : 'text-slate-300'}`}>
              {ssl.days_remaining != null ? `${ssl.days_remaining} dias` : '—'}
            </p>
          </div>
        </div>
      </div>

      <div className="card p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">Headers de Segurança</h3>
        <div className="space-y-1.5">
          {['strict-transport-security', 'content-security-policy', 'x-frame-options', 'x-content-type-options', 'referrer-policy', 'permissions-policy'].map(h => {
            const present = (headers.present as Record<string, string>)?.[h]
            return (
              <div key={h} className="flex items-center gap-2">
                <span className={present ? 'text-emerald-400' : 'text-red-400'}>{present ? '✓' : '✗'}</span>
                <span className="text-xs text-slate-400 font-mono">{h}</span>
              </div>
            )
          })}
        </div>
      </div>

      <div className="card p-5">
        <h3 className="text-sm font-semibold text-slate-300 mb-3">DNS</h3>
        <div className="flex flex-wrap gap-3">
          {Object.entries(dns).map(([key, val]) => (
            <div key={key} className="flex items-center gap-1.5">
              <span className={val ? 'text-emerald-400' : 'text-red-400'}>{val ? '✓' : '✗'}</span>
              <span className="text-xs text-slate-400 uppercase">{key}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

function TechTab({ data }: { data: Record<string, unknown> | null }) {
  if (!data) return <p className="text-sm text-slate-500 py-4">Módulo Tecnologias não executado.</p>
  const categories = [
    { key: 'cms', label: 'CMS' },
    { key: 'frameworks', label: 'Frameworks' },
    { key: 'analytics', label: 'Analytics' },
    { key: 'cdn', label: 'CDN' },
    { key: 'fonts', label: 'Fontes' },
    { key: 'server', label: 'Servidor' },
  ]

  return (
    <div className="grid sm:grid-cols-2 gap-4">
      {categories.map(cat => {
        const items = data[cat.key] as string[] ?? []
        return (
          <div key={cat.key} className="card p-4">
            <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">{cat.label}</h3>
            {items.length > 0 ? (
              <div className="flex flex-wrap gap-1.5">
                {items.map(item => (
                  <span key={item} className="px-2 py-0.5 bg-blue-950/40 border border-blue-800/30 text-blue-300 text-xs rounded-full">
                    {item}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-600">Não detectado</p>
            )}
          </div>
        )
      })}
    </div>
  )
}

function AITab({ data }: { data: Record<string, unknown> | null }) {
  if (!data || !data.available) return (
    <div className="card p-6 text-center text-slate-500">
      <Info size={24} className="mx-auto mb-2 opacity-50" />
      <p className="text-sm">Resumo por IA não disponível. Configure ANTHROPIC_API_KEY.</p>
    </div>
  )

  return (
    <div className="space-y-4">
      {!!data.executive_summary && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3 flex items-center gap-2">
            <span className="text-purple-400">✨</span> Resumo Executivo
          </h3>
          <p className="text-sm text-slate-300 leading-relaxed">{String(data.executive_summary)}</p>
        </div>
      )}

      {Array.isArray(data.top_priorities) && data.top_priorities.length > 0 && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Prioridades</h3>
          <div className="space-y-2">
            {(data.top_priorities as Array<Record<string, string>>).map((p, i) => (
              <div key={i} className="flex items-start gap-3 py-2 border-b border-slate-800 last:border-0">
                <span className="w-5 h-5 rounded-full bg-blue-600 text-white text-xs flex items-center justify-center shrink-0 mt-0.5">{p.priority}</span>
                <div>
                  <p className="text-sm text-slate-200">{p.action}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{p.estimated_impact} · {p.effort}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {!!data.action_plan && (
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-300 mb-3">Plano de Ação</h3>
          {Object.entries(data.action_plan as Record<string, string[]>).map(([phase, actions]) => (
            <div key={phase} className="mb-3">
              <p className="text-xs font-semibold text-slate-500 uppercase mb-1.5">{
                phase === 'immediate' ? 'Imediato' : phase === 'short_term' ? 'Curto Prazo' : 'Médio Prazo'
              }</p>
              <ul className="space-y-1">
                {actions.map((a: string, i: number) => (
                  <li key={i} className="text-sm text-slate-300 flex items-start gap-2">
                    <span className="text-blue-400 mt-0.5">→</span>{a}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
