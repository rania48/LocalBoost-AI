"""Routes métier : commerces, Instagram, analyses, niches, plannings, résultats, bilans, export PDF."""
from __future__ import annotations

import logging
import secrets
from datetime import timedelta

import jwt

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import graph
from app.api.deps import current_user, owned_analysis, owned_business, owned_plan, owned_post, rate_limit
from app.config import get_settings
from app.connectors import gateway, instagram, llm
from app.connectors.base import ExternalServiceError, NotConfiguredError
from app.database import get_db, utcnow
from app.models import Analysis, Business, ContentPlan, Niche, PostResult, SocialAccount, User
from app.schemas.api import (AnalysisCreate, BusinessCreate, BusinessOut, BusinessUpdate, InstagramCode, InstagramStatus, NicheDecisionIn, NicheUpdate,
                             PostResultIn, RegenerateIn)
from app.security import encrypt
from app.services import analysis as svc
from app.services import email as email_service
from app.services.audit import audit
from app.services.pdf import plan_pdf

log = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


# ---------------------------------------------------------------- Système
@router.get("/config", tags=["Système"])
def public_config() -> dict:
    s = get_settings()
    return {"mode": s.mode, "demo_label": "Données de démonstration" if s.is_demo else None,
            "instagram_configured": instagram.is_configured(), "llm_providers": llm.configured_providers(),
            "llm_primary": (llm.configured_providers() or [None])[0], "llm_order": s.llm_providers,
            "llm_models": {"gemini": s.gemini_model, "groq": s.groq_model, "ollama": s.ollama_model or None},
            "tavily_configured": bool(s.tavily_api_key), "analyses_per_day": s.analyses_per_business_per_day,
            "email_delivery": email_service.delivery_mode()}


@router.get("/dev/outbox", tags=["Système"])
def dev_outbox(email: str) -> list[dict]:
    """Boîte d'envoi de démonstration : disponible SEULEMENT en développement + mode démo + sans SMTP."""
    s = get_settings()
    if s.is_production or not s.is_demo or s.smtp_host:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Introuvable.")
    from app.services.email import OUTBOX
    return [m for m in OUTBOX if m["to"].lower() == email.strip().lower()][-3:]


# ---------------------------------------------------------------- Commerces
def _business_out(db: Session, b: Business) -> BusinessOut:
    acc = db.scalar(select(SocialAccount).where(SocialAccount.business_id == b.id, SocialAccount.revoked_at.is_(None)))
    out = BusinessOut.model_validate(b)
    out.instagram = InstagramStatus(connected=acc is not None, is_demo=bool(acc and acc.is_demo),
                                    connected_at=acc.connected_at if acc else None, scopes=acc.scopes if acc else "")
    return out


@router.get("/businesses", response_model=list[BusinessOut], tags=["Commerces"])
def list_businesses(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [_business_out(db, b) for b in db.scalars(select(Business).where(Business.user_id == user.id).order_by(Business.created_at))]


@router.post("/businesses", response_model=BusinessOut, status_code=201, tags=["Commerces"])
def create_business(body: BusinessCreate, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    b = Business(user_id=user.id, **body.model_dump())
    db.add(b)
    db.flush()
    audit(db, user.id, "business.created", target=b.id)
    db.commit()
    tasks.add_task(_prefetch, b.id)
    return _business_out(db, b)


async def _prefetch(business_id: str) -> None:
    """Tâche de fond : géolocalise la fiche et pré-collecte la zone (mode réel). Une panne ici n'a aucun effet visible :
    l'analyse refera simplement la collecte et affichera l'erreur s'il y en a une."""
    from app.database import SessionLocal
    try:
        with SessionLocal() as db:
            b = db.get(Business, business_id)
            if b is None:
                return
            if b.lat is None:
                geo = await gateway.geocode(b.address, b.city)
                b.lat, b.lon, b.geocode_source = geo["lat"], geo["lon"], "demo" if get_settings().is_demo else "nominatim"
                db.commit()
            lat, lon, service = b.lat, b.lon, b.service_type
        await gateway.prefetch_area(lat, lon, service)
    except Exception as exc:  # noqa: BLE001
        log.info("pré-collecte non réalisée pour %s : %s", business_id, exc)


@router.get("/businesses/{business_id}", response_model=BusinessOut, tags=["Commerces"])
def get_business(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _business_out(db, owned_business(db, user, business_id))


@router.put("/businesses/{business_id}", response_model=BusinessOut, tags=["Commerces"])
def update_business(business_id: str, body: BusinessUpdate, tasks: BackgroundTasks, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    b = owned_business(db, user, business_id)
    changes = body.model_dump(exclude_unset=True)
    if {"address", "city"} & changes.keys():
        b.lat = b.lon = b.geocode_source = None  # nouvelle adresse : nouvelle géolocalisation
    for k, v in changes.items():
        setattr(b, k, v)
    db.commit()
    if {"address", "city", "service_type"} & changes.keys():
        tasks.add_task(_prefetch, b.id)
    return _business_out(db, b)


@router.delete("/businesses/{business_id}", status_code=204, tags=["Commerces"])
def delete_business(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    b = owned_business(db, user, business_id)
    db.delete(b)
    audit(db, user.id, "business.deleted", target=business_id)
    db.commit()
    return Response(status_code=204)


@router.post("/businesses/{business_id}/geocode", response_model=BusinessOut, tags=["Commerces"],
             dependencies=[Depends(rate_limit(20, 3600, "geocode"))])
async def geocode_business(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    b = owned_business(db, user, business_id)
    try:
        geo = await gateway.geocode(b.address, b.city)
    except ExternalServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Géolocalisation impossible : {exc.message}")
    b.lat, b.lon, b.geocode_source = geo["lat"], geo["lon"], "demo" if get_settings().is_demo else "nominatim"
    db.commit()
    return _business_out(db, b)


# ---------------------------------------------------------------- Instagram (lecture seule)
def _state_token(user_id: str, business_id: str) -> str:
    s = get_settings()
    return jwt.encode({"sub": user_id, "bid": business_id, "purpose": "instagram", "nonce": secrets.token_hex(8),
                       "exp": utcnow() + timedelta(minutes=10)}, s.jwt_secret, algorithm="HS256")


@router.get("/businesses/{business_id}/instagram/connect", tags=["Instagram"])
def instagram_connect(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    owned_business(db, user, business_id)
    try:
        return {"authorize_url": instagram.authorize_url(_state_token(user.id, business_id))}
    except NotConfiguredError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Connexion Instagram non configurée : renseignez l'application Meta dans .env.")


@router.post("/instagram/callback", tags=["Instagram"])
async def instagram_callback(body: InstagramCode, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    try:
        st = jwt.decode(body.state, get_settings().jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Paramètre d'état invalide ou expiré (protection CSRF).")
    if st.get("purpose") != "instagram" or st.get("sub") != user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Paramètre d'état invalide.")
    b = owned_business(db, user, st["bid"])
    try:
        tok = await instagram.exchange_code(body.code)
    except ExternalServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Instagram a refusé la connexion : {exc.message}")
    _revoke_instagram(db, b.id)
    db.add(SocialAccount(business_id=b.id, platform="instagram", account_ref_enc=encrypt(tok["user_id"]),
                         access_token_enc=encrypt(tok["access_token"]), scopes=instagram.SCOPES,
                         expires_at=utcnow() + timedelta(seconds=tok["expires_in"] or 0)))
    audit(db, user.id, "instagram.connected", target=b.id)
    db.commit()
    return {"connected": True, "business_id": b.id}


@router.post("/businesses/{business_id}/instagram/demo", tags=["Instagram"])
def instagram_demo(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    if not get_settings().is_demo:
        raise HTTPException(status.HTTP_409_CONFLICT, "Le compte Instagram de démonstration n'existe qu'en mode démonstration.")
    b = owned_business(db, user, business_id)
    _revoke_instagram(db, b.id)
    db.add(SocialAccount(business_id=b.id, platform="instagram", account_ref_enc=encrypt("compte_demo"), access_token_enc=None,
                         scopes="démonstration", is_demo=True))
    db.commit()
    return {"connected": True, "is_demo": True}


def _revoke_instagram(db: Session, business_id: str) -> int:
    n = 0
    for acc in db.scalars(select(SocialAccount).where(SocialAccount.business_id == business_id, SocialAccount.revoked_at.is_(None))):
        acc.access_token_enc = acc.refresh_token_enc = None  # jetons supprimés : la collecte s'arrête
        acc.revoked_at = utcnow()
        n += 1
    return n


@router.delete("/businesses/{business_id}/instagram", tags=["Instagram"])
def instagram_revoke(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    b = owned_business(db, user, business_id)
    n = _revoke_instagram(db, b.id)
    audit(db, user.id, "instagram.revoked", target=b.id)
    db.commit()
    return {"revoked": n > 0}


# ---------------------------------------------------------------- Analyses
@router.post("/businesses/{business_id}/analyses", status_code=202, tags=["Analyses"])
async def start_analysis(business_id: str, body: AnalysisCreate, tasks: BackgroundTasks, user: User = Depends(current_user),
                         db: Session = Depends(get_db)) -> dict:
    b = owned_business(db, user, business_id)
    limit = get_settings().analyses_per_business_per_day
    if svc.analyses_today(db, b.id) >= limit:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, f"Limite de {limit} analyses par commerce et par jour atteinte.")
    a = Analysis(business_id=b.id, mode=get_settings().mode, status="pending",
                 progress_json={n: {"status": "pending", "message": ""} for n in graph.ANALYSIS_NODES})
    db.add(a)
    audit(db, user.id, "analysis.started", target=b.id)
    db.commit()
    tasks.add_task(svc.execute_analysis, a.id, body.language)
    return {"id": a.id, "status": a.status}


@router.get("/businesses/{business_id}/analyses", tags=["Analyses"])
def list_analyses(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    b = owned_business(db, user, business_id)
    rows = db.scalars(select(Analysis).where(Analysis.business_id == b.id).order_by(Analysis.started_at.desc()))
    return [{"id": a.id, "status": a.status, "started_at": a.started_at.isoformat(), "duration_s": a.duration_s, "mode": a.mode} for a in rows]


@router.get("/analyses/{analysis_id}", tags=["Analyses"])
def get_analysis(analysis_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    return svc.analysis_dict(owned_analysis(db, user, analysis_id))


@router.put("/niches/{niche_id}", tags=["Analyses"])
def update_niche(niche_id: str, body: NicheUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    n = db.get(Niche, niche_id)
    if n is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ressource introuvable.")
    owned_analysis(db, user, n.analysis_id)
    n.label = body.label
    if body.justification:
        n.justification = body.justification
    n.edited_by_user = True
    db.commit()
    return {"id": n.id, "label": n.label, "justification": n.justification, "edited_by_user": True}


@router.post("/analyses/{analysis_id}/plans", status_code=201, tags=["Plannings"])
async def regenerate_plan(analysis_id: str, body: RegenerateIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Nouveau planning après modification de la niche ou changement de langue."""
    a = owned_analysis(db, user, analysis_id)
    if len(a.niches) < 2:
        raise HTTPException(status.HTTP_409_CONFLICT, "Aucune niche disponible pour générer un planning.")
    b = db.get(Business, a.business_id)
    from app.agents import content_creator
    from app.agents.common import AgentError
    from app.schemas.agents import BusinessIn, NicheItem
    niches = [NicheItem(rank=n.rank, label=n.label, score=n.score, justification=n.justification) for n in a.niches]
    instructions, parent_id = [], None
    if body.parent_plan_id:
        parent = owned_plan(db, user, body.parent_plan_id)
        if parent.analysis_id != a.id:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "Ressource introuvable.")
        review = (parent.review_json or {}).get("review") or {}
        instructions, parent_id = list(review.get("instructions_for_next") or []), parent.id
        decision = (parent.review_json or {}).get("niche_decision") or {}
        if decision.get("decision") == "reviser":
            instructions.append(f"La niche principale a été révisée par le commerçant : « {decision.get('label')} ».")
    try:
        plan = await content_creator.run(BusinessIn.model_validate(svc.business_dict(b)), niches, svc.collected_from(a), body.language,
                                         instructions)
    except AgentError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, exc.message)
    cp = svc.save_plan(db, a.id, plan.model_dump(), a.niches[0].id, parent_id, b.name)
    db.commit()
    return svc.plan_dict(cp)


@router.post("/plans/{plan_id}/niche-decision", tags=["Résultats"])
def niche_decision(plan_id: str, body: NicheDecisionIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Après le bilan : le commerçant valide la niche principale ou la révise (historique conservé dans le planning)."""
    cp = owned_plan(db, user, plan_id)
    if not (cp.review_json or {}).get("review"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Générez d'abord le bilan de ce planning.")
    a = db.get(Analysis, cp.analysis_id)
    niche = db.get(Niche, cp.niche_id) if cp.niche_id else (a.niches[0] if a.niches else None)
    if niche is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Aucune niche associée à ce planning.")
    previous = niche.label
    if body.decision == "reviser":
        if not body.label:
            raise HTTPException(422, "Indiquez la nouvelle niche.")
        niche.label = body.label
        if body.justification:
            niche.justification = body.justification
        niche.edited_by_user = True
    cp.review_json = {**cp.review_json, "niche_decision": {"decision": body.decision, "previous": previous, "label": niche.label,
                                                          "at": utcnow().isoformat()}}
    audit(db, user.id, f"niche.{'validated' if body.decision == 'valider' else 'revised'}", target=niche.id)
    db.commit()
    return {"decision": body.decision, "niche": {"id": niche.id, "label": niche.label, "previous": previous}}


# ---------------------------------------------------------------- Plannings, résultats, bilans
@router.get("/plans/{plan_id}", tags=["Plannings"])
def get_plan(plan_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    return svc.plan_dict(owned_plan(db, user, plan_id))


@router.get("/plans/{plan_id}/pdf", tags=["Plannings"], response_class=Response)
def export_pdf(plan_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Response:
    cp = owned_plan(db, user, plan_id)
    a = db.get(Analysis, cp.analysis_id)
    b = db.get(Business, a.business_id)
    niche = db.get(Niche, cp.niche_id).label if cp.niche_id else ""
    pdf = plan_pdf(svc.business_dict(b), svc.plan_dict(cp), niche, cp.is_demo)
    return Response(pdf, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="planning-{cp.week_start}.pdf"'})


@router.put("/posts/{post_id}/result", tags=["Résultats"])
def save_result(post_id: str, body: PostResultIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    post = owned_post(db, user, post_id)
    r = post.result or PostResult(planned_post_id=post.id)
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    r.source, r.collected_at = "manual", utcnow()
    db.add(r)
    db.commit()
    db.refresh(post)
    return svc.post_dict(post)


@router.post("/plans/{plan_id}/review", status_code=201, tags=["Résultats"])
async def review_plan(plan_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> dict:
    """Bilan hebdomadaire (Performance Checker) puis planning suivant ajusté (Content Creator), via le graphe hebdomadaire."""
    cp = owned_plan(db, user, plan_id)
    a = db.get(Analysis, cp.analysis_id)
    b = db.get(Business, a.business_id)
    niches = [{"rank": n.rank, "label": n.label, "score": n.score, "justification": n.justification} for n in a.niches]
    state = await graph.run_weekly(svc.business_dict(b), [svc.post_dict(p) for p in cp.posts], niches, svc.collected_from(a), cp.language,
                                   instagram=svc.instagram_access(db, b.id))
    if not state.get("review"):
        msg = state["errors"][0]["message"] if state.get("errors") else "bilan impossible"
        raise HTTPException(status.HTTP_409_CONFLICT, msg)
    cp.review_json = {**(cp.review_json or {}), "review": state["review"], "errors": state.get("errors", []),
                      "timings": state.get("timings", {})}
    new_plan = None
    if state.get("plan"):
        new_plan = svc.save_plan(db, a.id, state["plan"], cp.niche_id, cp.id, b.name)
    audit(db, user.id, "plan.reviewed", target=cp.id)
    db.commit()
    return {"review": state["review"], "errors": state.get("errors", []), "timings": state.get("timings", {}),
            "next_plan_id": new_plan.id if new_plan else None}


@router.get("/businesses/{business_id}/results", tags=["Résultats"])
def results_overview(business_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> list[dict]:
    """Résultats de tous les plannings du commerce (graphiques)."""
    b = owned_business(db, user, business_id)
    plans = db.scalars(select(ContentPlan).join(Analysis).where(Analysis.business_id == b.id).order_by(ContentPlan.created_at))
    out = []
    for cp in plans:
        posts = [svc.post_dict(p) for p in cp.posts]
        out.append({"plan_id": cp.id, "week_start": cp.week_start, "is_demo": cp.is_demo,
                    "promo_uses": sum((p["result"] or {}).get("promo_uses") or 0 for p in posts),
                    "views": sum((p["result"] or {}).get("views") or 0 for p in posts),
                    "posts_with_results": sum(1 for p in posts if p["result"]), "reviewed": bool(cp.review_json and cp.review_json.get("review"))})
    return out
