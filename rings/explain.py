"""Writes each ring's plain-language story and checks the innocent explanations."""

from collections import Counter
from difflib import SequenceMatcher

import numpy as np

from rings.data import IDS
from rings.describe import top_value

PLAIN = {"device": ("phone", "phones"), "sim": ("SIM", "SIMs"), "account": ("bank account", "bank accounts")}


def span_text(minutes):
    """A length of time in words."""
    if minutes < 90:
        return "%d minutes" % max(1, round(minutes))
    if minutes < 48 * 60:
        return "%d hours" % round(minutes / 60)
    return "%d days" % round(minutes / 1440)


def join(parts):
    """A list in words: "a, b and c"."""
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def people_inside(t, c):
    """Across a whole file, two people who share 1 January as a birth date are probably two people. Inside a group that
    is already suspicious they are probably one, so the story counts people with a looser rule than the detector."""
    spelled = [" ".join(sorted(t.words[r])) for r in c]
    who = list(range(len(c)))
    for i in range(len(c)):
        for j in range(i):
            close = t.dob_day[c[i]] - t.dob_day[c[j]]
            if abs(close) <= 400 and SequenceMatcher(None, spelled[i], spelled[j]).ratio() >= 0.72:
                old, new = who[i], who[j]
                who = [new if w == old else w for w in who]
    return who


def ring_story(case, members, chance, name):
    """The facts behind one cluster in plain words. These sentences restate what the model was given; they are read off
    the data by rule, and do not claim to be the model's inner reasoning."""
    t = case.table
    c = np.array(sorted(members, key=lambda r: t.t[r]))
    n, m = t.n, len(c)
    rec = [t.records[r] for r in c]
    people = len(set(people_inside(t, c)))
    distinct = {k: len(set(t.code[k][c])) for k in IDS}
    shared, reuse = [], {}
    for k in IDS:
        counts = Counter(t.code[k][c].tolist())
        reuse[k] = sum(v for v in counts.values() if v > 1)
        for code, v in sorted(counts.items(), key=lambda x: (-x[1], x[0])):
            if v > 1:
                who = [i for i, r in enumerate(c) if t.code[k][r] == code]
                spellings = len({t.raw[k][c[i]] for i in who})
                shared.append(dict(kind=k, members=who, others=int(t.count[k][code] - v), variants=spellings))
    common = []
    for field, label in (("ifsc", "bank branch"), ("pin", "pin code"), ("amount", "loan amount")):
        share, bits, _ = top_value(t.code[field], t.count[field], c, n)
        if share >= 0.5 and bits > 12:
            code = Counter(t.code[field][c].tolist()).most_common(1)[0][0]
            who = [i for i, r in enumerate(c) if t.code[field][r] == code]
            value = t.raw[field][c[who[0]]]
            common.append(dict(kind="habit", label=label, value="₹{:,}".format(int(float(value))) if field == "amount" else value,
                               members=who, others=int(t.count[field][code] - len(who))))

    span = t.t[c[-1]] - t.t[c[0]]
    few = [k for k in IDS if distinct[k] <= 0.67 * m]
    tight = min(few, key=lambda k: distinct[k]) if few else None
    if people <= max(2, 0.4 * m) and distinct["account"] + distinct["device"] > 2 * people:
        head = "%d applications that look like %s" % (m, "one person" if people == 1 else "the same %d people" % people)
        sub = "The name and birth date are nearly the same each time, but the %s keep changing." % (
            join([PLAIN[k][1] for k in IDS if distinct[k] > people] or ["details"]))
    elif tight:
        head = "%d applications, only %d %s" % (m, distinct[tight], PLAIN[tight][distinct[tight] > 1])
        sub = "The names differ, but the same %s come back again and again." % join([PLAIN[k][1] for k in few])
    elif shared:
        head = "%d applications linked in a chain" % m
        sub = "Each one shares a phone, a SIM or a bank account with another, though never all with the same one."
    else:
        head = "%d strangers acting in step" % m
        what = join(["the same " + x["label"] for x in common]) if common else "the same habits"
        sub = "No phone, SIM or account is shared, but they have %s and arrived within %s." % (what, span_text(span))

    surname = top_value(t.code["surname"], t.count["surname"], c, n)[0]
    one_phone = max((len(s["members"]) for s in shared if s["kind"] == "device"), default=0) / m
    branch = next((x for x in common if x["label"] == "bank branch"), None)
    checks = [
        ("A family sharing a phone", surname >= 0.6 and m <= 6 and people > 1,
         "%d applications is more than most households would send" % m if m > 6 else "most of them do not share a surname" if people > 1 else "this is one person, not several"),
        ("One customer applying again", people == 1 and distinct["account"] == 1,
         "there are %d different people" % people if people > 1 else "a returning customer usually keeps one bank account; here there are %d" % distinct["account"]),
        ("A shop helping customers", one_phone >= 0.6 and distinct["account"] >= 0.95 * m and people >= 0.95 * m and span > 3 * 1440,
         "they did not use one shop phone" if one_phone < 0.6 else "shop customers usually have their own bank accounts; here %d applications use %d" % (m, distinct["account"])
         if distinct["account"] < 0.95 * m else "a shop's customers rarely all arrive within %s" % span_text(span)),
        ("Co-workers with one salary branch", branch is not None and reuse["account"] + reuse["device"] + reuse["sim"] == 0 and people >= 0.95 * m
         and not any(x["label"] == "loan amount" for x in common) and span > 1440,
         "they do not bank at one branch" if branch is None else "co-workers rarely share phones, SIMs or accounts" if shared
         else "co-workers are rarely this close in time and amount"),
    ]
    return dict(
        id=name, chance=round(chance, 3), headline=head, sub=sub, size=m, people=people, span=span_text(span),
        asked=int(t.amount[c].sum()), shared=shared, common=common,
        alibis=[dict(story=a, fits=bool(f), why=w) for a, f, w in checks],
        rows=[dict(id=r["application_id"], at=r["ts"].replace("T", " ")[:16], name=r["name"], dob=r["dob"], pin=r["pin_code"],
                   branch=r["ifsc"], amount=int(float(r["amount"])), x=round(float((t.t[i] - t.t[c[0]]) / max(span, 1)), 4))
              for i, r in zip(c, rec)])
