// Parcours complet en mode démonstration, avec captures d'écran réelles dans ../captures/.
import { expect, test } from '@playwright/test'

const SHOTS = require('path').resolve(__dirname, '../../captures')
async function shot(page, name, full = false) {
  // attend la disparition des notifications pour des captures lisibles (elles restent visibles à l'écran pour l'utilisateur)
  await page.locator('.toast').first().waitFor({ state: 'detached', timeout: 6000 }).catch(() => {})
  await page.screenshot({ path: `${SHOTS}/${name}.png`, fullPage: full })
}
const EMAIL = `youssef.${Date.now()}@exemple.ma`
const PASSWORD = 'Tajine-Maarif-2026!'

async function lastLink(request, email, kind) {
  const mails = await (await request.get(`/api/dev/outbox?email=${encodeURIComponent(email)}`)).json()
  const m = mails.at(-1).body.match(new RegExp(`/${kind}\\?token=[\\w-]+`))
  return m[0]
}

test('parcours commerçant complet (démo)', async ({ page, request }) => {
  // 1. Accueil
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Trouvez votre clientèle')
  await shot(page, '01-accueil', true)

  // 2. Inscription
  await page.getByRole('link', { name: 'Créer un compte' }).first().click()
  await page.getByLabel('Adresse e-mail').fill(EMAIL)
  await page.getByLabel('Mot de passe', { exact: true }).fill('court')
  await page.getByLabel('Confirmer le mot de passe').fill('court')
  await page.getByRole('button', { name: 'Créer mon compte' }).click()
  await expect(page.getByRole('alert')).toContainText('12 caractères')
  await page.getByLabel('Mot de passe', { exact: true }).fill(PASSWORD)
  await page.getByLabel('Confirmer le mot de passe').fill(PASSWORD)
  await shot(page, '02-inscription')
  await page.getByRole('button', { name: 'Créer mon compte' }).click()
  await expect(page.getByRole('heading', { name: 'Vérifiez votre boîte e-mail' })).toBeVisible()
  await expect(page.getByText("Boîte d'envoi de démonstration")).toBeVisible()
  await shot(page, '03-email-envoye')

  // 3. Connexion refusée avant confirmation (CV01), puis confirmation
  await page.goto('/connexion')
  await page.getByLabel('Adresse e-mail').fill(EMAIL)
  await page.getByLabel('Mot de passe').fill(PASSWORD)
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page.getByRole('alert')).toContainText('Confirmez')
  await page.goto(await lastLink(request, EMAIL, 'confirmer'))
  await expect(page.getByText('Adresse confirmée')).toBeVisible()
  await shot(page, '04-email-confirme')

  // 4. Connexion
  await page.goto('/connexion')
  await page.getByLabel('Adresse e-mail').fill(EMAIL)
  await page.getByLabel('Mot de passe').fill(PASSWORD)
  await shot(page, '05-connexion')
  await page.getByRole('button', { name: 'Se connecter' }).click()
  await expect(page.getByRole('heading', { name: 'Mon commerce' })).toBeVisible()

  // 5. Fiche commerce : trois champs obligatoires seulement (CV04)
  await page.getByLabel('Nom du commerce *').fill('Dar Tajine (fictif)')
  await page.getByLabel('Type de service *').fill('Restaurant marocain')
  await page.getByLabel('Adresse ou quartier *').fill('Maârif')
  await page.getByLabel('Ville').fill('Casablanca')
  await shot(page, '06-fiche-commerce')
  await page.getByRole('button', { name: 'Enregistrer le commerce' }).click()
  await expect(page.getByText('Commerce enregistré')).toBeVisible()
  await page.getByRole('button', { name: 'Connecter un compte de démonstration' }).click()
  await expect(page.getByText('Compte Instagram de démonstration connecté')).toBeVisible()
  await shot(page, '07-commerce-enregistre')

  // 6. Analyse en cours
  await page.getByRole('button', { name: "Lancer l'analyse" }).click()
  await expect(page.getByRole('heading', { name: 'Analyse en cours' })).toBeVisible()
  await shot(page, '08-analyse-en-cours')
  await expect(page.getByRole('button', { name: 'Voir le rapport' })).toBeVisible({ timeout: 180_000 })
  await expect(page.locator('.agent-step.s-done')).toHaveCount(10)
  await shot(page, '09-agents-termines')

  // 7. Rapport : niches, carte, concurrents
  await page.getByRole('button', { name: 'Voir le rapport' }).click()
  await expect(page.getByTestId('niche')).toHaveCount(2)
  await shot(page, '10-niches')
  await expect(page.locator('.leaflet-container')).toBeVisible()
  await expect(page.locator('.leaflet-interactive').first()).toBeVisible()
  await page.locator('.map-wrap').scrollIntoViewIfNeeded()
  await shot(page, '11-carte-quartier')
  await page.getByTestId('competitors').scrollIntoViewIfNeeded()
  await expect(page.getByTestId('competitors').locator('tbody tr').first()).toBeVisible()
  await shot(page, '12-concurrents')
  await expect(page.getByText('Données de démonstration').first()).toBeVisible()
  await expect(page.getByText('Source :').first()).toBeVisible()
  await page.getByTestId('chart-format').scrollIntoViewIfNeeded()
  await shot(page, '13-instagram-performances')
  await shot(page, '13b-rapport-complet', true)

  // Modification de la niche
  await page.getByRole('button', { name: 'Modifier la niche' }).first().click()
  await page.getByLabel('Nouvelle niche').fill('Étudiants de la faculté voisine, après les cours')
  await page.getByRole('button', { name: 'Enregistrer' }).click()
  await expect(page.getByText('Modifiée par vous')).toBeVisible()

  // 8. Planning : 7 publications, codes uniques, copie, PDF
  await page.getByRole('link', { name: 'Voir le planning de la semaine' }).click()
  await expect(page.getByTestId('post')).toHaveCount(7)
  const codes = await page.getByTestId('promo').allTextContents()
  expect(new Set(codes).size).toBe(7)
  await shot(page, '14-planning-7-publications', true)
  await page.getByRole('button', { name: 'Copier' }).first().click()
  await expect(page.getByText('Publication copiée')).toBeVisible()
  const download = page.waitForEvent('download')
  await page.getByRole('button', { name: 'Exporter en PDF' }).click()
  const pdf = await download
  expect(pdf.suggestedFilename()).toMatch(/^planning-.*\.pdf$/)
  await pdf.saveAs('../resultats/planning-demo.pdf')

  // 9. Résultats (codes promo saisis : valeurs de TEST, pas des résultats réels)
  await page.getByRole('link', { name: 'Saisir les résultats' }).click()
  const uses = [8, 0, 3, 0, 5, 1, 0]
  const rows = page.getByTestId('result-row')
  for (let i = 0; i < 7; i++) {
    await rows.nth(i).getByLabel(/Clients venus/).fill(String(uses[i]))
    await rows.nth(i).getByLabel('Vues').fill('900')
    await rows.nth(i).getByRole('button').click()
    await expect(page.getByText(/Résultat enregistré/).first()).toBeVisible()
  }
  await expect(page.getByText('Clients venus avec un code : 17')).toBeVisible()
  await shot(page, '15-resultats', true)

  // 10. Bilan et planning ajusté
  await page.getByRole('link', { name: 'Obtenir le bilan' }).click()
  await page.getByRole('button', { name: 'Générer le bilan' }).click()
  await expect(page.getByText('Consignes pour la semaine suivante')).toBeVisible()
  await shot(page, '16-bilan-hebdomadaire', true)
  await page.getByRole('link', { name: 'Voir le nouveau planning' }).click()
  await expect(page.getByText("ajusté d'après le bilan")).toBeVisible()
  await expect(page.getByTestId('post')).toHaveCount(7)
  await shot(page, '17-planning-ajuste')

  // 11. Paramètres
  await page.getByRole('link', { name: 'Paramètres' }).click()
  await expect(page.getByRole('heading', { name: 'Sessions actives' })).toBeVisible()
  await expect(page.getByText('cette session')).toBeVisible()
  await shot(page, '18-parametres', true)

  // 12. Swagger
  await page.goto('/docs')
  await page.waitForTimeout(2500)
  await shot(page, '19-swagger')
})
