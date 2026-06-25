import { clsx } from 'clsx'

interface ScoreRingProps {
  score: number | null
  size?: number
  strokeWidth?: number
  label?: string
  className?: string
}

function getGrade(score: number): string {
  if (score >= 90) return 'A'
  if (score >= 80) return 'B'
  if (score >= 70) return 'C'
  if (score >= 60) return 'D'
  return 'F'
}

function getColor(score: number): string {
  if (score >= 90) return '#34d399'
  if (score >= 70) return '#fbbf24'
  if (score >= 50) return '#fb923c'
  return '#f87171'
}

export function ScoreRing({ score, size = 100, strokeWidth = 8, label, className }: ScoreRingProps) {
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const pct = score != null ? Math.max(0, Math.min(100, score)) : 0
  const offset = circumference - (pct / 100) * circumference
  const color = score != null ? getColor(score) : '#334155'
  const grade = score != null ? getGrade(score) : '—'

  return (
    <div className={clsx('flex flex-col items-center gap-1', className)}>
      <div className="relative" style={{ width: size, height: size }}>
        <svg width={size} height={size} style={{ transform: 'rotate(-90deg)' }}>
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none" stroke="#1e293b" strokeWidth={strokeWidth}
          />
          <circle
            cx={size / 2} cy={size / 2} r={radius}
            fill="none" stroke={color} strokeWidth={strokeWidth}
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 0.6s ease' }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-bold leading-none" style={{ color }}>
            {score != null ? Math.round(score) : '—'}
          </span>
          <span className="text-xs font-semibold mt-0.5" style={{ color }}>
            {grade}
          </span>
        </div>
      </div>
      {label && <span className="text-xs text-slate-400 text-center">{label}</span>}
    </div>
  )
}
