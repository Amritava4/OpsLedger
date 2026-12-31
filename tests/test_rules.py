import unittest
from datetime import date, timedelta

from ops.db import AS_OF
from ops.policy import answer, search, UNKNOWN
from ops.rules import Order, eligibility_engine


def decide(age, on=AS_OF, **changes):
    data = dict(id="OL-1001", tier="Standard", region="IN", account="AC-201",
                paid=10005, hold=False, suspicious=False, status="delivered", item="Dock",
                delivered=(on-timedelta(days=age)).isoformat(), defect="unreported", refunded=None)
    return eligibility_engine(Order(**(data | changes)), on)


class Policies(unittest.TestCase):
    def test_date(self):
        before = date(2026, 9, 30)
        self.assertNotIn("Addendum §1", search("enterprise", before))
        self.assertFalse(decide(46, before, tier="Enterprise").amount)
        self.assertTrue(decide(50, date(2026, 10, 1), tier="Enterprise").amount)
        self.assertFalse(decide(51, tier="Enterprise").amount)
        self.assertIn("[Addendum §1]", answer("Enterprise refund window?"))

    def test_boundaries(self):
        for age, region, amount in [(14,"IN",10005),(15,"IN",9004),(21,"EU",10005),
                                    (22,"EU",9004),(30,"IN",9004),(31,"IN",0)]:
            self.assertEqual(decide(age, region=region).amount, amount)

    def test_defects(self):
        for defect, amount in [("reported",0), ("verified",10005), ("rejected",9004), ("unreported",9004)]:
            self.assertEqual(decide(20, defect=defect).amount, amount)
        self.assertTrue(decide(60, defect="verified").amount)
        self.assertFalse(decide(61, defect="verified").amount)
        self.assertFalse(decide(16, defect="verified", hold=True).amount)

    def test_unknown(self):
        self.assertEqual(answer("Shipping to Venus?"), UNKNOWN)
        self.assertIn("Warranty §1", answer("Warranty policy?"))
