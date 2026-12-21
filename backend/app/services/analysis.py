"""Exécution d'une analyse (graphe LangGraph) et enregistrement des résultats dans SQLite."""
from __future__ import annotations

import logging
import time
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import graph
from app.agents.content_creator import promo_codes
from app.agents.performance_analyst import InstagramAccess
from app.config import get_settings
from app.database import SessionLocal, utcnow
from app.models import Analysis, Business, ContentPlan, Niche, PlannedPost, SocialAccount
from app.security import decrypt

log = logging.getLogger("localboost.analysis")
COLLECT_KEYS = {"zone": "zone_json", "competitors": "competitors_json", "reputation": "reputation_json",
                "calendar": "calendar_json", "trends": "trends_json", "performance": "performance_json"}


def business_dict(b: Business) -> dict:
    return {"id": b.id, "name": b.name, "address": b.address, "city": b.city, "service_type": b.service_type,
            "avg_price": b.avg_price, "highlights": b.highlights, "lat": b.lat, "lon": b.lon}


def instagram_access(db: Session, business_id: str) -> InstagramAccess | None:
    acc = db.scalar(select(SocialAccount).where(SocialAccount.business_id == business_id, SocialAccount.platform == "instagram",
                                                SocialAccount.revoked_at.is_(None)))
    if acc is None:
        return None
    if acc.is_demo:
        return InstagramAccess(None, None, True)
    if not acc.access_token_enc:
        return None
    return InstagramAccess(decrypt(acc.access_token_enc), decrypt(acc.account_ref_enc), False)


def analyses_today(db: Session, business_id: str) -> int:
    start = utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return db.scalar(select(func.count()).select_from(Analysis).where(Analysis.business_id == business_id,
                                                                      Analysis.started_at >= start)) or 0


def next_monday(today: date | None = None) -> str:
    d = today or date.today()
    return (d + timedelta(days=(7 - d.weekday()) % 7 or 7)).isoformat()


def save_plan(db: Session, analysis_id: str, plan: dict, niche_id: str | None, parent_id: str | None, business_name: str) -> ContentPlan:
    cp = ContentPlan(analysis_id=analysis_id, week_start=next_monday(), niche_id=niche_id, parent_plan_id=parent_id,
                     language=plan.get("language", "fr"), is_demo=get_settings().is_demo)
    cp.review_json = {"generator": plan.get("generator")}
    db.add(cp)
    db.flush()
    for attempt in range(3):
        try:
            with db.begin_nested():
                for i, p in enumerate(plan["posts"]):
                    db.add(PlannedPost(plan_id=cp.id, position=i, day=p["day"], time=p["time"], platform=p["platform"], format=p["format"],
                                       idea=p["idea"], hook=p["hook"], script=p["script"], caption=p["caption"], hashtags_json=p["hashtags"],
                                       location_tag=p["location_tag"], cta=p["cta"], promo_code=p["promo_code"], justification=p["justification"]))
            break
        except IntegrityError:  # collision très improbable avec un code existant : nouveaux codes
            for p, code in zip(plan["posts"], promo_codes(business_name)):
                p["promo_code"] = code
    return cp


def _progress_writer(analysis_id: str):
    def report(agent: str, status: str, message: str, info: dict | None = None) -> None:
        with SessionLocal() as db:
            a = db.get(Analysis, analysis_id)
            prog = dict(a.progress_json or {})
            prog[agent] = {**(prog.get(agent) or {}), **(info or {}), "status": status, "message": message, "at": time.time()}
            a.progress_json = prog
            db.commit()
    return report


async def execute_analysis(analysis_id: str, language: str) -> None:
    t0 = time.time()
    with SessionLocal() as db:
        a = db.get(Analysis, analysis_id)
        b = db.get(Business, a.business_id)
        biz, ig = business_dict(b), instagram_access(db, b.id)
        a.status = "running"
        db.commit()
    try:
        state = await graph.run_analysis(biz, ig, language, on_progress=_progress_writer(analysis_id))
    except Exception as exc:  # garde-fou : l'analyse est marquée en échec avec un message clair
        log.exception("analyse %s en échec", analysis_id)
        with SessionLocal() as db:
            a = db.get(Analysis, analysis_id)
            a.status, a.finished_at, a.duration_s = "failed", utcnow(), round(time.time() - t0, 2)
            a.errors_json = [{"agent": "Orchestrateur", "message": f"erreur interne ({exc.__class__.__name__})"}]
            db.commit()
        return
    with SessionLocal() as db:
        a = db.get(Analysis, analysis_id)
        b = db.get(Business, a.business_id)
        if b.lat is None and state["business"].get("lat") is not None:
            b.lat, b.lon = state["business"]["lat"], state["business"]["lon"]
            b.geocode_source = "demo" if get_settings().is_demo else "nominatim"
        for key, col in COLLECT_KEYS.items():
            setattr(a, col, state.get(key))
        a.errors_json, a.timings_json = state.get("errors", []), state.get("timings", {})
        niche_ids = []
        for n in state.get("niches") or []:
            niche = Niche(analysis_id=a.id, rank=n["rank"], label=n["label"], score=n["score"], justification=n["justification"],
                          evidence_json=n.get("evidence", []) + [f"générateur : {n.get('generator', '')}"])
            db.add(niche)
            db.flush()
            niche_ids.append(niche.id)
        if state.get("plan"):
            save_plan(db, a.id, state["plan"], niche_ids[0] if niche_ids else None, None, b.name)
        a.status = "done" if state.get("plan") else "failed"
        a.finished_at, a.duration_s = utcnow(), round(time.time() - t0, 2)
        db.commit()


def collected_from(a: Analysis) -> dict:
    return {k: getattr(a, col) for k, col in COLLECT_KEYS.items()}


def post_dict(p: PlannedPost) -> dict:
    r = p.result
    return {"id": p.id, "position": p.position, "day": p.day, "time": p.time, "platform": p.platform, "format": p.format, "idea": p.idea,
            "hook": p.hook, "script": p.script, "caption": p.caption, "hashtags": p.hashtags_json, "location_tag": p.location_tag,
            "cta": p.cta, "promo_code": p.promo_code, "justification": p.justification,
            "result": None if r is None else {"promo_uses": r.promo_uses, "views": r.views, "likes": r.likes, "comments": r.comments,
                                              "shares": r.shares, "source": r.source, "collected_at": r.collected_at.isoformat()}}


def plan_dict(cp: ContentPlan) -> dict:
    return {"id": cp.id, "analysis_id": cp.analysis_id, "week_start": cp.week_start, "language": cp.language, "is_demo": cp.is_demo,
            "parent_plan_id": cp.parent_plan_id, "niche_id": cp.niche_id, "review": cp.review_json, "created_at": cp.created_at.isoformat(),
            "posts": [post_dict(p) for p in cp.posts]}


def analysis_dict(a: Analysis) -> dict:
    proof = graph.parallelism_proof(a.timings_json or {}) if a.timings_json else None
    return {"id": a.id, "business_id": a.business_id, "status": a.status, "mode": a.mode, "started_at": a.started_at.isoformat(),
            "finished_at": a.finished_at.isoformat() if a.finished_at else None, "duration_s": a.duration_s,
            "progress": a.progress_json or {}, "errors": a.errors_json or [], "parallelism": proof,
            **{k: getattr(a, col) for k, col in COLLECT_KEYS.items()},
            "niches": [{"id": n.id, "rank": n.rank, "label": n.label, "score": n.score, "justification": n.justification,
                        "evidence": n.evidence_json, "edited_by_user": n.edited_by_user} for n in a.niches],
            "plans": [{"id": p.id, "week_start": p.week_start, "created_at": p.created_at.isoformat(), "parent_plan_id": p.parent_plan_id,
                       "reviewed": bool(p.review_json and p.review_json.get("review"))} for p in sorted(a.plans, key=lambda p: p.created_at)]}
