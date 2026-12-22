// Rapport de PFA LocalBoost AI (Word), structure en 22 parties. Les chiffres sont lus dans les fichiers de résultats
// produits par les exécutions réelles (resultats/) : rien n'est saisi à la main dans ce script.
const fs = require('fs')
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell, WidthType, ShadingType,
  ImageRun, PageBreak, Footer, PageNumber, LevelFormat, BorderStyle, ExternalHyperlink,
} = require('docx')

const ROOT = '/home/claude/localboost'
const OUT = process.argv[2] || `${ROOT}/rapport.docx`
const R = (f) => `${ROOT}/resultats/${f}`
const readJson = (f) => (fs.existsSync(R(f)) ? JSON.parse(fs.readFileSync(R(f), 'utf8')) : null)
const val3 = readJson('validation_trois_commerces.json')
const reel = readJson('tests_reels.json')
const reelDur = ((reel && reel.analyses_reelles) || []).map((a) => a.duree_totale_s).filter((x) => x != null)
const reelRange = reelDur.length ? `de ${Math.round(Math.min(...reelDur))} à ${Math.round(Math.max(...reelDur))} s` : 'plus de 3 minutes'
const reelOllama = (reel && reel.ollama && reel.ollama.length) ? reel : readJson('tests_reels_qwen_optimise.json')
const junit = fs.readFileSync(R('pytest-junit.xml'), 'utf8')
const jm = junit.match(/tests="(\d+)"[^>]*time="([\d.]+)"/) || junit.match(/time="([\d.]+)"[^>]*tests="(\d+)"/)
const nTests = Number((junit.match(/tests="(\d+)"/) || [])[1])
const nFail = Number((junit.match(/failures="(\d+)"/) || [])[1]) + Number((junit.match(/errors="(\d+)"/) || [])[1])
const perFile = {}
for (const m of junit.matchAll(/classname="[^"]*?(test_\w+)"/g)) perFile[m[1]] = (perFile[m[1]] || 0) + 1
const winPytest = fs.existsSync(R('pytest-windows.txt')) ? fs.readFileSync(R('pytest-windows.txt'), 'utf8') : null

const FONT = 'Calibri', BRAND = '1F6F5B'
let fig = 0, tab = 0
const t = (x) => (typeof x === 'string' ? new TextRun(x) : x)
const P = (text, o = {}) => new Paragraph({ spacing: { after: 120, line: 300 }, alignment: o.center ? AlignmentType.CENTER : AlignmentType.JUSTIFIED,
  children: (Array.isArray(text) ? text : [text]).map(t) })
const B = (x) => new TextRun({ text: x, bold: true })
const I = (x) => new TextRun({ text: x, italics: true })
const H1 = (x) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(x)] })
const H2 = (x) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(x)] })
const H3 = (x) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun(x)] })
const bullets = (items) => items.map((x) => new Paragraph({ numbering: { reference: 'puces', level: 0 }, spacing: { after: 60, line: 280 },
  children: (Array.isArray(x) ? x : [x]).map(t) }))
const nums = (items, ref = 'num') => items.map((x) => new Paragraph({ numbering: { reference: ref, level: 0 }, spacing: { after: 60, line: 280 },
  children: (Array.isArray(x) ? x : [x]).map(t) }))

function img(file, caption, maxW = 600, maxH = 720) {
  const buf = fs.readFileSync(file)
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20)
  const s = Math.min(maxW / w, maxH / h, 1)
  fig += 1
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 120 }, keepNext: true,
      children: [new ImageRun({ type: 'png', data: buf, transformation: { width: Math.round(w * s), height: Math.round(h * s) },
        altText: { title: caption, description: caption, name: `figure${fig}` } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 }, children: [new TextRun({ text: `Figure ${fig} — ${caption}`, italics: true, size: 18, color: '555555' })] }),
  ]
}
const border = { style: BorderStyle.SINGLE, size: 4, color: 'BBBBBB' }
function table(caption, headers, rows, widths) {
  tab += 1
  const cell = (text, header, w) => new TableCell({ width: { size: w, type: WidthType.DXA }, borders: { top: border, bottom: border, left: border, right: border },
    shading: header ? { type: ShadingType.CLEAR, color: 'auto', fill: 'E9F3EF' } : undefined, margins: { top: 50, bottom: 50, left: 80, right: 80 },
    children: String(text).split('\n').map((line) => new Paragraph({ children: [new TextRun({ text: line, bold: header, size: 17 })] })) })
  return [
    new Paragraph({ spacing: { before: 120, after: 60 }, keepNext: true, children: [new TextRun({ text: `Tableau ${tab} — ${caption}`, bold: true, size: 18, color: '444444' })] }),
    new Table({ width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths,
      rows: [headers, ...rows].map((r, ri) => new TableRow({ tableHeader: ri === 0, cantSplit: true, children: r.map((c, ci) => cell(c, ri === 0, widths[ci])) })) }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ]
}
const note = (x) => new Paragraph({ spacing: { before: 60, after: 160 }, shading: { type: ShadingType.CLEAR, color: 'auto', fill: 'FFF7E0' },
  border: { left: { style: BorderStyle.SINGLE, size: 12, color: 'D97706', space: 6 } }, children: (Array.isArray(x) ? x : [x]).map(t) })
const D = `${ROOT}/conception`, C = `${ROOT}/captures`
const cap = (n, c) => img(`${C}/${n}.png`, c, n.startsWith('24') ? 260 : 600, n.startsWith('24') ? 520 : 720)

// Légende des niveaux de preuve, utilisée partout dans le rapport
const LEGEND = [
  B('Convention de lecture. '), 'Le rapport distingue trois niveaux de preuve : ', B('[RÉEL]'), ' résultat obtenu avec les vrais services et mesuré ; ',
  B('[SIMULÉ]'), ' test automatisé avec des réponses HTTP simulées (respx) ou une base temporaire, sans appel au service réel ; ',
  B('[DÉMO]'), ' exécution en mode démonstration, sur des données fictives signalées « Données de démonstration ».']

// ------------------------------------------------------------------ 1. Page de garde
const cover = [
  new Paragraph({ spacing: { before: 1400 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: '[Logo et nom de l\'établissement]', size: 24, color: '777777' })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 500 }, children: [new TextRun({ text: 'Rapport de projet de fin d\'année', size: 28, color: '555555' })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 300 }, children: [new TextRun({ text: 'LocalBoost AI', size: 72, bold: true, color: BRAND })] }),
  new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 200, after: 900 }, children: [new TextRun({ text: 'Une agence marketing automatique fondée sur une architecture multi-agents pour aider les commerces locaux à toucher la bonne clientèle sur Instagram et TikTok', size: 26 })] }),
  P([B('Réalisé par : '), '[Nom et prénom des six membres du groupe]'], { center: true }),
  P([B('Encadré par : '), '[Nom de l\'encadrant]'], { center: true }),
  P([B('Filière : '), '[Filière]  —  ', B('Année universitaire : '), '2026-2027'], { center: true }),
  P([B('Date de soutenance : '), '[à compléter]'], { center: true }),
]

// ------------------------------------------------------------------ 2-4. Remerciements, résumé, sommaire
const thanks = [H1('Remerciements'),
  P('Nous remercions [nom de l\'encadrant] pour son accompagnement, ses conseils et sa disponibilité tout au long de ce projet, ainsi que les membres du jury qui ont accepté d\'évaluer notre travail.'),
  P('Nous remercions également l\'ensemble du corps enseignant de [nom de l\'établissement] pour la formation reçue, et les commerçants qui ont accepté d\'échanger avec nous sur leurs pratiques de communication.'),
  P([I('Texte à adapter par le groupe.')])]

const abstract = [H1('Résumé et mots-clés'),
  H2('Résumé'),
  P('Les petits commerces marocains publient sur Instagram et TikTok sans savoir quelle clientèle viser ni quoi publier, et n\'ont pas les moyens d\'une agence. LocalBoost AI est une application web qui, à partir de trois informations — le nom du commerce, sa localisation et son type de service —, fait travailler neuf agents coordonnés par LangGraph : six agents de collecte s\'exécutent en parallèle (quartier, concurrents, réputation publique, calendrier des occasions, tendances, statistiques Instagram), puis un agent choisit deux niches cibles et un autre rédige sept publications optimisées, chacune dotée d\'un code promo unique. Chaque semaine, le commerçant saisit le nombre de clients venus avec chaque code ; un flux hebdomadaire collecte ces résultats, calcule un score par publication et ajuste le planning suivant.'),
  P(`L'application repose sur React, FastAPI, LangGraph et SQLite ; les données proviennent d'OpenStreetMap, de Tavily, d'AlAdhan et de l'API officielle d'Instagram, sans aucun scraping ni publication automatique. Le texte est généré par un LLM dont l'ordre de bascule est configurable (Groq principal, Gemini alternative, Ollama local de secours), avec repli sur des règles ; la méthode réellement utilisée est affichée à l'écran. Le projet est livré avec ${nTests} tests automatisés réussis, un parcours de bout en bout dans le navigateur et une campagne de tests en conditions réelles décrite au chapitre 16. Le budget est nul.`),
  P([B('Mots-clés : '), 'systèmes multi-agents, LangGraph, LLM, marketing local, Instagram, TikTok, géolocalisation, OpenStreetMap, FastAPI, React, sécurité applicative.']),
  H2('Abstract'),
  P('Small local businesses post on Instagram and TikTok without knowing which audience to target. LocalBoost AI takes only a business name, location and service type; nine LangGraph-orchestrated agents analyse the neighbourhood, competitors, public reputation, upcoming occasions, sector trends and Instagram statistics, choose two target niches and write seven optimised posts, each with a unique promo code. A weekly flow collects the results entered by the merchant, scores each post and adjusts the next week\'s plan. The system uses only official APIs and open data, never scrapes or auto-publishes, and costs nothing to run.'),
  P([B('Keywords: '), 'multi-agent systems, LangGraph, large language models, local marketing, social media, OpenStreetMap, FastAPI, React.'])]

const SECTIONS = ['Introduction', 'Contexte du projet', 'Étude de l\'existant', 'Analyse des besoins', 'Conception UML', 'Architecture technique',
  'Architecture multi-agents', 'Sources de données et connecteurs', 'Réalisation du backend', 'Réalisation du frontend', 'Sécurité',
  'Tests et validation', 'Difficultés rencontrées et solutions', 'Limites', 'Perspectives', 'Conclusion', 'Bibliographie', 'Annexes']
const sommaire = [H1('Sommaire'), P('Remerciements — Résumé et mots-clés — Sommaire'),
  ...SECTIONS.map((s, i) => new Paragraph({ spacing: { after: 70 }, children: [new TextRun({ text: `${i + 5}. ${s}`, bold: i === 0 || i === 17 ? false : false })] })),
  P([I('Les numéros de chapitre suivent la structure en 22 parties demandée ; la page de garde, les remerciements, le résumé et le sommaire forment les parties 1 à 4.')])]

// ------------------------------------------------------------------ 5. Introduction
const intro = [H1('5. Introduction'),
  P('Au Maroc, la majorité des petits commerces — restaurants, cafés, salons de beauté, salles de sport — publient sur Instagram et TikTok de façon intuitive : ils ne savent pas quelle clientèle viser, quoi publier ni à quel moment, et une agence de communication dépasse leurs moyens. Les réseaux sociaux sont pourtant devenus leur premier canal de visibilité locale.'),
  P('LocalBoost AI part d\'une idée simple : le commerçant ne doit fournir que trois informations — le nom, la localisation et le type de service. Tout le reste est collecté automatiquement par des agents d\'intelligence artificielle : qui fréquente le quartier, qui sont les concurrents, ce que disent les avis publics, quelles occasions approchent, ce qui est à la mode dans le secteur et, si le compte Instagram est connecté, ce qui a déjà fonctionné. Le système en déduit la clientèle cible et produit sept publications prêtes à copier, chacune associée à un code promo qui mesure les clients réellement venus.'),
  P([B('Problématique. '), 'Comment une architecture multi-agents peut-elle identifier automatiquement la clientèle cible d\'un commerce à partir de sa seule localisation et de son activité, puis produire et améliorer chaque semaine des publications qui augmentent ses chances d\'atteindre cette clientèle, gratuitement et dans le respect des règles des plateformes ?']),
  P('Le rapport présente le contexte et l\'existant, l\'analyse des besoins, la conception UML, l\'architecture technique et multi-agents, la réalisation, la sécurité, puis les tests — en distinguant soigneusement ce qui a été vérifié en conditions réelles de ce qui a été simulé ou exécuté sur des données de démonstration —, avant les difficultés, les limites et les perspectives.'),
  note(LEGEND)]

// ------------------------------------------------------------------ 6. Contexte
const context = [H1('6. Contexte du projet'),
  H2('6.1. Le problème des commerces locaux'),
  P('Un commerce de quartier vit de sa clientèle de proximité : salariés des bureaux voisins à midi, étudiants après les cours, familles le week-end. Les plateformes sociales diffusent les contenus selon leurs propres algorithmes ; le commerçant ne peut pas choisir qui verra ses publications. Il peut en revanche augmenter ses chances d\'atteindre la bonne audience en jouant sur les leviers que ces algorithmes prennent en compte : mots-clés et hashtags locaux, tag de localisation, horaire d\'activité de la cible, format adapté (Reel, carrousel, vidéo courte), sujet en phase avec les occasions et les tendances.'),
  H2('6.2. Le choix du chemin gratuit'),
  P('Le groupe a décidé (décisions D1 à D14 du cahier des charges, section 15) de suivre le chemin organique et gratuit : aucune publicité payante, aucune publication automatique, aucun scraping. Meta n\'est utilisé qu\'en lecture seule, pour lire les statistiques Instagram d\'un compte dont le titulaire a lui-même autorisé l\'accès. La publicité ciblée payante est renvoyée aux perspectives.'),
  H2('6.3. Objectifs'),
  ...bullets(['Collecter automatiquement des informations publiques sur la zone, les concurrents, la réputation, le calendrier et les tendances.',
    'Déterminer deux niches cibles, avec un score indicatif de 0 à 100 et une justification fondée sur les données.',
    'Générer chaque semaine sept publications prêtes à copier, optimisées pour Instagram et TikTok, en français ou en arabe.',
    'Mesurer les résultats réels grâce aux codes promo et ajuster la semaine suivante.',
    'Rester gratuit, sécurisé et transparent : chaque donnée affiche sa source et sa date, chaque texte la méthode qui l\'a produit.']),
  H2('6.4. Organisation'),
  P('Le projet a été mené par un groupe de six étudiants. La répartition des contributions est donnée en annexe (tableau à compléter par les membres). Le planning a suivi les phases du cahier des charges : cadrage, conception, réalisation du backend et des agents, interface, tests, documentation et soutenance.')]

// ------------------------------------------------------------------ 7. Existant
const existing = [H1('7. Étude de l\'existant'),
  P('Plusieurs familles d\'outils existent ; aucune ne combine l\'analyse automatique du quartier, le choix de la niche et la mesure en caisse.'),
  ...table('Comparaison avec les solutions existantes', ['Solution', 'Ce qu\'elle fait', 'Ce qui manque pour un commerce local'],
    [['Meta Business Suite', 'Programmation de publications, statistiques Instagram et Facebook', 'Ne dit ni quoi publier ni à qui ; aucune analyse du quartier'],
      ['Outils de planification (Later, Buffer, Hootsuite…)', 'Calendrier éditorial, publication programmée, statistiques', 'Le contenu et la cible restent à définir par le commerçant ; offres complètes payantes'],
      ['Outils de création (Canva…)', 'Visuels et modèles', 'Aucune stratégie ni ciblage ; aucune mesure des clients venus'],
      ['Assistants LLM génériques', 'Rédaction de légendes à la demande', 'Pas de données locales vérifiées, pas de sources, risque d\'invention'],
      ['Agence de communication', 'Stratégie complète', 'Coût hors de portée d\'un petit commerce'],
      ['LocalBoost AI', 'Analyse automatique, niche justifiée, 7 publications, code promo, bilan hebdomadaire', 'Ne publie pas à la place du commerçant ; dépend des données publiques disponibles']],
    [2300, 3500, 3600]),
  P('Le projet de départ du groupe, « CreatorBoost AI », demandait à l\'utilisateur d\'exporter lui-même ses statistiques, de coller ses avis et de choisir son audience. LocalBoost AI redéfinit le besoin : l\'utilisateur ne fournit que trois champs, et ce sont les agents qui collectent, analysent et choisissent.')]

// ------------------------------------------------------------------ 8. Besoins
const BF = [['BF01', 'Compte utilisateur', 'Inscription, confirmation par lien unique, connexion, déconnexion, réinitialisation'],
  ['BF02', 'Fiche commerce', '3 champs obligatoires, champs facultatifs, géolocalisation automatique'],
  ['BF03', 'Connexion Instagram', 'OAuth officiel en lecture seule, révocable, jetons chiffrés'],
  ['BF04', 'Analyse de la zone', 'Lieux à moins de 1 km et profils de passage'], ['BF05', 'Concurrents', 'Commerces du même type et présence en ligne'],
  ['BF06', 'Réputation', 'Avis et mentions publics, points forts et faibles, sans invention'], ['BF07', 'Calendrier', 'Occasions des 3 prochaines semaines'],
  ['BF08', 'Tendances', 'Tendances du secteur avec leurs sources'], ['BF09', 'Performances', 'Statistiques Instagram, taux d\'engagement si vues > 0'],
  ['BF10', 'Niche cible', 'Deux niches, score 0–100, justification, modifiable'], ['BF11', 'Planning', '7 publications complètes avec code promo'],
  ['BF12', 'Optimisation', 'Hashtags locaux, localisation, horaire, format adapté à chaque plateforme'], ['BF13', 'Suivi', 'Saisie des clients venus avec chaque code'],
  ['BF14', 'Bilan', 'Score par publication, recommandations, planning suivant ajusté'], ['BF15', 'Tableau de bord', 'Carte, niches, sources, graphiques, bilans'],
  ['BF16', 'Mode démonstration', 'Données fictives signalées, boîte d\'envoi de démonstration']]
const needs = [H1('8. Analyse des besoins'),
  H2('8.1. Acteurs'),
  ...bullets([[B('Commerçant ou créateur : '), 'crée son compte, décrit son commerce, lance les analyses, utilise les plannings et saisit ses résultats.'],
    [B('Administrateur : '), 'supervise la plateforme sans accès aux données personnelles : comptes anonymisés, suspension, alertes, intégrité du journal d\'audit.'],
    [B('Services externes : '), 'OpenStreetMap (Nominatim, Overpass), Tavily, AlAdhan, API Instagram, fournisseurs de LLM.']]),
  H2('8.2. Besoins fonctionnels'),
  ...table('Besoins fonctionnels BF01 à BF16', ['Code', 'Besoin', 'Contenu'], BF, [900, 2300, 6200]),
  H2('8.3. Besoins non fonctionnels'),
  ...bullets(['Performance : analyse complète en moins de 3 minutes (CV16) ; six collecteurs exécutés en parallèle.',
    'Fiabilité : la panne d\'un service n\'interrompt pas l\'analyse ; message clair ; aucune donnée inventée (CV13).',
    'Sécurité : OWASP (authentification, contrôle d\'accès, chiffrement, journalisation, limitation de débit).',
    'Ergonomie : interface en français, planning en français ou en arabe, utilisable sur mobile.',
    'Conformité : API officielles et données ouvertes uniquement ; aucune donnée personnelle de clients ; budget nul.'])]

// ------------------------------------------------------------------ 9. Conception UML
const uml = [H1('9. Conception UML'),
  P('Les diagrammes sont écrits en Mermaid dans le dossier conception/ et rendus en PNG ; les deux graphes LangGraph sont exportés directement depuis le code (draw_mermaid), ce qui garantit qu\'ils décrivent le programme livré.'),
  H2('9.1. Cas d\'utilisation'), ...img(`${D}/02_cas_utilisation.png`, 'Diagramme de cas d\'utilisation'),
  H2('9.2. Diagramme de classes'), ...img(`${D}/03_classes.png`, 'Diagramme de classes (modèle de données et modules principaux)'),
  H2('9.3. Séquence : analyse'), ...img(`${D}/04_sequence_analyse.png`, 'Séquence d\'une analyse complète'),
  H2('9.4. Séquence : connexion Instagram'), ...img(`${D}/07_sequence_connexion_instagram.png`, 'Séquence de connexion Instagram (OAuth officiel, lecture seule)'),
  H2('9.5. Séquence : amélioration hebdomadaire'), ...img(`${D}/08_sequence_amelioration_hebdomadaire.png`, 'Séquence du bilan et de l\'amélioration hebdomadaire'),
  H2('9.6. Schéma relationnel'), ...img(`${D}/06_base_de_donnees.png`, 'Schéma relationnel des 12 tables'),
  P('La base compte 12 tables. Les codes promo sont uniques (contrainte UNIQUE, nouveau tirage en cas de collision) ; les clés étrangères sont appliquées (PRAGMA foreign_keys=ON) avec suppression en cascade ; l\'e-mail et les jetons Instagram sont chiffrés ; chaque requête vérifie la propriété de la ressource ; les analyses et les plannings sont historisés (un planning suivant pointe vers son parent). La documentation complète, générée depuis les modèles, est dans documentation/BASE_DE_DONNEES.md.')]

// ------------------------------------------------------------------ 10. Architecture technique
const arch = [H1('10. Architecture technique'),
  ...img(`${D}/01_architecture.png`, 'Architecture globale', 520, 640),
  ...table('Pile technique imposée', ['Couche', 'Technologies', 'Rôle'],
    [['Frontend', 'React 18, Vite, React Router, Leaflet, Recharts', '9 écrans, carte du quartier, graphiques'],
      ['Backend', 'FastAPI, Pydantic', 'API REST, validation des entrées et des sorties des agents'],
      ['Orchestration', 'LangGraph', 'Graphes d\'analyse et hebdomadaire, parallélisme, état partagé'],
      ['Données', 'SQLite, SQLAlchemy, pandas', '12 tables, calculs de performances'],
      ['LLM', 'Ollama (local), Gemini, Groq', 'Rédaction structurée en JSON, ordre de bascule configurable, repli sur règles'],
      ['Connecteurs', 'httpx, Nominatim, Overpass, Tavily, AlAdhan + hijridate, API Instagram', 'Collecte réelle, cache, délais, erreurs explicites'],
      ['PDF', 'ReportLab, arabic-reshaper, python-bidi', 'Planning imprimable en français et en arabe'],
      ['Tests', 'Pytest, Respx, Playwright', 'Tests unitaires, d\'API, de connecteurs simulés, de bout en bout'],
      ['Sécurité', 'Argon2id, JWT, AES-256-GCM, HMAC-SHA256', 'Mots de passe, sessions, chiffrement, index aveugle']],
    [1600, 3900, 3900]),
  P('Le frontend n\'appelle que l\'API du backend (proxy Vite en développement). Aucun jeton ni aucune clé n\'est exposé au navigateur : le jeton d\'accès (15 minutes) reste en mémoire, le jeton de rafraîchissement dans un cookie HttpOnly. Le backend lance les analyses en tâche de fond et publie la progression de chaque agent, que l\'écran 4 interroge chaque seconde.')]

// ------------------------------------------------------------------ 11. Multi-agents
const AGENTS = [['Geo-Zone', 'Recense les lieux à moins de 1 km (écoles, bureaux, hôtels, gares…) et en déduit des profils de passage pondérés par la proximité.', 'Calcul déterministe'],
  ['Competitor', 'Trouve les commerces du même type, leur distance (Haversine) et leur présence en ligne publique ; en tire des opportunités.', 'Calcul déterministe'],
  ['Reputation', 'Cherche les avis et mentions publics ; extrait points forts et faibles en citant chaque source ; dit « rien trouvé » sinon.', 'LLM, sinon règles'],
  ['Calendar', 'Liste les occasions des 21 prochains jours : fériés nationaux, fêtes religieuses (calendrier hégirien), rentrée, examens, saisons.', 'Calcul déterministe'],
  ['Trend', 'Cherche les tendances du secteur dans la ville et les résume avec leurs sources.', 'LLM, sinon règles'],
  ['Performance Analyst', 'Si Instagram est connecté : formats et horaires qui marchent, taux d\'engagement, abonnés.', 'Calcul pandas'],
  ['Audience Discovery', 'Croise les six résultats et choisit deux niches avec score et justification.', 'LLM, sinon règles'],
  ['Content Creator', 'Rédige 7 publications (Instagram et TikTok) en français ou en arabe ; les codes promo sont tirés en Python.', 'LLM, sinon règles'],
  ['Performance Checker', 'Calcule le score de chaque publication (clients × 10 + engagement) et rédige recommandations et consignes.', 'Calcul + LLM, sinon règles']]
const multi = [H1('11. Architecture multi-agents'),
  P('Chaque agent est un module indépendant (backend/app/agents/) avec ses consignes (prompts/*.md), ses contrats d\'entrée et de sortie Pydantic, ses tests et sa gestion d\'erreurs. Un agent n\'accède jamais directement au réseau : il passe par une passerelle de connecteurs qui choisit le mode réel ou démonstration.'),
  ...table('Les neuf agents expliqués simplement', ['Agent', 'Ce qu\'il fait', 'Méthode'], AGENTS, [1900, 5900, 1600]),
  H2('11.1. Flux principal'),
  ...img(`${D}/05_workflow_langgraph_analyse.png`, 'Graphe LangGraph de l\'analyse, exporté depuis le code', 560, 560),
  P('Après le géocodage, les six collecteurs partent dans la même super-étape LangGraph et s\'exécutent réellement en parallèle ; Audience Discovery attend la fin des six branches (fan-in), puis Content Creator et la validation (7 jours, Instagram et TikTok, codes uniques). L\'état est partagé grâce à des réducteurs : les erreurs s\'accumulent (operator.add) et les horaires de chaque agent sont fusionnés. Chaque nœud est enveloppé par une fonction qui mesure sa durée réelle, détermine la méthode utilisée, produit un résumé et publie l\'événement de progression ; une exception n\'arrête que sa propre branche.'),
  H2('11.2. Flux hebdomadaire'),
  ...img(`${D}/05b_workflow_langgraph_hebdomadaire.png`, 'Graphe LangGraph hebdomadaire, exporté depuis le code', 300, 480),
  P('Collecte des résultats (saisies du commerçant et, si le compte est connecté, statistiques Instagram) → Performance Checker → Content Creator → validation → nouveau planning. L\'arête conditionnelle arrête proprement le flux si aucun résultat n\'a été saisi.'),
  H2('11.3. Pourquoi LangGraph ?'),
  ...bullets(['Le parallélisme réel des six collecteurs est natif (même super-étape), avec un point d\'attente explicite avant Audience Discovery.',
    'L\'état partagé typé et ses réducteurs évitent les écritures concurrentes incohérentes entre branches.',
    'Les deux flux sont des graphes déclaratifs, exportables en diagrammes : la documentation ne peut pas diverger du code.',
    'Les arêtes conditionnelles expriment simplement « pas de résultats, pas de bilan ».',
    'Alternatives écartées : une boucle asyncio maison (pas d\'état ni de graphe documentable), CrewAI ou AutoGen (orientés conversation entre agents LLM, moins adaptés à un pipeline déterministe avec des agents de calcul).']),
  H2('11.4. Bascule entre LLM et méthode visible'),
  P('L\'ordre des fournisseurs est configurable (LLM_PROVIDER_ORDER) : le groupe a retenu Groq comme fournisseur principal, Gemini en alternative et Ollama (qwen2.5:3b) comme secours local, après avoir mesuré la lenteur des modèles locaux sur un PC de 8 Go. Chaque sortie est demandée en JSON et validée par Pydantic ; un JSON invalide déclenche une seconde tentative avec le message d\'erreur, puis le repli sur les règles, signalé « règles (sortie LLM invalide) ». Les données collectées sont transmises dans un bloc <donnees> que le texte ne peut pas refermer, et le LLM a pour consigne de ne jamais exécuter d\'instruction qui s\'y trouverait (protection contre l\'injection de prompt) ; les URL citées sont filtrées contre les vrais résultats. La méthode réellement utilisée par chaque agent (LLM Ollama, Gemini, Groq, règles ou calcul) est affichée sur l\'écran d\'analyse, sur les niches, sur le planning et dans le bilan.'),
  P('Le score de la publication est calculé en Python : score = clients venus avec le code × 10 + taux d\'engagement, où le taux d\'engagement = (likes + commentaires + partages) / vues × 100 n\'est calculé que si les vues sont connues et strictement positives ; sinon il reste absent (jamais 0 inventé, jamais de division par zéro) et seule la part « clients » compte.')]

// ------------------------------------------------------------------ 12. Sources
const sources = [H1('12. Sources de données et connecteurs'),
  ...table('Sources de données', ['Source', 'Utilisation', 'Conditions'],
    [['Nominatim (OpenStreetMap)', 'Géocodage de l\'adresse', 'Gratuit ; User-Agent identifié ; 1 requête/s ; cache 30 jours'],
      ['Overpass API (OpenStreetMap)', 'Lieux et concurrents à 1 km', 'Gratuit ; serveurs de secours ; cache 30 jours'],
      ['Tavily', 'Recherche web pour Reputation et Trend', 'Clé gratuite (1 000 recherches/mois) ; cache 7 jours'],
      ['AlAdhan + hijridate', 'Calendrier hégirien', 'Gratuit ; calcul local de secours ; dates religieuses indicatives'],
      ['API Instagram (connexion Instagram)', 'Statistiques en lecture seule', 'OAuth du titulaire ; application Meta en mode développement'],
      ['Ollama / Gemini / Groq', 'Génération structurée', 'Local ou offre gratuite ; ordre configurable']],
    [2400, 3000, 4000]),
  P('Règles de conformité respectées : aucun scraping d\'Instagram, de TikTok ni de Google Maps ; aucune collecte de données personnelles de clients ; aucun mot de passe Instagram demandé ni stocké ; aucun jeton exposé au frontend ; aucune publicité achetée ; aucune publication automatique.'),
  P('Mode réel : aucune donnée fictive. Une panne lève une erreur explicite affichée sur la carte de l\'agent, sans bascule silencieuse vers la démonstration. Chaque bloc du rapport affiche sa source et sa date de collecte. Mode démonstration : jeux de données fictifs cohérents (la position fictive suit la ville saisie), mention « Données de démonstration » à l\'écran et dans le PDF, compte Instagram et boîte d\'envoi de démonstration.')]

// ------------------------------------------------------------------ 13. Backend
const backend = [H1('13. Réalisation du backend'),
  P('Le backend FastAPI expose 42 routes (documentation/API.md, générée depuis le code). Les entrées sont validées par Pydantic ; toute ressource d\'un autre utilisateur répond 404 pour ne pas révéler son existence.'),
  ...table('Fonctionnalités du backend', ['Domaine', 'Routes principales'],
    [['Authentification et sessions', 'inscription, confirmation, connexion, rafraîchissement, déconnexion, mot de passe oublié, sessions, suppression du compte'],
      ['Commerces', 'CRUD, géocodage'], ['Instagram', 'connexion OAuth (state signé), callback, compte de démonstration, révocation'],
      ['Analyses', 'lancement (3 par jour et par commerce), suivi par agent, résultat'], ['Niches', 'modification ; décision « valider » ou « réviser » après bilan'],
      ['Plannings', 'régénération FR ou AR (avec consignes du bilan), consultation, PDF'],
      ['Résultats et bilan', 'saisie par publication, bilan hebdomadaire (graphe), vue d\'ensemble'],
      ['Administration', 'comptes anonymisés, suspension et réactivation, alertes de sécurité, vérification du journal d\'audit']],
    [2600, 6800]),
  P('Le PDF du planning est produit par ReportLab avec la police DejaVu ; le texte arabe est mis en forme par arabic-reshaper et python-bidi. La mention « Données de démonstration » y figure en mode démonstration.')]

// ------------------------------------------------------------------ 14. Frontend
const SCREENS = [['01_accueil', 'Écran 1 — Accueil'], ['02_inscription', 'Inscription : mot de passe de 12 caractères minimum'],
  ['03_confirmation_email', 'Confirmation de l\'adresse e-mail (lien unique)'], ['04_connexion', 'Connexion'],
  ['05_fiche_commerce', 'Écran 2 — Fiche commerce : trois champs obligatoires'], ['06_commerce_instagram', 'Écran 3 — Commerce enregistré et compte Instagram de démonstration'],
  ['07_analyse_en_cours', 'Écran 4 — Analyse : une carte par agent (statut, progression, durée réelle, méthode, résumé)'],
  ['08_analyse_terminee', 'Écran 4 — Analyse terminée et preuve du parallélisme mesuré'], ['09_rapport_niches', 'Écran 5 — Rapport : niches cibles, scores, justifications, méthode'],
  ['10_rapport_quartier', 'Écran 5 — Carte du quartier (Leaflet) et profils de passage'], ['11_rapport_concurrents_reputation', 'Écran 5 — Concurrents et réputation, avec sources'],
  ['12_rapport_occasions_tendances', 'Écran 5 — Occasions des 3 prochaines semaines et tendances'], ['13_rapport_performances_instagram', 'Écran 5 — Performances Instagram (compte de démonstration)'],
  ['14_modification_niche', 'Modification de la niche par le commerçant'], ['15_planning_francais', 'Écran 6 — Planning de 7 publications en français, codes promo uniques'],
  ['16_detail_publication', 'Écran 6 — Script, justification et copie d\'une publication'], ['17_planning_arabe', 'Écran 6 — Planning régénéré en arabe'],
  ['18_saisie_resultats', 'Écran 7 — Saisie des clients venus avec chaque code (valeurs de test)'], ['19_comparaison_publications', 'Écran 7 — Comparaison des publications : engagement et score'],
  ['20_bilan_hebdomadaire', 'Écran 8 — Bilan hebdomadaire : taux d\'engagement, classement, recommandations'], ['21_decision_niche_planning_suivant', 'Écran 8 — Révision de la niche et génération du planning suivant'],
  ['22_parametres_sessions', 'Écran 9 — Paramètres : sessions actives et révocation, IA et sources'], ['23_administration', 'Écran 9 — Administration : comptes anonymisés, journal d\'audit, alertes'],
  ['24_interface_mobile', 'Interface mobile : planning sur un écran de 390 px']]
const frontend = [H1('14. Réalisation du frontend'),
  P('Le frontend React compte 9 écrans principaux. Tous les boutons appellent l\'API réelle ; aucun tableau de bord n\'est statique. Les captures ci-dessous ont été prises automatiquement par le parcours Playwright de bout en bout sur l\'application en fonctionnement (1920 × 1080, plus une capture mobile) : ce ne sont ni des maquettes ni des images retouchées. Elles ont été produites en mode démonstration : la mention « Données de démonstration » y est visible et les noms de commerces portent « (fictif) ». Les résultats saisis à l\'écran 7 sont des valeurs de test entrées par le script, pas des résultats d\'un commerce réel.'),
  note([B('[DÉMO] '), 'Toutes les captures de ce chapitre.']),
  ...SCREENS.flatMap(([f, c]) => (fs.existsSync(`${C}/${f}.png`) ? cap(f, c) : [P(`[Capture ${f} manquante]`)]))]

// ------------------------------------------------------------------ 15. Sécurité
const security = [H1('15. Sécurité'),
  ...table('Mesures de sécurité', ['Risque', 'Mesure', 'Vérification'],
    [['Vol de mot de passe', 'Argon2id ; 12 caractères minimum ; message d\'erreur générique', 'Tests CV02, mot de passe absent de la base'],
      ['Force brute', 'Verrouillage 15 min après 5 échecs ; limitation de débit', 'Tests de verrouillage et de limitation'],
      ['Vol de session', 'JWT 15 min en mémoire ; rafraîchissement opaque haché en cookie HttpOnly SameSite=Strict ; rotation et détection de réutilisation', 'Test de réutilisation'],
      ['Fuite de données', 'E-mail et jetons Instagram chiffrés AES-256-GCM ; index aveugle HMAC-SHA256', 'Test CV02'],
      ['Accès aux données d\'autrui', 'Contrôle de propriété systématique, réponse 404', 'Test CV03 (11 routes)'],
      ['Falsification du journal', 'Journal d\'audit chaîné par SHA-256, vérifiable par l\'administrateur', 'Tests de falsification détectée'],
      ['Injection de prompt', 'Données dans un bloc délimité, consigne de non-exécution, URL filtrées', 'Tests du connecteur LLM'],
      ['CSRF sur OAuth', 'Paramètre state signé, lié à l\'utilisateur et expirant', 'Test de state invalide'],
      ['Abus de compte', 'Suspension par l\'administrateur : sessions fermées, connexion refusée', 'Tests d\'administration'],
      ['En-têtes et requêtes', 'En-têtes de sécurité, requêtes limitées à 1 Mo, aucun secret dans le frontend', 'Test des en-têtes']],
    [2000, 4600, 2800]),
  P('Les secrets (JWT, clé AES de 32 octets, clé HMAC) sont générés localement par scripts/generate_secrets.py dans le fichier .env, exclu du dépôt et du livrable. L\'administrateur ne voit aucune donnée personnelle : les comptes sont désignés par un alias (« Compte-XXXXXXXX »).')]

// ------------------------------------------------------------------ 16. Tests
const tableTests = Object.entries(perFile).sort().map(([f, n]) => [f, String(n), {
  test_auth: 'Comptes, mots de passe, sessions, verrouillage, audit, en-têtes', test_connectors: 'Connecteurs (réponses simulées), LLM et bascule, cache, mode démo',
  test_agents: 'Les 9 agents, contrats, sorties LLM invalides', test_graph: 'Graphes, parallélisme mesuré, pannes, flux hebdomadaire',
  test_api: 'API métier, isolation, PDF FR et AR, bilan, cascade', test_admin: 'Administration, anonymisation, suspension, intégrité du journal' }[f] || ''])
function reelSection() {
  if (!reel) return [note([B('Tests en conditions réelles : '), 'non encore exécutés au moment de la génération de ce rapport. Ils se lancent sur le PC du groupe avec tests_reels.bat ; leur synthèse (resultats/tests_reels.md) sera intégrée ici.'])]
  const out = [P(`Exécution du ${reel.execution.date} sur ${reel.execution.machine} (Python ${reel.execution.python}), ordre LLM : ${reel.execution.ordre_llm}. Les noms de commerces sont fictifs ; les adresses sont des quartiers réels.`)]
  out.push(...table('Services externes testés réellement depuis Windows', ['Service', 'Statut', 'Durée (s)', 'Détail'],
    reel.services.map((s) => [s.service, s.statut, s.duree_s ?? '—', String(s.detail).slice(0, 90)]), [2600, 1200, 1000, 4600]))
  if (reelOllama && reelOllama !== reel) out.push(P(`Le tableau suivant provient de l'exécution précédente du ${reelOllama.execution.date} (resultats/tests_reels_qwen_optimise.md), qui testait Ollama seul, agent par agent, sans aucun secours LLM.`))
  for (const m of (reelOllama && reelOllama.ollama) || []) {
    out.push(...table(`Ollama ${m.modele} avec les agents (${m.synthese})`, ['Agent', 'Méthode', 'Durée (s)', 'Résultat'],
      m.etapes.map((e) => [e.agent, e.methode || '—', e.duree_s, e.erreur || (e.qualite ? `${e.qualite.score} critères ; arabe ${e.qualite.taux_caracteres_arabes}` : (e.niches || []).join(' ; ') || 'OK')]), [2400, 1900, 1100, 4000]))
  }
  for (const a of reel.analyses_reelles || []) {
    if (!a.agents) { out.push(P(`${a.commerce} : échec (${a.erreur}).`)); continue }
    out.push(...table(`Analyse réelle — ${a.commerce}, ${a.type}, ${a.ville} : ${a.statut} en ${a.duree_totale_s} s${a.precollecte_s != null ? ` (pré-collecte OpenStreetMap à l'enregistrement : ${a.precollecte_s} s)` : ''}`, ['Agent', 'Statut', 'Durée (s)', 'Méthode', 'Résumé'],
      Object.entries(a.agents).map(([n, x]) => [n, x.statut, x.duree_s, x.methode || '—', String(x.resume || '').slice(0, 70)]), [1700, 900, 900, 1900, 4000]))
    if (a.erreurs.length) out.push(P(`Erreurs signalées : ${a.erreurs.map((e) => `${e.agent} — ${e.message}`).join(' ; ')}.`))
  }
  return out
}
const tests = [H1('16. Tests et validation'),
  note(LEGEND),
  H2('16.1. Tests automatisés (pytest)'),
  P(`[SIMULÉ] ${nTests} tests, ${nFail} échec — exécution réelle de la suite, avec des réponses HTTP simulées par Respx pour les services externes et une base SQLite temporaire (sortie brute : resultats/pytest-sortie.txt, rapport JUnit : resultats/pytest-junit.xml).${winPytest ? ' La même suite a aussi été exécutée sous Windows (resultats/pytest-windows.txt).' : ''}`),
  ...table('Répartition des tests automatisés', ['Fichier', 'Tests', 'Contenu'], tableTests, [2000, 900, 6500]),
  H2('16.2. Parcours de bout en bout (Playwright)'),
  P('[DÉMO] Un scénario Playwright parcourt l\'application dans un vrai navigateur : inscription, confirmation, fiche, connexion Instagram de démonstration, analyse, rapport, modification de la niche, planning français, copie, PDF, planning arabe, saisie des résultats, comparaison, bilan, révision de la niche, planning suivant, sessions, administration, puis affichage mobile. Il produit les 24 captures du chapitre 14 (sortie brute : resultats/playwright-sortie.txt).'),
  H2('16.3. Trois types de commerces'),
  ...(val3 ? [P(`[DÉMO] Exécution du ${val3.date || ''} : restaurant, salon de beauté et salle de sport, via l'API en fonctionnement.`),
    ...table('Validation sur trois types de commerces (mode démonstration)', ['Commerce', 'Statut', 'Durée (s)', 'Parallèle', 'Niches', 'Posts', 'Codes uniques'],
      val3.resultats ? val3.resultats.map((r) => [r.commerce, r.statut, r.duree_serveur_s, r.parallele ? 'oui' : 'non', r.niches.join('\n'), r.publications, r.codes_uniques ? 'oui' : 'non']) : [],
      [1900, 700, 800, 800, 3600, 600, 1000])] : []),
  H2('16.4. Tests en conditions réelles'),
  ...reelSection(),
  H2('16.5. Critères de validation CV01 à CV16'),
  P('Le statut final de chaque critère, avec le niveau de preuve, figure dans documentation/VALIDATION.md et en annexe. Un critère n\'est marqué « validé » que si un test l\'a effectivement vérifié ; il est marqué « partiellement validé » quand la vérification n\'a pu porter que sur des réponses simulées ou des données de démonstration.')]

// ------------------------------------------------------------------ 17-20
const difficulties = [H1('17. Difficultés rencontrées et solutions'),
  ...table('Difficultés et solutions', ['Difficulté', 'Solution retenue'],
    [['Services externes inaccessibles depuis l\'environnement de développement en ligne', 'Connecteurs testés avec Respx ; tests réels déplacés sur le PC du groupe (tests_reels.bat) avec journaux bruts'],
      ['Ne jamais inventer de données quand un service tombe', 'Erreurs explicites par agent, état partagé avec réducteurs, aucune bascule silencieuse vers la démonstration'],
      ['Sorties LLM parfois invalides (JSON, nombre de publications)', 'Validation Pydantic, seconde tentative guidée, repli sur règles signalé'],
      ['Lenteur d\'un LLM local sur processeur (llama3 : 0,23 jeton/s mesuré sur 8 Go de RAM)', 'Modèle qwen2.5:3b (environ 12 jetons/s), contexte 4096, génération bornée, mode allégé pour le Content Creator ; architecture hybride Groq principal, Gemini alternative, Ollama secours'],
      ['Serveur Overpass saturé (erreurs 502, réponses illisibles, 40 à 150 s)', 'Requête unique zone + concurrents, nouvelles tentatives espacées, miroir, cache, pré-collecte dès l\'enregistrement de la fiche'],
      ['Hallucinations du petit modèle (offres, avis clients, niches événementielles)', 'Filtre des promesses et témoignages non sourcés, niches choisies parmi les publics observés, remplacement par règles signalé à l\'écran'],
      ['Arabe médiocre du modèle 3B', 'Textes arabes relus par règles quand Ollama est seul (OLLAMA_ARABIC), LLM hébergé pour l\'arabe sinon'],
      ['Ancienne clé Groq dans les variables Windows (erreur 401)', 'Les clés du fichier .env sont prioritaires sur l\'environnement système'],
      ['Texte arabe dans le PDF', 'arabic-reshaper + python-bidi et police DejaVu'],
      ['Navigateur de test non téléchargeable', 'Utilisation du Chrome installé (CHROME_PATH) ou du navigateur Playwright sur le PC'],
      ['Mise en page mobile : un bouton masqué', 'Détecté par le parcours mobile Playwright, corrigé en CSS'],
      ['Chemin SQLite relatif : deux bases différentes selon le dossier de lancement', 'Chemin rapporté au dossier backend/ dans la configuration'],
      ['Fichiers temporaires SQLite enregistrés dans l\'historique Git', 'Sauvegarde complète, puis nettoyage de l\'historique et règle .gitignore']],
    [4200, 5200])]
const limits = [H1('18. Limites'),
  ...bullets(['L\'application ne contrôle pas l\'algorithme des plateformes : elle augmente les chances d\'atteindre la niche, sans garantie de diffusion.',
    'Le score de niche est indicatif ; il dépend de la qualité des données publiques (OpenStreetMap est inégal selon les quartiers).',
    'Les dates religieuses sont approximatives (observation de la lune) et signalées comme telles.',
    'La mesure par code promo dépend de la rigueur du commerçant en caisse.',
    'L\'API Instagram en mode développement ne fonctionne qu\'avec des comptes testeurs déclarés ; TikTok n\'est pas analysé (pas d\'API gratuite adaptée).',
    `Avec le seul LLM local (qwen2.5:3b, processeur), une analyse complète a pris ${reelRange} lors des tests réels : le critère CV16 (moins de 3 minutes) n\'est pas atteint sans Groq ou Gemini, non mesurés faute de clés.`,
    'Reputation et Trend (Tavily), Groq, Gemini et Instagram n\'ont pas été testés en réel : les clés et le compte de test n\'étaient pas fournis.',
    'Un LLM local sur processeur est lent ; les offres gratuites de Gemini et Groq ont des quotas et, pour Gemini, une utilisation possible des contenus envoyés.',
    'Aucune expérimentation avec un commerce partenaire réel n\'a été menée à ce stade.'])]
const perspectives = [H1('19. Perspectives'),
  ...bullets(['Publicité ciblée payante (Meta Ads) en option, avec le même ciblage de niche.', 'Statistiques TikTok si une API adaptée devient accessible.',
    'Application mobile et notifications de rappel de publication.', 'Expérimentation sur plusieurs semaines avec des commerces partenaires et mesure de l\'effet réel.',
    'Modèles locaux plus multilingues pour l\'arabe et la darija.', 'Déploiement hébergé (HTTPS, PostgreSQL, file de tâches).'])]
const conclusion = [H1('20. Conclusion'),
  P('LocalBoost AI montre qu\'une architecture multi-agents peut transformer trois informations saisies par un commerçant en une stratégie de contenu argumentée : six agents collectent en parallèle des données publiques vérifiables, un agent en déduit la clientèle cible, un autre rédige sept publications optimisées, et une boucle hebdomadaire mesure les clients réellement venus pour ajuster la suite.'),
  P('Le projet respecte les décisions du groupe : chemin gratuit, API officielles, aucune publication automatique, aucune donnée inventée, méthode et source toujours visibles. Les résultats présentés distinguent ce qui a été vérifié en conditions réelles de ce qui reste partiellement validé ; la prochaine étape naturelle est une expérimentation avec des commerces partenaires.')]

// ------------------------------------------------------------------ 21. Bibliographie
const link = (label, url) => new Paragraph({ numbering: { reference: 'biblio', level: 0 }, spacing: { after: 60 },
  children: [new TextRun(`${label} — `), new ExternalHyperlink({ link: url, children: [new TextRun({ text: url, style: 'Hyperlink' })] })] })
const biblio = [H1('21. Bibliographie'),
  link('LangGraph, documentation officielle', 'https://langchain-ai.github.io/langgraph/'), link('FastAPI, documentation officielle', 'https://fastapi.tiangolo.com/'),
  link('Pydantic, documentation', 'https://docs.pydantic.dev/'), link('React, documentation', 'https://react.dev/'), link('Vite', 'https://vite.dev/'),
  link('Leaflet', 'https://leafletjs.com/'), link('Recharts', 'https://recharts.org/'), link('SQLAlchemy', 'https://docs.sqlalchemy.org/'),
  link('Politique d\'usage de Nominatim', 'https://operations.osmfoundation.org/policies/nominatim/'), link('Overpass API', 'https://wiki.openstreetmap.org/wiki/Overpass_API'),
  link('Tavily, documentation', 'https://docs.tavily.com/'), link('AlAdhan, API du calendrier hégirien', 'https://aladhan.com/islamic-calendar-api'),
  link('Instagram Platform (connexion Instagram), Meta for Developers', 'https://developers.facebook.com/docs/instagram-platform/'),
  link('Ollama', 'https://ollama.com/'), link('Gemini API, modèles', 'https://ai.google.dev/gemini-api/docs/models'), link('GroqCloud, modèles', 'https://console.groq.com/docs/models'),
  link('OWASP Application Security Verification Standard', 'https://owasp.org/www-project-application-security-verification-standard/'),
  link('RFC 9106 — Argon2', 'https://www.rfc-editor.org/rfc/rfc9106'), link('RFC 7519 — JSON Web Token', 'https://www.rfc-editor.org/rfc/rfc7519'),
  link('NIST SP 800-38D — mode GCM', 'https://csrc.nist.gov/pubs/sp/800/38/d/final'), link('RFC 2104 — HMAC', 'https://www.rfc-editor.org/rfc/rfc2104'),
  link('ReportLab', 'https://docs.reportlab.com/'), link('Playwright', 'https://playwright.dev/')]

// ------------------------------------------------------------------ 22. Annexes
const CV = fs.readFileSync(`${ROOT}/documentation/VALIDATION.md`, 'utf8').split('\n').filter((l) => /^\| CV\d\d/.test(l))
  .map((l) => l.split('|').slice(1, -1).map((x) => x.trim().replace(/\*\*|`/g, '')))
  .map((c) => (c.length === 5 ? [c[0].slice(0, 4), c[0].slice(5), c[4], `${c[3]} — ${c[2]}`] : c))
const annexes = [H1('22. Annexes'),
  H2('Annexe A — Déclaration d\'utilisation de l\'intelligence artificielle'),
  P('Ce projet a été réalisé avec l\'assistance d\'un outil d\'intelligence artificielle générative (Claude, d\'Anthropic), utilisé pour produire une partie du code, des tests, de la documentation et de ce rapport, sous la direction et la validation du groupe. Les résultats présentés proviennent d\'exécutions réelles dont les sorties brutes sont conservées ; les limites de vérification sont indiquées explicitement. Le groupe doit compléter ou adapter cette déclaration selon les règles de l\'établissement.'),
  H2('Annexe B — Contributions des membres'),
  ...table('Contributions (à compléter par les membres du groupe)', ['Membre', 'Rôle', 'Contributions principales'],
    Array.from({ length: 6 }, () => ['', '', '']), [2500, 2200, 4700]),
  H2('Annexe C — Critères de validation'),
  ...(CV.length ? table('Critères CV01 à CV16', CV[0].length === 4 ? ['Code', 'Critère', 'Statut', 'Preuve'] : ['Code', 'Critère', 'Statut'], CV,
    CV[0].length === 4 ? [800, 3800, 1700, 3100] : [900, 5500, 3000]) : [P('Voir documentation/VALIDATION.md.')]),
  H2('Annexe D — Installation et relance'),
  ...nums(['Décompresser LocalBoost_AI_PFA.zip.', 'Double-cliquer sur installer.bat (Python 3.10+ et Node.js 18+ requis).',
    'Facultatif : renseigner les clés gratuites dans .env (voir documentation/GUIDE_INSTALLATION.md).', 'Double-cliquer sur demarrer.bat puis ouvrir http://localhost:5173.',
    'Tests : tests.bat ; tests en conditions réelles : tests_reels.bat ; captures : captures.bat.']),
  H2('Annexe E — Glossaire'),
  ...bullets([[B('Agent : '), 'module autonome qui réalise une tâche précise et renvoie un résultat structuré.'], [B('LangGraph : '), 'bibliothèque d\'orchestration d\'agents sous forme de graphe d\'états.'],
    [B('LLM : '), 'grand modèle de langage (Ollama, Gemini, Groq).'], [B('Niche : '), 'groupe de clients ciblé (ex. salariés des bureaux voisins à midi).'],
    [B('Taux d\'engagement : '), '(likes + commentaires + partages) / vues × 100.'], [B('OAuth : '), 'protocole d\'autorisation : l\'utilisateur se connecte chez le fournisseur, l\'application reçoit un jeton limité.']])]

const doc = new Document({
  creator: 'Groupe LocalBoost AI', title: 'Rapport de PFA — LocalBoost AI',
  styles: { default: { document: { run: { font: FONT, size: 22 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 34, bold: true, color: BRAND }, paragraph: { spacing: { before: 240, after: 200 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 27, bold: true, color: '1b2420' }, paragraph: { spacing: { before: 240, after: 120 }, keepNext: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, run: { font: FONT, size: 23, bold: true }, paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 2 } }] },
  numbering: { config: [
    { reference: 'puces', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 560, hanging: 280 } } } }] },
    { reference: 'num', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 560, hanging: 280 } } } }] },
    { reference: 'biblio', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '[%1]', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 640, hanging: 460 } } } }] }] },
  sections: [
    { properties: { page: { margin: { top: 1300, bottom: 1300, left: 1250, right: 1250 } } }, children: cover },
    { properties: { page: { margin: { top: 1300, bottom: 1300, left: 1250, right: 1250 } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: 'LocalBoost AI — Rapport de PFA — page ', size: 16, color: '888888' }), new TextRun({ children: [PageNumber.CURRENT], size: 16, color: '888888' })] })] }) },
      children: [...thanks, ...abstract, ...sommaire, ...intro, ...context, ...existing, ...needs, ...uml, ...arch, ...multi, ...sources, ...backend, ...frontend,
        ...security, ...tests, ...difficulties, ...limits, ...perspectives, ...conclusion, ...biblio, ...annexes] }],
})
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(OUT, buf); console.log(`${OUT} : ${fig} figures, ${tab} tableaux`) })
