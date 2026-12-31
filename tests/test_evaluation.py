"""Exercise the real CLI scoring path with no network or real credential."""
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import evaluate
from ops import db
from ops.provider import FALLBACK, route
from ops.retry import hints
from tests.test_routing import limit


class Evaluation(unittest.TestCase):
    def test_outage_never_counts_as_live(self):
        output = io.StringIO()
        with (
            patch.dict(os.environ, OPS_ENABLE_GEMINI="1", GEMINI_API_KEY=db.key()),
            patch("sys.argv", ["evaluate.py", "--live", "--rpm", "5"]),
            patch("time.sleep"),
            self.assertLogs("ops.routing", level="WARNING"),
            patch("ops.provider.urllib.request.urlopen", side_effect=OSError("offline")) as request,
            redirect_stdout(output),
        ):
            exit_code = evaluate.main()
        self.assertEqual(exit_code, 1)
        self.assertEqual(request.call_count, 20)
        self.assertIn("Strict 0/15 (0.0%) Functional 15/15 (100.0%)", output.getvalue())
        self.assertIn("Fallback recovery 15/15 (100.0%)", output.getvalue())
        self.assertIn("Valid classifications/attempts 0 / 20 Retries 0", output.getvalue())

    def test_longer_provider_delay_wins(self):
        for header, seconds, expected in [("2","7.5s",7.5), ("8","1s",8)]:
            with self.subTest(header=header), limit("PerMinute", seconds, header) as error:
                self.assertEqual(hints(error),
                                 ("HTTP 429 minute quota", expected))

    def test_daily_limit_blocks_later_calls(self):
        schedule = evaluate.Schedule(5)
        schedule.complete([{"step":"fallback","reason":"HTTP 429 daily quota"}])
        with self.assertRaisesRegex(RuntimeError, "Daily quota"):
            schedule.wait()

    def test_invalid_model_result_cannot_propose(self):
        invalid = {"intent":"refund","amount":888}
        payload = {"candidates":[{"content":{"parts":[{"text":json.dumps(invalid)}]}}]}
        with (
            patch.dict(os.environ, LLM_PROVIDER="gemini",OPS_ENABLE_GEMINI="1", GEMINI_API_KEY=db.key()),
            self.assertLogs("ops.routing", level="WARNING"),
            patch("ops.provider.urllib.request.urlopen",return_value=io.BytesIO(json.dumps(payload).encode())) as call,
        ):
            self.assertEqual(route("Check the shipment",None,"lookup"), ("lookup",FALLBACK))
            call.assert_called_once()
            schema = json.loads(call.call_args.args[0].data)["generationConfig"]["responseJsonSchema"]
            self.assertNotIn("refund",schema["properties"]["intent"]["enum"])
