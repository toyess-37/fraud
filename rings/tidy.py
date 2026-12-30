"""Patches blank or unreadable fields so that one bad row cannot stop a file."""

import datetime as dt
import sys

import numpy as np

from rings.data import parse_ts

# The schema promises clean fields, but one bad row should not cost a whole file. Rows that cannot be read are patched
# so that they look like nobody in particular, and each patch is reported on stderr.

COLUMNS = ("application_id", "ts", "name", "dob", "pin_code", "device_id", "sim_hash", "payout_account_hash", "ifsc",
           "amount", "channel")
IDS = ("device_id", "sim_hash", "payout_account_hash")


def amount_of(r):
    try:
        v = float(r["amount"])
    except ValueError:
        return None
    return v if np.isfinite(v) and v > 0 else None


def time_of(r):
    try:
        parse_ts(r["ts"])
        return True
    except ValueError:
        return False


def date_of(r):
    try:
        dt.date.fromisoformat(r["dob"][:10])
        return True
    except ValueError:
        return False


def tidy(records):
    """Returns the records with unreadable fields patched, and says on stderr what was changed."""
    missing = [c for c in COLUMNS if records and c not in records[0]]
    if "application_id" in missing:
        raise ValueError("the file has no application_id column")
    fixed = 0
    for r in records:
        for c in missing:
            r[c] = ""
    amounts = [a for a in map(amount_of, records) if a is not None]
    usual_amount = "%.2f" % (np.median(amounts) if amounts else 10000.0)
    times = [r["ts"] for r in records if time_of(r)]
    usual_time = sorted(times)[len(times) // 2] if times else "2026-01-01T00:00:00"
    for r in records:
        before = dict(r)
        for c in IDS:
            # A blank id would make every blank row look like one shared phone, so each gets its own.
            if not r[c]:
                r[c] = "missing-%s-%s" % (c, r["application_id"])
        if amount_of(r) is None:
            r["amount"] = usual_amount
        if not time_of(r):
            r["ts"] = usual_time
        if not date_of(r):
            r["dob"] = "1900-01-01"
        if not r["pin_code"]:
            r["pin_code"] = "000000"
        if not r["ifsc"]:
            r["ifsc"] = "XXXX0000000"
        fixed += r != before
    if missing:
        print("warning: columns missing from the file: " + ", ".join(missing), file=sys.stderr)
    if fixed:
        print("warning: %d rows had blank or unreadable fields and were patched" % fixed, file=sys.stderr)
    return records
