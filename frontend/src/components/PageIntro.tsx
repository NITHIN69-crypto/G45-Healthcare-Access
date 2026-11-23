import type { ReactNode } from 'react'

export function PageIntro({ eyebrow, title, description, children }: { eyebrow: string; title: string; description: string; children?: ReactNode }) {
  return <section className="page-intro"><div><span className="eyebrow">{eyebrow}</span><h1>{title}</h1></div><div className="page-intro-copy"><p>{description}</p>{children}</div></section>
}

export function MetricCard({ label, value, detail, accent = false }: { label: string; value: string; detail: string; accent?: boolean }) {
  return <div className={`metric-card ${accent ? 'metric-accent' : ''}`}><span className="eyebrow">{label}</span><strong className="metric-value mono">{value}</strong><p>{detail}</p></div>
}
