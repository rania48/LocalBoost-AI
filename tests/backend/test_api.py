"""Tests de l'API métier (mode démonstration, LLM absent) : commerces, autorisations, analyse complète, plannings, PDF, bilan."""
import pytest
from sqlalchemy import select, text

from app.database import SessionLocal
from app.models import Analysis, Business, PlannedPost, SocialAccount
from tests.backend.conftest import register_and_login

FICHE = {"name": "Dar Tajine (fictif)", "address": "Maârif", "city": "Casablanca", "service_type": "Restaurant marocain"}


@pytest.fixture
def auth(client):
    return register_and_login(client)


def create_business(client, h, **extra):
    r = client.post("/api/businesses", headers=h, json=FICHE | extra)
    assert r.status_code == 201, r.text
    return r.json()


def run_analysis(client, h, bid, language="fr"):
    r = client.post(f"/api/businesses/{bid}/analyses", headers=h, json={"language": language})
    assert r.status_code == 202, r.text
    return client.get(f"/api/analyses/{r.json()['id']}", headers=h).json()


def test_config_endpoint(client):
    cfg = client.get("/api/config").json()
    assert cfg["mode"] == "demo" and cfg["demo_label"] == "Données de démonstration"


def test_business_crud(client, auth):
    b = create_business(client, auth, avg_price=60, highlights="tajine")
    assert b["instagram"]["connected"] is False
    assert client.get("/api/businesses", headers=auth).json()[0]["id"] == b["id"]
    r = client.put(f"/api/businesses/{b['id']}", headers=auth, json={"highlights": "couscous du vendredi"})
    assert r.json()["highlights"] == "couscous du vendredi"
    assert client.post("/api/businesses", headers=auth, json={"name": "X"}).status_code == 422  # champs obligatoires
    assert client.delete(f"/api/businesses/{b['id']}", headers=auth).status_code == 204
    assert client.get(f"/api/businesses/{b['id']}", headers=auth).status_code == 404


def test_cv03_cannot_access_other_users_data(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"])
    plan_id = a["plans"][0]["id"]
    post_id = client.get(f"/api/plans/{plan_id}", headers=auth).json()["posts"][0]["id"]
    other = register_and_login(client, "autre@example.com")
    for method, url, body in [("GET", f"/api/businesses/{b['id']}", None), ("PUT", f"/api/businesses/{b['id']}", {"name": "pirate"}),
                              ("DELETE", f"/api/businesses/{b['id']}", None), ("POST", f"/api/businesses/{b['id']}/analyses", {}),
                              ("GET", f"/api/analyses/{a['id']}", None), ("GET", f"/api/plans/{plan_id}", None),
                              ("GET", f"/api/plans/{plan_id}/pdf", None), ("PUT", f"/api/posts/{post_id}/result", {"promo_uses": 99}),
                              ("PUT", f"/api/niches/{a['niches'][0]['id']}", {"label": "piratée"}), ("POST", f"/api/plans/{plan_id}/review", None),
                              ("DELETE", f"/api/businesses/{b['id']}/instagram", None)]:
        r = client.request(method, url, headers=other, json=body)
        assert r.status_code == 404, (method, url, r.status_code)
    assert client.get("/api/businesses", headers=other).json() == []


def test_cv04_full_analysis_with_three_fields(client, auth):
    b = create_business(client, auth)  # uniquement nom, localisation, type de service
    a = run_analysis(client, auth, b["id"])
    assert a["status"] == "done" and a["errors"] == []
    assert a["zone"]["provenance"]["demo"] is True and a["zone"]["places"]
    assert a["competitors"]["count"] > 0
    assert len(a["niches"]) == 2 and all(0 <= n["score"] <= 100 for n in a["niches"])
    assert a["performance"]["connected"] is False
    assert all(v["status"] == "done" for k, v in a["progress"].items())
    assert all(v.get("method") and v.get("duration_s") is not None for v in a["progress"].values())
    plan = client.get(f"/api/plans/{a['plans'][0]['id']}", headers=auth).json()
    assert len(plan["posts"]) == 7 and len({p["promo_code"] for p in plan["posts"]}) == 7 and plan["is_demo"]
    biz = client.get(f"/api/businesses/{b['id']}", headers=auth).json()
    assert biz["lat"] is not None  # géolocalisé pendant l'analyse


def test_three_analyses_per_day_limit(client, auth):
    b = create_business(client, auth)
    for _ in range(3):
        assert client.post(f"/api/businesses/{b['id']}/analyses", headers=auth, json={}).status_code == 202
    assert client.post(f"/api/businesses/{b['id']}/analyses", headers=auth, json={}).status_code == 429


def test_instagram_demo_connect_and_revoke(client, auth):
    b = create_business(client, auth)
    assert client.post(f"/api/businesses/{b['id']}/instagram/demo", headers=auth).json()["is_demo"]
    a = run_analysis(client, auth, b["id"])
    assert a["performance"]["connected"] and a["performance"]["message"] == "Données de démonstration"
    assert client.delete(f"/api/businesses/{b['id']}/instagram", headers=auth).json()["revoked"]
    with SessionLocal() as db:
        acc = db.scalar(select(SocialAccount))
        assert acc.revoked_at is not None and acc.access_token_enc is None
    a2 = run_analysis(client, auth, b["id"])
    assert a2["performance"]["connected"] is False  # CV15 : la collecte s'arrête après révocation


def test_instagram_connect_not_configured_and_bad_state(client, auth):
    b = create_business(client, auth)
    assert client.get(f"/api/businesses/{b['id']}/instagram/connect", headers=auth).status_code == 409
    r = client.post("/api/instagram/callback", headers=auth, json={"code": "abcdef", "state": "etat-falsifie-123"})
    assert r.status_code == 400


def test_niche_edit_and_regenerate_arabic(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"])
    n = client.put(f"/api/niches/{a['niches'][0]['id']}", headers=auth, json={"label": "Étudiants de la faculté voisine"}).json()
    assert n["edited_by_user"]
    plan = client.post(f"/api/analyses/{a['id']}/plans", headers=auth, json={"language": "ar"}).json()
    assert plan["language"] == "ar" and len(plan["posts"]) == 7
    assert any("\u0600" <= ch <= "\u06ff" for ch in plan["posts"][0]["caption"])


def test_pdf_export_with_arabic(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"], language="ar")
    r = client.get(f"/api/plans/{a['plans'][0]['id']}/pdf", headers=auth)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF") and len(r.content) > 5000


def test_pdf_export_in_french(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"], language="fr")
    r = client.get(f"/api/plans/{a['plans'][0]['id']}/pdf", headers=auth)
    assert r.status_code == 200 and r.content.startswith(b"%PDF")
    from pypdf import PdfReader
    import io
    text = "".join(pg.extract_text() for pg in PdfReader(io.BytesIO(r.content)).pages)
    assert "Lundi" in text and "Données de démonstration" in text
    for post in client.get(f"/api/plans/{a['plans'][0]['id']}", headers=auth).json()["posts"]:
        assert post["promo_code"] in text  # chaque code promo figure dans le PDF


def test_results_review_and_next_plan(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"])
    plan_id = a["plans"][0]["id"]
    posts = client.get(f"/api/plans/{plan_id}", headers=auth).json()["posts"]
    assert client.post(f"/api/plans/{plan_id}/review", headers=auth).status_code == 409  # pas encore de résultats
    assert client.put(f"/api/posts/{posts[0]['id']}/result", headers=auth, json={"promo_uses": -1}).status_code == 422
    for i, p in enumerate(posts):
        r = client.put(f"/api/posts/{p['id']}/result", headers=auth, json={"promo_uses": [8, 0, 2, 0, 5, 1, 0][i], "views": 900, "likes": 40})
        assert r.status_code == 200 and r.json()["result"]["promo_uses"] == [8, 0, 2, 0, 5, 1, 0][i]
    rev = client.post(f"/api/plans/{plan_id}/review", headers=auth).json()
    assert rev["review"]["total_promo_uses"] == 16 and rev["next_plan_id"]
    nxt = client.get(f"/api/plans/{rev['next_plan_id']}", headers=auth).json()
    assert nxt["parent_plan_id"] == plan_id and len(nxt["posts"]) == 7
    overview = client.get(f"/api/businesses/{b['id']}/results", headers=auth).json()
    assert overview[0]["promo_uses"] == 16 and overview[0]["reviewed"]


def test_database_integrity_and_cascade(client, auth):
    b = create_business(client, auth)
    run_analysis(client, auth, b["id"])
    with SessionLocal() as db:
        assert db.execute(text("PRAGMA foreign_keys")).scalar() == 1
        code = db.scalar(select(PlannedPost.promo_code))
        db.add(PlannedPost(plan_id=db.scalar(select(PlannedPost.plan_id)), position=9, day="Lundi", time="10:00", platform="instagram",
                           format="Reel", idea="x", hook="x", script="x", caption="x", hashtags_json=[], location_tag="x", cta="x",
                           promo_code=code, justification="x"))
        with pytest.raises(Exception):
            db.commit()  # code promo unique en base
        db.rollback()
    client.delete(f"/api/businesses/{b['id']}", headers=auth)
    with SessionLocal() as db:
        assert db.scalar(select(Analysis)) is None and db.scalar(select(PlannedPost)) is None and db.scalar(select(Business)) is None


def test_delete_account_removes_all_data(client, auth):
    b = create_business(client, auth)
    run_analysis(client, auth, b["id"])
    assert client.request("DELETE", "/api/auth/account", headers=auth, json={"password": "Tajine-Maarif-2026!"}).status_code == 200
    with SessionLocal() as db:
        for table in ("business", "analysis", "content_plan", "planned_post", "niche", "refresh_session"):
            assert db.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar() == 0, table


def test_swagger_available(client):
    spec = client.get("/openapi.json").json()
    assert "/api/businesses/{business_id}/analyses" in spec["paths"] and "/api/plans/{plan_id}/pdf" in spec["paths"]
    assert client.get("/docs").status_code == 200


def test_niche_decision_and_next_plan_from_review(client, auth):
    b = create_business(client, auth)
    a = run_analysis(client, auth, b["id"])
    plan_id = a["plans"][0]["id"]
    assert client.post(f"/api/plans/{plan_id}/niche-decision", headers=auth, json={"decision": "valider"}).status_code == 409
    posts = client.get(f"/api/plans/{plan_id}", headers=auth).json()["posts"]
    for i, p in enumerate(posts):  # vues nulles : aucune division par zéro, aucun taux inventé
        client.put(f"/api/posts/{p['id']}/result", headers=auth, json={"promo_uses": 2 if i == 0 else 0, "views": 0, "likes": 3})
    rev = client.post(f"/api/plans/{plan_id}/review", headers=auth).json()
    assert rev["review"]["avg_engagement_rate"] is None and rev["review"]["collect"]["posts_with_results"] == 7
    assert list(rev["timings"]) == ["results_collector", "performance_checker", "content_creator", "validate"]
    assert client.post(f"/api/plans/{plan_id}/niche-decision", headers=auth, json={"decision": "reviser"}).status_code == 422
    d = client.post(f"/api/plans/{plan_id}/niche-decision", headers=auth,
                    json={"decision": "reviser", "label": "Salariés des bureaux voisins"}).json()
    assert d["niche"]["label"] == "Salariés des bureaux voisins" and d["niche"]["previous"] != d["niche"]["label"]
    nxt = client.post(f"/api/analyses/{a['id']}/plans", headers=auth, json={"language": "fr", "parent_plan_id": plan_id}).json()
    assert nxt["parent_plan_id"] == plan_id and len(nxt["posts"]) == 7
    stored = client.get(f"/api/plans/{plan_id}", headers=auth).json()["review"]["niche_decision"]
    assert stored["decision"] == "reviser"
