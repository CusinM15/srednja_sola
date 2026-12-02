"""Uvoz podatkov v lokalno SQLite bazo.

Podpira:
  1) 1KA CSV izvoz (datoteka shranjena iz 1KA 'Podatki' -> 'Izvozi' -> CSV/Excel)
  2) naše testne podatke survey90.json (iz /tmp ali kjer so)

Uporaba (CLI):
  python importer.py --csv  ~/pot/do/izvoz.csv
  python importer.py --json ~/pot/do/survey90.json
  python importer.py --seed   # naloži demo podatke iz testnega JSON-a (za razvoj)
"""
import argparse
import csv
import json
from pathlib import Path

from db import DB, TERMIN_MAP, VALUE_CATEGORY, init_db, vstavi_mnogo

# Stolpci 1KA CSV -> group t1..t5 (po ključni besedi/terminu v glavi)
HEADER_TO_GROUP = [
    ("14.00", "t1"),
    ("14.35", "t2"),
    ("15.10", "t3"),
    ("15.45", "t4"),
    ("16.20", "t5"),
]

# Preslikava group `vrednost_37384xx` (iz naših JSON data) -> t1..t5
GMAP = {
    "vrednost_3738417": "t1", "vrednost_3738421": "t2",
    "vrednost_3738439": "t3", "vrednost_3738452": "t4",
    "vrednost_3738442": "t5",
}


def razrezi_group_iz_headera(naslov: str):
    n = (naslov or "").lower()
    for x, g in HEADER_TO_GROUP:
        if x in n:
            return g
    return None


def je_ime_stolpec(naslov: str):
    n = (naslov or "").lower()
    return ("ime" in n and ("priimek" in n or "primek" in n or " in " in n)) or "respondent" in n


def preberi_csv(path):
    """Prebere 1KA CSV in vrne list (ime, {group:value}, tx)."""
    rows = []
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        # 1KA SL izvoz uporablja ';'
        sample = f.read(2000)
        f.seek(0)
        delim = ";" if ";" in sample else ","
        reader = csv.reader(f, delimiter=delim)

        # poišči vrstico z imeni (header) — 1KA pogosto ima več vrstic
        header = None
        for i, row in enumerate(reader):
            joined = " ".join(row).lower()
            if any(x in joined for x in ["14.00", "14,00", "14.35"]) or "ime" in joined:
                header = row
                break
        if header is None:
            return rows

        gi = {g: None for g in ["t1", "t2", "t3", "t4", "t5"]}
        name_idx = None
        for i, h in enumerate(header):
            g = razrezi_group_iz_headera(h)
            if g:
                gi[g] = i
            if je_ime_stolpec(h):
                name_idx = i

        if name_idx is None:
            # poskušaj tudi 'Interv' ali 'ID'
            for i, h in enumerate(header):
                if "interv" in (h or "").lower():
                    name_idx = i

        forest = []
        for r in reader:
            if not r or not any(c.strip() for c in r):
                continue
            ime = r[name_idx].strip() if name_idx is not None and name_idx < len(r) else ""
            if not ime:
                ime = " ".join(r[:2]).strip()  # fallback
            ch = {}
            for g, idx in gi.items():
                if idx is not None and idx < len(r):
                    val = (r[idx] or "").strip()
                    if val:
                        ch[g] = val
            if ime:
                rows.append((ime, ch, None))
    return rows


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


def import_data(rows, dry_run=False):
    """rows: list (ime, {t1..t5: value_id}, transakcija)."""
    init_db()
    if dry_run:
        return len(rows)
    vstavi_mnogo(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", help="pot do 1KA izvoza (.csv)")
    ap.add_argument("--json", help="pot do testnega JSON-a")
    ap.add_argument("--seed", action="store_true", help="naloži demo iz /tmp/survey90.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.seed or (not args.csv and not args.json):
        p = Path("/tmp/survey90.json")
        if p.exists():
            rows = preberi_json(p)
            print(f"seed: {len(rows)} zapisov iz {p}")
        else:
            print("ni seed datoteke /tmp/survey90.json")
            return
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