"""Smoke test: brisanje posamičnega anketiranca + iskanje učencev.

Uporablja TESTNO SQLite datoteko (SSNJA_DB) — nikoli ne dotakne prave
srednja_sola.db. Zagon:  .venv/bin/python -m pytest tests/ -v
"""
import os
import tempfile
from pathlib import Path

import pytest

# Usmeri bp 'db.DB' na TESTNO datoteko PRED importom main/db.
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["SSNJA_DB"] = _tmp.name


@pytest.fixture(scope="session", autouse=True)
def _cisti_testno_db():
    yield
    # odstrani testno SQLite datoteko ob koncu seje
    try:
        os.unlink(_tmp.name)
    except OSError:
        pass

import db  # noqa: E402
import main  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="module")
def client():
    db.reset_db()  # sveža shema na testni DB
    # trije anketiranci
    with db.get_conn() as c:
        for ime in ("Aljaž Horvat", "Darko Ferenc", "Ema Žagar"):
            c.execute("INSERT INTO odgovori(ime) VALUES(?)", (ime,))
    return TestClient(main.app)


def test_ucenci_stran_vsebuje_gumb_in_iskanje(client):
    r = client.get("/ucenci")
    assert r.status_code == 200
    html = r.text
    assert "del-one" in html            # gumb Izbriši
    assert "izbrisi_ucenca" in html     # target
    assert "ucenci-search" in html      # polje za iskanje


def test_izbrisi_ucenca_odstrani_samo_enega(client):
    # poiščemo id Aljaža
    with db.get_conn() as c:
        oid = c.execute("SELECT id FROM odgovori WHERE ime='Aljaž Horvat'").fetchone()["id"]
        before = c.execute("SELECT COUNT(*) n FROM odgovori").fetchone()["n"]
    assert before == 3

    r = client.post("/izbrisi_ucenca", data={"oid": oid, "next": "/ucenci"},
                    follow_redirects=False)
    assert r.status_code == 303
    assert r.headers["location"] == "/ucenci"

    with db.get_conn() as c:
        after = c.execute("SELECT COUNT(*) n FROM odgovori").fetchone()["n"]
        gone = c.execute("SELECT COUNT(*) n FROM odgovori WHERE id=?", (oid,)).fetchone()["n"]
        preostali = c.execute(
            "SELECT name FROM (SELECT 'Darko Ferenc' name UNION SELECT 'Ema Žagar') "
            "WHERE EXISTS (SELECT 1 FROM odgovori WHERE ime=name)"
        ).fetchall()
    assert after == 2                     # samo en odstranjen
    assert gone == 0                      # Aljaž ni več
    assert len(preostali) == 2            # Darko in Ema ostala


def test_izbrisi_ucenca_neznan_id(client):
    r = client.post("/izbrisi_ucenca", data={"oid": 99999, "next": "/ucenci"},
                    follow_redirects=False)
    assert r.status_code == 303


def test_deviacije_ima_gumb(client):
    r = client.get("/deviacije")
    assert r.status_code == 200
    assert "del-one" in r.text