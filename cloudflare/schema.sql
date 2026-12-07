-- Shadowverse: Worlds Beyond Online (Cloudflare D1 Schema + Migrated Data from xuangallery.me)

CREATE TABLE IF NOT EXISTS saved_decks (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  craft TEXT NOT NULL,
  format TEXT NOT NULL,
  cards_json TEXT NOT NULL,
  cover_card_id INTEGER,
  short_code TEXT NOT NULL,
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS pvp_lobbies (
  pin TEXT PRIMARY KEY,
  status TEXT NOT NULL,
  created_at REAL NOT NULL,
  host_token TEXT NOT NULL,
  host_deck_id TEXT NOT NULL,
  host_deck_inline TEXT,
  host_cosmetics TEXT,
  room_id TEXT,
  guest_token TEXT
);

-- Migrated user custom deck from xuangallery.me (Stellar cPanel)
INSERT OR REPLACE INTO saved_decks (
  id, name, craft, format, cards_json, cover_card_id, short_code, created_at, updated_at
) VALUES (
  'usr_8baa0c7a66',
  '导入牌组 (皇家护卫) 改',
  'SWORD',
  'rotation',
  '[10021110,10021110,10021110,10722310,10722310,10722310,10624120,10624120,10624120,10823310,10823310,10921110,10921110,10921110,10523310,10523310,10523310,10721110,10721110,10922110,10922110,10922110,11024120,11024120,11024120,10923310,10923310,10923310,10524120,10524120,10524120,10923110,10923110,10923110,10924110,10924110,10924110,10824120,10824120,10824120]',
  10824120,
  'BCCT',
  1796613574.3060455,
  1796613582.6295516
);
