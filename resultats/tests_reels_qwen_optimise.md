# Tests en conditions réelles — 2026-12-21T21:18:44

Machine : Windows 11 — Python 3.12.6 — ordre LLM : groq,gemini,ollama

Toutes les valeurs ci-dessous ont été mesurées pendant cette exécution (journal brut : `logs/tests_reels_20261221_211843.log`). Les noms de commerces sont fictifs ; les adresses sont des quartiers réels.

## A. Services externes

| Service | Statut | Durée (s) | Détail |
|---|---|---|---|
| Nominatim (géocodage) | OK | 0.92 | 33.58741, -7.64179 |
| Overpass (lieux à 1 km) | ÉCHEC | 104.08 | ExternalServiceError: serveurs indisponibles ou saturés (principal : réponse HTTP 502) |
| Overpass (concurrents) | OK | 49.41 | 108 concurrents |
| AlAdhan (calendrier hégirien) | OK | 0.4 | 31 jours reçus |
| Tavily (recherche web) | non configuré | — | clé absente dans .env |
| Gemini (gemini-3.6-flash) | non configuré | — | clé absente dans .env |
| Groq (openai/gpt-oss-120b) | non configuré | — | clé absente dans .env |
| Ollama (serveur local) | OK | 0.91 | qwen2.5:3b, nomic-embed-text:latest, llama3:latest |
| Instagram (API officielle) | non configuré | — | INSTAGRAM_APP_ID / SECRET / REDIRECT_URI absents |

## B. Ollama avec les agents (Ollama seul, sans secours LLM)

### Modèle `qwen2.5:3b` — 3/4 étapes produites par le LLM (les autres : règles de secours)

| Agent | Méthode | Durée (s) | Résultat |
|---|---|---|---|
| Audience Discovery | llm:ollama | 40.85 | Employés de bureau du quartier (80), Touristes en Casablanca (75) |
| Content Creator (FR) | llm:ollama + règles (idée, script, justification) | 104.17 | 7/7 critères |
| Content Creator (AR) | regles (sortie LLM invalide) | 105.31 | 6/7 critères |
| Performance Checker | llm:ollama | 49.77 | OK |

## C. Analyse complète en mode réel

### Dar Tajine (fictif) — Restaurant marocain, Casablanca — terminé en 189.56 s (plus de 3 min ; pré-collecte à l'enregistrement : 0.02 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 0.412, 'start_spread_s': 0.008, 'wall_s': 1.582, 'sum_s': 1.994}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API)  
Niches : Employés de bureau du quartier, pause déjeuner 12h-14h, Étudiants et lycéens, après les cours, 16h-19h ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.0 | calcul (géocodage) | Position déjà connue |
| calendar | done | 1.583 | calcul déterministe | 2 occasions entre le 2026-12-21 et le 2027-01-10 |
| competitor | done | 0.003 | calcul déterministe | 40 concurrents, le plus proche à 60 m |
| geo_zone | done | 0.004 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Employés de bureau, Étudiants et lycéens |
| performance | done | 0.001 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | failed | 0.0 | — |  |
| trend | failed | 0.404 | — |  |
| audience_discovery | done | 47.675 | LLM Ollama | Niche principale : Employés de bureau du quartier, pause déjeuner 12h-14h (80/100) |
| content_creator | done | 140.252 | LLM Ollama + règles (idée, script, justification) | 7 publications, langue FR |
| validate | done | 0.0 | contrôle de règles | Planning conforme : 7 jours, codes uniques |
| erreur | Reputation | | | clé TAVILY_API_KEY absente |
| erreur | Trend | | | clé TAVILY_API_KEY absente |

### Salon Belle Rose (fictif) — Salon de beauté, Rabat — terminé en 178.92 s (moins de 3 min ; pré-collecte à l'enregistrement : 153.43 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 0.023, 'start_spread_s': 0.023, 'wall_s': 0.029, 'sum_s': 0.052}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API)  
Niches : Employés de bureau du quartier, pause déjeuner et samedi, Touristes et voyageurs d'affaires, fin d'après-midi et soirée ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.0 | calcul (géocodage) | Position déjà connue |
| calendar | done | 0.028 | calcul déterministe | 2 occasions entre le 2026-12-21 et le 2027-01-10 |
| competitor | done | 0.008 | calcul déterministe | 6 concurrents, le plus proche à 150 m |
| geo_zone | done | 0.005 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Employés de bureau, Étudiants et lycéens |
| performance | done | 0.002 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | failed | 0.002 | — |  |
| trend | failed | 0.005 | — |  |
| audience_discovery | done | 45.998 | LLM Ollama | Niche principale : Employés de bureau du quartier, pause déjeuner et samedi (80/100) |
| content_creator | done | 132.816 | LLM Ollama + règles (idée, script, justification) | 7 publications, langue FR |
| validate | done | 0.0 | contrôle de règles | Planning conforme : 7 jours, codes uniques |
| erreur | Reputation | | | clé TAVILY_API_KEY absente |
| erreur | Trend | | | clé TAVILY_API_KEY absente |

### Atlas Fitness (fictif) — Salle de sport, Marrakech — terminé en 179.83 s (moins de 3 min ; pré-collecte à l'enregistrement : 147.03 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 0.012, 'start_spread_s': 0.011, 'wall_s': 0.014, 'sum_s': 0.026}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API)  
Niches : Touristes et voyageurs d'affaires (fin d'après-midi et soirée), Employés de bureau (après le travail 18h-20h) ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.0 | calcul (géocodage) | Position déjà connue |
| calendar | done | 0.013 | calcul déterministe | 2 occasions entre le 2026-12-21 et le 2027-01-10 |
| competitor | done | 0.004 | calcul déterministe | 2 concurrents, le plus proche à 137 m |
| geo_zone | done | 0.003 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Touristes et voyageurs d'affaires, Employés de bureau |
| performance | done | 0.001 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | failed | 0.001 | — |  |
| trend | failed | 0.003 | — |  |
| audience_discovery | done | 46.864 | LLM Ollama | Niche principale : Touristes et voyageurs d'affaires (fin d'après-midi et soirée) (80/100) |
| content_creator | done | 132.88 | LLM Ollama + règles (idée, script, justification) | 7 publications, langue FR |
| validate | done | 0.0 | contrôle de règles | Planning conforme : 7 jours, codes uniques |
| erreur | Reputation | | | clé TAVILY_API_KEY absente |
| erreur | Trend | | | clé TAVILY_API_KEY absente |
