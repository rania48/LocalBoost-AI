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
| 1 | Backend de base : modèles, sécurité, authentification | Terminée |
| 2 | Connecteurs + LLM avec bascule + cache + mode démo | Terminée |
| 3 | Les 9 agents | Terminée |
| 4 | Graphe LangGraph + flux hebdomadaire | Terminée |
| 5 | API complète + export PDF + Swagger | Terminée |
| 6 | Frontend React (9 écrans) | Terminée |
| 7 | Validation : 3 commerces, CV01–CV16 | Terminée en mode démo (voir docs/VALIDATION.md) |
| 8 | Documentation et diagrammes UML | Terminée |
| 9 | Rapport Word/PDF, PowerPoint, script, questions du jury | Terminée |
| 10 | ZIP, réinstallation à blanc, tableau final | Terminée |

## Fonctionnalités terminées
BF01 à BF15 réalisés (statuts détaillés dans docs/VALIDATION.md).

## Fonctionnalités restantes / à vérifier en conditions réelles
- Mode réel avec les vrais services (renseigner les clés dans .env, autoriser le réseau) et mesure de la durée réelle (CV16).
- Connexion d'un vrai compte Instagram de test (CV09, CV15) ; adresse de redirection HTTPS.
- Expérimentation avec un commerce partenaire.

## Tests exécutés et résultats (19/12/2026)
- pytest : 78/78 réussis (resultats/pytest-junit.xml).
- Playwright : parcours complet réussi (resultats/playwright-results.json, captures/).
- Validation trois commerces (démo) : 3/3, ~0,54 s (resultats/validation_trois_commerces.md).

## Erreurs rencontrées et corrections
- Cookies de test non remplacés (jar httpx) → helper use_refresh dans les tests.
- Libellés de champs incluant l'aide (nom accessible incorrect) → Field relie label/aide par htmlFor/aria-describedby.
- Datalist dans Field (Children.only) → déplacée hors du champ.
- Navigateur Playwright non téléchargeable → utilisation de Google Chrome local (CHROME_PATH).
- Swagger dépendant d'un CDN → fichiers Swagger UI servis en local.
- Niches identiques quel que soit le secteur (mode règles) → matrice d'affinité secteur × profil.
- Textes répétitifs du générateur par règles → modèles par jour et vocabulaire par secteur.
- Compatibilité Python 3.10 (datetime.UTC) → timezone.utc.

## Décisions techniques
1. Ajout de deux tables non prévues : EmailToken (liens à usage unique) et RefreshSession (jetons de rafraîchissement hachés) — nécessaires à BF01 et à la sécurité des sessions.
2. Agents Calendar, Geo-Zone, Competitor et Performance Analyst majoritairement déterministes (Python) pour limiter les appels LLM gratuits et tenir l'objectif de 3 minutes.
3. Export PDF avec police arabe + remise en forme droite-à-gauche pour les légendes en arabe.

4. Agents Geo-Zone, Competitor, Calendar et Performance Analyst déterministes ; prompts = consignes documentées.
5. Repli par règles (signalé « generator: regles ») quand aucun LLM n'est joignable.
6. Boîte d'envoi de démonstration (/api/dev/outbox) active uniquement en développement + démo + sans SMTP.

## Prochaine tâche
Mode réel : renseigner GEMINI_API_KEY, TAVILY_API_KEY, OSM_USER_AGENT dans .env, passer LOCALBOOST_MODE=real, relancer scripts/validate_three_businesses.py et mettre à jour docs/VALIDATION.md.
