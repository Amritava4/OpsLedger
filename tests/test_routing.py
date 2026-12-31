import io
import json
import os
from unittest.mock import patch
from urllib.error import HTTPError
from evaluate import Schedule
from ops import db
from ops.agent import Turn, respond, classify
from ops.provider import route, Plan, FALLBACK, schema_for
from .test_db import Sandbox


def limit(quota, seconds="1s", header="1"):
    body = {"error":{"details":[{"violations":[{"quotaId":quota}]},{"retryDelay":seconds}]}}
    return HTTPError("test",429,"limit",{"Retry-After":header},io.BytesIO(json.dumps(body).encode()))


class Routing(Sandbox):
    def setUp(self):
        super().setUp()
        self.enterContext(patch.dict(os.environ,LLM_PROVIDER="gemini",OPS_ENABLE_GEMINI="1",GEMINI_API_KEY=db.key()))
        self.sleep = self.enterContext(patch("time.sleep"))
        self.model = self.enterContext(patch("ops.provider.gemini"))

    def test_minute(self):
        transient = self.enterContext(limit("RequestsPerMinute","3s","4"))
        self.model.side_effect = [transient,Plan(intent="lookup")]
        self.assertEqual(route("details",None,"lookup",5)[1],"LLM Mode")
        self.assertGreaterEqual(self.sleep.call_args.args[0],12)

    def test_exhausted(self):
        for exc in (limit("RequestsPerDay"),limit("RequestsPerMinute","80s"),ValueError()):
            if isinstance(exc, HTTPError):
                self.addCleanup(exc.close)
            self.model.reset_mock()
            self.model.side_effect = exc
            self.assertEqual(route("details",None,"lookup",5)[1],FALLBACK)
            self.model.assert_called_once()
        self.sleep.assert_not_called()

    def test_budget(self):
        self.model.side_effect = TimeoutError()
        with patch("ops.provider.time.monotonic",side_effect=[0,0,11.99]):
            self.assertEqual(route("details",None,"lookup")[1],FALLBACK)
        self.model.assert_called_once()

    def test_spacing(self):
        with patch("time.monotonic",return_value=12):
            pace = Schedule(5)
            pace.complete([])
            pace.wait()
            self.sleep.assert_called_with(12)

    def test_paraphrases(self):
        self.model.return_value = Plan(intent="refund")
        for message in ("Could you refund OL-1004?", "Would a sale item qualify for a return?",
                        "Check status of OL-1004", "How much would I get back for OL-1004?"):
            result = respond("a",Turn(message=message))
            self.assertIsNone(result["proposal"])
            self.assertEqual(result["mode"],FALLBACK)
        self.assertEqual(classify("please initiate my refund",None,False),"refund")
        self.assertNotIn("refund",schema_for("eligibility")["properties"]["intent"]["enum"])
        self.assertIn("refund",schema_for("refund")["properties"]["intent"]["enum"])
