import { clsx } from 'clsx'

interface ScoreBarProps {
  label: string
  score: number | null
  icon?: React.ReactNode
  onClick?: () => void
}

function getColor(score: number): string {
  if (score >= 90) return '#34d399'
  if (score >= 70) return '#fbbf24'
  if (score >= 50) return '#fb923c'
  return '#f87171'
}

export function ScoreBar({ label, score, icon, onClick }: ScoreBarProps) {
  const pct = score != null ? Math.max(0, Math.min(100, score)) : 0
  const color = score != null ? getColor(score) : '#475569'

  return (
    <div
      className={clsx('flex items-center gap-3 py-2', onClick && 'cursor-pointer hover:bg-slate-800/50 -mx-2 px-2 rounded-lg')}
      onClick={onClick}
    >
      {icon && <span className="text-slate-400 w-4 shrink-0">{icon}</span>}
      <span className="text-sm text-slate-300 w-28 shrink-0">{label}</span>
      <div className="flex-1 bg-slate-800 rounded-full h-2 overflow-hidden">
        <div
          className="h-2 rounded-full transition-all duration-700"
          style={{ width: `${pct}%`, background: color }}
        />
      </div>
      <span className="text-sm font-semibold w-8 text-right" style={{ color }}>
        {score != null ? Math.round(score) : '—'}
      </span>
    </div>
  )
}
