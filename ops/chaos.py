"""Finite fault injection at the lookup boundary, before obtaining the write lock."""
from time import sleep
from .trace import timed, event
from . import db
from .tools import order_lookup
from .rules import Lookup


class Unavailable(Exception):
    status = 503


@timed
def fetch(sid, oid, chaos, attempt):
    if chaos and oid == "OL-1021" and attempt == 0:
        raise Unavailable()
    with db.transaction(False) as conn:
        return order_lookup(conn, sid, Lookup(id=oid))


def retry_lookup(sid, oid, chaos):
    for attempt in range(3):
        try:
            order = fetch(sid, oid, chaos, attempt)
            return order, "Temporary 503. Lookup recovered after retry.\n" if attempt else ""
        except Unavailable:
            if attempt == 2:
                raise
            event("retry",service="lookup",code=503,backoff_ms=50*2**attempt)
            sleep(0.05 * 2**attempt)
