"""Agent 7 — Audience Discovery : détermine la niche principale et la niche secondaire (score 0-100 + justification).

Méthode : LLM sur les sorties des six agents de collecte. Sans LLM joignable : méthode par règles fondée sur les
poids des profils de la zone, la démographie Instagram et les opportunités (provenance « regles »).
"""
from __future__ import annotations

import re

from app.agents.common import AgentError, LLMUnavailable, llm_structured
from app.schemas.agents import BusinessIn, NicheItem, NicheOut

AGENT = "Audience Discovery"

TIME_HINTS = {
    "Employés de bureau": "pause déjeuner 12h-14h",
    "Étudiants et lycéens": "après les cours, 16h-19h",
    "Touristes et voyageurs d'affaires": "fin d'après-midi et soirée",
    "Touristes et promeneurs": "week-end",
    "Sportifs et jeunes actifs": "début de soirée 18h-21h",
    "Navetteurs et passants": "heures de pointe 8h-9h et 17h-19h",
    "Familles et clients des commerces voisins": "week-end et vendredi",
    "Personnel et visiteurs des établissements de santé": "journée en semaine",
}
# Moments de passage propres à certains secteurs (une salle de sport ne reçoit pas les salariés à midi comme un restaurant)
SECTOR_TIME_HINTS = {
    "sport": {"Employés de bureau": "après le travail 18h-20h", "Étudiants et lycéens": "fin d'après-midi 17h-19h"},
    "beaute": {"Employés de bureau": "pause déjeuner et samedi", "Familles et clients des commerces voisins": "samedi et veilles de fête"},
    "cafe": {"Employés de bureau": "matin 8h-10h et pause de l'après-midi"},
}


def time_hint(business: BusinessIn, label: str) -> str | None:
    from app.connectors.demo import business_kind
    return SECTOR_TIME_HINTS.get(business_kind(business.service_type), {}).get(label) or TIME_HINTS.get(label)


def compact_inputs(business: BusinessIn, collected: dict) -> dict:
    """Résumé des sorties des agents (sans listes volumineuses) envoyé au LLM."""
    zone, comp, rep, cal, tr, perf = (collected.get(k) or {} for k in ("zone", "competitors", "reputation", "calendar", "trends", "performance"))
    return {
        "commerce": {"nom": business.name, "ville": business.city, "service": business.service_type,
                     "prix_moyen": business.avg_price, "produits_phares": business.highlights},
        "zone": {"comptages": zone.get("counts"), "profils": zone.get("profiles", [])[:6]},
        "concurrents": {"nombre": comp.get("count"), "plus_proche_m": comp.get("nearest_m"), "opportunites": comp.get("opportunities")},
        "reputation": {"trouvee": rep.get("found"), "points_forts": [p["text"] for p in rep.get("strengths", [])],
                       "points_faibles": [p["text"] for p in rep.get("weaknesses", [])]},
        "occasions": [{"date": o["date"], "nom": o["name"]} for o in cal.get("occasions", [])],
        "tendances": [t["title"] for t in tr.get("trends", [])],
        "instagram": {"connecte": perf.get("connected"), "meilleur_format": perf.get("best_format"), "meilleure_heure": perf.get("best_hour"),
                      "demographie": perf.get("demographics")},
        "agents_en_echec": collected.get("failed", []),
    }


# Affinité secteur x profil (méthode par règles) : multiplie le poids observé dans la zone.
AFFINITY = {
    "restaurant": {"Employés de bureau": 1.4, "Étudiants et lycéens": 1.1, "Touristes et promeneurs": 1.2, "Familles et clients des commerces voisins": 1.1},
    "cafe": {"Étudiants et lycéens": 1.5, "Employés de bureau": 1.2, "Navetteurs et passants": 1.2},
    "beaute": {"Familles et clients des commerces voisins": 1.5, "Employés de bureau": 1.1, "Touristes et voyageurs d'affaires": 1.1},
    "sport": {"Sportifs et jeunes actifs": 1.6, "Étudiants et lycéens": 1.4, "Employés de bureau": 1.1},
}


def weighted_profiles(business: BusinessIn, collected: dict) -> list[dict]:
    """Profils de la zone pondérés par l'affinité avec le secteur du commerce (calcul Python)."""
    from app.connectors.demo import business_kind
    affinity = AFFINITY.get(business_kind(business.service_type), {})
    raw = (collected.get("zone") or {}).get("profiles") or []
    profiles = sorted(({**p, "weight": p["weight"] * affinity.get(p["label"], 1.0)} for p in raw), key=lambda p: -p["weight"])
    total = sum(p["weight"] for p in profiles) or 1
    return [{**p, "weight": p["weight"] / total} for p in profiles]


def rule_based(business: BusinessIn, collected: dict) -> NicheOut:
    profiles = weighted_profiles(business, collected)
    perf = collected.get("performance") or {}
    ages = (perf.get("demographics") or {}).get("age") or []
    top_age = max(ages, key=lambda a: a.get("value", 0))["key"] if ages else None
    if not profiles:
        profiles = [{"label": "Habitants du quartier", "weight": 0.5, "evidence": "zone non analysée : niche par défaut"},
                    {"label": "Clients de passage", "weight": 0.3, "evidence": "zone non analysée : niche par défaut"}]
    if len(profiles) == 1:
        profiles = profiles + [{"label": "Habitants du quartier", "weight": 0.2, "evidence": "profil complémentaire par défaut"}]
    niches = []
    for rank, p in enumerate(profiles[:2], start=1):
        label = p["label"]
        hint = time_hint(business, label)
        full = f"{label}{f', {hint}' if hint else ''}"
        if rank == 1 and top_age:
            full += f" (abonnés surtout {top_age} ans)"
        score = max(5, min(95, round(40 + 60 * p["weight"])))
        just = (f"Profil le plus représenté autour de {business.name} : {p['evidence']}." if rank == 1 else
                f"Deuxième profil de la zone : {p['evidence']}.")
        niches.append(NicheItem(rank=rank, label=full[:200], score=score, justification=just[:800], evidence=["zone"] + (["instagram"] if top_age and rank == 1 else [])))
    return NicheOut(niches=niches, generator="regles")


async def run(business: BusinessIn, collected: dict) -> NicheOut:
    if not any(collected.get(k) for k in ("zone", "competitors", "performance", "trends", "reputation")):
        raise AgentError(AGENT, "aucune donnée collectée exploitable")
    candidates = weighted_profiles(business, collected)[:4]
    payload = {**compact_inputs(business, collected),
               "publics_candidats": [{"public": c["label"], "moment_habituel": time_hint(business, c["label"]), "poids": round(c["weight"], 2),
                                     "preuve": c.get("evidence")} for c in candidates]}
    try:
        out, _ = await llm_structured(AGENT, "audience_discovery", payload, NicheOut)
        heads = [re.sub(r"[^a-zà-ÿ ]", "", n.label.lower().split(",")[0]).strip() for n in out.niches]
        if candidates:
            keys = [" ".join(c["label"].lower().split()[:2]) for c in candidates]
            if not all(any(k in n.label.lower() for k in keys) for n in out.niches):
                raise AgentError(AGENT, "niche hors des publics observés dans la zone")
        if any(re.search(r"\d{4}-\d{2}|\d{1,2}/\d{1,2}|tournoi|match|festival|concert", n.label.lower()) for n in out.niches):
            raise AgentError(AGENT, "une niche désigne un événement ou une date au lieu d'un public")
        if heads[0] == heads[1]:  # deux fois le même public (seul l'horaire change) : ce ne sont pas deux niches
            raise AgentError(AGENT, "les deux niches proposées désignent le même public")
        return out
    except LLMUnavailable:
        return rule_based(business, collected)
    except AgentError:
        fallback = rule_based(business, collected)
        fallback.generator = "regles (sortie LLM invalide)"
        return fallback
