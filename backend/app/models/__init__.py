"""Tables de la base LocalBoost AI (cahier des charges, section 7) + EmailToken et RefreshSession."""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base, utcnow


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "user"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    email_enc: Mapped[str] = mapped_column(Text)                      # AES-256-GCM
    email_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)  # HMAC-SHA256
    password_hash: Mapped[str] = mapped_column(String(255))           # Argon2id
    role: Mapped[str] = mapped_column(String(16), default="creator")
    status: Mapped[str] = mapped_column(String(24), default="PENDING_EMAIL")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(DateTime)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime)

    businesses: Mapped[list["Business"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    __table_args__ = (
        CheckConstraint("role IN ('creator','admin')", name="ck_user_role"),
        CheckConstraint("status IN ('PENDING_EMAIL','ACTIVE','SUSPENDED')", name="ck_user_status"),
    )


class EmailToken(Base):
    __tablename__ = "email_token"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(16))                    # confirm | reset
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)  # seul le hash est stocké
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[datetime | None] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    __table_args__ = (CheckConstraint("kind IN ('confirm','reset')", name="ck_token_kind"),)


class RefreshSession(Base):
    __tablename__ = "refresh_session"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    family_id: Mapped[str] = mapped_column(String(36), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)
    replaced_by: Mapped[str | None] = mapped_column(String(36))
    user_agent: Mapped[str] = mapped_column(String(255), default="")


class Business(Base):
    __tablename__ = "business"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("user.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    address: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(120), default="")
    lat: Mapped[float | None] = mapped_column(Float)
    lon: Mapped[float | None] = mapped_column(Float)
    geocode_source: Mapped[str | None] = mapped_column(String(32))
    service_type: Mapped[str] = mapped_column(String(120))
    avg_price: Mapped[float | None] = mapped_column(Float)
    highlights: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="businesses")
    social_accounts: Mapped[list["SocialAccount"]] = relationship(cascade="all, delete-orphan")
    analyses: Mapped[list["Analysis"]] = relationship(cascade="all, delete-orphan")
    __table_args__ = (CheckConstraint("avg_price IS NULL OR avg_price >= 0", name="ck_business_price"),)


class SocialAccount(Base):
    __tablename__ = "social_account"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("business.id", ondelete="CASCADE"), index=True)
    platform: Mapped[str] = mapped_column(String(16), default="instagram")
    account_ref_enc: Mapped[str] = mapped_column(Text)
    access_token_enc: Mapped[str | None] = mapped_column(Text)
    refresh_token_enc: Mapped[str | None] = mapped_column(Text)
    scopes: Mapped[str] = mapped_column(String(255), default="")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime)
    connected_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)


class Analysis(Base):
    __tablename__ = "analysis"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("business.id", ondelete="CASCADE"), index=True)
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending|running|done|failed
    mode: Mapped[str] = mapped_column(String(8), default="demo")
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    duration_s: Mapped[float | None] = mapped_column(Float)
    progress_json: Mapped[dict] = mapped_column(JSON, default=dict)
    zone_json: Mapped[dict | None] = mapped_column(JSON)
    competitors_json: Mapped[dict | None] = mapped_column(JSON)
    reputation_json: Mapped[dict | None] = mapped_column(JSON)
    calendar_json: Mapped[dict | None] = mapped_column(JSON)
    trends_json: Mapped[dict | None] = mapped_column(JSON)
    performance_json: Mapped[dict | None] = mapped_column(JSON)
    errors_json: Mapped[list] = mapped_column(JSON, default=list)
    timings_json: Mapped[dict] = mapped_column(JSON, default=dict)

    niches: Mapped[list["Niche"]] = relationship(cascade="all, delete-orphan", order_by="Niche.rank")
    plans: Mapped[list["ContentPlan"]] = relationship(cascade="all, delete-orphan")


class Niche(Base):
    __tablename__ = "niche"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(ForeignKey("analysis.id", ondelete="CASCADE"), index=True)
    rank: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(255))
    score: Mapped[int] = mapped_column(Integer)
    justification: Mapped[str] = mapped_column(Text)
    evidence_json: Mapped[list] = mapped_column(JSON, default=list)
    edited_by_user: Mapped[bool] = mapped_column(Boolean, default=False)
    __table_args__ = (
        CheckConstraint("score BETWEEN 0 AND 100", name="ck_niche_score"),
        UniqueConstraint("analysis_id", "rank", name="uq_niche_rank"),
    )


class ContentPlan(Base):
    __tablename__ = "content_plan"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    analysis_id: Mapped[str] = mapped_column(ForeignKey("analysis.id", ondelete="CASCADE"), index=True)
    week_start: Mapped[str] = mapped_column(String(10))
    niche_id: Mapped[str | None] = mapped_column(ForeignKey("niche.id", ondelete="SET NULL"))
    parent_plan_id: Mapped[str | None] = mapped_column(ForeignKey("content_plan.id", ondelete="SET NULL"))
    language: Mapped[str] = mapped_column(String(2), default="fr")
    review_json: Mapped[dict | None] = mapped_column(JSON)
    is_demo: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    posts: Mapped[list["PlannedPost"]] = relationship(cascade="all, delete-orphan", order_by="PlannedPost.position")


class PlannedPost(Base):
    __tablename__ = "planned_post"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    plan_id: Mapped[str] = mapped_column(ForeignKey("content_plan.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer)
    day: Mapped[str] = mapped_column(String(16))
    time: Mapped[str] = mapped_column(String(5))
    platform: Mapped[str] = mapped_column(String(16))
    format: Mapped[str] = mapped_column(String(32))
    idea: Mapped[str] = mapped_column(Text)
    hook: Mapped[str] = mapped_column(Text)
    script: Mapped[str] = mapped_column(Text)
    caption: Mapped[str] = mapped_column(Text)
    hashtags_json: Mapped[list] = mapped_column(JSON, default=list)
    location_tag: Mapped[str] = mapped_column(String(255))
    cta: Mapped[str] = mapped_column(Text)
    promo_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    justification: Mapped[str] = mapped_column(Text)

    result: Mapped["PostResult | None"] = relationship(cascade="all, delete-orphan", uselist=False)
    __table_args__ = (CheckConstraint("platform IN ('instagram','tiktok')", name="ck_post_platform"),)


class PostResult(Base):
    __tablename__ = "post_result"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    planned_post_id: Mapped[str] = mapped_column(ForeignKey("planned_post.id", ondelete="CASCADE"), unique=True)
    promo_uses: Mapped[int] = mapped_column(Integer, default=0)
    views: Mapped[int | None] = mapped_column(Integer)
    likes: Mapped[int | None] = mapped_column(Integer)
    comments: Mapped[int | None] = mapped_column(Integer)
    shares: Mapped[int | None] = mapped_column(Integer)
    collected_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    source: Mapped[str] = mapped_column(String(16), default="manual")  # manual|instagram|demo
    __table_args__ = (CheckConstraint("promo_uses >= 0", name="ck_result_promo"),)


class CacheEntry(Base):
    __tablename__ = "cache_entry"
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    payload_json: Mapped[dict | list] = mapped_column(JSON)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(64))         # identifiant anonyme ou 'system'
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(64), default="")
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    prev_hash: Mapped[str] = mapped_column(String(64), default="")
    entry_hash: Mapped[str] = mapped_column(String(64), default="")
