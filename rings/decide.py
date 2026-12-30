import numpy as np


def keep_best(sets, rank, limit=400):
    # Non-maximum suppression: walk down the ranking, dropping any candidate that mostly repeats a better one.
    owner, kept = {}, []
    for i in np.argsort(-rank, kind="stable"):
        c = sets[i].tolist()
        if sum(r in owner for r in c) > 0.25 * len(c):
            continue
        kept.append(int(i))
        for r in c:
            owner.setdefault(r, int(i))
        if len(kept) >= limit:
            break
    return kept


def worth_reporting(p):
    # How many clusters to report, best first. Ring precision and ring recall carry the same weight, so this takes the
    # count with the highest expected precision plus recall. The number of rings in the file is itself an estimate.
    p = np.sort(np.asarray(p))[::-1]
    if not len(p):
        return 0
    rings = max(3.0, float(p[p > 0.15].sum()))
    right = np.cumsum(p)
    return int(np.argmax(right / np.arange(1, len(p) + 1) + np.minimum(right / rings, 1))) + 1


ROW_NAMES = ["best_purity", "second_purity", "third_purity", "best_match", "best_iou", "in_kept", "kept_match",
             "kept_size", "friends_purity", "top_link", "top5_link", "top_soft", "hard_links", "person_rows",
             "amount_rank"] + [a + b for a in ("device", "sim", "account")
                               for b in ("_strangers", "_other_surname", "_other_pin", "_spellings")]
RISING = {"best_purity", "second_purity", "third_purity", "best_match", "best_iou", "in_kept", "kept_match",
          "friends_purity"}


def company(table, kind):
    # For each application: how many other people use the same phone (or SIM, or account), and how unlike it they are.
    n, code = table.n, table.code[kind]
    out = np.zeros((n, 4), np.float32)
    order = np.argsort(code, kind="stable")
    for g in np.split(order, np.flatnonzero(np.diff(code[order])) + 1):
        if len(g) < 2:
            continue
        who, sur, pin = (table.code[k][g] for k in ("person", "surname", "pin"))
        spell = len({table.raw[kind][i] for i in g})
        for a, i in enumerate(g):
            other = who != who[a]
            out[i] = other.sum(), (other & (sur != sur[a])).sum(), (other & (pin != pin[a])).sum(), spell
    return out


def row_context(ev, amount_rank):
    # The part of the row description that does not depend on any model.
    n, t = ev.table.n, ev.table
    other = -ev.total
    np.fill_diagonal(other, np.inf)
    five = np.argpartition(other, 5, axis=1)[:, :5]
    link = np.take_along_axis(ev.total, five, axis=1)
    fixed = np.column_stack([link.max(1), link.mean(1), ev.soft.max(1), (ev.hard > 0).sum(1),
                             t.count["person"][t.code["person"]], amount_rank]
                            + [company(t, k) for k in ("device", "sim", "account")]).astype(np.float32)
    return five.astype(np.int32), link.astype(np.float32), fixed


def row_features(context, sets, match, iou, purity, kept):
    # What each application inherits from the clusters it belongs to and from its closest neighbours.
    five, link, fixed = context
    n = len(five)
    top = np.zeros((n, 3), np.float32)
    best_match, best_iou = np.zeros(n, np.float32), np.zeros(n, np.float32)
    for c, a, b, p in zip(sets, match, iou, purity):
        cell = np.concatenate([top[c], np.full((len(c), 1), p, np.float32)], axis=1)
        top[c] = np.sort(cell, axis=1)[:, :0:-1]
        best_match[c] = np.maximum(best_match[c], a)
        best_iou[c] = np.maximum(best_iou[c], b)
    inside, kept_match, kept_size = (np.zeros(n, np.float32) for _ in range(3))
    for i in kept:
        free = sets[i][inside[sets[i]] == 0]
        inside[free], kept_match[free], kept_size[free] = 1, match[i], len(sets[i])
    weight = np.maximum(link, 0)
    friends = (top[five, 0] * weight).sum(1) / (weight.sum(1) + 1)
    return np.column_stack([top, best_match, best_iou, inside, kept_match, kept_size, friends, fixed]).astype(np.float32)
