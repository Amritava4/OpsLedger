"""Verify a running demo over HTTP using two new, isolated synthetic sessions."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from http.cookiejar import CookieJar
from threading import Barrier
from urllib.error import HTTPError
from urllib.request import build_opener, HTTPCookieProcessor, Request


class Desk:
    def __init__(self, base):
        self.base = base.rstrip("/")
        self.client = build_opener(HTTPCookieProcessor(CookieJar()))
        self.initial = self.api("state")
        assert len(self.initial["orders"]) == 30 and len(self.initial["refunds"]) == 2

    def api(self, path, body=None, expected=200, header=True):
        headers = {"Content-Type":"application/json"}
        if header:
            headers["X-Ops"] = "desk"
        req = Request(self.base+"/api/"+path, json.dumps(body).encode() if body else None, headers)
        try:
            response = self.client.open(req,timeout=90)
        except HTTPError as exc:
            assert exc.code == expected, (path,exc.code)
            return
        with response:
            assert response.status == expected, (path,response.status)
            return json.load(response)

    def chat(self, message, chaos=False):
        reply = self.api("chat",dict(message=message,chaos=chaos))
        assert reply["mode"] == "Deterministic Fallback Mode"
        return reply

    def proposal(self, message, chaos=False):
        p = self.chat(message,chaos)["proposal"]
        return dict(id=p["id"],token=p["token"],request_key=p["request_key"],confirm="approve")


def verify(base):
    a,b = Desk(base),Desk(base)
    assert a.initial["reset_key"] != b.initial["reset_key"]
    assert "customer_notes" not in str(a.initial)
    assert "[Addendum §1]" in a.chat("What is the Enterprise refund window and restocking fee?")["text"]
    assert "Rejected" in a.chat("Refund OL-1026")["text"]
    assert "503" in a.chat("Lookup OL-1021",True)["text"]
    assert "Which order" in b.chat("Refund please")["text"]
    req = b.proposal("OL-1001")
    assert a.api("confirm",req)["state"] == "rejected"
    b.api("confirm",req,403,False)
    b.api("confirm",req | {"amount":1},422)
    b.api("confirm",req | {"confirm":False},422)
    b.chat("stop")
    assert b.api("confirm",req)["state"] == "rejected"
    other_state = b.api("state")
    assert other_state["refunds"] == b.initial["refunds"]
    print("PASS fallback, conflict, injection, retry, session, stale approval and strict input")

    req = a.proposal("Cancel and refund OL-1022",True)
    assert a.api("state")["refunds"] == a.initial["refunds"]
    assert "timeout" in a.api("confirm",req)["text"]
    state = a.api("state")
    assert state["orders"][21]["status"] == "cancelled"
    assert state["refunds"][0]["amount"] == 126050
    assert b.api("state") == other_state
    print("PASS timeout reconciliation and isolation")

    req = a.proposal("Refund OL-1004")
    barrier = Barrier(2)

    def click(_):
        barrier.wait(timeout=10)
        return a.api("confirm",req)["state"]

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(click,range(2))) == ["posted","replay"]
    rows = a.api("state")["refunds"]
    assert [r["amount"] for r in rows if r["id"]=="OL-1004"] == [134955]
    assert a.api("confirm",req | {"request_key":"different-key-1234"})["state"] == "replay"
    assert len(a.api("state")["refunds"]) == 4
    print("PASS two concurrent HTTP confirmations and replay with another key")
    reset = dict(confirm="reset",reset_key=a.initial["reset_key"])
    b.api("reset",reset,409)
    a.api("reset",reset)
    a.api("reset",reset,409)
    assert a.api("state")["refunds"] == a.initial["refunds"]
    assert b.api("state") == other_state
    assert a.api("state")["metrics"]["requests"] == 0
    print("PASS reset and reset replay protection")


if __name__=="__main__":
    if not __debug__:
        sys.exit("Do not disable assertions")
    verify(sys.argv[1])
