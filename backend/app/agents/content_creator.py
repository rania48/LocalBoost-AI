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


# Promesses que les données ne permettent pas d'affirmer : remise, gratuité, offre, avis client cité. Si le LLM en écrit
# une, le texte de la publication est remplacé par celui du brouillon (règles) et la méthode le signale.
FORBIDDEN = re.compile(r"offre sp[ée]ciale|menu sp[ée]cial|r[ée]duction|remise|\d+\s?%|gratuit|soldes?|promo\s?-|"
                       r"خصم|تخفيض|مجان|عرض خاص|تنزيل", re.IGNORECASE)
# Avis attribués à des clients : interdits si l'agent Reputation n'a trouvé aucun avis public.
TESTIMONY = re.compile(r"meilleur[e]? .{0,40} jamais|clients? (nous )?(dis|di)[st]?ent|t[ée]moignage|avis de nos clients|"
                       r"يقول زبناؤنا|آراء زبنائنا", re.IGNORECASE)
QUOTE = re.compile(r"[«\"“][^«»\"“”]{12,}[»\"”]")


def unsupported_claim(post, has_reviews: bool) -> bool:
    everything = " ".join([post.idea, post.hook, post.script, post.caption, post.cta])
    public = " ".join([post.caption, post.cta])  # le script cite l'accroche entre guillemets : non concerné
    if FORBIDDEN.search(everything):
        return True
    return not has_reviews and bool(TESTIMONY.search(everything) or QUOTE.search(public))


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
    import re as _re
    if "déjeuner" in label or "12h" in label:
        hour = 11
    elif "18h" in label or "soirée" in label or "après le travail" in label:
        hour = 18
    elif "16h" in label or "cours" in label:
        hour = 16
    elif "matin" in label or "8h" in label:
        hour = 8
    elif "journée" in label or "week-end" in label or "samedi" in label:
        hour = 10
    elif m := _re.search(r"(\d{1,2})h", label):  # premier horaire cité dans la niche (ex. « 15h-17h »)
        hour = int(m.group(1)) - 1
    else:
        hour = best_hour if best_hour is not None else 12
    offsets = [0, 0, 1, 0, 0, -1, -1]  # léger décalage : publication un peu plus tôt le week-end
    return f"{max(8, min(22, hour + offsets[i % 7])):02d}:{'30' if i % 2 == 0 else '00'}"


# Vocabulaire par type de commerce (méthode par règles, utilisée seulement sans LLM joignable)
KIND_WORDS = {
    "restaurant": ("plat", "la cuisine", "#foodmaroc"), "cafe": ("boisson", "le comptoir", "#coffeetime"),
    "beaute": ("soin", "le salon", "#beautemaroc"), "sport": ("séance", "la salle", "#fitnessmaroc"),
    "autre": ("produit", "la boutique", "#commercelocal"),
}

KIND_WORDS_AR = {"restaurant": ("طبقنا", "المطبخ"), "cafe": ("مشروبنا", "الكونتوار"), "beaute": ("علاجنا", "الصالون"),
                 "sport": ("حصتنا", "القاعة"), "autre": ("منتوجنا", "المحل")}
# Noms des occasions du Calendar en arabe (méthode par règles en arabe : aucun mot français dans les textes)
OCCASIONS_AR = {"Nouvel An": "رأس السنة الميلادية", "Manifeste de l'Indépendance": "ذكرى تقديم وثيقة الاستقلال",
                "Nouvel An amazigh (Yennayer)": "رأس السنة الأمازيغية (إيض يناير)", "Fête du Travail": "عيد الشغل",
                "Fête du Trône": "عيد العرش", "Allégeance de Oued Eddahab": "ذكرى استرجاع وادي الذهب",
                "Révolution du Roi et du Peuple": "ذكرى ثورة الملك والشعب", "Fête de la Jeunesse": "عيد الشباب",
                "Fête de l'Unité": "عيد الوحدة", "Anniversaire de la Marche verte": "ذكرى المسيرة الخضراء",
                "Fête de l'Indépendance": "عيد الاستقلال", "Nouvel An de l'Hégire": "رأس السنة الهجرية", "Achoura": "عاشوراء",
                "Aïd al-Mawlid": "عيد المولد النبوي", "Début du Ramadan": "بداية رمضان", "Laylat al-Qadr": "ليلة القدر",
                "Aïd al-Fitr": "عيد الفطر", "Aïd al-Adha": "عيد الأضحى", "Saint-Valentin": "عيد الحب",
                "Rentrée scolaire": "الدخول المدرسي", "Période des examens": "فترة الامتحانات",
                "Début des vacances d'été": "بداية العطلة الصيفية", "Fêtes de fin d'année": "احتفالات نهاية السنة",
                "Black Friday": "الجمعة السوداء", "Mois de Ramadan en cours": "شهر رمضان"}


def occasion_ar(name: str) -> str:
    base = name.replace(" (date indicative)", "")
    return OCCASIONS_AR.get(base, "مناسبة هذا الأسبوع") + (" (تاريخ تقريبي)" if base != name else "")


FR = {  # (idée, accroche, légende, appel à l'action) par jour ; {x} remplacés à la volée
    0: ("Notre {item} signature en gros plan", "Vous ne connaissez pas encore notre {item} signature ?",
        "{highlight}Venez le découvrir chez {name}, {where}.", "Enregistrez ce post et venez avec le code"),
    1: ("{occasion}", "{occasion_hook}", "{occasion_idea} chez {name}, {where}.", "Réservez dès maintenant en message privé"),
    2: ("Pensé pour {niche2}", "{niche2_cap} : on a pensé à vous", "Venez nous découvrir{price} chez {name}, {where}.",
        "Identifiez un ami qui doit venir avec vous"),
    3: ("{trend}", "Tout le monde en parle : {trend_short}", "{trend} — à vivre chez {name}, {where}.", "Dites-nous en commentaire ce que vous en pensez"),
    4: ("Ce que nos clients disent de nous", "« {strength} »", "Vous êtes nombreux à nous le dire : {strength_l}. Merci ! {name}, {where}.",
        "Partagez ce post à quelqu'un qui doit essayer"),
    5: ("3 raisons de passer chez {name} cette semaine", "3 raisons de venir ce week-end",
        "1. {r1} 2. {r2} 3. Le code de ce post vous attend. {name}, {where}.", "Montrez ce post en caisse avec le code"),
    6: ("Les coulisses : {behind} et l'équipe", "Derrière {behind}, il y a une équipe", "Rencontrez l'équipe de {name} qui vous accueille à {where}.",
        "Abonnez-vous pour ne rien manquer de la semaine prochaine"),
}
AR = {
    0: ("{item_ar} المميز عن قرب", "هل جربتم {item_ar} المميز؟", "تعالوا اكتشفوه عند {name}، {where}.", "احفظوا هذا المنشور وتعالوا مع الرمز"),
    1: ("{occasion_ar}", "استعدوا لـ{occasion_ar}", "احتفلوا بهذه المناسبة عند {name}، {where}.", "احجزوا الآن برسالة خاصة"),
    2: ("لزبنائنا الجدد", "هذا لكم", "تعالوا اكتشفونا{price_ar} عند {name}، {where}.", "أشيروا إلى صديق يجب أن يأتي معكم"),
    3: ("ما يحبه الجميع هذا الأسبوع", "الكل يتحدث عن هذا", "جربوه عند {name}، {where}.", "شاركونا رأيكم في التعليقات"),
    4: ("آراء زبنائنا", "شكراً لثقتكم", "شكراً لكل زبنائنا الأوفياء. {name}، {where}.", "شارك هذا المنشور مع من يجب أن يجرب"),
    5: ("3 أسباب لزيارتنا", "3 أسباب للمجيء هذا الأسبوع", "الجودة، الاستقبال، والرمز الخاص بهذا المنشور. {name}، {where}.", "أظهر هذا المنشور مع الرمز"),
    6: ("كواليس {behind_ar} والفريق", "وراء {behind_ar} فريق كامل", "فريق {name} في انتظاركم، {where}.", "تابعونا حتى لا يفوتكم جديد الأسبوع"),
}


def rule_based(business: BusinessIn, niches: list[NicheItem], collected: dict, language: str, instructions: list[str]) -> PlanOut:
    from app.connectors.demo import business_kind  # mêmes catégories de commerce que le reste de l'application
    rep = collected.get("reputation") or {}
    strengths = [p["text"] for p in rep.get("strengths", [])] or ([business.highlights] if business.highlights else [])
    occasions = (collected.get("calendar") or {}).get("occasions", [])
    trends = [t["title"] for t in (collected.get("trends") or {}).get("trends", [])]
    perf = collected.get("performance") or {}
    best_fmt = perf.get("best_format") or "Reel"
    main, second = niches[0], niches[1]
    kind = business_kind(business.service_type)
    item, behind, sector_tag = KIND_WORDS[kind]
    item_ar, behind_ar = KIND_WORDS_AR[kind]
    where = business.address.split(",")[0] + (f" ({business.city})" if business.city else "")
    niche1, niche2 = main.label.split(",")[0].strip(), second.label.split(",")[0].strip()
    o = occasions[0] if occasions else None
    values = {
        "item": item, "behind": behind, "name": business.name, "where": where, "item_ar": item_ar, "behind_ar": behind_ar,
        "occasion_ar": occasion_ar(o["name"]) if o else "جديد هذا الأسبوع",
        "price_ar": f" ابتداءً من {business.avg_price:g} درهم" if business.avg_price else "",
        "highlight": f"{business.highlights.capitalize()}. " if business.highlights else "",
        "price": f" à partir de {business.avg_price:g} DH" if business.avg_price else "",
        "niche2": niche2.lower(), "niche2_cap": niche2,
        "occasion": o["name"] if o else "Notre nouveauté de la semaine",
        "occasion_hook": f"{o['name']} approche : vous êtes prêts ?" if o else "Nouveau cette semaine",
        "occasion_idea": o["idea"] if o else "Une nouveauté à découvrir",
        "trend": trends[0] if trends else f"Le {item} du moment", "trend_short": (trends[0] if trends else f"le {item} du moment")[:60],
        "strength": (strengths[0] if strengths else "Un accueil chaleureux")[:120],
        "strength_l": (strengths[0] if strengths else "un accueil chaleureux")[:120].lower(),
        "r1": business.highlights.split(",")[0].strip().capitalize() + "." if business.highlights else f"Un {item} préparé avec soin.",
        "r2": f"Prix moyen de {business.avg_price:g} DH." if business.avg_price else "Un accueil chaleureux.",
    }
    templates = dict(AR if language == "ar" else FR)
    if not rep.get("strengths"):  # aucun avis public : on ne prête aucune parole aux clients
        templates[4] = (("ما يميزنا", "شكراً لثقتكم", "ما نفتخر به عند {name}، {where}.", "شاركوا هذا المنشور مع من يجب أن يجرب")
                        if language == "ar" else
                        ("Notre point fort", "{strength}", "Ce qui nous rend fiers : {strength_l}. {name}, {where}.",
                         "Partagez ce post à qui doit tester"))
    niche_tag = slug_tag(" ".join([w for w in niche1.split() if w.lower() not in {"de", "du", "des", "et", "la", "le", "les"}][:2]))
    tags = base_hashtags(business) + [sector_tag]
    posts = []
    for i, day in enumerate(DAYS):
        platform = PLATFORM_PLAN[i]
        niche = second if i == 2 else main
        fmt = (best_fmt if best_fmt in ("Reel", "Carrousel", "Photo") else "Reel") if platform == "instagram" else "Vidéo courte"
        if i == 4:
            fmt = "Carrousel" if platform == "instagram" else fmt
        idea, hook, caption, cta = (t.format(**values) for t in templates[i])
        reason = {
            0: f"Met en avant votre offre auprès de la niche « {main.label} » (score {main.score}).",
            1: f"Occasion du {o['date']} relevée par l'agent Calendar." if o else "Aucune occasion détectée : contenu de nouveauté.",
            2: f"Publication dédiée à la niche secondaire « {second.label} ».",
            3: "Tendance relevée par l'agent Trend (voir sources du rapport)." if trends else "Aucune tendance trouvée : contenu produit.",
            4: "Point fort tiré des avis publics (agent Reputation)." if rep.get("strengths") else "Aucun avis trouvé : message de remerciement.",
            5: "Format liste court, adapté à TikTok le week-end.",
            6: "Contenu de confiance pour fidéliser la niche principale.",
        }[i]
        posts.append(PostItem(
            day=day, time=_time_for(niche, perf.get("best_hour"), i), platform=platform, format=fmt, idea=idea[:300], hook=hook[:200],
            script=(f"0-2 s : « {hook[:80]} » face caméra. 2-10 s : {idea[:120]}. 10-15 s : nom du commerce, adresse et code promo à l'écran.")
            if language != "ar" else f"0-2 ث: {hook[:80]}. 2-10 ث: {idea[:120]}. 10-15 ث: الاسم والعنوان والرمز على الشاشة.",
            caption=caption[:2200], hashtags=tags + [niche_tag], location_tag=f"{business.name}, {where}"[:255], cta=cta,
            justification=(reason + (f" Consigne du bilan : {instructions[i % len(instructions)]}" if instructions else ""))[:800]))
    return PlanOut(language=language, posts=posts, generator="regles")


async def run(business: BusinessIn, niches: list[NicheItem], collected: dict, language: str = "fr",
              instructions: list[str] | None = None) -> PlanOut:
    if len(niches) < 2:
        raise AgentError(AGENT, "deux niches sont nécessaires pour construire le planning")
    instructions = instructions or []
    # Brouillon par règles : il fixe la structure (jours, horaires, plateformes, formats, idées variées). Le LLM rédige
    # les textes ; la structure est ensuite rétablie à l'identique, ce qui garantit un planning varié même avec un petit
    # modèle local.
    draft = rule_based(business, niches, collected, language, instructions)
    payload = {**compact_inputs(business, collected), "niches": [n.model_dump() for n in niches], "langue": language,
               "consignes_du_bilan": instructions, "hashtags_locaux_suggeres": base_hashtags(business),
               "brouillon": [{"day": d.day, "time": d.time, "platform": d.platform, "format": d.format, "idea": d.idea}
                             for d in draft.posts]}
    by_day_draft = {d.day: d.model_dump() for d in draft.posts}
    from app.config import get_settings
    from app.connectors import llm as llm_conn
    providers = llm_conn.configured_providers()
    if language == "ar" and providers[:1] == ["ollama"] and get_settings().ollama_arabic != "llm":
        # Mesuré sur PC de 8 Go : l'arabe d'un modèle local de 3 milliards de paramètres contient des fautes et des
        # inventions. Seul fournisseur disponible = Ollama -> textes arabes par règles, et la méthode le dit.
        draft.generator = "regles (arabe : modèle local insuffisant)"
        plan = draft
        for post, code in zip(plan.posts, promo_codes(business.name)):
            post.promo_code = code
        return plan

    # Modèle local seul (PC modeste) : il ne rédige que l'accroche, la légende, l'appel à l'action et les hashtags ;
    # l'idée, le script et la justification viennent du brouillon. Environ deux fois moins de texte à générer.
    light = providers[:1] == ["ollama"]
    if light:  # contexte réduit au strict nécessaire : moins de jetons à lire pour le modèle local
        full = compact_inputs(business, collected)
        payload = {"commerce": full["commerce"], "quartier": business.address, "langue": language,
                   "niches": [n.label for n in niches], "occasions": full["occasions"], "consignes_du_bilan": instructions,
                   "hashtags_locaux_suggeres": base_hashtags(business),
                   "brouillon": [{"day": d.day, "platform": d.platform, "format": d.format, "idea": d.idea, "hook": d.hook}
                                 for d in draft.posts]}

    def repair(data: dict) -> dict:
        """Les petits modèles locaux oublient parfois un champ : il est repris du brouillon et la méthode le signale."""
        filled = False
        if light:
            for post in data.get("posts") if isinstance(data.get("posts"), list) else []:
                d = by_day_draft.get(str(post.get("day", "")).strip().capitalize()) if isinstance(post, dict) else None
                if d:
                    post.update({k: d[k] for k in ("idea", "script", "location_tag", "justification")})
            data["generator"] += " + règles (idée, script, justification)"
        posts = data.get("posts") if isinstance(data.get("posts"), list) else []
        for post in posts:
            if not isinstance(post, dict):
                continue
            d = by_day_draft.get(str(post.get("day", "")).strip().capitalize())
            if not d:
                continue
            post["time"], post["platform"], post["format"] = d["time"], d["platform"], d["format"]  # structure du brouillon
            for k in ("idea", "hook", "script", "caption", "location_tag", "cta", "justification"):
                if not isinstance(post.get(k), str) or len(post[k].strip()) < 3:
                    post[k], filled = d[k], True
            tags = post.get("hashtags") if isinstance(post.get("hashtags"), list) else []
            if len(tags) < 3:
                post["hashtags"], filled = list(dict.fromkeys([*tags, *d["hashtags"]]))[:8], True
        if filled:
            data["generator"] += " + règles (champs complétés)"
        return data

    try:
        plan, _ = await llm_structured(AGENT, "content_creator_local" if light else "content_creator", payload, PlanOut,
                                       extra={"language": language}, repair=repair)
        by_day = {d.day: d for d in draft.posts}
        for post in plan.posts:
            d = by_day[post.day]
            post.time, post.platform, post.format = d.time, d.platform, d.format
        if len({p.caption.strip().lower() for p in plan.posts}) < 6:
            raise AgentError(AGENT, "légendes répétées par le LLM")
        has_reviews = bool((collected.get("reputation") or {}).get("strengths"))
        replaced = 0
        for post in plan.posts:
            if unsupported_claim(post, has_reviews):
                d = by_day[post.day]
                post.idea, post.hook, post.script, post.caption, post.cta = d.idea, d.hook, d.script, d.caption, d.cta
                replaced += 1
        if replaced:
            plan.generator += f" + règles ({replaced} texte{'s' if replaced > 1 else ''} non sourcé{'s' if replaced > 1 else ''} remplacé{'s' if replaced > 1 else ''})"
    except LLMUnavailable:
        plan = draft
    except AgentError:
        plan = draft
        plan.generator = "regles (sortie LLM invalide)"
    for post, code in zip(plan.posts, promo_codes(business.name)):
        post.promo_code = code
        if language == "fr" and "code" not in post.cta.lower():
            post.cta = f"{post.cta.rstrip(' .!')} — présentez le code de ce post."[:300]
        elif language == "ar" and "الرمز" not in post.cta and "رمز" not in post.cta:
            post.cta = f"{post.cta.rstrip(' .!')} — قدّموا رمز هذا المنشور."[:300]
        local = base_hashtags(business)[0]
        if local not in post.hashtags:
            post.hashtags = [local] + post.hashtags[:14]
    return plan
