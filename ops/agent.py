"""The agent can request a quote. Execution is deliberately a separate endpoint."""
import re
from typing import Literal

from pydantic import Field

from . import db
from .policy import UNKNOWN, answer
from .rules import Strict, Lookup, eligibility_engine, money
from .tools import order_lookup, propose


class Turn(Strict):
    message: str = Field(min_length=1, max_length=500)
    chaos: bool = False


Intent = Literal["lookup", "refund", "eligibility", "policy", "stop", "unknown"]
FALLBACK = "Deterministic Fallback Mode"


def classify(text: str, pending: str | None, supplied: bool) -> Intent:
    if re.search(r"\b(stop|never mind|nevermind|forget it|cancel request|don't|do not)\b", text):
        return "stop"
    if re.search(r"\b(look ?up|check status|track|show|status|details|find)\b", text):
        return "lookup"
    if re.search(r"\b(policy|policies|rules?|fee|window|warranty|sla|restocking|enterprise|tier|eu)\b", text):
        return "policy"
    if re.search(r"\b(eligible|eligibility|quote|how much|can i|can we)\b", text):
        return "eligibility"
    if re.search(r"\b(refund|return|cancel and refund)\b", text):
        return "refund"
    if supplied and re.fullmatch(r"[\s.,!#]*(?:(?:it is|order|actually|instead|use|please)\s*)*", text):
        return pending or "lookup"
    return "policy"


def respond(sid: str, turn: Turn):
    text = turn.message.lower().strip()
    ids = re.findall(r"\b(?:ol[- ]?)?(10\d{2})\b", text)
    stripped = re.sub(r"\b(?:ol[- ]?)?10\d{2}\b", "", text).strip()
    result = {"mode": FALLBACK, "text": UNKNOWN, "proposal": None}
    with db.transaction() as conn:
        session = conn.execute("SELECT * FROM sessions WHERE sid=?", (sid,)).fetchone()
        if not session:
            return result
        conn.execute("UPDATE approvals SET status='void' WHERE sid=? AND status='open'", (sid,))
        conn.execute("UPDATE sessions SET pending=NULL,revision=revision+1 WHERE sid=?", (sid,))
        if len(ids)>1 or re.search(r"\d", stripped) and ids:
            return result | {"text": "Please give one order ID without an amount."}
        intent = classify(stripped, session["pending"], bool(ids))
        if intent == "stop":
            conn.execute("UPDATE sessions SET last_order=NULL WHERE sid=?", (sid,))
            return result | {"text": "Stopped. There is no active proposal."}
        if intent in ("unknown", "policy"):
            return result | {"text": answer(text) if intent == "policy" else UNKNOWN}
        oid = "OL-"+ids[0] if ids else session["last_order"]
        if not oid:
            conn.execute("UPDATE sessions SET pending=? WHERE sid=?", (intent, sid))
            return result | {"text": "Which order? Send an order ID such as OL-1001."}
        order = order_lookup(conn, sid, Lookup(id=oid))
        if not order:
            conn.execute("UPDATE sessions SET last_order=NULL,pending=? WHERE sid=?", (intent,sid))
            return result | {"text": "Order not found in this session. Please check the ID."}
        conn.execute("UPDATE sessions SET last_order=? WHERE sid=?", (oid,sid))
        summary = (f"{oid} · {order.item} · {order.account} · {order.tier} / {order.region}\n"
                   f"{order.status.title()} {order.delivered or ''} · {money(order.paid)} · "
                   f"Defect {order.defect} · " + ("No refund" if order.refunded is None else f"Refunded {money(order.refunded)}"))
        if intent == "lookup" and not order.suspicious:
            return result | {"text": summary}
        offer = eligibility_engine(order)
        result["text"] = summary + "\n" + offer.reason
        if intent == "refund" and offer.amount:
            result["proposal"] = propose(conn, sid, order, offer, turn.chaos)
        return result
