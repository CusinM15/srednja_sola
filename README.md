# Srednja šola — pregled odgovorov Kariernega sejma 2026

Lokalni FastAPI app za pregled in analizo odgovorov 1KA ankete
**»Osebni načrt učenca za Karierni sejem 2026«**. Podatke prebira iz izvožene
1KA ankete (CSV ali Excel), jih uvozi v lokalno SQLite bazo in prikaže:

- **Pregled po terminih** (`/`) — tabela z vsemi 5 termini in številom anketirancev,
  ki so izbrali posamezno izbiro. Klik na številko odpre popup z imeni. Ob vsaki
  izbiri je link **PDF** za prenos seznama imen tega termina/izbire.
- **Niso upoštevali** (`/deviacije`) — anketiranci z več ali manj kot 3 predstavitvami.
- **Učenci** (`/ucenci`) — vsi anketiranci; za vsakega spremeniš izbiro v kateremkoli
  terminu (shrani v bazo), preneseš **PDF za tiskanje** per učenec, **brišeš posamičnega
  anketiranca** (gumb »Izbriši« ob vsakem) in **iščeš po imenu** (polje za iskanje na vrhu,
  živo filtrira).
- **Uvozi podatke** (`/uvoz`) — izberi xlsx izvoz 1KA in uvozi neposredno v app (gumb v meniju).
- **Razpored** (`/razpored`) — 5 podstrani (po terminih): za vsak termin seznam
  anketirancev z izbiro Dvorana + 2 stolpca **(Sejem / Delavnica)**. Radio klik nič ne pošlje;
  na dnu gumb **»Shrani izbiro«** shrani vse naenkrat. Levo spodaj je sticky plošča s števci (Sejem / Delavnica / Nedoločeni), vedno vidna tudi ob scrollu.
  V PDF-ju se pri teh terminih prikaže »Sejem« oz. »Delavnica«.

---

## ⚠️ Windows uporabnik (če si kloniral repo)

Naredi **git pull**, **namesti odvisnosti** in **zaženi** z eno skripto:

```powershell
# 1) najprej pridobi najnovejšo kodo
git pull origin main

# 2) en klik za vse: venv + odvisnosti + zagon
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Ali: **desni klik** na `start.ps1` → **Run with PowerShell**. Skripta sama:
`git pull` → `.venv` → `pip install -r requirements.txt` → požene app.

Po zagonu odpri: **http://127.0.0.1:8500/**

> Če PowerShell vrne napako o execution policy, zaženi enkrat:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

### Uvoz podatkov iz 1KA (xlsx ali csv) na Windowsu

1. V 1KA → **Podatki** → **Izvozi** → **Excel (.xlsx)** (ali CSV) → shrani datoteko.
2. Uvoz z eno skripto:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\import.ps1 "C:\pot\do\izvoz.xlsx"
   ```
   (ali brez argumenta — skripta vpraša za pot.)
3. Refresh `http://127.0.0.1:8500/`.

Importer podpira **ID-je, pozicijske indekse (1–4 / A–D) in cele labele** iz
1KA izvoza ter jih preslika sam. Stolpec za ime (= »Ime in priimek«) in po en
stolpec na termin (v glavi prepoznavni po `14.00`, `14.35`, …).

---

## Testi (smoke)

Upravljajo s TESTNO SQLite bazo (`SSNJA_DB` → temp datoteka), prave
`srednja_sola.db` se ne dotaknejo:

```bash
.venv/bin/python -m pytest tests/ -v
```

Testi krijejo: stran /ucenci vsebuje gumb za brisanje + polje za iskanje,
`POST /izbrisi_ucenca` odstrani le enega anketiranca (ostali ostanejo),
neznan id -> 303, /deviacije vsebuje gumb.

## Zagon (Linux / macOS)

```bash
cd ~/forgejo/opensource/srednja_sola
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python importer.py --seed        # demo podatki (preskoči za pravi uvoz)
uvicorn main:app --host 127.0.0.1 --port 8500
```

## Uvoz podatkov iz 1KA (Linux/macOS)

```bash
python importer.py --xlsx ~/pot/do/izvoz.xlsx   # ali --csv
```
Baza se ustvari samodejno; uvoz je aditiven. Za čist začetek:
`rm srednja_sola.db` (ali `python -c "import db; db.reset_db()"`).

## Struktura

```
main.py          FastAPI app + API + PDF endpointi
db.py            SQLite shema + funkcije (branje, posodobitev, imena)
importer.py      uvoz iz 1KA xlsx/csv ali testnega JSON-a
pdf_gen.py       PDF z reportlab (per učenec, per termin)
schema.sql       tabela `odgovori`
requirements.txt odvisnosti (fastapi, uvicorn, jinja2, openpyxl, reportlab)
start.ps1        Windows: pull + venv + install + zagon (en klik)
import.ps1       Windows: uvoz xlsx/csv izvoza
templates/       HTML strani (index, deviacije, ucenci) — Jinja2
static/          JS/CSS (popup, stil)
```

## Stranit & PDF

- `GET /` — tabela po terminih + popup imen
- `GET /deviacije` — odstopanja (≠ 3 predstavitve)
- `GET /ucenci` — urejanje izbir per učenec (shrani: `POST /spremeni`)
- `GET /pdf/ucenec/{id}` — PDF za tiskanje per učenec (iz SQLite)
- `GET /pdf/termin?group=t1&value=14166362` — PDF z IMENI te izbire (iz SQLite)
- `GET /api/imeni?group=t1&value=14166362` — imena te izbire (JSON)
- `GET /razpored` — 5 podstrani sejem/delavnica po terminih
- `POST /spremeni_del` — nastavi sejem/delavnica za učenca v terminu
- `POST /spremeni` — shrani izbiro za učenca (iz /ucenci ali /deviacije)
- `POST /izbrisi_ucenca` — izbriše enega anketiranca (odgovor) po id (gumb »Izbriši«)
- `POST /izbrisi` — izbriše vse uporabnike (odgovore)
- `GET /uvoz` — stran za uvoz xlsx; `POST /uvoz` — sprejme xlsx in uvozi
- `POST /uvoz/seed` — razvojno: naloži demo podatke
- `GET /ucenci` — vsebuje polje za iskanje po imenu (client-side) + gumb Izbriši ob vsaki kartici

Vsi PDF-ji se gradijo **iz SQLite** (nič se ne ugiba) in se sinhronizirajo
s podatki, ko spremeniš izbiro.

Podatki v SQLite (`srednja_sola.db`), uvozi (`*.xlsx`, `*.csv`) in generirani
(`*.pdf`) so **izvzeti iz gita** (`.gitignore`) zaradi hranjenja osebnih podatkov.