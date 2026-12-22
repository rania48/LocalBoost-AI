"""Tests de l'authentification et de la sécurité des comptes (CV01, CV02, BF01)."""
from datetime import timedelta

from sqlalchemy import select, text

from app.database import SessionLocal, utcnow
from app.models import AuditLog, EmailToken, User
from app.security import decrypt
from app.services.audit import verify_chain
from tests.backend.conftest import OUTBOX, PASSWORD, last_token, register_and_login


def use_refresh(client, token):
    client.cookies.clear()
    client.cookies.set("lb_refresh", token)


def test_register_requires_12_chars(client):
    r = client.post("/api/auth/register", json={"email": "a@example.com", "password": "court123"})
    assert r.status_code == 422
    assert "12" in r.json()["detail"]


def test_register_same_response_for_existing_email(client):
    r1 = client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    r2 = client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    assert r1.status_code == r2.status_code == 202
    assert r1.json() == r2.json()
    # Compte jamais confirmé : un nouveau lien est envoyé (même compte, aucun doublon créé).
    assert len(OUTBOX) == 2
    client.post("/api/auth/confirm", json={"token": last_token()})
    r3 = client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    assert r3.status_code == 202 and r3.json() == r1.json()
    assert len(OUTBOX) == 2  # compte déjà actif : aucun e-mail, réponse identique


def test_cv01_account_unusable_before_confirmation(client):
    client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    r = client.post("/api/auth/login", json={"email": "a@example.com", "password": PASSWORD})
    assert r.status_code == 403


def test_cv01_confirmation_link_single_use(client):
    client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    token = last_token()
    assert client.post("/api/auth/confirm", json={"token": token}).status_code == 200
    assert client.post("/api/auth/confirm", json={"token": token}).status_code == 400


def test_cv01_confirmation_link_expired_or_forged(client):
    client.post("/api/auth/register", json={"email": "a@example.com", "password": PASSWORD})
    token = last_token()
    with SessionLocal() as db:
        et = db.scalar(select(EmailToken))
        et.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    assert client.post("/api/auth/confirm", json={"token": token}).status_code == 400
    assert client.post("/api/auth/confirm", json={"token": "faux-jeton-fabrique-1234"}).status_code == 400


def test_cv02_no_plaintext_password_or_email_in_db(client):
    register_and_login(client, "secret@example.com")
    with SessionLocal() as db:
        dump = "\n".join(str(row) for t in ("user", "email_token", "refresh_session", "audit_log")
                         for row in db.execute(text(f'SELECT * FROM "{t}"')))
        user = db.scalar(select(User))
    assert PASSWORD not in dump
    assert "secret@example.com" not in dump
    assert user.password_hash.startswith("$argon2id$")
    assert decrypt(user.email_enc) == "secret@example.com"
    assert all(PASSWORD not in m["body"] for m in OUTBOX)


def test_login_wrong_password_generic_message(client):
    register_and_login(client)
    r = client.post("/api/auth/login", json={"email": "youssef@example.com", "password": "mauvais-mot-de-passe"})
    r2 = client.post("/api/auth/login", json={"email": "inconnu@example.com", "password": "mauvais-mot-de-passe"})
    assert r.status_code == r2.status_code == 401
    assert r.json() == r2.json()


def test_lock_after_5_failures(client):
    register_and_login(client)
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "youssef@example.com", "password": "mauvais-mot-de-passe"})
    r = client.post("/api/auth/login", json={"email": "youssef@example.com", "password": PASSWORD})
    assert r.status_code == 423


def test_access_token_and_me(client):
    h = register_and_login(client)
    r = client.get("/api/auth/me", headers=h)
    assert r.status_code == 200 and r.json()["email"] == "youssef@example.com"
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer abc.def.ghi"}).status_code == 401


def test_refresh_rotation_and_reuse_detection(client):
    register_and_login(client)
    old = client.cookies.get("lb_refresh")
    r = client.post("/api/auth/refresh")
    assert r.status_code == 200
    new = client.cookies.get("lb_refresh")
    assert new and new != old
    # réutilisation de l'ancien jeton -> toute la famille révoquée
    use_refresh(client, old)
    assert client.post("/api/auth/refresh").status_code == 401
    use_refresh(client, new)
    assert client.post("/api/auth/refresh").status_code == 401


def test_logout_invalidates_refresh(client):
    register_and_login(client)
    token = client.cookies.get("lb_refresh")
    client.post("/api/auth/logout")
    use_refresh(client, token)
    assert client.post("/api/auth/refresh").status_code == 401


def test_password_reset_flow_revokes_sessions(client):
    register_and_login(client)
    old_refresh = client.cookies.get("lb_refresh")
    client.post("/api/auth/forgot-password", json={"email": "youssef@example.com"})
    token = last_token("reinitialiser")
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "Nouveau-Mot-De-Passe-2027"}).status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "Encore-Un-Autre-2027"}).status_code == 400
    use_refresh(client, old_refresh)
    assert client.post("/api/auth/refresh").status_code == 401
    assert client.post("/api/auth/login", json={"email": "youssef@example.com", "password": "Nouveau-Mot-De-Passe-2027"}).status_code == 200


def test_sessions_list_and_delete_account(client):
    h = register_and_login(client)
    sessions = client.get("/api/auth/sessions", headers=h).json()
    assert len(sessions) == 1 and sessions[0]["current"]
    assert client.request("DELETE", "/api/auth/account", headers=h, json={"password": "faux"}).status_code == 400
    assert client.request("DELETE", "/api/auth/account", headers=h, json={"password": PASSWORD}).status_code == 200
    with SessionLocal() as db:
        assert db.scalar(select(User)) is None
    assert client.get("/api/auth/me", headers=h).status_code == 401


def test_rate_limit_login(client):
    codes = [client.post("/api/auth/login", json={"email": f"x{i}@example.com", "password": "abcdefghijklm"}).status_code
             for i in range(21)]
    assert codes[-1] == 429


def test_audit_chain_detects_tampering(client):
    register_and_login(client)
    with SessionLocal() as db:
        assert verify_chain(db) == (True, None)
        entry = db.scalar(select(AuditLog).order_by(AuditLog.id))
        entry.action = "modifie"
        db.commit()
        ok, bad_id = verify_chain(db)
    assert not ok and bad_id == entry.id


def test_security_headers(client):
    r = client.get("/api/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
