"""Replays the test set in order of arrival, to see who would have been stopped at the door (report/replay.json)."""

import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "2")

import argparse
import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from rings.data import read_csv
from rings.detect import Case, judge, load_heads

# run.py sees the whole file. A lender does not: it has to decide on each application with only the past in view. This
# replays the test set in order of arrival and asks, for each ring member, whether it would have been stopped then.

OUT = Path("report/replay.json")


def at_arrival(job):
    k, folder = job
    records = sorted(read_csv(folder / "applications.csv"), key=lambda r: (r["ts"], r["application_id"]))[:k + 1]
    t = time.time()
    case = Case(records)
    s, rings, _ = judge(case, load_heads())
    took = time.time() - t
    me = case.table.ids.index(records[-1]["application_id"])
    # The alarm level is the top 3% of everything seen so far, which needs no labels.
    return dict(stopped=bool(s[me] > np.quantile(s, 0.97)), in_ring=any(me in c for c in rings), seconds=took)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="testcases")
    ap.add_argument("--honest", type=int, default=400)
    a = ap.parse_args()
    folder = Path(a.set)
    records = sorted(read_csv(folder / "applications.csv"), key=lambda r: (r["ts"], r["application_id"]))
    ring = {r["application_id"]: r["ring_id"] for r in read_csv(folder / "labels.csv")}
    seen, jobs, place = {}, [], []
    for k, r in enumerate(records):
        g = ring.get(r["application_id"])
        if g:
            seen[g] = seen.get(g, 0) + 1
            if k >= 200:
                jobs.append((k, folder))
                place.append(seen[g])
    rng = np.random.default_rng(0)
    honest = [k for k, r in enumerate(records) if r["application_id"] not in ring and k >= 200]
    sample = sorted(rng.choice(honest, size=a.honest, replace=False).tolist())
    with ProcessPoolExecutor(5) as pool:
        done = list(pool.map(at_arrival, jobs + [(k, folder) for k in sample], chunksize=2))
    bad, good = done[:len(jobs)], done[len(jobs):]
    place = np.array(place)
    stopped = np.array([d["stopped"] for d in bad])
    steps = [(1, 1), (2, 2), (3, 3), (4, 5), (6, 10), (11, 999)]
    result = dict(
        ring_members=len(jobs), stopped_on_arrival=round(float(stopped.mean()), 3),
        by_place={"%d-%d" % s if s[1] > s[0] else str(s[0]): [round(float(stopped[m].mean()), 3), int(m.sum())]
                  for s in steps for m in [(place >= s[0]) & (place <= s[1])] if m.any()},
        honest_stopped=round(float(np.mean([d["stopped"] for d in good])), 3), honest_sampled=len(good),
        seconds_median=round(float(np.median([d["seconds"] for d in done])), 1),
        seconds_worst=round(float(max(d["seconds"] for d in done)), 1))
    OUT.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
