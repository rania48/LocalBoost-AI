"""Outils communs aux agents : prompts, appel LLM validé par Pydantic avec une nouvelle tentative."""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.connectors import llm
from app.connectors.base import ExternalServiceError, NotConfiguredError
from app.schemas.agents import Provenance

log = logging.getLogger("localboost.agents")
PROMPTS = Path(__file__).parent / "prompts"
T = TypeVar("T", bound=BaseModel)


class AgentError(Exception):
    """Erreur explicite d'un agent ; l'orchestrateur l'enregistre sans bloquer les autres branches."""

    def __init__(self, agent: str, message: str):
        super().__init__(f"{agent} : {message}")
        self.agent = agent
        self.message = message


class LLMUnavailable(Exception):
    """Aucun LLM utilisable : l'agent passe à sa méthode par règles (provenance indiquée)."""


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def provenance(source: str, demo: bool) -> Provenance:
    return Provenance(source=source, collected_at=now_iso(), demo=demo)


def load_prompt(name: str) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8")


async def llm_structured(agent: str, prompt_name: str, payload: object, schema: type[T], extra: dict | None = None,
                         repair=None) -> tuple[T, str]:
    """Appelle le LLM et valide la sortie. JSON ou schéma invalide : une nouvelle tentative, puis AgentError.

    Lève LLMUnavailable si aucun fournisseur n'est configuré ou joignable.
    """
    system = load_prompt(prompt_name)
    user = llm.wrap_data(payload)
    last_error = ""
    for attempt in range(2):
        prompt = user if attempt == 0 else (
            f"{user}\n\nTa réponse précédente était invalide ({last_error[:300]}). "
            "Corrige-la et renvoie uniquement le JSON conforme au format demandé.")
        try:
            res = await llm.complete_json(system, prompt)
        except NotConfiguredError as exc:
            raise LLMUnavailable(str(exc))
        except ExternalServiceError as exc:
            raise LLMUnavailable(exc.message)
        data = {**res.data, **(extra or {}), "generator": f"llm:{res.provider}"}
        if repair is not None:  # complète les champs manquants à partir d'un brouillon ; la méthode l'indique
            data = repair(data)
        try:
            return schema.model_validate(data), res.provider
        except ValidationError as exc:
            last_error = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:6])
            log.warning("%s : sortie LLM invalide (tentative %d) : %s", agent, attempt + 1, last_error)
    raise AgentError(agent, f"le LLM a renvoyé deux fois un JSON invalide ({last_error[:200]})")
