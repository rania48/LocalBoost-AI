// Parcours complet de bout en bout dans le vrai frontend, avec les 24 captures d'écran du rapport (../../captures/).
// Les captures sont prises par Playwright sur l'application en fonctionnement : aucune maquette, aucune retouche.
// Mode démonstration : les données affichées sont fictives et la mention « Données de démonstration » reste visible.
const { execFileSync } = require('node:child_process')
const fs = require('node:fs')
const path = require('node:path')
const { expect, test } = require('@playwright/test')

const ROOT = path.resolve(__dirname, '../..')
const SHOTS = path.join(ROOT, 'captures')
const PY = [path.join(ROOT, 'backend/.venv/Scripts/python.exe'), path.join(ROOT, 'backend/.venv/bin/python')].find((p) => fs.existsSync(p))
const STAMP = Date.now()
const EMAIL = `youssef.${STAMP}@exemple.ma`
const ADMIN = `admin.${STAMP}@exemple.ma`
const OTHER = `visiteur.${STAMP}@exemple.ma`
const PASSWORD = 'Tajine-Maarif-2026!'
// Avec un LLM local (Ollama sur processeur), une analyse ou une régénération peut prendre plusieurs minutes.
const LONG = Number(process.env.E2E_LLM_TIMEOUT_MS || 240_000)

async function shot(page, name) {
  // attend la disparition des notifications pour des captures lisibles (elles restent visibles pour l'utilisateur)
  await page.locator('.toast').first().waitFor({ state: 'detached', timeout: 6000 }).catch(() => {})
  await page.screenshot({ path: path.join(SHOTS, `${name}.png`) })
}
async function lastLink(request, email, kind) {
  const mails = await (await request.get(`/api/dev/outbox?email=${encodeURIComponent(email)}`)).json()
  return mails.at(-1).body.match(new RegExp(`/${kind}\\?token=[\\w-]+`))[0]
}
async function login(page, email) {
  await page.goto('/connexion')
  await page.getByLabel('Adresse e-mail').fill(email)
  await page.getByLabel('Mot de passe').fill(PASSWORD)
  await page.getByRole('button', { name: 'Se connecter' }).click()
}

test('parcours commerçant complet et administration (démo)', async ({ page, request, browser }) => {
  test.setTimeout(Number(process.env.E2E_TOTAL_TIMEOUT_MS || 300_000))
  fs.mkdirSync(SHOTS, { recursive: true })

  // 01 Accueil
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Trouvez votre clientèle')
  await shot(page, '01_accueil')

  // 02 Inscription (mot de passe trop court refusé d'abord)
  await page.getByRole('link', { name: 'Créer un compte' }).first().click()
  await page.getByLabel('Adresse e-mail').fill(EMAIL)
  await page.getByLabel('Mot de passe', { exact: true }).fill('court')
  await page.getByLabel('Confirmer le mot de passe').fill('court')
  await page.getByRole('button', { name: 'Créer mon compte' }).click()
  await expect(page.getByRole('alert')).toContainText('12 caractères')
  await page.getByLabel('Mot de passe', { exact: true }).fill(PASSWORD)
  await page.getByLabel('Confirmer le mot de passe').fill(PASSWORD)
  await shot(page, '02_inscription')
  await page.getByRole('button', { name: 'Créer mon compte' }).click()
  await expect(page.getByText("Boîte d'envoi de démonstration")).toBeVisible()

  // 03 Confirmation de l'e-mail (connexion refusée avant : CV01)
  await login(page, EMAIL)
  await expect(page.getByRole('alert')).toContainText('Confirmez')
  await page.goto(await lastLink(request, EMAIL, 'confirmer'))
  await expect(page.getByText('Adresse confirmée')).toBeVisible()
  await shot(page, '03_confirmation_email')

  // 04 Connexion
  await page.goto('/connexion')
  await page.getByLabel('Adresse e-mail').fill(EMAIL)
  await page.getByLabel('Mot de passe').fill(PASSWORD)
  await shot(page, '04_connexion')
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page.getByRole('heading', { name: 'Mon commerce' })).toBeVisible()

  // 05 Fiche commerce : trois champs obligatoires (CV04)
  await page.getByLabel('Nom du commerce *').fill('Dar Tajine (fictif)')
  await page.getByLabel('Type de service *').fill('Restaurant marocain')
  await page.getByLabel('Adresse ou quartier *').fill('Maârif')
  await page.getByLabel('Ville').fill('Casablanca')
  await shot(page, '05_fiche_commerce')
  await page.getByRole('button', { name: 'Enregistrer le commerce' }).click()
  await expect(page.getByText('Commerce enregistré')).toBeVisible()

  // 06 Compte Instagram de démonstration
  await page.getByRole('button', { name: 'Connecter un compte de démonstration' }).click()
  await expect(page.getByText('Compte Instagram de démonstration connecté')).toBeVisible()
  await shot(page, '06_commerce_instagram')

  // 07-08 Analyse : cartes d'agents, puis toutes terminées
  await page.getByRole('button', { name: "Lancer l'analyse" }).click()
  await expect(page.getByRole('heading', { name: 'Analyse en cours' })).toBeVisible()
  await expect(page.locator('.agent-card').first()).toBeVisible()
  await page.screenshot({ path: path.join(SHOTS, '07_analyse_en_cours.png') }) // état réel au moment de la capture
  await expect(page.getByRole('button', { name: 'Voir le rapport' })).toBeVisible({ timeout: LONG })
  await expect(page.locator('.agent-card.a-done')).toHaveCount(10)
  await expect(page.getByTestId('parallel-proof')).toBeVisible()
  await shot(page, '08_analyse_terminee')

  // 09-13 Rapport
  await page.getByRole('button', { name: 'Voir le rapport' }).click()
  await expect(page.getByTestId('niche')).toHaveCount(2)
  await expect(page.getByText('Données de démonstration').first()).toBeVisible()
  // fond de carte : attendre le chargement des tuiles OpenStreetMap (sans bloquer si le réseau est coupé)
  await page.waitForFunction(() => document.querySelectorAll('.leaflet-tile-loaded').length >= 6, null, { timeout: 30000 }).catch(() => {})
  await page.waitForTimeout(800)
  await shot(page, '09_rapport_niches')
  await expect(page.locator('.leaflet-interactive').first()).toBeVisible()
  await page.locator('.map-wrap').scrollIntoViewIfNeeded()
  await page.evaluate(() => window.scrollBy(0, -120))
  await shot(page, '10_rapport_quartier')
  await expect(page.getByTestId('competitors').locator('tbody tr').first()).toBeVisible()
  await page.getByTestId('competitors').evaluate((el) => { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -90) })
  await shot(page, '11_rapport_concurrents_reputation')
  await page.getByRole('heading', { name: /Occasions/ }).evaluate((el) => { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -90) })
  await shot(page, '12_rapport_occasions_tendances')
  await page.getByRole('heading', { name: /Performances Instagram/ }).evaluate((el) => { el.scrollIntoView({ block: 'start' }); window.scrollBy(0, -90) })
  await shot(page, '13_rapport_performances_instagram')

  // 14 Modification de la niche
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.getByRole('button', { name: 'Modifier la niche' }).first().click()
  await page.getByLabel('Nouvelle niche').fill('Étudiants de la faculté voisine, après les cours')
  await shot(page, '14_modification_niche')
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByText('Modifiée par vous')).toBeVisible()

  // 15-16 Planning en français : 7 publications, codes uniques, détail, PDF
  await page.getByRole('link', { name: 'Voir le planning de la semaine' }).click()
  await expect(page.getByTestId('post')).toHaveCount(7)
  expect(new Set(await page.getByTestId('promo').allTextContents()).size).toBe(7)
  await shot(page, '15_planning_francais')
  await page.getByRole('button', { name: 'Script et justification' }).first().click()
  await page.getByRole('button', { name: 'Copier' }).first().click()
  await expect(page.getByText('Publication copiée')).toBeVisible()
  await shot(page, '16_detail_publication')
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exporter en PDF' }).click()
  const pdf = await download
  expect(pdf.suggestedFilename()).toMatch(/^planning-.*\.pdf$/)
  await pdf.saveAs(path.join(ROOT, 'resultats/planning-demo-fr.pdf'))
  const frPlanUrl = page.url()

  // 17 Planning régénéré en arabe (historique conservé)
  await page.getByLabel('Langue du nouveau planning').selectOption('ar')
  await page.getByRole('button', { name: 'Régénérer le planning' }).click()
  await expect(page).not.toHaveURL(frPlanUrl, { timeout: LONG })
  await expect(page.getByTestId('post')).toHaveCount(7)
  await expect(page.locator('.post-caption[dir="rtl"]').first()).toBeVisible()
  await shot(page, '17_planning_arabe')
  const dl2 = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exporter en PDF' }).click()
  await (await dl2).saveAs(path.join(ROOT, 'resultats/planning-demo-ar.pdf'))
  await page.goto(frPlanUrl)
  await expect(page.getByTestId('post')).toHaveCount(7)

  // 18-19 Résultats (valeurs de TEST saisies par le script, pas des résultats réels d'un commerce)
  await page.getByRole('link', { name: 'Saisir les résultats' }).click()
  const uses = [8, 0, 3, 0, 5, 1, 0]
  const views = ['900', '', '640', '0', '1200', '450', '']
  const likes = ['54', '', '31', '0', '96', '12', '']
  const rows = page.getByTestId('result-row')
  for (let i = 0; i < 7; i++) {
    await rows.nth(i).getByLabel(/Clients venus/).fill(String(uses[i]))
    if (views[i] !== '') await rows.nth(i).getByLabel('Vues').fill(views[i])
    if (likes[i] !== '') await rows.nth(i).getByLabel('Likes').fill(likes[i])
    await rows.nth(i).getByRole('button').click()
    await expect(page.getByText(/Résultat enregistré/).first()).toBeVisible()
  }
  await expect(page.getByText('Clients venus avec un code : 17')).toBeVisible()
  await shot(page, '18_saisie_resultats')
  await page.getByTestId('chart-engagement').scrollIntoViewIfNeeded()
  await shot(page, '19_comparaison_publications')

  // 20-21 Bilan hebdomadaire puis décision sur la niche
  await page.getByRole('link', { name: 'Obtenir le bilan' }).click()
  await page.getByRole('button', { name: 'Générer le bilan' }).click()
  await expect(page.getByText('Consignes pour la semaine suivante')).toBeVisible({ timeout: LONG })
  await expect(page.getByText("Taux d'engagement moyen")).toBeVisible()
  await shot(page, '20_bilan_hebdomadaire')
  await page.getByRole('button', { name: 'Réviser la niche' }).click()
  await page.getByLabel('Nouvelle niche principale').fill('Salariés des bureaux du Maârif, pause déjeuner')
  await page.getByRole('button', { name: 'Enregistrer la révision' }).click()
  await expect(page.getByText('révisée', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Générer le planning suivant' }).scrollIntoViewIfNeeded()
  await shot(page, '21_decision_niche_planning_suivant')
  await page.getByRole('button', { name: 'Générer le planning suivant' }).click()
  await expect(page.getByText("ajusté d'après le bilan")).toBeVisible({ timeout: LONG })
  const nextPlanUrl = page.url()
  await expect(page.getByTestId('post')).toHaveCount(7)

  // 22 Paramètres : sessions et révocation, IA et sources
  const other = await browser.newContext()            // seconde session réelle du même compte
  const p2 = await other.newPage()
  await login(p2, EMAIL)
  await expect(p2.getByRole('heading', { name: 'Mon commerce' })).toBeVisible()
  await page.getByRole('link', { name: 'Paramètres' }).click()
  await expect(page.getByText('cette session')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Fermer' })).toHaveCount(1)
  await shot(page, '22_parametres_sessions')
  await page.getByRole('button', { name: 'Fermer' }).click()
  await expect(page.getByText('Session fermée')).toBeVisible()
  await other.close()

  // 23 Administration : un second compte devient administrateur (script CLI), alertes réelles (5 échecs)
  await page.getByRole('button', { name: /Déconnexion|Se déconnecter/ }).click().catch(() => {})
  await request.post('/api/auth/register', { data: { email: ADMIN, password: PASSWORD } })
  await request.post('/api/auth/confirm', { data: { token: (await lastLink(request, ADMIN, 'confirmer')).split('token=')[1] } })
  execFileSync(PY, [path.join(ROOT, 'scripts/creer_admin.py'), ADMIN], { cwd: ROOT })
  await request.post('/api/auth/register', { data: { email: OTHER, password: PASSWORD } })
  await request.post('/api/auth/confirm', { data: { token: (await lastLink(request, OTHER, 'confirmer')).split('token=')[1] } })
  for (let i = 0; i < 5; i++) await request.post('/api/auth/login', { data: { email: OTHER, password: 'mauvais-mot-de-passe' } })
  await login(page, ADMIN)
  await page.getByRole('link', { name: 'Paramètres' }).click()
  await expect(page.getByTestId('admin-users')).toBeVisible()
  await page.getByRole('button', { name: "Vérifier l'intégrité" }).click()
  await expect(page.getByTestId('audit-result')).toContainText('Chaîne intacte')
  await expect(page.getByTestId('admin-alerts')).toContainText('Compte verrouillé')
  await page.getByRole('heading', { name: /Administration/ }).scrollIntoViewIfNeeded()
  await shot(page, '23_administration')

  // 24 Interface mobile (390 × 844) : planning ajusté du commerçant
  const mobile = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, locale: 'fr-FR' })
  const m = await mobile.newPage()
  await login(m, EMAIL)
  await expect(m.getByRole('heading', { name: 'Mon commerce' })).toBeVisible()
  await m.goto(new URL(nextPlanUrl).pathname)
  await expect(m.getByTestId('post')).toHaveCount(7)
  await m.locator('.toast').first().waitFor({ state: 'detached', timeout: 6000 }).catch(() => {})
  await m.screenshot({ path: path.join(SHOTS, '24_interface_mobile.png') })
  await mobile.close()
})
