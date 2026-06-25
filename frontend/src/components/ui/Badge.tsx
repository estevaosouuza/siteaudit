import { clsx } from 'clsx'
import type { Severity } from '../../types/audit'

const SEVERITY_LABELS: Record<Severity, string> = {
  critical: 'Crítico',
  high: 'Alto',
  medium: 'Médio',
  low: 'Baixo',
  info: 'Info',
}

const CATEGORY_LABELS: Record<string, string> = {
  seo: 'SEO',
  performance: 'Performance',
  security: 'Segurança',
  accessibility: 'Acessibilidade',
  html: 'HTML',
  css: 'CSS',
  javascript: 'JavaScript',
  links: 'Links',
  images: 'Imagens',
  infrastructure: 'Infraestrutura',
  best_practices: 'Boas Práticas',
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={clsx('px-2 py-0.5 rounded text-xs font-semibold', `badge-${severity}`)}>
      {SEVERITY_LABELS[severity] ?? severity}
    </span>
  )
}

export function CategoryBadge({ category }: { category: string }) {
  return (
    <span className="px-2 py-0.5 rounded text-xs font-medium bg-slate-800 text-slate-300 border border-slate-700">
      {CATEGORY_LABELS[category] ?? category}
    </span>
  )
}
