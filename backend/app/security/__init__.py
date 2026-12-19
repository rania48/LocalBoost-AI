"""Sécurité : hachage Argon2id, JWT, chiffrement AES-256-GCM, jetons à usage unique, limitation de débit."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import threading
import time
from collections import deque
from datetime import timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import get_settings
from app.database import utcnow

# --- Mots de passe : Argon2id (paramètres par défaut d'argon2-cffi, conformes aux recommandations OWASP) ---
_ph = PasswordHasher()  # type Argon2id par défaut


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


# Faux hash pour égaliser le temps de réponse quand le compte n'existe pas
DUMMY_HASH = _ph.hash("compte-inexistant-" + secrets.token_hex(8))


def password_problems(password: str) -> list[str]:
    s = get_settings()
    problems = []
    if len(password) < s.min_password_length:
        problems.append(f"Le mot de passe doit contenir au moins {s.min_password_length} caractères.")
    if password.lower() in _COMMON:
        problems.append("Ce mot de passe est trop courant.")
    return problems


_COMMON = {"motdepasse123", "password1234", "123456789012", "azertyuiop12", "qwertyuiop12", "000000000000", "motdepasse1234"}


# --- Chiffrement AES-256-GCM ---
def encrypt(plaintext: str) -> str:
    key = get_settings().encryption_key_bytes()
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode(), None)
    return base64.b64encode(nonce + ct).decode()


def decrypt(token: str) -> str:
    key = get_settings().encryption_key_bytes()
    raw = base64.b64decode(token)
    return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode()


def email_index(email: str) -> str:
    """Index aveugle HMAC-SHA256 : retrouver un e-mail sans le déchiffrer."""
    key = get_settings().email_hash_key.encode()
    return hmac.new(key, email.strip().lower().encode(), hashlib.sha256).hexdigest()


# --- Jetons opaques (liens e-mail, rafraîchissement) ---
def new_opaque_token() -> tuple[str, str]:
    """Retourne (jeton en clair, hash SHA-256). Seul le hash est stocké."""
    token = secrets.token_urlsafe(32)  # 256 bits
    return token, sha256(token)


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


# --- JWT d'accès (15 minutes) ---
def create_access_token(user_id: str, role: str) -> str:
    s = get_settings()
    now = utcnow()
    payload = {"sub": user_id, "role": role, "type": "access", "iat": now, "exp": now + timedelta(minutes=s.access_token_minutes)}
    return jwt.encode(payload, s.jwt_secret, algorithm="HS256")


def decode_access_token(token: str) -> dict:
    payload = jwt.decode(token, get_settings().jwt_secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("type de jeton invalide")
    return payload


# --- Limitation de débit en mémoire (fenêtre glissante) ---
class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, limit: int, window_s: float) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits.setdefault(key, deque())
            while q and now - q[0] > window_s:
                q.popleft()
            if len(q) >= limit:
                return False
            q.append(now)
            return True

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


rate_limiter = RateLimiter()
