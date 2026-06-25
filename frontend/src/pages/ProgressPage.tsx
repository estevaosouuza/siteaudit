import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Loader2, CheckCircle, XCircle, ChevronRight } from 'lucide-react'
import { streamProgress } from '../api/client'
import type { AuditProgress } from '../types/audit'

export function ProgressPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const auditId = Number(id)

  const [progress, setProgress] = useState<AuditProgress>({
    audit_id: auditId,
    status: 'pending',
    progress: 0,
    current_step: 'Iniciando auditoria...',
    pages_found: 0,
    pages_crawled: 0,
    message: '',
  })
  const [done, setDone] = useState(false)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    const stop = streamProgress(
      auditId,
      (data) => {
        const d = data as AuditProgress
        setProgress(d)
        if (d.status === 'failed') setFailed(true)
      },
      () => {
        setDone(true)
        setTimeout(() => navigate(`/audit/${auditId}`), 1200)
      }
    )
    return stop
  }, [auditId, navigate])

  const pct = Math.min(Math.round(progress.progress), 100)

  const STEPS = [
    { label: 'Rastreamento', threshold: 30 },
    { label: 'SEO & Segurança', threshold: 55 },
    { label: 'Performance & Links', threshold: 70 },
    { label: 'Lighthouse', threshold: 80 },
    { label: 'Scoring & IA', threshold: 95 },
    { label: 'Finalização', threshold: 100 },
  ]

  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center max-w-xl mx-auto space-y-8">
      {/* Status icon */}
      <div className="relative">
        <div className="w-24 h-24 rounded-full border-4 border-slate-800 flex items-center justify-center">
          {failed ? (
            <XCircle size={40} className="text-red-400" />
          ) : done ? (
            <CheckCircle size={40} className="text-emerald-400" />
          ) : (
            <Loader2 size={40} className="text-blue-400 animate-spin" />
          )}
        </div>
        {!done && !failed && (
          <svg className="absolute inset-0 w-24 h-24" style={{ transform: 'rotate(-90deg)' }}>
            <circle cx="48" cy="48" r="44" fill="none" stroke="#1e293b" strokeWidth="4" />
            <circle
              cx="48" cy="48" r="44"
              fill="none" stroke="#3b82f6" strokeWidth="4"
              strokeDasharray={2 * Math.PI * 44}
              strokeDashoffset={2 * Math.PI * 44 * (1 - pct / 100)}
              strokeLinecap="round"
              style={{ transition: 'stroke-dashoffset 0.5s ease' }}
            />
          </svg>
        )}
      </div>

      {/* Title */}
      <div className="text-center">
        <h2 className="text-xl font-bold text-slate-100 mb-1">
          {failed ? 'Auditoria falhou' : done ? 'Auditoria concluída!' : 'Analisando o site...'}
        </h2>
        <p className="text-sm text-slate-400">{progress.current_step}</p>
      </div>

      {/* Progress bar */}
      {!failed && (
        <div className="w-full">
          <div className="flex justify-between text-xs text-slate-500 mb-2">
            <span>Progresso</span>
            <span>{pct}%</span>
          </div>
          <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
            <div
              className="h-2 rounded-full bg-gradient-to-r from-blue-600 to-blue-400 transition-all duration-500"
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
      )}

      {/* Stats */}
      {progress.pages_found > 0 && (
        <div className="flex gap-6 text-center">
          <div>
            <p className="text-2xl font-bold text-blue-400">{progress.pages_found}</p>
            <p className="text-xs text-slate-500">páginas encontradas</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-slate-300">{progress.pages_crawled}</p>
            <p className="text-xs text-slate-500">rastreadas</p>
          </div>
        </div>
      )}

      {/* Steps */}
      <div className="w-full card p-4 space-y-2">
        {STEPS.map((step, i) => {
          const isActive = pct >= (STEPS[i - 1]?.threshold ?? 0) && pct < step.threshold
          const isDone = pct >= step.threshold
          return (
            <div key={step.label} className="flex items-center gap-3">
              <div className={`w-5 h-5 rounded-full flex items-center justify-center shrink-0 transition-colors ${
                isDone ? 'bg-emerald-500/20 text-emerald-400' :
                isActive ? 'bg-blue-500/20 text-blue-400' :
                'bg-slate-800 text-slate-600'
              }`}>
                {isDone ? <CheckCircle size={12} /> : isActive ? <Loader2 size={12} className="animate-spin" /> : <span className="text-xs">{i + 1}</span>}
              </div>
              <span className={`text-sm ${isDone ? 'text-emerald-400' : isActive ? 'text-blue-400' : 'text-slate-600'}`}>
                {step.label}
              </span>
            </div>
          )
        })}
      </div>

      {done && (
        <button
          onClick={() => navigate(`/audit/${auditId}`)}
          className="flex items-center gap-2 px-6 py-2.5 bg-blue-600 hover:bg-blue-500 text-white rounded-xl text-sm font-semibold transition-colors"
        >
          Ver relatório
          <ChevronRight size={16} />
        </button>
      )}

      {failed && (
        <button
          onClick={() => navigate('/')}
          className="px-6 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-xl text-sm font-semibold transition-colors"
        >
          Voltar ao início
        </button>
      )}
    </div>
  )
}
