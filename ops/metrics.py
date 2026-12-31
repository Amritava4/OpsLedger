"""Session measurements for completed chat and confirmation requests."""
from math import ceil
from . import db


def save(sid, generation, trace):
    steps = trace["steps"]
    retries = sum(s["step"]=="retry" for s in steps)
    usage = next((s for s in steps if s["step"]=="usage"),{})
    incoming, outgoing = usage.get("input"),usage.get("output")
    cost = None
    if (usage.get("priced") and incoming is not None and outgoing is not None
            and sum(s["step"]=="gemini" for s in steps)==1):
        cost = (incoming*0.30 + outgoing*2.50)/1_000_000
    trace["estimated_usd"] = cost
    with db.transaction() as conn:
        conn.execute("""INSERT INTO metrics SELECT sid,?,?,?,?,?,?,? FROM sessions
                        WHERE sid=? AND reset_key=?""",
                     (trace["mode"],trace["status"],trace["ms"],retries,incoming,outgoing,cost,sid,generation))


def summary(conn,sid):
    rows = conn.execute("SELECT * FROM metrics WHERE sid=? ORDER BY ms",(sid,)).fetchall()
    n = len(rows)
    failed = sum(r["status"] in ("rejected","escalated","error") for r in rows)
    def percentile(p):
        return rows[ceil(n*p)-1]["ms"] if n else None
    def known(key):
        values = [r[key] for r in rows if r[key] is not None]
        return sum(values) if values else None
    priced = sum(r["usd"] is not None for r in rows)
    return dict(requests=n,successful=n-failed,failed=failed,
                llm=sum(r["mode"]=="LLM Mode" for r in rows),
                fallback=sum(r["mode"]=="Deterministic Fallback Mode" for r in rows),
                confirmations=sum(r["mode"]=="Confirmed action" for r in rows),
                p50_ms=percentile(.5),p95_ms=percentile(.95),
                input_tokens=known("incoming"),output_tokens=known("outgoing"),
                priced_tickets=priced,mean_usd=known("usd")/priced if priced else None,
                retries=sum(r["retries"] for r in rows),
                escalations=sum(r["status"]=="escalated" for r in rows))
