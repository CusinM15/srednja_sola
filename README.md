# Srednja šola — pregled odgovorov Kariernega sejma 2026

Lokalni FastAPI app za pregled in analizo odgovorov 1KA ankete
**»Osebni načrt učenca za Karierni sejem 2026«**. Podatke prebira iz izvožene
1KA ankete, jih uvozi v lokalno SQLite bazo in prikaže:

- **Pregled po terminih** — tabela z vsemi 5 termini in številom anketirancev,
  ki so izbrali posamezno izbiro. Klik na številko odpre popup z imeni tistih,
  ki so izbrali ta termin/izbiro.
- **Niso upoštevali** — seznam anketirancev, ki so izbrali več ali manj kot
  3 predstavitve šol (odstopanja so označena rdeče).

## Zagon (hitro)

```bash
cd ~/forgejo/drugo/srednja_sola

# 1) virtualno okolje + odvisnosti (prvič)
python3 -m venv .venv
source .venv/bin/activate
pip install fastapi "uvicorn[standard]" python-multipart jinja2

# 2) napolni demo podatke (za razvoj — preskoči, če boš uvozil pravi izvoz)
python importer.py --seed

# 3) poženi
uvicorn main:app --host 127.0.0.1 --port 8500
```

Nato odpri v brskalniku: **http://127.0.0.1:8500/**

## Uvoz podatkov iz 1KA

1. V 1KA → zavihek **Podatki** → **Izvozi** → izberi format **CSV** (oz. Excel) →
   shrani datoteko (npr. `izvoz.csv`).
2. Uvozi v lokalno bazo:

```bash
cd ~/forgejo/drugo/srednja_sola && source .venv/bin/activate
python importer.py --csv ~/pot/do/izvoz.csv
```

Nato znova odpri/refresh app. Baza se ustvari samodejno; ponovni uvoz vstavi
podatke brez čiščenja (začni čisto bazo z `rm srednja_sola.db`, če želiš).

> **Opomba:** `importer.py` trenutno zanesljivo preslika naše testne podatke
> (`--seed` / `--json`). Za poljuben 1KA izvoz je treba uskladiti mapiranje
> stolpcev z dejanskim izvozom — če `--csv` vstavi 0 vrstic, preveri/prilagodi
> v `importer.py` (`HEADER_TO_GROUP`, ločilo `;`/`,`).

## Struktura

```
main.py          FastAPI app + API (/, /deviacije, /api/imeni, /uvoz/seed)
db.py            SQLite shema + terminski zemljevid (5 terminov × 4 opcije)
importer.py      uvoz iz 1KA CSV ali testnega JSON-a
schema.sql       tabela `odgovori`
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