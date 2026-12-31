import json
from ops.agent import respond,Turn
from ops.tools import Execution,refund_executor
from ops.trace import observe
from .test_db import Sandbox


class Trace(Sandbox):
    def test_policy_quotes_vs_actual_escalations(self):
        from ops import db, metrics
        with db.transaction(False) as conn:
            key = conn.execute("SELECT reset_key FROM sessions WHERE sid='a'").fetchone()[0]
        for question, expected in [
            ("How long does the warranty last?", "answered"),
            ("How long does shipping take?", "answered"),
            ("What is the fraud hold policy?", "answered"),
            ("Does my warranty cover theft?", "escalated"),
            ("Refund OL-1017", "escalated"),
            ("Refund OL-1026", "escalated"),
        ]:
            with self.subTest(question=question):
                reply = observe(respond, "a", Turn(message=question))
                self.assertIn("Escalate", reply["text"])
                self.assertIsNone(reply["proposal"])
                metrics.save("a", key, reply["trace"])
                self.assertEqual(reply["trace"]["status"], expected)
        with db.transaction(False) as conn:
            data = metrics.summary(conn, "a")
        self.assertEqual(data["successful"], 3)
        self.assertEqual(data["failed"], 3)
        self.assertEqual(data["escalations"], 3)

    def test_cost(self):
        from ops import db,metrics
        with db.transaction(False) as conn:
            key = conn.execute("SELECT reset_key FROM sessions WHERE sid='a'").fetchone()[0]
        trace = dict(mode="LLM Mode",status="answered",ms=7,steps=[
            dict(step="usage",input=100,output=10,priced=True),dict(step="gemini")])
        metrics.save("a",key,trace)
        self.assertAlmostEqual(trace["estimated_usd"],0.000055)
        trace["steps"].append(dict(step="gemini"))
        metrics.save("a",key,trace)
        self.assertIsNone(trace["estimated_usd"])

    def test_metrics(self):
        from ops import db,metrics
        with db.transaction(False) as conn:
            key = conn.execute("SELECT reset_key FROM sessions WHERE sid='a'").fetchone()[0]
        trace = observe(respond,"a",Turn(message="Lookup OL-1021",chaos=True))["trace"]
        metrics.save("a",key,trace)
        with db.transaction(False) as conn:
            data = metrics.summary(conn,"a")
            self.assertEqual(data["retries"],1)
            self.assertEqual(data["p95_ms"],trace["ms"])
            self.assertIsNone(data["input_tokens"])
            self.assertEqual(metrics.summary(conn,"b")["requests"],0)

    def test_events(self):
        answer = observe(respond,"a",Turn(message="Enterprise refund policy"))
        self.assertIn("Addendum §1",answer["trace"]["steps"][1]["scores"])
        result = observe(respond,"a",Turn(message="Refund OL-1022",chaos=True))
        p = result["proposal"]
        req = Execution(id=p["id"],token=p["token"],request_key=p["request_key"],confirm="approve")
        receipt = observe(refund_executor,"a",req)
        self.assertEqual(receipt["trace"]["status"],"posted")
        safe = json.dumps([result["trace"],receipt["trace"]])
        for key in (req.token,req.request_key,"Refund OL-1022"):
            self.assertNotIn(key,safe)
        for key in ("timeout reconciliation","order_lookup","eligibility_engine","refund_executor"):
            self.assertIn(key,safe)
