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
Non, et nous ne le prétendons pas. Les tests réels ont porté sur le mode démonstration ; les services externes sont testés avec des réponses simulées conformes à leur documentation.

**Que se passe-t-il si un service tombe en panne ?**
L'agent concerné est marqué en échec avec un message clair ; les autres continuent ; aucune donnée fictive n'est affichée en mode réel (test `test_real_mode_total_outage_no_fake_data`).

**Comment protégez-vous les mots de passe et les données ?**
Argon2id, e-mails et jetons chiffrés en AES-256-GCM, JWT de 15 minutes, rotation des jetons de rafraîchissement avec détection de réutilisation, verrouillage après cinq échecs, contrôle de propriété (404), journal d'audit chaîné.

**Et l'injection de prompt ?**
Le contenu web est passé au LLM dans un bloc de données délimité qui ne peut pas être refermé depuis les données, avec une consigne de ne jamais suivre d'instruction qu'il contiendrait. Les URL citées par le LLM sont vérifiées contre les résultats réels.

**Pourquoi SQLite ?**
Suffisant pour un MVP mono-serveur ; SQLAlchemy permet de passer à PostgreSQL sans changer les modèles.

**Le projet est-il vraiment gratuit ?**
Oui : outils libres et offres gratuites (Gemini, Groq, Tavily 1 000 crédits/mois, OpenStreetMap, AlAdhan), Ollama en local en dernier recours, avec cache pour économiser les quotas.

**Quel a été le rôle de l'IA générative dans la réalisation ?**
Répondre selon la déclaration du rapport et la contribution réelle de chaque membre.
