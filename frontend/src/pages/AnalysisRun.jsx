import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Badge, Button, Card, DemoBadge, PageHead, Spinner } from '../components/ui.jsx'
import { api } from '../services/api.js'

// Ordre d'affichage = ordre du graphe LangGraph : géocodage, 6 collecteurs en parallèle, niche, contenu, validation.
const AGENTS = [
  ['geocode', 'Géolocalisation', 'Position du commerce', 'Étape 1'],
  ['geo_zone', 'Geo-Zone', 'Lieux et publics du quartier', 'En parallèle'],
  ['competitor', 'Competitor', 'Concurrents à moins de 1 km', 'En parallèle'],
  ['reputation', 'Reputation', 'Avis et mentions publics', 'En parallèle'],
  ['calendar', 'Calendar', 'Occasions des 3 prochaines semaines', 'En parallèle'],
  ['trend', 'Trend', 'Tendances du secteur', 'En parallèle'],
  ['performance', 'Performance Analyst', 'Statistiques Instagram', 'En parallèle'],
  ['audience_discovery', 'Audience Discovery', 'Choix de la niche cible', 'Étape 3'],
  ['content_creator', 'Content Creator', 'Rédaction des 7 publications', 'Étape 4'],
  ['validate', 'Validation', 'Contrôle du planning', 'Étape 5'],
]
const STATUS = { pending: 'En attente', running: 'En cours', done: 'Terminé', failed: 'En échec' }
const TONE = { pending: 'neutral', running: 'info', done: 'good', failed: 'bad' }

function AgentCard({ id, name, desc, stage, p, now }) {
  const status = p?.status || 'pending'
  const live = status === 'running' && p.start ? Math.max(0, now / 1000 - p.start) : null
  return (
    <article className={`agent-card a-${status}`} data-agent={id} aria-label={`${name} : ${STATUS[status]}`}>
      <header>
        <div><b>{name}</b><span className="muted small">{stage}</span></div>
        <Badge tone={TONE[status]}>{STATUS[status]}</Badge>
      </header>
      <p className="muted small">{desc}</p>
      <div className={`agent-bar bar-${status}`} role="progressbar" aria-label={`Progression ${name}`}
        aria-valuemin={0} aria-valuemax={100} aria-valuenow={status === 'done' || status === 'failed' ? 100 : status === 'running' ? 50 : 0}><span /></div>
      <dl className="agent-meta">
        <div><dt>Durée</dt><dd>{p?.duration_s != null ? `${p.duration_s.toFixed(2)} s` : live != null ? `${live.toFixed(0)} s…` : '—'}</dd></div>
        <div><dt>Méthode</dt><dd>{p?.method || '—'}</dd></div>
      </dl>
      {status === 'done' && p.summary && <p className="agent-summary">{p.summary}</p>}
      {status === 'failed' && <p className="agent-error" role="alert">{p.message}</p>}
      {p?.demo && <DemoBadge />}
    </article>
  )
}

export default function AnalysisRun() {
  const { id } = useParams()
  const [a, setA] = useState(null)
  const [now, setNow] = useState(Date.now())
  const navigate = useNavigate()
  useEffect(() => {
    let stop = false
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
    const timer = setInterval(() => setNow(Date.now()), 500)
    return () => { stop = true; clearInterval(timer) }
  }, [id])
  if (!a) return <Spinner />
  const finished = a.status === 'done' || a.status === 'failed'
  const done = AGENTS.filter(([k]) => ['done', 'failed'].includes(a.progress?.[k]?.status)).length
  const started = Math.min(...Object.values(a.progress || {}).map((p) => p.start || Infinity))
  const elapsed = Number.isFinite(started) ? Math.max(0, now / 1000 - started) : 0
  const par = a.parallelism
  return (
    <>
      <PageHead title="Analyse en cours" subtitle="Les six agents de collecte travaillent en parallèle, puis la niche et le planning sont construits."
        back={{ to: '/app', label: 'Mon commerce' }}>
        {a.mode === 'demo' && <DemoBadge />}
      </PageHead>
      <Card>
        <div className="run-head">
          <div className="run-progress" role="progressbar" aria-label="Progression globale" aria-valuemin={0} aria-valuemax={AGENTS.length} aria-valuenow={done}>
            <span style={{ width: `${(done / AGENTS.length) * 100}%` }} />
          </div>
          <span className="muted">{done}/{AGENTS.length} étapes · {finished ? `durée mesurée ${a.duration_s?.toFixed(2)} s` : `${elapsed.toFixed(0)} s écoulées`}</span>
        </div>
        <div className="agent-grid">
          {AGENTS.map(([k, name, desc, stage]) => <AgentCard key={k} id={k} name={name} desc={desc} stage={stage} p={a.progress?.[k]} now={now} />)}
        </div>
        {finished && par && (
          <p className="muted small" data-testid="parallel-proof">
            Parallélisme mesuré : les 6 collecteurs ont démarré à {(par.start_spread_s * 1000).toFixed(0)} ms d'écart ;
            durée cumulée {par.sum_s} s pour {par.wall_s} s réelles {par.parallel ? '(exécution parallèle confirmée)' : ''}.
          </p>
        )}
        <div className="run-foot">
          {a.errors?.length > 0
            ? <span className="muted small">{a.errors.length} agent(s) en échec : leurs données manquent, les autres résultats restent valables.</span>
            : <span />}
          {finished && <Button onClick={() => navigate(`/app/analyses/${id}`)}>{a.status === 'done' ? 'Voir le rapport' : 'Voir les erreurs'}</Button>}
          {!finished && <Link to="/app" className="muted small">Continuer en arrière-plan</Link>}
        </div>
      </Card>
    </>
  )
}
