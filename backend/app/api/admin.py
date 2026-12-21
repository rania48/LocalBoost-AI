"""Administration des comptes (acteur « Administrateur » du cahier des charges, section 3.1).

Principe de minimisation : l'administrateur ne voit aucune donnée personnelle (ni e-mail, ni commerce, ni contenu).
Il voit des comptes anonymisés, peut suspendre ou réactiver un compte, consulter les alertes de sécurité et
vérifier l'intégrité du journal d'audit chaîné.
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.database import get_db, utcnow
from app.models import Analysis, AuditLog, Business, RefreshSession, User
from app.services.audit import audit, verify_chain

router = APIRouter(prefix="/api/admin", tags=["Administration"])

ALERT_ACTIONS = {"login.failed": "Échec de connexion", "user.locked": "Compte verrouillé (5 échecs)",
                 "session.reuse_detected": "Réutilisation d'un jeton de session (vol possible)",
                 "login.refused_suspended": "Connexion refusée : compte suspendu",
                 "admin.user_suspended": "Compte suspendu par l'administrateur",
                 "admin.user_reactivated": "Compte réactivé par l'administrateur"}


def require_admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Réservé à l'administrateur.")
    return user


def alias(user_id: str) -> str:
    """Identifiant anonymisé stable (aucune donnée personnelle)."""
    return "Compte-" + user_id.replace("-", "")[:8].upper()


@router.get("/users")
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    now = utcnow()
    biz = dict(db.execute(select(Business.user_id, func.count()).group_by(Business.user_id)).all())
    ana = dict(db.execute(select(Business.user_id, func.count(Analysis.id)).join(Analysis, Analysis.business_id == Business.id)
                          .group_by(Business.user_id)).all())
    sess = dict(db.execute(select(RefreshSession.user_id, func.count()).where(RefreshSession.revoked_at.is_(None),
                                                                              RefreshSession.expires_at > now)
                           .group_by(RefreshSession.user_id)).all())
    out = []
    for u in db.scalars(select(User).order_by(User.created_at)):
        out.append({"id": u.id, "alias": alias(u.id), "role": u.role, "status": u.status, "created_at": u.created_at.isoformat(),
                    "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
                    "locked": bool(u.locked_until and u.locked_until > now), "businesses": biz.get(u.id, 0),
                    "analyses": ana.get(u.id, 0), "active_sessions": sess.get(u.id, 0), "is_me": u.id == admin.id})
    return out


def _target(db: Session, admin: User, user_id: str) -> User:
    u = db.get(User, user_id)
    if u is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Compte introuvable.")
    if u.id == admin.id:
        raise HTTPException(status.HTTP_409_CONFLICT, "Vous ne pouvez pas modifier votre propre compte administrateur.")
    return u


@router.post("/users/{user_id}/suspend")
def suspend_user(user_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    u = _target(db, admin, user_id)
    if u.status == "SUSPENDED":
        raise HTTPException(status.HTTP_409_CONFLICT, "Ce compte est déjà suspendu.")
    u.status = "SUSPENDED"
    now = utcnow()
    revoked = 0
    for s in db.scalars(select(RefreshSession).where(RefreshSession.user_id == u.id, RefreshSession.revoked_at.is_(None))):
        s.revoked_at = now
        revoked += 1
    audit(db, admin.id, "admin.user_suspended", target=alias(u.id), details={"sessions_revoked": revoked})
    db.commit()
    return {"id": u.id, "status": u.status, "sessions_revoked": revoked}


@router.post("/users/{user_id}/reactivate")
def reactivate_user(user_id: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    u = _target(db, admin, user_id)
    if u.status != "SUSPENDED":
        raise HTTPException(status.HTTP_409_CONFLICT, "Seul un compte suspendu peut être réactivé.")
    u.status = "ACTIVE" if u.email_verified_at else "PENDING_EMAIL"
    u.failed_login_count, u.locked_until = 0, None
    audit(db, admin.id, "admin.user_reactivated", target=alias(u.id))
    db.commit()
    return {"id": u.id, "status": u.status}


@router.get("/alerts")
def security_alerts(days: int = 30, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    since = utcnow() - timedelta(days=max(1, min(days, 365)))
    rows = db.scalars(select(AuditLog).where(AuditLog.action.in_(ALERT_ACTIONS), AuditLog.created_at >= since)
                      .order_by(AuditLog.id.desc()).limit(200))
    out = []
    for e in rows:
        actor = alias(e.actor) if len(e.actor) == 36 else e.actor
        severity = "haute" if e.action in ("session.reuse_detected", "user.locked") else "moyenne" if e.action.startswith("admin.") or "refused" in e.action else "basse"
        out.append({"id": e.id, "at": e.created_at.isoformat(), "action": e.action, "label": ALERT_ACTIONS[e.action],
                    "account": actor, "severity": severity})
    return out


@router.get("/audit/verify")
def verify_audit(admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    ok, first_bad = verify_chain(db)
    total = db.scalar(select(func.count()).select_from(AuditLog)) or 0
    audit(db, admin.id, "admin.audit_verified", details={"intact": ok, "entries": total})
    db.commit()
    return {"intact": ok, "first_altered_id": first_bad, "entries": total, "checked_at": utcnow().isoformat()}
