"""Authentification : inscription, confirmation, connexion, sessions, mot de passe, suppression du compte."""
from __future__ import annotations

import logging
import uuid
from datetime import timedelta

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import client_key, current_user, rate_limit
from app.config import get_settings
from app.database import get_db, utcnow
from app.models import EmailToken, RefreshSession, User
from app.schemas.auth import (AccessOut, ChangePasswordIn, DeleteAccountIn, ForgotIn, LoginIn, MeOut, MessageOut, RegisterIn,
                              ResetIn, SessionOut, TokenIn)
from app.security import (DUMMY_HASH, create_access_token, decrypt, email_index, encrypt, hash_password, new_opaque_token,
                          password_problems, sha256, verify_password)
from app.services.audit import audit
from app.services.email import (EmailNotConfigured, EmailSendError, confirmation_email, mask_email, reset_email,
                                send_email)

router = APIRouter(prefix="/api/auth", tags=["Authentification"])
REFRESH_COOKIE = "lb_refresh"
GENERIC_REGISTER = "Si l'adresse est valide, un e-mail de confirmation vient d'être envoyé."
BAD_CREDENTIALS = HTTPException(status.HTTP_401_UNAUTHORIZED, "Adresse e-mail ou mot de passe incorrect.")
log = logging.getLogger("localboost.auth")


def _deliver(to: str, subject_body: tuple[str, str], kind: str) -> None:
    """Envoie l'e-mail ; une panne SMTP devient une erreur 503 claire (jamais un faux succès)."""
    try:
        send_email(to, *subject_body, kind=kind)
    except EmailNotConfigured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "L'envoi d'e-mails n'est pas configuré sur ce serveur. Contactez l'administrateur.") from None
    except EmailSendError:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE,
                            "L'e-mail n'a pas pu être envoyé pour le moment. Réessayez dans quelques minutes.") from None


def _set_refresh_cookie(response: Response, token: str) -> None:
    s = get_settings()
    response.set_cookie(REFRESH_COOKIE, token, max_age=s.refresh_token_days * 86400, httponly=True,
                        secure=s.is_production, samesite="strict", path="/api/auth")


def _issue_tokens(db: Session, user: User, response: Response, request: Request, family_id: str | None = None) -> AccessOut:
    s = get_settings()
    raw, hashed = new_opaque_token()
    sess = RefreshSession(user_id=user.id, family_id=family_id or str(uuid.uuid4()), token_hash=hashed,
                          expires_at=utcnow() + timedelta(days=s.refresh_token_days),
                          user_agent=(request.headers.get("user-agent") or "")[:255])
    db.add(sess)
    db.flush()
    _set_refresh_cookie(response, raw)
    return AccessOut(access_token=create_access_token(user.id, user.role), expires_in=s.access_token_minutes * 60)


def _new_email_token(db: Session, user: User, kind: str) -> str:
    s = get_settings()
    raw, hashed = new_opaque_token()
    ttl = timedelta(hours=s.confirm_token_hours) if kind == "confirm" else timedelta(minutes=s.reset_token_minutes)
    db.add(EmailToken(user_id=user.id, kind=kind, token_hash=hashed, expires_at=utcnow() + ttl))
    return raw


def _consume_email_token(db: Session, token: str, kind: str) -> EmailToken:
    et = db.scalar(select(EmailToken).where(EmailToken.token_hash == sha256(token), EmailToken.kind == kind))
    if et is None or et.used_at is not None or et.expires_at < utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Lien invalide, expiré ou déjà utilisé.")
    et.used_at = utcnow()
    return et


@router.post("/register", response_model=MessageOut, status_code=202,
             dependencies=[Depends(rate_limit(10, 3600, "register"))])
def register(body: RegisterIn, db: Session = Depends(get_db)) -> MessageOut:
    problems = password_problems(body.password)
    if problems:
        raise HTTPException(422, " ".join(problems))
    idx = email_index(body.email)
    existing = db.scalar(select(User).where(User.email_hash == idx))
    if existing is None:
        user = User(email_enc=encrypt(body.email.strip().lower()), email_hash=idx, password_hash=hash_password(body.password))
        db.add(user)
        db.flush()
        token = _new_email_token(db, user, "confirm")
        audit(db, user.id, "user.registered")
        db.commit()
        _deliver(body.email, confirmation_email(f"{get_settings().frontend_url}/confirmer?token={token}"), "confirmation")
    elif existing.status == "PENDING_EMAIL":
        # Inscription répétée d'un compte jamais confirmé : nouveau lien (le mot de passe initial reste celui du compte).
        hash_password(body.password)
        token = _new_email_token(db, existing, "confirm")
        db.commit()
        _deliver(body.email, confirmation_email(f"{get_settings().frontend_url}/confirmer?token={token}"), "confirmation")
    else:
        hash_password(body.password)  # même coût de calcul : la réponse ne révèle pas si l'adresse existe
    return MessageOut(message=GENERIC_REGISTER)


@router.post("/confirm", response_model=MessageOut)
def confirm_email(body: TokenIn, db: Session = Depends(get_db)) -> MessageOut:
    et = _consume_email_token(db, body.token, "confirm")
    user = db.get(User, et.user_id)
    if user.status == "PENDING_EMAIL":
        user.status, user.email_verified_at = "ACTIVE", utcnow()
    audit(db, user.id, "user.email_confirmed")
    db.commit()
    return MessageOut(message="Adresse confirmée. Vous pouvez vous connecter.")


@router.post("/resend-confirmation", response_model=MessageOut, status_code=202,
             dependencies=[Depends(rate_limit(3, 3600, "resend"))])
def resend_confirmation(body: ForgotIn, db: Session = Depends(get_db)) -> MessageOut:
    user = db.scalar(select(User).where(User.email_hash == email_index(body.email)))
    if user and user.status == "PENDING_EMAIL":
        token = _new_email_token(db, user, "confirm")
        db.commit()
        _deliver(body.email, confirmation_email(f"{get_settings().frontend_url}/confirmer?token={token}"), "confirmation")
    return MessageOut(message=GENERIC_REGISTER)


@router.post("/login", response_model=AccessOut, dependencies=[Depends(rate_limit(20, 300, "login"))])
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)) -> AccessOut:
    s = get_settings()
    user = db.scalar(select(User).where(User.email_hash == email_index(body.email)))
    if user is None:
        verify_password(DUMMY_HASH, body.password)
        log.info("Connexion refusée : aucun compte pour %s.", mask_email(body.email))
        audit(db, "", "login.unknown_account", details={"ip": client_key(request)})
        db.commit()
        raise BAD_CREDENTIALS
    now = utcnow()
    if user.locked_until and user.locked_until > now:
        log.info("Connexion refusée : compte %s verrouillé.", user.id[:8])
        raise HTTPException(status.HTTP_423_LOCKED, "Compte temporairement verrouillé après plusieurs échecs. Réessayez plus tard.")
    if not verify_password(user.password_hash, body.password):
        user.failed_login_count += 1
        if user.failed_login_count >= s.max_failed_logins:
            user.locked_until = now + timedelta(minutes=s.lock_minutes)
            user.failed_login_count = 0
            audit(db, user.id, "user.locked", details={"ip": client_key(request)})
        audit(db, user.id, "login.failed", details={"ip": client_key(request)})
        db.commit()
        log.info("Connexion refusée : mot de passe incorrect pour le compte %s.", user.id[:8])
        raise BAD_CREDENTIALS
    if user.status == "SUSPENDED":
        audit(db, user.id, "login.refused_suspended", details={"ip": client_key(request)})
        db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Ce compte est suspendu. Contactez l'administrateur.")
    if user.status != "ACTIVE":
        log.info("Connexion refusée : adresse du compte %s non confirmée.", user.id[:8])
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Confirmez d'abord votre adresse e-mail (lien reçu par e-mail).")
    user.failed_login_count, user.locked_until, user.last_login_at = 0, None, now
    out = _issue_tokens(db, user, response, request)
    audit(db, user.id, "login.success", details={"ip": client_key(request)})
    db.commit()
    return out


@router.post("/refresh", response_model=AccessOut)
def refresh(request: Request, response: Response, db: Session = Depends(get_db),
            lb_refresh: str | None = Cookie(default=None)) -> AccessOut:
    if not lb_refresh:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session absente.")
    sess = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == sha256(lb_refresh)))
    if sess is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session invalide.")
    now = utcnow()
    if sess.revoked_at is not None:
        # Réutilisation d'un jeton déjà utilisé : vol probable, toute la famille de sessions est révoquée.
        db.execute(update(RefreshSession).where(RefreshSession.family_id == sess.family_id, RefreshSession.revoked_at.is_(None))
                   .values(revoked_at=now))
        audit(db, sess.user_id, "session.reuse_detected", target=sess.family_id)
        db.commit()
        response.delete_cookie(REFRESH_COOKIE, path="/api/auth")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session révoquée par sécurité. Reconnectez-vous.")
    if sess.expires_at < now:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expirée.")
    user = db.get(User, sess.user_id)
    if user is None or user.status != "ACTIVE":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Compte inactif.")
    out = _issue_tokens(db, user, response, request, family_id=sess.family_id)
    sess.revoked_at = now
    sess.replaced_by = db.scalar(select(RefreshSession.id).where(RefreshSession.family_id == sess.family_id)
                                 .order_by(RefreshSession.created_at.desc()).limit(1))
    db.commit()
    return out


@router.post("/logout", response_model=MessageOut)
def logout(response: Response, db: Session = Depends(get_db), lb_refresh: str | None = Cookie(default=None)) -> MessageOut:
    if lb_refresh:
        sess = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == sha256(lb_refresh)))
        if sess and sess.revoked_at is None:
            sess.revoked_at = utcnow()
            audit(db, sess.user_id, "logout")
            db.commit()
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")
    return MessageOut(message="Déconnecté.")


@router.post("/forgot-password", response_model=MessageOut, status_code=202,
             dependencies=[Depends(rate_limit(5, 3600, "forgot"))])
def forgot_password(body: ForgotIn, db: Session = Depends(get_db)) -> MessageOut:
    user = db.scalar(select(User).where(User.email_hash == email_index(body.email)))
    if user and user.status == "ACTIVE":
        token = _new_email_token(db, user, "reset")
        db.commit()
        _deliver(body.email, reset_email(f"{get_settings().frontend_url}/reinitialiser?token={token}"), "réinitialisation")
    return MessageOut(message="Si un compte existe pour cette adresse, un lien de réinitialisation a été envoyé.")


def _revoke_all_sessions(db: Session, user_id: str) -> None:
    db.execute(update(RefreshSession).where(RefreshSession.user_id == user_id, RefreshSession.revoked_at.is_(None))
               .values(revoked_at=utcnow()))


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetIn, db: Session = Depends(get_db)) -> MessageOut:
    problems = password_problems(body.password)
    if problems:
        raise HTTPException(422, " ".join(problems))
    et = _consume_email_token(db, body.token, "reset")
    user = db.get(User, et.user_id)
    user.password_hash = hash_password(body.password)
    user.failed_login_count, user.locked_until = 0, None
    _revoke_all_sessions(db, user.id)
    audit(db, user.id, "password.reset")
    db.commit()
    return MessageOut(message="Mot de passe modifié. Toutes les sessions ont été fermées.")


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(current_user)) -> MeOut:
    return MeOut(id=user.id, email=decrypt(user.email_enc), role=user.role, status=user.status,
                 created_at=user.created_at, last_login_at=user.last_login_at)


@router.post("/change-password", response_model=MessageOut)
def change_password(body: ChangePasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)) -> MessageOut:
    if not verify_password(user.password_hash, body.current_password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe actuel incorrect.")
    problems = password_problems(body.new_password)
    if problems:
        raise HTTPException(422, " ".join(problems))
    user.password_hash = hash_password(body.new_password)
    _revoke_all_sessions(db, user.id)
    audit(db, user.id, "password.changed")
    db.commit()
    return MessageOut(message="Mot de passe modifié. Reconnectez-vous sur vos autres appareils.")


@router.get("/sessions", response_model=list[SessionOut])
def sessions(user: User = Depends(current_user), db: Session = Depends(get_db),
             lb_refresh: str | None = Cookie(default=None)) -> list[SessionOut]:
    current_hash = sha256(lb_refresh) if lb_refresh else ""
    rows = db.scalars(select(RefreshSession).where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None),
                                                   RefreshSession.expires_at > utcnow()).order_by(RefreshSession.created_at.desc()))
    return [SessionOut(id=r.id, created_at=r.created_at, expires_at=r.expires_at, user_agent=r.user_agent,
                       current=r.token_hash == current_hash) for r in rows]


@router.delete("/sessions/{session_id}", response_model=MessageOut)
def revoke_session(session_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> MessageOut:
    sess = db.get(RefreshSession, session_id)
    if sess is None or sess.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Session introuvable.")
    sess.revoked_at = utcnow()
    audit(db, user.id, "session.revoked", target=session_id)
    db.commit()
    return MessageOut(message="Session fermée.")


@router.delete("/account", response_model=MessageOut)
def delete_account(body: DeleteAccountIn, response: Response, user: User = Depends(current_user),
                   db: Session = Depends(get_db)) -> MessageOut:
    if not verify_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Mot de passe incorrect.")
    uid = user.id
    db.delete(user)  # cascade : commerces, comptes connectés (jetons chiffrés), analyses, plannings, sessions
    audit(db, uid, "user.deleted")
    db.commit()
    response.delete_cookie(REFRESH_COOKIE, path="/api/auth")
    return MessageOut(message="Compte et données supprimés définitivement.")
