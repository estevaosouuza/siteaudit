import { useState } from 'react'
import { ChevronDown, ChevronRight, ExternalLink, Wrench } from 'lucide-react'
import { SeverityBadge, CategoryBadge } from './Badge'
import type { Issue } from '../../types/audit'

const EFFORT_LABEL: Record<string, string> = {
  low: 'Esforço baixo',
  medium: 'Esforço médio',
  high: 'Esforço alto',
}

export function IssueCard({ issue }: { issue: Issue }) {
  const [open, setOpen] = useState(false)

  const borderColor = {
    critical: '#ef4444',
    high: '#f97316',
    medium: '#f59e0b',
    low: '#22c55e',
    info: '#3b82f6',
  }[issue.severity] ?? '#475569'

  return (
    <div
      className="card overflow-hidden"
      style={{ borderLeft: `3px solid ${borderColor}` }}
    >
      <button
        className="w-full flex items-start gap-3 p-4 text-left hover:bg-slate-800/40 transition-colors"
        onClick={() => setOpen(!open)}
      >
        <span className="mt-0.5 text-slate-500 shrink-0">
          {open ? <ChevronDown size={16} /> : <ChevronRight size={16} />}
        </span>
        <div className="flex-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2 mb-1">
            <SeverityBadge severity={issue.severity} />
            <CategoryBadge category={issue.category} />
            {issue.effort && (
              <span className="text-xs text-slate-500">{EFFORT_LABEL[issue.effort] ?? issue.effort}</span>
            )}
            {issue.affected_count > 1 && (
              <span className="text-xs text-slate-500">{issue.affected_count} ocorrências</span>
            )}
          </div>
          <p className="text-sm font-medium text-slate-200">{issue.title}</p>
          {issue.page_url && (
            <p className="text-xs text-slate-500 mt-0.5 truncate">{issue.page_url}</p>
          )}
        </div>
      </button>

      {open && (
        <div className="px-4 pb-4 pt-0 border-t border-slate-800 space-y-3">
          {issue.description && (
            <p className="text-sm text-slate-400">{issue.description}</p>
          )}
          {issue.impact && (
            <div className="bg-amber-950/30 border border-amber-800/30 rounded-lg p-3">
              <p className="text-xs font-semibold text-amber-400 mb-1">Impacto</p>
              <p className="text-sm text-slate-300">{issue.impact}</p>
            </div>
          )}
          {issue.how_to_fix && (
            <div className="bg-emerald-950/30 border border-emerald-800/30 rounded-lg p-3">
              <div className="flex items-center gap-1.5 mb-1">
                <Wrench size={12} className="text-emerald-400" />
                <p className="text-xs font-semibold text-emerald-400">Como corrigir</p>
              </div>
              <p className="text-sm text-slate-300">{issue.how_to_fix}</p>
            </div>
          )}
          {issue.fix_example && (
            <pre className="bg-slate-950 rounded-lg p-3 text-xs text-slate-300 overflow-x-auto border border-slate-800">
              {issue.fix_example}
            </pre>
          )}
          {issue.doc_url && (
            <a
              href={issue.doc_url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-1.5 text-xs text-blue-400 hover:text-blue-300"
            >
              <ExternalLink size={12} />
              Documentação oficial
            </a>
          )}
        </div>
      )}
    </div>
  )
}
