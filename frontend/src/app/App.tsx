import { FormEvent, useCallback, useState } from 'react'
import { BrowserRouter, Link, NavLink, Route, Routes } from 'react-router'
import { ApiError, devLogin, devLogout } from '../features/purchase-orders/api'
import { PurchaseOrderDetailsPage, PurchaseOrdersPage } from '../features/purchase-orders/PurchaseOrdersPage'
import { InventoryPage } from '../features/inventory/InventoryPage'

/** Composes the purchase-order screens with the development session flow. */
export default function App() {
  return <BrowserRouter><PurchaseOrdersApp /></BrowserRouter>
}

/** Keeps the DockMan wordmark and session actions around each order screen. */
function PurchaseOrdersApp() {
  const [needsLogin, setNeedsLogin] = useState(false)
  const [logoutError, setLogoutError] = useState('')
  const onUnauthorized = useCallback(() => setNeedsLogin(true), [])

  /** Ends the development session and returns to the sign-in form. */
  async function logOut() {
    setLogoutError('')
    try {
      await devLogout()
      setNeedsLogin(true)
    } catch (error) {
      setLogoutError(error instanceof Error ? error.message : 'Could not sign out.')
    }
  }

  if (needsLogin) return <LoginPage onLoggedIn={() => setNeedsLogin(false)} />

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="topbar">
        <div className="topbar-inner">
          <Link className="brand" to="/" aria-label="DockMan home">
            <span className="brand-mark" aria-hidden="true">D</span>
            <span>DockMan</span>
          </Link>
          <div className="account-actions">
            <span className="profile-mark" aria-hidden="true">BT</span>
            <span className="profile-name">Browser test</span>
            <button className="sign-out" type="button" onClick={logOut}>Sign out</button>
          </div>
        </div>
      </header>
      {logoutError && <p className="session-error" role="alert">{logoutError}</p>}
      <main className="main-content" id="main-content">
        <nav className="module-navigation" aria-label="Business modules">
          <NavLink to="/" end>Purchase orders</NavLink>
          <NavLink to="/inventory">Inventory</NavLink>
        </nav>
        <Routes>
          <Route path="/" element={<PurchaseOrdersPage onUnauthorized={onUnauthorized} />} />
          <Route path="/inventory" element={<InventoryPage onUnauthorized={onUnauthorized} />} />
          <Route path="/purchase-orders/:orderNumber" element={<PurchaseOrderDetailsPage onUnauthorized={onUnauthorized} />} />
          <Route path="*" element={<PurchaseOrdersPage onUnauthorized={onUnauthorized} />} />
        </Routes>
      </main>
    </div>
  )
}

/** Signs in with the local token and receives an HTTP-only session cookie. */
function LoginPage({ onLoggedIn }: { onLoggedIn: () => void }) {
  const [token, setToken] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  /** Exchanges the development token for a browser session. */
  async function submitLogin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await devLogin(token)
      onLoggedIn()
    } catch (reason) {
      setError(reason instanceof ApiError && reason.status === 401
        ? 'That development token was not accepted.'
        : reason instanceof Error ? reason.message : 'Could not sign in.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="login-page">
      <a className="skip-link" href="#dev-token">Skip to sign in</a>
      <section className="login-card" aria-labelledby="login-title">
        <Link className="brand login-brand" to="/" aria-label="DockMan home">
          <span className="brand-mark" aria-hidden="true">D</span>
          <span>DockMan</span>
        </Link>
        <h1 id="login-title">Sign in to your workspace</h1>
        <p className="login-description">Use the local development token to view purchase orders and inventory.</p>
        <form className="login-form" onSubmit={submitLogin}>
          <label htmlFor="dev-token">Development token</label>
          <input
            id="dev-token"
            type="password"
            autoComplete="current-password"
            aria-invalid={Boolean(error)}
            aria-describedby={error ? 'token-error' : 'token-help'}
            value={token}
            onChange={(event) => setToken(event.target.value)}
            placeholder="Enter your local token"
            required
          />
          {error
            ? <p className="field-message field-error" id="token-error" role="alert">{error}</p>
            : <p className="field-message" id="token-help">The token is set in your local `.env` file.</p>}
          <button className="button button-primary" type="submit" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  )
}
