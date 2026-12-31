"""Bounded retry decisions for classification only. Never log provider bodies."""
import json
import random
import re
import time
from email.utils import parsedate_to_datetime
from urllib.error import HTTPError


def hints(exc):
    """Return a safe category and minimum wait, in seconds."""
    if not isinstance(exc, HTTPError):
        if isinstance(exc, TimeoutError) or isinstance(getattr(exc,"reason",None),TimeoutError):
            return "timeout", 0
        return type(exc).__name__, None
    code = exc.code
    if code not in (429,502,503,504):
        return f"HTTP {code}", None
    delay = 0
    header = (exc.headers or {}).get("Retry-After")
    if header:
        try:
            delay = max(0, float(header))
        except ValueError:
            try:
                delay = max(0, parsedate_to_datetime(header).timestamp()-time.time())
            except (ValueError, TypeError, OverflowError):
                pass
    try:
        details = json.loads(exc.read(32768))["error"]["details"]
    except (ValueError, TypeError, KeyError, OSError, AttributeError, RecursionError):
        details = []
    minute = False
    for detail in details if isinstance(details,list) else []:
        if not isinstance(detail,dict):
            continue
        duration = str(detail.get("retryDelay",""))
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?s",duration):
            delay = max(delay,float(duration[:-1]))
        violations = detail.get("violations",[])
        for item in violations if isinstance(violations,list) else []:
            if not isinstance(item,dict):
                continue
            limit = re.sub("[^a-z]","",str(item.get("quotaId","")).lower())
            if code == 429 and ("perday" in limit or "daily" in limit):
                return "HTTP 429 daily quota", None
            minute |= "perminute" in limit
    return ("HTTP 429 minute quota" if code==429 and minute else f"HTTP {code}"), delay


def backoff(attempt, minimum, rpm):
    floor = 60/rpm if rpm else 0
    return max(floor, minimum, 0.5 * 2**attempt) + random.uniform(0.05,0.25)
