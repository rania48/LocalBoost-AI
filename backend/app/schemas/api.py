"""Schémas des requêtes et réponses de l'API métier."""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class BusinessCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=2, max_length=255, description="Adresse ou quartier")
    city: str = Field(default="", max_length=120)
    service_type: str = Field(min_length=2, max_length=120)
    avg_price: float | None = Field(default=None, ge=0, le=100000)
    highlights: str = Field(default="", max_length=500)


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    address: str | None = Field(default=None, min_length=2, max_length=255)
    city: str | None = Field(default=None, max_length=120)
    service_type: str | None = Field(default=None, min_length=2, max_length=120)
    avg_price: float | None = Field(default=None, ge=0, le=100000)
    highlights: str | None = Field(default=None, max_length=500)


class InstagramStatus(BaseModel):
    connected: bool
    is_demo: bool = False
    connected_at: datetime | None = None
    scopes: str = ""


class BusinessOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    address: str
    city: str
    service_type: str
    avg_price: float | None
    highlights: str
    lat: float | None
    lon: float | None
    geocode_source: str | None
    created_at: datetime
    instagram: InstagramStatus | None = None


class AnalysisCreate(BaseModel):
    language: Literal["fr", "ar"] = "fr"


class NicheUpdate(BaseModel):
    label: str = Field(min_length=3, max_length=200)
    justification: str | None = Field(default=None, max_length=800)


class PostResultIn(BaseModel):
    promo_uses: int = Field(ge=0, le=100000)
    views: int | None = Field(default=None, ge=0)
    likes: int | None = Field(default=None, ge=0)
    comments: int | None = Field(default=None, ge=0)
    shares: int | None = Field(default=None, ge=0)


class RegenerateIn(BaseModel):
    language: Literal["fr", "ar"] = "fr"
    parent_plan_id: str | None = None   # planning évalué dont on reprend les consignes du bilan


class NicheDecisionIn(BaseModel):
    decision: Literal["valider", "reviser"]
    label: str | None = Field(default=None, min_length=3, max_length=200)
    justification: str | None = Field(default=None, max_length=800)


class InstagramCode(BaseModel):
    code: str = Field(min_length=5, max_length=2048)
    state: str = Field(min_length=10, max_length=2048)
