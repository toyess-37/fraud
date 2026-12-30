"""The whole detector, from records to scores and rings, including the final repairs."""

from pathlib import Path

import numpy as np

from rings import trees
from rings.data import Table
from rings.decide import ROW_NAMES, keep_best, row_context, row_features, worth_reporting
from rings.describe import Describer, feature_names
from rings.evidence import Evidence
from rings.propose import Proposals

MODEL = Path(__file__).resolve().parent.parent / "models" / "heads.json"


class Case:
    """Everything about one application file that can be computed before any trained model is consulted."""
    def __init__(self, records):
        self.table = Table(records)
        self.sets = []
        if self.table.n < 7:
            # Too few rows to say what is normal here, so nobody is accused.
            return
        self.evidence = Evidence(self.table)
        self.sets, self.source = Proposals(self.evidence).run()
        self.describer = Describer(self.evidence)
        self.facts = self.describer.table(self.sets) if self.sets else np.zeros((0, len(self.describer.names)), np.float32)
        self.context = row_context(self.evidence, self.describer.amount_rank)


def join_pieces(reported, code):
    """A chain ring is often proposed as several pieces, each held together by a different shared phone, SIM or account.
    Reported groups that share any of these are one ring; the joined ring keeps the best of their chances."""
    reported = sorted(reported, key=lambda x: -len(x[0]))
    top = list(range(len(reported)))

    def root(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i

    owner = {}
    for i, (c, _) in enumerate(reported):
        for x in {(k, int(code[k][r])) for k in ("device", "sim", "account") for r in c}:
            if x in owner:
                a, b = root(owner[x]), root(i)
                top[max(a, b)] = min(a, b)
            else:
                owner[x] = i
    out = {}
    for i, (c, p) in enumerate(reported):
        rows, best = out.setdefault(root(i), ([], [0.0]))
        rows.extend(c)
        best[0] = max(best[0], p)
    return [(rows, best[0]) for rows, best in out.values()]


def grow(reported, code, score):
    """Follows shared phones, SIMs and accounts out from each reported ring, but only into rows that already score at
    least as high as the ring's own weakest member, so a chain is followed and an honest neighbour is not."""
    n = len(score)
    by = {k: {} for k in ("device", "sim", "account")}
    for k, v in by.items():
        for r in range(n):
            v.setdefault(int(code[k][r]), []).append(r)
    out = []
    for c, p in reported:
        bar, seen, todo = score[c].min(), set(c), list(c)
        while todo and len(seen) <= 3 * len(c) + 10:
            r = todo.pop()
            for k, v in by.items():
                for q in v[int(code[k][r])]:
                    if q not in seen and score[q] >= bar:
                        seen.add(q)
                        todo.append(q)
        out.append((c + sorted(seen - set(c)) if len(seen) <= 3 * len(c) + 10 else c, p))
    return out


def recover(sets, facts, match, score, rings):
    """Revisit larger, geographically dispersed device groups with strong unassigned row support."""
    names = feature_names()
    full = ((facts[:, names.index("device_top")] == 1) & (facts[:, names.index("device_outside")] == 0)
            & (facts[:, names.index("size")] >= 8) & (facts[:, names.index("pin_top")] <= 0.5))
    used = np.zeros(len(score), bool)
    for c in rings:
        used[c] = True
    if not (~used).any():
        return []
    bar = np.quantile(score[~used], 0.98)
    extra = []
    for i in np.flatnonzero(full & (match >= 0.05)):
        c = sets[i][~used[sets[i]]]
        if len(c) >= 3 and len(c) >= 0.75 * len(sets[i]) and (score[c] > bar).mean() >= 0.8:
            extra.append((i, c, float((score[c] > bar).mean())))
    extra.sort(key=lambda x: (-x[2], -match[x[0]], x[0]))
    out = []
    for i, c, _ in extra:
        c = c[~used[c]]
        if len(c) >= 3 and len(c) >= 0.75 * len(sets[i]) and (score[c] > bar).mean() >= 0.8:
            used[c] = True
            out.append((i, c.tolist()))
    return out


def judge(case, heads):
    """Scores every candidate, keeps the best of each overlapping pile, reports as many as are worth reporting, then
    scores each application. Returns (fraud score per row, list of rings, chance each ring is right)."""
    n = case.table.n if hasattr(case, "table") else len(case.context[0])
    if not len(case.sets):
        return np.zeros(n), [], []
    match, iou, purity = (heads[k].predict(case.facts) for k in ("match", "iou", "purity"))
    kept = keep_best(case.sets, 0.5 * match + 0.5 * iou)
    rows = heads["row"].predict(row_features(case.context, case.sets, match, iou, purity, kept))
    kept.sort(key=lambda i: (-match[i], i))
    reported, used = [], set()
    for i in kept[:worth_reporting(match[kept])]:
        c = [r for r in case.sets[i].tolist() if r not in used]
        if len(c) >= 3:
            used.update(c)
            reported.append((c, float(match[i])))
    # Equal scores would waste the false-positive allowance, so near-ties are ordered by the weaker signals.
    tie = case.context[2][:, 1]
    tie = (np.argsort(np.argsort(tie, kind="stable"), kind="stable") + 1) / (n + 1)
    score = np.clip(rows * 0.9998 + tie * 1e-4, 0, 1)
    # Files saved by train.py keep no table, so grow and join_pieces only run on a live file (run.py, the lab, the test
    # set report, compare.py, replay.py and the five styles in evaluate.py). Cross-validation (cv.py) and the left-out
    # families in evaluate.py score saved files, so their numbers are without these two steps.
    if hasattr(case, "table"):
        reported = join_pieces(grow(reported, case.table.code, np.round(score, 9)), case.table.code)
    reported.extend((c, float(match[i])) for i, c in recover(
        case.sets, case.facts, match, np.round(score, 9), [c for c, _ in reported]))
    return score, [c for c, _ in reported], [p for _, p in reported]


def load_heads(path=MODEL):
    """Loads the shipped model, or another one saved in the same format."""
    return trees.load(path, feature_names(), ROW_NAMES)


def detect(records, heads=None):
    """Runs everything on a list of records. Returns the case, a score per row, the rings and the chance of each."""
    heads = heads or load_heads()
    case = Case(records)
    return (case,) + judge(case, heads)
