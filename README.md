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

Prérequis : **Python 3.10+** et **Node.js 18+**.

1. Double-cliquez sur `scripts\installer.bat` (environnement Python, dépendances, fichier `.env` avec secrets générés, dépendances React).
2. Double-cliquez sur `scripts\demarrer.bat` : le backend (port 8000) et le frontend (port 5173) démarrent, le navigateur s'ouvre.
3. Swagger : http://localhost:8000/docs

Linux, macOS ou WSL : `scripts/installer.sh` puis `scripts/demarrer.sh`.

## Modes de fonctionnement

Dans `.env` : `LOCALBOOST_MODE=demo` ou `LOCALBOOST_MODE=real`.

| Mode | Données | Usage |
| --- | --- | --- |
| `demo` | Lieux, concurrents, avis, tendances et statistiques Instagram **fictifs**, marqués « Données de démonstration » partout (écran, PDF). Le calendrier reste réel (calcul Umm al-Qura + jours fériés). Sans SMTP, les e-mails s'affichent dans une boîte d'envoi de démonstration. | Soutenance sans dépendre d'Internet |
| `real` | OpenStreetMap (Nominatim, Overpass), Tavily, AlAdhan, API Instagram, LLM. Une panne affiche une erreur explicite : **jamais** de données fictives présentées comme réelles. | Utilisation réelle |

### Clés à renseigner dans `.env` (toutes gratuites)

| Variable | Service | Obligatoire en mode réel |
| --- | --- | --- |
| `GEMINI_API_KEY` | Google AI Studio (LLM principal) | au moins un LLM |
| `GROQ_API_KEY` | Groq (LLM de secours) | facultatif |
| `OLLAMA_MODEL` | Ollama local (dernier secours), ex. `llama3.1` | facultatif |
| `TAVILY_API_KEY` | Recherche web (réputation, tendances) | oui |
| `OSM_USER_AGENT` | Identification exigée par OpenStreetMap | oui (mettre votre e-mail) |
| `INSTAGRAM_APP_ID`, `INSTAGRAM_APP_SECRET`, `INSTAGRAM_REDIRECT_URI` | Application Meta en mode développement | facultatif |
| `SMTP_*` | Envoi réel des e-mails | facultatif |

Sans LLM joignable, les agents Audience Discovery, Content Creator, Reputation, Trend et Performance Checker utilisent
une méthode par règles, signalée dans l'interface (« générateur : regles »).

### Connecter un compte Instagram de test (facultatif)

1. Sur developers.facebook.com, créez une application, ajoutez le produit **Instagram → API setup with Instagram login**.
2. Ajoutez le compte Instagram **professionnel** de test comme testeur de l'application (aucune validation Meta n'est nécessaire en mode développement).
3. Déclarez l'URL de redirection qui mène à la page `/instagram/callback` du frontend et reportez-la dans `INSTAGRAM_REDIRECT_URI`. Meta impose en général une adresse HTTPS : en local, utilisez un tunnel HTTPS ou vérifiez ce que le tableau de bord Meta accepte (point non testé avec un vrai compte).
4. Dans l'application, bouton « Connecter Instagram » : vous vous connectez **vous-même** sur la page d'Instagram. Permissions demandées en lecture seule : `instagram_business_basic`, `instagram_business_manage_insights`.

## Tests

`scripts\tests.bat` (ou `tests.sh`) : 78 tests backend (pytest) puis parcours de bout en bout Playwright (serveurs démarrés).
Validation sur trois commerces : `backend\.venv\Scripts\python scripts\validate_three_businesses.py`.

## Structure

```
backend/app/api/          routes FastAPI (auth.py, routes.py, deps.py : contrôle de propriété)
backend/app/agents/       9 agents + prompts/ (un fichier par agent)
backend/app/connectors/   osm.py, web.py (Tavily, AlAdhan), instagram.py, llm.py, demo.py, gateway.py
backend/app/graph.py      graphe LangGraph (flux d'analyse + flux hebdomadaire)
backend/app/models/       12 tables SQLAlchemy
backend/app/security/     Argon2id, JWT, AES-256-GCM, limitation de débit
backend/app/services/     analyse, audit chaîné, e-mails, PDF
backend/tests/            tests unitaires, connecteurs, agents, graphe, API
frontend/src/pages/       9 écrans React ; components/ ; services/api.js
frontend/e2e/             parcours Playwright
docs/                     API, contrats JSON, diagrammes UML (Mermaid + PNG), openapi.json
captures/ resultats/ rapport/ soutenance/ scripts/
```

## Sécurité

Argon2id · confirmation d'e-mail par lien unique (24 h) · JWT 15 min + jeton de rafraîchissement 7 jours en cookie
HttpOnly/SameSite=Strict (Secure en production) avec rotation et détection de réutilisation · verrouillage 15 min après
5 échecs · e-mails et jetons Instagram chiffrés AES-256-GCM · contrôle de propriété sur chaque ressource (404) ·
validation Pydantic · ORM paramétré · protection contre l'injection de prompt (données web délimitées) · limitation de
débit · journal d'audit chaîné par hash · suppression complète du compte.

## Licences tierces

Polices DejaVu (`backend/app/assets/fonts/DejaVu-LICENSE.txt`) · Swagger UI (`backend/app/assets/swagger/LICENSE`) ·
fonds de carte © contributeurs OpenStreetMap.
