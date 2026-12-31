CREATE TABLE IF NOT EXISTS sessions(
 sid TEXT PRIMARY KEY, touched INTEGER NOT NULL, last_order TEXT, pending TEXT,
 revision INTEGER NOT NULL DEFAULT 0, reset_key TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts(
 sid TEXT REFERENCES sessions ON DELETE CASCADE, account TEXT, tier TEXT, region TEXT,
 PRIMARY KEY(sid,account)
);
CREATE TABLE IF NOT EXISTS metrics(
 sid TEXT REFERENCES sessions ON DELETE CASCADE, mode TEXT,status TEXT,ms REAL,
 retries INTEGER,incoming INTEGER,outgoing INTEGER,usd REAL
);
CREATE INDEX IF NOT EXISTS session_metrics ON metrics(sid,ms);
CREATE TABLE IF NOT EXISTS orders(
 sid TEXT, id TEXT, account TEXT, item TEXT, paid INTEGER CHECK(paid>0),
 defect TEXT CHECK(defect IN ('unreported','reported','verified','rejected')),
 hold INTEGER, customer_notes TEXT,
 PRIMARY KEY(sid,id), FOREIGN KEY(sid,account) REFERENCES accounts ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS shipments(
 sid TEXT, id TEXT, status TEXT, delivered TEXT,
 PRIMARY KEY(sid,id), FOREIGN KEY(sid,id) REFERENCES orders ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS approvals(
 sid TEXT, id TEXT, token TEXT, action TEXT, amount INTEGER, snapshot TEXT,
 expires INTEGER, status TEXT, chaos INTEGER,
 PRIMARY KEY(sid,token), FOREIGN KEY(sid,id) REFERENCES orders ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS refunds(
 sid TEXT, id TEXT, amount INTEGER NOT NULL CHECK(amount>0), request_key TEXT NOT NULL,
 posted TEXT NOT NULL, PRIMARY KEY(sid,id), UNIQUE(sid,request_key),
 FOREIGN KEY(sid,id) REFERENCES orders ON DELETE CASCADE
);
