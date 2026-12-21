# Guide de compréhension du code

## Suivre une analyse dans le code
1. `frontend/src/pages/Business.jsx` → bouton « Lancer l'analyse » → `api.startAnalysis` (`frontend/src/services/api.js`).
2. `backend/app/api/routes.py` → `start_analysis` : contrôle de propriété (`api/deps.py`), limite de 3 analyses par jour, création de `Analysis`, tâche de fond.
3. `backend/app/services/analysis.py` → `execute_analysis` : appelle `graph.run_analysis` et enregistre progression, résultats, niches et planning.
4. `backend/app/graph.py` : graphe LangGraph. Le décorateur `node` enregistre statut, horaires et erreurs de chaque agent.
5. `backend/app/agents/*.py` : un agent = une fonction `run(...)` asynchrone qui renvoie un objet Pydantic (`app/schemas/agents.py`).
6. `backend/app/connectors/gateway.py` : point d'entrée unique vers les services ; choisit réel (`osm.py`, `web.py`, `instagram.py`) ou démo (`demo.py`).
7. `frontend/src/pages/AnalysisRun.jsx` interroge `GET /api/analyses/{id}` chaque seconde ; `Report.jsx` affiche le résultat.

## Points clés
- `agents/common.py` → `llm_structured` : appel LLM, validation Pydantic, nouvelle tentative, `LLMUnavailable` → méthode par règles.
- `connectors/llm.py` : bascule Gemini → Groq → Ollama ; `wrap_data` délimite les données non fiables.
- `security/__init__.py` : Argon2id, AES-256-GCM, JWT, jetons opaques hachés, limiteur de débit.
- `api/auth.py` : inscription, confirmation, connexion, rotation des sessions, suppression du compte.
- `services/audit.py` : journal chaîné par hash et vérification.
- `services/pdf.py` : export PDF avec police DejaVu et mise en forme droite-à-gauche de l'arabe.

## Ajouter un agent
Créer `app/agents/mon_agent.py` (fonction `run`), son schéma de sortie dans `schemas/agents.py`, son prompt dans `agents/prompts/`, un nœud dans `graph.py` (`@node(...)`, `add_node`, arêtes), puis ses tests dans `backend/tests/`.
