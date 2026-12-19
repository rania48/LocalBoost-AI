"""Export PDF du planning (ReportLab). Police DejaVu Sans (glyphes arabes) + mise en forme droite-à-gauche."""
from __future__ import annotations

import io
from pathlib import Path
from xml.sax.saxutils import escape

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
pdfmetrics.registerFont(TTFont("DejaVu", str(FONTS / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONTS / "DejaVuSans-Bold.ttf")))

BRAND = colors.HexColor("#1F6F5B")
BASE = ParagraphStyle("base", fontName="DejaVu", fontSize=9.5, leading=13)
SMALL = ParagraphStyle("small", parent=BASE, fontSize=8, leading=10.5, textColor=colors.HexColor("#555555"))
TITLE = ParagraphStyle("title", parent=BASE, fontName="DejaVu-Bold", fontSize=17, leading=22, textColor=BRAND)
H2 = ParagraphStyle("h2", parent=BASE, fontName="DejaVu-Bold", fontSize=11.5, leading=15, spaceBefore=6)
RTL = ParagraphStyle("rtl", parent=BASE, alignment=TA_RIGHT)


def _has_arabic(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" for ch in text)


def _p(text: str, style=BASE) -> Paragraph:
    text = text or ""
    if _has_arabic(text):
        return Paragraph(escape(get_display(arabic_reshaper.reshape(text))), RTL if style is BASE else style)
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


def plan_pdf(business: dict, plan: dict, niche: str, is_demo: bool) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Planning LocalBoost AI — {business['name']}")
    story = [_p(f"Planning de la semaine — {business['name']}", TITLE),
             _p(f"Semaine du {plan['week_start']} · {business.get('address', '')}, {business.get('city', '')}", SMALL),
             _p(f"Niche cible : {niche}", SMALL)]
    if is_demo:
        story.append(_p("Données de démonstration — ce planning a été produit à partir de données fictives.",
                        ParagraphStyle("demo", parent=SMALL, textColor=colors.HexColor("#B45309"))))
    story.append(Spacer(1, 6 * mm))
    for post in plan["posts"]:
        rows = [
            [_p("Idée", SMALL), _p(post["idea"])], [_p("Accroche", SMALL), _p(post["hook"])],
            [_p("Script", SMALL), _p(post["script"])], [_p("Légende", SMALL), _p(post["caption"])],
            [_p("Hashtags", SMALL), _p(" ".join(post["hashtags"]))], [_p("Localisation", SMALL), _p(post["location_tag"])],
            [_p("Appel à l'action", SMALL), _p(post["cta"])], [_p("Code promo", SMALL), _p(post["promo_code"], H2)],
            [_p("Pourquoi", SMALL), _p(post["justification"], SMALL)],
        ]
        table = Table(rows, colWidths=[30 * mm, 148 * mm])
        table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -2), 0.25, colors.HexColor("#DDDDDD")),
                                   ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#CCCCCC")), ("TOPPADDING", (0, 0), (-1, -1), 3)]))
        header = _p(f"{post['day']} · {post['time']} · {post['platform'].capitalize()} · {post['format']}", H2)
        story.append(KeepTogether([header, Spacer(1, 2 * mm), table, Spacer(1, 5 * mm)]))
    story.append(_p("Généré par LocalBoost AI. Publiez vous-même chaque contenu ; présentez le code promo en caisse pour mesurer les résultats.", SMALL))
    doc.build(story)
    return buf.getvalue()
