"""Section administrateur : comptes anonymisés, suspension/réactivation, alertes, intégrité du journal d'audit."""
from sqlalchemy import select

from app.database import SessionLocal
from app.models import AuditLog, User
from app.security import email_index
from tests.backend.conftest import PASSWORD, register_and_login


def make_admin(client, email="admin@example.com"):
    h = register_and_login(client, email=email)
    with SessionLocal() as db:
        u = db.scalar(select(User).where(User.email_hash == email_index(email)))
        u.role = "admin"
        db.commit()
    r = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})  # nouveau jeton avec le rôle
    return {"Authorization": f"Bearer {r.json()['access_token']}"} if r.status_code == 200 else h


def test_admin_routes_forbidden_to_creators(client):
    h = register_and_login(client)
    for path in ("/api/admin/users", "/api/admin/alerts", "/api/admin/audit/verify"):
        assert client.get(path, headers=h).status_code == 403
    assert client.get("/api/admin/users").status_code == 401


def test_admin_list_is_anonymised(client):
    register_and_login(client, email="youssef@example.com")
    admin = make_admin(client)
    users = client.get("/api/admin/users", headers=admin).json()
    assert len(users) == 2
    raw = str(users)
    assert "youssef" not in raw and "@" not in raw  # aucune adresse e-mail exposée
    assert all(u["alias"].startswith("Compte-") for u in users)
    assert sum(u["is_me"] for u in users) == 1


def test_suspend_blocks_login_and_revokes_sessions_then_reactivate(client):
    victim_h = register_and_login(client, email="youssef@example.com")
    admin = make_admin(client)
    victim = next(u for u in client.get("/api/admin/users", headers=admin).json() if not u["is_me"])
    assert victim["active_sessions"] >= 1
    r = client.post(f"/api/admin/users/{victim['id']}/suspend", headers=admin)
    assert r.status_code == 200 and r.json()["sessions_revoked"] >= 1
    assert client.get("/api/auth/me", headers=victim_h).status_code == 401  # jeton d'accès refusé immédiatement
    r = client.post("/api/auth/login", json={"email": "youssef@example.com", "password": PASSWORD})
    assert r.status_code == 403 and "suspendu" in r.json()["detail"]
    assert client.post(f"/api/admin/users/{victim['id']}/suspend", headers=admin).status_code == 409
    assert client.post(f"/api/admin/users/{victim['id']}/reactivate", headers=admin).json()["status"] == "ACTIVE"
    assert client.post("/api/auth/login", json={"email": "youssef@example.com", "password": PASSWORD}).status_code == 200


def test_admin_cannot_suspend_self_and_unknown_is_404(client):
    admin = make_admin(client)
    me = client.get("/api/admin/users", headers=admin).json()[0]
    assert client.post(f"/api/admin/users/{me['id']}/suspend", headers=admin).status_code == 409
    assert client.post("/api/admin/users/inconnu/suspend", headers=admin).status_code == 404


def test_security_alerts_and_audit_chain(client):
    register_and_login(client, email="youssef@example.com")
    for _ in range(5):
        client.post("/api/auth/login", json={"email": "youssef@example.com", "password": "mauvais-mot-de-passe"})
    admin = make_admin(client)
    alerts = client.get("/api/admin/alerts", headers=admin).json()
    actions = {a["action"] for a in alerts}
    assert {"login.failed", "user.locked"} <= actions
    assert any(a["severity"] == "haute" for a in alerts) and "@" not in str(alerts)
    v = client.get("/api/admin/audit/verify", headers=admin).json()
    assert v["intact"] is True and v["entries"] > 5
    with SessionLocal() as db:  # falsification d'une entrée : la chaîne doit la détecter
        e = db.scalars(select(AuditLog).order_by(AuditLog.id).limit(1)).first()
        e.action = "falsifie"
        db.commit()
        bad_id = e.id
    v = client.get("/api/admin/audit/verify", headers=admin).json()
    assert v["intact"] is False and v["first_altered_id"] == bad_id
