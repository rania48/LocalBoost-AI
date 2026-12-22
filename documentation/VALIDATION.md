# Tableau de validation — LocalBoost AI

Mise à jour : 21/12/2026. Chaque statut s'appuie sur une exécution réelle dont la sortie est dans `resultats/` (les
journaux bruts sont dans `logs/`, exclu du livrable).

| Niveau de preuve | Signification |
| --- | --- |
| **[RÉEL]** | vrai service externe ou vrai LLM appelé depuis le PC Windows du groupe |
| **[SIMULÉ]** | code exécuté, mais réponses HTTP simulées (Respx) conformes à la documentation du service |
| **[DÉMO]** | application exécutée en mode démonstration (données fictives signalées à l'écran) |

Statuts : **Validé** = vérifié par un test exécuté, en réel quand le critère porte sur un service externe ·
**Partiellement validé** = réalisé et testé, mais une partie n'a pas pu être vérifiée en conditions réelles (raison donnée).

## Tests réellement exécutés

| Exécution | Environnement | Résultat | Sortie |
| --- | --- | --- | --- |
| Suite pytest (94 tests) | environnement de développement Linux | 94 réussis | `resultats/pytest-sortie.txt`, `pytest-junit.xml` |
| Suite pytest (94 tests) | PC Windows 11, Python 3.12.6 | 94 réussis en 68,6 s | `resultats/pytest-windows.txt`, `pytest-junit-windows.xml` |
| Parcours Playwright de bout en bout + 24 captures | PC Windows, Chromium, mode démo avec Ollama | réussi (voir `playwright-results.json`) | `resultats/playwright-results.json`, `captures/` |
| Services externes réels | PC Windows | Nominatim, Overpass, AlAdhan, Ollama : OK ; Tavily, Groq, Gemini, Instagram : clés absentes | `resultats/tests_reels.md` |
| Ollama qwen2.5:3b agent par agent | PC Windows (i7-1165G7, 7,7 Go, sans GPU) | Audience 40,9 s ; plan FR 104,2 s (7/7 critères) ; plan AR : sortie LLM invalide → règles ; Checker 49,8 s | `resultats/tests_reels_qwen_optimise.md` |
| Analyse complète en mode réel, 3 commerces | PC Windows, Ollama seul | terminées : 209,3 s (restaurant), 183,9 s (salon), 202,0 s (salle de sport) ; Reputation et Trend en échec signalé (clé Tavily absente) | `resultats/tests_reels.md` |
| Réinstallation à blanc depuis le ZIP | VM Linux du PC, dossier vierge | 94 tests réussis, frontend construit, aucun secret trouvé | `resultats/reinstallation_a_blanc.md` |
| Validation 3 commerces (API, mode démo) | environnement de développement | 3 analyses terminées, niches différentes | `resultats/validation_trois_commerces.md` |

Non exécutés (action humaine requise) : test réel de Groq, Gemini et Tavily (clés), connexion Instagram réelle (application
Meta + compte testeur), expérimentation avec un commerce partenaire.

## Besoins fonctionnels

| Exigence | Réalisation | Fichiers principaux | Tests | Preuve | Statut |
| --- | --- | --- | --- | --- | --- |
| BF01 Compte | inscription, confirmation par lien unique 24 h, connexion, réinitialisation, sessions, suppression | `api/auth.py`, `security/`, `Auth.jsx`, `Settings.jsx` | `test_auth.py`, E2E | [SIMULÉ] e-mails en boîte de démonstration ; [DÉMO] E2E | Validé |
| BF02 Fiche commerce | 3 champs obligatoires, géocodage automatique, pré-collecte en arrière-plan | `api/routes.py`, `connectors/geo.py`, `Business.jsx` | `test_business_crud`, `test_cv04_*`, tests réels | [RÉEL] Nominatim : 0,62 s, Casablanca, Rabat, Marrakech | Validé |
| BF03 Instagram | OAuth lecture seule, jetons AES-256-GCM, révocation, compte démo | `connectors/instagram.py`, `routes.py` | `test_instagram_*` | [SIMULÉ] + [DÉMO] | Partiellement validé (aucun compte réel : clés Meta absentes) |
| BF04 Zone | lieux à 1 km par catégorie, profils pondérés | `agents/geo_zone.py`, `connectors/osm.py` | `test_geo_zone_*`, `test_overpass_*`, tests réels | [RÉEL] Overpass : 150 lieux, profils par quartier | Validé (serveur Overpass lent : 37 à 150 s) |
| BF05 Concurrents | concurrents du même type, distances, opportunités, carte | `agents/competitor.py` | `test_competitor_*`, tests réels | [RÉEL] 40, 6 et 2 concurrents selon le commerce | Validé |
| BF06 Réputation | Tavily, points forts/faibles sourcés, « aucun avis trouvé » | `agents/reputation.py` | `test_reputation_*` | [SIMULÉ] ; [RÉEL] échec signalé sans invention (clé absente) | Partiellement validé (clé Tavily absente) |
| BF07 Calendrier | jours fériés, fêtes hégiriennes AlAdhan + calcul local, 21 jours | `agents/calendar.py`, `connectors/web.py` | `test_calendar_*`, `test_aladhan_parse`, tests réels | [RÉEL] AlAdhan : 31 jours reçus, 2 occasions détectées | Validé |
| BF08 Tendances | Tavily + extraction LLM sourcée | `agents/trend.py` | `test_trend_*` | [SIMULÉ] ; [RÉEL] échec signalé (clé absente) | Partiellement validé (clé Tavily absente) |
| BF09 Performances | analyse pandas des statistiques Instagram | `agents/performance_analyst.py` | `test_performance_*` | [SIMULÉ] + [DÉMO] ; [RÉEL] « Instagram non connecté » | Partiellement validé (aucun compte réel) |
| BF10 Niche | 2 niches parmi les publics observés, score, justification, modification | `agents/audience_discovery.py`, `Report.jsx` | `test_audience_*`, tests réels | [RÉEL] Ollama : niches distinctes par secteur (bureaux, étudiants, touristes) | Validé |
| BF11 Planning | 7 publications, codes uniques, FR/AR, régénération | `agents/content_creator.py`, `Plan.jsx` | `test_content_*`, E2E, tests réels | [RÉEL] Ollama : 7 publications × 3 commerces | Validé (arabe : règles avec Ollama seul) |
| BF12 Optimisation | accroche, hashtags locaux, horaire, format, CTA avec code | `content_creator.py`, prompts | `test_content_*`, tests réels | [RÉEL] 7/7 critères de qualité (plan FR Ollama) | Validé |
| BF13 Suivi | saisie des codes promo et statistiques, graphiques | `routes.py`, `Results.jsx` | `test_results_*`, E2E | [DÉMO] valeurs de test | Validé (aucun commerce partenaire) |
| BF14 Bilan | Collecte des résultats → Checker → Content → validation → nouveau planning | `agents/performance_checker.py`, `graph.py`, `Review.jsx` | `test_weekly_*`, E2E | [DÉMO] + [RÉEL] Checker Ollama 49,8 s | Validé (valeurs de test) |
| BF15 Tableau de bord | rapport, carte Leaflet, Recharts, planning, bilan, PDF FR/AR | `frontend/src/pages/` | E2E, captures 09–21 | [DÉMO] captures Windows | Validé |
| BF16 Mode démonstration | données fictives signalées partout, aucune bascule silencieuse | `connectors/demo.py`, `gateway.py` | `test_demo_*`, `test_real_mode_total_outage_no_fake_data` | [SIMULÉ] + [DÉMO] | Validé |
| Administration | comptes anonymisés, suspension, alertes, intégrité du journal | `api/admin.py`, `Settings.jsx` | `test_admin.py`, E2E capture 23 | [DÉMO] | Validé |

## Critères de validation

| Code | Critère | Statut | Preuve |
| --- | --- | --- | --- |
| CV01 | Compte inutilisable avant confirmation ; lien expiré, réutilisé ou falsifié refusé | Validé | [SIMULÉ] `test_cv01_*` (3) + E2E |
| CV02 | Aucun mot de passe en clair en base, journaux ou e-mails | Validé | `test_cv02_*` : hash `$argon2id$`, e-mail chiffré |
| CV03 | Aucun accès aux données d'un autre compte | Validé | `test_cv03_*` : 11 routes, 11 × 404 |
| CV04 | Analyse complète avec les trois champs seuls | Validé | [RÉEL] 3 analyses en mode réel + `test_cv04_*` |
| CV05 | Adresse géolocalisée correctement | Validé | [RÉEL] Nominatim : Maârif (Casablanca) → 33,5874, -7,6418 ; les trois adresses géocodées et analysées |
| CV06 | Geo-Zone et Competitor renvoient des lieux réels vérifiables sur la carte | Partiellement validé | [RÉEL] lieux OpenStreetMap collectés ; carte capturée en démo (captures 09–10) |
| CV07 | Reputation et Trend citent leurs sources ; sans résultat, ils l'indiquent sans inventer | Partiellement validé | [SIMULÉ] Tavily ; [RÉEL] sources OSM et AlAdhan affichées, échec Tavily signalé sans invention |
| CV08 | Bonnes dates des fêtes des 3 semaines suivantes | Validé | [RÉEL] AlAdhan + `test_calendar_*` |
| CV09 | Statistiques Instagram identiques à celles de l'API | Partiellement validé | [SIMULÉ] uniquement (aucun compte testeur) |
| CV10 | Deux niches avec score et justification cohérente | Validé | [RÉEL] Ollama, 3 secteurs, niches issues des publics observés |
| CV11 | 7 publications complètes, code unique et justification | Validé | [RÉEL] Ollama × 3 + `validate` « codes uniques » |
| CV12 | Publications différentes selon Instagram et TikTok | Validé | [RÉEL] plan Ollama : critères `instagram_et_tiktok`, `legendes_differentes` |
| CV13 | Panne d'un service non bloquante, message clair, rien d'inventé | Validé | [RÉEL] Tavily absent : analyse terminée, erreur affichée ; `test_real_mode_total_outage_no_fake_data` |
| CV14 | Codes promo + statistiques → bilan et planning ajusté | Partiellement validé | [DÉMO] E2E avec valeurs de test ; aucun commerce partenaire |
| CV15 | Révocation Instagram : jetons supprimés, collecte arrêtée | Partiellement validé | [SIMULÉ] + [DÉMO] uniquement |
| CV16 | Analyse complète en moins de 3 minutes | Partiellement validé | [RÉEL] Ollama seul : 184 à 209 s ; Groq non mesuré (clé absente) ; [DÉMO] < 1 s sans LLM |

## Écarts assumés

1. Geo-Zone, Competitor, Calendar et Performance Analyst sont déterministes (Python) : calculs exacts et reproductibles,
   quota LLM préservé.
2. Avec Ollama seul, les textes arabes viennent de modèles relus (`OLLAMA_ARABIC=regles`) : le modèle 3B produisait des
   fautes et des promesses inventées. La méthode est affichée à l'écran.
3. Le serveur public Overpass est souvent saturé : la pré-collecte à l'enregistrement de la fiche sort ce temps de l'analyse.
