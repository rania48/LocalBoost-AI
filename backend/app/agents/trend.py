"""Agent 5 — Trend : tendances du secteur dans la ville (Tavily), avec source et date."""
from __future__ import annotations

import asyncio

from app.agents.common import AgentError, LLMUnavailable, llm_structured, provenance
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.connectors.demo import business_kind
from app.schemas.agents import BusinessIn, SourceRef, Trend, TrendsOut

AGENT = "Trend"


def queries(business: BusinessIn) -> list[str]:
    city = business.city or "Maroc"
    return [f"tendances {business.service_type} {city} Instagram TikTok", f"{business.service_type} Maroc tendances réseaux sociaux"]


async def run(business: BusinessIn) -> TrendsOut:
    kind = business_kind(business.service_type)
    try:
        batches = await asyncio.gather(*(gateway.web_search(q, kind=kind, purpose="trends", max_results=5) for q in queries(business)))
    except ExternalServiceError as exc:
        raise AgentError(AGENT, exc.message)
    source = batches[0][1]
    seen, results = set(), []
    for batch, _ in batches:
        for r in batch:
            if r["url"] not in seen:
                seen.add(r["url"])
                results.append(r)
    prov = provenance(source, gateway.is_demo())
    sources = [SourceRef(title=r["title"] or r["url"], url=r["url"], published_date=r.get("published_date")) for r in results]
    if not results:
        return TrendsOut(found=False, generator="regles", provenance=prov)
    payload = {"secteur": business.service_type, "ville": business.city, "resultats": [
        {"url": r["url"], "titre": r["title"], "extrait": r["content"], "date": r.get("published_date")} for r in results]}
    try:
        out, _ = await llm_structured(AGENT, "trend", payload, TrendsOut,
                                      extra={"found": True, "sources": [s.model_dump() for s in sources], "provenance": prov.model_dump()})
        out.trends = [t for t in out.trends if t.source_url in seen][:6]
        if out.trends:
            return out
    except LLMUnavailable:
        pass
    # Sans LLM : les titres des résultats réels servent de tendances (aucune donnée inventée)
    trends = [Trend(title=r["title"][:200] or "Tendance", description=r["content"][:400], source_url=r["url"]) for r in results[:6]]
    return TrendsOut(found=True, trends=trends, sources=sources, generator="regles", provenance=prov)
