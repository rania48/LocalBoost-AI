"""Sonde de diagnostic : envoie la requête « lieux à 1 km » à Overpass et enregistre la réponse brute (logs/sonde_overpass.txt)."""
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.connectors.osm import OVERPASS_URLS, PLACE_CATEGORIES, _overpass_query  # noqa: E402

lat, lon = 33.58726, -7.64114
q = _overpass_query(lat, lon, 1000, [f for fs in PLACE_CATEGORIES.values() for f in fs])
out = [f"Requête :\n{q}\n"]
for url in OVERPASS_URLS:
    t0 = time.time()
    try:
        r = httpx.post(url, data={"data": q}, headers={"User-Agent": "LocalBoostAI-PFA/1.0 sonde"}, timeout=90)
        out.append(f"== {url} : HTTP {r.status_code} en {time.time() - t0:.1f} s, {len(r.content)} octets, type {r.headers.get('content-type')}")
        out.append(r.text[:1500])
    except Exception as exc:  # noqa: BLE001
        out.append(f"== {url} : {exc!r}")
(ROOT / "logs" / "sonde_overpass.txt").write_text("\n".join(out), encoding="utf-8")
print("\n".join(out)[:3000])
