"""Connecteur Instagram officiel (Instagram API with Instagram Login), en lecture seule.

Flux : bouton « Connecter Instagram » -> https://www.instagram.com/oauth/authorize (l'utilisateur se connecte
lui-même chez Instagram) -> code -> jeton court (api.instagram.com/oauth/access_token) -> jeton long de 60 jours
(graph.instagram.com/access_token, grant_type=ig_exchange_token). Les jetons sont chiffrés en base (AES-256-GCM).
"""
from __future__ import annotations

from urllib.parse import urlencode

from app.config import get_settings
from app.connectors.base import ExternalServiceError, NotConfiguredError, request_json

AUTHORIZE_URL = "https://www.instagram.com/oauth/authorize"
SHORT_TOKEN_URL = "https://api.instagram.com/oauth/access_token"
GRAPH = "https://graph.instagram.com"
API_VERSION = "v26.0"
SCOPES = "instagram_business_basic,instagram_business_manage_insights"  # lecture seule


def is_configured() -> bool:
    s = get_settings()
    return bool(s.instagram_app_id and s.instagram_app_secret and s.instagram_redirect_uri)


def authorize_url(state: str) -> str:
    s = get_settings()
    if not is_configured():
        raise NotConfiguredError("Instagram", "INSTAGRAM_APP_ID, INSTAGRAM_APP_SECRET ou INSTAGRAM_REDIRECT_URI absent")
    return f"{AUTHORIZE_URL}?" + urlencode({"client_id": s.instagram_app_id, "redirect_uri": s.instagram_redirect_uri,
                                            "response_type": "code", "scope": SCOPES, "state": state})


async def exchange_code(code: str) -> dict:
    """Retourne {access_token, user_id, expires_in}."""
    s = get_settings()
    code = code.split("#_")[0]  # Instagram ajoute « #_ » à la fin du code
    short = await request_json("Instagram", "POST", SHORT_TOKEN_URL, retries=0, data={
        "client_id": s.instagram_app_id, "client_secret": s.instagram_app_secret, "grant_type": "authorization_code",
        "redirect_uri": s.instagram_redirect_uri, "code": code})
    long = await request_json("Instagram", "GET", f"{GRAPH}/access_token", retries=0, params={
        "grant_type": "ig_exchange_token", "client_secret": s.instagram_app_secret, "access_token": short["access_token"]})
    return {"access_token": long["access_token"], "user_id": str(short.get("user_id", "")),
            "expires_in": int(long.get("expires_in", 0))}


async def get_profile(token: str) -> dict:
    return await request_json("Instagram", "GET", f"{GRAPH}/{API_VERSION}/me",
                              params={"fields": "user_id,username,account_type,followers_count,media_count", "access_token": token})


async def get_media(token: str, limit: int = 25) -> list[dict]:
    data = await request_json("Instagram", "GET", f"{GRAPH}/{API_VERSION}/me/media", params={
        "fields": "id,caption,media_type,media_product_type,timestamp,like_count,comments_count,permalink",
        "limit": limit, "access_token": token})
    return data.get("data", [])


async def get_media_insights(token: str, media_id: str) -> dict:
    """{views, reach, likes, comments, shares, saved} quand Instagram les fournit ; valeurs absentes = None."""
    try:
        data = await request_json("Instagram", "GET", f"{GRAPH}/{API_VERSION}/{media_id}/insights", retries=0,
                                  params={"metric": "views,reach,likes,comments,shares,saved", "access_token": token})
    except ExternalServiceError:
        return {}
    out = {}
    for m in data.get("data", []):
        values = m.get("values") or [{}]
        out[m.get("name")] = (m.get("total_value") or {}).get("value", values[0].get("value"))
    return out


async def get_follower_demographics(token: str, ig_user_id: str, breakdown: str) -> list[dict]:
    """Répartition agrégée des abonnés (age, city, gender). Peut être indisponible pour les petits comptes."""
    try:
        data = await request_json("Instagram", "GET", f"{GRAPH}/{API_VERSION}/{ig_user_id}/insights", retries=0, params={
            "metric": "follower_demographics", "period": "lifetime", "metric_type": "total_value",
            "breakdown": breakdown, "access_token": token})
    except ExternalServiceError:
        return []
    rows = []
    for m in data.get("data", []):
        for b in (m.get("total_value") or {}).get("breakdowns", []):
            for r in b.get("results", []):
                rows.append({"key": ",".join(r.get("dimension_values", [])), "value": r.get("value", 0)})
    return sorted(rows, key=lambda r: -r["value"])
