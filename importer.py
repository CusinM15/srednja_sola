"""Uvoz podatkov v lokalno SQLite bazo.

Podpira:
  1) 1KA xlsx izvoz (Excel datoteka iz 1KA 'Podatki' -> 'Izvozi')
  2) 1KA csv izvoz
  3) naše testne podatke survey90.json

Uporaba (CLI):
  python importer.py --xlsx ~/pot/do/izvoz.xlsx
  python importer.py --csv  ~/pot/do/izvoz.csv
  python importer.py --json ~/pot/do/survey90.json
  python importer.py --seed   # naloži demo podatke (za razvoj)
  python importer.py --listxlsx ~/pot/do/izvoz.xlsx   # izpiši prve vrstice (debug)
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from db import (
    DB, GROUP_DVORANA, GROUP_OPTIONS, VALUE_CATEGORY,
    init_db, vstavi_mnogo,
)

# Stolpci izvoza -> group t1..t5 (po ključni besedi/terminu v glavi)
HEADER_TO_GROUP = [
    ("14.00", "t1"), ("14.35", "t2"), ("15.10", "t3"),
    ("15.45", "t4"), ("16.20", "t5"),
]

GMAP = {
    "vrednost_3738417": "t1", "vrednost_3738421": "t2",
    "vrednost_3738439": "t3", "vrednost_3738452": "t4",
    "vrednost_3738442": "t5",
}

# Stolpci v xlsx/csv so vrednosti kot LABEL (podaljšano besedilo) ali ID.
# 'G1','G2',.. so v 1KA izvozu enake 'G1=vp' v glavi — robustno poiščemo po terminu.


# ------------------------------------------------ normalizacija vrednosti
# 1KA pogosto izvozi odgovor kot: value_id (14166347) ALI pozicijski indeks (1..4 / A-D).
_INDEX_MAP = {"1": 0, "2": 1, "3": 2, "4": 3,
              "a": 0, "b": 1, "c": 2, "d": 3,
              "A": 0, "B": 1, "C": 2, "D": 3}

def normaliziraj_vrednost(group, raw):
    """Vrne canonical value_id za group, ali None. Sprejme id, pozicijo ali label."""
    raw = str(raw).strip()
    if not raw:
        return None
    opts = GROUP_OPTIONS.get(group, [])
    if raw in VALUE_CATEGORY:
        return raw  # že id
    low = raw.lower()
    # pozicijski indeks (1..4 ali a..d) -> opcija po vrstnem redu
    if raw in _INDEX_MAP and _INDEX_MAP[raw] < len(opts):
        return opts[_INDEX_MAP[raw]][0]
    # label ujemanje (da vsebuje ime sole ali dvorana)
    for vid, label, kat in opts:
        if "dvorana" in low and kat == "dvorana":
            return vid
        if label.lower() in low:
            return vid
    if "dvorana" in low:
        return GROUP_DVORANA.get(group)
    return None  # neznana vrednost


def normaliziraj_ch(group_values):
    """dict group->raw → dict group->canonical id (samo znane)."""
    ch = {}
    for g, raw in group_values.items():
        vid = normaliziraj_vrednost(g, raw)
        if vid:
            ch[g] = vid
    return ch


# ------------------------------------------------ branje CSV
def preberi_csv(path):
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        sample = f.read(2000)
        f.seek(0)
        delim = ";" if ";" in sample else ","
        reader = csv.reader(f, delimiter=delim)
        header = None
        for i, row in enumerate(reader):
            joined = " ".join(row).lower()
            if any(x in joined for x in ["14.00", "14,00", "14.35", "14.30"]) or "ime" in joined:
                header = row
                break
        if header is None:
            return rows
        gi = {g: None for g in GMAP.values()}
        name_idx = None
        for i, h in enumerate(header):
            g = _group_from_header(h)
            if g:
                gi[g] = i
            if je_ime_stolpec(h):
                name_idx = i
        if name_idx is None:
            for i, h in enumerate(header):
                if "interv" in (h or "").lower():
                    name_idx = i
        for r in reader:
            if not r or not any(c.strip() for c in r):
                continue
            ime = r[name_idx].strip() if name_idx is not None and name_idx < len(r) else ""
            if not ime:
                ime = " ".join(r[:2]).strip()
            chraw = {}
            for g, idx in gi.items():
                if idx is not None and idx < len(r) and (r[idx] or "").strip():
                    chraw[g] = r[idx]
            if ime:
                rows.append((ime, normaliziraj_ch(chraw), None))
    return rows


# ------------------------------------------------ branje XLSX
def preberi_xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True, read_only=True)
    ws = wb.active

    # 1KA izvoz ima 2 vrstični header: R0=Q1.., R1=besedila vprašanj.
    # Header je vrstica, ki vsebuje termin (14.00...) ALI ime vprašanja.
    header = None
    header_1based = 0   # (1-based) vrstica headerja
    all_rows = list(ws.iter_rows(values_only=True))
    wb.close()  # read_only rb-workbook ne sme ostati odprt — na Windows bi zaklenil temp datoteko (os.unlink -> WinError 32)
    for i, row in enumerate(all_rows):
        joined = " ".join(str(c) for c in row if c is not None).lower()
        if any(x in joined for x in ["14.00", "14.35", "15.10", "14,00"]) or \
           any("predstavitev izbere" in joined or v in joined for v in ["14.00-14.30", "14.00–14.30", "14.00"]):
            if "ime" in joined or "predstavitev" in joined or "termin" in joined:
                header = row
                header_1based = i + 1  # openpyxl je 1-based
                break
    if header is None:
        return []

    gi = {g: None for g in GMAP.values()}
    name_idx = None
    for i, h in enumerate(header):
        g = _group_from_header(h)
        if g:
            gi[g] = i
        if je_ime_stolpec(h):
            name_idx = i
    if name_idx is None and header and len(header) > 0:
        # stolpec 0 naj bi bil ime; preveri na prvi podatkovni vrstici
        first_data = all_rows[header_1based] if header_1based < len(all_rows) else (None,)
        if first_data and first_data[0] and isinstance(first_data[0], str):
            name_idx = 0

    rows = []
    for row in all_rows[header_1based:]:
        if not row or not any(c is not None for c in row):
            continue
        ime = str(row[name_idx]).strip() if name_idx is not None and name_idx < len(row) and row[name_idx] else ""
        if not ime:
            continue
        chraw = {}
        for g, idx in gi.items():
            if idx is not None and idx < len(row) and row[idx] is not None:
                chraw[g] = row[idx]
        if chraw:
            rows.append((ime, normaliziraj_ch(chraw), None))
    return rows

    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or not any(c is not None for c in row):
            continue
        ime = str(row[name_idx]).strip() if name_idx < len(row) and row[name_idx] else ""
        if not ime:
            continue
        chraw = {}
        for g, idx in gi.items():
            if idx is not None and idx < len(row) and row[idx] is not None:
                chraw[g] = row[idx]
        if chraw:
            rows.append((ime, normaliziraj_ch(chraw), None))
    return rows


def _group_from_header(naslov):
    n = (naslov or "").lower()
    for x, g in HEADER_TO_GROUP:
        if x in n:
            return g
    return None


def je_ime_stolpec(naslov):
    n = (naslov or "").lower()
    return ("ime" in n and ("priimek" in n or "primek" in n or " in " in n)) or "respondent" in n


# ------------------------------------------------ JSON / seed
def preberi_json(path):
    records = json.load(open(path, encoding="utf-8"))
    out = []
    for r in records:
        ime = r.get("name", "")
        ch = {}
        for g, v in (r.get("choices") or {}).items():
            gg = GMAP.get(g)
            if gg:
                ch[gg] = str(v)
        out.append((ime, ch, None))
    return out


# ------------------------------------------------ vstop
def import_data(rows, dry_run=False):
    init_db()
    if dry_run:
        return len(rows)
    vstavi_mnogo(rows)
    return len(rows)


def pregledaj_xlsx(path, n=5):
    """Debug: izpiši prvo vrstico (header) in par podatkov za mapiranje."""
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True, read_only=True)
    ws = wb.active
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i > n + 1:
            break
        print(f"[{i}] {row}")
    wb.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", help="pot do 1KA Excel izvoza (.xlsx)")
    ap.add_argument("--csv", help="pot do 1KA CSV izvoza (.csv)")
    ap.add_argument("--json", help="pot do testnega JSON-a")
    ap.add_argument("--seed", action="store_true", help="naloži demo iz /tmp/survey90.json")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--listxlsx", help="debug: izpiši vrstice xlsx")
    args = ap.parse_args()

    if args.listxlsx:
        pregledaj_xlsx(args.listxlsx)
        return

    if args.seed or (not args.xlsx and not args.csv and not args.json):
        p = Path("/tmp/survey90.json")
        if p.exists():
            rows = preberi_json(p)
            print(f"seed: {len(rows)} zapisov iz {p}")
        else:
            print("ni seed datoteke /tmp/survey90.json")
            return
    elif args.xlsx:
        rows = preberi_xlsx(args.xlsx)
        print(f"xlsx: {len(rows)} zapisov iz {args.xlsx}")
    elif args.csv:
        rows = preberi_csv(args.csv)
        print(f"csv: {len(rows)} zapisov iz {args.csv}")
    elif args.json:
        rows = preberi_json(args.json)
        print(f"json: {len(rows)} zapisov iz {args.json}")

    n = import_data(rows, dry_run=args.dry_run)
    print(f"\nUvoženo: {n} zapisov v bazo {DB}")


if __name__ == "__main__":
    main()