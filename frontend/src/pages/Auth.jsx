import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../components/Layout.jsx'
import { Button, Field, useConfig, useToast } from '../components/ui.jsx'
import { auth, request } from '../services/api.js'

function AuthCard({ title, children, footer }) {
  return <div className="auth-page"><div className="auth-card"><h1>{title}</h1>{children}{footer && <div className="auth-foot">{footer}</div>}</div></div>
}

function DemoOutbox({ email }) {
  // Mode démonstration sans SMTP : affiche le dernier lien envoyé à cette adresse (désactivé en production).
  const cfg = useConfig()
  const [mail, setMail] = useState(null)
  useEffect(() => {
    if (!email || cfg?.mode !== 'demo' || cfg?.email_delivery !== 'demo_outbox') return
    request(`/api/dev/outbox?email=${encodeURIComponent(email)}`).then((m) => setMail(m.at(-1) || null)).catch(() => {})
  }, [email, cfg])
  if (!mail) return null
  const link = mail.body.match(/https?:\/\/\S+/)?.[0]
  return (
    <div className="notice notice-demo">
      <b>Boîte d'envoi de démonstration</b> (aucun serveur e-mail configuré) — {mail.subject}
      {link && <p><a href={link.replace(/^https?:\/\/[^/]+/, '')}>Ouvrir le lien reçu</a></p>}
    </div>
  )
}

// Dernière adresse saisie sur cet appareil : préremplit la connexion (le lien de confirmation s'ouvre souvent dans un autre onglet).
const LAST_EMAIL = 'lb_last_email'
function rememberEmail(email) { try { localStorage.setItem(LAST_EMAIL, email.trim()) } catch { /* stockage indisponible */ } }
function lastEmail() { try { return localStorage.getItem(LAST_EMAIL) || '' } catch { return '' } }

export function Register() {
  const [form, setForm] = useState({ email: '', password: '', confirm: '' })
  const [sent, setSent] = useState(false)
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)
  const submit = async (e) => {
    e.preventDefault(); setErr('')
    if (form.password.length < 12) return setErr('Le mot de passe doit contenir au moins 12 caractères.')
    if (form.password !== form.confirm) return setErr('Les deux mots de passe ne correspondent pas.')
    setLoading(true)
    try { await auth.register(form.email, form.password); rememberEmail(form.email); setSent(true) } catch (ex) { setErr(ex.message) } finally { setLoading(false) }
  }
  if (sent) {
    return (
      <AuthCard title="Vérifiez votre boîte e-mail">
        <p>Si l'adresse <b>{form.email}</b> est valide, un lien de confirmation vient d'être envoyé. Il est valable 24 heures et ne sert qu'une fois.</p>
        <DemoOutbox email={form.email} />
        <Button variant="ghost" onClick={() => auth.resend(form.email)}>Renvoyer le lien</Button>
      </AuthCard>
    )
  }
  return (
    <AuthCard title="Créer un compte" footer={<>Déjà inscrit ? <Link to="/connexion">Se connecter</Link></>}>
      <form onSubmit={submit} className="form">
        <Field label="Adresse e-mail"><input type="email" required autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
        <Field label="Mot de passe" hint="12 caractères minimum. Une phrase facile à retenir est idéale.">
          <input type="password" required autoComplete="new-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </Field>
        <Field label="Confirmer le mot de passe"><input type="password" required autoComplete="new-password" value={form.confirm} onChange={(e) => setForm({ ...form, confirm: e.target.value })} /></Field>
        {err && <p className="error" role="alert">{err}</p>}
        <Button type="submit" loading={loading}>Créer mon compte</Button>
      </form>
    </AuthCard>
  )
}

export function Confirm() {
  const [params] = useSearchParams()
  const [state, setState] = useState({ status: 'loading', message: '' })
  const done = useRef(false)
  useEffect(() => {
    if (done.current) return
    done.current = true
    auth.confirm(params.get('token') || '').then((r) => setState({ status: 'ok', message: r.message })).catch((e) => setState({ status: 'error', message: e.message }))
  }, [params])
  return (
    <AuthCard title="Confirmation de l'adresse">
      {state.status === 'loading' && <p>Vérification du lien…</p>}
      {state.status === 'ok' && <><p className="success">{state.message}</p><Link className="btn btn-primary" to="/connexion">Se connecter</Link></>}
      {state.status === 'error' && <><p className="error">{state.message}</p><Link to="/inscription">Recommencer l'inscription</Link></>}
    </AuthCard>
  )
}

export function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [form, setForm] = useState({ email: lastEmail(), password: '' })
  const [err, setErr] = useState('')
  const [loading, setLoading] = useState(false)
  const submit = async (e) => {
    e.preventDefault(); setErr(''); setLoading(true)
    try { await login(form.email, form.password); rememberEmail(form.email); navigate(location.state?.from || '/app') } catch (ex) { setErr(ex.message) } finally { setLoading(false) }
  }
  return (
    <AuthCard title="Connexion" footer={<>Pas encore de compte ? <Link to="/inscription">Créer un compte</Link></>}>
      <form onSubmit={submit} className="form">
        <Field label="Adresse e-mail"><input type="email" required autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
        <Field label="Mot de passe"><input type="password" required autoComplete="current-password" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></Field>
        {err && <p className="error" role="alert">{err}</p>}
        <Button type="submit" loading={loading}>Se connecter</Button>
        <Link className="small-link" to="/mot-de-passe-oublie">Mot de passe oublié ?</Link>
      </form>
    </AuthCard>
  )
}

export function Forgot() {
  const [email, setEmail] = useState(lastEmail())
  const [sent, setSent] = useState(false)
  const toast = useToast()
  const submit = async (e) => {
    e.preventDefault()
    try { await auth.forgot(email); rememberEmail(email); setSent(true) } catch (ex) { toast(ex.message, 'error') }
  }
  return (
    <AuthCard title="Mot de passe oublié" footer={<Link to="/connexion">Retour à la connexion</Link>}>
      {sent ? <><p>Si un compte existe pour cette adresse, un lien valable 30 minutes vient d'être envoyé.</p><DemoOutbox email={email} /></> : (
        <form onSubmit={submit} className="form">
          <Field label="Adresse e-mail"><input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
          <Button type="submit">Recevoir un lien</Button>
        </form>
      )}
    </AuthCard>
  )
}

export function Reset() {
  const [params] = useSearchParams()
  const [password, setPassword] = useState('')
  const [msg, setMsg] = useState(null)
  const submit = async (e) => {
    e.preventDefault()
    try { const r = await auth.reset(params.get('token') || '', password); setMsg({ ok: true, text: r.message }) } catch (ex) { setMsg({ ok: false, text: ex.message }) }
  }
  return (
    <AuthCard title="Nouveau mot de passe">
      {msg?.ok ? <><p className="success">{msg.text}</p><Link className="btn btn-primary" to="/connexion">Se connecter</Link></> : (
        <form onSubmit={submit} className="form">
          <Field label="Nouveau mot de passe" hint="12 caractères minimum."><input type="password" required minLength={12} value={password} onChange={(e) => setPassword(e.target.value)} /></Field>
          {msg && <p className="error">{msg.text}</p>}
          <Button type="submit">Enregistrer</Button>
        </form>
      )}
    </AuthCard>
  )
}
