import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Button, Card, PageHead, Spinner } from '../components/ui.jsx'
import { api } from '../services/api.js'

const STEPS = [
  ['geocode', 'Géolocalisation', 'Position du commerce'],
  ['geo_zone', 'Geo-Zone', 'Qui fréquente le quartier'],
  ['competitor', 'Competitor', 'Concurrents à moins de 1 km'],
  ['reputation', 'Reputation', 'Avis et mentions publics'],
  ['calendar', 'Calendar', 'Occasions des 3 prochaines semaines'],
  ['trend', 'Trend', 'Tendances du secteur'],
  ['performance', 'Performance Analyst', 'Statistiques Instagram'],
  ['audience_discovery', 'Audience Discovery', 'Choix de la niche cible'],
  ['content_creator', 'Content Creator', 'Rédaction des 7 publications'],
  ['validate', 'Validation', 'Contrôle du planning'],
]
const ICON = { pending: '○', running: '◌', done: '✓', failed: '!' }

export default function AnalysisRun() {
  const { id } = useParams()
  const [a, setA] = useState(null)
  const [elapsed, setElapsed] = useState(0)
  const navigate = useNavigate()
  useEffect(() => {
    let stop = false
    const t0 = Date.now()
    const tick = async () => {
      try {
        const data = await api.analysis(id)
        if (stop) return
        setA(data)
        if (data.status === 'done' || data.status === 'failed') return
      } catch { /* nouvelle tentative */ }
      if (!stop) setTimeout(tick, 1000)
    }
    tick()
    const timer = setInterval(() => setElapsed(Math.round((Date.now() - t0) / 1000)), 1000)
    return () => { stop = true; clearInterval(timer) }
  }, [id])
  if (!a) return <Spinner />
  const finished = a.status === 'done' || a.status === 'failed'
  return (
    <>
      <PageHead title="Analyse en cours" subtitle="Les six agents de collecte travaillent en parallèle, puis la niche et le planning sont construits."
        back={{ to: '/app', label: 'Mon commerce' }} />
      <Card>
        <ol className="agent-steps">
          {STEPS.map(([key, name, desc]) => {
            const p = a.progress?.[key] || { status: 'pending' }
            return (
              <li key={key} className={`agent-step s-${p.status}`} data-agent={key}>
                <span className="agent-icon" aria-hidden>{ICON[p.status] || '○'}</span>
                <div><b>{name}</b><span className="muted"> — {desc}</span>{p.message && <p className="agent-msg">{p.message}</p>}</div>
                <span className="agent-status">{{ pending: 'en attente', running: 'en cours…', done: 'terminé', failed: 'en échec' }[p.status]}</span>
              </li>
            )
          })}
        </ol>
        <div className="run-foot">
          <span className="muted">{finished ? `Durée mesurée : ${a.duration_s?.toFixed(1)} s` : `Temps écoulé : ${elapsed} s`}</span>
          {finished && <Button onClick={() => navigate(`/app/analyses/${id}`)}>{a.status === 'done' ? 'Voir le rapport' : 'Voir les erreurs'}</Button>}
        </div>
        {a.errors?.length > 0 && <p className="muted small">Certains agents ont échoué : leurs données manquent, les autres résultats restent valables. <Link to={`/app/analyses/${id}`}>Détails</Link></p>}
      </Card>
    </>
  )
}
