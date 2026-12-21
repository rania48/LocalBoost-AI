"""Tests d'intégration du graphe LangGraph : parallélisme réel, résilience aux pannes, flux hebdomadaire."""
import asyncio

import pytest

from app import graph
from app.agents import calendar, competitor, geo_zone, performance_analyst, reputation, trend
from app.agents.common import AgentError
from app.agents.performance_analyst import InstagramAccess
from app.config import get_settings
from app.connectors import gateway, llm
from app.connectors.base import ExternalServiceError, NotConfiguredError

BIZ = {"id": "b1", "name": "Dar Tajine", "address": "Maârif", "city": "Casablanca", "service_type": "Restaurant marocain",
       "avg_price": 60, "highlights": "tajine"}


@pytest.fixture(autouse=True)
def no_llm(monkeypatch):
    async def _none(*a):
        raise NotConfiguredError("LLM", "aucun")
    monkeypatch.setattr(llm, "complete_json", _none)


def test_graph_structure():
    g = graph.analysis_graph.get_graph()
    edges = {(e.source, e.target) for e in g.edges}
    for c in graph.COLLECTORS:
        assert ("geocode", c) in edges and (c, "audience_discovery") in edges
    assert ("audience_discovery", "content_creator") in edges and ("content_creator", "validate") in edges


async def test_six_collectors_really_run_in_parallel(monkeypatch):
    """Chaque collecteur dure 0,5 s : en séquentiel le total ferait 3 s, en parallèle environ 0,5 s."""
    for mod in (geo_zone, competitor, reputation, trend):
        orig = mod.run

        async def slow(*a, _orig=orig, **k):
            await asyncio.sleep(0.5)
            return await _orig(*a, **k)
        monkeypatch.setattr(mod, "run", slow)
    orig_cal, orig_perf = calendar.run, performance_analyst.run

    async def slow_cal(*a, **k):
        await asyncio.sleep(0.5)
        return await orig_cal(*a, **k)

    async def slow_perf(*a, **k):
        await asyncio.sleep(0.5)
        return await orig_perf(*a, **k)
    monkeypatch.setattr(calendar, "run", slow_cal)
    monkeypatch.setattr(performance_analyst, "run", slow_perf)
    state = await graph.run_analysis(BIZ, InstagramAccess(None, None, True))
    proof = graph.parallelism_proof(state["timings"])
    assert proof["sum_s"] >= 2.9 and proof["wall_s"] < 1.2 and proof["parallel"]


async def test_one_agent_failure_does_not_block_others(monkeypatch):
    async def boom(*a, **k):
        raise AgentError("Competitor", "Overpass indisponible")
    monkeypatch.setattr(competitor, "run", boom)
    events = []
    state = await graph.run_analysis(BIZ, None, on_progress=lambda *e: events.append(e))
    assert state["errors"] == [{"agent": "Competitor", "message": "Overpass indisponible"}]
    assert state["competitors"] is None and state["zone"] and state["calendar"]
    assert len(state["plan"]["posts"]) == 7  # le planning est quand même produit
    assert any(e[:3] == ("competitor", "failed", "Overpass indisponible") for e in events)
    done = {e[0]: e[3] for e in events if e[1] == "done"}
    # Chaque agent terminé publie sa durée réelle, sa méthode et un résumé
    assert done["calendar"]["method"] == "calcul déterministe" and done["calendar"]["duration_s"] >= 0
    assert done["content_creator"]["method"].startswith("règles") and "7 publications" in done["content_creator"]["summary"]
    assert done["audience_discovery"]["summary"].startswith("Niche principale")


async def test_unexpected_exception_is_reported(monkeypatch):
    async def crash(*a, **k):
        raise ZeroDivisionError
    monkeypatch.setattr(trend, "run", crash)
    state = await graph.run_analysis(BIZ, None)
    assert {"agent": "Trend", "message": "erreur interne (ZeroDivisionError)"} in state["errors"]
    assert state["plan"] is not None


async def test_real_mode_total_outage_no_fake_data(monkeypatch):
    """Mode réel, tous les services en panne : erreurs explicites, AUCUNE donnée fictive affichée comme réelle."""
    monkeypatch.setattr(get_settings(), "mode", "real")

    async def down(*a, **k):
        raise ExternalServiceError("Réseau", "service indisponible")
    for name in ("geocode", "places_around", "competitors_around", "web_search"):
        monkeypatch.setattr(gateway, name, down)
    from app.connectors import web
    monkeypatch.setattr(web, "hijri_month", down)
    state = await graph.run_analysis(BIZ, None)
    failed = {e["agent"] for e in state["errors"]}
    assert {"Géolocalisation", "Geo-Zone", "Competitor", "Reputation", "Trend"} <= failed
    assert state["zone"] is None and state["competitors"] is None and state["reputation"] is None
    assert state["calendar"] is not None  # le calendrier reste calculable (calcul local Umm al-Qura)
    assert "Audience Discovery" not in failed or state["niches"] is None


async def test_weekly_flow_produces_adjusted_plan():
    first = await graph.run_analysis(BIZ, None)
    posts = [{"id": f"p{i}", "day": p["day"], "platform": p["platform"], "format": p["format"],
              "result": {"promo_uses": 5 if p["platform"] == "tiktok" else 0, "views": 800, "likes": 40, "comments": 2, "shares": 3}}
             for i, p in enumerate(first["plan"]["posts"])]
    collected = {k: first.get(k) for k in ("zone", "competitors", "reputation", "calendar", "trends", "performance")}
    weekly = await graph.run_weekly(BIZ | {"lat": 33.58, "lon": -7.63}, posts, first["niches"], collected)
    assert weekly["review"]["total_promo_uses"] == 15
    assert any("tiktok" in i for i in weekly["instructions"])
    assert len(weekly["plan"]["posts"]) == 7
    assert {p["promo_code"] for p in weekly["plan"]["posts"]}.isdisjoint({p["promo_code"] for p in first["plan"]["posts"]})


async def test_weekly_without_results_stops_cleanly():
    posts = [{"id": "p1", "day": "Lundi", "platform": "instagram", "format": "Reel", "result": None}]
    weekly = await graph.run_weekly(BIZ, posts, [{"label": "x", "rank": 1, "score": 50, "justification": "xxxxxxxxxxx"}], {})
    assert weekly.get("plan") is None and weekly["errors"][0]["agent"] == "Performance Checker"


async def test_weekly_flow_collects_results_then_checks():
    posts = [{"id": f"p{i}", "day": d, "platform": "instagram" if i % 2 else "tiktok", "format": "Reel", "result": r}
             for i, (d, r) in enumerate(zip(["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"],
                                            [{"promo_uses": 3, "views": 500, "likes": 20, "comments": 5, "shares": 0, "source": "manual"},
                                             {"promo_uses": 0, "views": 0, "likes": 0, "comments": 0, "shares": 0, "source": "manual"},
                                             {"promo_uses": 1, "views": None, "likes": None, "comments": None, "shares": None, "source": "manual"},
                                             None, None, None, None]))]
    niches = [{"rank": 1, "label": "Étudiants", "score": 80, "justification": "Faculté à 300 m du commerce."},
              {"rank": 2, "label": "Familles", "score": 60, "justification": "Écoles primaires dans le quartier."}]
    events = []
    state = await graph.run_weekly(BIZ, posts, niches, {}, on_progress=lambda *e: events.append(e))
    order = [e[0] for e in events if e[1] == "running"]
    assert order == ["results_collector", "performance_checker", "content_creator", "validate"]
    col = state["review"]["collect"]
    assert col["posts_with_results"] == 3 and col["promo_uses"] == 4 and col["instagram"] is None
    rev = state["review"]
    # vues = 0 (division par zéro) et statistiques manquantes : taux non calculé, jamais inventé
    rates = {s["day"]: s["engagement_rate"] for s in rev["scores"]}
    assert rates["Mardi"] is None and rates["Mercredi"] is None and rates["Lundi"] == 5.0
    assert rev["avg_engagement_rate"] == 5.0
    assert {s["day"]: s["score"] for s in rev["scores"]}["Lundi"] == 35.0  # 3 × 10 + 5 %
    assert len(state["plan"]["posts"]) == 7
