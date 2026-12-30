"""Five-fold cross-validation, split by whole file type (report/cv.json)."""

import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "2")

import argparse
import json
from pathlib import Path

import numpy as np

from evaluate import total
from train import fit, load, portable, prepare_all, suite_kinds, training_jobs

# Five-fold cross-validation, split by whole file type rather than by row or by file: each fold holds out a fifth of
# our own simulated files and two or three of the outside generator's file types, so a model is always scored on kinds
# of file it never trained on. Each fold is fitted twice, with and without the outside files, to see what they add.

OUT = Path("report/cv.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=250)
    ap.add_argument("--suite", type=int, default=15)
    ap.add_argument("--folds", type=int, default=5)
    a = ap.parse_args()
    jobs = training_jobs(a.worlds, a.suite)
    paths = dict(zip(jobs, prepare_all(jobs)))
    kinds = suite_kinds()
    fold_of = {j: (j[1] % a.folds if j[0] == "mix" else kinds.index(j[0]) % a.folds) for j in jobs}
    out = []
    for k in range(a.folds):
        ours = load([paths[j] for j in jobs if fold_of[j] == k and j[0] == "mix"])
        theirs = load([paths[j] for j in jobs if fold_of[j] == k and j[0] != "mix"])
        row = dict(fold=k, held_out_types=sorted({j[0][6:] for j in jobs if fold_of[j] == k and j[0] != "mix"}))
        
        for name, keep in (("ours only", lambda j: j[0] == "mix"), ("ours and outside", lambda j: True)):
            heads = portable(fit(load([paths[j] for j in jobs if fold_of[j] != k and keep(j)])))
            row[name] = dict(our_files=total(ours, heads)[0], outside_files=total(theirs, heads)[0])
            print(k, name, row[name], flush=True)
        out.append(row)
        OUT.write_text(json.dumps(out, indent=1))
    for name in ("ours only", "ours and outside"):
        for part in ("our_files", "outside_files"):
            s = np.array([r[name][part]["score"] for r in out])
            print("%-17s %-14s mean %.2f  spread %.2f  worst fold %.2f" % (name, part, s.mean(), s.std(ddof=1), s.min()))


if __name__ == "__main__":
    main()
