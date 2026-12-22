# Script oral — soutenance LocalBoost AI (environ 17 minutes)

| Diapositive | Orateur | Durée | À dire |
| --- | --- | --- | --- |
| 1. Titre | Membre 1 | 0:30 | Présentation du groupe et du projet : une agence marketing automatique pour les petits commerces. |
| 2. Problème | Membre 1 | 1:00 | Trois difficultés : quelle clientèle viser, quoi publier et quand, comment savoir si ça marche. Lire la problématique. |
| 3. Solution | Membre 1 | 1:00 | Trois champs suffisent ; neuf agents ; deux niches ; sept publications ; mesure par codes promo. On n'agit pas sur l'algorithme : on augmente les chances. |
| 4. Architecture | Membre 2 | 1:00 | React affiche, FastAPI traite, LangGraph coordonne, les connecteurs collectent, SQLite stocke. Les agents ne touchent jamais une API directement. |
| 5. Graphe LangGraph | Membre 2 | 1:00 | Graphe exporté du code. Six collecteurs dans la même étape ; parallélisme mesuré ; un agent en échec n'arrête rien. |
| 6. Pourquoi LangGraph | Membre 2 | 1:00 | Parallélisme natif, état partagé avec réducteurs, graphes exportables, arêtes conditionnelles ; alternatives écartées. |
| 7. Les neuf agents | Membre 3 | 1:30 | Expliquer chaque agent en une phrase simple (texte de la diapositive). Les chiffres sont calculés en Python, jamais par le LLM. |
| 8. LLM et méthode visible | Membre 3 | 1:00 | Ordre configurable (Groq principal, Gemini alternative, Ollama local de secours), JSON validé par Pydantic, repli sur règles ; la méthode réellement utilisée s'affiche sur chaque agent. |
| 9–11. Démonstration | Membre 4 | 4:00 | Démonstration en direct (Scenario_demonstration.md), sinon les captures. |
| 12. Sécurité | Membre 5 | 1:00 | Argon2id, lien unique 24 h, JWT 15 min, rotation des sessions, verrouillage, AES-256-GCM, 404 entre comptes, audit chaîné, administration sans données personnelles. |
| 13. Tests | Membre 5 | 1:00 | Tests pytest, parcours E2E avec 24 captures, trois commerces, tests réels lancés sous Windows : lire les chiffres de la diapositive. |
| 14. Validation honnête | Membre 6 | 1:00 | Critères validés et partiellement validés : dire exactement ce qui a été vérifié en réel et ce qui ne l'a pas été. |
| 15. Perspectives | Membre 6 | 0:30 | Commerce partenaire, campagnes sponsorisées validées par le commerçant, TikTok, mobile. Remerciements. |

La répartition des orateurs est une proposition : adaptez-la à ce que chacun a réellement réalisé.
