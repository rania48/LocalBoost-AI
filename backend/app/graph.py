"""Orchestrateur LangGraph de LocalBoost AI.

Flux principal :  START -> geocode -> {geo_zone, competitor, reputation, calendar, trend, performance} (en parallèle)
                  -> audience_discovery -> content_creator -> validate -> END
Flux hebdomadaire : START -> performance_checker -> content_creator -> validate -> END

Chaque nœud enregistre son statut et ses horaires (preuve du parallélisme). L'erreur d'un agent est ajoutée à
`errors` et n'interrompt pas les autres branches.
"""
from __future__ import annotations

import operator
import time
from datetime import date
from typing import Annotated, Any, Callable, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

from app.agents import (audience_discovery, calendar, competitor, content_creator, geo_zone, performance_analyst,
                        performance_checker, reputation, trend)
from app.agents.common import AgentError
from app.agents.performance_analyst import InstagramAccess
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.schemas.agents import BusinessIn, NicheItem

ProgressFn = Callable[[str, str, str], None]  # (agent, statut, message)


def _merge(a: dict, b: dict) -> dict:
    return {**(a or {}), **(b or {})}


class AnalysisState(TypedDict, total=False):
    business: dict
    instagram: InstagramAccess | None
    language: str
    today: str
    zone: dict | None
    competitors: dict | None
    reputation: dict | None
    calendar: dict | None
    trends: dict | None
    performance: dict | None
    niches: list[dict] | None
    plan: dict | None
    # Flux hebdomadaire
    review_posts: list[dict]
    niche_label: str
    collected: dict
    review: dict | None
    instructions: list[str]
    # Réducteurs : les branches parallèles fusionnent leurs écritures
    errors: Annotated[list[dict], operator.add]
    timings: Annotated[dict, _merge]


AGENT_LABELS = {
    "geocode": "Géolocalisation", "geo_zone": "Geo-Zone", "competitor": "Competitor", "reputation": "Reputation",
    "calendar": "Calendar", "trend": "Trend", "performance": "Performance Analyst",
    "audience_discovery": "Audience Discovery", "content_creator": "Content Creator",
    "performance_checker": "Performance Checker", "validate": "Validation",
}
COLLECTORS = ["geo_zone", "competitor", "reputation", "calendar", "trend", "performance"]


def _progress(config: dict) -> ProgressFn:
    return (config or {}).get("configurable", {}).get("on_progress") or (lambda *a: None)


def node(name: str, output_key: str | None):
    """Enveloppe un agent : statut, horaires, erreurs explicites non bloquantes."""
    def decorator(fn):
        async def wrapped(state: AnalysisState, config: RunnableConfig) -> dict:
            report = _progress(config)
            report(name, "running", "")
            t0 = time.time()
            try:
                result = await fn(state)
                status, err = "done", None
            except (AgentError, ExternalServiceError) as exc:
                result, status = None, "failed"
                err = {"agent": AGENT_LABELS[name], "message": getattr(exc, "message", str(exc))}
            except Exception as exc:  # erreur imprévue : signalée, jamais bloquante pour les autres branches
                result, status = None, "failed"
                err = {"agent": AGENT_LABELS[name], "message": f"erreur interne ({exc.__class__.__name__})"}
            t1 = time.time()
            report(name, status, err["message"] if err else "")
            update: dict[str, Any] = {"timings": {name: {"start": round(t0, 3), "end": round(t1, 3), "status": status}}}
            if err:
                update["errors"] = [err]
            if output_key is not None:
                update[output_key] = result
            elif isinstance(result, dict):
                update.update(result)
            return update
        wrapped.__name__ = name
        return wrapped
    return decorator


def _biz(state: AnalysisState) -> BusinessIn:
    return BusinessIn.model_validate(state["business"])


@node("geocode", None)
async def geocode_node(state: AnalysisState) -> dict:
    b = state["business"]
    if b.get("lat") is not None and b.get("lon") is not None:
        return {}
    geo = await gateway.geocode(b["address"], b.get("city", ""))
    return {"business": {**b, "lat": geo["lat"], "lon": geo["lon"]}}


@node("geo_zone", "zone")
async def geo_zone_node(state):
    return (await geo_zone.run(_biz(state))).model_dump()


@node("competitor", "competitors")
async def competitor_node(state):
    return (await competitor.run(_biz(state))).model_dump()


@node("reputation", "reputation")
async def reputation_node(state):
    return (await reputation.run(_biz(state))).model_dump()


@node("calendar", "calendar")
async def calendar_node(state):
    today = date.fromisoformat(state["today"]) if state.get("today") else None
    return (await calendar.run(today)).model_dump()


@node("trend", "trends")
async def trend_node(state):
    return (await trend.run(_biz(state))).model_dump()


@node("performance", "performance")
async def performance_node(state):
    b = state["business"]
    return (await performance_analyst.run(state.get("instagram"), b.get("id") or b["name"])).model_dump()


def _collected(state: AnalysisState) -> dict:
    keys = {"zone": "zone", "competitors": "competitors", "reputation": "reputation", "calendar": "calendar",
            "trends": "trends", "performance": "performance"}
    out = {k: state.get(v) for k, v in keys.items()}
    out["failed"] = [e["agent"] for e in state.get("errors", [])]
    return out


@node("audience_discovery", "niches")
async def audience_node(state):
    out = await audience_discovery.run(_biz(state), _collected(state))
    return [n.model_dump() | {"generator": out.generator} for n in out.niches]


@node("content_creator", "plan")
async def content_node(state):
    niches = [NicheItem.model_validate(n) for n in (state.get("niches") or [])]
    collected = state.get("collected") or _collected(state)
    plan = await content_creator.run(_biz(state), niches, collected, state.get("language", "fr"), state.get("instructions") or [])
    return plan.model_dump()


@node("validate", None)
async def validate_node(state):
    plan = state.get("plan")
    if not plan:
        raise AgentError("Validation", "aucun planning n'a pu être produit")
    codes = [p["promo_code"] for p in plan["posts"]]
    if len(plan["posts"]) != 7 or len(set(codes)) != 7 or not all(codes):
        raise AgentError("Validation", "planning incomplet ou codes promo non uniques")
    return {}


@node("performance_checker", None)
async def checker_node(state):
    review = await performance_checker.run(state["review_posts"], state.get("niche_label", ""))
    return {"review": review.model_dump(), "instructions": review.instructions_for_next}


def build_analysis_graph():
    g = StateGraph(AnalysisState)
    g.add_node("geocode", geocode_node)
    for name, fn in zip(COLLECTORS, [geo_zone_node, competitor_node, reputation_node, calendar_node, trend_node, performance_node]):
        g.add_node(name, fn)
    g.add_node("audience_discovery", audience_node)
    g.add_node("content_creator", content_node)
    g.add_node("validate", validate_node)
    g.add_edge(START, "geocode")
    for name in COLLECTORS:
        g.add_edge("geocode", name)          # 6 branches lancées en parallèle (même super-étape)
    g.add_edge(COLLECTORS, "audience_discovery")  # attend la fin des 6 branches
    g.add_edge("audience_discovery", "content_creator")
    g.add_edge("content_creator", "validate")
    g.add_edge("validate", END)
    return g.compile()


def build_weekly_graph():
    g = StateGraph(AnalysisState)
    g.add_node("performance_checker", checker_node)
    g.add_node("content_creator", content_node)
    g.add_node("validate", validate_node)
    g.add_edge(START, "performance_checker")
    g.add_conditional_edges("performance_checker", lambda s: "content_creator" if s.get("review") else END)
    g.add_edge("content_creator", "validate")
    g.add_edge("validate", END)
    return g.compile()


analysis_graph = build_analysis_graph()
weekly_graph = build_weekly_graph()


async def run_analysis(business: dict, instagram: InstagramAccess | None, language: str = "fr",
                       on_progress: ProgressFn | None = None, today: date | None = None) -> AnalysisState:
    state: AnalysisState = {"business": business, "instagram": instagram, "language": language, "errors": [], "timings": {},
                            "today": (today or date.today()).isoformat()}
    return await analysis_graph.ainvoke(state, config={"configurable": {"on_progress": on_progress}})


async def run_weekly(business: dict, review_posts: list[dict], niches: list[dict], collected: dict, language: str = "fr",
                     on_progress: ProgressFn | None = None) -> AnalysisState:
    state: AnalysisState = {"business": business, "review_posts": review_posts, "niches": niches, "collected": collected,
                            "niche_label": niches[0]["label"] if niches else "", "language": language, "errors": [], "timings": {}}
    return await weekly_graph.ainvoke(state, config={"configurable": {"on_progress": on_progress}})


def parallelism_proof(timings: dict) -> dict:
    """Mesure réelle : les 6 collecteurs se chevauchent-ils dans le temps ?"""
    spans = [timings[n] for n in COLLECTORS if n in timings]
    if len(spans) < 2:
        return {"parallel": False, "overlap_s": 0}
    latest_start, earliest_end = max(s["start"] for s in spans), min(s["end"] for s in spans)
    return {"parallel": latest_start < earliest_end or max(s["start"] for s in spans) - min(s["start"] for s in spans) < 0.05,
            "start_spread_s": round(max(s["start"] for s in spans) - min(s["start"] for s in spans), 3),
            "wall_s": round(max(s["end"] for s in spans) - min(s["start"] for s in spans), 3),
            "sum_s": round(sum(s["end"] - s["start"] for s in spans), 3)}
