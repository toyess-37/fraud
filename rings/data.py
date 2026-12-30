import csv
import datetime as dt
import re
import unicodedata

import numpy as np

IDS = ("device", "sim", "account")
FIELD = {"device": "device_id", "sim": "sim_hash", "account": "payout_account_hash"}

# Spellings that Indian names drift between when they are typed in Latin script.
FOLDS = [("mohammad", "md"), ("mohammed", "md"), ("muhammad", "md"), ("mohd", "md"), ("chowdhury", "chaudhri"),
         ("choudhury", "chaudhri"), ("chaudhary", "chaudhri"), ("aa", "a"), ("ee", "i"), ("oo", "u"), ("ph", "f"),
         ("sh", "s"), ("th", "t"), ("dh", "d"), ("bh", "b"), ("kh", "k"), ("gh", "g"), ("ck", "k"), ("ks", "x"),
         ("w", "v"), ("z", "j"), ("y", "i"), ("q", "k")]


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def fold_name(name):
    # Letters and the marks that belong to them stay together, because in Devanagari the marks are the vowels. Accents
    # are dropped and spellings folded only for words in Latin script.
    s = unicodedata.normalize("NFKC", name).lower()
    s = "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in s)
    words = []
    for w in s.split():
        plain = "".join(c for c in unicodedata.normalize("NFKD", w) if not unicodedata.combining(c))
        if not plain.isascii():
            words.append(w)
            continue
        w = re.sub(r"(.)\1{2,}", r"\1\1", plain)
        for a, b in FOLDS:
            w = w.replace(a, b)
        words.append(re.sub(r"(.)\1+", r"\1", w))
    return words


def parse_ts(s):
    # A time without a zone is taken as Indian time; one with a zone is converted to it.
    t = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
    if t.tzinfo:
        t = t.astimezone(IST).replace(tzinfo=None)
    return (t - dt.datetime(2000, 1, 1)).total_seconds() / 60


class Table:
    # The application file as integer codes and numbers. Row order and application_id never reach the model.
    def __init__(self, records):
        key = lambda r: (parse_ts(r["ts"]), r["device_id"], r["sim_hash"], r["payout_account_hash"], r["name"], r["application_id"])
        self.order = sorted(range(len(records)), key=lambda i: key(records[i]))
        rs = [records[i] for i in self.order]
        self.records, self.n = rs, len(rs)
        self.ids = [r["application_id"] for r in rs]
        self.t = np.array([parse_ts(r["ts"]) for r in rs])
        self.amount = np.array([float(r["amount"]) for r in rs])
        self.words = [fold_name(r["name"]) for r in rs]
        dob = [dt.date.fromisoformat(r["dob"].strip()[:10]) for r in rs]
        self.dob = np.array([(d.year, d.month, d.day) for d in dob])
        self.dob_day = np.array([d.toordinal() for d in dob])
        col = {
            "device": [r["device_id"] for r in rs], "sim": [r["sim_hash"] for r in rs],
            "account": [r["payout_account_hash"] for r in rs], "ifsc": [r["ifsc"] for r in rs],
            "bank": [r["ifsc"][:4] for r in rs], "pin": [r["pin_code"] for r in rs],
            "district": [r["pin_code"][:3] for r in rs], "amount": ["%.2f" % float(r["amount"]) for r in rs],
            "channel": [r["channel"] for r in rs], "dob": [r["dob"] for r in rs],
            "surname": [w[-1] if w else "" for w in self.words], "given": [w[0] if w else "" for w in self.words],
            "name": [" ".join(w) for w in self.words],
        }
        self.raw = col
        self.code = {k: np.unique(np.array(v), return_inverse=True)[1].ravel() for k, v in col.items()}
        self.recount()

    def recount(self):
        self.count = {k: np.bincount(v) for k, v in self.code.items()}


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(f)]
