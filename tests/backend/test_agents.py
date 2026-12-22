"""Tests unitaires des 9 agents (LLM et services externes simulés)."""
from datetime import date

import pytest

from app.agents import (audience_discovery, calendar, common, competitor, content_creator, geo_zone, performance_analyst,
                        performance_checker, reputation, trend)
from app.agents.common import AgentError
from app.agents.performance_analyst import InstagramAccess
from app.config import get_settings
from app.connectors import gateway, llm
from app.connectors.base import ExternalServiceError, NotConfiguredError
from app.schemas.agents import BusinessIn, NicheItem, NicheOut, PlanOut

BIZ = BusinessIn(id="b1", name="Dar Tajine", address="Maârif", city="Casablanca", service_type="Restaurant marocain",
                 avg_price=60, highlights="tajine", lat=33.5852, lon=-7.6324)


@pytest.fixture
def real(monkeypatch):
    monkeypatch.setattr(get_settings(), "mode", "real")


def fake_llm(monkeypatch, *responses):
    """Simule le LLM : renvoie successivement les réponses données (dict ou exception)."""
    calls = []

    async def _complete(system, user):
        calls.append(user)
        r = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(r, Exception):
            raise r
        return llm.LLMResult(r, "gemini")
    monkeypatch.setattr(llm, "complete_json", _complete)
    return calls


# --- Agent 1 ---
async def test_geo_zone_profiles_weighted(real, monkeypatch):
    async def places(lat, lon, seed, service_type=""):
        return {"bureaux": [{"name": "Tour A", "lat": 33.586, "lon": -7.632, "distance_m": 100, "tags": {}}] * 3,
                "enseignement": [{"name": "École B", "lat": 33.59, "lon": -7.63, "distance_m": 900, "tags": {}}]}, "OSM"
    monkeypatch.setattr(gateway, "places_around", places)
    out = await geo_zone.run(BIZ)
    assert out.counts == {"bureaux": 3, "enseignement": 1}
    assert out.profiles[0].label == "Employés de bureau" and out.profiles[0].weight > 0.8
    assert out.provenance.source == "OSM" and not out.provenance.demo


async def test_geo_zone_requires_coordinates():
    with pytest.raises(AgentError):
        await geo_zone.run(BIZ.model_copy(update={"lat": None}))


def test_proximity_weight():
    assert geo_zone.proximity_weight(0) == 1.0 and geo_zone.proximity_weight(1000) == 0.2 and geo_zone.proximity_weight(5000) == 0.2


# --- Agent 2 ---
async def test_competitor_excludes_self_and_finds_opportunities(real, monkeypatch):
    async def comps(lat, lon, st, seed):
        return [{"name": "Dar Tajine", "lat": 1, "lon": 1, "distance_m": 0, "tags": {}},
                {"name": "Snack A", "lat": 1, "lon": 1, "distance_m": 150, "tags": {}},
                {"name": "Resto B", "lat": 1, "lon": 1, "distance_m": 250, "tags": {"website": "https://b.ma"}}], "OSM"
    monkeypatch.setattr(gateway, "competitors_around", comps)
    out = await competitor.run(BIZ)
    assert out.count == 2 and out.nearest_m == 150 and out.online_presence_rate == 0.5
    assert any("300 m" in o for o in out.opportunities)
    assert any("Instagram" in o for o in out.opportunities)


async def test_competitor_service_error_is_agent_error(real, monkeypatch):
    async def boom(*a):
        raise ExternalServiceError("Overpass", "délai d'attente dépassé")
    monkeypatch.setattr(gateway, "competitors_around", boom)
    with pytest.raises(AgentError, match="délai"):
        await competitor.run(BIZ)


# --- Agent 3 ---
async def test_reputation_not_found_says_so(real, monkeypatch):
    async def search(q, **k):
        return [{"title": "Autre restaurant", "url": "https://x", "content": "rien à voir"}], "Tavily"
    monkeypatch.setattr(gateway, "web_search", search)
    out = await reputation.run(BIZ)
    assert out.found is False and "Aucun avis" in out.summary and out.strengths == []


async def test_reputation_llm_points_must_cite_real_sources(real, monkeypatch):
    async def search(q, **k):
        return [{"title": "Dar Tajine avis", "url": "https://avis.ma/1", "content": "Dar Tajine : portions copieuses"}], "Tavily"
    monkeypatch.setattr(gateway, "web_search", search)
    fake_llm(monkeypatch, {"summary": "Bonne image.", "strengths": [
        {"text": "Portions copieuses", "source_url": "https://avis.ma/1"},
        {"text": "Point inventé", "source_url": "https://inventee.com"}], "weaknesses": []})
    out = await reputation.run(BIZ)
    assert [p.text for p in out.strengths] == ["Portions copieuses"]
    assert out.generator == "llm:gemini" and out.sources[0].url == "https://avis.ma/1"


async def test_reputation_without_llm_keeps_sources(real, monkeypatch):
    async def search(q, **k):
        return [{"title": "Dar Tajine", "url": "https://avis.ma/1", "content": "Dar Tajine super"}], "Tavily"
    monkeypatch.setattr(gateway, "web_search", search)
    fake_llm(monkeypatch, NotConfiguredError("LLM", "aucun"))
    out = await reputation.run(BIZ)
    assert out.found and out.generator == "regles" and len(out.sources) == 1


# --- Agent 4 ---
async def test_calendar_detects_new_year_and_ramadan():
    out = await calendar.run(date(2026, 12, 19))
    names = [o.name for o in out.occasions]
    assert "Nouvel An" in names and "Fêtes de fin d'année" in names
    assert "Manifeste de l'Indépendance" not in names  # 11/01 hors de la fenêtre de 21 jours
    assert out.start == "2026-12-19" and out.end == "2027-01-08"
    out2 = await calendar.run(date(2027, 2, 1))
    ramadan = [o for o in out2.occasions if "Ramadan" in o.name]
    assert ramadan and ramadan[0].approximate and ramadan[0].kind == "religieuse"
    assert any(o.name == "Saint-Valentin" for o in out2.occasions)


# --- Agent 5 ---
async def test_trend_llm_and_rule_fallback(real, monkeypatch):
    async def search(q, **k):
        return [{"title": "Les menus midi rapides cartonnent", "url": "https://t.ma/1", "content": "Reels de menus midi"}], "Tavily"
    monkeypatch.setattr(gateway, "web_search", search)
    fake_llm(monkeypatch, {"trends": [{"title": "Menus midi", "description": "d", "format": "Reel", "source_url": "https://t.ma/1"}]})
    out = await trend.run(BIZ)
    assert out.found and out.trends[0].title == "Menus midi" and out.generator.startswith("llm")
    fake_llm(monkeypatch, ExternalServiceError("LLM", "quota"))
    out2 = await trend.run(BIZ)
    assert out2.generator == "regles" and out2.trends[0].source_url == "https://t.ma/1"


# --- Agent 6 ---
def test_engagement_rate_rules():
    assert performance_analyst.engagement_rate(450, 35, 90, 5000) == 11.5
    assert performance_analyst.engagement_rate(10, 1, 1, 0) is None
    assert performance_analyst.engagement_rate(10, None, 1, 100) == 11.0


async def test_performance_not_connected():
    out = await performance_analyst.run(None, "b1")
    assert out.connected is False and out.posts_analyzed == 0


async def test_performance_demo_account_analysis():
    out = await performance_analyst.run(InstagramAccess(None, None, True), "b1")
    assert out.connected and out.posts_analyzed == 12 and out.best_format in {"Reel", "Photo", "Carrousel"}
    assert out.by_format[0].avg_engagement_rate >= out.by_format[-1].avg_engagement_rate
    assert out.provenance.demo and out.message == "Données de démonstration"


# --- Agent 7 ---
COLLECTED = {"zone": {"counts": {"bureaux": 3}, "profiles": [
    {"label": "Employés de bureau", "weight": 0.7, "evidence": "3 lieux bureaux"},
    {"label": "Étudiants et lycéens", "weight": 0.3, "evidence": "1 lieu enseignement"}]},
    "competitors": {"count": 2, "opportunities": []}, "reputation": {"found": False}, "calendar": {"occasions": []},
    "trends": {"trends": []}, "performance": {"connected": False}}


async def test_audience_rules_two_niches(monkeypatch):
    fake_llm(monkeypatch, NotConfiguredError("LLM", "aucun"))
    out = await audience_discovery.run(BIZ, COLLECTED)
    assert [n.rank for n in out.niches] == [1, 2] and "Employés de bureau" in out.niches[0].label
    assert all(0 <= n.score <= 100 for n in out.niches) and out.generator == "regles"


async def test_audience_invalid_json_retried_then_flagged(monkeypatch):
    bad = {"niches": [{"rank": 1, "label": "x", "score": 150, "justification": "court"}]}
    calls = fake_llm(monkeypatch, bad, bad)
    out = await audience_discovery.run(BIZ, COLLECTED)
    assert len(calls) == 2  # une nouvelle tentative
    assert "invalide" in out.generator


async def test_llm_structured_raises_after_two_invalid(monkeypatch):
    fake_llm(monkeypatch, {"niches": []}, {"niches": []})
    with pytest.raises(AgentError, match="deux fois"):
        await common.llm_structured("Test", "audience_discovery", {}, NicheOut)


async def test_audience_requires_data():
    with pytest.raises(AgentError):
        await audience_discovery.run(BIZ, {})


# --- Agent 8 ---
NICHES = [NicheItem(rank=1, label="Employés de bureau, pause déjeuner 12h-14h", score=80, justification="beaucoup de bureaux autour"),
          NicheItem(rank=2, label="Étudiants et lycéens, après les cours", score=55, justification="deux écoles proches")]


async def test_content_rules_seven_posts_unique_codes(monkeypatch):
    fake_llm(monkeypatch, NotConfiguredError("LLM", "aucun"))
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "fr")
    assert len(plan.posts) == 7 and len({p.promo_code for p in plan.posts}) == 7
    assert {p.platform for p in plan.posts} == {"instagram", "tiktok"}
    assert all("#casablanca" in p.hashtags for p in plan.posts)
    assert all(p.promo_code.startswith("DAR") for p in plan.posts)


async def test_content_arabic(monkeypatch):
    fake_llm(monkeypatch, NotConfiguredError("LLM", "aucun"))
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "ar")
    assert plan.language == "ar" and any("\u0600" <= ch <= "\u06ff" for ch in plan.posts[0].caption)


async def test_content_llm_output_validated(monkeypatch):
    post = {"time": "11:30", "platform": "instagram", "format": "Reel", "idea": "Menu midi rapide", "hook": "Pause déj ?",
            "script": "Plan 1 accroche, plan 2 plat", "caption": "Menu midi à Maârif, venez !", "hashtags": ["casablanca", "#maarif", "#tajine"],
            "location_tag": "Dar Tajine", "cta": "Montrez le code", "justification": "Niche bureaux, format Reel performant"}
    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    good = {"posts": [{**post, "day": d, "time": "23:59", "caption": f"Légende numéro {i} à Maârif", "platform": "tiktok" if i % 2 else "instagram"}
                      for i, d in enumerate(days)]}
    fake_llm(monkeypatch, good)
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "fr")
    assert plan.generator == "llm:gemini" and plan.posts[0].hashtags[0] == "#casablanca"
    draft = content_creator.rule_based(BIZ, NICHES, COLLECTED, "fr", [])
    # la structure du brouillon (horaires, plateformes, formats) est rétablie, les textes viennent du LLM
    assert [p.time for p in plan.posts] == [p.time for p in draft.posts] and plan.posts[3].caption == "Légende numéro 3 à Maârif"
    repeated = {"posts": [{**post, "day": d, "platform": "tiktok" if i % 2 else "instagram"} for i, d in enumerate(days)]}
    fake_llm(monkeypatch, repeated)
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "fr")
    assert plan.generator == "regles (sortie LLM invalide)"  # légendes identiques refusées
    with pytest.raises(ValueError):
        PlanOut.model_validate({"posts": good["posts"][:6], "generator": "x"})


def test_promo_codes_unique_and_unambiguous():
    codes = content_creator.promo_codes("Café des Arts", 50)
    assert len(set(codes)) == 50 and all(c.startswith("CAF") and not set(c[3:]) & set("01OI") for c in codes)


# --- Agent 9 ---
POSTS = [{"id": f"p{i}", "day": d, "platform": "instagram" if i % 2 == 0 else "tiktok", "format": "Reel",
          "result": {"promo_uses": u, "views": 1000, "likes": 50, "comments": 5, "shares": 5}}
         for i, (d, u) in enumerate(zip(["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"], [14, 0, 3, 0, 6, 1, 0]))]


async def test_checker_scores_and_instructions(monkeypatch):
    fake_llm(monkeypatch, NotConfiguredError("LLM", "aucun"))
    out = await performance_checker.run(POSTS, "Employés de bureau")
    assert out.total_promo_uses == 24 and out.best_posts[0] == "p0" and out.niche_confirmed
    assert out.instructions_for_next and out.generator == "regles"


async def test_checker_requires_results():
    with pytest.raises(AgentError, match="aucun résultat"):
        await performance_checker.run([{**p, "result": None} for p in POSTS], "x")


async def test_content_small_model_missing_fields_completed_and_labelled(monkeypatch):
    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    posts = [{"day": d, "time": "12:00", "platform": "instagram", "format": "Reel", "idea": f"Idée {i} du jour",
              "hook": f"Accroche {i}", "script": f"Script de la publication {i}", "caption": f"Légende différente {i} à Maârif",
              "hashtags": ["#maarif"], "location_tag": "Dar Tajine", "cta": "Venez avec le code"} for i, d in enumerate(days)]
    fake_llm(monkeypatch, {"posts": posts})  # justification absente, un seul hashtag : défauts typiques d'un modèle 3B
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "fr")
    assert plan.generator == "llm:gemini + règles (champs complétés)"
    assert all(len(p.justification) >= 10 and len(p.hashtags) >= 3 for p in plan.posts)
    assert plan.posts[2].caption == "Légende différente 2 à Maârif"


async def test_content_invented_offer_or_review_replaced(monkeypatch):
    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    posts = [{"day": d, "time": "12:00", "platform": "instagram", "format": "Reel", "idea": f"Idée {i} du jour",
              "hook": f"Accroche {i}", "script": f"Script de la publication {i}", "caption": f"Légende différente {i} à Maârif",
              "hashtags": ["#maarif", "#tajine", "#casa"], "location_tag": "Dar Tajine", "cta": "Venez avec le code",
              "justification": "Niche bureaux et occasion"} for i, d in enumerate(days)]
    posts[1]["caption"] = "Profitez de notre offre spéciale : -20 % cette semaine !"
    posts[4]["caption"] = "Nos clients nous disent : « le meilleur tajine que j'ai jamais mangé »"
    fake_llm(monkeypatch, {"posts": posts})
    plan = await content_creator.run(BIZ, NICHES, {**COLLECTED, "reputation": {}}, "fr")
    assert "2 textes non sourcés remplacés" in plan.generator
    assert all("offre spéciale" not in p.caption and "jamais mangé" not in p.caption for p in plan.posts)
    assert plan.posts[0].caption == "Légende différente 0 à Maârif"


async def test_content_light_mode_for_local_model(monkeypatch):
    days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
    monkeypatch.setattr(llm, "configured_providers", lambda: ["ollama"])
    fake_llm(monkeypatch, {"posts": [{"day": d, "hook": f"Accroche {i}", "caption": f"Légende {i} pour le Maârif à Casablanca",
                                      "cta": "Venez avec le code de ce post", "hashtags": ["#maarif", "#casablanca", "#tajine"]}
                                     for i, d in enumerate(days)]})
    plan = await content_creator.run(BIZ, NICHES, COLLECTED, "fr")
    draft = content_creator.rule_based(BIZ, NICHES, COLLECTED, "fr", [])
    assert plan.generator == "llm:gemini + règles (idée, script, justification)"
    assert plan.posts[0].caption.startswith("Légende 0") and plan.posts[0].script == draft.posts[0].script
    # arabe avec un modèle local seul : textes arabes relus (règles), sans appel au LLM
    ar = await content_creator.run(BIZ, NICHES, COLLECTED, "ar")
    assert ar.generator == "regles (arabe : modèle local insuffisant)" and len({p.promo_code for p in ar.posts}) == 7
