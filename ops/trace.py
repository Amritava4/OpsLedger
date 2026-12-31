"""Per-request instrumentation. Record explicit operational fields only."""
from contextvars import ContextVar
from functools import wraps
from time import perf_counter
from uuid import uuid4

active = ContextVar("active", default=None)


def event(name, **fields):
    trace = active.get()
    if trace is not None:
        trace["steps"].append({"step": name, **fields})


def timed(function):
    @wraps(function)
    def call(*args, **kwargs):
        if active.get() is None:
            return function(*args, **kwargs)
        start = perf_counter()
        name = function.__name__
        args_view = {}
        for value in args:
            if hasattr(value, "id") and isinstance(value.id, str):
                args_view["order"] = value.id
        if name == "fetch":
            args_view = {"order":args[1], "attempt":args[3]+1}
        if name == "eligibility_engine":
            args_view.update(tier=args[0].tier, defect=args[0].defect, paid_paise=args[0].paid)
        outcome = "error"
        try:
            result = function(*args, **kwargs)
            outcome = "ok"
            if name == "order_lookup":
                outcome = "found" if result else "missing"
            elif name == "eligibility_engine":
                outcome = {"action":result.action,"paise":result.amount}
            elif name in ("refund_executor","reconcile"):
                outcome = result.state
            elif name == "post":
                outcome = result if isinstance(result,str) else result.state
            elif name == "route":
                outcome = result[0]
            elif name == "propose":
                outcome = "pending approval"
            elif name == "search":
                outcome = len(result)
            return result
        except Exception as exc:
            outcome = type(exc).__name__
            raise
        finally:
            event(name,args=args_view,outcome=outcome,ms=round((perf_counter()-start)*1000,3))
    return call


def observe(fn, sid, command):
    start = perf_counter()
    trace = {"request":uuid4().hex, "steps":[]}
    token = active.set(trace)
    try:
        result = fn(sid,command)
        if not isinstance(result,dict):
            result = result.model_dump()
        status = result.get("state","answered")
        # A policy quote can describe escalation without escalating this ticket.
        sections = next((step["outcome"] for step in trace["steps"] if step["step"] == "search"), None)
        if result.get("proposal"):
            status = "pending"
        elif sections is not None:
            status = "answered" if sections else "escalated"
        elif "escalate" in result["text"].lower():
            status = "escalated"
        trace.update(mode=result.get("mode","Confirmed action"),status=status,
                     approval="pending" if result.get("proposal") else result.get("state","none"),
                     ms=round((perf_counter()-start)*1000,3))
        return result | {"trace":trace}
    finally:
        active.reset(token)
