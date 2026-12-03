"""Lokalni FastAPI app za pregled odgovorov Kariernega sejma.

Zagon:  uvicorn main:app --host 127.0.0.1 --port 8500
Podatki iz SQLite srednja_sola.db (uvozimo prek importer.py).
"""
from fastapi import FastAPI, Request, Form, File, UploadFile
import tempfile, os
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from urllib.parse import quote

from db import (
    TERMIN_MAP, VALUE_LABEL, GROUP_OPTIONS, GROUP_DVORANA, get_conn,
    init_db as _init_db, vsi_odgovori, poisci_odgovor, posodobi_odgovor,
    imena_za, set_del, izbrisi_vse, izbrisi_enega, odgovori_za_dvorano,
    odgovori_za_dvorano_full, kapaciteta, set_meta,
    set_kapaciteta, kapacitete_vse,
)
from importer import import_data, preberi_json, preberi_xlsx
import pdf_gen

# Na svežem klonu (ali če srednja_sola.db manjka) zagotovi shemo ob zagonu.
_init_db()

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"

app = FastAPI(title="Srednja šola — pregled odgovorov", version="0.2")
templates = Jinja2Templates(directory=str(BASE / "templates"))


# ---------- pomočne ----------
def label_value(v):
    if v and v in VALUE_LABEL:
        return VALUE_LABEL[v][0], VALUE_LABEL[v][1]
    return (str(v or "—"), "?")


def _pdf_response(buf, filename):
    import io
    return Response(content=buf.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})


# ---------- strani ----------
@app.get("/")
def index(request: Request):
    c = get_conn()
    total = c.execute("SELECT COUNT(*) n FROM odgovori").fetchone()["n"]
    ok = c.execute("SELECT COUNT(*) n FROM odgovori WHERE ok=1").fetchone()["n"]
    dev = total - ok

    per_termin = []
    for tm in TERMIN_MAP:
        g = tm["group"]
        cells = []
        for vid, label, kat in tm["options"]:
            n = c.execute(f"SELECT COUNT(*) n FROM odgovori WHERE {g}=?", (vid,)).fetchone()["n"]
            cells.append({"value": vid, "label": label, "kategorija": kat, "stevilo": n})
        per_termin.append({"group": g, "termin": tm["termin"], "vprasanje": tm["vprasanje"], "cells": cells})

    return templates.TemplateResponse(request, "index.html", {
        "total": total, "ok": ok, "dev": dev,
        "per_termin": per_termin, "TERMIN_MAP": TERMIN_MAP,
    })


@app.get("/deviacije")
def deviacije(request: Request):
    c = get_conn()
    rows = c.execute("SELECT id, ime, n_skol, t1, t2, t3, t4, t5 FROM odgovori WHERE ok=0 ORDER BY n_skol, ime").fetchall()
    items = [{"id": r["id"], "ime": r["ime"], "n_skol": r["n_skol"],
              "ch": {g: r[g] for g in ["t1","t2","t3","t4","t5"]}} for r in rows]
    return templates.TemplateResponse(request, "deviacije.html", {"items": items, "TERMIN_MAP": TERMIN_MAP})


@app.get("/ucenci")
def ucenci(request: Request):
    """Seznam vseh anketirancev z možnostjo urejanja izbire (5 terminov)."""
    rows = vsi_odgovori()
    items = []
    for r in rows:
        ch = {g: r[g] for g in ["t1","t2","t3","t4","t5"]}
        items.append({"id": r["id"], "ime": r["ime"], "n_skol": r["n_skol"], "ok": r["ok"], "ch": ch})
    return templates.TemplateResponse(request, "ucenci.html", {
        "items": items, "TERMIN_MAP": TERMIN_MAP,
    })


# ---------- API ----------
@app.get("/api/imeni")
def api_imeni(group: str, value: str):
    imena = imena_za(group, value)
    label, kat = label_value(value)
    return JSONResponse({"group": group, "value": value, "label": label,
                         "kategorija": kat, "imeni": imena})


@app.post("/spremeni")
def spremeni(
    oid: int = Form(...),
    t1: str = Form(""), t2: str = Form(""), t3: str = Form(""),
    t4: str = Form(""), t5: str = Form(""),
    next: str = Form("/ucenci"),
):
    # Združi z obstoječo vrstico, da neoddana polja ohranijo staro vrednost
    obst = poisci_odgovor(oid)
    if not obst:
        return JSONResponse({"ok": False, "napaka": "ni odgovora"}, status_code=404)
    ch = {g: ({"t1": t1, "t2": t2, "t3": t3, "t4": t4, "t5": t5}[g] or obst[g])
          for g in ["t1", "t2", "t3", "t4", "t5"]}
    posodobi_odgovor(oid, ch)
    # vrni se na stran, s katere je bilo urediti (next) — če ni dopustno, /ucenci
    if next not in ("/ucenci", "/deviacije"):
        next = "/ucenci"
    return RedirectResponse(next, status_code=303)


@app.get("/razpored")
def razpored(request: Request):
    """5 podstran: za vsak termin seznam anketirancev, ki so izbrali Dvorana,
    z 2 stolpcema (sejem / delavnica) za razporejanje."""
    podstrani = []
    for tm in TERMIN_MAP:
        g = tm["group"]
        podstrani.append({"group": g, "termin": tm["termin"],
                          "seznam": odgovori_za_dvorano_full(g)})
    return templates.TemplateResponse(request, "razpored.html", {
        "podstrani": podstrani, "TERMIN_MAP": TERMIN_MAP,
        "kapacitete": kapacitete_vse(),
    })


@app.post("/spremeni_del")
def spremeni_del(oid: int = Form(...), group: str = Form(...), value: str = Form(...)):
    """Nastavi razpored (sejem/delavnica) za učenca v terminu."""
    set_del(oid, group, value)


@app.post("/razpored_shrani")
async def razpored_shrani(request: Request):
    """Masovno shrani vse razporeditve strani /razpored (en POST z vsemi polji).

    Polja oblike:  del_<group>_<oid> = 'sejem' | 'delavnica'
    (prazna / odsotna polja se v bazi nastavijo na None — nedoločeno).
    """
    form = await request.form()
    prijava = {g: 0 for g in ["sejem", "delavnica"]}
    n_skupaj = 0
    for k, v in form.multi_items():
        if not k.startswith("del_"):
            continue
        # k = del_t1_5
        try:
            _, group, oid_s = k.split("_", 2)
            oid = int(oid_s)
        except (ValueError, TypeError):
            continue
        val = v if v in ("sejem", "delavnica") else ""
        set_del(oid, group, val)
        if val:
            prijava[val] += 1
        n_skupaj += 1
    return JSONResponse({"ok": True, "shranjeno": n_skupaj,
                         "sejem": prijava["sejem"], "delavnica": prijava["delavnica"]})
    return RedirectResponse("/razpored", status_code=303)


@app.post("/razpored_kapaciteta")
def razpored_kapaciteta(group: str = Form(...), n: int = Form(0)):
    """Shrani kapaciteto za en termin (koliko učencev je lahko na dejavnosti)."""
    if group in [tm["group"] for tm in TERMIN_MAP]:
        set_kapaciteta(group, max(0, n))
    return RedirectResponse("/razpored", status_code=303)


@app.post("/izbrisi")
def izbrisi(next: str = Form("/ucenci")):
    """Izbriše vse uporabnike (odgovore)."""
    izbrisi_vse()
    return RedirectResponse(next, status_code=303)


@app.post("/izbrisi_ucenca")
def izbrisi_ucenca(oid: int = Form(...), next: str = Form("/ucenci")):
    """Izbriše enega anketiranca (en odgovor) po id."""
    izbrisi_enega(oid)
    if next not in ("/ucenci", "/deviacije"):
        next = "/ucenci"
    return RedirectResponse(next, status_code=303)


@app.get("/uvoz")
def uvoz_get(request: Request):
    """Stran za uvoz xlsx datoteke neposredno v app."""
    return templates.TemplateResponse(request, "uvoz.html", {"sporocilo": None})


@app.post("/uvoz")
async def uvoz_post(request: Request, datoteka: UploadFile = File(...)):
    """Sprejme xlsx, uvozi v bazo (aditivno, kot CLI importer)."""
    ime = datoteka.filename or ""
    content = await datoteka.read()
    if not content:
        return templates.TemplateResponse(request, "uvoz.html",
                                          {"sporocilo": ("napaka", "Datoteka je prazna.")})
    # shrani bytes v temp .xlsx
    suf = os.path.splitext(ime)[1] or ".xlsx"
    tmp = tempfile.NamedTemporaryFile(suffix=suf, delete=False)
    tmp.write(content); tmp.close()
    try:
        rows = preberi_xlsx(tmp.name)
        n = import_data(rows)
        # stat za povratno info
        sp = ("ok", f"Uvoženo {n} odgovorov iz \u201e{ime}\u201c.")
    except Exception as e:
        sp = ("napaka", f"Uvoz ni uspel: {e}")
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            # Windows: temp datoteko običajno pusti zaklenjeno kak reader; podatki so že uvoženi,
            # zato ne ruši requesta — brisanje pusti na OS čistilcu.
            pass
    return templates.TemplateResponse(request, "uvoz.html", {"sporocilo": sp})


@app.post("/uvoz/seed")
def uvoz_seed():
    p = Path("/tmp/survey90.json")
    if not p.exists():
        return JSONResponse({"ok": False, "napaka": "ni /tmp/survey90.json"})
    import_data(preberi_json(p))
    return JSONResponse({"ok": True})


# ---------- PDF ----------
@app.get("/pdf/vsi_ucenci")
def pdf_vsi_ucenci():
    """PDF z vsemi učenci — vsak na svoji strani (za tiskanje)."""
    rows = vsi_odgovori()
    if not rows:
        return JSONResponse({"ok": False, "napaka": "ni odgovorov"}, status_code=404)
    import pdf_gen as pg
    buf = pg.pdf_vsi_ucenci(rows)
    return _pdf_response(buf, "vsi_ucenci.pdf")


@app.get("/pdf/ucenec/{oid}")
def pdf_ucenec(oid: int):
    odgovor = poisci_odgovor(oid)
    if not odgovor:
        return JSONResponse({"ok": False, "napaka": "ni odgovora"}, status_code=404)
    ime = odgovor["ime"].replace(" ", "_")
    buf = pdf_gen.pdf_ucenec(odgovor)
    return _pdf_response(buf, f"ucenec_{ime}.pdf")


@app.get("/pdf/vsi_termini")
def pdf_vsi_termini():
    """PDF z vsemi termini — vsak termin izbira, Dvorana Sejem/Delavnica ločeni strani."""
    import pdf_gen as pg
    buf = pg.pdf_vsi_termini()
    return _pdf_response(buf, "vsi_termini.pdf")


@app.get("/pdf/termin")
def pdf_termin(group: str, value: str, label: str = ""):
    if group not in GROUP_OPTIONS or value not in VALUE_LABEL:
        return JSONResponse({"ok": False, "napaka": "neveljaven termin/izbira"}, status_code=400)
    buf = pdf_gen.pdf_termin(group, value, ime_izbira=label or None)
    return _pdf_response(buf, f"termin_{group}_{value}.pdf")


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")