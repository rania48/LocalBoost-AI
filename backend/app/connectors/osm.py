"""Connecteurs OpenStreetMap : Nominatim (géocodage) et Overpass (lieux et concurrents).

Politiques d'usage respectées : User-Agent identifiant l'application, 1 requête/seconde au maximum
pour Nominatim, résultats mis en cache (30 jours pour la zone), requêtes Overpass limitées en taille.
"""
from __future__ import annotations

import asyncio
import logging
import re
import math
import time

from app.config import get_settings
from app.connectors.base import ExternalServiceError, cache_get, cache_key, cache_set, request_json

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
OVERPASS_URLS = ["https://overpass-api.de/api/interpreter", "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
                 "https://overpass.private.coffee/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
# Le serveur public principal demande des nouvelles tentatives espacées (backoff exponentiel) quand il est saturé, et
# une seule requête à la fois par client : les agents Geo-Zone et Competitor passent donc l'un après l'autre.
_overpass_lock = asyncio.Lock()
_area_lock = asyncio.Lock()

log = logging.getLogger(__name__)
_nominatim_lock = asyncio.Lock()
_last_nominatim = 0.0

# Catégories de lieux recherchées autour du commerce (filtres OSM)
PLACE_CATEGORIES: dict[str, list[str]] = {
    "enseignement": ['nwr["amenity"~"^(university|college|school)$"]'],
    "bureaux": ['nwr["office"]', 'nwr["amenity"~"^(bank|townhall|courthouse)$"]'],
    "hotels": ['nwr["tourism"~"^(hotel|hostel|guest_house)$"]'],
    "sport": ['nwr["leisure"~"^(fitness_centre|sports_centre|stadium)$"]'],
    "transport": ['nwr["railway"="station"]', 'nwr["amenity"="bus_station"]', 'nwr["railway"="tram_stop"]'],
    "tourisme": ['nwr["tourism"~"^(attraction|museum|viewpoint|gallery)$"]', 'nwr["historic"]'],
    "sante": ['nwr["amenity"~"^(hospital|clinic)$"]'],
    "commerces": ['nwr["shop"="mall"]', 'nwr["amenity"="marketplace"]'],
}

# Type de service saisi -> filtres OSM des concurrents
SERVICE_FILTERS: list[tuple[tuple[str, ...], list[str]]] = [
    (("café", "cafe", "coffee", "salon de thé"), ['nwr["amenity"="cafe"]']),
    (("restaurant", "snack", "fast", "pizzeria", "traiteur", "tajine"), ['nwr["amenity"~"^(restaurant|fast_food)$"]']),
    (("boulangerie", "pâtisserie", "patisserie"), ['nwr["shop"~"^(bakery|pastry)$"]']),
    (("salon de beauté", "beauté", "beaute", "esthétique", "spa", "onglerie"), ['nwr["shop"~"^(beauty|cosmetics)$"]', 'nwr["leisure"="spa"]']),
    (("coiffure", "coiffeur", "barbier", "barber"), ['nwr["shop"="hairdresser"]']),
    (("salle de sport", "fitness", "gym", "musculation", "crossfit"), ['nwr["leisure"~"^(fitness_centre|sports_centre)$"]']),
    (("vêtements", "vetements", "boutique", "mode", "prêt-à-porter"), ['nwr["shop"~"^(clothes|boutique|shoes)$"]']),
    (("pharmacie",), ['nwr["amenity"="pharmacy"]']),
    (("épicerie", "epicerie", "supérette", "superette"), ['nwr["shop"~"^(convenience|supermarket|greengrocer)$"]']),
]


def competitor_filters(service_type: str) -> list[str]:
    s = service_type.lower()
    for keywords, filters in SERVICE_FILTERS:
        if any(k in s for k in keywords):
            return filters
    return []


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance en mètres entre deux points GPS (calcul Python, pas de LLM)."""
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


async def geocode(address: str, city: str = "") -> dict:
    """Retourne {lat, lon, display_name, source}. Lève ExternalServiceError si introuvable."""
    global _last_nominatim
    query = ", ".join(p for p in (address, city, "Maroc") if p)
    key = cache_key("nominatim", query.lower())
    if (hit := cache_get(key)) is not None:
        return hit
    async with _nominatim_lock:
        wait = 1.05 - (time.monotonic() - _last_nominatim)
        if wait > 0:
            await asyncio.sleep(wait)
        _last_nominatim = time.monotonic()
        data = await request_json("Nominatim", "GET", NOMINATIM_URL,
                                  params={"q": query, "format": "jsonv2", "limit": 1, "countrycodes": "ma", "addressdetails": 1},
                                  headers={"User-Agent": get_settings().osm_user_agent, "Accept-Language": "fr"})
    if not data:
        raise ExternalServiceError("Nominatim", f"adresse introuvable : « {query} »")
    top = data[0]
    result = {"lat": float(top["lat"]), "lon": float(top["lon"]), "display_name": top.get("display_name", query),
              "source": "OpenStreetMap Nominatim"}
    cache_set(key, "nominatim", result, get_settings().cache_zone_days)
    return result


def _overpass_query(lat: float, lon: float, radius: int, filters: list[str]) -> str:
    body = "".join(f"{f}(around:{radius},{lat:.6f},{lon:.6f});" for f in filters)
    return f"[out:json][timeout:40];({body});out center tags 800;"


def _parse_elements(elements: list[dict], lat: float, lon: float, keep_all_tags: bool = False) -> list[dict]:
    seen, out = set(), []
    for el in elements:
        tags = el.get("tags", {})
        plat = el.get("lat") or (el.get("center") or {}).get("lat")
        plon = el.get("lon") or (el.get("center") or {}).get("lon")
        if plat is None or plon is None:
            continue
        name = tags.get("name:fr") or tags.get("name") or ""
        uid = (el.get("type"), el.get("id"))
        if uid in seen:
            continue
        seen.add(uid)
        out.append({
            "osm_id": f"{el.get('type')}/{el.get('id')}", "name": name, "lat": plat, "lon": plon,
            "distance_m": round(haversine_m(lat, lon, plat, plon)),
            "tags": {k: tags[k] for k in ("amenity", "shop", "office", "tourism", "leisure", "railway", "historic",
                                          "website", "contact:website", "contact:instagram", "contact:facebook",
                                          "opening_hours", "cuisine") if k in tags},
            **({"_all_tags": tags} if keep_all_tags else {}),
        })
    return sorted(out, key=lambda p: p["distance_m"])


async def _overpass(query: str) -> list[dict]:
    last: ExternalServiceError | None = None
    async with _overpass_lock:
        for i, url in enumerate(OVERPASS_URLS):  # serveur alternatif si le serveur principal reste saturé
            try:
                data = await request_json("Overpass", "POST", url, data={"data": query}, retries=4 if i == 0 else 1,
                                          backoff=2.0, headers={"User-Agent": get_settings().osm_user_agent}, timeout=40)
                if "elements" not in data:
                    raise ExternalServiceError("Overpass", (data.get("remark") or "réponse sans données")[:120])
                return data["elements"]
            except ExternalServiceError as exc:
                log.warning("Overpass %s : %s", url, exc.message)
                last = last if (last and i > 0) else exc  # on garde l'erreur du serveur principal, la plus parlante
    raise ExternalServiceError("Overpass", f"serveurs indisponibles ou saturés (principal : {last.message if last else 'sans réponse'})")


_FILTER_RE = re.compile(r'\["([^"]+)"(?:(=|~)"([^"]+)")?\]')


def _matches(tags: dict, flt: str) -> bool:
    """Vrai si les tags OSM satisfont un filtre Overpass simple (« ["k"] », « ["k"="v"] », « ["k"~"regex"] »)."""
    for key, op, val in _FILTER_RE.findall(flt):
        if key not in tags:
            return False
        if op == "=" and tags[key] != val:
            return False
        if op == "~" and not re.search(val, tags[key]):
            return False
    return True


async def _area(lat: float, lon: float, radius: int, service_type: str) -> dict:
    """UNE seule requête Overpass pour la zone et les concurrents (le serveur public limite les requêtes par client)."""
    comp_filters = competitor_filters(service_type)
    key = cache_key("overpass-area", round(lat, 4), round(lon, 4), radius, comp_filters)
    async with _area_lock:  # le second agent attend le premier puis lit le cache
        if (hit := cache_get(key)) is not None:
            return hit
        zone_filters = [f for fs in PLACE_CATEGORIES.values() for f in fs]
        elements = await _overpass(_overpass_query(lat, lon, radius, zone_filters + comp_filters))
        places = _parse_elements(elements, lat, lon, keep_all_tags=True)
        by_cat: dict[str, list[dict]] = {c: [] for c in PLACE_CATEGORIES}
        competitors = []
        for p in places:
            tags = p.pop("_all_tags")
            if any(_matches(tags, f) for f in comp_filters):
                competitors.append(p)
            if any(_matches(tags, f) for f in zone_filters):
                by_cat[_categorize(p["tags"])].append(p)
        result = {"zone": by_cat, "competitors": competitors}
        cache_set(key, "overpass", result, get_settings().cache_zone_days)
        return result


async def places_around(lat: float, lon: float, radius: int = 1000, service_type: str = "") -> dict[str, list[dict]]:
    return (await _area(lat, lon, radius, service_type))["zone"]


def _categorize(tags: dict) -> str:
    if tags.get("amenity") in ("university", "college", "school"):
        return "enseignement"
    if "office" in tags or tags.get("amenity") in ("bank", "townhall", "courthouse"):
        return "bureaux"
    if tags.get("tourism") in ("hotel", "hostel", "guest_house"):
        return "hotels"
    if tags.get("leisure") in ("fitness_centre", "sports_centre", "stadium"):
        return "sport"
    if tags.get("railway") in ("station", "tram_stop") or tags.get("amenity") == "bus_station":
        return "transport"
    if tags.get("tourism") in ("attraction", "museum", "viewpoint", "gallery") or "historic" in tags:
        return "tourisme"
    if tags.get("amenity") in ("hospital", "clinic"):
        return "sante"
    return "commerces"


async def competitors_around(lat: float, lon: float, service_type: str, radius: int = 1000) -> list[dict]:
    if not competitor_filters(service_type):
        return []
    return (await _area(lat, lon, radius, service_type))["competitors"]
