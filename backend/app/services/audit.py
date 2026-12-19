"""Journal d'audit chaîné par hash : toute modification d'une entrée est détectable."""
from __future__ import annotations

import hashlib
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import utcnow
from app.models import AuditLog


def _digest(prev_hash: str, actor: str, action: str, target: str, details: dict, created_at: str) -> str:
    body = json.dumps([prev_hash, actor, action, target, details, created_at], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(body.encode()).hexdigest()


def audit(db: Session, actor: str, action: str, target: str = "", details: dict | None = None) -> AuditLog:
    """Ajoute une entrée. Ne jamais y mettre de mot de passe, jeton ou e-mail en clair."""
    details = details or {}
    last = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(1)).first()
    prev = last.entry_hash if last else ""
    now = utcnow()
    entry = AuditLog(actor=actor, action=action, target=target, details=details, created_at=now, prev_hash=prev)
    entry.entry_hash = _digest(prev, actor, action, target, details, now.isoformat())
    db.add(entry)
    db.flush()
    return entry


def verify_chain(db: Session) -> tuple[bool, int | None]:
    """Retourne (intègre, id de la première entrée altérée)."""
    prev = ""
    for e in db.scalars(select(AuditLog).order_by(AuditLog.id)):
        expected = _digest(prev, e.actor, e.action, e.target, e.details, e.created_at.isoformat())
        if e.prev_hash != prev or e.entry_hash != expected:
            return False, e.id
        prev = e.entry_hash
    return True, None
