"""Tests on the five unseen styles and on attack families left out of training (report/results.json)."""

import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "2")

import argparse
import json
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import rivals
from rings.detect import Case, judge, load_heads
from score import contest_score
from sim.crews import FAMILIES
from sim.strangers import STYLES
from train import CACHE, fit, load, portable, prepare_all

OUT = Path("report/results.json")


def per_family(score, rings, case):
    # For each attack family: share of its rows caught at a 2% false-positive rate, and share of its rings found.
    neg = np.sort(score[case.truth == ""])[::-1]
    bar = neg[int(0.02 * len(neg))]
    out = defaultdict(lambda: [0, 0, 0, 0])
    found = [set(np.asarray(c).tolist()) for c in rings]
    for g in sorted(set(case.truth) - {""}):
        c = np.flatnonzero(case.truth == g)
        t, cell = set(c.tolist()), out[case.family[c[0]]]
        cell[0] += int((score[c] > bar).sum())
        cell[1] += len(c)
        cell[2] += any(len(p & t) / len(p | t) >= 0.5 for p in found)
        cell[3] += 1
    return out


def marks(case, heads):
    # One file's contest score, and its catch per attack family.
    s, rings, _ = judge(case, heads)
    return contest_score(s, rings, case.truth), dict(per_family(s, rings, case))


def average(files):
    scores, fam = [f[0] for f in files], defaultdict(lambda: np.zeros(4))
    for _, families in files:
        for k, v in families.items():
            fam[k] += v
    mean = {k: round(float(np.mean([x[k] for x in scores])), 3) for k in scores[0]}
    return mean, {k: dict(rows_caught=round(v[0] / v[1], 3), rings_found=round(v[2] / v[3], 3), rings=int(v[3]))
                  for k, v in sorted(fam.items())}


def total(cases, heads):
    return average([marks(c, heads) for c in cases])


def stranger(job):
    # Scored live, not from a saved file, so the whole detector runs: a saved file cannot grow or join pieces of a chain.
    style, seed = job
    records, rings, family = STYLES[style](seed)
    case = Case(records)
    case.truth = np.array([rings.get(i, "") for i in case.table.ids])
    case.family = np.array([family.get(i, "") for i in case.table.ids])
    ours = marks(case, load_heads())
    beaten = {}
    for name in rivals.RIVALS:
        table, s, found = rivals.run(name, records)
        beaten[name] = contest_score(s, found, np.array([rings.get(i, "") for i in table.ids]))["score"]
    return ours, beaten


def unseen_styles(seeds):
    jobs = [(s, 40 + k) for s in STYLES for k in range(seeds)]
    with ProcessPoolExecutor(5) as pool:
        done = list(pool.map(stranger, jobs))
    out = {}
    for s in STYLES:
        mine = [d for j, d in zip(jobs, done) if j[0] == s]
        mean, fam = average([m for m, _ in mine])
        out[s] = dict(ours=mean, families=fam,
                      rivals={r: round(float(np.mean([b[r] for _, b in mine])), 1) for r in rivals.RIVALS})
    return out


def left_out(worlds):
    # Each world holds a single attack family. Train on five families, test on the sixth, for every choice of sixth.
    jobs = [(f, 5000 + k) for f in FAMILIES for k in range(worlds)]
    paths = prepare_all(jobs)
    cases = {f: load([p for j, p in zip(jobs, paths) if j[0] == f]) for f in FAMILIES}
    half = worlds // 2
    out = {}
    # The comparison model sees all six families but no more files than the others, so only the families differ.
    mixed = [cases[f][k] for k in range(half) for f in FAMILIES][:half * (len(FAMILIES) - 1)]
    everyone = portable(fit(mixed))
    for f in FAMILIES:
        heads = portable(fit([c for g in FAMILIES if g != f for c in cases[g][:half]]))
        blind, a = total(cases[f][half:], heads)
        seen, b = total(cases[f][half:], everyone)
        out[f] = dict(held_out=dict(blind, **a[f]), trained_on=dict(seen, **b[f]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=4)
    ap.add_argument("--worlds", type=int, default=8)
    ap.add_argument("--only", choices=["unseen", "left_out"])
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    result = json.loads(OUT.read_text()) if OUT.exists() else {}
    if a.only != "left_out":
        result["unseen_styles"] = unseen_styles(a.seeds)
    if a.only != "unseen":
        result["left_out"] = left_out(a.worlds)
    OUT.write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
