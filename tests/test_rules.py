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
    def test_refund_payment_timing(self):
        for question in [
            "How long does a refund take?",
            "How many business days do refunds take?",
            "When will my refund arrive?",
            "When will I receive my refund?",
            "How soon can I expect my refund?",
            "What is the refund timeline?",
            "How long does it take to process a refund?",
            "What is the refund processing time?",
            "When will my refund be credited?",
            "How long does a posted refund take to reach my original payment method?",
        ]:
            with self.subTest(question=question):
                self.assertEqual(search(question), ["Payments §2"])
                self.assertIn("5–7 business days", answer(question))
        mixed = search("How long does a refund take and what is the restocking fee?")
        self.assertIn("Payments §2", mixed)
        self.assertIn("Refunds §2", mixed)

    def test_policy_duration_and_deadlines(self):
        for question in [
            "How long is the warranty valid for?",
            "What is the warranty duration?",
            "How many months does the product warranty last?",
        ]:
            with self.subTest(question=question):
                self.assertEqual(search(question), ["Warranty §1"])
                self.assertIn("12-month", answer(question))
        for question in [
            "How many days do I have to return a product?",
            "How long do I have to request a refund?",
            "When can I get a refund?",
            "How long is the refund window?",
        ]:
            with self.subTest(question=question):
                self.assertCountEqual(search(question), ["Refunds §1", "Refunds §2"])

    def test_timing_abstention(self):
        for question in [
            "How long does a crypto refund take?",
            "When will my refund arrive on a gift card?",
            "How long is the warranty valid for water damage?",
            "How many days do I have to return a custom product?",
            "When will my refund for OL-1001 arrive?",
            "How long does it take?",
        ]:
            with self.subTest(question=question):
                self.assertEqual(answer(question), UNKNOWN)
        self.assertFalse(search("How long does a refund take?", date(2025, 12, 31)))

    def test_conversational_policy_questions(self):
        for question, topic in [
            ("Hi, could you please explain your refund policy?", "refund policy"),
            ("I'd like to know how long I have to request a refund.", "refund"),
            ("How long does the warranty last?", "warranty"),
            ("Can you tell me what your warranty covers?", "warranty"),
            ("Could you clarify the refund window for Enterprise customers?", "Enterprise refund window"),
            ("I'm wondering how Enterprise refunds work.", "Enterprise refunds"),
            ("Are there any special refund rules for EU customers?", "EU refund rules"),
            ("Hello, what's your regional fee policy? Thanks!", "regional fee policy"),
        ]:
            with self.subTest(question=question):
                self.assertTrue(search(topic))
                self.assertCountEqual(search(question), search(topic))

    def test_conversational_unknowns(self):
        for question in [
            "Could you explain your refund policy for stolen phones?",
            "Does your warranty cover water damage?",
            "I'd like to know about Enterprise discounts.",
            "Are there any special refund rules for Brazil?",
            "Hi, could you please clarify your policy?",
            "Could you explain the refund for OL-1001?",
        ]:
            with self.subTest(question=question):
                self.assertEqual(answer(question), UNKNOWN)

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
