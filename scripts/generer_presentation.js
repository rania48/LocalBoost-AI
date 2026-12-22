const pptxgen = require('pptxgenjs')
const fs = require('fs')
const { applyTheme } = require('/mnt/skills/public/pptx/scripts/apply_theme.js')

const ROOT = '/home/claude/localboost'
const OUT = process.argv[2] || `${ROOT}/presentation.pptx`
const junit = fs.readFileSync(`${ROOT}/resultats/pytest-junit.xml`, 'utf8')
const NT = Number(junit.match(/tests="(\d+)"/)[1])
const perFile = {}; for (const m of junit.matchAll(/classname="[^"]*?(test_\w+)"/g)) perFile[m[1]] = (perFile[m[1]] || 0) + 1
const reel = fs.existsSync(`${ROOT}/resultats/tests_reels.json`) ? JSON.parse(fs.readFileSync(`${ROOT}/resultats/tests_reels.json`, 'utf8')) : null
const CVROWS = fs.readFileSync(`${ROOT}/documentation/VALIDATION.md`, 'utf8').split('\n').filter((l) => /^\| CV\d\d/.test(l))
const nValid = CVROWS.filter((l) => /\| *Validé[^|]*\|? *$|\| Validé/.test(l) && !/Partiellement/.test(l)).length
const THEME = { name: 'LocalBoost', headFontFace: 'Cambria', bodyFontFace: 'Calibri',
  colors: { dk1: '1B2420', lt1: 'FFFFFF', dk2: '1F6F5B', lt2: 'F3F6F4', accent1: '1F6F5B', accent2: 'D9A441', accent3: '2563EB', accent4: 'B91C1C', accent5: '6B7772', accent6: 'F6E7C8', hlink: '1F6F5B', folHlink: '6B7772' } }

const pres = new pptxgen()
pres.layout = 'LAYOUT_WIDE' // 13.33 x 7.5
pres.title = 'LocalBoost AI — soutenance'
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace }
const C = pres.SchemeColor

pres.defineSlideMaster({ title: 'SOMBRE', background: { color: C.text2 }, objects: [
  { placeholder: { options: { name: 'title', type: 'title', x: 0.8, y: 2.2, w: 11.7, h: 1.4, fontSize: 48, bold: true, color: C.background1, fontFace: 'Cambria' }, text: '' } },
  { placeholder: { options: { name: 'body', type: 'body', x: 0.8, y: 3.7, w: 11.7, h: 1.6, fontSize: 20, color: C.accent6 }, text: '' } }] })
pres.defineSlideMaster({ title: 'CONTENU', background: { color: C.background1 }, margin: [0.5, 0.6, 0.6, 0.6],
  slideNumber: { x: 12.4, y: 7.0, fontSize: 10, color: C.accent5 },
  objects: [
    { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true, color: C.text1, fontFace: 'Cambria', valign: 'middle' }, text: '' } },
    { text: { text: 'LocalBoost AI · PFA 2026-2027', options: { x: 0.6, y: 7.0, w: 5, h: 0.3, fontSize: 10, color: C.accent5 } } }] })

const sections = new Set()
function slide(master, section) {
  if (!sections.has(section)) { pres.addSection({ title: section }); sections.add(section) }
  return pres.addSlide({ masterName: master, sectionTitle: section })
}
const txt = (s, text, o) => s.addText(text, { isTextBox: true, fontFace: 'Calibri', color: C.text1, ...o })
function card(s, x, y, w, h, title, body, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.12, objectName: `carte ${title}` })
  txt(s, title, { x: x + 0.2, y: y + 0.15, w: w - 0.4, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0 })
  txt(s, body, { x: x + 0.2, y: y + 0.65, w: w - 0.4, h: h - 0.8, fontSize: 14, valign: 'top', margin: 0 })
}
function pic(s, file, x, y, maxW, maxH) {
  const b = fs.readFileSync(file); const w = b.readUInt32BE(16), h = b.readUInt32BE(20); const k = Math.min(maxW / w, maxH / h)
  s.addImage({ path: file, x: x + (maxW - w * k) / 2, y, w: w * k, h: h * k, altText: file.split('/').pop() })
}
const D = `${ROOT}/conception`, CAP = `${ROOT}/captures`

// 1. Titre
let s = slide('SOMBRE', 'Introduction')
s.addText('LocalBoost AI', { placeholder: 'title' })
s.addText('Une agence marketing automatique multi-agents pour les petits commerces locaux', { placeholder: 'body' })
txt(s, '[Membres du groupe] · Encadrant : [nom] · Année 2026-2027', { x: 0.8, y: 6.3, w: 11, h: 0.4, fontSize: 14, color: C.background1 })
s.addNotes('Bonjour. Nous présentons LocalBoost AI, une agence marketing automatique fondée sur une architecture multi-agents, destinée aux petits commerces locaux.')

// 2. Problème
s = slide('CONTENU', 'Introduction')
s.addText('Les petits commerces publient sans stratégie', { placeholder: 'title' })
card(s, 0.6, 1.6, 3.9, 2.4, 'Quelle clientèle ?', 'Le commerçant ne sait pas qui fréquente son quartier ni quelle niche viser.')
card(s, 4.72, 1.6, 3.9, 2.4, 'Quoi publier, quand ?', 'Pas d\'idées, pas d\'horaire, pas de hashtags locaux : les posts passent inaperçus.')
card(s, 8.84, 1.6, 3.9, 2.4, 'Est-ce que ça marche ?', 'Les likes ne disent pas si des clients sont venus. Une agence coûte trop cher.')
txt(s, 'Problématique : identifier automatiquement la clientèle d\'un commerce à partir de sa localisation et de son activité, puis produire des publications qui augmentent ses chances de l\'atteindre — gratuitement et légalement.', { x: 0.6, y: 4.5, w: 12.1, h: 1.1, fontSize: 18, italic: true, color: C.text2 })
s.addNotes('Trois problèmes : la cible, le contenu, la mesure. Notre problématique...')

// 3. Solution
s = slide('CONTENU', 'Solution')
s.addText('Trois informations suffisent', { placeholder: 'title' })
const steps = [['1', 'Le commerçant saisit', 'nom, localisation, type de service'], ['2', '9 agents analysent', 'quartier, concurrents, avis, calendrier, tendances, Instagram'],
  ['3', 'Deux niches', 'score 0-100 et justification, modifiables'], ['4', '7 publications', 'accroche, script, légende, hashtags, horaire, code promo'], ['5', 'Mesure et ajustement', 'codes promo utilisés → bilan → semaine suivante']]
steps.forEach(([n, t, d], i) => {
  const x = 0.6 + i * 2.48
  s.addShape(pres.shapes.OVAL, { x: x + 0.75, y: 1.7, w: 0.8, h: 0.8, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: `étape ${n}` })
  txt(s, n, { x: x + 0.75, y: 1.7, w: 0.8, h: 0.8, fontSize: 24, bold: true, color: C.background1, align: 'center', valign: 'middle', margin: 0 })
  txt(s, t, { x, y: 2.75, w: 2.3, h: 0.7, fontSize: 17, bold: true, align: 'center' })
  txt(s, d, { x, y: 3.45, w: 2.3, h: 1.4, fontSize: 14, align: 'center', color: C.accent5, valign: 'top' })
})
txt(s, 'L\'application ne contrôle pas l\'algorithme d\'Instagram ou de TikTok : elle optimise le contenu (localisation, hashtags, horaire, format) pour augmenter les chances d\'atteindre la niche.', { x: 0.6, y: 5.4, w: 12.1, h: 1, fontSize: 15, color: C.text2 })
s.addNotes('Le commerçant ne saisit que trois champs. Tout le reste est collecté par les agents.')

// 4. Architecture
s = slide('CONTENU', 'Conception')
s.addText('Une architecture en couches', { placeholder: 'title' })
pic(s, `${D}/01_architecture.png`, 0.6, 1.3, 5.6, 5.5)
card(s, 6.6, 1.5, 6.1, 1.5, 'Frontend React', 'Ne parle qu\'au backend, par API REST. Carte Leaflet, graphiques Recharts.')
card(s, 6.6, 3.15, 6.1, 1.5, 'Backend FastAPI + SQLite', 'Sécurité, contrôle de propriété, lancement du graphe en tâche de fond.')
card(s, 6.6, 4.8, 6.1, 1.7, 'LangGraph + connecteurs', 'Les agents passent uniquement par des connecteurs : cache, délais, erreurs, mode réel ou démo.')
s.addNotes('React affiche, FastAPI traite, LangGraph coordonne, les connecteurs collectent, SQLite stocke.')

// 5. LangGraph
s = slide('CONTENU', 'Conception')
s.addText('Six agents en parallèle, puis la niche guide le contenu', { placeholder: 'title' })
pic(s, `${D}/05_workflow_langgraph_analyse.png`, 0.6, 1.4, 7.4, 4.5)
card(s, 8.4, 1.5, 4.3, 2.3, 'Parallélisme mesuré', 'Test : agents ralentis à 0,5 s → durée cumulée ≥ 2,9 s pour moins de 1,2 s réelle.')
card(s, 8.4, 4.0, 4.3, 2.3, 'Résilience', 'Un agent en échec est signalé ; les autres branches continuent et aucune donnée n\'est inventée.')
txt(s, 'Graphe exporté directement du code', { x: 0.6, y: 6.1, w: 7.4, h: 0.4, fontSize: 11, color: C.accent5, align: 'center' })
s.addNotes('Ce graphe est exporté du code. Les six collecteurs sont dans la même super-étape. Un réducteur fusionne leurs résultats dans l\'état partagé.')

// 5b. Pourquoi LangGraph
s = slide('CONTENU', 'Conception')
s.addText('Pourquoi LangGraph ?', { placeholder: 'title' })
card(s, 0.6, 1.5, 3.95, 2.4, 'Parallélisme natif', 'Les 6 collecteurs sont dans la même super-étape ; Audience Discovery attend les 6 (fan-in).')
card(s, 4.72, 1.5, 3.95, 2.4, 'État partagé sûr', 'Réducteurs : les erreurs s\'additionnent, les horaires se fusionnent, sans écrasement.')
card(s, 8.84, 1.5, 3.95, 2.4, 'Graphe documentable', 'Les diagrammes du rapport sont exportés du code : impossible de diverger.')
card(s, 0.6, 4.1, 5.9, 2.4, 'Deux flux, un seul outil', 'Analyse : géocodage → 6 collecteurs → niche → contenu → validation. Hebdomadaire : collecte des résultats → bilan → contenu → validation.')
card(s, 6.8, 4.1, 5.9, 2.4, 'Alternatives écartées', 'Boucle asyncio maison : pas d\'état ni de graphe. CrewAI / AutoGen : conversations entre LLM, peu adaptées à des agents de calcul déterministes.', C.accent6)
s.addNotes('LangGraph nous apporte le parallélisme réel, un état partagé typé, des arêtes conditionnelles et des graphes exportables.')

// 6. Les 9 agents
s = slide('CONTENU', 'Réalisation')
s.addText('Neuf agents spécialisés', { placeholder: 'title' })
const agents = [['Geo-Zone', 'Regarde ce qu\'il y a autour : écoles, bureaux, gares… donc qui passe.'], ['Competitor', 'Trouve les concurrents proches et s\'ils sont actifs en ligne.'], ['Reputation', 'Lit ce que les avis publics disent du commerce, avec la source.'],
  ['Calendar', 'Repère les fêtes et occasions des 3 semaines à venir.'], ['Trend', 'Cherche ce qui est à la mode dans le secteur, avec la source.'], ['Performance Analyst', 'Si Instagram est connecté : ce qui a déjà marché.'],
  ['Audience Discovery', 'Choisit les 2 clientèles à viser et explique pourquoi.'], ['Content Creator', 'Écrit 7 publications prêtes à copier, avec un code promo.'], ['Performance Checker', 'Compte les clients venus et dit quoi changer.']]
agents.forEach(([t, d], i) => card(s, 0.6 + (i % 3) * 4.12, 1.45 + Math.floor(i / 3) * 1.75, 3.95, 1.55, t, d, i >= 6 ? C.accent6 : C.background2))
s.addNotes('Chaque agent a son module, ses consignes, ses schémas Pydantic et ses tests. Les chiffres sont calculés en Python, jamais par le LLM.')

// 6b. LLM
s = slide('CONTENU', 'Réalisation')
s.addText('Un LLM au choix, une méthode toujours visible', { placeholder: 'title' })
pic(s, `${CAP}/08_analyse_terminee.png`, 0.6, 1.35, 6.6, 4.2)
card(s, 7.5, 1.5, 5.2, 1.6, 'Architecture hybride', 'Groq principal, Gemini alternative, Ollama local (qwen2.5:3b) en secours.')
card(s, 7.5, 3.3, 5.2, 1.6, 'JSON validé', 'Pydantic vérifie chaque sortie ; une seconde tentative, puis repli sur règles signalé.')
card(s, 7.5, 5.1, 5.2, 1.5, 'Transparence', 'Chaque carte d\'agent affiche sa durée réelle et la méthode utilisée.')
s.addNotes('La méthode réellement utilisée est affichée : LLM Groq, Gemini, Ollama, règles ou calcul. Sur notre PC de 8 Go, llama3 produisait 0,23 jeton/s : nous avons choisi qwen2.5:3b en secours local et Groq comme fournisseur principal.')

// 7. Démo : rapport
s = slide('CONTENU', 'Démonstration')
s.addText('Le rapport : niches, quartier, concurrents', { placeholder: 'title' })
pic(s, `${CAP}/09_rapport_niches.png`, 0.6, 1.4, 6.0, 4.4)
pic(s, `${CAP}/10_rapport_quartier.png`, 6.75, 1.4, 6.0, 4.4)
txt(s, 'Captures réelles de l\'application, mode démonstration (données fictives marquées « Données de démonstration »).', { x: 0.6, y: 5.95, w: 12.1, h: 0.6, fontSize: 12, color: C.accent5 })
s.addNotes('Démonstration en direct si possible. Montrer la mention Données de démonstration.')

// 8. Planning
s = slide('CONTENU', 'Démonstration')
s.addText('Sept publications prêtes à publier', { placeholder: 'title' })
pic(s, `${CAP}/15_planning_francais.png`, 0.6, 1.35, 6.2, 5.4)
card(s, 7.2, 1.5, 5.5, 1.6, 'Instagram et TikTok', 'Format, horaire et ton adaptés à chaque plateforme.')
card(s, 7.2, 3.3, 5.5, 1.6, 'Code promo unique', 'Généré en Python, unique en base, à présenter en caisse.')
card(s, 7.2, 5.1, 5.5, 1.6, 'Copie et export PDF', 'Une publication se copie en un clic ; le planning s\'exporte en PDF (arabe inclus).')

// 9. Mesure
s = slide('CONTENU', 'Démonstration')
s.addText('Mesurer les clients réellement venus', { placeholder: 'title' })
pic(s, `${CAP}/20_bilan_hebdomadaire.png`, 0.6, 1.35, 6.2, 5.4)
txt(s, [{ text: 'Score d\'une publication', options: { bold: true, breakLine: true, fontSize: 18, color: C.text2 } },
  { text: 'clients venus avec le code × 10 + taux d\'engagement', options: { breakLine: true } },
  { text: ' ', options: { breakLine: true } },
  { text: 'Le bilan produit des consignes que l\'agent Content Creator applique au planning suivant (graphe hebdomadaire).', options: {} }],
  { x: 7.2, y: 1.6, w: 5.5, h: 3, fontSize: 16, valign: 'top' })
txt(s, 'Valeurs saisies pendant le test : ce ne sont pas des résultats marketing réels.', { x: 7.2, y: 5.6, w: 5.5, h: 0.8, fontSize: 13, italic: true, color: C.accent4 })

// 10. Sécurité
s = slide('CONTENU', 'Réalisation')
s.addText('La sécurité dès la conception', { placeholder: 'title' })
const sec = [['Argon2id', 'mots de passe de 12 caractères minimum'], ['Lien unique 24 h', 'compte inactif avant confirmation'], ['JWT 15 min', 'rafraîchissement 7 jours, rotation, détection de réutilisation'],
  ['Verrouillage', '15 min après 5 échecs ; limitation de débit'], ['AES-256-GCM', 'e-mails et jetons Instagram chiffrés'], ['Propriété', 'ressource d\'un autre compte = 404'],
  ['Injection de prompt', 'données web délimitées, jamais des instructions'], ['Audit chaîné', 'toute modification du journal détectée']]
sec.forEach(([t, d], i) => card(s, 0.6 + (i % 4) * 3.07, 1.5 + Math.floor(i / 4) * 2.55, 2.9, 2.3, t, d))

// 11. Tests
s = slide('CONTENU', 'Validation')
s.addText('Des tests réellement exécutés', { placeholder: 'title' })
const stats = [[`${NT}/${NT}`, 'tests backend réussis'], ['24', 'captures du parcours E2E'], ['3', 'types de commerces validés'], [reel ? String((reel.services || []).filter((x) => x.statut === 'OK').length) : '—', 'services réels joignables (Windows)']]
stats.forEach(([n, l], i) => { const x = 0.6 + i * 3.07
  txt(s, n, { x, y: 1.5, w: 2.9, h: 1.0, fontSize: 40, bold: true, color: C.text2, fontFace: 'Cambria', margin: 0 })
  txt(s, l, { x, y: 2.5, w: 2.9, h: 0.6, fontSize: 14, color: C.accent5, margin: 0 }) })
s.addChart(pres.charts.BAR, [{ name: 'Tests', labels: Object.keys(perFile).map((k) => k.replace('test_', '')), values: Object.values(perFile) }], {
  x: 0.6, y: 3.4, w: 12.1, h: 3.3, barDir: 'bar', chartColors: ['1F6F5B'], showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 12, dataLabelFontFace: '+mn-lt',
  catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt', catAxisLabelColor: '1B2420', valAxisHidden: true, valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, showLegend: false,
  showTitle: true, title: 'Tests réussis par fichier (pytest, réponses externes simulées)', titleFontSize: 14, titleFontFace: '+mn-lt' })
s.addNotes('Les tests pytest simulent les services externes ; les tests en conditions réelles ont été lancés sur notre PC Windows (tests_reels.bat).')


// 11b. Tests réels
if (reel) {
  s = slide('CONTENU', 'Validation')
  s.addText('Tests en conditions réelles sur notre PC', { placeholder: 'title' })
  const rows = [['Service', 'Statut', 'Durée (s)']].concat(reel.services.map((x) => [x.service, x.statut, x.duree_s == null ? '—' : String(x.duree_s)]))
  s.addTable(rows.map((r, i) => r.map((c) => ({ text: c, options: { bold: i === 0, color: i === 0 ? 'FFFFFF' : '1B2420', fill: { color: i === 0 ? '1F6F5B' : (/OK/.test(r[1]) ? 'E3F1EC' : 'F7F4EE') } } }))),
    { x: 0.6, y: 1.5, w: 6.2, colW: [3.4, 1.6, 1.2], fontSize: 13, fontFace: 'Calibri', border: { type: 'solid', color: 'FFFFFF', pt: 1 } })
  const an = (reel.analyses_reelles || []).filter((a) => a.duree_totale_s != null)
  s.addChart(pres.charts.BAR, [{ name: 'Durée (s)', labels: an.map((a) => a.type), values: an.map((a) => a.duree_totale_s) }], {
    x: 7.1, y: 1.5, w: 5.6, h: 3.8, barDir: 'col', chartColors: ['1F6F5B'], showValue: true, dataLabelPosition: 'outEnd', dataLabelFontSize: 12, dataLabelFontFace: '+mn-lt', dataLabelFormatCode: '0', valAxisMinVal: 0,
    catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt', catAxisLabelColor: '1B2420', valAxisHidden: true, valGridLine: { style: 'none' }, catGridLine: { style: 'none' }, showLegend: false,
    showTitle: true, title: 'Analyse complète en mode réel (s), LLM local seul', titleFontSize: 14, titleFontFace: '+mn-lt' })
  txt(s, 'Objectif : 180 s. Avec Ollama seul sur processeur, il n\'est pas atteint ; Groq (principal) n\'a pas pu être mesuré faute de clé.', { x: 7.1, y: 5.4, w: 5.6, h: 0.9, fontSize: 14, italic: true, color: C.accent5 })
  s.addNotes('Ces tests ont réellement appelé Nominatim, Overpass, AlAdhan et Ollama depuis Windows, pour trois commerces fictifs situés dans de vrais quartiers. Reputation et Trend ont échoué proprement : la clé Tavily manquait, et l\'analyse a continué sans rien inventer.')
}

// 12. Honnêteté
s = slide('CONTENU', 'Validation')
s.addText('Ce qui est validé, et ce qui reste à vérifier', { placeholder: 'title' })
const cvStatus = CVROWS.map((l) => { const c = l.split('|').map((x) => x.trim()); return [c[1].slice(0, 4), c.length >= 6 ? c[3] : c.slice(-2)[0]] })
const okCv = cvStatus.filter(([, st]) => /^Validé/.test(st)).map(([c]) => c), partCv = cvStatus.filter(([, st]) => /Partiel/.test(st)).map(([c]) => c)
card(s, 0.6, 1.5, 5.9, 3.2, `Validé (${okCv.length} critères sur 16)`, okCv.join(', '))
card(s, 6.8, 1.5, 5.9, 3.2, `Partiellement validé (${partCv.length})`, partCv.join(', ') + ' — Instagram et Tavily non testés en réel (clés absentes), aucun commerce partenaire, plus de 3 min avec le seul LLM local.', C.accent6)
s.addNotes('Nous préférons présenter honnêtement les limites de vérification.')

// 13. Conclusion
s = slide('SOMBRE', 'Conclusion')
s.addText('Perspectives', { placeholder: 'title' })
s.addText([{ text: 'Validation en conditions réelles avec un commerce partenaire', options: { bullet: true, breakLine: true } },
  { text: 'Campagnes sponsorisées ciblées, validées par le commerçant', options: { bullet: true, breakLine: true } },
  { text: 'Connexion TikTok et application mobile', options: { bullet: true } }], { placeholder: 'body' })
s.addNotes('Merci de votre attention. Nous sommes prêts pour vos questions.')

pres.writeFile({ fileName: OUT }).then(async () => { await applyTheme(OUT, THEME); console.log('ok') })
