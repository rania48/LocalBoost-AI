# PROGRESS.md — Suivi de réalisation de LocalBoost AI

Dernière mise à jour : 2026-12-21

## Décisions validées avec l'utilisateur (21/12)
- Plan de réalisation v3.0 validé ; option B : tests sur le PC Windows du groupe (scripts lancés par double-clic depuis l'Explorateur).
- Sauvegarde complète avant nettoyage de l'historique Git (`Bureau\LocalBoost_AI_sauvegardes\`).
- Section administrateur ajoutée (acteur Administrateur du cahier des charges).
- LLM : architecture hybride **Groq principal, Gemini alternative, Ollama secours local** (`LLM_PROVIDER_ORDER=groq,gemini,ollama`).
- Ollama : `qwen2.5:3b` téléchargé (llama3 conservé, trop lent sur 8 Go : 0,23 jeton/s mesuré).
- Captures, rapport et ZIP finalisés seulement après les tests réels.

## Environnement constaté
- PC : Windows 11, Core i7-1165G7, 7,7 Go de RAM, sans GPU dédié ; Python 3.12.6 (Windows), Node 22.
- Réseau Windows : Nominatim, Overpass (souvent saturé le soir), AlAdhan et Ollama joignables.
- Clés absentes au 21/12 : Groq, Gemini, Tavily, Instagram (action humaine requise).

## Phases
| Phase | Contenu | Statut |
| --- | --- | --- |
| 1 | Sauvegarde, nettoyage Git, logs/, restructuration (tests/, conception/, documentation/) | Terminée |
| 2 | Backend : administration, collecte des résultats hebdomadaire, méthode et durée par agent, ordre LLM | Terminée |
| 3 | Frontend : cartes d'agents, régénération, comparaison, décision de niche, administration, carte IA | Terminée |
| 4 | Tests complémentaires (94 pytest, E2E 24 captures) | Terminée |
| 5 | Diagrammes : séquences Instagram et hebdomadaire, graphes exportés | Terminée |
| 6 | Tests réels Windows (Nominatim, Overpass, AlAdhan, Ollama, 3 commerces) | Terminée (Groq, Tavily, Instagram : clés absentes) |
| 7 | Captures réelles sur Windows (Playwright) | Terminée |
| 8 | Documentation, rapport, présentation | Terminée |
| 9 | ZIP, réinstallation à blanc, recherche de secrets | Terminée |

## Corrections issues des tests réels
- Overpass : backoff exponentiel, une requête partagée zone + concurrents, miroir supplémentaire, pré-collecte à l'enregistrement.
- LLM local : contexte 4096, génération bornée, mode allégé (accroche, légende, CTA, hashtags), complétion des champs oubliés.
- Hallucinations : offres, réductions, gratuités et paroles de clients inventées filtrées ; niches = publics observés (pas d'événement).
- Arabe : le modèle local 3B produit des fautes et des inventions → textes arabes relus par règles quand Ollama est seul (`OLLAMA_ARABIC`).
- Clés de `.env` prioritaires sur les variables Windows (une ancienne `GROQ_API_KEY` système provoquait une erreur 401).

## Reste à faire (action humaine)
- Créer les clés Groq et Tavily (gratuites), configurer l'application Meta et le compte Instagram testeur, puis relancer `validation_finale.bat`.
