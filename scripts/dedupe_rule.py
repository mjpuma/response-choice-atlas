"""Candidate duplicate decisions: a fixed rule, applied the same way to every pair.

Two decisions are flagged for review when ALL of these hold:
  1. same case;
  2. the organizations share a name (ignoring words like 'with', 'and', 'Government');
  3. same choice group;
  4. their dates overlap or fall within WINDOW_DAYS of each other
     (a month-only date counts as the whole month);
  5. their places overlap, or either is reported only nationally.
Flagged pairs get a hand verdict in scripts/build_catalog.py (DUP_VERDICTS).
"""
import re
from datetime import date, timedelta
import calendar

WINDOW_DAYS = 14
STOP = {"with", "and", "of", "the", "government", "philippines", "haiti", "local", "governments", "partners",
        "(partners)", "ministry", "health", "department", "organizations", "dioceses"}

def span(s):
    def one(x, end):
        if len(x) == 7:
            y, m = int(x[:4]), int(x[5:7])
            return date(y, m, calendar.monthrange(y, m)[1] if end else 1)
        return date.fromisoformat(x[:10])
    a, b = (s.split("/") + [s])[:2] if "/" in s else (s, s)
    return one(a, False), one(b, True)

def orgs(name):
    toks = re.split(r"[;,/()]|\bwith\b|\band\b", name)
    out = set()
    for t in toks:
        t = t.strip().lower()
        words = [w for w in re.split(r"\s+", t) if w and w not in STOP]
        if words:
            out.add(" ".join(words))
    return out

def places(geo):
    c, lvl, *names = geo.split("|")
    return lvl, set(names)

def candidates(rows):
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            if a["case"] != b["case"] or a["choice_group"] != b["choice_group"]:
                continue
            oa, ob = orgs(a["org_name"]), orgs(b["org_name"])
            if not (oa & ob or any(x in y or y in x for x in oa for y in ob)):
                continue
            a0, a1 = span(a["decision_date"]); b0, b1 = span(b["decision_date"])
            if a0 > b1 + timedelta(days=WINDOW_DAYS) or b0 > a1 + timedelta(days=WINDOW_DAYS):
                continue
            la, pa = places(a["geo"]); lb, pb = places(b["geo"])
            if not (la == "ADM0" or lb == "ADM0" or (la == lb and pa & pb) or la != lb):
                continue
            out.append((a["entry_id"], b["entry_id"]))
    return out
