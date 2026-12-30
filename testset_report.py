"""Scores the submitted test set with this detector and three simpler ones (report/testset.json)."""

import json
from pathlib import Path

import numpy as np

import rivals
from rings.data import read_csv
from rings.detect import detect
from score import contest_score

# How the submitted test set treats this detector and three ordinary ones.


def main():
    folder = Path("testcases")
    records = read_csv(folder / "applications.csv")
    ring = {r["application_id"]: r["ring_id"] for r in read_csv(folder / "labels.csv")}
    case, score, rings, _ = detect(records)
    score = np.round(score, 9)
    truth = np.array([ring.get(i, "") for i in case.table.ids])
    out = {"this detector": contest_score(score, rings, truth)}
    for name in rivals.RIVALS:
        table, s, found = rivals.run(name, records)
        out[name] = contest_score(s, found, np.array([ring.get(i, "") for i in table.ids]))
    out = {k: {a: round(b, 3) for a, b in v.items()} for k, v in out.items()}
    Path("report/testset.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
