import os
import tempfile
import unittest
from unittest.mock import patch

from ops import db


class Sandbox(unittest.TestCase):
    def setUp(self):
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"OPS_DB": tmp+"/test.db", "LLM_PROVIDER": "off"}))
        db.initialize()
        with db.transaction() as conn:
            for sid in ("a", "b"):
                db.seed(conn, sid)


class Data(Sandbox):
    def test_seed(self):
        with db.transaction(False) as conn:
            for table, n in zip(("orders", "accounts", "shipments", "refunds"), (30, 30, 30, 2)):
                self.assertEqual(conn.execute(f"SELECT count(*) FROM {table} WHERE sid='a'").fetchone()[0], n)
            self.assertEqual(conn.execute("PRAGMA foreign_key_check").fetchall(), [])
            self.assertEqual(conn.execute("SELECT count(distinct defect) FROM orders").fetchone()[0], 4)
            self.assertGreaterEqual(len(list((db.ROOT/"policies").glob("*.md"))), 10)
