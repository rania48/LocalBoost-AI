"""Dépendances communes : utilisateur courant, contrôle de propriété, limitation de débit."""
from __future__ import annotations

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, Business, ContentPlan, PlannedPost, User
from app.security import decode_access_token, rate_limiter, sha256

bearer = HTTPBearer(auto_error=False)


def client_key(request: Request) -> str:
    ip = request.client.host if request.client else "inconnu"
    return sha256(ip)[:16]  # adresse IP hachée, jamais stockée en clair


def rate_limit(limit: int, window_s: float, scope: str):
    def _dep(request: Request) -> None:
        if not rate_limiter.allow(f"{scope}:{client_key(request)}", limit, window_s):
            raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Trop de requêtes. Réessayez dans un instant.")
    return _dep


def current_user(creds: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    if creds is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentification requise.")
    try:
        payload = decode_access_token(creds.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée ou invalide.")
    user = db.get(User, payload["sub"])
    if user is None or user.status != "ACTIVE":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Compte inactif.")
    return user


_NOT_FOUND = HTTPException(status.HTTP_404_NOT_FOUND, "Ressource introuvable.")


# Contrôle de propriété : toute ressource d'un autre utilisateur répond 404 (on ne révèle pas son existence).
def owned_business(db: Session, user: User, business_id: str) -> Business:
    b = db.get(Business, business_id)
    if b is None or b.user_id != user.id:
        raise _NOT_FOUND
    return b


def owned_analysis(db: Session, user: User, analysis_id: str) -> Analysis:
    a = db.get(Analysis, analysis_id)
    if a is None:
        raise _NOT_FOUND
    owned_business(db, user, a.business_id)
    return a


def owned_plan(db: Session, user: User, plan_id: str) -> ContentPlan:
    p = db.get(ContentPlan, plan_id)
    if p is None:
        raise _NOT_FOUND
    owned_analysis(db, user, p.analysis_id)
    return p


def owned_post(db: Session, user: User, post_id: str) -> PlannedPost:
    post = db.get(PlannedPost, post_id)
    if post is None:
        raise _NOT_FOUND
    owned_plan(db, user, post.plan_id)
    return post
