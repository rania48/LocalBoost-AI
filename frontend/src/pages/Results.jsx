import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'

// Taux d'engagement = (likes + commentaires + partages) / vues × 100, seulement si les vues sont connues et > 0.
export function engagement(r) {
  if (!r || !r.views) return null
  return Math.round((((r.likes || 0) + (r.comments || 0) + (r.shares || 0)) / r.views) * 1000) / 10
}
import { Button, Card, DemoBadge, PageHead, Spinner, useAsync, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'

const num = (v) => (v === '' || v == null ? null : Number(v))

function ResultRow({ p, onSaved }) {
  const r = p.result || {}
  const [f, setF] = useState({ promo_uses: r.promo_uses ?? '', views: r.views ?? '', likes: r.likes ?? '', comments: r.comments ?? '', shares: r.shares ?? '' })
  const [saving, setSaving] = useState(false)
  const toast = useToast()
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  const save = async () => {
    setSaving(true)
    try {
      const saved = await api.saveResult(p.id, { promo_uses: Number(f.promo_uses || 0), views: num(f.views), likes: num(f.likes), comments: num(f.comments), shares: num(f.shares) })
      onSaved(saved); toast(`Résultat enregistré pour ${p.day}`)
    } catch (e) { toast(e.message, 'error') } finally { setSaving(false) }
  }
  return (
    <tr data-testid="result-row">
      <td><b>{p.day}</b><br /><span className="muted small">{p.platform} · {p.format}</span></td>
      <td><code>{p.promo_code}</code></td>
      <td><input aria-label={`Clients venus avec ${p.promo_code}`} type="number" min="0" value={f.promo_uses} onChange={set('promo_uses')} className="num" /></td>
      <td><input aria-label="Vues" type="number" min="0" value={f.views} onChange={set('views')} className="num" /></td>
      <td><input aria-label="Likes" type="number" min="0" value={f.likes} onChange={set('likes')} className="num" /></td>
      <td><input aria-label="Commentaires" type="number" min="0" value={f.comments} onChange={set('comments')} className="num" /></td>
      <td><input aria-label="Partages" type="number" min="0" value={f.shares} onChange={set('shares')} className="num" /></td>
      <td><Button variant="secondary" onClick={save} loading={saving}>{p.result ? 'Mettre à jour' : 'Enregistrer'}</Button></td>
    </tr>
  )
}

export default function Results() {
  const { id } = useParams()
  const { loading, data: plan, error, setData } = useAsync(() => api.plan(id), [id])
  if (loading) return <Spinner />
  if (error) return <p className="error">{error.message}</p>
  const update = (saved) => setData({ ...plan, posts: plan.posts.map((p) => (p.id === saved.id ? saved : p)) })
  const chart = plan.posts.map((p) => ({ name: `${p.day.slice(0, 3)} · ${p.platform === 'tiktok' ? 'TT' : 'IG'}`, clients: p.result?.promo_uses ?? 0,
    engagement: engagement(p.result), score: p.result ? (p.result.promo_uses || 0) * 10 + (engagement(p.result) || 0) : 0 }))
  const total = chart.reduce((s, c) => s + c.clients, 0)
  const filled = plan.posts.filter((p) => p.result).length
  return (
    <>
      <PageHead title="Résultats de la semaine" subtitle="Comptez en caisse les clients qui donnent le code de chaque publication ; ajoutez les vues et réactions si vous les connaissez."
        back={{ to: `/app/plans/${id}`, label: 'Planning' }}>
        {plan.is_demo && <DemoBadge />}
        <Link className={`btn btn-primary ${filled ? '' : 'disabled'}`} to={filled ? `/app/plans/${id}/bilan` : '#'} aria-disabled={!filled}>Obtenir le bilan</Link>
      </PageHead>
      <Card>
        <div className="table-scroll">
          <table className="table results"><thead><tr><th>Publication</th><th>Code</th><th>Clients venus</th><th>Vues</th><th>Likes</th><th>Commentaires</th><th>Partages</th><th /></tr></thead>
            <tbody>{plan.posts.map((p) => <ResultRow key={p.id} p={p} onSaved={update} />)}</tbody></table>
        </div>
      </Card>
      <Card title={`Clients venus avec un code : ${total}`}>
        <div className="chart" data-testid="chart-results">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chart}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" /><YAxis allowDecimals={false} />
              <Tooltip /><Legend /><Bar dataKey="clients" name="Clients venus (codes)" fill="#1F6F5B" radius={[6, 6, 0, 0]} /></BarChart>
          </ResponsiveContainer>
        </div>
        <p className="muted small">{filled}/7 publications renseignées. Les résultats saisis sont les vôtres : l'application ne les estime jamais.</p>
      </Card>
      <Card title="Comparaison des publications">
        <div className="grid-2">
          <div className="chart" data-testid="chart-engagement">
            <h3 className="h3">Taux d'engagement (%)</h3>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={chart}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" fontSize={11} /><YAxis unit=" %" />
                <Tooltip formatter={(v) => (v == null ? 'vues inconnues' : `${v} %`)} /><Bar dataKey="engagement" name="Engagement" fill="#C9A227" radius={[6, 6, 0, 0]} /></BarChart>
            </ResponsiveContainer>
          </div>
          <div className="chart" data-testid="chart-score">
            <h3 className="h3">Score de la publication (clients × 10 + engagement)</h3>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={chart}><CartesianGrid strokeDasharray="3 3" vertical={false} /><XAxis dataKey="name" fontSize={11} /><YAxis />
                <Tooltip /><Bar dataKey="score" name="Score" fill="#1F6F5B" radius={[6, 6, 0, 0]} /></BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <p className="muted small">Sans nombre de vues, le taux d'engagement n'est pas calculé (aucune valeur inventée) et seule la part « clients » compte dans le score.</p>
      </Card>
    </>
  )
}
