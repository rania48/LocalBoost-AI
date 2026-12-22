import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../components/Layout.jsx'
import { Badge, Button, Card, Field, PageHead, Spinner, useAsync, useConfig, useToast } from '../components/ui.jsx'
import { admin, api, auth } from '../services/api.js'

function deviceLabel(ua = '') {
  // ordre important : Edge et Chrome contiennent aussi « Safari » dans leur identifiant
  const browser = /Edg\//.test(ua) ? 'Edge' : /OPR\//.test(ua) ? 'Opera' : /Firefox\//.test(ua) ? 'Firefox'
    : /Chrome\//.test(ua) ? (/HeadlessChrome/.test(ua) ? 'Chrome (test automatisé)' : 'Chrome') : /Safari\//.test(ua) ? 'Safari' : 'Navigateur'
  const os = /Windows/.test(ua) ? 'Windows' : /Android/.test(ua) ? 'Android' : /iPhone|iPad/.test(ua) ? 'iOS' : /Mac OS/.test(ua) ? 'macOS' : /Linux/.test(ua) ? 'Linux' : ''
  return os ? `${browser} · ${os}` : browser
}

const PROVIDER = { gemini: 'Gemini', groq: 'Groq', ollama: 'Ollama (local)' }

function AdminSection() {
  const users = useAsync(() => admin.users(), [])
  const alerts = useAsync(() => admin.alerts(), [])
  const [audit, setAudit] = useState(null)
  const [busy, setBusy] = useState('')
  const toast = useToast()
  const act = async (u, action) => {
    if (action === 'suspend' && !confirm(`Suspendre ${u.alias} ? Ses sessions seront fermées immédiatement.`)) return
    setBusy(u.id)
    try {
      await (action === 'suspend' ? admin.suspend(u.id) : admin.reactivate(u.id))
      toast(action === 'suspend' ? `${u.alias} suspendu` : `${u.alias} réactivé`); users.reload(); alerts.reload()
    } catch (e) { toast(e.message, 'error') } finally { setBusy('') }
  }
  const verify = async () => {
    try { setAudit(await admin.verifyAudit()) } catch (e) { toast(e.message, 'error') }
  }
  return (
    <section className="admin" aria-labelledby="admin-title">
      <h2 id="admin-title" className="section-title">Administration <Badge tone="dark">administrateur</Badge></h2>
      <p className="muted small">Comptes anonymisés : aucune adresse e-mail, aucun commerce ni contenu n'est visible par l'administrateur.</p>
      <div className="admin-grid">
        <Card title="Comptes">
          {users.loading ? <Spinner /> : (
            <div className="table-scroll"><table className="table" data-testid="admin-users"><thead><tr><th>Compte</th><th>Statut</th><th>Commerces</th><th>Analyses</th><th>Sessions</th><th>Dernière connexion</th><th /></tr></thead>
              <tbody>{(users.data || []).map((u) => (
                <tr key={u.id}><td><b>{u.alias}</b>{u.is_me && <> <Badge tone="brand">vous</Badge></>}{u.role === 'admin' && !u.is_me && <> <Badge>admin</Badge></>}</td>
                  <td><Badge tone={u.status === 'ACTIVE' ? 'good' : u.status === 'SUSPENDED' ? 'bad' : 'neutral'}>{{ ACTIVE: 'actif', SUSPENDED: 'suspendu', PENDING_EMAIL: 'e-mail à confirmer' }[u.status]}</Badge>{u.locked && <> <Badge tone="bad">verrouillé</Badge></>}</td>
                  <td>{u.businesses}</td><td>{u.analyses}</td><td>{u.active_sessions}</td>
                  <td className="small">{u.last_login_at ? new Date(u.last_login_at + 'Z').toLocaleString('fr-FR') : '—'}</td>
                  <td>{!u.is_me && (u.status === 'SUSPENDED'
                    ? <Button variant="secondary" loading={busy === u.id} onClick={() => act(u, 'reactivate')}>Réactiver</Button>
                    : <Button variant="danger-ghost" loading={busy === u.id} onClick={() => act(u, 'suspend')}>Suspendre</Button>)}</td></tr>))}</tbody></table></div>
          )}
        </Card>
        <Card title="Journal d'audit">
          <p className="small">Chaque action sensible est enregistrée dans un journal chaîné par SHA-256 : une entrée modifiée casse la chaîne.</p>
          <Button variant="secondary" onClick={verify}>Vérifier l'intégrité</Button>
          {audit && <p className={audit.intact ? 'success' : 'error'} role="status" data-testid="audit-result">
            {audit.intact ? `Chaîne intacte : ${audit.entries} entrées vérifiées` : `Chaîne rompue à l'entrée n° ${audit.first_altered_id}`}
            <span className="muted small"> · {new Date(audit.checked_at + 'Z').toLocaleTimeString('fr-FR')}</span></p>}
        </Card>
      </div>
      <Card title="Alertes de sécurité (30 derniers jours)">
        {alerts.loading ? <Spinner /> : (alerts.data || []).length === 0 ? <p className="muted">Aucune alerte.</p> : (
          <div className="table-scroll"><table className="table" data-testid="admin-alerts"><thead><tr><th>Date</th><th>Événement</th><th>Compte</th><th>Gravité</th></tr></thead>
            <tbody>{alerts.data.slice(0, 15).map((a) => <tr key={a.id}><td className="small">{new Date(a.at + 'Z').toLocaleString('fr-FR')}</td><td>{a.label}</td><td>{a.account}</td><td className={`sev-${a.severity}`}>{a.severity}</td></tr>)}</tbody></table></div>
        )}
      </Card>
    </section>
  )
}

function AiCard() {
  const cfg = useConfig()
  if (!cfg) return null
  const order = cfg.llm_providers || []
  return (
    <Card title="Intelligence artificielle et sources">
      <ul className="list">
        <li><div><b>Fournisseur principal</b><p className="muted small">{cfg.llm_primary ? `${PROVIDER[cfg.llm_primary]} — modèle ${cfg.llm_models?.[cfg.llm_primary] || '—'}` : 'Aucun LLM configuré : les agents utilisent leurs règles'}</p></div>
          <Badge tone={cfg.llm_primary ? 'good' : 'neutral'}>{cfg.llm_primary ? 'actif' : 'règles'}</Badge></li>
        <li><div><b>Ordre de secours</b><p className="muted small">{[...(cfg.llm_order || order).map((p) => `${PROVIDER[p]}${order.includes(p) ? '' : ' (clé absente)'}`), 'règles'].join(' → ')}</p></div></li>
        <li><div><b>Recherche web (Reputation, Trend)</b><p className="muted small">Tavily {cfg.tavily_configured ? 'configuré' : 'non configuré'}</p></div>
          <Badge tone={cfg.tavily_configured ? 'good' : 'neutral'}>{cfg.tavily_configured ? 'actif' : 'absent'}</Badge></li>
        <li><div><b>E-mails (confirmation, réinitialisation)</b><p className="muted small">{{ smtp: 'Envoi réel par SMTP', demo_outbox: 'Boîte d\'envoi de démonstration (aucun e-mail réel)', indisponible: 'SMTP non configuré : aucun e-mail ne peut partir' }[cfg.email_delivery] || '—'}</p></div>
          <Badge tone={cfg.email_delivery === 'smtp' ? 'good' : 'neutral'}>{{ smtp: 'actif', demo_outbox: 'démo', indisponible: 'absent' }[cfg.email_delivery] || '—'}</Badge></li>
        <li><div><b>Mode</b><p className="muted small">{cfg.mode === 'demo' ? 'Démonstration : données fictives signalées partout' : 'Réel : données collectées en direct, sources et dates affichées'}</p></div></li>
      </ul>
      <p className="muted small">La méthode réellement utilisée (LLM ou règles) est indiquée sur chaque agent, niche et planning. Les clés restent sur le serveur.</p>
    </Card>
  )
}

export default function Settings() {
  const { user } = useAuth()
  const sessions = useAsync(() => auth.sessions(), [])
  const businesses = useAsync(() => api.businesses(), [])
  const [pw, setPw] = useState({ current: '', next: '' })
  const [del, setDel] = useState('')
  const toast = useToast()
  const navigate = useNavigate()
  const changePw = async (e) => {
    e.preventDefault()
    try { const r = await auth.changePassword(pw.current, pw.next); toast(r.message); setPw({ current: '', next: '' }); sessions.reload() } catch (ex) { toast(ex.message, 'error') }
  }
  const deleteAccount = async (e) => {
    e.preventDefault()
    if (!confirm('Supprimer définitivement votre compte, vos commerces, analyses et plannings ? Cette action est irréversible.')) return
    try { await auth.deleteAccount(del); toast('Compte supprimé'); navigate('/') } catch (ex) { toast(ex.message, 'error') }
  }
  return (
    <>
      <PageHead title="Paramètres" subtitle={`Compte ${user.email} · créé le ${new Date(user.created_at + 'Z').toLocaleDateString('fr-FR')}`} />
      <div className="grid-2">
        <Card title="Mot de passe">
          <form className="form" onSubmit={changePw}>
            <Field label="Mot de passe actuel"><input type="password" required autoComplete="current-password" value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></Field>
            <Field label="Nouveau mot de passe" hint="12 caractères minimum. Les autres sessions seront fermées."><input type="password" required minLength={12} autoComplete="new-password" value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></Field>
            <Button type="submit">Changer le mot de passe</Button>
          </form>
        </Card>
        <Card title="Sessions actives">
          {sessions.loading ? <Spinner /> : (
            <ul className="list">{(sessions.data || []).map((s) => (
              <li key={s.id}><div><b>{deviceLabel(s.user_agent)}</b>{s.current && <> <Badge tone="good">cette session</Badge></>}
                <p className="muted small">Ouverte le {new Date(s.created_at + 'Z').toLocaleString('fr-FR')} · expire le {new Date(s.expires_at + 'Z').toLocaleDateString('fr-FR')}</p></div>
                {!s.current && <Button variant="ghost" onClick={async () => { await auth.revokeSession(s.id); toast('Session fermée'); sessions.reload() }}>Fermer</Button>}</li>))}</ul>
          )}
          <p className="muted small">Sécurité : mots de passe hachés (Argon2id), e-mail chiffré (AES-256-GCM), sessions de 15 minutes renouvelées automatiquement, verrouillage après 5 échecs.</p>
        </Card>
      </div>
      <AiCard />
      <Card title="Comptes Instagram connectés">
        {businesses.loading ? <Spinner /> : (
          <ul className="list">{(businesses.data || []).map((b) => (
            <li key={b.id}><div><b>{b.name}</b><p className="muted small">{b.instagram?.connected ? `Connecté${b.instagram.is_demo ? ' (démonstration)' : ''} · permissions : ${b.instagram.scopes}` : 'Non connecté'}</p></div>
              {b.instagram?.connected && <Button variant="ghost" onClick={async () => { await api.instagramRevoke(b.id); toast('Accès révoqué, jetons supprimés'); businesses.reload() }}>Révoquer</Button>}</li>))}</ul>
        )}
      </Card>
      {user.role === 'admin' && <AdminSection />}
      <Card title="Supprimer le compte" className="danger-zone">
        <form className="form row-form" onSubmit={deleteAccount}>
          <Field label="Confirmez avec votre mot de passe"><input type="password" required value={del} onChange={(e) => setDel(e.target.value)} /></Field>
          <Button type="submit" variant="danger">Supprimer définitivement</Button>
        </form>
      </Card>
    </>
  )
}
