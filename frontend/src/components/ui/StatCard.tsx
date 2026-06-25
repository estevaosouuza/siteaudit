interface StatCardProps {
  label: string
  value: string | number | null
  sub?: string
  color?: string
  icon?: React.ReactNode
}

export function StatCard({ label, value, sub, color, icon }: StatCardProps) {
  return (
    <div className="card p-4">
      <div className="flex items-start justify-between">
        <p className="text-xs text-slate-500 font-medium uppercase tracking-wide">{label}</p>
        {icon && <span className="text-slate-600">{icon}</span>}
      </div>
      <p className="text-2xl font-bold mt-2" style={{ color: color ?? '#e2e8f0' }}>
        {value ?? '—'}
      </p>
      {sub && <p className="text-xs text-slate-500 mt-0.5">{sub}</p>}
    </div>
  )
}
