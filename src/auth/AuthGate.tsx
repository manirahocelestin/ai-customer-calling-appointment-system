import { createContext, useContext, useEffect, useState } from 'react'

const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

export type SignedInUser = {
  id: string
  username: string
  email: string
  firstName: string
  lastName: string
  role: string
  companyId: string
  forcePasswordChange: boolean
}

type AuthContextValue = { user: SignedInUser; logout: () => Promise<void> }
const AuthContext = createContext<AuthContextValue | null>(null)
export const useAuth = () => {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside the authenticated application')
  return value
}

async function authRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, {
    ...init,
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })
  const body = await response.json().catch(() => null)
  if (response.status === 401) window.dispatchEvent(new Event('callpilot:unauthorized'))
  if (!response.ok) throw new Error(body?.detail || 'The authentication request could not be completed.')
  return body as T
}

type SetupStatus = { administratorRequired: boolean }

export default function AuthGate({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<SignedInUser | null>(null)
  const [setupRequired, setSetupRequired] = useState(false)
  const [checking, setChecking] = useState(true)
  const [apiAvailable, setApiAvailable] = useState(true)
  const [logoutError, setLogoutError] = useState('')

  useEffect(() => {
    let active = true
    void (async () => {
      try {
        const status = await authRequest<SetupStatus>('/api/auth/setup-status')
        if (!active) return
        setSetupRequired(status.administratorRequired)
        if (!status.administratorRequired) {
          try {
            const result = await authRequest<{ user: SignedInUser }>('/api/auth/me')
            if (active) setUser(result.user)
          } catch { /* No valid session: show the sign-in page. */ }
        }
      } catch {
        if (active) setApiAvailable(false)
      } finally {
        if (active) setChecking(false)
      }
    })()
    return () => { active = false }
  }, [])

  useEffect(() => {
    const onUnauthorized = () => setUser(null)
    window.addEventListener('callpilot:unauthorized', onUnauthorized)
    return () => window.removeEventListener('callpilot:unauthorized', onUnauthorized)
  }, [])

  const logout = async () => {
    await authRequest<void>('/api/auth/logout', { method: 'POST' })
    setUser(null)
  }

  if (checking) return <div className="auth-loading" aria-live="polite">Checking secure session…</div>
  if (!apiAvailable) return <AuthScreen apiUnavailable />
  if (!user) return <AuthScreen setupRequired={setupRequired} onAuthenticated={setUser} />
  return <AuthContext.Provider value={{ user, logout }}><div className="auth-userbar"><span>{user.firstName} {user.lastName}<small>{user.role}</small></span><button type="button" onClick={() => { void logout().catch(() => setLogoutError('Sign-out could not reach the server. Retry when the API is available.')) }}>Sign out</button></div>{logoutError && <div className="auth-logout-error" role="alert">{logoutError}</div>}{children}</AuthContext.Provider>
}

function AuthScreen({ setupRequired = false, apiUnavailable = false, onAuthenticated }: { setupRequired?: boolean; apiUnavailable?: boolean; onAuthenticated?: (user: SignedInUser) => void }) {
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [companyName, setCompanyName] = useState('')
  const [setupToken, setSetupToken] = useState('')
  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [rememberMe, setRememberMe] = useState(true)
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (event: React.FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = setupRequired
        ? await authRequest<{ user: SignedInUser }>('/api/auth/setup', { method: 'POST', body: JSON.stringify({ setupToken, companyName, firstName, lastName, username, email, password }) })
        : await authRequest<{ user: SignedInUser }>('/api/auth/login', { method: 'POST', body: JSON.stringify({ identifier, password, rememberMe }) })
      onAuthenticated?.(result.user)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Unable to sign in. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  return <main className="auth-screen">
    <section className="auth-card" aria-labelledby="auth-title">
      <div className="auth-brand"><span className="auth-brand-mark"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="M4 13h3l2-6 4 11 2-6h5"/></svg></span><span>CallPilot <b>AI</b></span></div>
      {apiUnavailable ? <>
        <div className="auth-heading"><h1 id="auth-title">Secure sign-in unavailable</h1><p>Start the FastAPI service and PostgreSQL database to authenticate and open this workspace.</p></div>
        <div className="auth-error" role="alert">Could not reach the authentication API at {apiBase}.</div>
        <p className="auth-help">Configure <code>backend/.env</code>, apply migrations, and start the backend. The demo workspace is protected until authentication is available.</p>
      </> : <>
        <div className="auth-heading"><h1 id="auth-title">{setupRequired ? 'Set up your workspace' : 'Welcome back'}</h1><p>{setupRequired ? 'Create the first company administrator to secure this workspace.' : 'Sign in to continue to your workspace.'}</p></div>
        <form onSubmit={submit} className="auth-form">
          {setupRequired ? <>
            <label className="field-label">One-time setup token<input required minLength={24} autoComplete="off" value={setupToken} onChange={(e) => setSetupToken(e.target.value)}/><small>Generate this secret on the backend machine and keep it private.</small></label>
            <label className="field-label">Company name<input required maxLength={200} autoComplete="organization" value={companyName} onChange={(e) => setCompanyName(e.target.value)}/></label>
            <div className="form-row"><label className="field-label">First name<input required maxLength={100} autoComplete="given-name" value={firstName} onChange={(e) => setFirstName(e.target.value)}/></label><label className="field-label">Last name<input required maxLength={100} autoComplete="family-name" value={lastName} onChange={(e) => setLastName(e.target.value)}/></label></div>
            <label className="field-label">Username<input required minLength={3} maxLength={80} pattern="[A-Za-z0-9_.-]+" autoComplete="username" value={username} onChange={(e) => setUsername(e.target.value)}/></label>
            <label className="field-label">Work email<input type="email" required maxLength={320} autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)}/></label>
          </> : <label className="field-label">Username or email<input required autoComplete="username" value={identifier} onChange={(e) => setIdentifier(e.target.value)}/></label>}
          <label className="field-label">Password<span className="password-wrap"><input required minLength={setupRequired ? 12 : 1} autoComplete={setupRequired ? 'new-password' : 'current-password'} type={showPassword ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)}/><button type="button" className="password-toggle" onClick={() => setShowPassword(!showPassword)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? 'Hide' : 'Show'}</button></span>{setupRequired && <small>Use at least 12 characters. Store this password in your password manager.</small>}</label>
          {!setupRequired && <div className="auth-options"><label className="remember-option"><input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)}/> Remember me</label><span className="auth-muted-link" title="Password recovery requires an email delivery provider, which is not configured yet.">Forgot password?</span></div>}
          {error && <div className="auth-error" role="alert">{error}</div>}
          <button className="button button-primary auth-submit" type="submit" disabled={busy}>{busy ? <><span className="auth-spinner"/> {setupRequired ? 'Securing workspace…' : 'Signing in…'}</> : setupRequired ? 'Create administrator' : 'Sign in securely'}</button>
        </form>
        <p className="auth-security-note"><span aria-hidden="true">●</span>{setupRequired ? 'Administrator setup is one time and closes after the first account is created.' : 'Protected workspace access · Your session is secured with an HTTP-only cookie.'}</p>
      </>}
    </section>
    <footer className="auth-footer">CallPilot AI <span>·</span> Secure business workspace</footer>
  </main>
}
