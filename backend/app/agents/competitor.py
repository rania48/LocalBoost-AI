"""Agent 2 — Competitor : recense les concurrents proches, leur présence en ligne publique et les opportunités.

Agent déterministe : distances et taux calculés en Python à partir des balises publiques OpenStreetMap
(site web, Instagram, Facebook déclarés). Consignes : prompts/competitor.md.
"""
from __future__ import annotations

from app.agents.common import AgentError, provenance
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.connectors.osm import competitor_filters
from app.schemas.agents import BusinessIn, Competitor, CompetitorsOut

AGENT = "Competitor"


def opportunities(comps: list[Competitor], has_highlights: bool) -> list[str]:
    ops = []
    if not comps:
        ops.append("Aucun concurrent du même type recensé à moins de 1 km : mettre en avant l'exclusivité dans le quartier.")
        return ops
    within_300 = sum(c.distance_m <= 300 for c in comps)
    if within_300 >= 2:
        ops.append(f"{within_300} concurrents à moins de 300 m : se différencier par une offre signature visible dans chaque publication.")
    online = [c for c in comps if c.instagram or c.website or c.facebook]
    rate = len(online) / len(comps)
    if rate < 0.5:
        ops.append(f"Seulement {len(online)} concurrent(s) sur {len(comps)} affichent une présence en ligne : occuper Instagram et TikTok en premier.")
    if not any(c.instagram for c in comps):
        ops.append("Aucun concurrent ne déclare de compte Instagram dans OpenStreetMap : le terrain des réseaux sociaux est peu disputé.")
    if not has_highlights:
        ops.append("Préciser vos produits phares dans la fiche commerce permettra de mieux vous distinguer.")
    return ops


async def run(business: BusinessIn) -> CompetitorsOut:
    if business.lat is None or business.lon is None:
        raise AgentError(AGENT, "commerce non géolocalisé")
    supported = bool(competitor_filters(business.service_type)) or gateway.is_demo()
    try:
        raw, source = await gateway.competitors_around(business.lat, business.lon, business.service_type, business.id or business.name)
    except ExternalServiceError as exc:
        raise AgentError(AGENT, exc.message)
    own = business.name.strip().lower()
    comps = [Competitor(name=c.get("name") or "(sans nom)", lat=c["lat"], lon=c["lon"], distance_m=c["distance_m"],
                        website=c["tags"].get("website") or c["tags"].get("contact:website"),
                        instagram=c["tags"].get("contact:instagram"), facebook=c["tags"].get("contact:facebook"))
             for c in raw if (c.get("name") or "").strip().lower() != own][:40]
    rate = round(sum(bool(c.website or c.instagram or c.facebook) for c in comps) / len(comps), 2) if comps else None
    ops = opportunities(comps, bool(business.highlights.strip())) if supported else [
        "Type de service non reconnu pour la recherche de concurrents : précisez-le (ex. « restaurant », « salon de beauté »)."]
    return CompetitorsOut(supported=supported, count=len(comps), nearest_m=comps[0].distance_m if comps else None,
                          online_presence_rate=rate, competitors=comps, opportunities=ops,
                          provenance=provenance(source, gateway.is_demo()))
