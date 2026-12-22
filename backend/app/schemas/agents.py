"""Contrats d'entrée et de sortie des agents (validés par Pydantic)."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Provenance(BaseModel):
    source: str
    collected_at: str
    demo: bool = False


class BusinessIn(BaseModel):
    id: str = ""
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=1, max_length=255)
    city: str = ""
    service_type: str = Field(min_length=1, max_length=120)
    avg_price: float | None = None
    highlights: str = ""
    lat: float | None = None
    lon: float | None = None


# --- Agent 1 : Geo-Zone ---
class Place(BaseModel):
    name: str
    category: str
    lat: float
    lon: float
    distance_m: int


class AudienceProfile(BaseModel):
    label: str
    weight: float
    evidence: str


class ZoneOut(BaseModel):
    radius_m: int = 1000
    counts: dict[str, int]
    places: list[Place]
    profiles: list[AudienceProfile]
    provenance: Provenance


# --- Agent 2 : Competitor ---
class Competitor(BaseModel):
    name: str
    lat: float
    lon: float
    distance_m: int
    website: str | None = None
    instagram: str | None = None
    facebook: str | None = None


class CompetitorsOut(BaseModel):
    supported: bool = True
    count: int
    nearest_m: int | None
    online_presence_rate: float | None
    competitors: list[Competitor]
    opportunities: list[str]
    provenance: Provenance


# --- Agents 3 et 5 : Reputation, Trend ---
class SourceRef(BaseModel):
    title: str
    url: str
    published_date: str | None = None


class Point(BaseModel):
    text: str = Field(min_length=2, max_length=300)
    source_url: str


class ReputationOut(BaseModel):
    found: bool
    summary: str
    strengths: list[Point] = []
    weaknesses: list[Point] = []
    sources: list[SourceRef] = []
    generator: str
    provenance: Provenance


class Trend(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    description: str = Field(max_length=400)
    format: str = ""
    source_url: str


class TrendsOut(BaseModel):
    found: bool
    trends: list[Trend] = []
    sources: list[SourceRef] = []
    generator: str
    provenance: Provenance


# --- Agent 4 : Calendar ---
class Occasion(BaseModel):
    date: str
    name: str
    kind: Literal["nationale", "religieuse", "saisonniere"]
    idea: str
    approximate: bool = False


class CalendarOut(BaseModel):
    start: str
    end: str
    occasions: list[Occasion]
    provenance: Provenance


# --- Agent 6 : Performance Analyst ---
class FormatStat(BaseModel):
    key: str
    posts: int
    avg_views: float | None
    avg_engagement_rate: float | None


class PerformanceOut(BaseModel):
    connected: bool
    message: str = ""
    posts_analyzed: int = 0
    avg_engagement_rate: float | None = None
    best_format: str | None = None
    best_hour: int | None = None
    by_format: list[FormatStat] = []
    by_hour: list[FormatStat] = []
    top_posts: list[dict] = []
    demographics: dict[str, list[dict]] = {}
    followers: int | None = None
    provenance: Provenance | None = None


# --- Agent 7 : Audience Discovery ---
class NicheItem(BaseModel):
    rank: int = Field(ge=1, le=2)
    label: str = Field(min_length=3, max_length=200)
    score: int = Field(ge=0, le=100)
    justification: str = Field(min_length=10, max_length=800)
    evidence: list[str] = Field(default_factory=list)


class NicheOut(BaseModel):
    niches: list[NicheItem]
    generator: str

    @field_validator("niches")
    @classmethod
    def two_niches(cls, v: list[NicheItem]) -> list[NicheItem]:
        if len(v) != 2 or sorted(n.rank for n in v) != [1, 2]:
            raise ValueError("exactement deux niches (rang 1 et rang 2) sont attendues")
        return sorted(v, key=lambda n: n.rank)


# --- Agent 8 : Content Creator ---
DAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]


class PostItem(BaseModel):
    day: str
    time: str = Field(pattern=r"^\d{2}:\d{2}$")
    platform: Literal["instagram", "tiktok"]
    format: str = Field(min_length=2, max_length=32)
    idea: str = Field(min_length=5, max_length=300)
    hook: str = Field(min_length=3, max_length=200)
    script: str = Field(min_length=10, max_length=1200)
    caption: str = Field(min_length=10, max_length=2200)
    hashtags: list[str] = Field(min_length=3, max_length=15)
    location_tag: str = Field(min_length=2, max_length=255)
    cta: str = Field(min_length=3, max_length=300)
    promo_code: str = ""
    justification: str = Field(min_length=10, max_length=800)

    @field_validator("day")
    @classmethod
    def valid_day(cls, v: str) -> str:
        v = v.strip().capitalize()
        if v not in DAYS:
            raise ValueError(f"jour invalide : {v}")
        return v

    @field_validator("platform", mode="before")
    @classmethod
    def normalize_platform(cls, v: object) -> object:
        # « Instagram », « TikTok », « Instagram Reel »… : variantes fréquentes des petits modèles, ramenées à la valeur attendue
        t = str(v).strip().lower().replace(" ", "")
        return "tiktok" if "tiktok" in t else "instagram" if ("instagram" in t or t == "ig") else v

    @field_validator("time", mode="before")
    @classmethod
    def normalize_time(cls, v: object) -> object:
        import re
        m = re.fullmatch(r"\s*(\d{1,2})\s*[:hH]\s*(\d{2})?\s*", str(v))
        return f"{int(m.group(1)):02d}:{m.group(2) or '00'}" if m else v

    @field_validator("hashtags")
    @classmethod
    def normalize_tags(cls, v: list[str]) -> list[str]:
        return [t if t.startswith("#") else f"#{t}" for t in (x.strip().replace(" ", "") for x in v) if len(t) > 1]


class PlanOut(BaseModel):
    language: Literal["fr", "ar"] = "fr"
    posts: list[PostItem]
    generator: str

    @field_validator("posts")
    @classmethod
    def seven_posts(cls, v: list[PostItem]) -> list[PostItem]:
        if len(v) != 7:
            raise ValueError(f"7 publications attendues, {len(v)} reçues")
        if len({p.day for p in v}) != 7:
            raise ValueError("une publication par jour de la semaine est attendue")
        if not {"instagram", "tiktok"} <= {p.platform for p in v}:
            raise ValueError("le planning doit couvrir Instagram et TikTok")
        return sorted(v, key=lambda p: DAYS.index(p.day))


# --- Agent 9 : Performance Checker ---
class PostScore(BaseModel):
    post_id: str
    day: str
    platform: str
    format: str
    promo_uses: int
    views: int | None
    engagement_rate: float | None
    score: float


class ReviewOut(BaseModel):
    has_data: bool
    total_promo_uses: int
    avg_engagement_rate: float | None = None
    scores: list[PostScore]
    best_posts: list[str]
    weak_posts: list[str]
    niche_confirmed: bool
    summary: str
    recommendations: list[str]
    instructions_for_next: list[str]
    generator: str
