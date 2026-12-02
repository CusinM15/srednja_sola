"""Generiranje PDF-jev z reportlab (čisto Python, tudi Windows).

Funkcije:
  pdf_termin(group, value)  -> PDF seznam IMEN, ki so v terminu izbrali to izbiro
  pdf_ucenec(odgovor)       -> PDF osebnega načrta za TISKANJE (per učenec)

Vsi podatki se berejo iz SQLite (db.py) — nič se ne ugiba.
"""
import io
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT

from db import TERMIN_MAP, VALUE_LABEL, GROUP_OPTIONS, imena_za, poisci_odgovor


def _styles():
    s = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=s["Normal"], fontSize=10, leading=14)
    h2 = ParagraphStyle("H2", parent=s["Heading2"], fontSize=13, spaceAfter=6)
    small = ParagraphStyle("Small", parent=s["Normal"], fontSize=9, leading=12, textColor=colors.HexColor("#666"))
    return body, h2, small


def _vd_label(value):
    if value and value in VALUE_LABEL:
        return VALUE_LABEL[value][0]
    return str(value or "—")


def pdf_termin(group, value, ime_izbira=None):
    """PDF seznam imen za eno izbiro v enem terminu."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=18*mm, bottomMargin=18*mm,
                            leftMargin=18*mm, rightMargin=18*mm)
    body, h2, small = _styles()
    tm = next((t for t in TERMIN_MAP if t["group"] == group), None)
    termin = tm["termin"] if tm else group
    label = ime_izbira or _vd_label(value)

    story = []
    story.append(Paragraph(f"Karierni sejem 2026 — {termin}", h2))
    story.append(Paragraph(f"Izbira: <b>{label}</b>", body))
    imena = imena_za(group, value)
    story.append(Paragraph(f"Število anketirancev: <b>{len(imena)}</b>", body))
    story.append(Spacer(1, 6*mm))
    for i, ime in enumerate(imena, 1):
        story.append(Paragraph(f"{i}. {ime}", body))
    doc.build(story)
    buf.seek(0)
    return buf


def pdf_ucenec(odgovor, dodatni_podatki=None):
    """PDF osebnega načrta za TISKANJE (per učenec). Bere iz DB.

    dodatni_podatki: rezervirano za nadgradnje (razred, mentor, datum …)
    — trenutno neobvezno; bazo širimo kasneje.
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=18*mm, bottomMargin=18*mm,
                            leftMargin=18*mm, rightMargin=18*mm)
    body, h2, small = _styles()
    story = []
    story.append(Paragraph("Osebni načrt — Karierni sejem 2026", h2))
    story.append(Paragraph(f"<b>Učenec/a: {odgovor['ime']}</b>", body))
    story.append(Spacer(1, 4*mm))

    data = [["Termin", "Izbira"]]
    for tm in TERMIN_MAP:
        g = tm["group"]
        val = odgovor[g]
        data.append([tm["termin"], _vd_label(val)])
    t = Table(data, colWidths=[40*mm, 135*mm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bbb")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 5*mm))
    story.append(Paragraph("Ob preostalih terminih je učenec obiskal sejem oz. delavnico (termin določi pedagoginja).", small))
    doc.build(story)
    buf.seek(0)
    return buf