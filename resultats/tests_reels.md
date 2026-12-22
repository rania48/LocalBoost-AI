# Tests en conditions réelles — 2026-12-22T10:32:25

Machine : Windows 11 — Python 3.12.6 — ordre LLM : groq,gemini,ollama

Toutes les valeurs ci-dessous ont été mesurées pendant cette exécution (journal brut : `logs/tests_reels_20261222_103224.log`). Les noms de commerces sont fictifs ; les adresses sont des quartiers réels.

## A. Services externes

| Service | Statut | Durée (s) | Détail |
|---|---|---|---|
| Nominatim (géocodage) | OK | 1.61 | 33.58741, -7.64179 |
| Overpass (lieux à 1 km) | ÉCHEC | 120.34 | ExternalServiceError: serveurs indisponibles ou saturés (principal : réponse HTTP 502) |
| Overpass (concurrents) | ÉCHEC | 98.6 | ExternalServiceError: serveurs indisponibles ou saturés (principal : réponse HTTP 502) |
| AlAdhan (calendrier hégirien) | OK | 1.0 | 31 jours reçus |
| Tavily (recherche web) | OK | 1.65 | 3 résultats |
| Gemini (gemini-3.6-flash) | non configuré | — | clé absente dans .env |
| Groq (openai/gpt-oss-120b) | OK | 1.35 | {"ok":true,"langue":"fr"} |
| Ollama (serveur local) | OK | 1.14 | qwen2.5:3b, nomic-embed-text:latest, llama3:latest |
| Instagram (API officielle) | non configuré | — | INSTAGRAM_APP_ID / SECRET / REDIRECT_URI absents |

## B. Ollama avec les agents (Ollama seul, sans secours LLM)

### Modèle `qwen2.5:3b` — 3/4 étapes produites par le LLM (les autres : règles de secours)

| Agent | Méthode | Durée (s) | Résultat |
|---|---|---|---|
| Audience Discovery | llm:ollama | 67.47 | Professionnels du quartier, heures de travail 12h-14h (85), Enseignants de Casablanca, heures de travail 12h-14h (70) |
| Content Creator (FR) | llm:ollama + règles (idée, script, justification) | 163.59 | 7/7 critères |
| Content Creator (AR) | regles (sortie LLM invalide) | 187.13 | 6/7 critères |
| Performance Checker | llm:ollama | 97.15 | OK |

## C. Analyse complète en mode réel

### Dar Tajine (fictif) — Restaurant marocain, Casablanca — terminé en 19.78 s (moins de 3 min ; pré-collecte à l'enregistrement : 140.29 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 9.993, 'start_spread_s': 0.647, 'wall_s': 10.561, 'sum_s': 20.554}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API), Tavily (recherche web)  
Niches : Employés de bureau, pause déjeuner 12h-14h, Étudiants et lycéens, après les cours 16h-19h ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.0 | calcul (géocodage) | Position déjà connue |
| calendar | done | 5.231 | calcul déterministe | 3 occasions entre le 2026-12-22 et le 2027-01-11 |
| competitor | done | 0.035 | calcul déterministe | 40 concurrents, le plus proche à 60 m |
| geo_zone | done | 0.018 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Employés de bureau, Étudiants et lycéens |
| performance | done | 0.004 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | done | 5.354 | règles | Aucune mention publique trouvée |
| trend | done | 9.915 | LLM Groq | 5 tendances, 8 sources |
| audience_discovery | done | 2.738 | LLM Groq | Niche principale : Employés de bureau, pause déjeuner 12h-14h (85/100) |
| content_creator | done | 6.289 | LLM Groq + règles (1 texte non sourcé remplacé) | 7 publications, langue FR |
| validate | done | 0.0 | contrôle de règles | Planning conforme : 7 jours, codes uniques |

### Salon Belle Rose (fictif) — Salon de beauté, Rabat — terminé en 524.82 s (plus de 3 min ; pré-collecte à l'enregistrement : 159.29 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 3.028, 'start_spread_s': 0.437, 'wall_s': 5.049, 'sum_s': 8.077}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API), Tavily (recherche web)  
Niches : Employés de bureau, pause déjeuner et samedi, Étudiants et lycéens, après les cours 16h-19h ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.0 | calcul (géocodage) | Position déjà connue |
| calendar | done | 1.325 | calcul déterministe | 3 occasions entre le 2026-12-22 et le 2027-01-11 |
| competitor | done | 0.019 | calcul déterministe | 6 concurrents, le plus proche à 150 m |
| geo_zone | done | 0.027 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Employés de bureau, Étudiants et lycéens |
| performance | done | 0.001 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | done | 2.092 | règles | Aucune mention publique trouvée |
| trend | done | 4.613 | LLM Groq | 6 tendances, 10 sources |
| audience_discovery | done | 2.053 | LLM Groq | Niche principale : Employés de bureau, pause déjeuner et samedi (85/100) |
| content_creator | done | 517.553 | LLM Ollama + règles (4 textes non sourcés remplacés) | 7 publications, langue FR |
| validate | done | 0.001 | contrôle de règles | Planning conforme : 7 jours, codes uniques |

### Atlas Fitness (fictif) — Salle de sport, Marrakech — terminé en 14.94 s (moins de 3 min ; pré-collecte à l'enregistrement : 49.11 s)
Parallélisme mesuré : {'parallel': True, 'gain_s': 4.141, 'start_spread_s': 0.507, 'wall_s': 7.314, 'sum_s': 11.455}  
Sources : AlAdhan API (Umm al-Qura) + jours fériés nationaux (liste officielle), OpenStreetMap (Overpass API), Tavily (recherche web)  
Niches : Touristes et voyageurs d'affaires, fin d'après-midi et soirée, Employés de bureau, après le travail 18h-20h ; publications : 7

| Agent | Statut | Durée (s) | Méthode | Résumé |
|---|---|---|---|---|
| geocode | done | 0.003 | calcul (géocodage) | Position déjà connue |
| calendar | done | 1.523 | calcul déterministe | 3 occasions entre le 2026-12-22 et le 2027-01-11 |
| competitor | done | 0.031 | calcul déterministe | 2 concurrents, le plus proche à 137 m |
| geo_zone | done | 0.015 | calcul déterministe | 150 lieux à moins de 1000 m ; profils : Touristes et voyageurs d'affaires, Employés de bureau |
| performance | done | 0.002 | calcul pandas | Instagram n'est pas connecté : analyse des performances non réalisée. |
| reputation | done | 3.077 | règles | Aucune mention publique trouvée |
| trend | done | 6.807 | LLM Groq | 6 tendances, 10 sources |
| audience_discovery | done | 2.125 | LLM Groq | Niche principale : Touristes et voyageurs d'affaires, fin d'après-midi et soirée (85/100) |
| content_creator | done | 5.407 | LLM Groq | 7 publications, langue FR |
| validate | done | 0.0 | contrôle de règles | Planning conforme : 7 jours, codes uniques |
