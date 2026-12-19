import { Link } from 'react-router-dom'
import { useAuth } from '../components/Layout.jsx'

const STEPS = [
  ['1', 'Trois informations', 'Le nom, l\'adresse et le type de service de votre commerce. C\'est tout.'],
  ['2', 'Neuf agents au travail', 'Quartier, concurrents, avis, calendrier, tendances et Instagram analysés en parallèle.'],
  ['3', 'Votre clientèle cible', 'Deux niches proposées, chacune avec un score et une justification. Vous pouvez les modifier.'],
  ['4', 'Sept posts prêts à publier', 'Accroche, script, légende, hashtags, horaire et un code promo unique par post.'],
  ['5', 'Des résultats mesurés', 'Notez les codes utilisés en caisse : le bilan ajuste la semaine suivante.'],
]

export default function Home() {
  const { user } = useAuth()
  return (
    <div className="home">
      <section className="hero">
        <div>
          <p className="eyebrow">Agence marketing automatique pour petits commerces</p>
          <h1>Trouvez votre clientèle et parlez-lui chaque semaine, sans agence.</h1>
          <p className="lead">LocalBoost AI analyse votre quartier, vos concurrents et vos résultats, puis prépare vos publications Instagram et TikTok de la semaine — avec un code promo pour savoir ce qui fait vraiment venir des clients.</p>
          <div className="hero-actions">
            <Link className="btn btn-primary btn-lg" to={user ? '/app' : '/inscription'}>{user ? 'Ouvrir mon espace' : 'Commencer gratuitement'}</Link>
            <Link className="btn btn-ghost btn-lg" to="/connexion">J'ai déjà un compte</Link>
          </div>
          <p className="fine">10 minutes par semaine · Vos posts restent publiés par vous · Instagram en lecture seule</p>
        </div>
        <div className="hero-card" aria-hidden>
          <div className="mock-post">
            <div className="mock-head"><b>Mardi · 11:30</b><span className="badge badge-neutral">Reel Instagram</span></div>
            <p className="mock-hook">« Ta pause déj' mérite mieux qu'un sandwich »</p>
            <p className="mock-tags">#casablanca #maarif #pausedejeuner</p>
            <div className="mock-code">Code promo <b>DARK7P2Q</b></div>
          </div>
          <div className="mock-niche"><span>Niche principale</span><b>Employés de bureau, 12h-14h</b><div className="bar"><i style={{ width: '82%' }} /></div></div>
        </div>
      </section>
      <section className="steps">
        {STEPS.map(([n, t, d]) => <div key={n} className="step"><span className="step-n">{n}</span><h3>{t}</h3><p>{d}</p></div>)}
      </section>
      <section className="honest">
        <h2>Ce que l'application fait — et ne fait pas</h2>
        <ul>
          <li>Elle optimise vos contenus pour augmenter les chances d'atteindre la bonne clientèle ; elle ne contrôle pas les algorithmes d'Instagram et de TikTok.</li>
          <li>Elle n'utilise que des sources publiques et officielles (OpenStreetMap, recherche web, calendrier hégirien, API Instagram) ; aucune donnée personnelle de vos clients.</li>
          <li>Chaque chiffre affiché indique sa source ; une donnée indisponible est signalée, jamais inventée.</li>
        </ul>
      </section>
      <footer className="footer">LocalBoost AI · Projet de fin d'année · Cartes © contributeurs OpenStreetMap</footer>
    </div>
  )
}
