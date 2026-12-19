import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Badge, Button, Card, DemoBadge, Empty, Field, PageHead, Spinner, useAsync, useConfig, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'

const EMPTY = { name: '', address: '', city: '', service_type: '', avg_price: '', highlights: '' }
const STATUS = { done: ['Terminée', 'good'], running: ['En cours', 'info'], pending: ['En attente', 'info'], failed: ['Échec', 'bad'] }

function BusinessForm({ initial = EMPTY, onSubmit, submitLabel, onCancel }) {
  const [f, setF] = useState({ ...EMPTY, ...initial, avg_price: initial.avg_price ?? '' })
  const [loading, setLoading] = useState(false)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const submit = async (e) => {
    e.preventDefault(); setLoading(true)
    const body = { ...f, avg_price: f.avg_price === '' ? null : Number(f.avg_price) }
    try { await onSubmit(body) } finally { setLoading(false) }
  }
  return (
    <form className="form grid-form" onSubmit={submit}>
      <Field label="Nom du commerce *"><input required value={f.name} onChange={set('name')} placeholder="Ex. Dar Tajine" /></Field>
      <Field label="Type de service *" hint="Ex. restaurant marocain, salon de beauté, salle de sport">
        <input required value={f.service_type} onChange={set('service_type')} list="types" />
      </Field>
      <datalist id="types">{['Restaurant', 'Café', 'Salon de beauté', 'Coiffeur', 'Salle de sport', 'Boulangerie', 'Boutique de vêtements'].map((t) => <option key={t} value={t} />)}</datalist>
      <Field label="Adresse ou quartier *"><input required value={f.address} onChange={set('address')} placeholder="Ex. Boulevard Zerktouni, Maârif" /></Field>
      <Field label="Ville"><input value={f.city} onChange={set('city')} placeholder="Ex. Casablanca" /></Field>
      <Field label="Prix moyen (DH) — facultatif"><input type="number" min="0" value={f.avg_price} onChange={set('avg_price')} /></Field>
      <Field label="Produits ou services phares — facultatif"><input value={f.highlights} onChange={set('highlights')} placeholder="Ex. tajine, couscous du vendredi" /></Field>
      <div className="form-actions">
        {onCancel && <Button type="button" variant="ghost" onClick={onCancel}>Annuler</Button>}
        <Button type="submit" loading={loading}>{submitLabel}</Button>
      </div>
    </form>
  )
}

function InstagramBlock({ b, reload }) {
  const cfg = useConfig()
  const toast = useToast()
  const ig = b.instagram || {}
  const connect = async () => {
    try {
      if (cfg?.mode === 'demo' && !cfg.instagram_configured) { await api.instagramDemo(b.id); toast('Compte Instagram de démonstration connecté'); return reload() }
      const { authorize_url } = await api.instagramConnect(b.id)
      sessionStorage.setItem('ig_business', b.id)
      window.location.href = authorize_url
    } catch (e) { toast(e.message, 'error') }
  }
  const revoke = async () => {
    if (!confirm('Révoquer l\'accès Instagram ? Les jetons seront supprimés et la collecte s\'arrêtera.')) return
    await api.instagramRevoke(b.id); toast('Accès Instagram révoqué'); reload()
  }
  return (
    <div className="ig-block">
      <div>
        <b>Instagram</b> <span className="muted">(facultatif, lecture seule)</span>
        <p className="muted small">{ig.connected ? `Connecté le ${new Date(ig.connected_at).toLocaleDateString('fr-FR')}` : 'Non connecté : l\'analyse fonctionne sans, à partir des données publiques.'}</p>
      </div>
      {ig.connected ? <div className="row">{ig.is_demo && <DemoBadge />}<Button variant="ghost" onClick={revoke}>Révoquer</Button></div>
        : <Button variant="secondary" onClick={connect}>{cfg?.mode === 'demo' && !cfg?.instagram_configured ? 'Connecter un compte de démonstration' : 'Connecter Instagram'}</Button>}
    </div>
  )
}

function BusinessCard({ b, reload }) {
  const [editing, setEditing] = useState(false)
  const [language, setLanguage] = useState('fr')
  const [starting, setStarting] = useState(false)
  const analyses = useAsync(() => api.analyses(b.id), [b.id])
  const navigate = useNavigate()
  const toast = useToast()
  const start = async () => {
    setStarting(true)
    try { const a = await api.startAnalysis(b.id, language); navigate(`/app/analyses/${a.id}/progression`) } catch (e) { toast(e.message, 'error') } finally { setStarting(false) }
  }
  const remove = async () => {
    if (!confirm(`Supprimer « ${b.name} » et toutes ses analyses ?`)) return
    await api.deleteBusiness(b.id); toast('Commerce supprimé'); reload()
  }
  return (
    <Card title={b.name} action={<div className="row"><Button variant="ghost" onClick={() => setEditing(!editing)}>{editing ? 'Fermer' : 'Modifier'}</Button><Button variant="danger-ghost" onClick={remove}>Supprimer</Button></div>}>
      {editing ? (
        <BusinessForm initial={b} submitLabel="Enregistrer" onCancel={() => setEditing(false)}
          onSubmit={async (body) => { await api.updateBusiness(b.id, body); toast('Fiche mise à jour'); setEditing(false); reload() }} />
      ) : (
        <dl className="facts">
          <div><dt>Service</dt><dd>{b.service_type}</dd></div>
          <div><dt>Adresse</dt><dd>{b.address}{b.city && `, ${b.city}`}</dd></div>
          <div><dt>Prix moyen</dt><dd>{b.avg_price != null ? `${b.avg_price} DH` : '—'}</dd></div>
          <div><dt>Produits phares</dt><dd>{b.highlights || '—'}</dd></div>
          <div><dt>Géolocalisation</dt><dd>{b.lat != null ? `${b.lat.toFixed(4)}, ${b.lon.toFixed(4)}` : 'faite au lancement de l\'analyse'}</dd></div>
        </dl>
      )}
      <InstagramBlock b={b} reload={reload} />
      <div className="launch">
        <label className="inline-field">Langue des légendes
          <select value={language} onChange={(e) => setLanguage(e.target.value)}><option value="fr">Français</option><option value="ar">العربية (arabe)</option></select>
        </label>
        <Button onClick={start} loading={starting}>Lancer l'analyse</Button>
      </div>
      <h3 className="h3">Analyses</h3>
      {analyses.loading ? <Spinner /> : !analyses.data?.length ? <Empty>Aucune analyse pour l'instant.</Empty> : (
        <ul className="list">
          {analyses.data.map((a) => (
            <li key={a.id}>
              <Link to={a.status === 'done' || a.status === 'failed' ? `/app/analyses/${a.id}` : `/app/analyses/${a.id}/progression`}>
                {new Date(a.started_at + 'Z').toLocaleString('fr-FR')}
              </Link>
              <span className="row"><Badge tone={STATUS[a.status]?.[1]}>{STATUS[a.status]?.[0] || a.status}</Badge>
                {a.duration_s != null && <span className="muted small">{a.duration_s.toFixed(1)} s</span>}{a.mode === 'demo' && <DemoBadge />}</span>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

export default function Business() {
  const list = useAsync(() => api.businesses(), [])
  const [creating, setCreating] = useState(false)
  const toast = useToast()
  const cfg = useConfig()
  if (list.loading) return <Spinner />
  const businesses = list.data || []
  const showForm = creating || businesses.length === 0
  return (
    <>
      <PageHead title="Mon commerce" subtitle="Trois informations suffisent : le nom, l'adresse et le type de service.">
        {!showForm && <Button onClick={() => setCreating(true)}>Ajouter un commerce</Button>}
      </PageHead>
      {cfg?.mode === 'demo' && <div className="notice notice-demo">Mode démonstration : les lieux, concurrents, avis et tendances affichés sont <b>fictifs</b> et marqués « Données de démonstration ».</div>}
      {showForm && (
        <Card title="Nouveau commerce">
          <BusinessForm submitLabel="Enregistrer le commerce" onCancel={businesses.length ? () => setCreating(false) : undefined}
            onSubmit={async (body) => { await api.createBusiness(body); toast('Commerce enregistré'); setCreating(false); list.reload() }} />
        </Card>
      )}
      {businesses.map((b) => <BusinessCard key={b.id} b={b} reload={list.reload} />)}
    </>
  )
}
