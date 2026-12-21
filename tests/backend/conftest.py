"""Configuration commune des tests : base SQLite temporaire et secrets de test."""
import base64
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="lb_test_")
os.environ.update({
    "LOCALBOOST_MODE": "demo",
    "ENVIRONMENT": "development",
    "JWT_SECRET": "secret-de-test-" + "x" * 32,
    "ENCRYPTION_KEY": base64.b64encode(b"k" * 32).decode(),
    "EMAIL_HASH_KEY": "hmac-de-test",
    "DATABASE_URL": f"sqlite:///{_tmp}/test.db",
    "SMTP_HOST": "", "GEMINI_API_KEY": "", "GROQ_API_KEY": "", "TAVILY_API_KEY": "", "OLLAMA_MODEL": "",
})

import re  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, engine, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.security import rate_limiter  # noqa: E402
from app.services.email import OUTBOX  # noqa: E402

PASSWORD = "Tajine-Maarif-2026!"


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.drop_all(engine)
    init_db()
    rate_limiter.reset()
    OUTBOX.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def last_token(kind: str = "confirmer") -> str:
    for mail in reversed(OUTBOX):
        m = re.search(rf"/{kind}\?token=([\w\-]+)", mail["body"])
        if m:
            return m.group(1)
    raise AssertionError("aucun lien trouvé dans la boîte d'envoi")


def register_and_login(client, email="youssef@example.com", password=PASSWORD) -> dict:
    client.post("/api/auth/register", json={"email": email, "password": password})
    client.post("/api/auth/confirm", json={"token": last_token()})
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
