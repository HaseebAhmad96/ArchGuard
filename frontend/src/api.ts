import { useEffect, useRef, useState } from 'react'
import { capabilities, type Capabilities } from './contracts'

export function useCapabilities() {
  const [config, setConfig] = useState<Capabilities | null>()
  const [attempt, retry] = useState(0)
  useEffect(() => {
    const controller = new AbortController()
    const timer = setTimeout(() => controller.abort(), 5000)
    let active = true
    fetch('/api/v1/capabilities', { signal: controller.signal, cache: 'no-store' })
      .then((r) => (r.ok ? r.json() : null))
      .then((body) => {
        if (active) setConfig(capabilities.parse(body))
      })
      .catch(() => {
        if (active) setConfig(null)
      })
      .finally(() => clearTimeout(timer))
    return () => {
      active = false
      clearTimeout(timer)
      controller.abort()
    }
  }, [attempt])
  return {
    config,
    refresh: () => {
      setConfig(undefined)
      retry((n) => n + 1)
    },
  }
}

export function errorMessage(status: number, retry: string | null) {
  if (status === 429)
    return (
      'Limit reached or another request is running. ' +
      (retry && /^\d+$/.test(retry) ? 'Retry after ' + retry + ' seconds.' : 'Try again later.')
    )
  if (status === 422)
    return 'Input rejected. Check the fields and snapshot contents or shorten the proposal and requirements to fit the token budget.'
  if (status === 502)
    return 'The provider returned an invalid or rejected response. Try a shorter proposal.'
  if (status === 503) return 'Service unavailable. Check the server configuration and local models.'
  if (status === 504) return 'The server timed out. Try a shorter review.'
  return 'Request failed. Check the API and try again.'
}
export function useRequest() {
  const active = useRef<AbortController | null>(null)
  const [elapsed, setElapsed] = useState<number | null>(null)
  const [error, setError] = useState('')
  useEffect(
    () => () => {
      active.current?.abort()
      active.current = null
    },
    [],
  )
  async function run(
    endpoint: 'audits' | 'comparisons',
    payload: unknown,
    onSuccess: (body: unknown) => void,
  ) {
    if (active.current) return
    const controller = new AbortController()
    active.current = controller
    const start = Date.now()
    setError('')
    setElapsed(0)
    const tick = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 1000)
    let timeout = false
    const deadline = setTimeout(() => {
      timeout = true
      controller.abort()
    }, 90000)
    try {
      const res = await fetch('/api/v1/' + endpoint, {
        method: 'POST',
        body: JSON.stringify(payload),
        headers: { 'Content-Type': 'application/json' },
        signal: controller.signal,
      })
      if (!res.ok) {
        setError(errorMessage(res.status, res.headers.get('Retry-After')))
        return
      }
      const body = await res.json()
      if (!controller.signal.aborted) {
        try {
          onSuccess(body)
        } catch {
          setError('Response failed validation. Check the API version and source manifest.')
        }
      }
    } catch {
      setError(
        timeout
          ? 'Request timed out. The server may still finish.'
          : controller.signal.aborted
            ? 'Cancelled locally. The server may still finish.'
            : 'Could not read the response. Check your connection and API.',
      )
    } finally {
      clearInterval(tick)
      clearTimeout(deadline)
      active.current = null
      setElapsed(null)
    }
  }
  return {
    run,
    elapsed,
    error,
    busy: elapsed !== null,
    cancel: () => active.current?.abort(),
    clear: () => setError(''),
  }
}
