"""Search operational sections. Only effective, verbatim sections may answer FAQs."""
import re
from datetime import date

from .trace import timed, event
from .db import ROOT, AS_OF


def load_sections():
    result = {}
    for path in sorted((ROOT / "policies").glob("*.md")):
        header, *sections = path.read_text(encoding="utf8").split("\n## ")
        effective = date.fromisoformat(header.split("Effective ")[1].strip())
        for section in sections:
            number, body = section.strip().split("\n", 1)
            result[f"{path.stem} §{number}"] = (effective, body)
    return result


DOCS = load_sections()
UNKNOWN = "I don’t know from the available policies. Escalate to a support specialist."
TOPICS = {
    "enterprise tier tiers addendum": ["Addendum §1", "Tiers §1", "Refunds §1", "Refunds §2"],
    "eu regional europe european": ["Regions §1", "Refunds §2", "Refunds §1"],
    "defect defects defective damaged broken": ["Returns §1", "Returns §2", "Refunds §2"],
    "refund refunds return returns restocking fee fees window eligibility eligible": ["Refunds §1", "Refunds §2"],
    "warranty repair": ["Warranty §1"],
    "sla response acknowledge": ["SLA §1"],
    "shipping delivery transit missing": ["Shipping §1", "Shipping §2"],
    "fraud hold": ["Fraud §1"],
    "payment payments method approval twice posted credited": ["Payments §1", "Payments §2"],
    "cancel cancellation": ["Cancellation §1"],
    "precedence conflict conflicts priority": ["Priority §1", "Priority §2"],
}
FILLER = set("""a an and are after apply applies applicable about at be before by can charge charged
customer customers days day do does for from get give have how i in is it items item long many me more
my of on or our order orders pay period please policy policies rules rule s standard tell than the their
there this to us verified vs what when which who will with within would you if still waive waived
exception exceptions explain work works why old newer overrides override compare versus time take takes
support ticket limits limit cost company account accounts addendum late much owe free no charged
paying incur under longer qualify receive we need full change base instead business
processing process processed original
hi hello thanks thank could your clarify summarize any special just kindly""".split())


def words(text):
    return set(re.findall(r"[^\W\d_]+", text.lower()))


def cite(*refs):
    if not refs or any(r not in DOCS or DOCS[r][0] > AS_OF for r in refs):
        raise ValueError("Missing policy evidence")
    return " ".join(f"[{r}]" for r in dict.fromkeys(refs))


def refund_timing(terms):
    """Separate time to receive funds from the deadline to request them."""
    if not terms & {"refund", "refunds"}:
        return False
    if terms & {"request", "apply", "window", "eligible", "eligibility"}:
        return False
    if terms & {"arrive", "reach", "credited", "processing", "timeline"}:
        return True
    if terms & {"when", "soon"}:
        return bool(terms & {"receive", "expect", "processed"} or {"will", "get"} <= terms)
    return bool(terms & {"long", "days", "time"} and terms & {"take", "takes", "receive", "processed"})


@timed
def search(query: str, on: date = AS_OF):
    # Keep contractions and conversational phrases out of the global word allowlist.
    terms = words(re.sub(r"\b(?:i(?:['’]d| would) like to know|i(?:['’]m| am) wondering|"
                         r"let me know|walk me through)\b",
                         " ", query, flags=re.I))
    if re.search(r"\b\d{3,}\b", query) or on < date(2026,1,1):
        return []
    scores = {}
    matched = set()
    for keywords, refs in TOPICS.items():
        hits = terms.intersection(keywords.split())
        if hits:
            matched.update(hits)
            for ref in refs:
                effective, text = DOCS[ref]
                if effective <= on:
                    scores[ref] = len(words(text) & terms) + len(hits)
    # Keep topic-specific wording out of unrelated searches.
    if refund_timing(terms) and DOCS["Payments §2"][0] <= on:
        # Replace generic refund matches only for a payment-only question.
        if matched <= {"refund", "refunds", "payment", "payments", "method", "posted", "credited"}:
            scores.clear()
        scores["Payments §2"] = max(scores.values(), default=0) + 1
        matched.update({"arrive", "reach", "timeline", "soon", "expect"})
    if "refund" in matched:
        matched.add("request")
    if matched & {"return", "returns", "warranty"}:
        matched.update({"product", "products"})
    if "warranty" in matched:
        matched.update({"valid", "duration", "months", "month"})
    if "Warranty §1" in scores:
        matched.update({"last", "lasts", "cover", "covers", "covered", "coverage"})
    if terms - matched - FILLER or not scores:
        return []
    if set(scores) & {"Regions §1", "Returns §1", "Tiers §1"}:
        scores["Priority §2"] = 0
    if "Addendum §1" in scores:
        # Present the superseding clause first, with its historical context.
        scores["Addendum §1"] = max(scores.values()) + 1
    event("retrieval",scores=scores)
    return sorted(scores, key=scores.get, reverse=True)


def answer(query: str):
    refs = search(query)
    if not refs:
        return UNKNOWN
    return "\n".join(f"{'Original terms • ' if r == 'Tiers §1' and 'Addendum §1' in refs else ''}"
                     f"{DOCS[r][1]} {cite(r)}" for r in refs)
