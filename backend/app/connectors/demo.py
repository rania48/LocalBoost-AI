"""Connecteur de démonstration : données FICTIVES, toujours marquées « Données de démonstration ».

Utilisé uniquement quand LOCALBOOST_MODE=demo. Jamais utilisé pour masquer une panne en mode réel.
"""
from __future__ import annotations

import hashlib
import math
import random

from app.connectors.osm import haversine_m

DEMO_LABEL = "Données de démonstration"
DEMO_SOURCE = "Démonstration (données fictives)"

# Point de départ fictif dans un quartier de Casablanca (coordonnées approximatives du centre de Maârif).
DEMO_CENTER = (33.5852, -7.6324)


def _rng(*parts: str) -> random.Random:
    seed = int(hashlib.sha256("|".join(parts).encode()).hexdigest()[:12], 16)
    return random.Random(seed)


def _offset(lat: float, lon: float, dist_m: float, bearing_deg: float) -> tuple[float, float]:
    b = math.radians(bearing_deg)
    dlat = dist_m * math.cos(b) / 111_320
    dlon = dist_m * math.sin(b) / (111_320 * math.cos(math.radians(lat)))
    return round(lat + dlat, 6), round(lon + dlon, 6)


# Centres approximatifs des grandes villes : la position fictive reste cohérente avec la ville saisie.
CITY_CENTERS = {"casablanca": DEMO_CENTER, "rabat": (34.0209, -6.8416), "marrakech": (31.6295, -7.9811),
                "fes": (34.0181, -5.0078), "tanger": (35.7595, -5.8340), "agadir": (30.4278, -9.5981),
                "meknes": (33.8935, -5.5473), "oujda": (34.6814, -1.9086), "kenitra": (34.2610, -6.5802),
                "tetouan": (35.5785, -5.3684), "sale": (34.0531, -6.7985), "el jadida": (33.2316, -8.5007)}


def _norm(text: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", text.lower().strip()) if unicodedata.category(c) != "Mn")


def geocode(address: str, city: str = "") -> dict:
    r = _rng("geo", address.lower(), city.lower())
    center = CITY_CENTERS.get(_norm(city), DEMO_CENTER)
    lat, lon = _offset(*center, r.uniform(0, 600), r.uniform(0, 360))
    return {"lat": lat, "lon": lon, "display_name": f"{address}, {city or 'Casablanca'} ({DEMO_LABEL})", "source": DEMO_SOURCE}


_ZONE_TEMPLATES = {
    "enseignement": ["École supérieure de commerce (fictive)", "Lycée Al Amal (fictif)", "Institut de langues Atlas (fictif)", "Faculté des sciences (fictive)"],
    "bureaux": ["Tour d'affaires Horizon (fictive)", "Agence bancaire Sud (fictive)", "Centre d'affaires Zenith (fictif)", "Siège assurances Nour (fictif)", "Plateau de bureaux Lumière (fictif)"],
    "hotels": ["Hôtel Les Palmiers (fictif)", "Résidence Andalous (fictive)"],
    "sport": ["Club de padel Océan (fictif)"],
    "transport": ["Station de tramway Boulevard (fictive)", "Arrêt de bus Central (fictif)"],
    "tourisme": ["Parc urbain des Oliviers (fictif)"],
    "sante": ["Clinique Ibn Sina (fictive)"],
    "commerces": ["Centre commercial Twin (fictif)", "Marché municipal (fictif)"],
}


def places_around(lat: float, lon: float, seed: str) -> dict[str, list[dict]]:
    r = _rng("zone", seed)
    out: dict[str, list[dict]] = {}
    for cat, names in _ZONE_TEMPLATES.items():
        out[cat] = []
        for name in names[: r.randint(1, len(names))]:
            plat, plon = _offset(lat, lon, r.uniform(80, 980), r.uniform(0, 360))
            out[cat].append({"osm_id": f"demo/{abs(hash(name)) % 10**8}", "name": name, "lat": plat, "lon": plon,
                             "distance_m": round(haversine_m(lat, lon, plat, plon)), "tags": {}, "demo": True})
        out[cat].sort(key=lambda p: p["distance_m"])
    return out


_COMPETITORS = {
    "restaurant": ["Restaurant Le Riad (fictif)", "Snack Express (fictif)", "La Table d'Anfa (fictive)", "Pizzeria Napoli (fictive)"],
    "beaute": ["Institut Belle Rose (fictif)", "Spa Hammam Lalla (fictif)", "Onglerie Glam (fictive)"],
    "sport": ["Fitness Club Atlas (fictif)", "Gym Power (fictive)"],
    "cafe": ["Café des Arts (fictif)", "Coffee Corner (fictif)", "Salon de thé Menthe (fictif)"],
    "autre": ["Commerce concurrent A (fictif)", "Commerce concurrent B (fictif)"],
}


def business_kind(service_type: str) -> str:
    s = service_type.lower()
    if any(k in s for k in ("café", "cafe", "coffee", "thé")):
        return "cafe"
    if any(k in s for k in ("restaurant", "snack", "pizz", "tajine", "traiteur")):
        return "restaurant"
    if any(k in s for k in ("beauté", "beaute", "spa", "coiff", "esthét", "ongl", "barb")):
        return "beaute"
    if any(k in s for k in ("sport", "fitness", "gym", "muscu", "crossfit")):
        return "sport"
    return "autre"


def competitors_around(lat: float, lon: float, service_type: str, seed: str) -> list[dict]:
    r = _rng("comp", seed)
    out = []
    for i, name in enumerate(_COMPETITORS[business_kind(service_type)]):
        plat, plon = _offset(lat, lon, r.uniform(120, 950), r.uniform(0, 360))
        tags = {"website": f"https://exemple-{i}.invalid"} if i % 2 == 0 else {}
        if i == 0:
            tags["contact:instagram"] = "compte_fictif"
        out.append({"osm_id": f"demo/c{i}", "name": name, "lat": plat, "lon": plon,
                    "distance_m": round(haversine_m(lat, lon, plat, plon)), "tags": tags, "demo": True})
    return sorted(out, key=lambda p: p["distance_m"])


_REVIEWS = {
    "restaurant": ["Avis fictif : portions copieuses, ambiance familiale, comme à la maison.",
                   "Avis fictif : service un peu lent le midi mais tajine excellent.",
                   "Avis fictif : bon rapport qualité-prix, idéal pour la pause déjeuner."],
    "beaute": ["Avis fictif : accueil chaleureux, résultat soigné, prix raisonnables.",
               "Avis fictif : difficile d'avoir un rendez-vous le samedi.",
               "Avis fictif : produits de qualité, hammam très propre."],
    "sport": ["Avis fictif : coachs motivants, cours collectifs le soir très appréciés.",
              "Avis fictif : vestiaires trop petits aux heures de pointe.",
              "Avis fictif : abonnement étudiant intéressant."],
    "cafe": ["Avis fictif : calme, wifi rapide, parfait pour réviser.",
             "Avis fictif : prix un peu élevés pour le quartier.",
             "Avis fictif : excellent café et viennoiseries fraîches."],
    "autre": ["Avis fictif : bon accueil.", "Avis fictif : horaires d'ouverture à améliorer."],
}

_TRENDS = {
    "restaurant": ["Menus midi rapides servis en moins de 15 minutes", "Vidéos « coulisses » de préparation en cuisine",
                   "Plats marocains revisités pour Instagram", "Offres de livraison pour bureaux"],
    "beaute": ["Avant/après en Reel court", "Soins express de 30 minutes à la pause déjeuner", "Rituels hammam traditionnels",
               "Tutoriels maquillage pour mariages"],
    "sport": ["Programmes débutants de 4 semaines", "Défis fitness en Reel", "Cours collectifs du soir", "Transformation avant/après"],
    "cafe": ["Spots de révision avec wifi", "Latte art en vidéo", "Brunch du week-end", "Boissons glacées de saison"],
    "autre": ["Coulisses du commerce", "Présentation de l'équipe", "Offres de quartier"],
}


def web_search(query: str, kind: str, purpose: str) -> list[dict]:
    items = _REVIEWS[kind] if purpose == "reputation" else _TRENDS[kind]
    return [{"title": f"{t[:60]}", "url": f"https://exemple.invalid/{purpose}/{i}", "content": t,
             "published_date": None, "demo": True} for i, t in enumerate(items)]


def instagram_stats(seed: str) -> dict:
    """Statistiques Instagram FICTIVES au format du connecteur réel."""
    r = _rng("ig", seed)
    formats = [("REELS", "VIDEO"), ("FEED", "IMAGE"), ("FEED", "CAROUSEL_ALBUM")]
    media = []
    for i in range(12):
        prod, mtype = formats[i % 3]
        base = 2200 if prod == "REELS" else 700
        views = int(base * r.uniform(0.6, 1.6))
        hour = r.choice([9, 11, 12, 13, 18, 20, 21])
        media.append({"id": f"demo_{i}", "caption": f"Publication de démonstration {i + 1}", "media_type": mtype,
                      "media_product_type": prod, "timestamp": f"2026-11-{(i * 2) % 28 + 1:02d}T{hour:02d}:30:00+0000",
                      "insights": {"views": views, "likes": int(views * r.uniform(0.04, 0.09)),
                                   "comments": int(views * r.uniform(0.002, 0.01)), "shares": int(views * r.uniform(0.002, 0.02))}})
    return {"profile": {"username": "compte_demo", "followers_count": 1840, "media_count": 12},
            "media": media,
            "demographics": {"age": [{"key": "18-24", "value": 610}, {"key": "25-34", "value": 720}, {"key": "35-44", "value": 310}],
                             "city": [{"key": "Casablanca", "value": 1210}, {"key": "Rabat", "value": 180}]},
            "demo": True}
