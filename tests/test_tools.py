from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from pydantic import ValidationError

from ops import db
from ops.agent import Turn, respond
from ops.tools import Execution, refund_executor
from .test_db import Sandbox


def quote(message="Refund OL-1001", chaos=False, sid="a"):
    proposed = respond(sid, Turn(message=message, chaos=chaos))["proposal"].copy()
    proposed.pop("action")
    proposed.pop("amount")
    return Execution(**proposed, confirm="approve")


class Transactions(Sandbox):
    def test_pending_qualifiers(self):
        for message, expected in (("Refund my broken item", "verification"),
                                  ("Cancel and refund", "cancellation")):
            respond("a", Turn(message="stop"))
            self.assertIn("Which order", respond("a", Turn(message=message))["text"])
            reply = respond("a", Turn(message="OL-1001"))
            self.assertIsNone(reply["proposal"], "Unsafe proposal for an incomplete qualified request")
            self.assertIn(expected, reply["text"])

    def test_wrong_order_does_not_retarget(self):
        respond("a", Turn(message="Lookup OL-1001"))
        respond("a", Turn(message="Refund OL-9999"))
        self.assertIsNone(respond("a", Turn(message="Refund it"))["proposal"],
                          "Malformed order silently retained the earlier target")

    def test_memory(self):
        self.assertIn("Which order", respond("a", Turn(message="Refund please"))["text"])
        req = quote("OL-1001")
        self.assertIn("Dock", respond("a", Turn(message="look up OL-1002"))["text"].title())
        self.assertEqual(refund_executor("a", req).state, "rejected")
        self.assertEqual(quote("Refund it").id, "OL-1002")

    def test_isolation_and_snapshot(self):
        req = quote()
        self.assertEqual(refund_executor("b", req).state, "rejected")
        self.assertEqual(refund_executor("a", req.model_copy(update={"id":"OL-1002"})).state, "rejected")
        with db.transaction() as conn:
            conn.execute("UPDATE orders SET paid=999 WHERE sid='a' AND id='OL-1001'")
        self.assertEqual(refund_executor("a", req).state, "rejected")
        with self.assertRaises(ValidationError):
            Execution(**req.model_dump(), amount=1)

    def test_expiry(self):
        req = quote()
        with db.transaction() as conn:
            conn.execute("UPDATE approvals SET expires=0")
        self.assertEqual(refund_executor("a", req).state, "rejected")

    def test_race(self):
        req = quote()
        gate = Barrier(8)

        def run(i):
            gate.wait(timeout=5)
            return refund_executor("a", req if i%2 else req.model_copy(update={"request_key":db.key()})).state

        with ThreadPoolExecutor(8) as pool:
            states = list(pool.map(run, range(8)))
        self.assertEqual(states.count("posted"), 1)
        self.assertEqual(states.count("replay"), 7)
        with db.transaction(False) as conn:
            rows = conn.execute("SELECT sid,amount FROM refunds WHERE id='OL-1001'").fetchall()
            self.assertEqual([tuple(row) for row in rows], [("a",224999)])
        self.assertIsNone(respond("a", Turn(message="Refund OL-1001"))["proposal"])
