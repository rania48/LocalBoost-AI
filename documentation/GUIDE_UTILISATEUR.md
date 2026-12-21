# Guide utilisateur — LocalBoost AI

LocalBoost AI aide un commerce local (restaurant, salon, salle de sport…) à toucher la bonne clientèle sur Instagram et TikTok, gratuitement. Vous donnez trois informations ; neuf agents analysent le quartier, la concurrence, la réputation, les occasions et les tendances, choisissent une niche et rédigent 7 publications avec un code promo chacune. Chaque semaine, vous comptez les clients venus avec un code et l'application ajuste la semaine suivante.

L'application ne publie rien à votre place, n'achète aucune publicité, ne demande jamais votre mot de passe Instagram et ne collecte aucune donnée personnelle de vos clients.

## 1. Créer un compte

1. **Accueil** → « Créer un compte ». Mot de passe de 12 caractères minimum.
2. Ouvrez le lien reçu par e-mail (valable 24 h, une seule fois). En mode démonstration sans serveur e-mail, le lien s'affiche dans la « boîte d'envoi de démonstration » sous le formulaire.
3. Connectez-vous. Après 5 échecs, le compte est verrouillé 15 minutes. « Mot de passe oublié » envoie un lien valable 30 minutes.

## 2. Décrire le commerce (3 champs suffisent)

Écran **Mon commerce** : nom, adresse ou quartier et ville, type de service. Le prix moyen et les produits phares sont facultatifs. L'adresse est géolocalisée automatiquement au lancement de l'analyse ; la position apparaît sur la carte du rapport.

## 3. Connecter Instagram (facultatif)

« Connecter Instagram » vous envoie sur Instagram : vous vous connectez vous-même et acceptez la lecture seule des statistiques. LocalBoost reçoit un jeton chiffré, jamais votre mot de passe. « Révoquer » (sur la fiche ou dans Paramètres) supprime les jetons et arrête la collecte. En mode démonstration (sans application Meta configurée), le bouton devient « Connecter un compte de démonstration » : le compte est simulé et signalé comme tel.

## 4. Lancer l'analyse

« Lancer l'analyse » (3 analyses par commerce et par jour). L'écran **Analyse en cours** montre une carte par agent : statut, barre de progression, **durée réelle**, **méthode utilisée** (LLM Ollama, Gemini, Groq, règles ou calcul) et résumé du résultat. Les six agents de collecte travaillent en parallèle ; si l'un échoue (service indisponible, clé absente), son message s'affiche et les autres continuent. Aucune donnée n'est inventée pour combler un manque.

## 5. Lire le rapport

- **Votre clientèle cible** : niche principale et secondaire, score indicatif (0–100), justification, preuves et méthode. « Modifier la niche » si vous connaissez mieux votre clientèle, puis « Régénérer le planning ».
- **Le quartier** : carte (Leaflet) des lieux à moins de 1 km et profils de passage.
- **Concurrents**, **Réputation**, **Occasions** (21 prochains jours, dates religieuses approximatives signalées), **Tendances**, **Performances Instagram**.
- Chaque bloc affiche sa **source** et sa **date de collecte** ; en mode démonstration, la mention « Données de démonstration » est visible.

## 6. Le planning de la semaine

7 publications (Instagram et TikTok) : jour et heure, format, idée, accroche, légende, hashtags locaux, tag de localisation, appel à l'action, **code promo unique**. « Script et justification » détaille chaque publication ; « Copier » prépare le texte à coller dans l'application ; « Exporter en PDF » produit le planning en français ou en arabe ; « Régénérer le planning » crée une nouvelle version (l'ancienne reste dans l'historique).

## 7. Saisir les résultats

Écran **Résultats** : pour chaque publication, le nombre de clients venus avec le code (compté en caisse), et si vous les connaissez les vues, likes, commentaires et partages. Les graphiques comparent les publications : clients, taux d'engagement (calculé seulement si les vues sont connues et supérieures à zéro) et score.

## 8. Bilan hebdomadaire

« Obtenir le bilan » : collecte des résultats (et des statistiques Instagram si le compte est connecté), score de chaque publication (clients × 10 + taux d'engagement), meilleures et moins bonnes publications, recommandations et consignes. Un planning ajusté est généré automatiquement. Vous pouvez ensuite **valider** ou **réviser** la niche principale, puis « Générer le planning suivant ».

## 9. Paramètres

- Changer le mot de passe (les autres sessions sont fermées).
- **Sessions actives** : voir et fermer les sessions ouvertes sur d'autres navigateurs.
- **Intelligence artificielle et sources** : fournisseur principal, ordre de secours, recherche web, mode.
- Comptes Instagram connectés et révocation.
- Supprimer définitivement le compte et toutes ses données.

## 10. Administration (rôle administrateur)

Section visible seulement pour un administrateur : liste de comptes **anonymisés** (aucun e-mail, aucun contenu), suspension et réactivation (la suspension ferme immédiatement les sessions), alertes de sécurité (échecs de connexion, verrouillages, réutilisation de jeton) et vérification de l'intégrité du journal d'audit.
