import { createContext, useContext, useEffect, useState } from 'react'
import { Link, NavLink, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { auth, onAuthChange } from '../services/api.js'
import { DemoBadge, Spinner, useConfig } from './ui.jsx'

const AuthCtx = createContext(null)
export const useAuth = () => useContext(AuthCtx)

export function AuthProvider({ children }) {
  const [state, setState] = useState({ ready: false, user: null })
  const loadMe = () => auth.me().then((user) => setState({ ready: true, user })).catch(() => setState({ ready: true, user: null }))
  useEffect(() => {
    auth.restore().then((ok) => (ok ? loadMe() : setState({ ready: true, user: null })))
    return onAuthChange((logged) => { if (!logged) setState({ ready: true, user: null }) })
  }, [])
  const value = {
    ...state,
    async login(email, password) { await auth.login(email, password); await loadMe() },
    async logout() { await auth.logout(); setState({ ready: true, user: null }) },
  }
  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}

export function Logo() {
  return (
    <Link to="/" className="logo" aria-label="LocalBoost AI — accueil">
      <svg width="28" height="28" viewBox="0 0 32 32" aria-hidden><rect width="32" height="32" rx="8" fill="var(--brand)" /><path d="M9 21l5-10 4 7 2-3 3 6z" fill="var(--sand)" /></svg>
      <span>LocalBoost <b>AI</b></span>
    </Link>
  )
}

export function ProtectedLayout() {
  const { ready, user, logout } = useAuth()
  const cfg = useConfig()
  const location = useLocation()
  const navigate = useNavigate()
  if (!ready) return <div className="center-page"><Spinner /></div>
  if (!user) return <Navigate to="/connexion" state={{ from: location.pathname }} replace />
  return (
    <div className="app-shell">
      <header className="topbar">
        <Logo />
        <nav>
          <NavLink to="/app" end>Mon commerce</NavLink>
          <NavLink to="/app/parametres">Paramètres</NavLink>
        </nav>
        <div className="topbar-right">
          {cfg?.mode === 'demo' && <DemoBadge />}
          <span className="user-mail" title={user.email}>{user.email}</span>
          <button className="btn btn-ghost" onClick={async () => { await logout(); navigate('/') }}>Déconnexion</button>
        </div>
      </header>
      <main className="container"><Outlet /></main>
    </div>
  )
}

export function PublicLayout() {
  return (
    <div className="public-shell">
      <header className="public-top"><Logo /><nav><Link to="/connexion">Connexion</Link><Link className="btn btn-primary" to="/inscription">Créer un compte</Link></nav></header>
      <Outlet />
    </div>
  )
}
