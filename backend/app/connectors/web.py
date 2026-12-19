"""Connecteurs Tavily (recherche web) et AlAdhan (calendrier hégirien)."""
from __future__ import annotations

from datetime import date

from app.config import get_settings
from app.connectors.base import ExternalServiceError, NotConfiguredError, cache_get, cache_key, cache_set, request_json

TAVILY_URL = "https://api.tavily.com/search"
ALADHAN_URL = "https://api.aladhan.com/v1/gToHCalendar/{month}/{year}"


async def tavily_search(query: str, max_results: int = 5) -> list[dict]:
    """Recherche web : [{title, url, content, published_date}]. Cache 7 jours, 1 crédit par recherche simple."""
    s = get_settings()
    if not s.tavily_api_key:
        raise NotConfiguredError("Tavily", "clé TAVILY_API_KEY absente")
    key = cache_key("tavily", query.lower(), max_results)
    if (hit := cache_get(key)) is not None:
        return hit
    data = await request_json("Tavily", "POST", TAVILY_URL,
                              headers={"Authorization": f"Bearer {s.tavily_api_key}"},
                              json={"query": query, "max_results": max_results, "search_depth": "basic",
                                    "include_answer": False})
    results = [{"title": r.get("title", ""), "url": r.get("url", ""), "content": (r.get("content") or "")[:1200],
                "published_date": r.get("published_date")} for r in data.get("results", []) if r.get("url")]
    cache_set(key, "tavily", results, s.cache_web_days)
    return results


async def hijri_month(year: int, month: int) -> list[dict]:
    """Jours d'un mois grégorien avec leur date hégirienne (méthode Umm al-Qura d'AlAdhan).

    Retour : [{gregorian: 'YYYY-MM-DD', hijri_day, hijri_month, hijri_year, holidays: [...]}].
    """
    key = cache_key("aladhan", year, month)
    if (hit := cache_get(key)) is not None:
        return hit
    data = await request_json("AlAdhan", "GET", ALADHAN_URL.format(month=month, year=year))
    days = []
    for item in data.get("data", []):
        g, h = item.get("gregorian", {}), item.get("hijri", {})
        try:
            dd, mm, yy = g["date"].split("-")
            days.append({"gregorian": date(int(yy), int(mm), int(dd)).isoformat(), "hijri_day": int(h["day"]),
                         "hijri_month": int(h["month"]["number"]), "hijri_year": int(h["year"]),
                         "holidays": h.get("holidays", [])})
        except (KeyError, ValueError, TypeError):
            continue
    if not days:
        raise ExternalServiceError("AlAdhan", "réponse sans calendrier exploitable")
    cache_set(key, "aladhan", days, 30)
    return days
