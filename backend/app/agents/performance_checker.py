"""Agent 9 — Performance Checker : bilan hebdomadaire à partir des codes promo et des statistiques.

Score d'une publication (Python) : clients venus avec le code (poids principal) + taux d'engagement.
Le LLM rédige les recommandations ; sans LLM, recommandations par règles.
"""
from __future__ import annotations

from pydantic import BaseModel

from app.agents.common import AgentError, LLMUnavailable, llm_structured
from app.agents.performance_analyst import engagement_rate
from app.schemas.agents import PostScore, ReviewOut

AGENT = "Performance Checker"


class _LLMReview(BaseModel):
    summary: str
    recommendations: list[str]
    instructions_for_next: list[str]
    niche_confirmed: bool
    generator: str = ""


def score_posts(posts: list[dict]) -> list[PostScore]:
    scores = []
    for p in posts:
        r = p.get("result") or {}
        er = engagement_rate(r.get("likes"), r.get("comments"), r.get("shares"), r.get("views"))
        uses = int(r.get("promo_uses") or 0)
        scores.append(PostScore(post_id=p["id"], day=p["day"], platform=p["platform"], format=p["format"], promo_uses=uses,
                                views=r.get("views"), engagement_rate=er, score=round(uses * 10 + (er or 0), 2)))
    return sorted(scores, key=lambda s: -s.score)


def rule_recommendations(scores: list[PostScore], niche_label: str) -> tuple[str, list[str], list[str], bool]:
    total = sum(s.promo_uses for s in scores)
    best, weak = scores[:2], [s for s in scores if s.promo_uses == 0 and (s.engagement_rate or 0) < 2]
    recos, instr = [], []
    if best and best[0].score > 0:
        b = best[0]
        recos.append(f"La publication du {b.day} ({b.format} sur {b.platform}) a le mieux fonctionné : reproduire ce format.")
        instr.append(f"Programmer au moins deux {b.format} sur {b.platform} la semaine prochaine.")
    if weak:
        recos.append(f"{len(weak)} publication(s) sans client ni engagement : abandonner ces formats ou changer d'horaire.")
        instr.append("Remplacer les formats sans résultat par le format le plus performant.")
    by_platform: dict[str, int] = {}
    for s in scores:
        by_platform[s.platform] = by_platform.get(s.platform, 0) + s.promo_uses
    if by_platform and max(by_platform.values()) > 0:
        top = max(by_platform, key=by_platform.get)
        instr.append(f"Donner la priorité à {top} (meilleure source de clients cette semaine).")
    confirmed = total > 0
    if not confirmed:
        recos.append(f"Aucun client n'est venu avec un code : la niche « {niche_label} » est à confirmer ; tester la niche secondaire.")
        instr.append("Consacrer trois publications à la niche secondaire.")
    summary = f"{total} client(s) venus avec un code promo cette semaine sur {len(scores)} publications."
    return summary, recos or ["Continuer la stratégie actuelle et saisir les résultats chaque semaine."], instr, confirmed


async def run(posts: list[dict], niche_label: str) -> ReviewOut:
    if not posts:
        raise AgentError(AGENT, "planning vide")
    scores = score_posts(posts)
    has_data = any(s.promo_uses or s.views for s in scores)
    if not has_data:
        raise AgentError(AGENT, "aucun résultat saisi : enregistrez les codes promo utilisés avant de demander le bilan")
    summary, recos, instr, confirmed = rule_recommendations(scores, niche_label)
    generator = "regles"
    try:
        out, provider = await llm_structured(AGENT, "performance_checker", {
            "niche": niche_label, "scores": [s.model_dump() for s in scores], "analyse_par_regles": {"resume": summary, "consignes": instr}}, _LLMReview)
        summary, recos, instr, confirmed, generator = out.summary, out.recommendations[:6], out.instructions_for_next[:6], out.niche_confirmed, f"llm:{provider}"
    except (LLMUnavailable, AgentError):
        pass
    rates = [s.engagement_rate for s in scores if s.engagement_rate is not None]
    avg_rate = round(sum(rates) / len(rates), 2) if rates else None  # statistiques manquantes : pas de moyenne inventée
    return ReviewOut(has_data=True, total_promo_uses=sum(s.promo_uses for s in scores), avg_engagement_rate=avg_rate, scores=scores,
                     best_posts=[s.post_id for s in scores[:2] if s.score > 0],
                     weak_posts=[s.post_id for s in scores if s.promo_uses == 0 and (s.engagement_rate or 0) < 2],
                     niche_confirmed=confirmed, summary=summary, recommendations=recos, instructions_for_next=instr, generator=generator)
