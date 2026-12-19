"""Validation du workflow complet sur trois types de commerces, via l'API réelle (serveur démarré).

Usage : python scripts/validate_three_businesses.py [http://127.0.0.1:8000]
Résultats écrits dans resultats/validation_trois_commerces.json et .md (mesures réelles de cette exécution).
En mode démo, les fiches sont explicitement fictives.
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
OUT = Path(__file__).resolve().parents[1] / "resultats"
PASSWORD = "Validation-PFA-2026!"
BUSINESSES = [
    {"name": "Dar Tajine (fictif)", "address": "Maârif", "city": "Casablanca", "service_type": "Restaurant marocain"},
    {"name": "Salon Belle Rose (fictif)", "address": "Agdal", "city": "Rabat", "service_type": "Salon de beauté"},
    {"name": "Atlas Fitness (fictif)", "address": "Guéliz", "city": "Marrakech", "service_type": "Salle de sport"},
]


def main() -> None:
    c = httpx.Client(base_url=BASE, timeout=240)
    mode = c.get("/api/config").json()["mode"]
    email = f"validation.{int(time.time())}@exemple.ma"
    c.post("/api/auth/register", json={"email": email, "password": PASSWORD})
    link = c.get("/api/dev/outbox", params={"email": email}).json()[-1]["body"].split("token=")[1].split()[0]
    assert c.post("/api/auth/confirm", json={"token": link}).status_code == 200
    token = c.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    rows = []
    for fiche in BUSINESSES:
        b = c.post("/api/businesses", headers=h, json=fiche).json()
        t0 = time.time()
        aid = c.post(f"/api/businesses/{b['id']}/analyses", headers=h, json={"language": "fr"}).json()["id"]
        while True:
            a = c.get(f"/api/analyses/{aid}", headers=h).json()
            if a["status"] in ("done", "failed"):
                break
            time.sleep(0.5)
        wall = round(time.time() - t0, 2)
        plan = c.get(f"/api/plans/{a['plans'][0]['id']}", headers=h).json() if a["plans"] else {"posts": []}
        codes = [p["promo_code"] for p in plan["posts"]]
        pdf = c.get(f"/api/plans/{plan['id']}/pdf", headers=h) if plan.get("id") else None
        rows.append({
            "commerce": fiche["name"], "type": fiche["service_type"], "statut": a["status"], "duree_serveur_s": a["duration_s"],
            "duree_mesuree_client_s": wall, "parallele": (a["parallelism"] or {}).get("parallel"),
            "lieux_zone": len((a["zone"] or {}).get("places", [])), "concurrents": (a["competitors"] or {}).get("count"),
            "niches": [f"{n['label']} ({n['score']})" for n in a["niches"]], "publications": len(plan["posts"]),
            "codes_uniques": len(set(codes)) == len(codes) == 7, "plateformes": sorted({p["platform"] for p in plan["posts"]}),
            "pdf_octets": len(pdf.content) if pdf is not None and pdf.status_code == 200 else 0,
            "erreurs": a["errors"], "sources": sorted({(a.get(k) or {}).get("provenance", {}).get("source", "") for k in ("zone", "competitors", "reputation", "trends")} - {""}),
        })
    OUT.mkdir(exist_ok=True)
    stamp = datetime.now().isoformat(timespec="seconds")
    (OUT / "validation_trois_commerces.json").write_text(json.dumps({"date": stamp, "mode": mode, "resultats": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    md = [f"# Validation sur trois types de commerces\n", f"Exécution réelle du {stamp} — mode **{mode}**"
          + (" (données de démonstration : fiches et données fictives)" if mode == "demo" else "") + ".\n",
          "| Commerce | Statut | Durée (s) | Parallèle | Lieux | Concurrents | Niches | Posts | Codes uniques | PDF (octets) | Erreurs |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in rows:
        md.append(f"| {r['commerce']} | {r['statut']} | {r['duree_mesuree_client_s']} | {r['parallele']} | {r['lieux_zone']} | {r['concurrents']} | "
                  f"{'<br>'.join(r['niches'])} | {r['publications']} | {r['codes_uniques']} | {r['pdf_octets']} | {len(r['erreurs'])} |")
    md.append("\nObjectif : analyse complète en moins de 180 secondes (CV16).")
    (OUT / "validation_trois_commerces.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    ok = all(r["statut"] == "done" and r["publications"] == 7 and r["codes_uniques"] and r["duree_mesuree_client_s"] < 180 for r in rows)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
