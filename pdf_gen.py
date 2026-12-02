"""Generiranje PDF-jev z reportlab (čisto Python, tudi Windows) — UTF-8.

Funkcije:
  pdf_termin(group, value)  -> PDF seznam IMEN, ki so v terminu izbrali to izbiro
  pdf_ucenec(odgovor)       -> PDF osebnega načrta za TISKANJE (per učenec)

Vsi podatki se berejo iz SQLite (db.py) — nič se ne ugiba.

UTF-8: reportlab vgrajeni fonti (Helvetica) ne podpirajo slovenskih čark
(č, š, ž). Zato registriramo pravi TTF font (DejaVuSans / Noto / Arial), ki
podpira Unicode, in ga uporabimo v celotnem dokumentu.
"""
import io
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from db import (
    TERMIN_MAP, VALUE_LABEL, imena_za, poisci_odgovor,
    GROUP_DVORANA, odgovori_za_dvorano,
)

# ---------------------------------------------------------------------------
# UTF-8 font (TTF)
# ---------------------------------------------------------------------------
_FONT_NAME = "BaseFont"
_PREFERRED_FONTS = [
    "DejaVuSans.ttf",           # Linux (dejavu)
    "NotoSans-Regular.ttf",     # Linux (noto), tudi latin-ext
    "arial.ttf",                # Windows
    "calibri.ttf",              # Windows
    "segoeui.ttf",              # Windows
]
#  Path iskemo: Linux /usr/share/fonts (recursive), Windows C:/Windows/Fonts
_SEARCH_ROOTS = [
    Path("/usr/share/fonts"),
    Path("C:/Windows/Fonts"),
    Path("/Library/Fonts"),
]


def _registriraj_font():
    """Poišče prvi razpoložljiv TTF (ali DejaVuSans Conditional fallback)
    in ga registrira kot `_FONT_NAME`. Če nič ni najdeno, ostane Helvetica."""
    global _FONT_NAME
    candidates = set(_PREFERRED_FONTS)
    for root in _SEARCH_ROOTS:
        if not root.exists():
            continue
        for ttf in root.rglob("*.ttf"):
            if ttf.name in candidates or ttf.name.lower().startswith("dejavusans"):
                try:
                    pdfmetrics.registerFont(TTFont(_FONT_NAME, str(ttf)))
                    # poševni/odebeljeni kot fonti (fallback na samega)
                    return _FONT_NAME
                except Exception:
                    continue
    # fallback: reportlab vgrajeni
    return "Helvetica"


FONT = _registriraj_font()


def _styles():
    s = getSampleStyleSheet()
    body = ParagraphStyle("Body", parent=s["Normal"], fontSize=10, leading=14, fontName=FONT)
    h2 = ParagraphStyle("H2", parent=s["Heading2"], fontSize=13, spaceAfter=6, fontName=FONT)
    small = ParagraphStyle("Small", parent=s["Normal"], fontSize=9, leading=12,
                           textColor=colors.HexColor("#666"), fontName=FONT)
    return body, h2, small


# ---------------------------------------------------------------------------
# pomočne
# ---------------------------------------------------------------------------
def _vd_label(value):
    if value and value in VALUE_LABEL:
        return VALUE_LABEL[value][0]
    return str(value or "—")


def _nov_doc():
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=18*mm, bottomMargin=18*mm,
                            leftMargin=18*mm, rightMargin=18*mm)
    return buf, doc


# ---------------------------------------------------------------------------
# PDF: imena po terminu
# ---------------------------------------------------------------------------
def _termin_story(group, value, ime_izbira=None):
    """Flowable za en termin/izbiro (uporabno za posamezen ali vse termine)."""
    body, h2, small = _styles()
    tm = next((t for t in TERMIN_MAP if t["group"] == group), None)
    termin = tm["termin"] if tm else group
    label = ime_izbira or _vd_label(value)
    is_dvorana = (value == GROUP_DVORANA.get(group))

    story = []
    story.append(Paragraph(f"Karierni sejem 2026 — {termin}", h2))
    story.append(Paragraph(f"Izbira: <b>{label}</b>", body))

    def pod_tabela(naslov, color, sez):
        story.append(Paragraph(f"{naslov} — <b>{len(sez)}</b>", body))
        cell = ParagraphStyle("C", parent=body, fontSize=10, leading=13, wordWrap="LTR")
        hcell = ParagraphStyle("HC", parent=body, fontSize=10, leading=13, textColor=colors.HexColor("#333"))
        data = [[Paragraph("#", hcell), Paragraph("Ime in priimek", hcell)]] + \
                [[Paragraph(str(i), cell), Paragraph(ime, cell)] for i, ime in enumerate(sez, 1)]
        t = Table(data, colWidths=[12*mm, 160*mm], repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), color),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbb")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(t)
        story.append(Spacer(1, 5*mm))

    if not is_dvorana:
        imena = imena_za(group, value)
        story.append(Paragraph(f"Število anketirancev: <b>{len(imena)}</b>", body))
        story.append(Spacer(1, 6*mm))
        for i, ime in enumerate(imena, 1):
            story.append(Paragraph(f"{i}. {ime}", body))
    else:
        # vsaka tabela (Sejem / Delavnica) na SVOJI strani
        rows = odgovori_za_dvorano(group)
        sejem = [r["ime"] for r in rows if r["del"] == "sejem"]
        delav = [r["ime"] for r in rows if r["del"] == "delavnica"]
        nedol = [r["ime"] for r in rows if r["del"] not in ("sejem", "delavnica")]

        pod_tabela("🎪 Sejem", colors.HexColor("#d9f2e2"), sejem)
        story.append(PageBreak())
        pod_tabela("🎨 Delavnica", colors.HexColor("#fde3e0"), delav)

        if nedol:
            story.append(Spacer(1, 3*mm))
            story.append(Paragraph(
                f"⚠ <b>Nedoločeno ({len(nedol)})</b> — še niso razporejeni na /razpored: "
                + ", ".join(nedol), small))
    return story


def pdf_termin(group, value, ime_izbira=None):
    """PDF za EN termin/izbiro (za Sejem/Delavnica: vsaka na svoji strani)."""
    buf, doc = _nov_doc()
    doc.build(_termin_story(group, value, ime_izbira))
    buf.seek(0)
    return buf


def pdf_vsi_termini():
    """PDF z VSIH 5 termini — vsak termin na svoji strani; vse šolske izbire,
    pri Dvorani pa Sejem/Delavnica vsaka na svoji strani."""
    buf, doc = _nov_doc()
    story = []
    body, h2, small = _styles()
    for i, tm in enumerate(TERMIN_MAP):
        if i > 0:
            story.append(PageBreak())
        g = tm["group"]
        story.append(Paragraph(f"{tm['termin']} — vse izbire", h2))

        # šole: vsaka v svojem bloku (naslov + seznam imen)
        for vid, vlabel, vkat in tm["options"]:
            if vkat == "dvorana":
                continue  # dvorana pride spodaj s ločenimi stranmi
            story.append(Spacer(1, 3*mm))
            imena = imena_za(g, vid)
            story.append(Paragraph(f"🏫 <b>{vlabel}</b> — {len(imena)}", body))
            for j, ime in enumerate(imena, 1):
                story.append(Paragraph(f"{j}. {ime}", body))

        # Dvorana: Sejem stran + Delavnica stran
        dv = GROUP_DVORANA.get(g)
        rows = odgovori_za_dvorano(g)
        sejem = [r["ime"] for r in rows if r["del"] == "sejem"]
        delav = [r["ime"] for r in rows if r["del"] == "delavnica"]

        def pod_tabela(naslov, color, sez):
            story.append(PageBreak())
            story.append(Paragraph(f"{tm['termin']} — {naslov}", h2))
            story.append(Paragraph(f"Izbira: <b>{naslov}</b>", body))
            cell = ParagraphStyle("C", parent=body, fontSize=10, leading=13, wordWrap="LTR")
            hcell = ParagraphStyle("HC", parent=body, fontSize=10, leading=13, textColor=colors.HexColor("#333"))
            data = [[Paragraph("#", hcell), Paragraph("Ime in priimek", hcell)]] + \
                    [[Paragraph(str(i), cell), Paragraph(ime, cell)] for i, ime in enumerate(sez, 1)]
            t = Table(data, colWidths=[12*mm, 168*mm], repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), color),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#bbb")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            story.append(t)

        pod_tabela("🎪 Sejem", colors.HexColor("#d9f2e2"), sejem)
        pod_tabela("🎨 Delavnica", colors.HexColor("#fde3e0"), delav)
    doc.build(story)
    buf.seek(0)
    return buf


# ---------------------------------------------------------------------------
# PDF: osebni načrt per učenec (za tiskanje)
# ---------------------------------------------------------------------------
def _ucenec_story(odgovor, dodatni_podatki=None):
    """Flowable za osebni načrt (Paragraph + Table) — večkrat uporaben (en/bihaPDF).
    Vrne seznam elementov za SimpleDocTemplate.build()."""
    body, h2, _ = _styles()
    story = []
    story.append(Paragraph("Osebni načrt — Karierni sejem 2026", h2))
    story.append(Paragraph(f"<b>Učenec: {odgovor['ime']}</b>", body))
    story.append(Spacer(1, 4*mm))

    delmap = {"t1":"del1","t2":"del2","t3":"del3","t4":"del4","t5":"del5"}
    cell = ParagraphStyle("Cell", parent=body, fontSize=10, leading=13, wordWrap="LTR")
    hcell = ParagraphStyle("HCell", parent=body, fontSize=10, leading=13, fontName=FONT,
                           textColor=colors.HexColor("#333"))
    data = [[Paragraph("Term in", hcell), Paragraph("Izbira", hcell)]]
    for tm in TERMIN_MAP:
        g = tm["group"]
        val = odgovor[g]
        kat = VALUE_LABEL.get(val, ("?", "?"))[1] if val in VALUE_LABEL else "?"
        if kat == "dvorana":
            delv = odgovor[delmap[g]] if delmap[g] in odgovor.keys() else None
            if delv == "sejem":
                izb = "🎪 Sejem"
            elif delv == "delavnica":
                izb = "🎨 Delavnica"
            else:
                izb = "Dvorana (sejem / delavnica — ni določeno)"
        else:
            izb = _vd_label(val)
        # Paragraph v celici varno vije dolga imena šol znotraj stolpca (več vrstic)
        data.append([Paragraph(str(tm["termin"]), cell), Paragraph(izb, cell)])
    t = Table(data, colWidths=[40*mm, 135*mm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#bbb")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
    ]))
    story.append(t)
    story.append(Spacer(1, 5*mm))
    story.append(Spacer(1, 8*mm))
    story.append(Paragraph("Sestavi geslo iz dobljenih črk na sejmu: ________________", body))
    return story


def pdf_ucenec(odgovor, dodatni_podatki=None):
    """PDF osebnega načrta za enega učenca (ena stran)."""
    buf, doc = _nov_doc()
    doc.build(_ucenec_story(odgovor, dodatni_podatki))
    buf.seek(0)
    return buf


def pdf_vsi_ucenci(odgovori, dodatni_podatki=None):
    """PDF z VSIH učenci — vsak na svoji strani (PageBreak med njimi).
    odgovori: iterable vrstic odgovorov (sqlite3.Row / dict)."""
    buf, doc = _nov_doc()
    story = []
    odgovori = list(odgovori)
    for i, odg in enumerate(odgovori):
        if i > 0:
            story.append(PageBreak())
        story.extend(_ucenec_story(odg, dodatni_podatki))
    doc.build(story)
    buf.seek(0)
    return buf