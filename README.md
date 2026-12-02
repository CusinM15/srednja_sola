# Srednja šola — pregled odgovorov Kariernega sejma 2026

Lokalni FastAPI app za pregled in analizo odgovorov 1KA ankete
**»Osebni načrt učenca za Karierni sejem 2026«**. Podatke prebira iz izvožene
1KA ankete (CSV ali Excel), jih uvozi v lokalno SQLite bazo in prikaže:

- **Pregled po terminih** — tabela z vsemi 5 termini in številom anketirancev,
  ki so izbrali posamezno izbiro. Klik na številko odpre popup z imeni tistih,
  ki so izbrali ta termin/izbiro.
- **Niso upoštevali** — seznam anketirancev, ki so izbrali več ali manj kot
  3 predstavitve šol (odstopanja označena rdeče).

---

## ⚠️ Windows uporabnik (če si kloniral repo)

Naredi **git pull**, **namesti odvisnosti** in **zaženi** z eno skripto:

```powershell
# 1) najprej pridobi najnovejšo kodo
git pull origin main

# 2) en klik za vse: venv + odvisnosti + zagon
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Ali še lažje: **desni klik** na `start.ps1` → **Run with PowerShell**.
Skripta sama: `git pull` → ustvari `.venv` → `pip install -r requirements.txt` → požene app.

Po zagonu odpri v brskalniku: **http://127.0.0.1:8500/**

> Če PowerShell vrne napako o izvajanju skript (execution policy), zaženi enkrat:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`
> ali uporabi gornji ukaz z `-ExecutionPolicy Bypass`.

### Uvoz podatkov iz 1KA (xlsx ali csv) na Windowsu

1. V 1KA → **Podatki** → **Izvozi** → izberi **Excel (.xlsx)** (ali CSV) → shrani datoteko.
2. Uvoz z eno skripto:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\import.ps1 "C:\pot\do\izvoz.xlsx"
   ```
   (ali brez argumenta — skripta vas bo vprašala za pot.)
3. Znova odpri / refresh `http://127.0.0.1:8500/`.

Importer podpira **tako ID-je kot cele labele** iz 1KA izvoza in jih sam
preslika v bazo. Format 1KA izvoza mora imeti stolpec **»Ime in priimek«**
in po en stolpec na termin (v glavi prepoznavni po `14.00`, `14.35`, …).

---

## Zagon (Linux / macOS)

```bash
cd ~/forgejo/drugo/srednja_sola

# 1) virtualno okolje + odvisnosti (prvič)
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2) napolni demo podatke (za razvoj — preskoči, če uvažaš pravi izvoz)
python importer.py --seed

# 3) poženi
uvicorn main:app --host 127.0.0.1 --port 8500
```

## Uvoz podatkov iz 1KA (Linux/macOS)

```bash
pip install -r requirements.txt
python importer.py --xlsx ~/pot/do/izvoz.xlsx   # ali --csv
```

Nato znova odpri/refresh app. Baza se ustvari samodejno; ponovni uvoz vstavi
nove vrstice. Začni čisto bazo z `rm srednja_sola.db`, če želiš.

## Struktura

```
main.py          FastAPI app + API (/, /deviacije, /api/imeni, /uvoz/seed)
db.py            SQLite shema + terminski zemljevid (5 terminov × 4 opcije)
importer.py      uvoz iz 1KA xlsx/csv ali testnega JSON-a
schema.sql       tabela `odgovori`
requirements.txt odvisnosti (Python)
start.ps1        Windows: git pull + venv + install + zagon (en klik)
import.ps1       Windows: uvoz xlsx/csv izvoza
templates/       HTML strani (Jinja2)
static/          JS/CSS (popup imen)
```

## API (za lokalno aplikacijo upravljanja podatkov)

- `GET /` — tabela po terminih
- `GET /deviacije` — odstopanja (≠ 3 predstavitve)
- `GET /api/imeni?group=t1&value=14166362` — imena za dani termin + izbiro
- `POST /uvoz/seed` — razvojno: naloži demo podatke iz `/tmp/survey90.json`

Podatki v SQLite (`srednja_sola.db`) so izvzeti iz gita (`.gitignore`) zaradi
hranjenja podatkov o osebah.