"""Agent 1 — Geo-Zone : décrit qui fréquente le quartier (lieux à 1 km, profils de passage).

Agent déterministe : comptages et pondérations calculés en Python (consignes : prompts/geo_zone.md).
"""
from __future__ import annotations

from app.agents.common import AgentError, provenance
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.schemas.agents import AudienceProfile, BusinessIn, Place, ZoneOut

AGENT = "Geo-Zone"

PROFILE_BY_CATEGORY = {
    "enseignement": "Étudiants et lycéens",
    "bureaux": "Employés de bureau",
    "hotels": "Touristes et voyageurs d'affaires",
    "tourisme": "Touristes et promeneurs",
    "sport": "Sportifs et jeunes actifs",
    "transport": "Navetteurs et passants",
    "sante": "Personnel et visiteurs des établissements de santé",
    "commerces": "Familles et clients des commerces voisins",
}


def proximity_weight(distance_m: int, radius: int = 1000) -> float:
    """1,0 au pied du commerce, 0,2 à la limite du rayon : un lieu proche pèse plus."""
    return round(max(0.2, 1 - 0.8 * min(distance_m, radius) / radius), 3)


def build_profiles(by_cat: dict[str, list[dict]]) -> list[AudienceProfile]:
    merged: dict[str, tuple[float, list[str]]] = {}
    for cat, places in by_cat.items():
        if not places:
            continue
        label = PROFILE_BY_CATEGORY.get(cat, cat)
        weight = sum(proximity_weight(p["distance_m"]) for p in places)
        names = [p["name"] for p in places if p.get("name")][:3]
        w0, ev0 = merged.get(label, (0.0, []))
        merged[label] = (w0 + weight, ev0 + [f"{len(places)} lieu(x) « {cat} »" + (f" dont {', '.join(names)}" if names else "")])
    total = sum(w for w, _ in merged.values()) or 1
    profiles = [AudienceProfile(label=label, weight=round(w / total, 3), evidence=" ; ".join(ev)) for label, (w, ev) in merged.items()]
    return sorted(profiles, key=lambda p: -p.weight)


async def run(business: BusinessIn) -> ZoneOut:
    if business.lat is None or business.lon is None:
        raise AgentError(AGENT, "commerce non géolocalisé")
    try:
        by_cat, source = await gateway.places_around(business.lat, business.lon, business.id or business.name, business.service_type)
    except ExternalServiceError as exc:
        raise AgentError(AGENT, exc.message)
    places = [Place(name=p.get("name") or "(sans nom)", category=cat, lat=p["lat"], lon=p["lon"], distance_m=p["distance_m"])
              for cat, ps in by_cat.items() for p in ps]
    return ZoneOut(counts={c: len(ps) for c, ps in by_cat.items()}, places=sorted(places, key=lambda p: p.distance_m)[:150],
                   profiles=build_profiles(by_cat), provenance=provenance(source, gateway.is_demo()))
