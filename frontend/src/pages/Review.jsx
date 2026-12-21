import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Badge, Button, Card, DemoBadge, Field, PageHead, Spinner, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'
import { methodLabel } from './Plan.jsx'

const STEPS = [['results_collector', 'Collecte des résultats'], ['performance_checker', 'Performance Checker'],
  ['content_creator', 'Content Creator'], ['validate', 'Validation']]

function NicheDecision({ plan, niche, decision, onDecided }) {
  const [mode, setMode] = useState(null)
  const [label, setLabel] = useState('')
  const [busy, setBusy] = useState(false)
  const toast = useToast()
  const send = async (d) => {
    setBusy(true)
    try {
      const r = await api.nicheDecision(plan.id, d, d === 'reviser' ? label : undefined)
      onDecided(r); toast(d === 'valider' ? 'Niche validée' : 'Niche révisée'); setMode(null)
    } catch (e) { toast(e.message, 'error') } finally { setBusy(false) }
  }
  return (
    <Card title="Niche principale">
      <p className="lead-sm"><b>{niche?.label || '—'}</b> {decision && <Badge tone={decision.decision === 'valider' ? 'good' : 'info'}>{decision.decision === 'valider' ? 'validée' : 'révisée'}</Badge>}</p>
      {decision?.decision === 'reviser' && <p className="muted small">Ancienne niche : {decision.previous}</p>}
      {mode === 'reviser' ? (
        <form className="form row-form" onSubmit={(e) => { e.preventDefault(); send('reviser') }}>
          <Field label="Nouvelle niche principale"><input required minLength={3} maxLength={200} value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Ex. salariés des bureaux du quartier" /></Field>
          <Button type="submit" loading={busy}>Enregistrer la révision</Button>
          <Button type="button" variant="ghost" onClick={() => setMode(null)}>Annuler</Button>
        </form>
      ) : (
        <div className="row">
          <Button variant="secondary" onClick={() => send('valider')} loading={busy}>Valider la niche</Button>
          <Button variant="ghost" onClick={() => setMode('reviser')}>Réviser la niche</Button>
        </div>
      )}
    </Card>
  )
}

function ReviewView({ review, plan, nextPlanId, timings, niche, decision, setDecision }) {
  const byId = Object.fromEntries(plan.posts.map((p) => [p.id, p]))
  const [gen, setGen] = useState(false)
  const toast = useToast()
  const navigate = useNavigate()
  const col = review.collect
  const next = async () => {
    setGen(true)
    try {
      const np = await api.regeneratePlan(plan.analysis_id, plan.language, plan.id)
      toast('Planning suivant généré'); navigate(`/app/plans/${np.id}`)
    } catch (e) { toast(e.message, 'error') } finally { setGen(false) }
  }
  return (
    <>
      <Card title="Ce qui s'est passé cette semaine">
        <p className="lead-sm">{review.summary}</p>
        <div className="kpis">
          <div><span>Clients venus avec un code</span><b>{review.total_promo_uses}</b></div>
          <div><span>Taux d'engagement moyen</span><b>{review.avg_engagement_rate != null ? `${review.avg_engagement_rate} %` : 'non calculable'}</b></div>
          <div><span>Meilleures publications</span><b>{review.best_posts.map((id) => byId[id]?.day).join(', ') || '—'}</b></div>
          <div><span>Analyse</span><b>{methodLabel(review.generator)}</b></div>
        </div>
        {col && <p className="muted small">Collecte : {col.posts_with_results}/{col.posts} publications renseignées, {col.posts_with_views} avec des vues ; {col.instagram ? (col.instagram.connected ? `statistiques Instagram lues (${col.instagram.posts_analyzed} publications)` : `Instagram : ${col.instagram.message || 'indisponible'}`) : 'Instagram non connecté'}.</p>}
        {timings && (
          <ol className="flow-steps">
            {STEPS.map(([k, name]) => { const t = timings[k]; return t ? <li key={k} className={`s-${t.status}`}><b>{name}</b><span>{t.duration_s?.toFixed(2)} s · {t.method || 'échec'}</span></li> : null })}
          </ol>
        )}
      </Card>
      <div className="grid-2">
        <Card title="Recommandations"><ul>{review.recommendations.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
        <Card title="Consignes pour la semaine suivante"><ul>{review.instructions_for_next.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
      </div>
      <Card title="Classement des publications">
        <table className="table"><thead><tr><th>Jour</th><th>Plateforme</th><th>Format</th><th>Clients</th><th>Engagement</th><th>Score</th></tr></thead>
          <tbody>{review.scores.map((s) => <tr key={s.post_id}><td>{s.day}</td><td>{s.platform}</td><td>{s.format}</td><td>{s.promo_uses}</td><td>{s.engagement_rate != null ? `${s.engagement_rate} %` : '—'}</td><td>{s.score}</td></tr>)}</tbody></table>
        <p className="muted small">Score = clients venus × 10 + taux d'engagement (calcul Python). « — » : vues inconnues ou nulles, le taux n'est pas calculé.</p>
      </Card>
      <NicheDecision plan={plan} niche={niche} decision={decision} onDecided={(r) => setDecision({ decision: r.decision, previous: r.niche.previous, label: r.niche.label })} />
      <div className="cta-bar">
        <span>{nextPlanId ? 'Un planning ajusté selon ce bilan a été généré automatiquement.' : 'Générez le planning de la semaine suivante à partir de ce bilan.'}{decision?.decision === 'reviser' && ' La niche révisée sera prise en compte.'}</span>
        <div className="row">
          {nextPlanId && <Link className="btn btn-secondary" to={`/app/plans/${nextPlanId}`}>Voir le planning ajusté</Link>}
          <Button onClick={next} loading={gen}>Générer le planning suivant</Button>
        </div>
      </div>
    </>
  )
}

export default function Review() {
  const { id } = useParams()
  const [plan, setPlan] = useState(null)
  const [niche, setNiche] = useState(null)
  const [decision, setDecision] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  const toast = useToast()
  const loaded = useRef(false)
  useEffect(() => {
    if (loaded.current) return
    loaded.current = true
    api.plan(id).then(async (p) => {
      setPlan(p)
      if (p.review?.review) setResult({ review: p.review.review, next_plan_id: null, timings: p.review.timings })
      setDecision(p.review?.niche_decision || null)
      const a = await api.analysis(p.analysis_id)
      setNiche(a.niches.find((n) => n.id === p.niche_id) || a.niches[0])
    }).catch((e) => setError(e.message))
  }, [id])
  useEffect(() => { if (decision?.label && niche) setNiche({ ...niche, label: decision.label }) }, [decision]) // eslint-disable-line
  const run = async () => {
    setRunning(true); setError('')
    try { const r = await api.review(id); setResult(r); toast('Bilan généré et planning suivant ajusté') } catch (e) { setError(e.message) } finally { setRunning(false) }
  }
  if (!plan && !error) return <Spinner />
  return (
    <>
      <PageHead title="Bilan hebdomadaire" subtitle="Collecte des résultats, analyse par l'agent Performance Checker, puis ajustement de la semaine suivante par l'agent Content Creator."
        back={{ to: `/app/plans/${id}/resultats`, label: 'Résultats' }}>
        {plan?.is_demo && <DemoBadge />}
        {!result && <Button onClick={run} loading={running}>Générer le bilan</Button>}
      </PageHead>
      {error && <div className="notice notice-warn" role="alert">{error}</div>}
      {result && plan && <ReviewView review={result.review} plan={plan} nextPlanId={result.next_plan_id} timings={result.timings}
        niche={niche} decision={decision} setDecision={setDecision} />}
      {!result && !error && <Card><p>Le bilan utilise les codes promo et statistiques saisis dans « Résultats » et, si Instagram est connecté, les statistiques du compte.</p></Card>}
    </>
  )
}
