# Architecture et technologies — LocalBoost AI

Dec 19, 2026 · @rania

React affiche → FastAPI traite → LangGraph coordonne les agents → les connecteurs interrogent les sources gratuites → SQLite stocke → React affiche les résultats.

## 1. Vue générale

LocalBoost AI suit une architecture client-serveur en quatre couches : frontend, backend, couche IA et connecteurs, avec une base SQLite. Tout est gratuit : outils open source et offres gratuites des services externes.

*Diagram: Quatre couches ; les agents ne passent que par les connecteurs (architecture · 4 couches, 5 sources externes)*

Le frontend ne parle qu’au backend ; les agents ne touchent jamais une API externe directement, ils passent par un connecteur qui gère cache, débit et erreurs.

## 2. Rôle de chaque couche

Chaque couche a une seule responsabilité, ce qui permet aux six membres de développer en parallèle.

**Frontend — React.** Partie visible par le commerçant : inscription, fiche commerce, suivi de l’analyse, rapport, carte du quartier (Leaflet), graphiques (Recharts), planning et bilan. Il communique avec le backend uniquement par API REST en JSON.

**Backend — Python et FastAPI.** Reçoit les requêtes, vérifie l’identité (JWT) et les droits, valide les données (Pydantic), enregistre en base et lance le workflow des agents en tâche de fond. Il expose l’état d’avancement pour l’écran « Analyse en cours ».

**Couche IA — LangGraph et LLM.** LangGraph décrit le graphe des agents, exécute en parallèle les six agents de collecte et fait circuler l’état partagé. Le LLM (Gemini, Groq ou Ollama) sert à interpréter les textes collectés, déterminer la niche et rédiger les publications. Les calculs chiffrés sont faits par pandas.

**Connecteurs.** Un module par source externe : Nominatim, Overpass, Tavily, AlAdhan, Instagram. Chacun gère les appels HTTP (httpx), le cache, les limites de débit et les erreurs. Les agents n’appellent jamais une API directement.

**Base de données — SQLite.** Conserve les comptes, les commerces, les analyses (sortie JSON de chaque agent), les niches, les plannings, les résultats et le cache. L’accès passe par SQLAlchemy.

## 3. Déroulement d’une analyse

Une analyse part d’un clic sur « Lancer l’analyse » et se termine par l’affichage du rapport et du planning, en moins de 3 minutes.

1. Le commerçant clique sur « Lancer l’analyse » ; React envoie `POST /analyses` avec l’identifiant du commerce.
2. FastAPI vérifie le jeton JWT et que le commerce appartient à l’utilisateur, crée une ligne `Analysis` au statut `running` et lance le graphe LangGraph en tâche de fond.
3. L’orchestrateur charge la fiche commerce et géolocalise l’adresse avec Nominatim si ce n’est pas déjà fait.
4. Six agents s’exécutent en parallèle, chacun via son connecteur : Geo-Zone et Competitor (Overpass), Reputation et Trend (Tavily), Calendar (AlAdhan et jours fériés), Performance Analyst (API Instagram, seulement si un compte est connecté).
5. Chaque agent écrit sa sortie JSON dans l’état partagé ; le backend l’enregistre et met à jour l’avancement.
6. Audience Discovery lit les six sorties et produit la niche principale et la niche secondaire.
7. Content Creator produit les 7 publications, chacune avec son code promo.
8. L’orchestrateur valide les schémas JSON, enregistre niches et planning, passe l’analyse au statut `done`.
9. React, qui interroge `GET /analyses/{id}` toutes les 2 secondes, affiche le rapport et le planning.
10. Une semaine plus tard, après la saisie des codes promo, `POST /plans/{id}/review` lance Performance Checker, qui produit le bilan puis relance Content Creator pour le planning suivant.

## 4. Graphe LangGraph et contrats JSON

Les agents ne s’appellent pas entre eux : ils lisent et écrivent un état partagé unique que LangGraph fait circuler de nœud en nœud.

### 4.1. État partagé

```json
{
  "business": {"name": "Dar Tajine", "city": "Casablanca", "lat": 33.58, "lon": -7.63, "service_type": "restaurant marocain"},
  "zone": {"places": [], "profiles": [], "source": "openstreetmap", "collected_at": "..."},
  "competitors": [],
  "reputation": {"strengths": [], "weaknesses": [], "sources": [], "found": true},
  "calendar": [],
  "trends": [],
  "performance": null,
  "niches": [],
  "plan": [],
  "errors": []
}
```

Les coordonnées ci-dessus sont un exemple. `performance` reste `null` quand Instagram n’est pas connecté ; `errors` recense les agents qui ont échoué sans bloquer la suite.

### 4.2. Contrat de sortie d’Audience Discovery

```json
{
  "niches": [
    {"rank": 1, "label": "Employés de bureau, pause déjeuner 12h-14h", "score": 82,
     "justification": "Nombreux bureaux à moins de 1 km ; aucun concurrent ne propose de menu rapide le midi.",
     "evidence": ["zone", "competitors"]}
  ]
}
```

### 4.3. Contrat de sortie de Content Creator (une publication)

```json
{
  "day": "mardi", "time": "11:30", "platform": "instagram", "format": "reel",
  "idea": "Le tajine qui sort du feu, en gros plan",
  "hook": "Ta pause déj' mérite mieux qu'un sandwich",
  "script": "...", "caption": "...",
  "hashtags": ["#casablanca", "#maarif", "#pausedejeuner"],
  "location_tag": "Dar Tajine, Maârif",
  "cta": "Tag le collègue qui t'accompagne demain",
  "promo_code": "MIDI10",
  "justification": "..."
}
```

Chaque sortie est validée par un modèle Pydantic. Une sortie invalide est redemandée une fois au LLM, puis signalée dans `errors`.

## 5. Technologies

Toutes les technologies sont open source ou utilisées dans leur offre gratuite.

| Technologie | Explication simple | Rôle dans LocalBoost AI |
| --- | --- | --- |
| React | Bibliothèque JavaScript pour construire des interfaces web | Pages, formulaires, tableau de bord |
| Leaflet | Bibliothèque de cartes interactives basée sur OpenStreetMap | Carte du quartier, concurrents, lieux proches |
| Recharts | Bibliothèque de graphiques pour React | Statistiques et résultats |
| Python | Langage polyvalent | Backend, agents, calculs |
| FastAPI | Framework Python pour créer des API web | Relie React, la base et les agents |
| Pydantic | Validation de données par schémas | Valide les requêtes et les sorties JSON des agents |
| LangGraph | Bibliothèque qui organise plusieurs agents en graphe avec un état partagé | Ordre, parallélisme et circulation des résultats |
| LLM (Gemini, Groq, Ollama) | Modèle qui comprend et génère du texte | Interprétation, niche, rédaction des publications |
| Prompts spécialisés | Instructions qui fixent le rôle d’un agent | Un rôle distinct par agent avec un seul LLM |
| pandas | Bibliothèque de calcul sur tableaux de données | Taux d’engagement, comparaisons, comptages |
| httpx | Client HTTP pour Python | Appels aux services externes |
| SQLite + SQLAlchemy | Base de données légère et outil d’accès | Stockage des données et du cache |
| OpenStreetMap (Nominatim, Overpass) | Carte libre du monde et ses API | Géolocalisation, lieux et concurrents proches |
| Tavily | API de recherche web pour agents IA | Avis, mentions et tendances publics |
| AlAdhan | API du calendrier hégirien | Dates du Ramadan et des Aïds |
| API Instagram + OAuth 2.0 | Accès officiel aux données d’un compte, sans son mot de passe | Statistiques du compte connecté, en lecture seule |
| Argon2id | Algorithme de hachage des mots de passe | Stocker une empreinte, jamais le mot de passe |
| JWT | Jeton qui prouve une session | Vérifier l’identité à chaque requête |
| AES-256-GCM | Chiffrement des données | Protéger e-mails et jetons Instagram en base |
| SMTP | Protocole d’envoi d’e-mails | Confirmation d’adresse et réinitialisation |

## 6. Sécurité et gestion des erreurs

Une erreur dans un agent ou un service externe n’arrête jamais l’analyse : elle est enregistrée, signalée et contournée.

### 6.1. Sécurité

- Mot de passe haché Argon2id ; JWT de 15 minutes et jeton de rafraîchissement en cookie HttpOnly.
- Contrôle de propriété sur chaque route : un utilisateur n’accède qu’à ses commerces et analyses.
- Jetons Instagram et e-mails chiffrés AES-256-GCM ; clés dans des variables d’environnement.
- Les textes venant du web sont passés au LLM comme données délimitées, jamais comme instructions.
- Limite de 3 analyses par commerce et par jour, et limitation du débit des API publiques.

### 6.2. Gestion des erreurs

| Situation | Comportement |
| --- | --- |
| Service externe indisponible ou trop lent (plus de 20 s) | Résultat vide explicite, entrée dans `errors`, message dans le rapport |
| Quota LLM atteint | Bascule vers le fournisseur suivant (Gemini, puis Groq, puis Ollama) |
| Sortie JSON invalide | Une nouvelle demande au LLM, puis erreur signalée |
| Aucune donnée trouvée (avis, Instagram) | Mention « aucune donnée trouvée », aucune valeur inventée |
| Jeton Instagram expiré ou révoqué | Performance Analyst ignoré, invitation à reconnecter le compte |

## 7. Structure du code et présentation orale

### 7.1. Structure du dépôt

```
localboost/
  frontend/                 React
    src/pages/              Accueil, Commerce, Analyse, Rapport, Planning, Bilan
    src/components/         Carte, cartes de publication, graphiques
  backend/
    app/api/                Routes FastAPI (auth, business, analyses, plans)
    app/models/             Tables SQLAlchemy
    app/schemas/            Modèles Pydantic et contrats JSON des agents
    app/security/           Argon2id, JWT, chiffrement
    app/connectors/         nominatim.py, overpass.py, tavily.py, aladhan.py, instagram.py, demo.py
    app/agents/             un fichier par agent + prompts/
    app/graph.py            Graphe LangGraph (orchestrateur)
    tests/                  Tests unitaires par agent et test du workflow complet
```

### 7.2. Présentation orale

« LocalBoost AI est une agence marketing automatique pour les petits commerces. Le commerçant donne trois informations : nom, localisation, type de service. Le frontend React envoie la demande au backend FastAPI, qui lance un graphe LangGraph. Six agents collectent en parallèle, depuis des sources gratuites et légales, le quartier, les concurrents, les avis publics, le calendrier, les tendances et, si le compte est connecté, les statistiques Instagram. Un agent en déduit la niche cible, un autre rédige sept publications optimisées pour l’algorithme, chacune avec un code promo. Le commerçant publie, saisit les codes utilisés, et un dernier agent mesure les résultats pour améliorer la semaine suivante. »

Phrase-clé : React affiche → FastAPI traite → LangGraph coordonne → les connecteurs collectent → SQLite stocke → React affiche les résultats.
