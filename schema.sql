-- Shema za lokalno bazo odgovorov Kariernega sejma
-- Idempotentna: kot je ni, ustvari; ob uvozu se NIKOLI ne briše.
-- Za čisto bazo: python -c "import db; db.reset_db()"

CREATE TABLE IF NOT EXISTS odgovori (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    transakcija TEXT,                 -- 1KA transakcioni ID (za združevanje/zajem)
    ime         TEXT NOT NULL,
    t1          TEXT,
    t2          TEXT,
    t3          TEXT,
    t4          TEXT,
    t5          TEXT,
    n_skol      INTEGER DEFAULT 0,    -- število izbranih šolskih predstavitev
    ok          INTEGER DEFAULT 0,    -- točno 3 predstavitve + 2 dvorani
    -- Razpored za termine, kjer je učenec izbral Dvorana:
    --  del1..del5 = 'sejem' | 'delavnica' | NULL (še nedoločeno)
    del1        TEXT,
    del2        TEXT,
    del3        TEXT,
    del4        TEXT,
    del5        TEXT,
    uvozen_at   TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_odgovori_ime ON odgovori(ime);
CREATE INDEX IF NOT EXISTS idx_odgovori_ok  ON odgovori(ok);
CREATE INDEX IF NOT EXISTS idx_odgovori_t1  ON odgovori(t1);
CREATE INDEX IF NOT EXISTS idx_odgovori_t2  ON odgovori(t2);
CREATE INDEX IF NOT EXISTS idx_odgovori_t3  ON odgovori(t3);
CREATE INDEX IF NOT EXISTS idx_odgovori_t4  ON odgovori(t4);
CREATE INDEX IF NOT EXISTS idx_odgovori_t5  ON odgovori(t5);

CREATE TABLE IF NOT EXISTS meta (
    kljuc TEXT PRIMARY KEY,
    vrednost TEXT
);
INSERT INTO meta(kljuc,vrednost) VALUES ('zadnji_uvoz', datetime('now'))
  ON CONFLICT(kljuc) DO UPDATE SET vrednost=excluded.vrednost;