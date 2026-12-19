"""Agent 8 — Content Creator : planning de 7 publications optimisées (Instagram et TikTok), en français ou en arabe.

Les codes promo sont générés en Python (uniques), jamais par le LLM. Sans LLM joignable : planning par règles
construit à partir des données collectées (provenance « regles »).
"""
from __future__ import annotations

import re
import secrets
import unicodedata

from app.agents.audience_discovery import compact_inputs
from app.agents.common import AgentError, LLMUnavailable, llm_structured
from app.schemas.agents import DAYS, BusinessIn, NicheItem, PlanOut, PostItem

AGENT = "Content Creator"
PLATFORM_PLAN = ["instagram", "tiktok", "instagram", "tiktok", "instagram", "tiktok", "instagram"]
_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans caractères ambigus (0/O, 1/I)


def slug_tag(text: str) -> str:
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return "#" + re.sub(r"[^a-z0-9]", "", t)[:30]


def promo_codes(business_name: str, n: int = 7) -> list[str]:
    prefix = re.sub(r"[^A-Z]", "", unicodedata.normalize("NFKD", business_name).encode("ascii", "ignore").decode().upper())[:3] or "LB"
    codes: set[str] = set()
    while len(codes) < n:
        codes.add(f"{prefix}{''.join(secrets.choice(_ALPHABET) for _ in range(5))}")
    return sorted(codes)


def base_hashtags(business: BusinessIn) -> list[str]:
    tags = [slug_tag(business.city or "maroc"), slug_tag(business.service_type.split("/")[0])]
    first_part = business.address.split(",")[0]
    if first_part and slug_tag(first_part) not in tags:
        tags.append(slug_tag(first_part))
    return [t for t in tags if len(t) > 2]


def _time_for(niche: NicheItem, best_hour: int | None, i: int) -> str:
    label = niche.label.lower()
    if "déjeuner" in label or "12h" in label:
        hour = 11
    elif "18h" in label or "soirée" in label:
        hour = 18
    elif "16h" in label or "cours" in label:
        hour = 16
    else:
        hour = best_hour if best_hour is not None else 12
    return f"{(hour + (1 if i % 3 == 2 else 0)) % 24:02d}:30"


def rule_based(business: BusinessIn, niches: list[NicheItem], collected: dict, language: str, instructions: list[str]) -> PlanOut:
    rep = collected.get("reputation") or {}
    strengths = [p["text"] for p in rep.get("strengths", [])] or ([business.highlights] if business.highlights else [])
    occasions = (collected.get("calendar") or {}).get("occasions", [])
    trends = [t["title"] for t in (collected.get("trends") or {}).get("trends", [])]
    perf = collected.get("performance") or {}
    best_fmt = perf.get("best_format")
    main, second = niches[0], niches[1]
    loc = f"{business.name}, {business.address}"
    tags = base_hashtags(business)
    price = f" à partir de {business.avg_price:g} DH" if business.avg_price else ""
    posts = []
    for i, day in enumerate(DAYS):
        platform = PLATFORM_PLAN[i]
        niche = main if i % 3 != 2 else second
        fmt = ("Reel" if platform == "instagram" else "Vidéo courte") if i % 2 == 0 or not best_fmt else (best_fmt if platform == "instagram" else "Vidéo courte")
        if i == 1 and occasions:
            o = occasions[0]
            theme, reason = f"{o['name']} : {o['idea']}", f"Occasion du {o['date']} relevée par l'agent Calendar."
        elif i == 3 and trends:
            theme, reason = f"Tendance : {trends[0]}", "Tendance du secteur relevée par l'agent Trend."
        elif i == 5 and strengths:
            theme, reason = f"Ce que nos clients disent : {strengths[0]}", "Point fort tiré des avis publics (agent Reputation)."
        elif i == 6:
            theme, reason = "Coulisses et présentation de l'équipe", "Contenu de confiance pour fidéliser la niche."
        else:
            theme, reason = f"Notre offre pour {niche.label.split(',')[0].lower()}{price}", f"Cible la niche « {niche.label} » (score {niche.score})."
        if language == "ar":
            hook, cta = f"اكتشف {business.name}!", "شارك هذا المنشور مع أصدقائك 👇"
            caption = f"{theme} — {business.name}، {business.city}. أظهر هذا المنشور واستفد من العرض."
        else:
            hook = f"{niche.label.split(',')[0]} : ceci est pour vous"
            cta = "Montrez ce post en caisse avec le code pour profiter de l'offre"
            caption = f"{theme} — chez {business.name}, {business.city}. Présentez le code de ce post pour bénéficier de l'offre."
        posts.append(PostItem(
            day=day, time=_time_for(niche, perf.get("best_hour"), i), platform=platform, format=fmt, idea=theme[:300],
            hook=hook[:200], script=f"Plan 1 : accroche face caméra. Plan 2 : {theme[:150]}. Plan 3 : appel à l'action et code promo à l'écran.",
            caption=caption[:2200], hashtags=tags + [slug_tag(niche.label.split(",")[0])][:1], location_tag=loc[:255], cta=cta,
            justification=(reason + (f" Consigne du bilan : {instructions[0]}" if instructions else ""))[:800]))
    return PlanOut(language=language, posts=posts, generator="regles")


async def run(business: BusinessIn, niches: list[NicheItem], collected: dict, language: str = "fr",
              instructions: list[str] | None = None) -> PlanOut:
    if len(niches) < 2:
        raise AgentError(AGENT, "deux niches sont nécessaires pour construire le planning")
    instructions = instructions or []
    payload = {**compact_inputs(business, collected), "niches": [n.model_dump() for n in niches], "langue": language,
               "consignes_du_bilan": instructions, "hashtags_locaux_suggeres": base_hashtags(business)}
    try:
        plan, _ = await llm_structured(AGENT, "content_creator", payload, PlanOut, extra={"language": language})
    except LLMUnavailable:
        plan = rule_based(business, niches, collected, language, instructions)
    except AgentError:
        plan = rule_based(business, niches, collected, language, instructions)
        plan.generator = "regles (sortie LLM invalide)"
    for post, code in zip(plan.posts, promo_codes(business.name)):
        post.promo_code = code
        local = base_hashtags(business)[0]
        if local not in post.hashtags:
            post.hashtags = [local] + post.hashtags[:14]
    return plan
