import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import MapView, { CAT_LABELS } from '../components/MapView.jsx'
import { Badge, Button, Card, DemoBadge, Empty, Field, PageHead, Source, Spinner, useAsync, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'
import { methodLabel } from './Plan.jsx'

function NicheCard({ n, onSaved }) {
  const [editing, setEditing] = useState(false)
  const [label, setLabel] = useState(n.label)
  const toast = useToast()
  const save = async () => {
    try { await api.updateNiche(n.id, label); toast('Niche modifiée. Régénérez le planning pour l\'appliquer.'); setEditing(false); onSaved() } catch (e) { toast(e.message, 'error') }
  }
  return (
    <div className={`niche niche-${n.rank}`} data-testid="niche">
      <div className="niche-top"><span className="niche-rank">{n.rank === 1 ? 'Niche principale' : 'Niche secondaire'}</span>
        {n.edited_by_user && <Badge tone="info">Modifiée par vous</Badge>}</div>
      {editing ? (
        <div className="row-wrap"><input className="grow" value={label} onChange={(e) => setLabel(e.target.value)} aria-label="Nouvelle niche" />
          <Button onClick={save}>Enregistrer</Button><Button variant="ghost" onClick={() => setEditing(false)}>Annuler</Button></div>
      ) : <h3>{n.label}</h3>}
      <div className="score"><div className="bar"><i style={{ width: `${n.score}%` }} /></div><b>{n.score}/100</b><span className="muted small">score indicatif</span></div>
      <p>{n.justification}</p>
      <p className="muted small">Preuves : {n.evidence.filter((e) => !e.startsWith('générateur')).join(' · ')}</p>
      <p className="method-tag">Méthode : {methodLabel((n.evidence.find((e) => e.startsWith('générateur')) || '').replace('générateur : ', ''))}</p>
      {!editing && <Button variant="ghost" onClick={() => setEditing(true)}>Modifier la niche</Button>}
    </div>
  )
}

export default function Report() {
  const { id } = useParams()
  const { loading, data: a, error, reload } = useAsync(() => api.analysis(id), [id])
  const biz = useAsync(() => (a ? api.business(a.business_id) : Promise.resolve(null)), [a?.business_id])
  const [regen, setRegen] = useState(false)
  const toast = useToast()
  if (loading) return <Spinner />
  if (error) return <p className="error">{error.message}</p>
  const b = biz.data
  const lastPlan = a.plans.at(-1)
  const regenerate = async (language) => {
    setRegen(true)
    try { const p = await api.regeneratePlan(a.id, language); toast('Nouveau planning généré'); reload(); window.location.assign(`/app/plans/${p.id}`) } catch (e) { toast(e.message, 'error') } finally { setRegen(false) }
  }
  const perf = a.performance
  return (
    <>
      <PageHead title={`Rapport${b ? ` — ${b.name}` : ''}`} subtitle={`Analyse du ${new Date(a.started_at + 'Z').toLocaleString('fr-FR')} · durée mesurée ${a.duration_s?.toFixed(1) ?? '—'} s`}
        back={{ to: '/app', label: 'Mon commerce' }}>
        {a.mode === 'demo' && <DemoBadge />}
        {lastPlan && <Link className="btn btn-primary" to={`/app/plans/${lastPlan.id}`}>Voir le planning de la semaine</Link>}
      </PageHead>

      {a.errors.length > 0 && (
        <div className="notice notice-warn" role="alert"><b>Agents en échec</b> — ces données manquent, aucune n'a été inventée :
          <ul>{a.errors.map((e, i) => <li key={i}><b>{e.agent}</b> : {e.message}</li>)}</ul></div>
      )}

      <Card title="Votre clientèle cible" action={<div className="row"><Button variant="ghost" loading={regen} onClick={() => regenerate('fr')}>Régénérer le planning</Button><Button variant="ghost" loading={regen} onClick={() => regenerate('ar')}>Planning en arabe</Button></div>}>
        {a.niches.length ? <div className="niches">{a.niches.map((n) => <NicheCard key={n.id} n={n} onSaved={reload} />)}</div> : <Empty>Aucune niche n'a pu être déterminée.</Empty>}
      </Card>

      <Card title="Le quartier (rayon de 1 km)">
        {a.zone ? <>
          <MapView center={b} name={b?.name} places={a.zone.places} competitors={a.competitors?.competitors || []} />
          <div className="chips">{Object.entries(a.zone.counts).filter(([, v]) => v).map(([k, v]) => <span key={k} className="chip">{CAT_LABELS[k] || k} : <b>{v}</b></span>)}</div>
          <h3 className="h3">Profils de passage</h3>
          <ul className="profiles">{a.zone.profiles.map((p) => <li key={p.label}><div className="bar"><i style={{ width: `${Math.round(p.weight * 100)}%` }} /></div><b>{p.label}</b> <span className="muted">{Math.round(p.weight * 100)} %</span><p className="muted small">{p.evidence}</p></li>)}</ul>
          <Source provenance={a.zone.provenance} />
        </> : <Empty>Analyse du quartier indisponible.</Empty>}
      </Card>

      <div className="grid-2">
        <Card title="Concurrents">
          {a.competitors ? <>
            <p><b>{a.competitors.count}</b> concurrent(s) à moins de 1 km{a.competitors.nearest_m != null && <>, le plus proche à <b>{a.competitors.nearest_m} m</b></>}.
              {a.competitors.online_presence_rate != null && <> Présence en ligne déclarée : <b>{Math.round(a.competitors.online_presence_rate * 100)} %</b>.</>}</p>
            <table className="table" data-testid="competitors"><thead><tr><th>Nom</th><th>Distance</th><th>En ligne</th></tr></thead>
              <tbody>{a.competitors.competitors.slice(0, 10).map((c, i) => <tr key={i}><td>{c.name}</td><td>{c.distance_m} m</td><td>{[c.website && 'site', c.instagram && 'Instagram', c.facebook && 'Facebook'].filter(Boolean).join(', ') || '—'}</td></tr>)}</tbody></table>
            <h3 className="h3">Opportunités</h3><ul>{a.competitors.opportunities.map((o, i) => <li key={i}>{o}</li>)}</ul>
            <Source provenance={a.competitors.provenance} />
          </> : <Empty>Analyse des concurrents indisponible.</Empty>}
        </Card>
        <Card title="Réputation en ligne">
          {a.reputation ? <>
            <p>{a.reputation.summary}</p>
            {a.reputation.strengths.length > 0 && <><h3 className="h3">Points forts</h3><ul>{a.reputation.strengths.map((p, i) => <li key={i}>{p.text} <a href={p.source_url} target="_blank" rel="noreferrer">source</a></li>)}</ul></>}
            {a.reputation.weaknesses.length > 0 && <><h3 className="h3">Points faibles</h3><ul>{a.reputation.weaknesses.map((p, i) => <li key={i}>{p.text} <a href={p.source_url} target="_blank" rel="noreferrer">source</a></li>)}</ul></>}
            {a.reputation.sources.length > 0 && <details><summary>Sources ({a.reputation.sources.length})</summary><ul>{a.reputation.sources.map((s, i) => <li key={i}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>{s.published_date && ` · ${s.published_date}`}</li>)}</ul></details>}
            <Source provenance={a.reputation.provenance} /><p className="muted small">Analyse : {methodLabel(a.reputation.generator)}</p>
          </> : <Empty>Recherche de réputation indisponible.</Empty>}
        </Card>
      </div>

      <div className="grid-2">
        <Card title="Occasions des 3 prochaines semaines">
          {a.calendar ? (a.calendar.occasions.length ? <ul className="occasions">{a.calendar.occasions.map((o, i) => (
            <li key={i}><span className="date">{new Date(o.date).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })}</span>
              <div><b>{o.name}</b> <Badge tone={o.kind === 'religieuse' ? 'info' : 'neutral'}>{o.kind}</Badge><p className="muted small">{o.idea}</p></div></li>))}</ul>
            : <Empty>Aucune occasion particulière sur la période.</Empty>) : <Empty>Calendrier indisponible.</Empty>}
          {a.calendar && <Source provenance={a.calendar.provenance} />}
        </Card>
        <Card title="Tendances du secteur">
          {a.trends ? (a.trends.trends.length ? <ul>{a.trends.trends.map((t, i) => <li key={i}><b>{t.title}</b>{t.format && <Badge>{t.format}</Badge>}<p className="muted small">{t.description} <a href={t.source_url} target="_blank" rel="noreferrer">source</a></p></li>)}</ul>
            : <Empty>Aucune tendance exploitable trouvée.</Empty>) : <Empty>Recherche de tendances indisponible.</Empty>}
          {a.trends && <><Source provenance={a.trends.provenance} /><p className="muted small">Analyse : {methodLabel(a.trends.generator)}</p></>}
        </Card>
      </div>

      <Card title="Performances Instagram">
        {!perf ? <Empty>Analyse Instagram indisponible.</Empty> : !perf.connected ? <Empty>{perf.message}</Empty> : <>
          {perf.provenance?.demo && <DemoBadge />}
          <div className="kpis">
            <div><span>Publications analysées</span><b>{perf.posts_analyzed}</b></div>
            <div><span>Engagement moyen</span><b>{perf.avg_engagement_rate ?? '—'} %</b></div>
            <div><span>Meilleur format</span><b>{perf.best_format ?? '—'}</b></div>
            <div><span>Meilleure heure</span><b>{perf.best_hour != null ? `${perf.best_hour} h` : '—'}</b></div>
          </div>
          <div className="chart" data-testid="chart-format">
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={perf.by_format}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="key" /><YAxis unit=" %" />
                <Tooltip formatter={(v) => [`${v} %`, 'Engagement moyen']} /><Bar dataKey="avg_engagement_rate" fill="#1F6F5B" radius={[6, 6, 0, 0]} /></BarChart>
            </ResponsiveContainer>
          </div>
          <p className="muted small">Taux d'engagement = (likes + commentaires + partages) / vues × 100, calculé seulement quand les vues sont connues.</p>
          <Source provenance={perf.provenance} />
        </>}
      </Card>

      {a.parallelism && <p className="muted small">Exécution des 6 agents de collecte : {a.parallelism.parallel ? 'en parallèle' : 'séquentielle'} — durée cumulée {a.parallelism.sum_s} s, durée réelle {a.parallelism.wall_s} s.</p>}
    </>
  )
}
