"""Lokalni FastAPI app za pregled odgovorov Kariernega sejma.

Zagon:  uvicorn main:app --host 127.0.0.1 --port 8500
Podatki iz SQLite srednja_sola.db (uvozimo prek importer.py).
"""
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from db import TERMIN_MAP, VALUE_LABEL, get_conn
from db import init_db as _init_db

# Na svežem klonu (ali če srednja_sola.db manjka) zagotovi shemo ob zagonu.
_init_db()
from importer import import_data, preberi_json

BASE = Path(__file__).resolve().parent
STATIC = BASE / "static"

app = FastAPI(title="Srednja šola — pregled odgovorov", version="0.1")
templates = Jinja2Templates(directory=str(BASE / "templates"))


# ---------- pomočne funkcije ----------
def label_value(v):
    if v and v in VALUE_LABEL:
        return VALUE_LABEL[v][0], VALUE_LABEL[v][1]
    return (str(v or "—"), "?")


# ---------- API ----------
@app.get("/")
def index(request: Request):
    c = get_conn()
    total = c.execute("SELECT COUNT(*) n FROM odgovori").fetchone()["n"]
    ok = c.execute("SELECT COUNT(*) n FROM odgovori WHERE ok=1").fetchone()["n"]
    dev = total - ok

    # tabela: za vsak termin, za vsako opcijo števec (število, ki so jo izbrali)
    per_termin = []
    for tm in TERMIN_MAP:
        g = tm["group"]
        cells = []
        for vid, label, kat in tm["options"]:
            n = c.execute(
                f"SELECT COUNT(*) n FROM odgovori WHERE {g}=?", (vid,)
            ).fetchone()["n"]
            cells.append({"value": vid, "label": label, "kategorija": kat, "stevilo": n})
        per_termin.append({"group": g, "termin": tm["termin"], "vprasanje": tm["vprasanje"], "cells": cells})

    return templates.TemplateResponse(request, "index.html", {
        "total": total, "ok": ok, "dev": dev,
        "per_termin": per_termin,
        "TERMIN_MAP": TERMIN_MAP,
    })


@app.get("/deviacije")
def deviacije(request: Request):
    c = get_conn()
    rows = c.execute("SELECT ime, n_skol, t1, t2, t3, t4, t5 FROM odgovori WHERE ok=0 ORDER BY n_skol, ime").fetchall()
    items = []
    for r in rows:
        ch = {g: r[g] for g in ["t1", "t2", "t3", "t4", "t5"]}
        items.append({"ime": r["ime"], "n_skol": r["n_skol"], "ch": ch})
    return templates.TemplateResponse(request, "deviacije.html", {"items": items})


@app.get("/api/imeni")
def api_imeni(group: str, value: str):
    """Vrne imena anketirancev, ki so v terminu (group) izbrali (value)."""
    c = get_conn()
    rows = c.execute(
        f"SELECT ime FROM odgovori WHERE {group}=? ORDER BY ime", (value,)
    ).fetchall()
    label, kat = label_value(value)
    return JSONResponse({"group": group, "value": value, "label": label,
                         "kategorija": kat, "imeni": [r["ime"] for r in rows]})


@app.post("/uvoz/seed")
def uvoz_seed():
    """Razvojna pomoč: uvozi demo podatke iz /tmp/survey90.json."""
    p = Path("/tmp/survey90.json")
    if not p.exists():
        return JSONResponse({"ok": False, "napaka": "ni /tmp/survey90.json"})
    rows = preberi_json(p)
    import_data(rows)
    return JSONResponse({"ok": True, "uvozeno": len(rows)})


app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")