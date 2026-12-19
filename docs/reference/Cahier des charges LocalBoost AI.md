# Cahier des charges — LocalBoost AI

Dec 19, 2026 · @rania

## 1. Présentation générale

LocalBoost AI est une application web multi-agents qui joue le rôle d’une agence marketing automatique pour les petits commerces et les créateurs. À partir de trois informations (nom, localisation, type de service), ses agents trouvent la clientèle cible et préparent des publications Instagram et TikTok adaptées pour la toucher.

| Rubrique | Détail |
| --- | --- |
| Nom du projet | LocalBoost AI |
| Type de projet | Application web intelligente, architecture multi-agents |
| Domaine | Intelligence artificielle, marketing digital, réseaux sociaux |
| Réseaux concernés | Instagram et TikTok |
| Équipe | 6 membres |
| Durée | 4 semaines maximum |
| Coût | 0 DH : outils open source et offres gratuites uniquement |
| Version | 2.0 |

### 1.1. Contexte

Au Maroc, la plupart des petits commerces (restaurants, cafés, salons, boutiques) et des créateurs débutants publient sur Instagram et TikTok sans stratégie. Ils ne savent pas quelle clientèle viser, quoi publier, ni à quel moment. Une agence ou un community manager coûte trop cher pour eux.

Les réseaux sociaux restent pourtant leur principal canal de visibilité locale. L’intelligence artificielle et les systèmes multi-agents permettent d’automatiser l’analyse et la création de contenu qu’une agence ferait à la main.

### 1.2. Problématique

Comment une architecture multi-agents peut-elle identifier automatiquement la clientèle cible d’un commerce à partir de sa seule localisation et de son activité, puis produire des publications qui augmentent ses chances d’atteindre cette clientèle sur Instagram et TikTok, gratuitement et dans le respect des règles des plateformes ?

### 1.3. Objectifs

Objectif principal : offrir à un petit commerce une stratégie et des contenus de niveau professionnel en moins de 10 minutes par semaine.

Objectifs spécifiques :

- collecter automatiquement les informations publiques sur la zone, les concurrents, la réputation, le calendrier et les tendances ;
- déterminer la niche cible avec un score et une justification ;
- générer un planning hebdomadaire de 7 publications prêtes à publier ;
- optimiser chaque publication pour l’algorithme (hashtags, localisation, mots-clés, horaire, format) ;
- mesurer les résultats réels (statistiques et codes promo) et améliorer le plan suivant.

Limite de responsabilité : l’application ne contrôle pas les algorithmes d’Instagram et de TikTok. Elle augmente les chances qu’une publication atteigne la niche, sans le garantir, et ne garantit pas la venue de clients.

### 1.4. Public cible

- Petits commerces locaux : restaurants, cafés, salons de beauté, salles de sport, boutiques, artisans.
- Créateurs de contenu et micro-influenceurs débutants.
- Toute personne qui veut toucher une clientèle précise sans compétences marketing.

## 2. Périmètre du projet

Le MVP couvre le chemin gratuit complet : collecte automatique, niche cible, planning de publications optimisées et mesure des résultats. La publicité payante reste hors périmètre.

### 2.1. Inclus dans le MVP

1. Créer un compte sécurisé confirmé par e-mail.
2. Décrire son commerce en trois champs : nom, localisation, type de service (plus deux champs facultatifs : prix moyen, produits phares).
3. Connecter son compte Instagram en un clic (facultatif), en lecture seule.
4. Lancer une analyse : les agents collectent seuls les données publiques et les statistiques autorisées.
5. Consulter la niche cible détectée, avec score et justification, et la corriger si besoin.
6. Consulter la carte du quartier, les concurrents, les points forts cités en ligne et les occasions à venir.
7. Recevoir un planning de 7 publications prêtes à publier, optimisées pour Instagram et TikTok.
8. Associer un code promo unique à chaque publication et saisir le nombre de clients venus avec ce code.
9. Recevoir un bilan hebdomadaire et un nouveau planning ajusté.

### 2.2. Hors périmètre

- Publication automatique sur Instagram ou TikTok : le commerçant publie lui-même.
- Création et diffusion de publicités payantes.
- Collecte de données personnelles des clients ou des abonnés.
- Extraction automatique (scraping) des pages Instagram, TikTok ou Google Maps.
- Génération d’images ou de vidéos : l’application fournit l’idée, le script et le texte ; le commerçant filme.

## 3. Étude des besoins

Le commerçant ne saisit que trois informations ; toute la collecte et l’analyse sont faites par les agents.

### 3.1. Acteurs

| Acteur | Rôle |
| --- | --- |
| Commerçant ou créateur | Utilisateur principal. Décrit son commerce, connecte éventuellement Instagram, consulte la niche et le planning, publie, saisit les codes promo utilisés. |
| Administrateur | Gère les comptes et les alertes de sécurité. N’a accès ni aux mots de passe ni aux données des commerces. |
| Système multi-agents | Orchestrateur et agents spécialisés qui collectent, analysent et génèrent. |
| Services externes | OpenStreetMap, Tavily, AlAdhan, API Instagram, fournisseur LLM : sources de données et de calcul. |

### 3.2. Besoins fonctionnels

**BF01 – Compte utilisateur.** Inscription par e-mail et mot de passe, confirmation par lien à usage unique, connexion, déconnexion, réinitialisation du mot de passe.

**BF02 – Fiche commerce.** Champs obligatoires : nom, adresse ou quartier et ville, type de service. Champs facultatifs : prix moyen, produits ou services phares. L’application géolocalise l’adresse automatiquement.

**BF03 – Connexion Instagram (facultative).** Autorisation OAuth en lecture seule, sans voir le mot de passe Instagram. Révocable à tout moment ; les jetons sont alors supprimés.

**BF04 – Analyse de la zone.** Recensement automatique des lieux dans un rayon de 1 km : établissements d’enseignement, bureaux, hôtels, salles de sport, gares, lieux touristiques.

**BF05 – Analyse des concurrents.** Recensement des commerces du même type à proximité et de leur présence en ligne publique.

**BF06 – Réputation.** Recherche des avis et mentions publics du commerce ; extraction des points forts et points faibles cités. Si rien n’est trouvé, l’application l’indique sans rien inventer.

**BF07 – Calendrier des occasions.** Détection automatique des occasions des 3 prochaines semaines : fêtes religieuses (calendrier hégirien), jours fériés nationaux, rentrée, examens, événements saisonniers.

**BF08 – Tendances.** Recherche des tendances du secteur dans la ville (plats, formats, thèmes populaires), avec leur source.

**BF09 – Analyse des performances.** Si Instagram est connecté : comparaison des publications, formats et horaires les plus performants, répartition des abonnés par âge et ville. Taux d’engagement = (likes + commentaires + partages) / vues × 100, calculé seulement si les vues sont supérieures à zéro.

**BF10 – Niche cible.** Proposition d’une niche principale et d’une niche secondaire, chacune avec un score de pertinence (0 à 100, indicatif) et une justification. Le commerçant peut corriger la niche.

**BF11 – Planning de publications.** Sept publications par semaine. Pour chacune : jour et heure, format, idée, accroche, script court, légende, hashtags, tag de localisation, appel à l’action, code promo, justification.

**BF12 – Optimisation pour l’algorithme.** Hashtags locaux et de niche, mots-clés de recherche dans la légende, tag de localisation, horaire d’activité de la niche, format adapté (Reel, carrousel), adaptation au ton d’Instagram ou de TikTok.

**BF13 – Suivi des résultats.** Saisie en un clic du nombre de clients venus avec chaque code promo ; si Instagram est connecté, collecte des statistiques une semaine après publication.

**BF14 – Bilan et amélioration.** Bilan hebdomadaire : publications qui ont marché, publications à abandonner, niche confirmée ou ajustée, nouveau planning.

**BF15 – Tableau de bord.** Carte du quartier, niche cible, concurrents, réputation, occasions, statistiques, planning et bilans.

## 4. Architecture multi-agents

Un orchestrateur LangGraph coordonne neuf agents spécialisés : six collectent et analysent en parallèle, un détermine la niche, un rédige le planning, un mesure les résultats. Chaque agent reçoit et renvoie du JSON validé ; tous utilisent le même LLM avec des instructions différentes.

*Diagram: Six agents collectent en parallèle, puis la niche guide le contenu (workflow des agents · 9 agents, 1 boucle hebdomadaire)*

La niche trouvée par Audience Discovery oriente tout le contenu ; le bilan de la semaine revient au Content Creator pour le planning suivant.

### 4.1. Les agents

| Agent | Mission | Entrées | Sorties |
| --- | --- | --- | --- |
| Orchestrateur | Lance les agents dans l’ordre, contrôle les JSON, gère erreurs et données manquantes, rassemble le résultat | Fiche commerce, compte connecté | État partagé complet, rapport final |
| Geo-Zone Agent | Décrit qui fréquente le quartier | Coordonnées du commerce | Lieux à 1 km par catégorie, profils de passage déduits |
| Competitor Agent | Recense les concurrents et leur communication | Coordonnées, type de service | Liste des concurrents, distance, présence en ligne, opportunités non couvertes |
| Reputation Agent | Résume ce que disent les clients en ligne | Nom, ville | Points forts, points faibles, sources ; ou « aucun avis trouvé » |
| Calendar Agent | Liste les occasions à venir | Date du jour, ville | Occasions des 3 semaines suivantes, avec date et idée d’usage |
| Trend Agent | Repère les tendances du secteur | Type de service, ville | Tendances avec source et date |
| Performance Analyst | Analyse le compte Instagram (si connecté) | Jetons OAuth | Indicateurs calculés en Python, meilleurs formats et horaires, âge et ville des abonnés |
| Audience Discovery | Détermine la niche cible | Sorties des six agents précédents | Niche principale et secondaire, score 0–100, justification |
| Content Creator | Rédige et optimise le planning | Niche, points forts, occasions, tendances, performances | 7 publications complètes avec code promo et justification |
| Performance Checker | Mesure et ajuste | Codes saisis, nouvelles statistiques | Bilan hebdomadaire, consignes pour le planning suivant |

### 4.2. Principes

- Les six agents de collecte s’exécutent en parallèle ; un agent qui échoue ou ne trouve rien renvoie un résultat vide explicite, et l’analyse continue.
- Les chiffres (engagement, distances, comptages) sont calculés en Python, jamais par le LLM.
- Chaque donnée porte sa source et sa date de collecte.
- Le contenu provenant du web est traité comme une donnée non fiable : il ne peut jamais modifier les instructions d’un agent (protection contre l’injection de prompt).
- Les résultats de collecte sont mis en cache (zone : 30 jours ; tendances et réputation : 7 jours) pour limiter les appels aux services gratuits.

## 5. Sources de données et conformité

Toutes les données viennent de sources officielles, gratuites et légales ; aucune donnée personnelle de client ou d’abonné n’est collectée.

| Source | Utilisée par | Données | Accès | Coût |
| --- | --- | --- | --- | --- |
| OpenStreetMap Nominatim | Orchestrateur | Coordonnées de l’adresse | API publique, 1 requête/s max | Gratuit |
| OpenStreetMap Overpass | Geo-Zone, Competitor | Lieux et commerces autour du point | API publique, résultats en cache | Gratuit |
| Tavily (recherche web) | Reputation, Trend, Competitor | Pages publiques : avis, mentions, tendances | Clé API, 1 000 crédits/mois sans carte bancaire ([docs](https://docs.tavily.com/documentation/api-credits)) | Gratuit |
| AlAdhan | Calendar | Calendrier hégirien : Ramadan, Aïd | API sans compte ([conditions](https://aladhan.com/credits-and-terms)) | Gratuit |
| Jours fériés nationaux | Calendar | Fêtes fixes du Maroc | Liste écrite dans le code | Gratuit |
| API Instagram (mode développement) | Performance Analyst, Performance Checker | Publications, statistiques, âge et ville des abonnés (agrégés) | OAuth lecture seule ; comptes ajoutés comme testeurs, sans validation Meta ([Meta](https://developers.facebook.com/docs/instagram-api/overview)) | Gratuit |
| LLM : Gemini (Google AI Studio), Groq ou Ollama local | Tous les agents | Interprétation et génération de texte | Offres gratuites ou exécution locale | Gratuit |

### 5.1. Règles de conformité

- Aucune extraction automatique (scraping) d’Instagram, de TikTok ou de Google Maps.
- Aucune adresse, nom ou donnée personnelle d’abonné ou de client : seulement des statistiques agrégées, des pages publiques et l’adresse du commerce.
- Consentement explicite du commerçant à la connexion Instagram, avec rappel des permissions et révocation possible.
- Respect des politiques d’usage des services gratuits : cache, limitation du débit, identification de l’application.
- Toute donnée affichée indique sa source ; une donnée indisponible est signalée, jamais inventée.
- Conformité à la loi marocaine 09-08 sur la protection des données personnelles : droit d’accès, de rectification et de suppression du compte.

## 6. Architecture technique

L’application suit une architecture client-serveur en quatre couches : React affiche, FastAPI traite, LangGraph coordonne les agents, SQLite stocke. Le détail des composants et des flux est dans le document « Architecture et technologies — LocalBoost AI ».

| Composant | Technologie | Rôle |
| --- | --- | --- |
| Frontend | React, Recharts, Leaflet | Formulaires, tableau de bord, graphiques, carte du quartier |
| Backend | Python, FastAPI | API REST, authentification, logique métier, lancement du workflow |
| Orchestration | LangGraph | Graphe des agents, exécution parallèle, état partagé |
| IA | API LLM gratuite (Gemini, Groq) ou Ollama | Analyse et génération |
| Calculs | pandas | Indicateurs, taux d’engagement, comptages |
| Base de données | SQLite + SQLAlchemy | Comptes, commerces, analyses, plannings, résultats, cache |
| Connecteurs | httpx | Appels à OpenStreetMap, Tavily, AlAdhan, Instagram |
| Sécurité | Argon2id, JWT, chiffrement AES-256-GCM | Mots de passe, sessions, jetons Instagram |
| E-mails | SMTP (mode console en démonstration) | Confirmation d’adresse, réinitialisation |

## 7. Base de données

Neuf tables SQLite suffisent au MVP ; les résultats détaillés des agents sont stockés en JSON dans des colonnes dédiées.

| Table | Attributs principaux | Rôle |
| --- | --- | --- |
| User | id, email\_enc, email\_hash, password\_hash, role, status, created\_at, last\_login\_at | Comptes (e-mail chiffré, mot de passe haché Argon2id) |
| Business | id, user\_id, name, address, city, lat, lon, service\_type, avg\_price, highlights | Fiche commerce |
| SocialAccount | id, business\_id, platform, account\_ref\_enc, access\_token\_enc, scopes, expires\_at, connected\_at, revoked\_at | Compte Instagram connecté (jetons chiffrés) |
| Analysis | id, business\_id, status, started\_at, finished\_at, zone\_json, competitors\_json, reputation\_json, calendar\_json, trends\_json, performance\_json | Une exécution du workflow et la sortie de chaque agent |
| Niche | id, analysis\_id, rank, label, score, justification, edited\_by\_user | Niches proposées et corrigées |
| ContentPlan | id, analysis\_id, week\_start, niche\_id | Planning d’une semaine |
| PlannedPost | id, plan\_id, day, time, platform, format, idea, hook, script, caption, hashtags, location\_tag, cta, promo\_code, justification | Une publication du planning |
| PostResult | id, planned\_post\_id, promo\_uses, views, likes, comments, shares, collected\_at, source | Résultats saisis ou collectés |
| CacheEntry | key, source, payload\_json, fetched\_at, expires\_at | Cache des appels externes |

Une table AuditLog (id, actor, action, target, created\_at) trace les actions de sécurité et d’administration.

## 8. Exigences non fonctionnelles et sécurité

La sécurité du MVP se limite à des mécanismes éprouvés et réalisables en 4 semaines.

### 8.1. Performance et fiabilité

- Une analyse complète se termine en moins de 3 minutes ; l’avancement de chaque agent est affiché.
- Un service externe indisponible ne bloque pas l’analyse : l’agent concerné renvoie un résultat vide explicite.
- Quotas gratuits respectés grâce au cache et à une limite de 3 analyses par commerce et par jour.
- En cas de quota LLM dépassé, bascule automatique vers un second fournisseur ou vers Ollama.

### 8.2. Ergonomie

- Trois champs obligatoires pour démarrer ; interface en français, légendes générées en français ou en arabe.
- Chaque publication se copie en un clic ; le planning s’exporte en PDF.
- Interface utilisable sur téléphone.

### 8.3. Sécurité

- Mots de passe hachés avec Argon2id, 12 caractères minimum.
- Compte activé après confirmation de l’e-mail par lien à usage unique valable 24 heures.
- Session : jeton d’accès JWT de 15 minutes et jeton de rafraîchissement de 7 jours en cookie HttpOnly, Secure, SameSite=Strict.
- Verrouillage du compte 15 minutes après 5 échecs de connexion.
- E-mails et jetons Instagram chiffrés en base (AES-256-GCM) ; clés dans des variables d’environnement, hors du dépôt.
- Chaque requête vérifie que l’utilisateur est propriétaire de la ressource demandée.
- Validation des entrées avec Pydantic, requêtes paramétrées via SQLAlchemy, HTTPS en production.
- Contenus web et saisies utilisateur traités comme non fiables par les agents.
- L’administrateur ne voit ni mots de passe, ni e-mails, ni données des commerces.

Fonctions de second rang, réalisées si le planning le permet : double authentification TOTP, alertes de nouvelle connexion, journal d’audit chaîné.

### 8.4. Maintenabilité

- Chaque agent est un module indépendant avec son prompt, son schéma JSON d’entrée et de sortie et ses tests.
- Chaque source externe passe par un connecteur unique, remplaçable par un connecteur de démonstration.

## 9. Interfaces

Le MVP comporte neuf écrans.

| Écran | Contenu |
| --- | --- |
| Accueil | Présentation de LocalBoost AI, inscription, connexion |
| Inscription et connexion | Formulaire, confirmation d’e-mail, connexion, mot de passe oublié |
| Mon commerce | Nom, adresse, type de service, champs facultatifs, bouton « Connecter Instagram », bouton « Lancer l’analyse » |
| Analyse en cours | Avancement de chaque agent en temps réel |
| Rapport | Niche cible (modifiable), carte du quartier, concurrents, réputation, occasions, statistiques Instagram |
| Planning de la semaine | 7 cartes de publication avec justification, bouton « Copier », export PDF |
| Résultats | Saisie des codes promo utilisés, statistiques collectées, graphiques |
| Bilan | Ce qui a marché, ce qui change, bouton « Générer le planning suivant » |
| Paramètres | Mot de passe, sessions, révocation Instagram, suppression du compte |

## 10. Scénario d’utilisation : un restaurant

Youssef ouvre « Dar Tajine » à Maârif (Casablanca) et publie sur Instagram sans stratégie. Le scénario ci-dessous est illustratif : en démonstration, les chiffres viennent des vraies sources ou sont marqués comme données de démonstration.

1. **Inscription.** Youssef crée son compte et confirme son e-mail.
2. **Fiche commerce.** Il saisit « Dar Tajine », « Maârif, Casablanca », « Restaurant marocain », prix moyen 60 DH, puis connecte son Instagram.
3. **Analyse.** Les six agents de collecte tournent en parallèle. Geo-Zone recense de nombreux bureaux et deux écoles supérieures à moins de 1 km. Competitor trouve quatre restaurants proches, dont aucun ne met en avant un menu rapide le midi. Reputation relève « comme à la maison » et « copieux ». Calendar signale le début du Ramadan dans 3 semaines. Performance Analyst constate que les vidéos de plats en préparation obtiennent plus de vues que les photos, avec un pic à 11 h 30.
4. **Niche.** Audience Discovery propose : niche principale « employés de bureau, pause déjeuner 12 h–14 h » ; niche secondaire « familles, couscous du vendredi ». Chaque niche a son score et sa justification.
5. **Planning.** Content Creator produit 7 publications. Exemple pour mardi 11 h 30, en Reel : accroche « Ta pause déj’ mérite mieux qu’un sandwich », légende sur le menu midi à 60 DH servi en 10 minutes, hashtags #casablanca #maarif #pausedejeuner #tajine, tag de localisation, appel à l’action « Tag le collègue qui t’accompagne demain », code MIDI10.
6. **Publication.** Youssef filme, copie le texte et publie lui-même.
7. **Suivi.** À la caisse, il compte les clients qui donnent le code MIDI10 et saisit le total dans l’application.
8. **Bilan.** Une semaine plus tard, Performance Checker compare codes utilisés et statistiques, conserve les formats qui ont fait venir des clients, abandonne les autres et génère le planning suivant.

## 11. Organisation et planning

Six membres travaillent en parallèle sur quatre semaines ; les contrats JSON entre agents sont figés dès la première semaine.

### 11.1. Répartition

| Membre | Responsabilité | Tâches principales |
| --- | --- | --- |
| Membre 1 | Backend et orchestrateur | FastAPI, SQLite, authentification, graphe LangGraph, intégration |
| Membre 2 | Zone et concurrents | Connecteurs Nominatim et Overpass, Geo-Zone Agent, Competitor Agent, carte Leaflet |
| Membre 3 | Web et calendrier | Connecteurs Tavily et AlAdhan, Reputation Agent, Trend Agent, Calendar Agent |
| Membre 4 | Instagram et mesure | OAuth Instagram, Performance Analyst, Performance Checker, calculs pandas |
| Membre 5 | Niche et contenu | Audience Discovery, Content Creator, prompts, schémas JSON |
| Membre 6 | Frontend et terrain | Écrans React, tableau de bord, relation avec le commerce partenaire, tests réels |

Tous les membres participent aux tests, à la documentation et à la soutenance.

### 11.2. Planning

1. **Semaine 1 – Conception.** Architecture, schémas JSON de chaque agent, base de données, maquettes, création des clés API gratuites et de l’application Meta en mode développement, choix d’un commerce partenaire.
2. **Semaine 2 – Agents.** Connecteurs externes et cache, chaque agent développé et testé seul, authentification, premiers écrans.
3. **Semaine 3 – Intégration.** Graphe LangGraph complet, tableau de bord, premier planning réel remis au commerce partenaire.
4. **Semaine 4 – Mesure et finalisation.** Collecte des résultats du commerce partenaire, Performance Checker, corrections, rapport, soutenance.

## 12. Tests et critères de validation

Le projet est validé quand les 16 critères suivants sont satisfaits. Chaque agent a ses tests unitaires ; le workflow complet est testé sur au moins trois commerces de types différents.

| Réf. | Critère |
| --- | --- |
| CV01 | Un compte reste inutilisable tant que l’e-mail n’est pas confirmé ; un lien expiré ou déjà utilisé est refusé. |
| CV02 | Aucun mot de passe en clair en base, dans les journaux ou les e-mails. |
| CV03 | Un utilisateur n’accède à aucune donnée d’un autre compte. |
| CV04 | Avec les trois champs seuls, l’analyse aboutit sans autre saisie. |
| CV05 | L’adresse saisie est géolocalisée correctement. |
| CV06 | Geo-Zone et Competitor renvoient des lieux réels vérifiables sur la carte. |
| CV07 | Reputation et Trend citent leurs sources ; sans résultat, ils l’indiquent sans inventer. |
| CV08 | Calendar renvoie les bonnes dates des fêtes des 3 semaines suivantes. |
| CV09 | Instagram connecté : les statistiques affichées correspondent à celles de l’API. |
| CV10 | Audience Discovery propose une niche avec score et justification cohérente avec les données. |
| CV11 | Le planning contient 7 publications complètes, chacune avec code promo et justification. |
| CV12 | Les publications diffèrent selon Instagram et TikTok. |
| CV13 | La panne d’un service externe n’interrompt pas l’analyse et un message clair s’affiche. |
| CV14 | La saisie des codes promo et les nouvelles statistiques produisent un bilan et un planning ajusté. |
| CV15 | La révocation d’Instagram supprime les jetons et arrête la collecte. |
| CV16 | Une analyse complète dure moins de 3 minutes. |

## 13. Risques et contraintes

Le risque principal est la dépendance à des services gratuits ; chaque risque a une parade prévue dès la conception.

| Risque | Conséquence | Parade |
| --- | --- | --- |
| Quota LLM gratuit dépassé | Analyse bloquée | Cache des réponses, second fournisseur, Ollama en local |
| Serveurs Overpass publics surchargés | Zone et concurrents indisponibles | Cache de 30 jours, serveur alternatif, connecteur de démonstration |
| Peu de données OpenStreetMap dans un quartier | Zone mal décrite | Niche basée sur le type de service, le calendrier et les tendances ; l’application signale la limite |
| Nouveau commerce sans avis ni Instagram | Réputation et performances vides | Analyse menée sans ces données, message explicite |
| Accès Instagram limité au mode développement | Seuls les comptes testeurs se connectent | Suffisant pour le pilote ; validation Meta renvoyée aux évolutions |
| LLM qui invente des faits | Recommandations fausses | Chiffres calculés en Python, sources obligatoires, schémas JSON validés |
| Algorithmes des plateformes | Portée non garantie | Annoncé clairement ; mesure réelle par codes promo |
| Commerce partenaire indisponible | Pas de résultats réels | Deux commerces partenaires contactés dès la semaine 1 |
| Délai de 4 semaines | Fonctions inachevées | Fonctions de second rang identifiées (section 8.3) |

## 14. Livrables, perspectives et glossaire

### 14.1. Livrables

- Code source complet (frontend, backend, agents) avec instructions d’installation.
- Cahier des charges et document d’architecture.
- Diagrammes UML : cas d’utilisation, classes, séquence d’une analyse.
- Rapport technique avec les résultats mesurés chez le commerce partenaire.
- Présentation et démonstration pour la soutenance.

### 14.2. Perspectives d’évolution

- **Publicité ciblée** : l’agent prépare une campagne sponsorisée (zone, âge, centres d’intérêt, budget) que le commerçant valide ; création automatique via l’API publicitaire de Meta, démontrable sans frais avec un compte publicitaire sandbox.
- Publication automatique des posts, après validation de l’application par Meta.
- Connexion TikTok via son API officielle.
- Génération de visuels.
- Avis Google via l’API Google Places (compte de facturation requis).
- Version mobile et notifications.

### 14.3. Glossaire

| Terme | Définition |
| --- | --- |
| Agent | Module d’IA chargé d’une seule tâche, avec ses entrées et sorties définies |
| Orchestrateur | Agent qui coordonne les autres et rassemble leurs résultats |
| Niche | Groupe de clients ciblé, défini par un profil, un lieu et un moment |
| Algorithme | Système qui décide quels contenus Instagram ou TikTok montre à chaque utilisateur |
| OAuth | Autorisation d’accès accordée sans transmettre son mot de passe |
| Taux d’engagement | (likes + commentaires + partages) / vues × 100 |
| CTA | Appel à l’action : phrase qui invite à réagir ou à venir |
| Code promo | Code unique par publication qui mesure les clients venus grâce à elle |
| LLM | Grand modèle de langage qui comprend et génère du texte |
| Scraping | Extraction automatique de pages web, interdite par les réseaux sociaux |
