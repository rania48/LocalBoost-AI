import { Children, cloneElement, createContext, isValidElement, useCallback, useContext, useEffect, useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api.js'

// ---------- Notifications (succès / erreur) ----------
const ToastCtx = createContext(() => {})
export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const push = useCallback((message, kind = 'success') => {
    const id = Math.random().toString(36).slice(2)
    setItems((xs) => [...xs, { id, message, kind }])
    setTimeout(() => setItems((xs) => xs.filter((x) => x.id !== id)), 3500)
  }, [])
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => <div key={t.id} className={`toast toast-${t.kind}`}>{t.message}</div>)}
      </div>
    </ToastCtx.Provider>
  )
}
export const useToast = () => useContext(ToastCtx)

// ---------- Configuration publique (mode démo, services configurés) ----------
const ConfigCtx = createContext(null)
export function ConfigProvider({ children }) {
  const [cfg, setCfg] = useState(null)
  useEffect(() => { api.config().then(setCfg).catch(() => setCfg({ mode: 'inconnu' })) }, [])
  return <ConfigCtx.Provider value={cfg}>{children}</ConfigCtx.Provider>
}
export const useConfig = () => useContext(ConfigCtx)

// ---------- Composants de base ----------
export function Button({ variant = 'primary', loading, children, ...props }) {
  return (
    <button className={`btn btn-${variant}`} disabled={loading || props.disabled} {...props}>
      {loading && <span className="spinner spinner-sm" aria-hidden />} {children}
    </button>
  )
}
export const Card = ({ title, action, children, className = '' }) => (
  <section className={`card ${className}`}>
    {(title || action) && <header className="card-head"><h2>{title}</h2>{action}</header>}
    {children}
  </section>
)
export const Badge = ({ tone = 'neutral', children }) => <span className={`badge badge-${tone}`}>{children}</span>
export const DemoBadge = ({ show = true }) => show ? <span className="badge badge-demo" title="Données fictives, à des fins de démonstration">Données de démonstration</span> : null
export const Spinner = () => <span className="spinner" role="progressbar" aria-label="Chargement" />
export const Empty = ({ children }) => <p className="empty">{children}</p>
export function Field({ label, hint, children }) {
  // Le libellé est relié au champ (nom accessible propre) ; l'aide est liée par aria-describedby.
  const id = useId()
  const child = Children.only(children)
  const input = isValidElement(child) ? cloneElement(child, { id, 'aria-describedby': hint ? `${id}-hint` : undefined }) : child
  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>{label}</label>
      {input}
      {hint && <span className="field-hint" id={`${id}-hint`}>{hint}</span>}
    </div>
  )
}
export function Source({ provenance }) {
  if (!provenance) return null
  const d = provenance.collected_at ? new Date(provenance.collected_at).toLocaleString('fr-FR') : ''
  return <p className="source">Source : {provenance.source}{d && ` · collecté le ${d}`} {provenance.demo && <DemoBadge />}</p>
}
export function PageHead({ title, subtitle, back, children }) {
  return (
    <div className="page-head">
      <div>
        {back && <Link className="back" to={back.to}>← {back.label}</Link>}
        <h1>{title}</h1>
        {subtitle && <p className="subtitle">{subtitle}</p>}
      </div>
      <div className="page-actions">{children}</div>
    </div>
  )
}
export function useAsync(fn, deps) {
  const [state, setState] = useState({ loading: true, data: null, error: null })
  const reload = useCallback(() => {
    setState((s) => ({ ...s, loading: true }))
    return fn().then((data) => setState({ loading: false, data, error: null })).catch((error) => setState({ loading: false, data: null, error }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)
  useEffect(() => { reload() }, [reload])
  return { ...state, reload, setData: (data) => setState((s) => ({ ...s, data })) }
}
