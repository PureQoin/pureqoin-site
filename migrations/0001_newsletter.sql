-- Newsletter sign-ups. Only the address, the sign-up time and a random token
-- for the unsubscribe link are stored.
CREATE TABLE subscribers (
  email      TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  unsub      TEXT NOT NULL UNIQUE
);
-- The public counter reads one row instead of counting the table
-- (D1 bills rows read; COUNT(*) would read every row on every page view).
CREATE TABLE stats (
  k TEXT PRIMARY KEY,
  n INTEGER NOT NULL
);
INSERT INTO stats (k, n) VALUES ('subscribers', 0);
