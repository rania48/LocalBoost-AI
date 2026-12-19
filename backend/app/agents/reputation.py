"""Agent 3 — Reputation : avis et mentions publics du commerce (Tavily), points forts et faibles sourcés.

Si aucun résultat ne mentionne le commerce, l'agent le dit (found=False) sans rien inventer.
Chaque point doit citer une URL présente dans les résultats ; les autres sont rejetés.
"""
from __future__ import annotations

from app.agents.common import AgentError, LLMUnavailable, llm_structured, provenance
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.connectors.demo import business_kind
from app.schemas.agents import BusinessIn, ReputationOut, SourceRef

AGENT = "Reputation"


def _mentions(business: BusinessIn, results: list[dict]) -> list[dict]:
    """Garde les résultats qui citent vraiment le commerce (filtre Python, pas LLM)."""
    if gateway.is_demo():
        return results
    words = [w for w in business.name.lower().split() if len(w) > 2]
    return [r for r in results if words and all(w in (r["title"] + " " + r["content"]).lower() for w in words)]


async def run(business: BusinessIn) -> ReputationOut:
    city = business.city or ""
    query = f"\"{business.name}\" {city} avis"
    try:
        results, source = await gateway.web_search(query, kind=business_kind(business.service_type), purpose="reputation")
    except ExternalServiceError as exc:
        raise AgentError(AGENT, exc.message)
    prov = provenance(source, gateway.is_demo())
    relevant = _mentions(business, results)
    sources = [SourceRef(title=r["title"] or r["url"], url=r["url"], published_date=r.get("published_date")) for r in relevant]
    if not relevant:
        return ReputationOut(found=False, summary="Aucun avis ni mention publique de ce commerce n'a été trouvé.",
                             generator="regles", provenance=prov)
    payload = {"commerce": business.name, "ville": city, "resultats": [
        {"url": r["url"], "titre": r["title"], "extrait": r["content"], "date": r.get("published_date")} for r in relevant]}
    try:
        out, _ = await llm_structured(AGENT, "reputation", payload, ReputationOut,
                                      extra={"found": True, "sources": [s.model_dump() for s in sources], "provenance": prov.model_dump()})
    except LLMUnavailable:
        return ReputationOut(found=True, summary=f"{len(relevant)} mention(s) publique(s) trouvée(s). Analyse automatique "
                             "des points forts indisponible (aucun LLM joignable) : consultez les sources.",
                             sources=sources, generator="regles", provenance=prov)
    urls = {s.url for s in sources}
    out.strengths = [p for p in out.strengths if p.source_url in urls][:5]
    out.weaknesses = [p for p in out.weaknesses if p.source_url in urls][:5]
    return out
