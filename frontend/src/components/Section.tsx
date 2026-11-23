import type { ReactNode } from 'react'

export function Section({ children, className = '', id }: { children: ReactNode; className?: string; id?: string }) {
  return <section className={`content-section ${className}`} id={id}>{children}</section>
}

export function SectionHeader({ index, eyebrow, title, copy }: { index?: string; eyebrow?: string; title: string; copy?: string }) {
  return <div className="section-header">{index && <span className="section-number mono">{index}</span>}<div>{eyebrow && <span className="eyebrow">{eyebrow}</span>}<h2>{title}</h2>{copy && <p>{copy}</p>}</div></div>
}
