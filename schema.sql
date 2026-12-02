-- Shema za lokalno bazo odgovorov Kariernega sejma
-- Odgovori se uvozijo iz 1KA izvoza (ali iz testnih podatkov).

DROP TABLE IF EXISTS odgovori;
DROP TABLE IF EXISTS transakcija;

CREATE TABLE odgovori (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    transakcija TEXT,                 -- 1KA transakcion ID (za združevanje/zajemu)
    ime         TEXT NOT NULL,
    -- po en stolpec na termin (5 terminov), shranjena VREDNOST (id odgovora)
    t1          TEXT,
    t2          TEXT,
    t3          TEXT,
    t4          TEXT,
    t5          TEXT,
    -- izpeljano: število izbranih šolskih predstavitev (0..5)
    n_skol      INTEGER DEFAULT 0,
    -- ali respondent "sledi pravilu" (točno 3 predstavitve + 2 dvorani)
    ok          INTEGER DEFAULT 0,
    uvozen_at   TEXT DEFAULT (datetime('now'))
);
CREATE INDEX idx_odgovori_ime   ON odgovori(ime);
CREATE INDEX idx_odgovori_ok    ON odgovori(ok);
CREATE INDEX idx_odgovori_t1    ON odgovori(t1);
CREATE INDEX idx_odgovori_t2    ON odgovori(t2);
CREATE INDEX idx_odgovori_t3    ON odgovori(t3);
CREATE INDEX idx_odgovori_t4    ON odgovori(t4);
CREATE INDEX idx_odgovori_t5    ON odgovori(t5);

-- Meta: kdaj je bila baza zadnjič požgana
CREATE TABLE IF NOT EXISTS meta (
    kljuc TEXT PRIMARY KEY,
    vrednost TEXT
);
INSERT INTO meta(kljuc,vrednost) VALUES ('zadnji_uvoz', datetime('now'))
  ON CONFLICT(kljuc) DO UPDATE SET vrednost=excluded.vrednost;