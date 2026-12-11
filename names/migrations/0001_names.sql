-- Who has which name. A server is its key; its name is the start of the key's id.
CREATE TABLE names (
  key_id TEXT PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  key TEXT NOT NULL,
  a TEXT,
  aaaa TEXT,
  a_record TEXT,
  aaaa_record TEXT,
  made INTEGER NOT NULL,
  changed INTEGER NOT NULL,
  made_from TEXT NOT NULL,
  taken_back INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX names_made_from ON names (made_from, made);

-- The TXT records Let's Encrypt asks for, while they're there.
CREATE TABLE challenges (
  record TEXT PRIMARY KEY,
  key_id TEXT NOT NULL,
  value TEXT NOT NULL,
  made INTEGER NOT NULL
);
CREATE INDEX challenges_key ON challenges (key_id);

-- Nonces seen, so a signed request can't be sent twice.
CREATE TABLE nonces (
  key_id TEXT NOT NULL,
  nonce TEXT NOT NULL,
  at INTEGER NOT NULL,
  PRIMARY KEY (key_id, nonce)
);
