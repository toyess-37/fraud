"""Makes the submitted test set in testcases/."""

import argparse
from pathlib import Path

from sim.crews import named
from sim.files import as_records, write_set
from sim.world import REALISTIC, World

# The submitted test set. Crews are chosen so that a detector has to read more than exact matches: some rings reuse
# things only in pairs, some stand inside an honest shop's queue, some reuse nothing at all.

PLAN = [("reset farm", 14), ("reset farm", 9), ("branch camp", 26), ("branch camp", 18), ("shop cover", 12),
        ("shop cover", 9), ("slow drip", 16), ("slow drip", 11), ("relay", 15), ("one till", 20)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--out", default="testcases")
    a = ap.parse_args()
    w = World(a.seed, REALISTIC)
    rows = w.build([named(f, n) for f, n in PLAN])
    records, rings = as_records(rows, REALISTIC["start"])
    Path(a.out).mkdir(exist_ok=True)
    write_set(Path(a.out), records, rings)
    print(len(records), "rows,", len(rings), "in", len(set(rings.values())), "rings")

if __name__ == "__main__":
    main()
