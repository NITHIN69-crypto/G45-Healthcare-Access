import { AlertCircle, Database, LoaderCircle, RefreshCw, ShieldAlert } from 'lucide-react'
import type { DataState } from '../types'

type Props = { state: DataState; title?: string; description?: string; compact?: boolean; onRetry?: () => void }

export function StatePanel({ state, title, description, compact = false, onRetry }: Props) {
  const content = {
    loading: { icon: <LoaderCircle className="spin" size={18} aria-hidden="true" />, title: title ?? 'Loading live research data', description: description ?? 'Connecting to the G45 research service.' },
    unavailable: { icon: <Database size={18} aria-hidden="true" />, title: title ?? 'Live data is not connected', description: description ?? 'This view is ready for the FastAPI response, but no supported service is reachable right now.' },
    error: { icon: <AlertCircle size={18} aria-hidden="true" />, title: title ?? 'The research service returned an error', description: description ?? 'No fallback values are being invented.' },
    ready: { icon: <ShieldAlert size={18} aria-hidden="true" />, title: title ?? 'No observations to display', description: description ?? 'The service responded, but this endpoint did not provide displayable observations.' }
  }[state]
  return <div className={`state-panel ${compact ? 'state-panel-compact' : ''}`} role="status"><span className="state-icon">{content.icon}</span><div><strong>{content.title}</strong><p>{content.description}</p>{onRetry && state !== 'loading' && <button className="state-retry" type="button" onClick={onRetry}><RefreshCw size={13} /> Retry connection</button>}</div></div>
}
