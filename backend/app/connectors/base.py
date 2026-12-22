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


async def request_json(service: str, method: str, url: str, *, retries: int = 1, backoff: float = 1.5,
                       retry_on_timeout: bool = True, **kwargs) -> Any:
    """Appel HTTP avec délai d'attente, une nouvelle tentative sur erreur réseau ou 5xx/429, erreurs explicites."""
    timeout = kwargs.pop("timeout", get_settings().external_timeout_s)
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.request(method, url, **kwargs)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = backoff * (2 ** attempt)  # backoff exponentiel : 1,5 s, 3 s, 6 s…
                if resp.status_code == 429:  # quota par minute (Groq, Gemini) : on respecte Retry-After, plafonné à 30 s
                    try:
                        wait = max(wait, min(float(resp.headers.get("retry-after", wait)), 30.0))
                    except ValueError:
                        pass
                log.info("%s : HTTP %s, nouvelle tentative dans %.1f s", service, resp.status_code, wait)
                await asyncio.sleep(wait)
                continue
            if resp.status_code >= 400:
                hint = " (quota du fournisseur atteint)" if resp.status_code == 429 else ""
                raise ExternalServiceError(service, f"réponse HTTP {resp.status_code}{hint}")
            try:
                return resp.json()
            except ValueError:
                # Serveur saturé qui renvoie une page HTML (fréquent avec Overpass) : on retente comme une erreur 5xx
                snippet = " ".join(resp.text[:160].split())
                log.warning("%s : réponse non JSON (HTTP %s) : %s", service, resp.status_code, snippet)
                if attempt < retries:
                    await asyncio.sleep(backoff * (2 ** attempt))
                    continue
                busy = any(w in resp.text.lower() for w in ("rate_limited", "too many", "timeout", "busy", "dispatcher"))
                raise ExternalServiceError(service, "serveur saturé, réessayez plus tard" if busy else "réponse illisible (JSON invalide)")
        except httpx.TimeoutException as exc:
            last = exc
            msg = "délai d'attente dépassé"
            if not retry_on_timeout:
                break
        except httpx.HTTPError as exc:
            last = exc
            msg = f"erreur réseau ({exc.__class__.__name__})"
        if attempt < retries:
            await asyncio.sleep(1.0)
    log.warning("%s indisponible : %s", service, last)
    raise ExternalServiceError(service, msg)
