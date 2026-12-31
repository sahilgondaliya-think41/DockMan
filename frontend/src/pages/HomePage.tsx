import { useEffect, useState } from 'react'

type HealthResponse = { status: string }

export function HomePage() {
  const [apiStatus, setApiStatus] = useState('Checking API…')

  useEffect(() => {
    fetch('/api/health')
      .then((response) => {
        if (!response.ok) throw new Error('API health check failed')
        return response.json() as Promise<HealthResponse>
      })
      .then((health) => setApiStatus(health.status))
      .catch(() => setApiStatus('Unavailable'))
  }, [])

  return (
    <main className="page-shell">
      <section className="status-card" aria-labelledby="page-title">
        <div className="brand-mark" aria-hidden="true">D</div>
        <p className="eyebrow">DockMan · starter</p>
        <h1 id="page-title">Your workspace is ready to build.</h1>
        <p className="description">The React client is connected to the API health endpoint.</p>
        <div className="api-status">
          <span className={apiStatus === 'ok' ? 'status-dot online' : 'status-dot'} />
          <span>API status</span>
          <strong>{apiStatus}</strong>
        </div>
      </section>
    </main>
  )
}
