"""Agent 6 — Performance Analyst : analyse le compte Instagram connecté (lecture seule).

Tous les indicateurs sont calculés avec pandas. Taux d'engagement = (likes + commentaires + partages) / vues × 100,
calculé seulement quand les vues sont supérieures à zéro. Sans compte connecté : connected=False, rien n'est inventé.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from app.agents.common import AgentError, provenance
from app.connectors import gateway
from app.connectors.base import ExternalServiceError
from app.schemas.agents import FormatStat, PerformanceOut

AGENT = "Performance Analyst"


@dataclass
class InstagramAccess:
    access_token: str | None
    ig_user_id: str | None
    is_demo: bool


def engagement_rate(likes, comments, shares, views) -> float | None:
    if views is None or pd.isna(views) or views <= 0:
        return None
    total = sum(0 if (v is None or pd.isna(v)) else v for v in (likes, comments, shares))
    return round(total / views * 100, 2)


def format_label(media_type: str | None, product: str | None) -> str:
    if product == "REELS":
        return "Reel"
    return {"CAROUSEL_ALBUM": "Carrousel", "VIDEO": "Vidéo", "IMAGE": "Photo"}.get(media_type or "", "Autre")


def analyze_media(media: list[dict]) -> dict:
    rows = []
    for m in media:
        ins = m.get("insights", {})
        rows.append({"id": m.get("id"), "caption": (m.get("caption") or "")[:120], "format": format_label(m.get("media_type"), m.get("media_product_type")),
                     "timestamp": m.get("timestamp"), "views": ins.get("views"), "likes": ins.get("likes"),
                     "comments": ins.get("comments"), "shares": ins.get("shares")})
    df = pd.DataFrame(rows)
    if df.empty:
        return {"posts": 0}
    for col in ("views", "likes", "comments", "shares"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["engagement_rate"] = [engagement_rate(r.likes, r.comments, r.shares, r.views) for r in df.itertuples()]
    df["hour"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True).dt.hour

    def group(key: str) -> list[FormatStat]:
        g = df.dropna(subset=[key]).groupby(key)
        stats = [FormatStat(key=str(int(k)) if key == "hour" else str(k), posts=len(sub),
                            avg_views=None if sub["views"].isna().all() else round(float(sub["views"].mean()), 1),
                            avg_engagement_rate=None if sub["engagement_rate"].isna().all() else round(float(sub["engagement_rate"].mean()), 2))
                 for k, sub in g]
        return sorted(stats, key=lambda s: -(s.avg_engagement_rate or 0))

    by_format, by_hour = group("format"), group("hour")
    rated = df.dropna(subset=["engagement_rate"]).sort_values("engagement_rate", ascending=False)
    return {"posts": len(df),
            "avg_engagement_rate": None if rated.empty else round(float(rated["engagement_rate"].mean()), 2),
            "by_format": by_format, "by_hour": by_hour,
            "best_format": by_format[0].key if by_format and by_format[0].avg_engagement_rate is not None else None,
            "best_hour": int(by_hour[0].key) if by_hour and by_hour[0].avg_engagement_rate is not None else None,
            "top_posts": rated.head(3)[["id", "caption", "format", "views", "engagement_rate"]].to_dict("records")}


async def run(access: InstagramAccess | None, seed: str) -> PerformanceOut:
    if access is None:
        return PerformanceOut(connected=False, message="Instagram n'est pas connecté : analyse des performances non réalisée.")
    try:
        stats = await gateway.instagram_stats(access.access_token, access.ig_user_id, seed, access.is_demo)
    except ExternalServiceError as exc:
        raise AgentError(AGENT, exc.message)
    res = analyze_media(stats["media"])
    demo = bool(stats.get("demo"))
    return PerformanceOut(
        connected=True, message="Données de démonstration" if demo else "",
        posts_analyzed=res["posts"], avg_engagement_rate=res.get("avg_engagement_rate"), best_format=res.get("best_format"),
        best_hour=res.get("best_hour"), by_format=res.get("by_format", []), by_hour=res.get("by_hour", []),
        top_posts=res.get("top_posts", []), demographics=stats.get("demographics", {}),
        followers=(stats.get("profile") or {}).get("followers_count"),
        provenance=provenance("Démonstration (données fictives)" if demo else "API Instagram officielle (lecture seule)", demo))
