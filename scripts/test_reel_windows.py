"""Tests en conditions réelles, à lancer sur le PC (Windows ou Linux) où le réseau et Ollama sont disponibles.

Usage : python scripts/test_reel_windows.py [--ollama-seulement] [--sans-ollama]

Trois parties, chacune indépendante (une panne n'arrête pas les autres) :
  A. Services externes : Nominatim, Overpass, AlAdhan, Tavily, Gemini, Groq, Ollama, Instagram (configuration).
  B. Ollama : pour chaque modèle génératif installé, appel RÉEL des agents LLM (Audience Discovery, Content Creator
     en français et en arabe, Performance Checker) avec contrôle du JSON, du schéma et de critères de qualité.
  C. Analyse complète en mode réel (graphe LangGraph) sur trois commerces de test, avec la méthode de chaque agent.

Rien n'est inventé : chaque résultat est mesuré pendant l'exécution. Les sorties brutes vont dans logs/, la synthèse
dans resultats/tests_reels.json et resultats/tests_reels.md. Aucune clé ni aucun secret n'est écrit dans ces fichiers.
Une base SQLite temporaire est utilisée (aucune donnée personnelle n'est stockée).
"""
from __future__ import annotations

import asyncio
import json
import os
import platform
import re
import sys
import tempfile
import time
import traceback
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOGS, RES = ROOT / "logs", ROOT / "resultats"
LOGS.mkdir(exist_ok=True)
RES.mkdir(exist_ok=True)
_tmp = tempfile.mkdtemp(prefix="lb_reel_")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/reel.db"   # base jetable : le cache des tests n'est pas mélangé
for k, v in {"JWT_SECRET": "test-reel-" + "x" * 32, "EMAIL_HASH_KEY": "test-reel"}.items():
    os.environ.setdefault(k, v)
sys.path.insert(0, str(ROOT / "backend"))

import httpx  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.database import init_db  # noqa: E402

S = get_settings()
SECRETS = [x for x in (S.gemini_api_key, S.groq_api_key, S.tavily_api_key, S.instagram_app_secret) if x]
STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")
LOG_FILE = LOGS / f"tests_reels_{STAMP}.log"

# Commerces de test : adresses de quartiers réels, noms explicitement fictifs (aucune donnée de vrai commerce).
BUSINESSES = [
    {"id": "t1", "name": "Dar Tajine (fictif)", "address": "Boulevard Massira Al Khadra, Maârif", "city": "Casablanca",
     "service_type": "Restaurant marocain", "avg_price": 80, "highlights": "tajines maison"},
    {"id": "t2", "name": "Salon Belle Rose (fictif)", "address": "Avenue de France, Agdal", "city": "Rabat",
     "service_type": "Salon de beauté", "avg_price": 150, "highlights": "soins naturels"},
    {"id": "t3", "name": "Atlas Fitness (fictif)", "address": "Avenue Mohammed V, Guéliz", "city": "Marrakech",
     "service_type": "Salle de sport", "avg_price": 250, "highlights": "cours collectifs"},
]


def redact(text: str) -> str:
    for s in SECRETS:
        text = text.replace(s, "***")
    return text


def log(msg: str) -> None:
    line = redact(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
    print(line, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def dump(name: str, data) -> Path:
    p = LOGS / f"{STAMP}_{name}.json"
    p.write_text(redact(json.dumps(data, ensure_ascii=False, indent=2, default=str)), encoding="utf-8")
    return p


async def timed(coro):
    t0 = time.perf_counter()
    try:
        return await coro, round(time.perf_counter() - t0, 2), None
    except Exception as exc:  # le message exact est conservé dans le journal
        return None, round(time.perf_counter() - t0, 2), f"{exc.__class__.__name__}: {getattr(exc, 'message', None) or exc}"


# ---------------------------------------------------------------- A. services externes
async def part_a() -> list[dict]:
    from app.connectors import llm, osm, web
    rows = []

    async def check(name, coro, detail_fn, needs=None):
        if callable(coro) and not hasattr(coro, "send"):
            coro = coro() if (needs is None or needs) else None
        if needs is not None and not needs:
            rows.append({"service": name, "statut": "non configuré", "duree_s": None, "detail": "clé absente dans .env"})
            log(f"A  {name:<26} non configuré (clé absente)")
            return None
        res, dt, err = await timed(coro)
        row = {"service": name, "statut": "OK" if err is None else "ÉCHEC", "duree_s": dt,
               "detail": detail_fn(res) if err is None else err}
        rows.append(row)
        log(f"A  {name:<26} {row['statut']:<6} {dt:>6}s  {row['detail']}")
        return res

    geo = await check("Nominatim (géocodage)", osm.geocode(BUSINESSES[0]["address"], BUSINESSES[0]["city"]),
                      lambda r: f"{r['lat']:.5f}, {r['lon']:.5f}")
    if geo:
        await check("Overpass (lieux à 1 km)", osm.places_around(geo["lat"], geo["lon"]),
                    lambda r: ", ".join(f"{k}={len(v)}" for k, v in r.items() if v) or "aucun lieu")
        await check("Overpass (concurrents)", osm.competitors_around(geo["lat"], geo["lon"], BUSINESSES[0]["service_type"]),
                    lambda r: f"{len(r)} concurrents")
    today = date.today()
    await check("AlAdhan (calendrier hégirien)", web.hijri_month(today.year, today.month),
                lambda r: f"{len(r)} jours reçus")
    await check("Tavily (recherche web)", lambda: web.tavily_search("restaurant marocain Casablanca tendances", 3),
                lambda r: f"{len(r)} résultats", needs=S.tavily_api_key)
    sys_prompt = 'Réponds par un JSON {"ok": true, "langue": "fr"}.'
    await check(f"Gemini ({S.gemini_model})", lambda: llm._gemini(sys_prompt, "test"), lambda r: r[:60].replace("\n", " "),
                needs=S.gemini_api_key)
    await check(f"Groq ({S.groq_model})", lambda: llm._groq(sys_prompt, "test"), lambda r: r[:60].replace("\n", " "),
                needs=S.groq_api_key)

    async def tags():
        async with httpx.AsyncClient(timeout=10) as c:
            r = await c.get(f"{S.ollama_url.rstrip('/')}/api/tags")
            r.raise_for_status()
            return [m["name"] for m in r.json().get("models", [])]
    models = await check("Ollama (serveur local)", tags(), lambda r: ", ".join(r) or "aucun modèle")
    ig = bool(S.instagram_app_id and S.instagram_app_secret and S.instagram_redirect_uri)
    rows.append({"service": "Instagram (API officielle)", "statut": "configuré" if ig else "non configuré", "duree_s": None,
                 "detail": "connexion OAuth à tester dans l'application avec le compte de test" if ig else
                 "INSTAGRAM_APP_ID / SECRET / REDIRECT_URI absents"})
    log(f"A  Instagram                  {'configuré' if ig else 'non configuré'} (test OAuth réel = action humaine)")
    return rows, (models or [])


# ---------------------------------------------------------------- B. Ollama avec les agents
AR = re.compile(r"[\u0600-\u06FF]")
FR_WORDS = re.compile(r"\b(le|la|les|des|du|et|pour|avec|votre|vous|nous|une|un)\b", re.I)


def quality_plan(plan: dict, language: str, business: dict | None = None) -> dict:
    posts = plan["posts"]
    caps = [p["caption"] for p in posts]
    text = " ".join(caps)
    for proper in ([business["name"], business["address"], business["city"]] if business else []):
        text = text.replace(proper, " ")  # noms propres en lettres latines exclus du taux de texte arabe
    letters = [c for c in text if c.isalpha()]
    ar_ratio = round(sum(1 for c in letters if AR.match(c)) / max(1, len(letters)), 2)
    checks = {
        "7_jours_distincts": len({p["day"] for p in posts}) == 7,
        "instagram_et_tiktok": {"instagram", "tiktok"} <= {p["platform"] for p in posts},
        "legendes_differentes": len(set(caps)) == 7,
        "hashtags_3_a_15": all(3 <= len(p["hashtags"]) <= 15 for p in posts),
        "horaires_valides": all(re.fullmatch(r"\d{2}:\d{2}", p["time"]) for p in posts),
        "codes_promo_uniques": len({p["promo_code"] for p in posts}) == 7,
    }
    if language == "ar":
        checks["texte_arabe_majoritaire"] = ar_ratio >= 0.6
    else:
        checks["texte_francais"] = ar_ratio < 0.1 and len(FR_WORDS.findall(text)) >= 14
    return {"criteres": checks, "taux_caracteres_arabes": ar_ratio, "score": f"{sum(checks.values())}/{len(checks)}",
            "longueur_moyenne_legende": round(sum(map(len, caps)) / 7)}


async def part_b(models: list[str]) -> list[dict]:
    from app.agents import audience_discovery, content_creator, performance_checker
    from app.connectors import demo
    from app.schemas.agents import BusinessIn, NicheItem
    gen_models = [m for m in models if "embed" not in m.lower()]
    if "--tous-modeles" not in sys.argv and S.ollama_model:   # par défaut : seulement le modèle configuré dans .env
        gen_models = [m for m in gen_models if m == S.ollama_model or m == S.ollama_model + ":latest"]
    if not gen_models:
        log("B  aucun modèle Ollama génératif installé : partie ignorée")
        return []
    biz = BusinessIn.model_validate(BUSINESSES[0])
    # Entrées de l'agent : données de démonstration (étiquetées) pour tester le LLM indépendamment du réseau.
    lat, lon = 33.5869, -7.6324
    zone = demo.places_around(lat, lon, "t1")
    collected = {"zone": {"counts": {k: len(v) for k, v in zone.items()}, "places": [p for v in zone.values() for p in v][:12],
                          "provenance": {"source": "Données de démonstration", "demo": True}},
                 "competitors": {"count": 4, "nearest_m": 180, "opportunities": ["peu de concurrents présents sur Instagram"]},
                 "calendar": {"occasions": [{"date": "2027-01-01", "name": "Nouvel An", "kind": "nationale", "idea": "menu spécial"}]},
                 "failed": []}
    S.llm_order, S.gemini_api_key, S.groq_api_key = "ollama", "", ""   # Ollama seul : aucun secours LLM caché
    S.ollama_arabic = "llm"  # partie B : on mesure l'arabe réellement produit par le modèle local
    rows = []
    for model in gen_models:
        S.ollama_model = model
        log(f"B  === modèle {model} ===")
        row = {"modele": model, "etapes": []}
        niches_out, dt, err = await timed(audience_discovery.run(biz, collected))
        step = {"agent": "Audience Discovery", "duree_s": dt, "erreur": err,
                "methode": getattr(niches_out, "generator", None)}
        if niches_out:
            step["niches"] = [f"{n.label} ({n.score})" for n in niches_out.niches]
        row["etapes"].append(step)
        log(f"B  Audience Discovery  {dt:>7}s  méthode={step['methode']}  {err or step.get('niches')}")
        niches = niches_out.niches if niches_out else [
            NicheItem(rank=1, label="Étudiants du quartier", score=70, justification="Entrée de secours pour le test."),
            NicheItem(rank=2, label="Familles du voisinage", score=55, justification="Entrée de secours pour le test.")]
        for lang in ("fr", "ar"):
            plan, dt, err = await timed(content_creator.run(biz, niches, collected, lang, []))
            step = {"agent": f"Content Creator ({lang.upper()})", "duree_s": dt, "erreur": err,
                    "methode": getattr(plan, "generator", None)}
            if plan:
                d = plan.model_dump()
                step["qualite"] = quality_plan(d, lang, BUSINESSES[0])
                step["exemples"] = [{k: p[k] for k in ("day", "platform", "format", "hook", "caption", "hashtags")} for p in d["posts"][:2]]
                dump(f"ollama_{re.sub(r'[^a-z0-9]+', '_', model.lower())}_planning_{lang}", d)
            row["etapes"].append(step)
            log(f"B  Content Creator {lang.upper()}  {dt:>7}s  méthode={step['methode']}  "
                f"{err or step['qualite']['score'] + ' critères ; arabe=' + str(step['qualite']['taux_caracteres_arabes'])}")
        posts = [{"id": f"p{i}", "day": d, "platform": "instagram" if i % 2 else "tiktok", "format": "Reel",
                  "result": {"promo_uses": u, "views": 800, "likes": 30, "comments": 4, "shares": 2}}
                 for i, (d, u) in enumerate(zip(["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"], [5, 0, 2, 0, 3, 1, 0]))]
        rev, dt, err = await timed(performance_checker.run(posts, niches[0].label))
        step = {"agent": "Performance Checker", "duree_s": dt, "erreur": err, "methode": getattr(rev, "generator", None)}
        if rev:
            step["recommandations"] = rev.recommendations[:3]
        row["etapes"].append(step)
        log(f"B  Performance Checker {dt:>7}s  méthode={step['methode']}  {err or ''}")
        llm_ok = sum(1 for e in row["etapes"] if (e["methode"] or "").startswith("llm:"))
        row["synthese"] = f"{llm_ok}/{len(row['etapes'])} étapes produites par le LLM (les autres : règles de secours)"
        rows.append(row)
    return rows


# ---------------------------------------------------------------- C. analyse complète en mode réel
async def part_c() -> list[dict]:
    from app import graph
    S.mode = "real"
    rows = []
    for b in BUSINESSES:
        log(f"C  === {b['name']} ({b['service_type']}, {b['city']}) ===")
        # Comme dans l'application : à l'enregistrement de la fiche, géolocalisation et pré-collecte OpenStreetMap en tâche de fond
        from app.connectors import gateway
        t_pre = time.perf_counter()
        pre_err = None
        try:
            geo = await gateway.geocode(b["address"], b["city"])
            b = {**b, "lat": geo["lat"], "lon": geo["lon"]}
            await gateway.prefetch_area(geo["lat"], geo["lon"], b["service_type"])
        except Exception as exc:  # noqa: BLE001
            pre_err = f"{exc.__class__.__name__}: {getattr(exc, 'message', exc)}"
        pre_s = round(time.perf_counter() - t_pre, 2)
        log(f"C  pré-collecte (enregistrement de la fiche) : {pre_s} s {pre_err or ''}")
        t0 = time.perf_counter()
        events = []
        try:
            state = await graph.run_analysis(dict(b), None, "fr", on_progress=lambda *e: events.append(e))
        except Exception as exc:
            log(f"C  ÉCHEC global : {exc!r}")
            rows.append({"commerce": b["name"], "statut": "échec", "erreur": repr(exc)})
            continue
        wall = round(time.perf_counter() - t0, 2)
        agents = {name: {"statut": t.get("status"), "duree_s": t.get("duration_s"), "methode": t.get("method"),
                         "resume": t.get("summary"), "demo": t.get("demo")} for name, t in state.get("timings", {}).items()}
        for name, a in agents.items():
            log(f"C  {name:<20} {a['statut']:<7} {a['duree_s']!s:>7}s  {a['methode'] or '':<22} {a['resume'] or ''}")
        for e in state.get("errors", []):
            log(f"C  erreur {e['agent']} : {e['message']}")
        plan = state.get("plan") or {}
        dump(f"analyse_reelle_{b['id']}", {k: state.get(k) for k in
             ("business", "zone", "competitors", "reputation", "calendar", "trends", "performance", "niches", "plan", "errors", "timings")})
        rows.append({"commerce": b["name"], "type": b["service_type"], "ville": b["city"], "duree_totale_s": wall,
                     "precollecte_s": pre_s, "precollecte_erreur": pre_err, "sous_3_min": wall <= 180,
                     "statut": "terminé" if plan else "sans planning", "parallelisme": graph.parallelism_proof(state.get("timings", {})),
                     "agents": agents, "erreurs": state.get("errors", []),
                     "niches": [n["label"] for n in state.get("niches") or []], "publications": len(plan.get("posts", [])),
                     "sources": sorted({(state.get(k) or {}).get("provenance", {}).get("source", "")
                                        for k in ("zone", "competitors", "reputation", "trends", "calendar")} - {""})})
    return rows


def write_report(info, a_rows, b_rows, c_rows) -> None:
    data = {"execution": info, "services": a_rows, "ollama": b_rows, "analyses_reelles": c_rows}
    (RES / "tests_reels.json").write_text(redact(json.dumps(data, ensure_ascii=False, indent=2, default=str)), encoding="utf-8")
    md = [f"# Tests en conditions réelles — {info['date']}", "",
          f"Machine : {info['machine']} — Python {info['python']} — ordre LLM : {info['ordre_llm']}", "",
          "Toutes les valeurs ci-dessous ont été mesurées pendant cette exécution (journal brut : "
          f"`logs/{LOG_FILE.name}`). Les noms de commerces sont fictifs ; les adresses sont des quartiers réels.", "",
          "## A. Services externes", "", "| Service | Statut | Durée (s) | Détail |", "|---|---|---|---|"]
    md += [f"| {r['service']} | {r['statut']} | {r['duree_s'] if r['duree_s'] is not None else '—'} | {r['detail']} |" for r in a_rows]
    md += ["", "## B. Ollama avec les agents (Ollama seul, sans secours LLM)", ""]
    for r in b_rows:
        md += [f"### Modèle `{r['modele']}` — {r['synthese']}", "", "| Agent | Méthode | Durée (s) | Résultat |", "|---|---|---|---|"]
        for e in r["etapes"]:
            res = e["erreur"] or (e.get("qualite", {}).get("score", "") + " critères" if e.get("qualite") else ", ".join(e.get("niches", [])) or "OK")
            md.append(f"| {e['agent']} | {e['methode'] or '—'} | {e['duree_s']} | {res} |")
        md.append("")
    if not b_rows:
        md += ["Non exécuté (Ollama absent ou partie désactivée).", ""]
    md += ["## C. Analyse complète en mode réel", ""]
    for r in c_rows:
        if "agents" not in r:
            md += [f"- {r['commerce']} : échec ({r.get('erreur')})"]
            continue
        md += [f"### {r['commerce']} — {r['type']}, {r['ville']} — {r['statut']} en {r['duree_totale_s']} s "
               f"({'moins' if r.get('sous_3_min') else 'plus'} de 3 min ; pré-collecte à l'enregistrement : {r.get('precollecte_s')} s)",
               f"Parallélisme mesuré : {r['parallelisme']}  ", f"Sources : {', '.join(r['sources']) or '—'}  ",
               f"Niches : {', '.join(r['niches']) or '—'} ; publications : {r['publications']}", "",
               "| Agent | Statut | Durée (s) | Méthode | Résumé |", "|---|---|---|---|---|"]
        md += [f"| {n} | {a['statut']} | {a['duree_s']} | {a['methode'] or '—'} | {a['resume'] or ''} |" for n, a in r["agents"].items()]
        md += [f"| erreur | {e['agent']} | | | {e['message']} |" for e in r["erreurs"]] + [""]
    (RES / "tests_reels.md").write_text(redact("\n".join(md)), encoding="utf-8")


async def main() -> None:
    init_db()
    args = set(sys.argv[1:])
    info = {"date": datetime.now().isoformat(timespec="seconds"), "machine": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(), "ordre_llm": ",".join(S.llm_providers), "mode_env": S.mode}
    log(f"Début des tests réels — {info}")
    a_rows, models, b_rows, c_rows = [], [], [], []
    if "--ollama-seulement" not in args:
        try:
            a_rows, models = await part_a()
        except Exception:
            log("A  erreur inattendue :\n" + traceback.format_exc())
    else:
        try:
            async with httpx.AsyncClient(timeout=10) as c:
                models = [m["name"] for m in (await c.get(f"{S.ollama_url.rstrip('/')}/api/tags")).json().get("models", [])]
        except Exception as exc:
            log(f"B  Ollama injoignable : {exc!r}")
    saved = (S.llm_order, S.gemini_api_key, S.groq_api_key, S.ollama_model)
    if "--sans-ollama" not in args:
        S.ollama_model = S.ollama_model or next((m for m in models if "embed" not in m), "")
        try:
            b_rows = await part_b(models)
        except Exception:
            log("B  erreur inattendue :\n" + traceback.format_exc())
    S.llm_order, S.gemini_api_key, S.groq_api_key, S.ollama_model = saved
    S.ollama_arabic = os.environ.get("OLLAMA_ARABIC", "regles").lower()
    if not S.ollama_model and any("embed" not in m for m in models):
        S.ollama_model = next(m for m in models if "embed" not in m)   # modèle installé utilisé pour la partie C
    if "--ollama-seulement" not in args:
        try:
            c_rows = await part_c()
        except Exception:
            log("C  erreur inattendue :\n" + traceback.format_exc())
    write_report(info, a_rows, b_rows, c_rows)
    log(f"Terminé. Synthèse : resultats/tests_reels.md ; journal : logs/{LOG_FILE.name}")


if __name__ == "__main__":
    asyncio.run(main())
