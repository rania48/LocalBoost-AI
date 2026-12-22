# Questions possibles du jury et éléments de réponse

**Pourquoi une architecture multi-agents plutôt qu'un seul appel à un LLM ?**
Chaque agent a une responsabilité, un contrat d'entrée/sortie validé et des tests. On peut exécuter la collecte en parallèle, isoler les pannes (un agent en échec n'arrête pas les autres) et réserver le LLM aux tâches d'interprétation et de rédaction.

**Pourquoi LangGraph ?**
Il décrit le flux comme un graphe d'état : branches parallèles, fusion des résultats par réducteurs, graphe hebdomadaire séparé. Le graphe est exportable et montré tel quel (diapositive 5).

**Quatre agents n'utilisent pas le LLM : est-ce encore de l'IA ?**
C'est un choix : les distances, comptages, dates et taux d'engagement doivent être exacts. Un LLM peut se tromper sur des chiffres. Le LLM sert là où il apporte de la valeur : synthèse des avis, tendances, choix de niche, rédaction.

**Pouvez-vous garantir que les publications atteignent la niche ?**
Non. Seul l'algorithme de la plateforme décide de la diffusion gratuite. Nous optimisons les signaux (localisation, hashtags locaux, mots-clés, horaire, format). La diffusion garantie à une cible passe par la publicité payante, prévue en perspective.

**Comment mesurez-vous l'efficacité ?**
Par un code promo unique par publication, que le client présente en caisse. Le score combine les clients venus et l'engagement.

**Avez-vous testé avec un vrai commerce et un vrai compte Instagram ?**
Pas avec un commerce partenaire ni avec un compte Instagram : nous ne le prétendons pas. Nous avons en revanche exécuté de vrais tests sur le PC Windows du groupe : géocodage Nominatim, lieux et concurrents OpenStreetMap (Overpass), calendrier hégirien AlAdhan et LLM local Ollama (qwen2.5:3b), avec l'analyse complète en mode réel de trois commerces fictifs situés dans de vraies villes (Casablanca, Rabat, Marrakech). Groq, Gemini, Tavily et Instagram sont codés et testés avec des réponses simulées (Respx) ; leur test réel attend les clés du groupe. Les résultats bruts sont dans `resultats/`.

**Que se passe-t-il si un service tombe en panne ?**
L'agent concerné est marqué en échec avec un message clair ; les autres continuent ; aucune donnée fictive n'est affichée en mode réel (test `test_real_mode_total_outage_no_fake_data`).

**Comment protégez-vous les mots de passe et les données ?**
Argon2id, e-mails et jetons chiffrés en AES-256-GCM, JWT de 15 minutes, rotation des jetons de rafraîchissement avec détection de réutilisation, verrouillage après cinq échecs, contrôle de propriété (404), journal d'audit chaîné.

**Et l'injection de prompt ?**
Le contenu web est passé au LLM dans un bloc de données délimité qui ne peut pas être refermé depuis les données, avec une consigne de ne jamais suivre d'instruction qu'il contiendrait. Les URL citées par le LLM sont vérifiées contre les résultats réels.

**Pourquoi SQLite ?**
Suffisant pour un MVP mono-serveur ; SQLAlchemy permet de passer à PostgreSQL sans changer les modèles.

**Le projet est-il vraiment gratuit ?**
Oui : outils libres et offres gratuites (Gemini, Groq, Tavily 1 000 crédits/mois, OpenStreetMap, AlAdhan) et Ollama en local, avec un cache pour économiser les quotas. L'ordre des LLM est configurable ; sans LLM, les agents utilisent leurs règles et l'affichent.

**Quel a été le rôle de l'IA générative dans la réalisation ?**
Répondre selon la déclaration du rapport et la contribution réelle de chaque membre.

**Pourquoi Groq en principal et Ollama en secours ?**
Nos mesures sur un PC de 8 Go sans GPU : llama3 produit 0,23 jeton/s (inutilisable), qwen2.5:3b environ 12 jetons/s, soit 40 à 140 s par agent. Groq (gratuit, hébergé) est bien plus rapide ; Gemini sert d'alternative et Ollama de secours local sans quota ni envoi de données. L'ordre est configurable (`LLM_PROVIDER_ORDER`) et la méthode réellement utilisée s'affiche sur chaque agent.

**Pourquoi l'arabe passe par des règles avec le modèle local ?**
Le modèle 3B produisait des fautes et des promesses inventées en arabe ; le filtre les rejetait. Quand Ollama est seul, les textes arabes viennent de modèles rédigés et relus (option `OLLAMA_ARABIC=regles`), et l'écran l'indique. Avec Groq ou Gemini, le LLM rédige l'arabe.

**Comment savoir si un texte vient du LLM ou des règles ?**
La méthode est enregistrée et affichée sur chaque carte d'agent, chaque niche, chaque planning et dans le bilan (LLM Ollama, Gemini, Groq, règles ou calcul).

**Que voit l'administrateur ?**
Des comptes anonymisés (alias), leur statut, leurs compteurs, les alertes de sécurité et l'intégrité du journal d'audit ; jamais d'e-mail ni de contenu. Il peut suspendre un compte : les sessions sont fermées immédiatement.

**Comment évitez-vous la division par zéro dans le taux d'engagement ?**
Le taux n'est calculé que si les vues sont connues et strictement positives ; sinon il reste absent, jamais remplacé par 0, et seule la part « clients » compte dans le score.
