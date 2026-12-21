# Tableau de validation — LocalBoost AI

Exécutions réelles du 19/12/2026 : **78 tests pytest réussis sur 78**, **parcours Playwright de bout en bout réussi**,
**validation sur trois commerces réussie** (`resultats/`). Environnement de test : mode **démonstration**. Les services
externes réels (Nominatim, Overpass, Tavily, AlAdhan, Gemini/Groq, Instagram) étaient bloqués par le réseau de
l'environnement de développement : ils sont codés et testés avec des **réponses HTTP simulées** (respx), mais **pas avec
les vrais services**. Aucun test avec un vrai compte Instagram ni avec un commerce partenaire n'a eu lieu.

**Réinstallation à blanc** (ZIP décompressé dans un dossier vierge, environnement Linux du PC de l'utilisateur, Python 3.10.12,
Node 22) : installation par `scripts/installer.sh` en 52 s, **78/78 tests réussis**, validation des trois commerces réussie
(0,62 à 0,64 s en démo), frontend et Swagger accessibles. Le navigateur Playwright n'a pas pu être téléchargé dans cet
environnement : le parcours E2E a été exécuté dans l'environnement de développement (Chrome local).

Statuts : **Validé** = fonctionnalité réalisée et vérifiée par un test exécuté · **Partiellement validé** = réalisée et
testée, mais une partie n'a pas pu être vérifiée en conditions réelles · **Bloqué** = non réalisable sans intervention externe.

## Besoins fonctionnels

| Exigence | Fonctionnalité développée | Fichiers | Tests associés | Résultat réel | Statut |
| --- | --- | --- | --- | --- | --- |
| BF01 Compte | Inscription, confirmation e-mail (lien unique 24 h), connexion, déconnexion, réinitialisation (30 min), sessions | `app/api/auth.py`, `app/security/`, `pages/Auth.jsx` | `test_auth.py` (16), E2E | 16/16 réussis, parcours E2E réussi | Validé |
| BF02 Fiche commerce | 3 champs obligatoires + 2 facultatifs, géolocalisation automatique | `app/api/routes.py`, `pages/Business.jsx` | `test_business_crud`, `test_cv04_*`, E2E | réussi (géocodage démo) | Validé (géocodage Nominatim réel non testé) |
| BF03 Instagram | OAuth lecture seule, jetons chiffrés, révocation, compte démo | `connectors/instagram.py`, `routes.py` | `test_instagram_*` (5) | réussi avec réponses simulées | Partiellement validé (aucun compte réel) |
| BF04 Zone | Lieux à 1 km par catégorie, profils pondérés | `agents/geo_zone.py`, `connectors/osm.py` | `test_geo_zone_*`, `test_overpass_*` | réussi (simulé + démo) | Partiellement validé (Overpass réel non testé) |
| BF05 Concurrents | Concurrents, distances Haversine, présence en ligne, opportunités, carte | `agents/competitor.py` | `test_competitor_*`, E2E (carte, tableau) | réussi | Partiellement validé (Overpass réel non testé) |
| BF06 Réputation | Tavily, points forts/faibles sourcés, « aucun avis trouvé » | `agents/reputation.py` | `test_reputation_*` (3) | réussi (simulé) | Partiellement validé (Tavily réel non testé) |
| BF07 Calendrier | Jours fériés, fêtes hégiriennes (AlAdhan + calcul local), saisonnier, 21 jours | `agents/calendar.py`, `connectors/web.py` | `test_calendar_*`, `test_aladhan_parse`, `test_hijri_falls_back_*` | réussi (dates calculées réelles) | Validé (API AlAdhan en direct non testée) |
| BF08 Tendances | Tavily + extraction LLM sourcée, repli sur résultats réels | `agents/trend.py` | `test_trend_llm_and_rule_fallback` | réussi (simulé) | Partiellement validé |
| BF09 Performances | Analyse pandas, engagement, formats, heures, démographie | `agents/performance_analyst.py` | `test_engagement_rate_rules`, `test_performance_*` | réussi (démo et simulé) | Partiellement validé (aucun compte réel) |
| BF10 Niche | 2 niches, score 0–100, justification, modification | `agents/audience_discovery.py`, `Report.jsx` | `test_audience_*` (4), `test_niche_edit_*`, E2E | réussi | Validé (règles) — LLM réel non testé |
| BF11 Planning | 7 publications complètes, codes uniques, FR/AR | `agents/content_creator.py` | `test_content_*` (4), `test_promo_codes_*`, E2E | réussi | Validé |
| BF12 Optimisation | hashtags locaux, localisation, horaire, format, mots-clés | `content_creator.py`, `prompts/content_creator.md` | `test_content_*` | réussi | Validé (qualité rédactionnelle LLM non évaluée en réel) |
| BF13 Suivi | Saisie des codes promo et statistiques | `routes.py`, `Results.jsx` | `test_results_review_and_next_plan`, E2E | réussi (valeurs de test) | Validé |
| BF14 Bilan | Performance Checker + planning suivant (graphe hebdomadaire) | `agents/performance_checker.py`, `graph.py` | `test_checker_*`, `test_weekly_*`, E2E | réussi | Validé |
| BF15 Tableau de bord | Rapport, carte Leaflet, graphiques Recharts, planning, bilan | `frontend/src/pages/` | E2E + captures 09–18 | réussi | Validé (tuiles de carte non chargées dans l'environnement de test, réseau bloqué) |

## Critères de validation

| Critère | Vérification | Test | Résultat réel | Statut |
| --- | --- | --- | --- | --- |
| CV01 Compte inutilisable avant confirmation ; lien expiré/réutilisé/falsifié refusé | API + E2E | `test_cv01_*` (3), E2E étape 3 | réussi | Validé |
| CV02 Aucun mot de passe en clair | dump de toutes les tables + e-mails | `test_cv02_no_plaintext_password_or_email_in_db` | réussi (hash `$argon2id$`, e-mail chiffré) | Validé |
| CV03 Isolation entre comptes | 11 routes attaquées par un autre utilisateur | `test_cv03_cannot_access_other_users_data` | 11 × 404 | Validé |
| CV04 Trois champs suffisent | analyse complète sans autre saisie | `test_cv04_full_analysis_with_three_fields`, E2E | réussi | Validé |
| CV05 Géolocalisation correcte | analyse du résultat Nominatim | `test_geocode_parses_and_caches` | réussi (réponse simulée) | Partiellement validé |
| CV06 Lieux réels vérifiables sur la carte | carte + marqueurs | E2E capture 11 | marqueurs affichés (lieux **fictifs** en démo) | Partiellement validé |
| CV07 Sources citées / « rien trouvé » | provenance sur chaque bloc | `test_reputation_*`, E2E | réussi | Validé (avec Tavily simulé) |
| CV08 Dates des fêtes | Nouvel an, Ramadan 1448 (≈ 8 février 2027, indicatif) | `test_calendar_detects_new_year_and_ramadan` | réussi | Validé |
| CV09 Statistiques Instagram = API | conversion des réponses de l'API | `test_instagram_exchange_and_insights` | réussi (réponses simulées) | Partiellement validé |
| CV10 Niche justifiée et cohérente | 2 niches + preuves | `test_audience_rules_two_niches`, validation 3 commerces | réussi, niches différentes selon le secteur | Validé (règles) |
| CV11 7 publications complètes avec code et justification | | `test_content_rules_seven_posts_unique_codes`, E2E | réussi | Validé |
| CV12 Instagram et TikTok différenciés | plateforme et format différents ; ton différencié par le prompt LLM | `test_content_*` | réussi pour plateforme/format | Partiellement validé (ton LLM non testé en réel) |
| CV13 Panne d'un service non bloquante | agent en échec, analyse poursuivie, message clair, aucune donnée inventée | `test_one_agent_failure_*`, `test_real_mode_total_outage_no_fake_data` | réussi | Validé |
| CV14 Codes + statistiques → bilan et planning ajusté | | `test_results_review_and_next_plan`, `test_weekly_*`, E2E | réussi avec valeurs de test | Validé (aucun commerce partenaire réel) |
| CV15 Révocation Instagram | jetons supprimés, collecte arrêtée | `test_instagram_demo_connect_and_revoke` | réussi (compte démo) | Partiellement validé |
| CV16 Analyse < 3 min | durée mesurée | `scripts/validate_three_businesses.py` | 0,54 s en démo | Partiellement validé (non mesuré en mode réel avec LLM et API) |

## Écarts assumés

1. Les agents Geo-Zone, Competitor, Calendar et Performance Analyst sont **déterministes** (Python) : leurs fichiers
   `prompts/*.md` sont des consignes, pas des prompts LLM. Choix documenté : calculs exacts, reproductibles, et quota LLM
   gratuit préservé pour tenir les 3 minutes.
2. Le mode réel nécessite d'autoriser l'accès réseau aux services et de renseigner les clés gratuites (`.env`).
3. Pour atteindre une adresse de redirection Instagram en HTTPS en local, un tunnel peut être nécessaire (non testé).
