"""Configuration de l'application, lue depuis les variables d'environnement (.env)."""
from __future__ import annotations

import base64
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()  # une valeur vide dans .env reprend la valeur par défaut


@dataclass
class Settings:
    mode: str = field(default_factory=lambda: _env("LOCALBOOST_MODE", "demo"))
    environment: str = field(default_factory=lambda: _env("ENVIRONMENT", "development"))
    frontend_url: str = field(default_factory=lambda: _env("FRONTEND_URL", "http://localhost:5173"))
    backend_url: str = field(default_factory=lambda: _env("BACKEND_URL", "http://localhost:8000"))

    jwt_secret: str = field(default_factory=lambda: _env("JWT_SECRET"))
    encryption_key: str = field(default_factory=lambda: _env("ENCRYPTION_KEY"))
    email_hash_key: str = field(default_factory=lambda: _env("EMAIL_HASH_KEY"))

    database_url: str = field(default_factory=lambda: _env("DATABASE_URL", f"sqlite:///{ROOT_DIR / 'backend' / 'localboost.db'}"))

    gemini_api_key: str = field(default_factory=lambda: _env("GEMINI_API_KEY"))
    gemini_model: str = field(default_factory=lambda: _env("GEMINI_MODEL", "gemini-3.6-flash"))
    groq_api_key: str = field(default_factory=lambda: _env("GROQ_API_KEY"))
    groq_model: str = field(default_factory=lambda: _env("GROQ_MODEL", "openai/gpt-oss-120b"))
    ollama_url: str = field(default_factory=lambda: _env("OLLAMA_URL", "http://localhost:11434"))
    ollama_model: str = field(default_factory=lambda: _env("OLLAMA_MODEL"))
    ollama_timeout_s: float = field(default_factory=lambda: float(_env("OLLAMA_TIMEOUT", "600") or 600))
    ollama_num_ctx: int = field(default_factory=lambda: int(_env("OLLAMA_NUM_CTX", "8192") or 8192))
    # Ordre de bascule des fournisseurs LLM (le premier est le fournisseur principal)
    llm_order: str = field(default_factory=lambda: _env("LLM_PROVIDER_ORDER", "gemini,groq,ollama"))

    tavily_api_key: str = field(default_factory=lambda: _env("TAVILY_API_KEY"))
    osm_user_agent: str = field(default_factory=lambda: _env("OSM_USER_AGENT", "LocalBoostAI-PFA/1.0"))

    instagram_app_id: str = field(default_factory=lambda: _env("INSTAGRAM_APP_ID"))
    instagram_app_secret: str = field(default_factory=lambda: _env("INSTAGRAM_APP_SECRET"))
    instagram_redirect_uri: str = field(default_factory=lambda: _env("INSTAGRAM_REDIRECT_URI"))

    smtp_host: str = field(default_factory=lambda: _env("SMTP_HOST"))
    smtp_port: int = field(default_factory=lambda: int(_env("SMTP_PORT", "587") or 587))
    smtp_user: str = field(default_factory=lambda: _env("SMTP_USER"))
    smtp_password: str = field(default_factory=lambda: _env("SMTP_PASSWORD"))
    smtp_from: str = field(default_factory=lambda: _env("SMTP_FROM", "no-reply@localboost.local"))

    # Règles fixées par le cahier des charges
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    confirm_token_hours: int = 24
    reset_token_minutes: int = 30
    max_failed_logins: int = 5
    lock_minutes: int = 15
    min_password_length: int = 12
    analyses_per_business_per_day: int = 3
    cache_zone_days: int = 30
    cache_web_days: int = 7
    external_timeout_s: float = 20.0

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    def __post_init__(self) -> None:
        # Chemin SQLite relatif (« sqlite:///./localboost.db ») : toujours rapporté au dossier backend/, quel que soit
        # le dossier d'où l'on lance le serveur, les tests ou un script (sinon deux bases différentes seraient créées).
        prefix = "sqlite:///"
        if self.database_url.startswith(prefix) and not self.database_url.startswith(prefix + "/"):
            rel = self.database_url[len(prefix):]
            if not (len(rel) > 1 and rel[1] == ":"):  # chemin Windows absolu (C:/...) laissé tel quel
                self.database_url = prefix + str((ROOT_DIR / "backend" / rel).resolve()).replace("\\", "/")

    @property
    def llm_providers(self) -> list[str]:
        known = ["gemini", "groq", "ollama"]
        order = [x.strip().lower() for x in self.llm_order.split(",") if x.strip().lower() in known]
        return list(dict.fromkeys(order)) + [k for k in known if k not in order]

    @property
    def is_demo(self) -> bool:
        return self.mode == "demo"

    def encryption_key_bytes(self) -> bytes:
        key = base64.b64decode(self.encryption_key) if self.encryption_key else b""
        if len(key) != 32:
            raise RuntimeError("ENCRYPTION_KEY doit être une clé de 32 octets encodée en base64 (scripts/generate_secrets.py).")
        return key

    def validate(self) -> None:
        missing = [n for n, v in (("JWT_SECRET", self.jwt_secret), ("ENCRYPTION_KEY", self.encryption_key), ("EMAIL_HASH_KEY", self.email_hash_key)) if not v]
        if missing:
            raise RuntimeError(f"Secrets manquants dans .env : {', '.join(missing)}. Lancez scripts/generate_secrets.py.")
        self.encryption_key_bytes()
        if self.mode not in ("real", "demo"):
            raise RuntimeError("LOCALBOOST_MODE doit valoir 'real' ou 'demo'.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
