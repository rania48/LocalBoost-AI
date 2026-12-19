# Script oral — soutenance LocalBoost AI (15 minutes environ)

| Diapositive | Orateur | Durée | À dire |
| --- | --- | --- | --- |
| 1. Titre | Membre 1 | 0:30 | Présentation du groupe et du projet : une agence marketing automatique pour les petits commerces. |
| 2. Problème | Membre 1 | 1:00 | Trois difficultés : quelle clientèle viser, quoi publier et quand, comment savoir si ça marche. Lire la problématique. |
| 3. Solution | Membre 1 | 1:00 | Trois champs suffisent ; neuf agents ; deux niches ; sept publications ; mesure par codes promo. Préciser : on n'agit pas sur l'algorithme, on augmente les chances. |
| 4. Architecture | Membre 2 | 1:30 | Phrase-clé : React affiche, FastAPI traite, LangGraph coordonne, les connecteurs collectent, SQLite stocke. Insister : les agents ne touchent jamais une API directement. |
| 5. LangGraph | Membre 2 | 1:30 | Graphe exporté du code. Six collecteurs dans la même étape, réducteurs dans l'état partagé. Preuve mesurée du parallélisme. Résilience : un agent en échec n'arrête rien. |
| 6. Agents | Membre 3 | 1:30 | Quatre agents déterministes (calculs exacts, quota LLM préservé), cinq agents qui utilisent le LLM avec repli par règles. JSON validé par Pydantic, nouvelle tentative si invalide. |
| 7–9. Démonstration | Membre 4 | 4:00 | Démonstration en direct (voir Scenario_demonstration.md), sinon les captures. |
| 10. Sécurité | Membre 5 | 1:00 | Argon2id, lien unique 24 h, JWT 15 min, rotation des sessions, verrouillage, AES-256-GCM, 404 entre comptes, audit chaîné. |
| 11. Tests | Membre 5 | 1:00 | 78 tests réussis, parcours E2E, trois commerces, 11 tentatives d'accès croisé refusées. |
| 12. Validation honnête | Membre 6 | 1:00 | 9 critères validés, 7 partiellement : services réels testés avec réponses simulées, pas de compte Instagram réel, pas de commerce partenaire. |
| 13. Perspectives | Membre 6 | 0:30 | Validation réelle, campagnes sponsorisées validées par le commerçant, TikTok, mobile. Remerciements. |

La répartition des orateurs est une proposition : adaptez-la à ce que chacun a réellement réalisé.
