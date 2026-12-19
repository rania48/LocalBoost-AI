import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../components/Layout.jsx'
import { Badge, Button, Card, Field, PageHead, Spinner, useAsync, useToast } from '../components/ui.jsx'
import { api, auth } from '../services/api.js'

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
              <li key={s.id}><div><b>{s.user_agent.split(' ').slice(-1)[0] || 'Navigateur'}</b>{s.current && <> <Badge tone="good">cette session</Badge></>}
                <p className="muted small">Ouverte le {new Date(s.created_at + 'Z').toLocaleString('fr-FR')} · expire le {new Date(s.expires_at + 'Z').toLocaleDateString('fr-FR')}</p></div>
                {!s.current && <Button variant="ghost" onClick={async () => { await auth.revokeSession(s.id); toast('Session fermée'); sessions.reload() }}>Fermer</Button>}</li>))}</ul>
          )}
          <p className="muted small">Sécurité : mots de passe hachés (Argon2id), e-mail chiffré (AES-256-GCM), sessions de 15 minutes renouvelées automatiquement, verrouillage après 5 échecs.</p>
        </Card>
      </div>
      <Card title="Comptes Instagram connectés">
        {businesses.loading ? <Spinner /> : (
          <ul className="list">{(businesses.data || []).map((b) => (
            <li key={b.id}><div><b>{b.name}</b><p className="muted small">{b.instagram?.connected ? `Connecté${b.instagram.is_demo ? ' (démonstration)' : ''} · permissions : ${b.instagram.scopes}` : 'Non connecté'}</p></div>
              {b.instagram?.connected && <Button variant="ghost" onClick={async () => { await api.instagramRevoke(b.id); toast('Accès révoqué, jetons supprimés'); businesses.reload() }}>Révoquer</Button>}</li>))}</ul>
        )}
      </Card>
      <Card title="Supprimer le compte" className="danger-zone">
        <form className="form row-form" onSubmit={deleteAccount}>
          <Field label="Confirmez avec votre mot de passe"><input type="password" required value={del} onChange={(e) => setDel(e.target.value)} /></Field>
          <Button type="submit" variant="danger">Supprimer définitivement</Button>
        </form>
      </Card>
    </>
  )
}
