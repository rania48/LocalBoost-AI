# PROGRESS.md — Suivi de réalisation de LocalBoost AI

Dernière mise à jour : 2026-12-19

## Choix validés avec l'utilisateur
- Mode réel : codé, testé avec des réponses simulées tant que les domaines externes ne sont pas autorisés (option c). Décision réseau à revoir.
- Instagram : codé (OAuth lecture seule) et testé avec des réponses simulées. L'utilisateur fournira plus tard un compte Instagram professionnel de test (via application Meta en mode développement ; aucun mot de passe transmis à Claude).
- Rapport : mention explicite de l'usage de l'IA ; tableau des contributions des membres à remplir par le groupe.

## Environnement constaté
- PC : Windows 64 bits. Terminal accessible : VM Linux (Ubuntu 22.04, Python 3.10.12, Node 22.24, npm 10.9, Git 2.34, 2 Go RAM).
- Réseau de la session : PyPI et npm accessibles ; Nominatim, Overpass, Tavily, AlAdhan, Groq, Instagram bloqués.
- Les deux .docx de référence ne sont pas sur le PC : références = docs Claude (voir CLAUDE.md).

## Phases
| Phase | Contenu | Statut |
| --- | --- | --- |
| 0 | Structure, Git, CLAUDE.md, PROGRESS.md, .env.example | Terminée |
| 1 | Backend de base : modèles, sécurité, authentification | À faire |
| 2 | Connecteurs + LLM avec bascule + cache + mode démo | À faire |
| 3 | Les 9 agents | À faire |
| 4 | Graphe LangGraph + flux hebdomadaire | À faire |
| 5 | API complète + export PDF + Swagger | À faire |
| 6 | Frontend React (9 écrans) | À faire |
| 7 | Validation : 3 commerces, CV01–CV16, mesure des 3 minutes | À faire |
| 8 | Documentation et diagrammes UML | À faire |
| 9 | Rapport Word/PDF, PowerPoint, script, questions du jury | À faire |
| 10 | ZIP, réinstallation à blanc, tableau final | À faire |

## Fonctionnalités terminées
- (aucune pour l'instant)

## Tests exécutés et résultats
- (aucun pour l'instant)

## Erreurs rencontrées et corrections
- (aucune pour l'instant)

## Décisions techniques
1. Ajout de deux tables non prévues : EmailToken (liens à usage unique) et RefreshSession (jetons de rafraîchissement hachés) — nécessaires à BF01 et à la sécurité des sessions.
2. Agents Calendar, Geo-Zone, Competitor et Performance Analyst majoritairement déterministes (Python) pour limiter les appels LLM gratuits et tenir l'objectif de 3 minutes.
3. Export PDF avec police arabe + remise en forme droite-à-gauche pour les légendes en arabe.

## Prochaine tâche
Phase 1 : créer le backend FastAPI (config, base SQLAlchemy, 12 tables, Argon2id, JWT, rafraîchissement, verrouillage, AES-256-GCM, contrôle de propriété, audit, limitation de débit) et ses tests pytest.
