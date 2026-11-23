import { useCallback, useEffect, useState } from 'react'
import type { DataState } from './types'

export function useRemoteData<T>(loader: () => Promise<T>) {
  const [state, setState] = useState<DataState>('loading')
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    setState('loading')
    setError(null)
    loader().then((value) => {
      if (!active) return
      setData(value)
      setState('ready')
    }).catch((reason: Error) => {
      if (!active) return
      setError(reason.message)
      setState(reason.name === 'ApiUnavailableError' ? 'unavailable' : 'error')
    })
    return () => { active = false }
  }, [loader, attempt])

  const retry = useCallback(() => setAttempt((value) => value + 1), [])
  return { state, data, error, retry }
}

export function useReducedMotion() {
  const [reduced, setReduced] = useState(false)
  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setReduced(media.matches)
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])
  return reduced
}
