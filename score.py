"""The contest's scoring formula."""

import numpy as np

# The published metric, on rows indexed 0..n-1. truth: ring name per row, "" for honest.


def contest_score(score, rings, truth):
    truth = np.asarray(truth)
    bad = truth != ""
    neg = np.sort(score[~bad])[::-1]
    k = int(np.floor(0.02 * len(neg)))
    recall = float((score[bad] > neg[k]).mean()) if bad.any() else 0.0
    real = [set(np.flatnonzero(truth == g).tolist()) for g in sorted(set(truth[bad].tolist()))]
    found = [set(c) for c in rings]
    good = lambda a, b: len(a & b) / len(a | b) >= 0.5
    precision = float(np.mean([any(good(p, t) for t in real) for p in found])) if found else 0.0
    ring_recall = float(np.mean([any(good(p, t) for p in found) for t in real])) if real else 0.0
    return dict(score=50 * recall + 25 * precision + 25 * ring_recall, recall=recall, ring_precision=precision,
                ring_recall=ring_recall)
