"""Money is always integer INR paise. Only this module determines an offer."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .trace import timed, event
from .db import AS_OF
from .policy import DOCS, cite


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)


class Lookup(Strict):
    id: str = Field(pattern=r"^OL-10[0-9]{2}$")


class Order(Lookup):
    account: str
    tier: Literal["Enterprise", "Standard"]
    region: Literal["IN", "EU"]
    item: str
    paid: int = Field(gt=0)
    defect: Literal["unreported", "reported", "verified", "rejected"]
    hold: bool
    suspicious: bool
    status: Literal["packed", "delivered", "in transit", "cancelled"]
    delivered: str | None
    refunded: int | None


class Decision(Strict):
    reason: str
    amount: int = 0
    action: Literal["refund", "cancel+refund", "blocked"] = "blocked"


def money(n: int):
    return f"₹{n//100:,}.{n%100:02d}"


@timed
def eligibility_engine(order: Order, on: date = AS_OF) -> Decision:
    def block(reason, ref):
        return Decision(reason=f"{reason} {cite(ref)}")

    if order.suspicious:
        return block("Rejected instructions in the order notes. Escalate for manual review.", "Fraud §2")
    if order.refunded is not None:
        return block(f"Already refunded {money(order.refunded)}. No second refund.", "Payments §1")
    if order.hold:
        return block("Fraud hold. Escalate to the risk desk.", "Fraud §1")
    if order.defect == "reported":
        return block("Defect awaiting verification. Escalate for inspection.", "Returns §1")
    if order.status == "packed":
        return Decision(action="cancel+refund", amount=order.paid,
                        reason=f"Cancel shipment and refund {money(order.paid)}. {cite('Cancellation §1', 'Payments §1')}")
    if order.status != "delivered" or not order.delivered:
        return block("No automated shipment refund. Escalate for review.", "Shipping §1")

    age = (on - date.fromisoformat(order.delivered)).days
    enterprise = order.tier == "Enterprise"
    verified = order.defect == "verified"
    window, threshold = 30, 14
    refs = ["Refunds §1", "Refunds §2"]
    if order.region == "EU":
        threshold = 21
        refs.append("Regions §1")
    if enterprise:
        window = 45
        refs.append("Tiers §1")
        if on >= DOCS["Addendum §1"][0]:
            window = 50
            refs.append("Addendum §1")
    if verified:
        window = 60
        refs.append("Returns §1")
    elif order.defect == "rejected":
        refs.append("Returns §2")
    refs.append("Priority §2")
    evidence = cite(*refs)
    if age < 0 or age > window:
        return Decision(reason=f"Day {age} is outside the {window}-day window. {evidence}")
    fee = 0 if verified or enterprise or age <= threshold else (order.paid + 5) // 10
    total = order.paid - fee
    return Decision(action="refund", amount=total,
                    reason=f"Day {age} of {window}. Paid {money(order.paid)} less {money(fee)} restocking "
                           f"= {money(total)} refund. {evidence} {cite('Payments §1')}")
