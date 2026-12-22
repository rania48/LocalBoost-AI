# Contrats JSON des agents

Chaque agent reçoit et renvoie des objets validés par Pydantic (`backend/app/schemas/agents.py`). Schémas complets : `contrats_json.json`.

| Agent | Entrée | Sortie | Règles de validation principales |
| --- | --- | --- | --- |
| Geo-Zone | BusinessIn (lat/lon requis) | ZoneOut | comptages par catégorie, profils pondérés (somme = 1), provenance |
| Competitor | BusinessIn | CompetitorsOut | distances en mètres (Haversine), taux de présence en ligne, opportunités |
| Reputation | BusinessIn | ReputationOut | `found=false` si aucun résultat ne cite le commerce ; chaque point cite une URL présente dans les résultats |
| Calendar | date du jour | CalendarOut | fenêtre de 21 jours ; fêtes religieuses `approximate=true` |
| Trend | BusinessIn | TrendsOut | chaque tendance cite une URL des résultats |
| Performance Analyst | accès Instagram ou rien | PerformanceOut | `connected=false` sans compte ; engagement calculé seulement si vues > 0 |
| Audience Discovery | BusinessIn + sorties des 6 agents | NicheOut | exactement 2 niches (rangs 1 et 2), score entier 0–100, justification ≥ 10 caractères |
| Content Creator | niches + données collectées + langue + consignes | PlanOut | exactement 7 publications, un jour chacune, Instagram ET TikTok, 3–15 hashtags, heure HH:MM ; codes promo ajoutés en Python |
| Performance Checker | publications + résultats saisis | ReviewOut | refuse sans résultat saisi ; score = clients × 10 + engagement |

JSON invalide renvoyé par le LLM : une nouvelle tentative avec le message d'erreur, puis erreur explicite (`AgentError`) ou méthode par règles signalée (`generator = "regles (sortie LLM invalide)"`).

## Contrôles ajoutés après les tests réels

| Contrôle | Où | Effet |
| --- | --- | --- |
| Niches issues des publics observés | `audience_discovery.py` | une niche doit correspondre à un profil de `publics_candidats` (Geo-Zone) ; niche événementielle ou deux niches du même public refusées |
| Promesses et témoignages non sourcés | `content_creator.py` (`unsupported_claim`) | réduction, offre, gratuité ou citation de client absente des données → texte remplacé par les règles, méthode « + règles (n texte non sourcé remplacé) » |
| Complétion des champs | `llm_structured(..., repair=…)` | champ oublié par le LLM complété à partir du brouillon par règles, puis revalidation Pydantic |
| Appel à l'action | `content_creator.py` | chaque CTA mentionne le code promo |
| Plateforme et heure | `PostItem` (validateurs) | « IG », « Instagram Reel », « 9h » normalisés ; valeur invalide refusée |

## Métadonnées d'exécution (graphe)

Chaque nœud enregistre `{status, duration_s, method, summary, demo, error}` ; l'analyse expose aussi `parallelism`
(`parallel`, `gain_s`, `start_spread_s`, `wall_s`, `sum_s`). Le flux hebdomadaire enchaîne `results_collector` →
`performance_checker` → `content_creator` → `validate` et renvoie les mêmes métadonnées par étape.
