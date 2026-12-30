import csv
import datetime as dt

COLUMNS = ["application_id", "ts", "name", "dob", "pin_code", "device_id", "sim_hash", "payout_account_hash", "ifsc",
           "amount", "channel"]


def as_records(rows, start):
    out, rings = [], {}
    t0 = dt.datetime.combine(start, dt.time())
    for i, x in enumerate(rows, 1):
        aid = "A%05d" % i
        out.append(dict(application_id=aid, ts=(t0 + dt.timedelta(minutes=x["t"])).isoformat(timespec="seconds"),
                        name=x["name"], dob=x["dob"].isoformat(), pin_code=x["pin"], device_id=x["device"],
                        sim_hash=x["sim"], payout_account_hash=x["account"], ifsc=x["ifsc"],
                        amount=str(int(x["amount"])), channel=x["channel"]))
        if x["ring"]:
            rings[aid] = x["ring"]
    return out, rings


def write_set(folder, records, rings):
    with open(folder / "applications.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLUMNS)
        w.writeheader()
        w.writerows(records)
    with open(folder / "labels.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["application_id", "ring_id"])
        w.writerows(rings.items())
