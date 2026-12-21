# Cahier des charges — LocalBoost AI

19 déc. 2026 · @rania

## 1. Présentation générale

LocalBoost AI est une application web multi-agents qui joue le rôle
d’une agence marketing automatique pour les petits commerces et les
créateurs. À partir de trois informations (nom, localisation, type de
service), ses agents collectent eux-mêmes les données utiles, trouvent
la clientèle cible et préparent des publications Instagram et TikTok
adaptées, chacune avec un code promo qui mesure les clients réellement
venus. Cette version 3.0 intègre toutes les décisions prises par le
groupe (section 15) et l’état réel de la réalisation au 19 décembre
2026.

| Rubrique             | Détail                                                                            |
|----------------------|-----------------------------------------------------------------------------------|
| Nom du projet        | LocalBoost AI                                                                     |
| Type de projet       | Application web intelligente, architecture multi-agents (LangGraph)               |
| Domaine              | Intelligence artificielle, marketing digital, réseaux sociaux                     |
| Réseaux concernés    | Instagram et TikTok (diffusion organique ; publicité payante en perspective)      |
| Saisie du commerçant | 3 champs obligatoires + 2 facultatifs ; tout le reste est collecté par les agents |
| Modes                | Réel (services officiels) et démonstration (données fictives marquées)            |
| Équipe               | 6 membres                                                                         |
| Durée                | 4 semaines maximum                                                                |
| Coût                 | 0 DH : outils open source et offres gratuites uniquement                          |
| Version              | 3.0 — 21 décembre 2026                                                            |

### 1.1. Contexte

Au Maroc, la plupart des petits commerces (restaurants, cafés, salons,
boutiques) et des créateurs débutants publient sur Instagram et TikTok
sans stratégie. Ils ne savent pas quelle clientèle viser, quoi publier,
ni à quel moment. Une agence ou un community manager coûte trop cher
pour eux.

Les réseaux sociaux restent pourtant leur principal canal de visibilité
locale. L’intelligence artificielle et les systèmes multi-agents
permettent d’automatiser l’analyse et la création de contenu qu’une
agence ferait à la main.

### 1.2. Problématique

Comment une architecture multi-agents peut-elle identifier
automatiquement la clientèle cible d’un commerce à partir de sa seule
localisation et de son activité, puis produire des publications qui
augmentent ses chances d’atteindre cette clientèle sur Instagram et
TikTok, gratuitement et dans le respect des règles des plateformes ?

### 1.3. Objectifs

Objectif principal : offrir à un petit commerce une stratégie et des
contenus de niveau professionnel en moins de 10 minutes par semaine.

Objectifs spécifiques :

- collecter automatiquement les informations publiques sur la zone, les
  concurrents, la réputation, le calendrier et les tendances ;

- déterminer la niche cible avec un score et une justification ;

- générer un planning hebdomadaire de 7 publications prêtes à publier ;

- optimiser chaque publication pour l’algorithme (hashtags,
  localisation, mots-clés, horaire, format) ;

- mesurer les résultats réels (statistiques et codes promo) et améliorer
  le plan suivant.

Limite de responsabilité : l’application ne contrôle pas les algorithmes
d’Instagram et de TikTok. Elle augmente les chances qu’une publication
atteigne la niche, sans le garantir, et ne garantit pas la venue de
clients.

### 1.4. Public cible

- Petits commerces locaux : restaurants, cafés, salons de beauté, salles
  de sport, boutiques, artisans.

- Créateurs de contenu et micro-influenceurs débutants.

- Toute personne qui veut toucher une clientèle précise sans compétences
  marketing.

## 2. Périmètre du projet

Le MVP couvre le chemin gratuit complet : collecte automatique, niche
cible, planning de publications optimisées et mesure des résultats. La
publicité payante reste hors périmètre.

### 2.1. Inclus dans le MVP

1.  Créer un compte sécurisé confirmé par e-mail (lien à usage unique),
    gérer ses sessions, changer son mot de passe, supprimer son compte.

2.  Décrire son commerce en trois champs obligatoires : nom, adresse ou
    quartier (avec la ville), type de service. Deux champs facultatifs :
    prix moyen, produits phares.

3.  Connecter son compte Instagram en un clic (facultatif), en lecture
    seule, et le révoquer à tout moment.

4.  Lancer une analyse : les agents géolocalisent le commerce et
    collectent seuls les données publiques et les statistiques
    autorisées. Aucun fichier à exporter, aucun avis à copier.

5.  Suivre l’avancement de chaque agent en temps réel.

6.  Consulter les deux niches cibles détectées (score et justification)
    et les modifier.

7.  Consulter la carte du quartier, les concurrents, les points forts
    cités en ligne, les occasions à venir, les tendances et les
    statistiques Instagram, chaque donnée avec sa source.

8.  Recevoir un planning de 7 publications prêtes à publier pour
    Instagram et TikTok, en français ou en arabe ; copier chaque
    publication ; exporter le planning en PDF ; régénérer le planning
    après modification de la niche.

9.  Associer un code promo unique à chaque publication et saisir le
    nombre de clients venus avec chaque code (et, si connus, vues,
    likes, commentaires, partages).

10. Recevoir un bilan hebdomadaire et un nouveau planning ajusté
    automatiquement.

11. Utiliser un mode démonstration complet, sans dépendre d’Internet,
    dont toutes les données fictives sont marquées « Données de
    démonstration ».

### 2.2. Hors périmètre

- Publication automatique sur Instagram ou TikTok : le commerçant publie
  lui-même.

- Création et diffusion de publicités payantes ciblées : prévue en
  perspective (section 14.2).

- Garantie de diffusion auprès de la niche ou de venue de clients :
  l’algorithme des plateformes décide.

- Collecte de données personnelles des clients ou des abonnés (adresses,
  noms) : seulement des statistiques agrégées et l’adresse du commerce.

- Extraction automatique (scraping) des pages Instagram, TikTok ou
  Google Maps.

- Génération d’images ou de vidéos : l’application fournit l’idée, le
  script et le texte ; le commerçant filme.

- Connexion TikTok (aucune API TikTok dans le MVP) et double
  authentification TOTP (fonction de second rang non réalisée).

## 3. Étude des besoins

Le commerçant ne saisit que trois informations ; toute la collecte et
l’analyse sont faites par les agents.

### 3.1. Acteurs

| Acteur                 | Rôle                                                                                                                                                      |
|------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Commerçant ou créateur | Utilisateur principal. Décrit son commerce, connecte éventuellement Instagram, consulte la niche et le planning, publie, saisit les codes promo utilisés. |
| Administrateur         | Gère les comptes et les alertes de sécurité. N’a accès ni aux mots de passe ni aux données des commerces.                                                 |
| Système multi-agents   | Orchestrateur et agents spécialisés qui collectent, analysent et génèrent.                                                                                |
| Services externes      | OpenStreetMap, Tavily, AlAdhan, API Instagram, fournisseur LLM : sources de données et de calcul.                                                         |

### 3.2. Besoins fonctionnels

**BF01 – Compte utilisateur.** Inscription par e-mail et mot de passe
(12 caractères minimum). Compte inutilisable tant que l’e-mail n’est pas
confirmé par un lien à usage unique valable 24 heures. Connexion,
déconnexion, réinitialisation du mot de passe par lien valable 30
minutes, liste et fermeture des sessions, changement de mot de passe,
suppression définitive du compte et de toutes ses données.

**BF02 – Fiche commerce.** Champs obligatoires : nom, adresse ou
quartier, type de service ; la ville est conseillée. Champs facultatifs
: prix moyen, produits ou services phares. La géolocalisation est
automatique au lancement de l’analyse ; modifier l’adresse relance la
géolocalisation.

**BF03 – Connexion Instagram (facultative).** Autorisation OAuth
officielle en lecture seule (permissions instagram_business_basic et
instagram_business_manage_insights). Le commerçant se connecte lui-même
sur la page d’Instagram : l’application ne voit jamais son mot de passe.
Jetons chiffrés en base, révocables à tout moment (jetons supprimés,
collecte arrêtée). En mode démonstration, un compte Instagram fictif
peut être connecté.

**BF04 – Analyse de la zone.** Recensement automatique, dans un rayon de
1 km, des établissements d’enseignement, bureaux, hôtels, lieux
sportifs, transports, lieux touristiques, établissements de santé et
grands commerces. Chaque catégorie correspond à un profil de passage ;
le poids d’un lieu décroît avec la distance (1,0 au pied du commerce,
0,2 à 1 km).

**BF05 – Analyse des concurrents.** Recensement des commerces du même
type à moins de 1 km, distance de chacun, présence en ligne publique
déclarée (site web, Instagram, Facebook), opportunités déduites
(concurrence très proche, faible présence en ligne, absence
d’Instagram). Concurrents affichés sur la carte.

**BF06 – Réputation.** Recherche web des avis et mentions publics du
commerce. Seuls les résultats qui citent réellement le commerce sont
retenus. Points forts et points faibles extraits, chacun lié à l’URL de
sa source. Si rien n’est trouvé : « Aucun avis ni mention publique de ce
commerce n’a été trouvé », sans rien inventer.

**BF07 – Calendrier des occasions.** Détection automatique des occasions
des 21 prochains jours : jours fériés nationaux à date fixe, fêtes
religieuses (calendrier hégirien, dates marquées indicatives car fixées
au Maroc par l’observation du croissant), occasions saisonnières
(Saint-Valentin, rentrée, examens, vacances, fin d’année, Black Friday).
Chaque occasion propose une idée d’usage marketing.

**BF08 – Tendances.** Recherche des tendances du secteur dans la ville
(thèmes, formats populaires), chacune liée à sa source et à sa date.

**BF09 – Analyse des performances.** Si Instagram est connecté :
publications récentes, vues, likes, commentaires, partages, comparaison
par format et par heure, répartition agrégée des abonnés par âge et
ville quand Instagram la fournit. Taux d’engagement = (likes +
commentaires + partages) / vues × 100, calculé avec pandas seulement si
les vues sont supérieures à zéro. Sans compte connecté : « Instagram
n’est pas connecté », aucune statistique inventée.

**BF10 – Niche cible.** Proposition automatique d’une niche principale
et d’une niche secondaire : un profil, un lieu ou un moment (ex. «
Employés de bureau, pause déjeuner 12h-14h »). Chacune a un score
indicatif de 0 à 100, une justification fondée sur les données et la
liste des sources utilisées. Le commerçant ne saisit pas d’audience ; il
peut corriger la niche puis régénérer le planning.

**BF11 – Planning de publications.** Sept publications par semaine, une
par jour, couvrant Instagram et TikTok. Pour chacune : jour et heure,
plateforme, format, idée, accroche, script court, légende, hashtags, tag
de localisation, appel à l’action, code promo unique, justification.
Langue des textes publiés : français ou arabe. Copie en un clic, export
PDF (arabe inclus).

**BF12 – Optimisation pour l’algorithme.** Accroche dans les premières
secondes, mots-clés de recherche dans la légende (type de commerce,
quartier, ville), hashtags locaux et sectoriels, tag de localisation,
horaire adapté à la niche et aux meilleures heures observées, format
adapté (Reel, carrousel, vidéo courte), ton différent pour Instagram et
TikTok.

**BF13 – Suivi des résultats.** Code promo unique par publication (3
lettres du nom du commerce + 5 caractères sans ambiguïté, ex. DARK7P2Q),
unique en base. Le commerçant compte en caisse les clients qui donnent
le code et saisit ce nombre en un clic, avec vues, likes, commentaires
et partages s’il les connaît. L’application n’estime jamais ces
résultats.

**BF14 – Bilan et amélioration.** Bilan hebdomadaire : score de chaque
publication (clients venus × 10 + taux d’engagement), meilleures et
moins bonnes publications, niche confirmée ou à revoir, recommandations,
consignes. Le planning de la semaine suivante est généré automatiquement
en appliquant ces consignes.

**BF15 – Tableau de bord.** Carte du quartier, niches, concurrents,
réputation, occasions, tendances, statistiques et graphiques, planning,
résultats, bilans ; source et date de collecte affichées sur chaque bloc
; durée mesurée de l’analyse.

**BF16 – Mode démonstration.** Mode activable dans la configuration pour
présenter l’application sans dépendre des services externes : lieux,
concurrents, avis, tendances et statistiques Instagram fictifs, marqués
« Données de démonstration » à l’écran et dans le PDF ; boîte d’envoi de
démonstration pour les liens de confirmation quand aucun serveur e-mail
n’est configuré.

## 4. Architecture multi-agents

Un orchestrateur LangGraph coordonne neuf agents spécialisés : six
collectent et analysent en parallèle, un détermine la niche, un rédige
le planning, un mesure les résultats. Chaque agent reçoit et renvoie du
JSON validé ; tous utilisent le même LLM avec des instructions
différentes.

<img src="media/image1.png" style="width:6in;height:4.91964in"
alt="workflow des agents · 9 agents, 1 boucle hebdomadaire" />

workflow des agents · 9 agents, 1 boucle hebdomadaire

La niche trouvée par Audience Discovery oriente tout le contenu ; le
bilan de la semaine revient au Content Creator pour le planning suivant.

### 4.1. Les agents

| Agent                     | Mission                                                                                      | Entrées                                                | Sorties                                                   | Méthode                                               |
|---------------------------|----------------------------------------------------------------------------------------------|--------------------------------------------------------|-----------------------------------------------------------|-------------------------------------------------------|
| Orchestrateur (LangGraph) | Géolocalise, lance les agents, fusionne l’état partagé, valide le planning, gère les erreurs | Fiche commerce, compte connecté, langue                | État complet, erreurs, horaires de chaque agent           | Graphe d’état                                         |
| Geo-Zone                  | Décrit qui fréquente le quartier                                                             | Coordonnées                                            | Lieux à 1 km par catégorie, profils pondérés              | Déterministe (Python)                                 |
| Competitor                | Recense les concurrents et les opportunités                                                  | Coordonnées, type de service                           | Concurrents, distances, présence en ligne, opportunités   | Déterministe (Python)                                 |
| Reputation                | Résume ce que disent les clients en ligne                                                    | Nom, ville                                             | Points forts et faibles sourcés, ou « aucun avis trouvé » | Recherche web + LLM, repli par règles                 |
| Calendar                  | Liste les occasions des 21 jours suivants                                                    | Date du jour                                           | Occasions datées avec idée d’usage                        | Déterministe (calendrier hégirien + liste officielle) |
| Trend                     | Repère les tendances du secteur                                                              | Type de service, ville                                 | Tendances avec source                                     | Recherche web + LLM, repli sur les résultats réels    |
| Performance Analyst       | Analyse le compte Instagram connecté                                                         | Jetons OAuth                                           | Indicateurs, meilleurs formats et heures, démographie     | Déterministe (pandas)                                 |
| Audience Discovery        | Détermine la clientèle cible                                                                 | Sorties des six agents                                 | 2 niches, score 0–100, justification, preuves             | LLM, repli par règles (affinité secteur × profil)     |
| Content Creator           | Rédige le planning                                                                           | Niches, données collectées, langue, consignes du bilan | 7 publications complètes ; codes promo ajoutés en Python  | LLM, repli par règles (FR/AR)                         |
| Performance Checker       | Mesure et ajuste                                                                             | Publications et résultats saisis                       | Scores, bilan, consignes pour la semaine suivante         | Score Python + LLM, repli par règles                  |

### 4.2. Principes

- Graphe principal : géolocalisation → six agents de collecte lancés
  dans la même étape (exécution parallèle mesurée) → Audience Discovery
  → Content Creator → validation (7 publications, codes uniques). Graphe
  hebdomadaire : Performance Checker → Content Creator → validation.

- L’erreur d’un agent est enregistrée avec un message clair et
  n’interrompt jamais les autres branches.

- Chaque agent a son module, son fichier de prompt (ou de consignes pour
  les agents déterministes), ses schémas Pydantic d’entrée et de sortie,
  ses tests et sa gestion d’erreurs.

- Les chiffres (distances, comptages, taux, scores, codes promo) sont
  calculés en Python, jamais par le LLM.

- Fournisseurs LLM essayés dans l’ordre : Gemini, puis Groq, puis Ollama
  en local. JSON invalide : une nouvelle tentative avec le message
  d’erreur, puis échec signalé. Aucun LLM joignable : méthode par
  règles, indiquée dans l’interface (« générateur : regles »).

- Contenus web et saisies = données non fiables, passées au LLM dans un
  bloc délimité, jamais comme instructions ; les URL citées par le LLM
  sont vérifiées contre les résultats réels.

- Cache : zone et concurrents 30 jours, réputation et tendances 7 jours,
  calendrier 30 jours. Délai d’attente : 20 secondes par appel, une
  nouvelle tentative sur erreur réseau.

## 5. Sources de données et conformité

Toutes les données viennent de sources officielles, gratuites et légales
; aucune donnée personnelle de client ou d’abonné n’est collectée.

| Source                                              | Utilisée par                                                                | Données                                                        | Accès                                                                                                                              | Coût    |
|-----------------------------------------------------|-----------------------------------------------------------------------------|----------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------|---------|
| OpenStreetMap Nominatim                             | Orchestrateur                                                               | Coordonnées de l’adresse                                       | API publique, 1 requête/s max, identification obligatoire                                                                          | Gratuit |
| OpenStreetMap Overpass                              | Geo-Zone, Competitor                                                        | Lieux et commerces autour du point                             | API publique, serveur de secours, cache 30 jours                                                                                   | Gratuit |
| Tavily (recherche web)                              | Reputation, Trend                                                           | Pages publiques : avis, mentions, tendances                    | Clé API, 1 000 crédits/mois sans carte bancaire ([docs](https://docs.tavily.com/documentation/api-credits))                        | Gratuit |
| AlAdhan                                             | Calendar                                                                    | Calendrier hégirien (Umm al-Qura)                              | API sans compte ([conditions](https://aladhan.com/credits-and-terms)) ; calcul local identique si indisponible                     | Gratuit |
| Jours fériés nationaux                              | Calendar                                                                    | Fêtes fixes du Maroc                                           | Liste écrite dans le code                                                                                                          | Gratuit |
| API Instagram (mode développement)                  | Performance Analyst, Performance Checker                                    | Publications, statistiques, âge et ville des abonnés (agrégés) | OAuth lecture seule ; comptes testeurs, sans validation Meta ([Meta](https://developers.facebook.com/docs/instagram-api/overview)) | Gratuit |
| LLM : Gemini (Google AI Studio), Groq, Ollama local | Reputation, Trend, Audience Discovery, Content Creator, Performance Checker | Interprétation et rédaction                                    | Offres gratuites ou exécution locale ; nom de modèle configurable                                                                  | Gratuit |
| Fonds de carte OpenStreetMap                        | Frontend                                                                    | Tuiles de la carte                                             | Attribution affichée                                                                                                               | Gratuit |

### 5.1. Règles de conformité

- Aucune extraction automatique (scraping) d’Instagram, de TikTok ou de
  Google Maps.

- Aucune adresse, aucun nom ni aucune donnée personnelle d’abonné ou de
  client : seulement des statistiques agrégées, des pages publiques et
  l’adresse du commerce.

- Consentement explicite du commerçant à la connexion Instagram ;
  permissions en lecture seule ; révocation possible.

- Aucun mot de passe de compte externe (Instagram, e-mail) n’est
  demandé, saisi ou stocké par l’application ou par l’équipe.

- Respect des politiques d’usage des services gratuits : cache,
  limitation du débit, identification de l’application.

- Toute donnée affichée indique sa source et sa date ; une donnée
  indisponible est signalée, jamais inventée.

- Conformité à la loi marocaine 09-08 : accès, rectification et
  suppression complète du compte.

### 5.2. Mode réel et mode démonstration

| Mode          | Comportement                                                                                                                                                                                            | Usage                                             |
|---------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------|
| Réel          | Les agents interrogent les services ci-dessus. Une panne produit une erreur explicite ; jamais de données fictives présentées comme réelles.                                                            | Utilisation réelle, tests avec les clés du groupe |
| Démonstration | Lieux, concurrents, avis, tendances et statistiques Instagram fictifs, toujours marqués « Données de démonstration » ; calendrier calculé réellement ; boîte d’envoi de démonstration pour les e-mails. | Soutenance, développement sans Internet           |

### 5.3. Compte Instagram de test

Le groupe fournira un compte Instagram professionnel de test. Protocole
convenu :

1.  Un membre crée une application Meta en mode développement (gratuite)
    et ajoute le compte de test comme testeur.

2.  L’identifiant et la clé secrète de l’application sont renseignés
    dans le fichier .env local, jamais transmis dans une conversation.

3.  Le titulaire du compte se connecte lui-même sur la page officielle
    d’Instagram via le bouton « Connecter Instagram ».

4.  L’adresse de redirection est déclarée dans l’application Meta ; Meta
    impose en général HTTPS (un tunnel peut être nécessaire en local,
    point à vérifier).

## 6. Architecture technique

L’application suit une architecture client-serveur en couches : React
affiche, FastAPI traite, LangGraph coordonne les agents, les connecteurs
collectent, SQLite stocke. Le frontend parle uniquement au backend par
API REST ; les agents passent uniquement par une passerelle de
connecteurs qui choisit le mode réel ou démonstration. Le détail est
dans le document « Architecture et technologies — LocalBoost AI ».

| Composant       | Technologie                                             | Rôle                                                                                       |
|-----------------|---------------------------------------------------------|--------------------------------------------------------------------------------------------|
| Frontend        | React 18, Vite, React Router, Leaflet, Recharts         | 9 écrans, carte du quartier, graphiques, notifications                                     |
| Backend         | Python 3.10+, FastAPI, Pydantic                         | API REST (32 routes), authentification, validation, tâches de fond, Swagger servi en local |
| Orchestration   | LangGraph                                               | Graphe d’analyse et graphe hebdomadaire, état partagé, branches parallèles                 |
| IA              | Gemini → Groq → Ollama                                  | Interprétation et rédaction, avec bascule automatique                                      |
| Calculs         | pandas, Python                                          | Engagement, comparaisons, distances (Haversine), scores                                    |
| Calendrier      | AlAdhan, hijridate                                      | Dates hégiriennes (calcul local de secours)                                                |
| Base de données | SQLite + SQLAlchemy                                     | 12 tables, clés étrangères actives, suppression en cascade                                 |
| Connecteurs     | httpx                                                   | Nominatim, Overpass, Tavily, AlAdhan, Instagram, LLM                                       |
| Sécurité        | Argon2id, JWT, AES-256-GCM, HMAC-SHA256                 | Mots de passe, sessions, chiffrement, index des e-mails                                    |
| Documents       | ReportLab, polices DejaVu, arabic-reshaper, python-bidi | Export PDF du planning, arabe de droite à gauche                                           |
| E-mails         | SMTP (boîte d’envoi de démonstration si non configuré)  | Confirmation d’adresse, réinitialisation                                                   |
| Tests           | pytest, respx, Playwright                               | Tests unitaires, d’intégration et de bout en bout                                          |
| Démarrage       | scripts installer.bat, demarrer.bat, tests.bat (et .sh) | Installation et lancement en un double-clic sous Windows                                   |

## 7. Base de données

La base SQLite comporte 12 tables : les 10 prévues initialement, plus
EmailToken et RefreshSession, indispensables aux liens à usage unique et
aux sessions sécurisées. Les sorties détaillées des agents sont stockées
en JSON.

| Table          | Attributs principaux                                                                                                                                                            | Rôle                                                                      |
|----------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------|
| User           | id, email_enc, email_hash, password_hash, role, status, failed_login_count, locked_until, last_login_at                                                                         | Comptes (e-mail chiffré, index HMAC, mot de passe Argon2id, verrouillage) |
| EmailToken     | id, user_id, kind (confirm/reset), token_hash, expires_at, used_at                                                                                                              | Liens à usage unique ; seul le hash est stocké                            |
| RefreshSession | id, user_id, family_id, token_hash, expires_at, revoked_at, replaced_by, user_agent                                                                                             | Sessions de 7 jours, rotation, détection de réutilisation                 |
| Business       | id, user_id, name, address, city, lat, lon, geocode_source, service_type, avg_price, highlights                                                                                 | Fiche commerce                                                            |
| SocialAccount  | id, business_id, platform, account_ref_enc, access_token_enc, scopes, expires_at, revoked_at, is_demo                                                                           | Compte Instagram connecté (jetons chiffrés)                               |
| Analysis       | id, business_id, status, mode, duration_s, progress_json, zone_json, competitors_json, reputation_json, calendar_json, trends_json, performance_json, errors_json, timings_json | Une exécution du graphe et la sortie de chaque agent                      |
| Niche          | id, analysis_id, rank (1–2), label, score (0–100), justification, evidence_json, edited_by_user                                                                                 | Niches proposées et corrigées                                             |
| ContentPlan    | id, analysis_id, week_start, niche_id, parent_plan_id, language, review_json, is_demo                                                                                           | Planning d’une semaine et son bilan                                       |
| PlannedPost    | id, plan_id, position, day, time, platform, format, idea, hook, script, caption, hashtags_json, location_tag, cta, promo_code (unique), justification                           | Une publication                                                           |
| PostResult     | id, planned_post_id, promo_uses, views, likes, comments, shares, collected_at, source                                                                                           | Résultats saisis                                                          |
| CacheEntry     | key, source, payload_json, fetched_at, expires_at                                                                                                                               | Cache des appels externes                                                 |
| AuditLog       | id, actor, action, target, details, created_at, prev_hash, entry_hash                                                                                                           | Journal d’audit chaîné par hash                                           |

Règles d’intégrité : clés étrangères activées, suppression en cascade
(un compte supprimé efface commerces, jetons, analyses, plannings et
sessions), contraintes de valeurs (score 0–100, plateforme Instagram ou
TikTok, codes promo uniques).

## 8. Exigences non fonctionnelles et sécurité

La sécurité du MVP se limite à des mécanismes éprouvés et réalisables en
4 semaines.

### 8.1. Performance et fiabilité

- Objectif : une analyse complète en moins de 3 minutes ; l’avancement
  de chaque agent est affiché et la durée mesurée est enregistrée.

- Un service externe indisponible ne bloque pas l’analyse : l’agent
  concerné renvoie une erreur explicite.

- Quotas gratuits préservés grâce au cache et à une limite de 3 analyses
  par commerce et par jour.

- Quota LLM dépassé : bascule automatique vers le fournisseur suivant,
  puis méthode par règles signalée.

### 8.2. Ergonomie

- Trois champs obligatoires pour démarrer ; interface en français ;
  publications en français ou en arabe.

- Chaque publication se copie en un clic ; le planning s’exporte en PDF.

- Notifications de succès et d’erreur ; interface utilisable sur
  téléphone ; champs de formulaire accessibles (libellés reliés aux
  champs).

### 8.3. Sécurité

- Mots de passe de 12 caractères minimum, hachés avec Argon2id ; réponse
  identique que le compte existe ou non.

- Compte activé après confirmation de l’e-mail par lien à usage unique
  valable 24 heures ; réinitialisation par lien valable 30 minutes, qui
  ferme toutes les sessions.

- Jeton d’accès JWT de 15 minutes conservé en mémoire ; jeton de
  rafraîchissement de 7 jours en cookie HttpOnly, SameSite=Strict,
  Secure en production ; rotation à chaque usage ; réutilisation d’un
  ancien jeton = révocation de toute la famille de sessions.

- Verrouillage du compte 15 minutes après 5 échecs de connexion ;
  limitation du débit des routes sensibles (connexion, inscription, mot
  de passe oublié, géocodage).

- E-mails et jetons Instagram chiffrés en AES-256-GCM ; recherche des
  e-mails par index HMAC ; secrets dans .env, jamais dans Git ni dans le
  livrable.

- Contrôle de propriété sur chaque ressource : une ressource d’un autre
  utilisateur répond 404, sans révéler son existence.

- Validation Pydantic des entrées, ORM paramétré, en-têtes de sécurité
  HTTP, taille de requête limitée, HTTPS en production.

- Protection contre l’injection de prompt (données web délimitées, URL
  vérifiées).

- Journal d’audit chaîné par hash (inscriptions, connexions,
  verrouillages, révocations, suppressions), sans e-mail ni mot de passe
  en clair.

- La boîte d’envoi de démonstration n’existe qu’en développement, en
  mode démonstration et sans serveur e-mail.

Fonction de second rang non réalisée : double authentification TOTP.

### 8.4. Maintenabilité

- Chaque agent est un module indépendant avec son prompt, son schéma
  JSON d’entrée et de sortie et ses tests.

- Chaque source externe passe par un connecteur unique, remplaçable par
  un connecteur de démonstration.

## 9. Interfaces

L’application comporte neuf écrans, plus la page de retour Instagram et
la documentation Swagger.

| Écran                    | Contenu                                                                                                                                                  |
|--------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Accueil                  | Présentation, étapes, ce que l’application fait et ne fait pas, inscription, connexion                                                                   |
| Inscription et connexion | Formulaires, confirmation d’e-mail, mot de passe oublié, boîte d’envoi de démonstration                                                                  |
| Mon commerce             | Fiche (3 champs + 2 facultatifs), connexion ou révocation Instagram, langue, « Lancer l’analyse », historique des analyses                               |
| Analyse en cours         | Avancement de chaque agent en temps réel, durée mesurée                                                                                                  |
| Rapport                  | Niches (modifiables), carte du quartier, concurrents et opportunités, réputation, occasions, tendances, statistiques Instagram, sources, agents en échec |
| Planning de la semaine   | 7 cartes de publication, script et justification, « Copier », export PDF                                                                                 |
| Résultats                | Saisie des codes promo utilisés et des statistiques, graphique des clients venus                                                                         |
| Bilan                    | Classement des publications, recommandations, consignes, lien vers le planning ajusté                                                                    |
| Paramètres               | Mot de passe, sessions actives, comptes Instagram connectés, suppression du compte                                                                       |

## 10. Scénario d’utilisation : un restaurant

Youssef ouvre « Dar Tajine » à Maârif (Casablanca) et publie sur
Instagram sans stratégie. Le scénario ci-dessous est illustratif : en
démonstration, les chiffres viennent des vraies sources ou sont marqués
comme données de démonstration.

1.  **Inscription.** Youssef crée son compte et confirme son e-mail.

2.  **Fiche commerce.** Il saisit « Dar Tajine », « Maârif, Casablanca
    », « Restaurant marocain », prix moyen 60 DH, puis connecte son
    Instagram.

3.  **Analyse.** Les six agents de collecte tournent en parallèle.
    Geo-Zone recense de nombreux bureaux et deux écoles supérieures à
    moins de 1 km. Competitor trouve quatre restaurants proches, dont
    aucun ne met en avant un menu rapide le midi. Reputation relève «
    comme à la maison » et « copieux ». Calendar signale le début du
    Ramadan dans 3 semaines. Performance Analyst constate que les vidéos
    de plats en préparation obtiennent plus de vues que les photos, avec
    un pic à 11 h 30.

4.  **Niche.** Audience Discovery propose : niche principale « employés
    de bureau, pause déjeuner 12 h–14 h » ; niche secondaire « familles,
    couscous du vendredi ». Chaque niche a son score et sa
    justification.

5.  **Planning.** Content Creator produit 7 publications. Exemple pour
    mardi 11 h 30, en Reel : accroche « Ta pause déj’ mérite mieux qu’un
    sandwich », légende sur le menu midi à 60 DH servi en 10 minutes,
    hashtags \#casablanca \#maarif \#pausedejeuner \#tajine, tag de
    localisation, appel à l’action « Tag le collègue qui t’accompagne
    demain », code MIDI10.

6.  **Publication.** Youssef filme, copie le texte et publie lui-même.

7.  **Suivi.** À la caisse, il compte les clients qui donnent le code
    MIDI10 et saisit le total dans l’application.

8.  **Bilan.** Une semaine plus tard, Performance Checker compare codes
    utilisés et statistiques, conserve les formats qui ont fait venir
    des clients, abandonne les autres et génère le planning suivant.

## 11. Organisation et planning

Six membres travaillent en parallèle sur quatre semaines ; les contrats
JSON entre agents sont figés dès la première semaine.

### 11.1. Répartition

| Membre   | Responsabilité           | Tâches principales                                                                 |
|----------|--------------------------|------------------------------------------------------------------------------------|
| Membre 1 | Backend et orchestrateur | FastAPI, SQLite, authentification, graphe LangGraph, intégration                   |
| Membre 2 | Zone et concurrents      | Connecteurs Nominatim et Overpass, Geo-Zone Agent, Competitor Agent, carte Leaflet |
| Membre 3 | Web et calendrier        | Connecteurs Tavily et AlAdhan, Reputation Agent, Trend Agent, Calendar Agent       |
| Membre 4 | Instagram et mesure      | OAuth Instagram, Performance Analyst, Performance Checker, calculs pandas          |
| Membre 5 | Niche et contenu         | Audience Discovery, Content Creator, prompts, schémas JSON                         |
| Membre 6 | Frontend et terrain      | Écrans React, tableau de bord, relation avec le commerce partenaire, tests réels   |

Tous les membres participent aux tests, à la documentation et à la
soutenance.

### 11.2. Planning

1.  **Semaine 1 – Conception.** Architecture, schémas JSON de chaque
    agent, base de données, maquettes, création des clés API gratuites
    et de l’application Meta en mode développement, choix d’un commerce
    partenaire.

2.  **Semaine 2 – Agents.** Connecteurs externes et cache, chaque agent
    développé et testé seul, authentification, premiers écrans.

3.  **Semaine 3 – Intégration.** Graphe LangGraph complet, tableau de
    bord, premier planning réel remis au commerce partenaire.

4.  **Semaine 4 – Mesure et finalisation.** Collecte des résultats du
    commerce partenaire, Performance Checker, corrections, rapport,
    soutenance.

## 12. Tests et critères de validation

Le projet est validé quand les 16 critères suivants sont satisfaits.
État au 19 décembre 2026 : 78 tests automatisés réussis sur 78, parcours
de bout en bout Playwright réussi, validation sur trois commerces
fictifs (restaurant, salon de beauté, salle de sport) réussie,
réinstallation à blanc réussie. Ces exécutions ont eu lieu en mode
démonstration : les services externes réels étaient inaccessibles depuis
l’environnement de développement et ont été testés avec des réponses
simulées.

| Réf. | Critère                                                                                                                  | État au 19/12/2026                                           |
|------|--------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------|
| CV01 | Un compte reste inutilisable tant que l’e-mail n’est pas confirmé ; un lien expiré, déjà utilisé ou falsifié est refusé. | Validé                                                       |
| CV02 | Aucun mot de passe en clair en base, dans les journaux ou les e-mails.                                                   | Validé                                                       |
| CV03 | Un utilisateur n’accède à aucune donnée d’un autre compte.                                                               | Validé (11 routes testées)                                   |
| CV04 | Avec les trois champs seuls, l’analyse aboutit sans autre saisie.                                                        | Validé                                                       |
| CV05 | L’adresse saisie est géolocalisée correctement.                                                                          | Partiellement validé (Nominatim simulé)                      |
| CV06 | Geo-Zone et Competitor renvoient des lieux réels vérifiables sur la carte.                                               | Partiellement validé (lieux fictifs en démo)                 |
| CV07 | Reputation et Trend citent leurs sources ; sans résultat, ils l’indiquent sans inventer.                                 | Validé (Tavily simulé)                                       |
| CV08 | Calendar renvoie les bonnes dates des fêtes des 3 semaines suivantes.                                                    | Validé                                                       |
| CV09 | Instagram connecté : les statistiques affichées correspondent à celles de l’API.                                         | Partiellement validé (en attente du compte de test)          |
| CV10 | Audience Discovery propose deux niches avec score et justification cohérente.                                            | Validé (méthode par règles)                                  |
| CV11 | Le planning contient 7 publications complètes, chacune avec code promo unique et justification.                          | Validé                                                       |
| CV12 | Les publications diffèrent selon Instagram et TikTok.                                                                    | Partiellement validé (ton LLM non testé en réel)             |
| CV13 | La panne d’un service externe n’interrompt pas l’analyse ; un message clair s’affiche ; aucune donnée n’est inventée.    | Validé                                                       |
| CV14 | La saisie des codes promo et des statistiques produit un bilan et un planning ajusté.                                    | Validé (valeurs de test, aucun commerce partenaire)          |
| CV15 | La révocation d’Instagram supprime les jetons et arrête la collecte.                                                     | Partiellement validé (compte de démonstration)               |
| CV16 | Une analyse complète dure moins de 3 minutes.                                                                            | Partiellement validé (0,54 s en démo ; mode réel non mesuré) |

Pour passer les critères partiels à « Validé » : renseigner les clés
gratuites (LLM, Tavily, identification OpenStreetMap), passer en mode
réel, connecter le compte Instagram de test, puis relancer la validation
sur les trois commerces.

## 13. Risques et contraintes

Le risque principal est la dépendance à des services gratuits ; chaque
risque a une parade prévue dès la conception.

| Risque                                        | Conséquence                                                                 | Parade                                                                                               |
|-----------------------------------------------|-----------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| Quota LLM gratuit dépassé                     | Analyse bloquée                                                             | Cache des réponses, second fournisseur, Ollama en local                                              |
| Serveurs Overpass publics surchargés          | Zone et concurrents indisponibles                                           | Cache de 30 jours, serveur alternatif, connecteur de démonstration                                   |
| Peu de données OpenStreetMap dans un quartier | Zone mal décrite                                                            | Niche basée sur le type de service, le calendrier et les tendances ; l’application signale la limite |
| Nouveau commerce sans avis ni Instagram       | Réputation et performances vides                                            | Analyse menée sans ces données, message explicite                                                    |
| Accès Instagram limité au mode développement  | Seuls les comptes testeurs se connectent                                    | Suffisant pour le pilote ; validation Meta renvoyée aux évolutions                                   |
| LLM qui invente des faits                     | Recommandations fausses                                                     | Chiffres calculés en Python, sources obligatoires, schémas JSON validés                              |
| Algorithmes des plateformes                   | Portée non garantie                                                         | Annoncé clairement ; mesure réelle par codes promo                                                   |
| Commerce partenaire indisponible              | Pas de résultats réels                                                      | Deux commerces partenaires contactés dès la semaine 1                                                |
| Délai de 4 semaines                           | Fonctions inachevées                                                        | Fonctions de second rang identifiées (section 8.3)                                                   |
| Réseau restreint pendant le développement     | Services réels non testables, tuiles de carte non chargées sur les captures | Tests avec réponses simulées, mode démonstration ; validation réelle sur le PC du groupe             |
| Modèle LLM retiré par le fournisseur          | Appels Gemini ou Groq en échec                                              | Nom du modèle configurable (GEMINI_MODEL, GROQ_MODEL) ; bascule vers Ollama local                    |

## 14. Livrables, perspectives et glossaire

### 14.1. Livrables

- Archive LocalBoost_AI_PFA.zip : frontend, backend, 9 agents et
  orchestrateur LangGraph, connecteurs, schéma de base créé au
  démarrage, tests, fichier .env.example (sans secrets, base de données
  ni dépendances).

- Scripts Windows et Linux : installation, démarrage, tests.

- Documentation : README, cahier des charges, architecture, API (Swagger
  et openapi.json), contrats JSON des agents, guide de compréhension du
  code, tableau de validation.

- Diagrammes UML conformes au code : architecture, cas d’utilisation,
  classes, séquence d’une analyse, graphe LangGraph (exporté du code),
  schéma de la base.

- Captures d’écran réelles du parcours (Playwright) et résultats bruts
  des tests.

- Rapport de PFA en Word et en PDF, avec déclaration d’usage de l’IA et
  tableau des contributions à compléter par le groupe.

- Présentation PowerPoint, script oral, scénario de démonstration,
  questions possibles du jury.

### 14.2. Perspectives d’évolution

- Publicité ciblée : seule façon de choisir qui voit un post. L’agent
  prépare une campagne sponsorisée (zone autour du commerce, âge,
  centres d’intérêt, budget conseillé) que le commerçant valide avant
  toute dépense ; création via l’API publicitaire de Meta, démontrable
  sans frais avec un compte publicitaire sandbox.

- Expérimentation avec un ou deux commerces partenaires pour mesurer
  l’effet réel.

- Publication automatique des posts, après validation de l’application
  par Meta.

- Connexion TikTok via son API officielle.

- Génération de visuels ; avis Google via l’API Google Places (compte de
  facturation requis).

- Double authentification TOTP ; version mobile et notifications.

### 14.3. Glossaire

| Terme             | Définition                                                                        |
|-------------------|-----------------------------------------------------------------------------------|
| Agent             | Module d’IA chargé d’une seule tâche, avec ses entrées et sorties définies        |
| Orchestrateur     | Agent qui coordonne les autres et rassemble leurs résultats                       |
| Niche             | Groupe de clients ciblé, défini par un profil, un lieu et un moment               |
| Algorithme        | Système qui décide quels contenus Instagram ou TikTok montre à chaque utilisateur |
| OAuth             | Autorisation d’accès accordée sans transmettre son mot de passe                   |
| Taux d’engagement | (likes + commentaires + partages) / vues × 100                                    |
| CTA               | Appel à l’action : phrase qui invite à réagir ou à venir                          |
| Code promo        | Code unique par publication qui mesure les clients venus grâce à elle             |
| LLM               | Grand modèle de langage qui comprend et génère du texte                           |
| Scraping          | Extraction automatique de pages web, interdite par les réseaux sociaux            |

## 15. Décisions prises par le groupe

Ces décisions, prises au fil du projet, fixent le sens de LocalBoost AI
; toute modification doit être justifiée et validée par le groupe.

| N°  | Décision                                                                                                                                                                                     | Conséquence dans le projet                                             |
|-----|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------|
| D1  | Le projet s’adresse aux créateurs et aux petits commerces locaux (restaurants, cafés, salons, salles de sport, boutiques), pas seulement aux influenceurs.                                   | Type de commerce et adresse dans la fiche ; niches liées au quartier   |
| D2  | Le commerçant saisit seulement le nom, la localisation et le type de service ; il n’indique pas son audience.                                                                                | Audience Discovery détermine la niche ; le commerçant peut la corriger |
| D3  | Les agents collectent eux-mêmes toutes les données : aucun fichier à exporter, aucun avis à copier, aucun calendrier à préparer.                                                             | Connecteurs OpenStreetMap, Tavily, AlAdhan, Instagram                  |
| D4  | Projet 100 % gratuit pour les étudiants.                                                                                                                                                     | Outils libres, offres gratuites, cache, Ollama local en secours        |
| D5  | Chemin gratuit : l’application ne contrôle pas l’algorithme ; elle optimise le contenu (hashtags, localisation, mots-clés, horaire, format) pour augmenter les chances d’atteindre la niche. | Aucune promesse de diffusion garantie ni de clients garantis           |
| D6  | Meta sert seulement à lire les statistiques Instagram (lecture seule) ; la publicité payante reste une perspective.                                                                          | Permissions en lecture seule ; aucune dépense                          |
| D7  | Chaque publication porte un code promo unique pour mesurer les clients réellement venus.                                                                                                     | Saisie des codes en caisse, bilan hebdomadaire                         |
| D8  | Aucune donnée personnelle de clients ou d’abonnés ; aucun scraping.                                                                                                                          | Statistiques agrégées, pages publiques, adresse du commerce            |
| D9  | Deux modes : réel et démonstration ; une donnée fictive est toujours marquée comme telle.                                                                                                    | Mention « Données de démonstration » à l’écran et dans le PDF          |
| D10 | Le groupe fournit un compte Instagram de test ; personne ne transmet de mot de passe, le titulaire se connecte lui-même.                                                                     | Protocole de la section 5.3                                            |
| D11 | Quatre agents sont déterministes (Geo-Zone, Competitor, Calendar, Performance Analyst) pour des calculs exacts et un quota LLM préservé.                                                     | Leurs fichiers de prompt sont des consignes documentées                |
| D12 | Sans LLM joignable, les agents de rédaction utilisent une méthode par règles, signalée à l’écran.                                                                                            | « générateur : regles » dans le rapport et le planning                 |
| D13 | Le rapport déclare l’usage de l’IA dans la réalisation ; les contributions de chaque membre sont rédigées par le groupe lui-même.                                                            | Déclaration et tableau des contributions dans le rapport               |
| D14 | Aucun résultat n’est revendiqué sans test réel : les critères non vérifiés en conditions réelles sont marqués « partiellement validés ».                                                     | Tableau de la section 12                                               |
