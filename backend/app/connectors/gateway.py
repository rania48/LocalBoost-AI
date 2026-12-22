"""Passerelle unique entre les agents et les connecteurs : choisit le mode réel ou démonstration.

Règle : en mode réel, une panne lève ExternalServiceError (l'agent la signale) ; jamais de bascule silencieuse
vers des données fictives. En mode démo, toutes les données portent demo=True.
"""
from __future__ import annotations

import asyncio
from datetime import date, timedelta

from hijridate import Gregorian

from app.config import get_settings
from app.connectors import demo, instagram, osm, web
from app.connectors.base import ExternalServiceError


def is_demo() -> bool:
    return get_settings().is_demo


async def geocode(address: str, city: str) -> dict:
    if is_demo():
        return demo.geocode(address, city)
    return await osm.geocode(address, city)


async def places_around(lat: float, lon: float, seed: str, service_type: str = "") -> tuple[dict, str]:
    if is_demo():
        return demo.places_around(lat, lon, seed), demo.DEMO_SOURCE
    return await osm.places_around(lat, lon, service_type=service_type), "OpenStreetMap (Overpass API)"


async def competitors_around(lat: float, lon: float, service_type: str, seed: str) -> tuple[list[dict], str]:
    if is_demo():
        return demo.competitors_around(lat, lon, service_type, seed), demo.DEMO_SOURCE
    return await osm.competitors_around(lat, lon, service_type), "OpenStreetMap (Overpass API)"


async def web_search(query: str, *, kind: str, purpose: str, max_results: int = 5) -> tuple[list[dict], str]:
    if is_demo():
        return demo.web_search(query, kind, purpose), demo.DEMO_SOURCE
    return await web.tavily_search(query, max_results), "Tavily (recherche web)"


def _local_hijri(start: date, days: int) -> list[dict]:
    out = []
    for i in range(days):
        d = start + timedelta(days=i)
        h = Gregorian(d.year, d.month, d.day).to_hijri()
        out.append({"gregorian": d.isoformat(), "hijri_day": h.day, "hijri_month": h.month, "hijri_year": h.year, "holidays": []})
    return out


async def hijri_days(start: date, days: int) -> tuple[list[dict], str]:
    """Dates hégiriennes de la période. Mode réel : AlAdhan ; si indisponible, calcul local Umm al-Qura (données réelles
    calculées, pas fictives) avec la provenance indiquée."""
    if is_demo():
        return _local_hijri(start, days), "Calcul local Umm al-Qura (bibliothèque hijridate)"
    end = start + timedelta(days=days - 1)
    months = sorted({(start.year, start.month), (end.year, end.month)})
    try:
        chunks = await asyncio.gather(*(web.hijri_month(y, m) for y, m in months))
        wanted = {(start + timedelta(days=i)).isoformat() for i in range(days)}
        rows = [d for chunk in chunks for d in chunk if d["gregorian"] in wanted]
        if len(rows) == days:
            return sorted(rows, key=lambda d: d["gregorian"]), "AlAdhan API (Umm al-Qura)"
        raise ExternalServiceError("AlAdhan", "calendrier incomplet")
    except ExternalServiceError:
        return _local_hijri(start, days), "Calcul local Umm al-Qura (AlAdhan indisponible)"


async def instagram_stats(access_token: str | None, ig_user_id: str | None, seed: str, account_is_demo: bool) -> dict:
    """Publications + statistiques + démographie agrégée. Démo : données fictives marquées."""
    if is_demo() or account_is_demo:
        return demo.instagram_stats(seed)
    if not access_token:
        raise ExternalServiceError("Instagram", "aucun jeton")
    profile = await instagram.get_profile(access_token)
    media = await instagram.get_media(access_token)
    insights = await asyncio.gather(*(instagram.get_media_insights(access_token, m["id"]) for m in media))
    for m, ins in zip(media, insights):
        m["insights"] = {"views": ins.get("views"), "likes": ins.get("likes", m.get("like_count")),
                         "comments": ins.get("comments", m.get("comments_count")), "shares": ins.get("shares")}
    uid = ig_user_id or str(profile.get("user_id", ""))
    age, city = await asyncio.gather(instagram.get_follower_demographics(access_token, uid, "age"),
                                     instagram.get_follower_demographics(access_token, uid, "city"))
    return {"profile": profile, "media": media, "demographics": {"age": age, "city": city}, "demo": False}


async def prefetch_area(lat: float, lon: float, service_type: str) -> None:
    """Pré-collecte OpenStreetMap dès l'enregistrement de la fiche (mode réel) : l'analyse trouvera la zone en cache."""
    if not is_demo():
        await osm.competitors_around(lat, lon, service_type) if osm.competitor_filters(service_type) \
            else await osm.places_around(lat, lon, service_type=service_type)
