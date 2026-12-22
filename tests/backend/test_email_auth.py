"""E-mails réels (SMTP), boîte de démonstration limitée au mode démo, journaux sans jeton, sessions et rotation des secrets."""
import base64
import logging
import os
import re
import smtplib
import sqlite3
import sys
from pathlib import Path

import jwt
import pytest

from app.config import get_settings
from app.services import email as email_service
from tests.backend.conftest import OUTBOX, PASSWORD, last_token, register_and_login

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def settings_override():
    """Modifie temporairement les réglages (le cache get_settings est partagé)."""
    s = get_settings()
    saved = dict(s.__dict__)
    yield s
    s.__dict__.clear()
    s.__dict__.update(saved)


class FakeSMTP:
    sent: list = []
    instances: list = []

    def __init__(self, host, port, timeout=None, context=None):
        self.host, self.port, self.tls, self.login_args = host, port, False, None
        FakeSMTP.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def ehlo(self):
        pass

    def starttls(self, context=None):
        self.tls = True

    def login(self, user, password):
        self.login_args = (user, password)

    def send_message(self, msg):
        FakeSMTP.sent.append(msg)


@pytest.fixture
def fake_smtp(monkeypatch, settings_override):
    FakeSMTP.sent, FakeSMTP.instances = [], []
    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    s = settings_override
    s.smtp_host, s.smtp_port, s.smtp_user, s.smtp_password, s.smtp_from = (
        "smtp.gmail.com", 587, "envoi@gmail.com", "abcdabcdabcdabcd", "envoi@gmail.com")
    return FakeSMTP


def _body(msg) -> str:
    return msg.get_content()


def test_smtp_real_send_registration_and_reset(client, fake_smtp, caplog):
    caplog.set_level(logging.DEBUG)
    r = client.post("/api/auth/register", json={"email": "Client.Test@gmail.com", "password": PASSWORD})
    assert r.status_code == 202
    assert OUTBOX == []  # SMTP configuré : rien dans la boîte de démonstration
    assert len(fake_smtp.sent) == 1
    msg = fake_smtp.sent[0]
    assert msg["To"] == "Client.Test@gmail.com" and "envoi@gmail.com" in msg["From"]
    inst = fake_smtp.instances[0]
    assert inst.tls and inst.login_args == ("envoi@gmail.com", "abcdabcdabcdabcd")
    token = re.search(r"confirmer\?token=([\w\-]+)", _body(msg)).group(1)
    assert client.post("/api/auth/confirm", json={"token": token}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "client.test@gmail.com", "password": PASSWORD}).status_code == 200
    assert client.post("/api/auth/forgot-password", json={"email": "client.test@gmail.com"}).status_code == 202
    reset = re.search(r"reinitialiser\?token=([\w\-]+)", _body(fake_smtp.sent[-1])).group(1)
    new_pw = "Nouveau-Mot-De-Passe-2026"
    assert client.post("/api/auth/reset-password", json={"token": reset, "password": new_pw}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "client.test@gmail.com", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "client.test@gmail.com", "password": new_pw}).status_code == 200
    logs = caplog.text
    for secret in (token, reset, "abcdabcdabcdabcd", PASSWORD, new_pw, "Client.Test@gmail.com", "client.test@gmail.com"):
        assert secret not in logs
    assert "cl***@gmail.com" in logs


def test_smtp_port_465_uses_implicit_ssl(client, fake_smtp):
    get_settings().smtp_port = 465
    client.post("/api/auth/register", json={"email": "ssl@example.com", "password": PASSWORD})
    assert len(fake_smtp.sent) == 1 and fake_smtp.instances[0].tls is False


def test_smtp_failure_is_reported_not_faked(client, fake_smtp, monkeypatch):
    def refuse(self, user, password):
        raise smtplib.SMTPAuthenticationError(535, b"refus")
    monkeypatch.setattr(FakeSMTP, "login", refuse)
    r = client.post("/api/auth/register", json={"email": "panne@example.com", "password": PASSWORD})
    assert r.status_code == 503 and "e-mail" in r.json()["detail"]
    assert OUTBOX == []


def test_real_mode_without_smtp_has_no_demo_outbox(client, settings_override, caplog):
    caplog.set_level(logging.DEBUG)
    settings_override.mode = "real"
    r = client.post("/api/auth/register", json={"email": "reel@example.com", "password": PASSWORD})
    assert r.status_code == 503 and "pas configuré" in r.json()["detail"]
    assert OUTBOX == []
    assert client.get("/api/dev/outbox", params={"email": "reel@example.com"}).status_code == 404
    assert client.get("/api/config").json()["email_delivery"] == "indisponible"
    assert "token=" not in caplog.text


def test_demo_outbox_logs_no_link_or_token(client, caplog):
    caplog.set_level(logging.DEBUG)
    client.post("/api/auth/register", json={"email": "demo@example.com", "password": PASSWORD})
    token = last_token()
    assert token not in caplog.text and "token=" not in caplog.text and "demo@example.com" not in caplog.text
    assert client.get("/api/config").json()["email_delivery"] == "demo_outbox"


def test_login_refusals_are_audited_and_logout_too(client):
    headers = register_and_login(client)
    client.post("/api/auth/login", json={"email": "inconnu@example.com", "password": PASSWORD})
    client.post("/api/auth/logout")
    from app.database import SessionLocal
    from app.models import AuditLog
    actions = [a.action for a in SessionLocal().query(AuditLog).order_by(AuditLog.id)]
    assert "login.unknown_account" in actions and actions[-1] == "logout"
    assert client.post("/api/auth/refresh").status_code == 401
    assert client.get("/api/auth/me", headers=headers).status_code == 200  # le jeton d'accès court reste valable 15 min


def test_jwt_signature_and_expiry_are_checked(client):
    register_and_login(client)
    s = get_settings()
    forged = jwt.encode({"sub": "x", "role": "admin", "exp": 9999999999}, "autre-secret", algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {forged}"}).status_code == 401
    expired = jwt.encode({"sub": "x", "role": "creator", "exp": 1}, s.jwt_secret, algorithm="HS256")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


def test_status_pending_then_active_and_reset_unlocks(client):
    client.post("/api/auth/register", json={"email": "statut@example.com", "password": PASSWORD})
    r = client.post("/api/auth/login", json={"email": "statut@example.com", "password": PASSWORD})
    assert r.status_code == 403 and "Confirmez" in r.json()["detail"]
    client.post("/api/auth/confirm", json={"token": last_token()})
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "statut@example.com", "password": "mauvais-mot-de-passe"})
    assert client.post("/api/auth/login", json={"email": "statut@example.com", "password": PASSWORD}).status_code == 423
    client.post("/api/auth/forgot-password", json={"email": "statut@example.com"})
    new_pw = "Deverrouille-2026-ok"
    assert client.post("/api/auth/reset-password", json={"token": last_token("reinitialiser"), "password": new_pw}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "statut@example.com", "password": new_pw}).status_code == 200


def test_secret_rotation_preserves_accounts(client, tmp_path, settings_override):
    register_and_login(client, email="rotation@example.com")
    s = settings_override
    db_file = s.database_url.replace("sqlite:///", "")
    env = tmp_path / ".env"
    env.write_text(f"LOCALBOOST_MODE=demo\nJWT_SECRET={s.jwt_secret}\nENCRYPTION_KEY={s.encryption_key}\n"
                   f"EMAIL_HASH_KEY={s.email_hash_key}\nDATABASE_URL=sqlite:///{db_file}\nGROQ_API_KEY=gsk_conserve\n",
                   encoding="utf-8")
    sys.path.insert(0, str(ROOT / "scripts"))
    import rotation_secrets
    from app.database import engine
    engine.dispose()
    stats = rotation_secrets.rotate(env, check_server=False)
    assert stats["comptes"] == 1 and stats["valeurs_rechiffrees"] == 1 and stats["sessions_fermees"] >= 1
    _, vals = rotation_secrets.read_env(env)
    assert vals["GROQ_API_KEY"] == "gsk_conserve"
    assert vals["ENCRYPTION_KEY"] != s.encryption_key and vals["EMAIL_HASH_KEY"] != s.email_hash_key
    assert vals["JWT_SECRET"] != s.jwt_secret
    s.jwt_secret, s.encryption_key, s.email_hash_key = vals["JWT_SECRET"], vals["ENCRYPTION_KEY"], vals["EMAIL_HASH_KEY"]
    r = client.post("/api/auth/login", json={"email": "rotation@example.com", "password": PASSWORD})
    assert r.status_code == 200
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"}).json()
    assert me["email"] == "rotation@example.com"
    assert not (tmp_path / ".env.rotation").exists()
