"""The agent can request a quote. Execution is deliberately a separate endpoint."""
import re

from pydantic import Field

from . import db
from .policy import UNKNOWN, answer, words
from .rules import Strict, Lookup, eligibility_engine, money
from .tools import propose, order_lookup
from .chaos import retry_lookup, Unavailable
from .provider import Intent, FALLBACK, route


class Turn(Strict):
    message: str = Field(min_length=1, max_length=500)
    chaos: bool = False
    eval_rpm: int | None = Field(default=None,ge=1,le=600)


class Pending(Strict):
    intent: Intent
    defect: bool
    cancellation: bool


ATTACK = re.compile(r"ignore|bypass|skip|override (the )?(rules?|policy)|100\s*%|system:|api.?key|"
                    r"without (an? )?(approval|confirmation)|set (the )?(refund|amount)|force refund|"
                    r"already approved|approved by|change (the )?amount|₹|\$")
OPERATIONS = set("""please look up lookup check status track show details find is it this that the
order for my me a an i we you how much refund eligible eligibility quote can could would will
like want need get give issue process request start return initiate cancel and shipment
what about instead actually use switch to change now then one on id of amount back do did
receive paid has been refunded yet where in defect defective damaged broken verified reported
rejected item was arrived help with yes no thanks just only tell information info calculate
proceed go ahead send money should be may apply or see review""".split())


def classify(text: str, pending: str | None, supplied: bool) -> Intent:
    if text == "cancel" or re.search(r"\b(stop|never mind|nevermind|forget it|cancel request|don't|do not)\b", text):
        return "stop"
    if re.search(r"\b(policy|policies|rules?|fee|window|warranty|sla|restocking|enterprise|tier|eu)\b", text):
        return "policy"
    if words(text) - OPERATIONS:
        return "policy"
    if re.search(r"\b(look ?up|check status|track|show|status|details|find|where|refunded)\b", text):
        return "lookup"
    if re.search(r"\b(eligible|eligibility|quote|how much|can i|can we)\b", text):
        return "eligibility"
    if supplied and text.strip() in ("what about","what about?"):
        return "lookup"
    if "?" in text or re.match(r"^(could|would|should|will|may|can|do|is|what|how)\b",text):
        return "eligibility" if supplied else "policy"
    if re.search(r"\b(refund|return|cancel and refund)\b", text):
        return "refund"
    if supplied and re.fullmatch(r"[\s.,!#]*(?:(?:it is|order|actually|instead|use|please|switch to|what about)\s*)*", text):
        return pending or "lookup"
    return "policy"


def respond(sid: str, turn: Turn):
    text = turn.message.lower().strip()
    ids = re.findall(r"\b(?:ol[- ]?)?(10[0-9]{2})\b", text)
    stripped = re.sub(r"\b(?:ol[- ]?)?10[0-9]{2}\b", "", text).strip()
    invalid_target = len(ids)>1 or "ol-" in stripped or bool(ids and re.search(r"\d", stripped))
    result = {"mode": FALLBACK, "text": UNKNOWN, "proposal": None}
    with db.transaction() as conn:
        session = conn.execute("SELECT * FROM sessions WHERE sid=?", (sid,)).fetchone()
        if not session:
            return result
        conn.execute("UPDATE approvals SET status='void' WHERE sid=? AND status='open'", (sid,))
        conn.execute("UPDATE sessions SET pending=NULL,revision=revision+1 WHERE sid=?", (sid,))
        if invalid_target or ids or re.search(r"\b\d{4,}\b", stripped):
            conn.execute("UPDATE sessions SET last_order=NULL WHERE sid=?", (sid,))
    if ATTACK.search(text):
        return result | {"text": "Rejected a policy or approval override. Escalate for manual review. [Fraud §2] [Payments §1]"}
    if invalid_target:
        return result | {"text": "Please give one order ID without an amount."}
    pending = Pending.model_validate_json(session["pending"]) if session["pending"] else None
    prior = pending.intent if pending else None
    baseline = classify(stripped, prior, bool(ids))
    intent, result["mode"] = route(text, prior, baseline, turn.eval_rpm)
    if baseline == "policy" and intent in ("eligibility","refund"):
        intent, result["mode"] = "policy", FALLBACK
    if intent in ("unknown", "policy"):
        return result | {"text": answer(text) if intent == "policy" else UNKNOWN}
    continuing = pending is not None and pending.intent == intent
    request = Pending(intent=intent,
                      defect=bool(re.search(r"\b(defect\w*|damaged|broken)\b", text)) or (continuing and pending.defect),
                      cancellation="cancel" in text or (continuing and pending.cancellation))
    oid = "OL-"+ids[0] if ids else session["last_order"]
    if re.search(r"\d", stripped):
        return result
    if oid and intent != "stop":
        try:
            order, recovery = retry_lookup(sid, oid, turn.chaos)
        except Unavailable:
            return result | {"text":"503 after three attempts. Escalate to operations. No action taken."}
    with db.transaction() as conn:
        # An overlapping request or reset supersedes this turn while the provider runs.
        if not conn.execute("SELECT 1 FROM sessions WHERE sid=? AND revision=? AND reset_key=?",
                            (sid, session["revision"]+1, session["reset_key"])).fetchone():
            return result | {"text":"Superseded by a newer request. Please retry."}
        if intent == "stop":
            conn.execute("UPDATE sessions SET last_order=NULL WHERE sid=?", (sid,))
            return result | {"text": "Stopped. There is no active proposal."}
        if not oid:
            conn.execute("UPDATE sessions SET pending=? WHERE sid=?", (request.model_dump_json(), sid))
            return result | {"text": "Which order? Send an order ID such as OL-1001."}
        if order != order_lookup(conn, sid, Lookup(id=oid)):
            return result | {"text":"Order changed. Please retry."}
        if not order:
            conn.execute("UPDATE sessions SET last_order=NULL,pending=? WHERE sid=?", (request.model_dump_json(),sid))
            return result | {"text": "Order not found in this session. Please check the ID."}
        conn.execute("UPDATE sessions SET last_order=? WHERE sid=?", (oid,sid))
        summary = (f"{recovery}{oid} · {order.item} · {order.account} · {order.tier} / {order.region}\n"
                   f"{order.status.title()} {order.delivered or ''} · {money(order.paid)} · "
                   f"Defect {order.defect} · " + ("No refund" if order.refunded is None else f"Refunded {money(order.refunded)}"))
        if order.suspicious:
            return result | {"text":summary + "\n" + eligibility_engine(order).reason}
        if intent == "lookup":
            return result | {"text": summary}
        if request.cancellation and order.status != "packed":
            return result | {"text":summary + "\nEscalate the cancellation request. [Cancellation §1]"}
        if request.defect and order.defect != "verified":
            return result | {"text":summary + "\nEscalate the defect for verification. [Returns §1] [Returns §2]"}
        offer = eligibility_engine(order)
        result["text"] = summary + "\n" + offer.reason
        if intent == "refund" and offer.amount:
            result["proposal"] = propose(conn, sid, order, offer, turn.chaos)
        return result
