import { useEffect, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Button, Card, PageHead, Spinner, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'

function ReviewView({ review, plan, nextPlanId }) {
  const byId = Object.fromEntries(plan.posts.map((p) => [p.id, p]))
  return (
    <>
      <Card title="Ce qui s'est passé cette semaine">
        <p className="lead-sm">{review.summary}</p>
        <div className="kpis">
          <div><span>Clients venus avec un code</span><b>{review.total_promo_uses}</b></div>
          <div><span>Niche principale</span><b>{review.niche_confirmed ? 'confirmée' : 'à confirmer'}</b></div>
          <div><span>Meilleures publications</span><b>{review.best_posts.map((id) => byId[id]?.day).join(', ') || '—'}</b></div>
          <div><span>Analyse</span><b>{review.generator}</b></div>
        </div>
      </Card>
      <div className="grid-2">
        <Card title="Recommandations"><ul>{review.recommendations.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
        <Card title="Consignes pour la semaine suivante"><ul>{review.instructions_for_next.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
      </div>
      <Card title="Classement des publications">
        <table className="table"><thead><tr><th>Jour</th><th>Plateforme</th><th>Format</th><th>Clients</th><th>Engagement</th><th>Score</th></tr></thead>
          <tbody>{review.scores.map((s) => <tr key={s.post_id}><td>{s.day}</td><td>{s.platform}</td><td>{s.format}</td><td>{s.promo_uses}</td><td>{s.engagement_rate != null ? `${s.engagement_rate} %` : '—'}</td><td>{s.score}</td></tr>)}</tbody></table>
        <p className="muted small">Score = clients venus × 10 + taux d'engagement (calcul Python).</p>
      </Card>
      {nextPlanId && <div className="cta-bar"><span>Le planning de la semaine suivante a été ajusté selon ce bilan.</span><Link className="btn btn-primary" to={`/app/plans/${nextPlanId}`}>Voir le nouveau planning</Link></div>}
    </>
  )
}

export default function Review() {
  const { id } = useParams()
  const [plan, setPlan] = useState(null)
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [running, setRunning] = useState(false)
  const toast = useToast()
  const loaded = useRef(false)
  useEffect(() => {
    if (loaded.current) return
    loaded.current = true
    api.plan(id).then((p) => { setPlan(p); if (p.review?.review) setResult({ review: p.review.review, next_plan_id: null }) }).catch((e) => setError(e.message))
  }, [id])
  const run = async () => {
    setRunning(true); setError('')
    try { const r = await api.review(id); setResult(r); toast('Bilan généré et planning suivant ajusté') } catch (e) { setError(e.message) } finally { setRunning(false) }
  }
  if (!plan && !error) return <Spinner />
  return (
    <>
      <PageHead title="Bilan hebdomadaire" subtitle="L'agent Performance Checker analyse vos résultats puis l'agent Content Creator ajuste la semaine suivante."
        back={{ to: `/app/plans/${id}/resultats`, label: 'Résultats' }}>
        {!result && <Button onClick={run} loading={running}>Générer le bilan</Button>}
      </PageHead>
      {error && <div className="notice notice-warn" role="alert">{error}</div>}
      {result && plan && <ReviewView review={result.review} plan={plan} nextPlanId={result.next_plan_id} />}
      {!result && !error && <Card><p>Le bilan utilise les codes promo et statistiques saisis dans « Résultats ».</p></Card>}
    </>
  )
}
