import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / "srednja_sola.db"
SCHEMA = BASE / "schema.sql"

# Terminski zemljevid: za vsak termin opcije [(value_id, label, kategorija)]
TERMIN_MAP = [
    {
        "termin": "14.00–14.30", "group": "t1",
        "vprasanje": "Katero predstavitev izbereš v terminu 14.00–14.30?",
        "options": [
            ("14166347", "Srednja šola Jesenice (zdravstvenik, bolničar, vzgojitelj predšolskih otrok)", "sola"),
            ("14166348", "Šolski center Škofja Loka (oblikovalec kovin, inštalater strojnih inštalacij, avtoserviser, strojni tehnik, tehniška gimnazija)", "sola"),
            ("14166349", "Dvojezična zvezna trgovska akademija Celovec", "sola"),
            ("14166362", "Dvorana (sejem / delavnica)", "dvorana"),
        ],
    },
    {
        "termin": "14.35–15.05", "group": "t2",
        "vprasanje": "Katero predstavitev izbereš v terminu 14.35–15.05?",
        "options": [
            ("14166364", "Srednja šola Jesenice (pomočnik v tehnoloških procesih, mehatronik operater, strojni tehnik)", "sola"),
            ("14166365", "Višja šola za gospodarske poklice Št. Peter (petletna višja šola, enoletna strokovna šola)", "sola"),
            ("14166366", "Biotehniški center Naklo (strokovna gimnazija)", "sola"),
            ("14166433", "Dvorana (sejem / delavnica)", "dvorana"),
        ],
    },
    {
        "termin": "15.10–15.40", "group": "t3",
        "vprasanje": "Katero predstavitev izbereš v terminu 15.10–15.40?",
        "options": [
            ("14166434", "Gimnazija Jesenice (splošni in športni oddelek)", "sola"),
            ("14166435", "Šolski center Škofja Loka (obdelovalec lesa, mizar, tapetnik, lesarski tehnik)", "sola"),
            ("14166436", "Biotehniški center Naklo (pek, slaščičar, cvetličar, vrtnar, mesar, hortikulturni tehnik, kmetijsko-podjetniški tehnik, živilsko predelovalni tehnik, naravovarstveni tehnik, mehanik kmetijskih strojev)", "sola"),
            ("14166443", "Dvorana (sejem / delavnica)", "dvorana"),
        ],
    },
    {
        "termin": "15.45–16.15", "group": "t4",
        "vprasanje": "Katero predstavitev izbereš v terminu 15.45–16.15?",
        "options": [
            ("14166489", "Ekonomska gimnazija in srednja šola Radovljica (ekonomska gimnazija)", "sola"),
            ("14166490", "Šolski center Kranj (računalniški tehnik, računalnikar, elektrikar, mehatronik operater, elektrotehnik, tehnik mehatronike)", "sola"),
            ("14166491", "Srednješolski izobraževalni center Radovljica (pomočnik v biotehniki in oskrbi, gastronom hotelir, gastronomsko-turistični tehnik, kozmetični tehnik, farmacevtski tehnik)", "sola"),
            ("14166493", "Dvorana (sejem / delavnica)", "dvorana"),
        ],
    },
    {
        "termin": "16.20–16.50", "group": "t5",
        "vprasanje": "Katero predstavitev izbereš v terminu 16.20–16.50?",
        "options": [
            ("14166450", "Ekonomska gimnazija in srednja šola Radovljica (ekonomski tehnik, medijski tehnik)", "sola"),
            ("14166451", "Šolski center Kranj (ekonomski tehnik, trgovec, administrator, frizer in frizerski tehnik, gradbeni tehnik, zdravstvena nega, polagalec keramičnih oblog, slikopleskar-črkoslikar, tesar, zidar, pomočnik pri tehnologiji gradnje)", "sola"),
            ("14166452", "Šolski center Kranj (strokovna tehniška gimnazija)", "sola"),
            ("14166464", "Dvorana (sejem / delavnica)", "dvorana"),
        ],
    },
]

VALUE_LABEL = {vid: (label, kat) for tm in TERMIN_MAP for vid, label, kat in tm["options"]}
VALUE_CATEGORY = {vid: kat for tm in TERMIN_MAP for vid, label, kat in tm["options"]}

# Per-group izgledi: group -> njegove opcije, in group -> dvorana value
GROUP_OPTIONS = {tm["group"]: tm["options"] for tm in TERMIN_MAP}
GROUP_DVORANA = {
    g: next(vid for vid, _lb, kat in opts if kat == "dvorana")
    for g, opts in GROUP_OPTIONS.items()
}


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as c:
        c.executescript(SCHEMA.read_text(encoding="utf-8"))
        # migracija: obstoječa baza še nima stolpcev del1..del5
        cols = {r["name"] for r in c.execute("PRAGMA table_info(odgovori)")}
        for d in ("del1", "del2", "del3", "del4", "del5"):
            if d not in cols:
                c.execute(f"ALTER TABLE odgovori ADD COLUMN {d} TEXT")


def reset_db():
    """Požeše vsebino odgovori in meta, nato znova postavi shemo. Za čist začetek."""
    with get_conn() as c:
        c.execute("DROP TABLE IF EXISTS odgovori")
        c.execute("DROP TABLE IF EXISTS meta")
    init_db()


def _izpeljano(ch):
    n = sum(1 for v in ch.values() if VALUE_CATEGORY.get(v) == "sola")
    return n, (1 if n == 3 else 0)


def vstavi_mnogo(rows):
    """rows: iterable of (ime, {t1..t5:value_id}, transakcija)."""
    with get_conn() as c:
        for ime, ch, tx in rows:
            n, ok = _izpeljano(ch)
            c.execute(
                """INSERT INTO odgovori(transakcija,ime,t1,t2,t3,t4,t5,n_skol,ok)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (tx, ime, ch.get("t1"), ch.get("t2"), ch.get("t3"),
                 ch.get("t4"), ch.get("t5"), n, ok),
            )

def vsi_odgovori():
    """Vrne vse odgovore (vrstice) za izpis/urejanje."""
    with get_conn() as c:
        return c.execute(
            "SELECT id, ime, t1,t2,t3,t4,t5, n_skol, ok FROM odgovori ORDER BY ime"
        ).fetchall()


def poisci_odgovor(oid):
    with get_conn() as c:
        return c.execute(
            "SELECT * FROM odgovori WHERE id=?", (oid,)
        ).fetchone()


def posodobi_odgovor(oid, ch):
    """ch: dict {t1..t5: value_id} — posodobi ko? in izračuna n_skol/ok."""
    n, ok = _izpeljano(ch)
    with get_conn() as c:
        c.execute(
            """UPDATE odgovori SET t1=?,t2=?,t3=?,t4=?,t5=?,n_skol=?,ok=? WHERE id=?""",
            (ch.get("t1"), ch.get("t2"), ch.get("t3"), ch.get("t4"),
             ch.get("t5"), n, ok, oid),
        )


def imena_za(group, value):
    """Imena, ki so v terminu (group) izbrali (value)."""
    with get_conn() as c:
        return [r["ime"] for r in c.execute(
            f"SELECT ime FROM odgovori WHERE {group}=? ORDER BY ime", (value,)
        )]


def set_del(oid, group, value):
    """Nastavi razpored (del1..del5) za oid. value: 'sejem'|'delavnica'|'' (briše)."""
    col = {"t1":"del1","t2":"del2","t3":"del3","t4":"del4","t5":"del5"}.get(group)
    if not col:
        raise ValueError(group)
    v = value if value in ("sejem","delavnica") else None
    with get_conn() as c:
        c.execute(f"UPDATE odgovori SET {col}=? WHERE id=?", (v, oid))


def izbrisi_vse():
    """Izbriše vse odgovore (vse uporabnike)."""
    with get_conn() as c:
        c.execute("DELETE FROM odgovori")


def odgovori_za_dvorano(group):
    """Vrne učence, ki so v terminu (group) izbrali Dvorana, z trenutnim razporedom."""
    col_del = {"t1":"del1","t2":"del2","t3":"del3","t4":"del4","t5":"del5"}[group]
    dv = GROUP_DVORANA.get(group)
    with get_conn() as c:
        return c.execute(
            f"SELECT id, ime, {col_del} AS del FROM odgovori WHERE {group}=? ORDER BY ime",
            (dv,)
        ).fetchall()


# ---------------- meta (nastavitve) ----------------
def get_meta(kljuc, privzeto=None):
    with get_conn() as c:
        r = c.execute("SELECT vrednost FROM meta WHERE kljuc=?", (kljuc,)).fetchone()
        return r["vrednost"] if r else privzeto


def set_meta(kljuc, vrednost):
    with get_conn() as c:
        c.execute("INSERT INTO meta(kljuc,vrednost) VALUES(?,?) "
                  "ON CONFLICT(kljuc) DO UPDATE SET vrednost=excluded.vrednost",
                  (kljuc, str(vrednost)))


def kapaciteta():
    try:
        return int(get_meta("kapaciteta", ""))
    except (TypeError, ValueError):
        return 0


def crke_učenca(dels):
    """Vrne (crke, barva) za učenca glede na delež dodelitev del1..del5.
    dels: list vrednosti ('sejem'|'delavnica'|None) v vrstnem redu t1..t5.
    Barva: SS=rdeče, DD=vijolično, SD/DS=zeleno, nič=sivo."""
    sejem = dels.count("sejem")
    delavnica = dels.count("delavnica")
    if sejem == 0 and delavnica == 0:
        return "", "siva"
    # sestavi črke do 2 (vrstni red t1..t5)
    crke = ""
    for d in dels:
        if len(crke) >= 2:
            break
        if d == "sejem":
            crke += "S"
        elif d == "delavnica":
            crke += "D"
    if sejem > 0 and delavnica == 0:
        return crke, "rdeča"
    if delavnica > 0 and sejem == 0:
        return crke, "vijolična"
    return crke, "zelena"


# ---------------- razpored: učenec + vse del (za črke/barve/legendo) ----------------
DELKOL = {"t1":"del1","t2":"del2","t3":"del3","t4":"del4","t5":"del5"}


def odgovori_za_dvorano_full(group):
    """Učence z Dvorana v terminu (group), z vsemi del1..del5 (za črke)."""
    dv = GROUP_DVORANA.get(group)
    with get_conn() as c:
        rows = c.execute(
            "SELECT id, ime, del1, del2, del3, del4, del5, "
            f"{DELKOL[group]} AS del FROM odgovori WHERE {group}=? ORDER BY ime",
            (dv,)
        ).fetchall()
    out = []
    for r in rows:
        dels = [r[d] for d in ["del1","del2","del3","del4","del5"]]
        crke, barva = crke_učenca(dels)
        out.append({"id": r["id"], "ime": r["ime"], "del": r["del"],
                    "crke": crke, "barva": barva})
    return out


def legenda_po_terminu(group):
    """Števila po barvah/črkah + sejem/delavnica/nedoločeni za učence tega termina (Dvorana)."""
    items = odgovori_za_dvorano_full(group)
    ss = sum(1 for i in items if i["barva"] == "rdeča")
    dd = sum(1 for i in items if i["barva"] == "vijolična")
    mesano = sum(1 for i in items if i["barva"] == "zelena")   # SD / DS
    siva = sum(1 for i in items if i["barva"] == "siva")
    sejem = sum(1 for i in items if i["del"] == "sejem")
    delavnica = sum(1 for i in items if i["del"] == "delavnica")
    nedol = sum(1 for i in items if i["del"] not in ("sejem", "delavnica"))
    return {"ss": ss, "dd": dd, "mesano": mesano, "siva": siva,
            "sejem": sejem, "delavnica": delavnica, "nedol": nedol,
            "skupaj": len(items)}


def napolni_sejem_kapaciteta():
    """Kjer število Sejem v terminu doseže kapaciteto, dodeli Sejem vsem
    nedoločenim V TEG TERMINU. Vrne opis (termin -> št. dopolnjenih)."""
    cap = kapaciteta()
    if cap <= 0:
        return {}
    rezultat = {}
    with get_conn() as c:
        for tm in TERMIN_MAP:
            g, dc = tm["group"], DELKOL[tm["group"]]
            dv = GROUP_DVORANA[g]
            n_sejem = c.execute(f"SELECT COUNT(*) FROM odgovori WHERE {g}=? AND {dc}='sejem'", (dv,)).fetchone()[0]
            if n_sejem >= cap:
                # vsi nedoločeni (del='' ali None ali prazno) v tem terminu -> sejem
                ids = c.execute(
                    f"SELECT id FROM odgovori WHERE {g}=? AND ({dc} IS NULL OR {dc}='')",
                    (dv,)
                ).fetchall()
                for r in ids:
                    c.execute(f"UPDATE odgovori SET {dc}='sejem' WHERE id=?", (r["id"],))
                if ids:
                    rezultat[tm["termin"]] = len(ids)
    return rezultat
