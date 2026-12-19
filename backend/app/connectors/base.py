"""Socle commun des connecteurs : appels HTTP (httpx), délais, erreurs et cache SQLite."""
from __future__ import annotations

import asyncio
import hashlib
import json
import logging
from datetime import timedelta
from typing import Any

import httpx
from sqlalchemy import delete

from app.config import get_settings
from app.database import SessionLocal, utcnow
from app.models import CacheEntry

log = logging.getLogger("localboost.connectors")


class ExternalServiceError(Exception):
    """Un service externe est indisponible, trop lent, ou a refusé la requête."""

    def __init__(self, service: str, message: str):
        super().__init__(f"{service} : {message}")
        self.service = service
        self.message = message


class NotConfiguredError(ExternalServiceError):
    """Clé API ou configuration absente."""


def cache_key(source: str, *parts: Any) -> str:
    raw = json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str)
    return f"{source}:{hashlib.sha256(raw.encode()).hexdigest()[:40]}"


def cache_get(key: str) -> Any | None:
    with SessionLocal() as db:
        entry = db.get(CacheEntry, key)
        if entry and entry.expires_at > utcnow():
            return entry.payload_json
    return None


def cache_set(key: str, source: str, payload: Any, ttl_days: float) -> None:
    with SessionLocal() as db:
        db.merge(CacheEntry(key=key, source=source, payload_json=payload, fetched_at=utcnow(),
                            expires_at=utcnow() + timedelta(days=ttl_days)))
        db.execute(delete(CacheEntry).where(CacheEntry.expires_at < utcnow()))
        db.commit()


async def request_json(service: str, method: str, url: str, *, retries: int = 1, **kwargs) -> Any:
    """Appel HTTP avec délai d'attente, une nouvelle tentative sur erreur réseau ou 5xx/429, erreurs explicites."""
    timeout = kwargs.pop("timeout", get_settings().external_timeout_s)
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.request(method, url, **kwargs)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            if resp.status_code >= 400:
                raise ExternalServiceError(service, f"réponse HTTP {resp.status_code}")
            return resp.json()
        except httpx.TimeoutException as exc:
            last = exc
            msg = "délai d'attente dépassé"
        except httpx.HTTPError as exc:
            last = exc
            msg = f"erreur réseau ({exc.__class__.__name__})"
        except ValueError:
            raise ExternalServiceError(service, "réponse illisible (JSON invalide)")
        if attempt < retries:
            await asyncio.sleep(1.0)
    log.warning("%s indisponible : %s", service, last)
    raise ExternalServiceError(service, msg)
