"""Entry point: reads an applications CSV and writes a fraud score and ring id for every row."""

import argparse
import csv
import os

os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

from rings.data import read_csv
from rings.detect import detect
from rings.tidy import tidy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    a = ap.parse_args()

    records = tidy(read_csv(a.input))
    case, score, rings, _ = detect(records)
    ring_of = {r: "G%03d" % (k + 1) for k, c in enumerate(rings) for r in c}
    answer = {case.table.ids[r]: (score[r], ring_of.get(r, "")) for r in range(case.table.n)}

    with open(a.output, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["application_id", "fraud_score", "ring_id"])
        for r in records:
            s, g = answer[r["application_id"]]
            w.writerow([r["application_id"], "%.9f" % s, g])


if __name__ == "__main__":
    main()
