"""Single origin, same-site demo sessions. No write endpoints for raw records."""
import os
import time
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field

from . import db
from .agent import Turn, respond
from .trace import observe
from .metrics import save, summary
import sqlite3
from .policy import DOCS
from .rules import Strict
from .tools import Execution, refund_executor


@asynccontextmanager
async def lifespan(app):
    db.initialize()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
COOKIE = "ops_session"


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method == "POST":
        if (request.headers.get("x-ops") != "desk" or
                request.headers.get("sec-fetch-site", "same-origin") != "same-origin" or
                request.headers.get("content-type", "").split(";")[0] != "application/json"):
            return JSONResponse({"detail":"Same-origin JSON required"}, 403)
        length = request.headers.get("content-length","")
        if not length.isdecimal() or len(length)>5 or int(length)>4096:
            return JSONResponse({"detail":"Invalid request size"}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
    return response


def session(request: Request):
    sid = request.cookies.get(COOKIE, "")
    with db.transaction() as conn:
        if not conn.execute("UPDATE sessions SET touched=? WHERE sid=?",
                            (int(time.time()),sid)).rowcount:
            raise HTTPException(409, "Session expired. Reload to start again.")
    return sid


@app.get("/health")
def health():
    with db.transaction(False) as conn:
        conn.execute("SELECT 1 FROM sessions LIMIT 1")
    return {"ok": True}


@app.get("/api/state")
def state(request: Request, response: Response):
    sid = request.cookies.get(COOKIE, "")
    with db.transaction() as conn:
        now = int(time.time())
        conn.execute("DELETE FROM sessions WHERE touched<?", (now-86400,))
        if not conn.execute("UPDATE sessions SET touched=? WHERE sid=?", (now,sid)).rowcount:
            sid = db.key()
            db.seed(conn, sid)
            response.set_cookie(COOKIE, sid, httponly=True, samesite="lax",
                                secure=os.getenv("SECURE_COOKIE")=="1")
        reset_key = conn.execute("SELECT reset_key FROM sessions WHERE sid=?", (sid,)).fetchone()[0]
        orders = conn.execute("""
            SELECT id,item,paid,account,tier,region,status,delivered,defect,amount AS refunded
            FROM orders JOIN accounts USING(sid,account) JOIN shipments USING(sid,id)
            LEFT JOIN refunds USING(sid,id) WHERE sid=? ORDER BY id""", (sid,))
        refunds = conn.execute("SELECT id,amount,posted FROM refunds WHERE sid=? ORDER BY rowid DESC", (sid,))
        return {"orders":[dict(r) for r in orders], "refunds":[dict(r) for r in refunds],
                "reset_key":reset_key, "policies":DOCS, "as_of":db.AS_OF,
                "metrics":summary(conn,sid)}


def measured(fn,request,command):
    sid = session(request)
    with db.transaction(False) as conn:
        generation = conn.execute("SELECT reset_key FROM sessions WHERE sid=?", (sid,)).fetchone()[0]
    result = observe(fn,sid,command)
    try:
        save(sid,generation,result["trace"])
    except sqlite3.Error:
        result["trace"]["metrics"] = "unavailable"
    return result


@app.post("/api/chat")
def chat(request: Request, turn: Turn):
    return measured(respond,request,turn)


@app.post("/api/confirm")
def confirm(request: Request, execution: Execution):
    return measured(refund_executor,request,execution)


class Reset(Strict):
    confirm: Literal["reset"]
    reset_key: str = Field(pattern=r"^[A-Za-z0-9_-]{43}$")


@app.post("/api/reset")
def reset(request: Request, command: Reset):
    sid = session(request)
    with db.transaction() as conn:
        if not conn.execute("DELETE FROM sessions WHERE sid=? AND reset_key=?", (sid,command.reset_key)).rowcount:
            raise HTTPException(409,"Reset already applied or session changed.")
        db.seed(conn,sid)
    return {"ok":True}


app.mount("/", StaticFiles(directory=db.ROOT/"web", html=True))
