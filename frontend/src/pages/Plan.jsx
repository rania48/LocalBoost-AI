import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { Badge, Button, DemoBadge, PageHead, Spinner, useAsync, useToast } from '../components/ui.jsx'
import { api } from '../services/api.js'

export function methodLabel(gen) {
  if (!gen) return '—'
  if (gen.startsWith('llm:')) {
    const [prov, ...rest] = gen.slice(4).split(' ')
    return `LLM ${{ gemini: 'Gemini', groq: 'Groq', ollama: 'Ollama' }[prov] || prov}${rest.length ? ` ${rest.join(' ')}` : ''}`
  }
  return gen.startsWith('regles') ? `règles${gen.slice(6)}` : gen
}

export function postText(p) {
  return `${p.hook}\n\n${p.caption}\n\n${p.hashtags.join(' ')}\n\n${p.cta} — Code : ${p.promo_code}`
}

function PostCard({ p, rtl }) {
  const [open, setOpen] = useState(false)
  const toast = useToast()
  const copy = async () => {
    try { await navigator.clipboard.writeText(postText(p)); toast('Publication copiée : collez-la dans Instagram ou TikTok') } catch { toast('Copie impossible dans ce navigateur', 'error') }
  }
  return (
    <article className={`post post-${p.platform}`} data-testid="post">
      <header><div><b>{p.day}</b> · {p.time}</div><div className="row"><Badge tone={p.platform === 'tiktok' ? 'dark' : 'brand'}>{p.platform === 'tiktok' ? 'TikTok' : 'Instagram'}</Badge><Badge>{p.format}</Badge></div></header>
      <p className="post-idea">{p.idea}</p>
      <blockquote dir={rtl ? 'rtl' : 'ltr'}>{p.hook}</blockquote>
      <p className="post-caption" dir={rtl ? 'rtl' : 'ltr'}>{p.caption}</p>
      <p className="post-tags">{p.hashtags.join(' ')}</p>
      <p className="small">📍 {p.location_tag}</p>
      <p className="small" dir={rtl ? 'rtl' : 'ltr'}><b>Appel à l'action :</b> {p.cta}</p>
      <div className="promo">Code promo <b data-testid="promo">{p.promo_code}</b></div>
      {open && <div className="post-more"><p><b>Script :</b> {p.script}</p><p className="muted"><b>Pourquoi :</b> {p.justification}</p></div>}
      <footer><Button variant="ghost" onClick={() => setOpen(!open)}>{open ? 'Masquer' : 'Script et justification'}</Button><Button variant="secondary" onClick={copy}>Copier</Button></footer>
    </article>
  )
}

export default function Plan() {
  const { id } = useParams()
  const { loading, data: plan, error } = useAsync(() => api.plan(id), [id])
  const [pdfLoading, setPdfLoading] = useState(false)
  const [regen, setRegen] = useState(false)
  const [lang, setLang] = useState(null)
  const toast = useToast()
  const navigate = useNavigate()
  if (loading) return <Spinner />
  if (error) return <p className="error">{error.message}</p>
  const pdf = async () => {
    setPdfLoading(true)
    try { await api.downloadPdf(plan.id, `planning-${plan.week_start}.pdf`); toast('PDF téléchargé') } catch (e) { toast(e.message, 'error') } finally { setPdfLoading(false) }
  }
  const regenerate = async () => {
    setRegen(true)
    try {
      const np = await api.regeneratePlan(plan.analysis_id, lang || plan.language, plan.parent_plan_id)
      toast('Nouveau planning généré (l\'ancien reste dans l\'historique)')
      navigate(`/app/plans/${np.id}`)
    } catch (e) { toast(e.message, 'error') } finally { setRegen(false) }
  }
  return (
    <>
      <PageHead title="Planning de la semaine" subtitle={`Semaine du ${new Date(plan.week_start).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })} · 7 publications · ${plan.language === 'ar' ? 'arabe' : 'français'} · méthode : ${methodLabel(plan.review?.generator)}`}
        back={{ to: `/app/analyses/${plan.analysis_id}`, label: 'Rapport' }}>
        {plan.is_demo && <DemoBadge />}
        <select aria-label="Langue du nouveau planning" className="select-sm" value={lang || plan.language} onChange={(e) => setLang(e.target.value)}>
          <option value="fr">Français</option><option value="ar">العربية</option>
        </select>
        <Button variant="ghost" onClick={regenerate} loading={regen}>Régénérer le planning</Button>
        <Button variant="secondary" onClick={pdf} loading={pdfLoading}>Exporter en PDF</Button>
        <Link className="btn btn-primary" to={`/app/plans/${plan.id}/resultats`}>Saisir les résultats</Link>
      </PageHead>
      {plan.parent_plan_id && <div className="notice">Ce planning a été ajusté d'après le bilan de la semaine précédente. <Link to={`/app/plans/${plan.parent_plan_id}/bilan`}>Voir le bilan</Link></div>}
      <div className="posts">{plan.posts.map((p) => <PostCard key={p.id} p={p} rtl={plan.language === 'ar'} />)}</div>
    </>
  )
}
