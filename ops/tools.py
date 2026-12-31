"""Only refund_executor can post a refund. No financial fields come from the client."""
import sqlite3
import time
from typing import Literal

from pydantic import Field

from .trace import timed, event
from . import db
from .rules import Decision, Lookup, Order, Strict, eligibility_engine, money
from .policy import cite


class Execution(Lookup):
    token: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")
    request_key: str = Field(pattern=r"^[A-Za-z0-9_-]{16,64}$")
    confirm: Literal["approve"]


class Receipt(Strict):
    state: Literal["posted", "replay", "rejected", "escalated"]
    text: str
    rows: int = 0


@timed
def order_lookup(conn: sqlite3.Connection, sid: str, request: Lookup) -> Order | None:
    row = conn.execute("""
        SELECT o.id,o.account,o.item,o.paid,o.hold,o.defect,a.tier,a.region,s.status,s.delivered,
               r.amount AS refunded, length(trim(o.customer_notes))>0 AS suspicious
        FROM orders o JOIN accounts a USING(sid,account) JOIN shipments s USING(sid,id)
        LEFT JOIN refunds r USING(sid,id) WHERE o.sid=? AND o.id=?
        """, (sid, request.id)).fetchone()
    if row is None:
        return None
    return Order(**(dict(row) | {"hold": bool(row["hold"]), "suspicious": bool(row["suspicious"])}))


@timed
def propose(conn, sid: str, order: Order, offer: Decision, chaos: bool):
    token = db.key()
    conn.execute("INSERT INTO approvals VALUES(?,?,?,?,?,?,?,'open',?)",
                 (sid, order.id, token, offer.action, offer.amount, order.model_dump_json(),
                  int(time.time())+300, chaos))
    return dict(token=token, id=order.id, request_key=db.key(), action=offer.action, amount=offer.amount)


def reject():
    return Receipt(state="rejected", text="Invalid, expired or changed proposal. Request a fresh quote.")


@timed
def post(sid: str, req: Execution):
    with db.transaction() as conn:
        approval = conn.execute("SELECT * FROM approvals WHERE sid=? AND id=? AND token=?",
                                (sid, req.id, req.token)).fetchone()
        if not approval:
            return reject()
        if approval["status"] == "posted":
            return "replay"
        if approval["status"] != "open" or approval["expires"] <= time.time():
            return reject()

        order = order_lookup(conn, sid, Lookup(id=req.id))
        if not order or order.model_dump_json() != approval["snapshot"]:
            return reject()
        offer = eligibility_engine(order)
        if not offer.amount or (offer.action, offer.amount) != (approval["action"], approval["amount"]):
            return reject()
        if conn.execute("SELECT 1 FROM refunds WHERE sid=? AND request_key=?",
                        (sid, req.request_key)).fetchone():
            return reject()
        if offer.action == "cancel+refund":
            conn.execute("UPDATE shipments SET status='cancelled' WHERE sid=? AND id=?", (sid, req.id))
        conn.execute("INSERT INTO refunds VALUES(?,?,?,?,?)",
                     (sid, req.id, offer.amount, req.request_key, db.AS_OF.isoformat()))
        conn.execute("UPDATE approvals SET status='posted' WHERE sid=? AND token=?", (sid, req.token))
    # The fault is loss of the acknowledgement AFTER both writes committed.
    if approval["chaos"] and req.id == "OL-1022":
        raise TimeoutError("refund acknowledgement lost")
    return "posted"


@timed
def reconcile(sid: str, req: Execution, state: str) -> Receipt:
    with db.transaction(False) as conn:
        row = conn.execute("""
            SELECT a.action,r.amount,s.status FROM approvals a
            JOIN refunds r USING(sid,id) JOIN shipments s USING(sid,id)
            WHERE a.sid=? AND a.id=? AND a.token=? AND a.status='posted' AND a.amount=r.amount
            """, (sid, req.id, req.token)).fetchone()
        if not row or (row["action"] == "cancel+refund" and row["status"] != "cancelled"):
            return Receipt(state="escalated", text="Unresolved shipment or refund. Escalate for reconciliation before retrying.")
        prefix = "Shipment cancelled. [Cancellation §1] " if row["action"] == "cancel+refund" else ""
        label = "Already posted" if state == "replay" else "Refund posted"
        return Receipt(state=state, rows=1, text=f"{prefix}{label} for {req.id} · {money(row['amount'])}. {cite('Payments §1')}")


@timed
def refund_executor(sid: str, req: Execution) -> Receipt:
    try:
        try:
            state = post(sid, req)
        except TimeoutError:
            receipt = reconcile(sid, req, "posted")
            event("timeout reconciliation",outcome=receipt.state)
            return receipt.model_copy(update={"text": "Refund timeout. Checked the ledger. " + receipt.text})
        if isinstance(state, Receipt):
            return state
        return reconcile(sid, req, state)
    except sqlite3.Error:
        return Receipt(state="escalated", text="Cannot verify shipment and refund. Escalate before retrying.")
