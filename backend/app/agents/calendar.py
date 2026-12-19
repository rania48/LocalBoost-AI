"""Agent 4 — Calendar : occasions des 3 prochaines semaines (fêtes nationales, religieuses, saisonnières).

Agent déterministe (consignes : prompts/calendar.md). Les fêtes religieuses viennent du calendrier hégirien
(AlAdhan, ou calcul local Umm al-Qura) ; au Maroc, la date officielle dépend de l'observation du croissant
lunaire et peut différer d'un jour : ces occasions sont marquées « approximate ».
"""
from __future__ import annotations

from datetime import date, timedelta

from app.agents.common import provenance
from app.connectors import gateway
from app.schemas.agents import CalendarOut, Occasion

AGENT = "Calendar"
WINDOW_DAYS = 21

# Jours fériés nationaux à date fixe (décret 2.77.169 modifié ; Nouvel an amazigh depuis 2024 ; fête de l'Unité ajoutée en 2025)
NATIONAL = {
    (1, 1): ("Nouvel An", "Offre ou message de bonne année, rétrospective de l'année"),
    (1, 11): ("Manifeste de l'Indépendance", "Jour férié : horaires adaptés, publication patriotique sobre"),
    (1, 14): ("Nouvel An amazigh (Yennayer)", "Mettre en avant une recette, un produit ou une tradition amazighe"),
    (5, 1): ("Fête du Travail", "Remercier l'équipe en vidéo, offre pour les travailleurs"),
    (7, 30): ("Fête du Trône", "Publication festive, horaires du jour férié"),
    (8, 14): ("Allégeance de Oued Eddahab", "Jour férié : informer des horaires"),
    (8, 20): ("Révolution du Roi et du Peuple", "Jour férié : informer des horaires"),
    (8, 21): ("Fête de la Jeunesse", "Offre pour les jeunes, contenu dynamique"),
    (10, 31): ("Fête de l'Unité", "Jour férié : informer des horaires"),
    (11, 6): ("Anniversaire de la Marche verte", "Publication patriotique, horaires du jour férié"),
    (11, 18): ("Fête de l'Indépendance", "Publication patriotique, offre spéciale"),
}

# (mois hégirien, jour) -> occasion
RELIGIOUS = {
    (1, 1): ("Nouvel An de l'Hégire", "Message de vœux"),
    (1, 10): ("Achoura", "Produits et douceurs de l'Achoura, offre pour les enfants"),
    (3, 12): ("Aïd al-Mawlid", "Message de vœux, horaires adaptés"),
    (9, 1): ("Début du Ramadan", "Offre ftour, horaires de Ramadan, contenus du soir"),
    (9, 27): ("Laylat al-Qadr", "Contenu de partage et de solidarité"),
    (10, 1): ("Aïd al-Fitr", "Vœux de l'Aïd, offre de fin de Ramadan, horaires"),
    (12, 10): ("Aïd al-Adha", "Vœux de l'Aïd, horaires et fermetures"),
}


def seasonal(day: date) -> list[tuple[str, str]]:
    out = []
    if day.month == 2 and day.day == 14:
        out.append(("Saint-Valentin", "Offre duo, contenu à partager en couple"))
    if day.month == 9 and day.day == 1:
        out.append(("Rentrée scolaire", "Offre étudiants et parents, nouveaux horaires"))
    if day.month == 6 and day.day == 1:
        out.append(("Période des examens", "Offre révision, ambiance calme, horaires étendus"))
    if day.month == 7 and day.day == 1:
        out.append(("Début des vacances d'été", "Offres d'été, contenus touristiques"))
    if day.month == 12 and day.day == 24:
        out.append(("Fêtes de fin d'année", "Offres de fin d'année, cartes cadeaux"))
    if day.month == 11 and day.weekday() == 4 and (day + timedelta(days=7)).month == 12:
        out.append(("Black Friday", "Promotion limitée dans le temps"))
    return out


async def run(today: date | None = None) -> CalendarOut:
    start = today or date.today()
    hijri, source = await gateway.hijri_days(start, WINDOW_DAYS)
    by_greg = {h["gregorian"]: h for h in hijri}
    occasions: list[Occasion] = []
    for i in range(WINDOW_DAYS):
        d = start + timedelta(days=i)
        if (d.month, d.day) in NATIONAL:
            name, idea = NATIONAL[(d.month, d.day)]
            occasions.append(Occasion(date=d.isoformat(), name=name, kind="nationale", idea=idea))
        h = by_greg.get(d.isoformat())
        if h and (h["hijri_month"], h["hijri_day"]) in RELIGIOUS:
            name, idea = RELIGIOUS[(h["hijri_month"], h["hijri_day"])]
            occasions.append(Occasion(date=d.isoformat(), name=f"{name} (date indicative)", kind="religieuse", idea=idea, approximate=True))
        for name, idea in seasonal(d):
            occasions.append(Occasion(date=d.isoformat(), name=name, kind="saisonniere", idea=idea))
    # Le Ramadan en cours ou imminent est une occasion de toute la période
    if not any("Ramadan" in o.name for o in occasions) and any(h["hijri_month"] == 9 for h in hijri):
        first = next(h for h in hijri if h["hijri_month"] == 9)
        occasions.append(Occasion(date=first["gregorian"], name="Mois de Ramadan en cours", kind="religieuse",
                                  idea="Horaires de Ramadan, offres ftour et shour", approximate=True))
    occasions.sort(key=lambda o: o.date)
    return CalendarOut(start=start.isoformat(), end=(start + timedelta(days=WINDOW_DAYS - 1)).isoformat(),
                       occasions=occasions, provenance=provenance(source + " + jours fériés nationaux (liste officielle)", False))
