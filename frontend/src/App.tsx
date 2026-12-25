import { useEffect, useState } from 'react'

type ConnectionStatus = 'checking' | 'connected' | 'unavailable'

const statusLabels: Record<ConnectionStatus, string> = {
  checking: 'Checking connection…',
  connected: 'Backend connected',
  unavailable: 'Backend unavailable',
}

export default function App() {
  const [status, setStatus] = useState<ConnectionStatus>('checking')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 5000)
    let active = true

    async function checkHealth() {
      try {
        const response = await fetch('/api/v1/health', { signal: controller.signal })
        if (!response.ok) throw new Error('Health request failed')
        const health = await response.json()
        if (health?.status !== 'ok' || health?.service !== 'archguard') {
          throw new Error('Unexpected health response')
        }
        if (active) setStatus('connected')
      } catch {
        if (active) setStatus('unavailable')
      } finally {
        window.clearTimeout(timeout)
      }
    }

    void checkHealth()
    return () => {
      active = false
      controller.abort()
      window.clearTimeout(timeout)
    }
  }, [attempt])

  return (
    <main className="page">
      <section className="shell" aria-labelledby="title">
        <p className="wordmark">ArchGuard</p>
        <h1 id="title">Architecture audit platform</h1>
        <p className="intro">Evidence-based reviews for software architecture proposals.</p>
        <div className="connection" role="status" aria-live="polite">
          <span className={`indicator ${status}`} aria-hidden="true" />
          <span>{statusLabels[status]}</span>
        </div>
        {status === 'unavailable' && <p className="hint">Start the local FastAPI server and retry.</p>}
        <button
          type="button"
          disabled={status === 'checking'}
          onClick={() => {
            setStatus('checking')
            setAttempt((previous) => previous + 1)
          }}
        >
          Check connection
        </button>
      </section>
    </main>
  )
}
