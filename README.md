# LocalBoost AI

Agence marketing automatique multi-agents pour petits commerces et créateurs (projet de fin d'année).

Le commerçant saisit **trois informations** (nom, localisation, type de service). Neuf agents coordonnés par
**LangGraph** analysent le quartier, les concurrents, la réputation publique, le calendrier des occasions, les tendances
et, si le compte est connecté, les statistiques Instagram. Ils proposent **deux niches cibles** (score et justification)
et un **planning de sept publications** Instagram/TikTok, chacune avec un **code promo unique** qui permet de mesurer les
clients réellement venus. Le bilan hebdomadaire ajuste automatiquement la semaine suivante.

> L'application optimise les contenus pour augmenter les chances d'atteindre la niche ; elle ne contrôle pas les
> algorithmes d'Instagram et de TikTok et ne publie rien à la place du commerçant.

## Installation (Windows)

Prérequis : Python 3.10+, Node.js 18+. Facultatif : Ollama (modèle local).

1. Double-cliquer sur **`installer.bat`** : environnement Python, `.env` avec secrets locaux générés, dépendances du
   frontend, navigateur de test Playwright.
2. Double-cliquer sur **`demarrer.bat`** puis ouvrir http://localhost:5173 (API et Swagger : http://localhost:8000/docs).

Linux / macOS / WSL : `./installer.sh` puis `./demarrer.sh`. Guide détaillé : `documentation/GUIDE_INSTALLATION.md`.

## Modes de fonctionnement

| Mode | `LOCALBOOST_MODE` | Données |
| --- | --- | --- |
| Démonstration | `demo` | lieux, concurrents, avis, tendances et compte Instagram **fictifs**, signalés « Données de démonstration » à l'écran et dans le PDF ; boîte d'envoi de démonstration pour les e-mails |
| Réel | `real` | OpenStreetMap (Nominatim, Overpass), Tavily, AlAdhan, API Instagram ; aucune donnée fictive, sources et dates affichées, panne signalée sans invention |

## Intelligence artificielle

| Variable | Rôle | Valeur conseillée |
| --- | --- | --- |
| `LLM_PROVIDER_ORDER` | ordre de bascule ; le premier configuré est le fournisseur principal | `groq,gemini,ollama` |
| `GROQ_API_KEY`, `GROQ_MODEL` | fournisseur principal (gratuit) | console.groq.com · `openai/gpt-oss-120b` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | alternative (gratuit) | aistudio.google.com · `gemini-3.6-flash` |
| `OLLAMA_MODEL` | secours local | `qwen2.5:3b` sur un PC de 8 Go (`llama3` : 0,23 jeton/s mesuré, trop lent) |
| `OLLAMA_NUM_CTX`, `OLLAMA_NUM_PREDICT`, `OLLAMA_TIMEOUT` | réglages pour petit PC | `4096`, `2500`, `600` |
| `OLLAMA_ARABIC` | arabe quand Ollama est seul : textes relus par règles (`regles`) ou `llm` | `regles` |
| `TAVILY_API_KEY` | recherche web (Reputation, Trend) | app.tavily.com |

Sans LLM joignable, les agents utilisent leurs règles. La **méthode réellement utilisée** (LLM Groq / Gemini / Ollama,
règles, calcul) est affichée sur chaque agent, chaque niche, chaque planning et dans le bilan. Les textes générés passent
un filtre : aucune réduction, offre, gratuité ou parole de client inventée (texte remplacé par les règles et signalé).

## Tests

| Script | Contenu |
| --- | --- |
| `tests.bat` / `tests.sh` | tests automatisés (pytest, services externes simulés par Respx) puis parcours Playwright si l'application tourne |
| `tests_reels.bat` / `tests_reels.sh` | services externes réels, Ollama avec les agents (FR et AR), analyse complète en mode réel de trois commerces |
| `captures.bat` / `captures.sh` | parcours de bout en bout et 24 captures du frontend (instance dédiée, base temporaire) |
| `validation_finale.bat` | les trois à la suite, sans intervention |
| `diagnostic_ollama.bat`, `sonde_overpass.bat` | vitesse réelle d'Ollama ; réponse brute d'Overpass |

Sorties brutes : `logs/` (exclu du livrable) ; synthèses : `resultats/`. État de validation : `documentation/VALIDATION.md`.

## Structure

```
backend/        API FastAPI, 9 agents (app/agents), graphes LangGraph (app/graph.py), connecteurs, sécurité
frontend/       React 18 + Vite, 9 écrans, carte Leaflet, graphiques Recharts
tests/          backend/ (pytest) et e2e/ (Playwright)
conception/     8 diagrammes (sources Mermaid + PNG), graphes LangGraph exportés du code
documentation/  API, contrats JSON, base de données, guides, validation BF/CV
captures/       24 captures réelles du frontend
resultats/      sorties des tests (pytest, Playwright, tests réels, PDF)
scripts/        secrets, administrateur, tests réels, génération de la documentation
```

Premier administrateur : `backend\.venv\Scripts\python scripts\creer_admin.py adresse@exemple.com` (compte existant et confirmé).

## Sécurité

Argon2id · confirmation d'e-mail par lien unique (24 h) · JWT 15 min + jeton de rafraîchissement 7 jours en cookie
HttpOnly/SameSite=Strict (Secure en production) avec rotation et détection de réutilisation · verrouillage 15 min après
5 échecs · e-mails et jetons Instagram chiffrés AES-256-GCM · contrôle de propriété sur chaque ressource (404) ·
validation Pydantic · ORM paramétré · protection contre l'injection de prompt (données web délimitées) · limitation de
débit · journal d'audit chaîné par hash · suppression complète du compte.

## Licences tierces

Polices DejaVu (`backend/app/assets/fonts/DejaVu-LICENSE.txt`) · Swagger UI (`backend/app/assets/swagger/LICENSE`) ·
fonds de carte © contributeurs OpenStreetMap.
