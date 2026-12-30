"""Three simple detectors to compare against, including the starter-kit baseline."""

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from rings.data import IDS, Table

# Three ordinary detectors, used as a yardstick and to see how hard a test set is for other people's methods.


def components(n, i, j):
    return connected_components(csr_matrix((np.ones(len(i)), (i, j)), shape=(n, n)), directed=False)[1]


def links(table, kinds):
    a, b = [], []
    for k in kinds:
        _, first = np.unique(table.code[k], return_index=True)
        a.append(np.arange(table.n))
        b.append(first[table.code[k]])
    return np.concatenate(a), np.concatenate(b)


def rings_from(comp, smallest=3):
    order = np.argsort(comp, kind="stable")
    parts = np.split(order, np.flatnonzero(np.diff(comp[order])) + 1)
    return [p for p in parts if len(p) >= smallest]


def kit_baseline(table):
    comp = components(table.n, *links(table, IDS))
    size = np.bincount(comp)[comp]
    return np.minimum(1, (size - 1) / 10), rings_from(comp)


def shared_and_fast(table):
    # Link shared identifiers only when the two applications are within three days, then weigh by type.
    a, b = [], []
    for k in IDS:
        for g in rings_from(table.code[k], 2):
            g = g[np.argsort(table.t[g], kind="stable")]
            near = np.diff(table.t[g]) < 3 * 1440
            a.append(g[:-1][near])
            b.append(g[1:][near])
    comp = components(table.n, np.concatenate(a), np.concatenate(b)) if a else np.arange(table.n)
    size = np.bincount(comp)[comp]
    weight = sum(w * (table.count[k][table.code[k]] - 1) for k, w in zip(IDS, (1, 1, 3)))
    return 1 - np.exp(-(size - 1 + weight) / 12), rings_from(comp, 4)


def isolation(table):
    # A row-level anomaly model on counts and velocities, with rings read off the shared-identifier graph.
    from sklearn.ensemble import IsolationForest
    day = (table.t // 1440).astype(int)
    per_day = np.unique(np.stack([table.code["pin"], day]), axis=1, return_inverse=True, return_counts=True)
    x = np.column_stack([table.count[k][table.code[k]] for k in IDS + ("ifsc", "dob", "name")]
                        + [per_day[2][per_day[1].ravel()], table.amount, table.t % 1440])
    s = -IsolationForest(n_estimators=200, random_state=0).fit(x).score_samples(x)
    comp = components(table.n, *links(table, IDS))
    hot = s > np.quantile(s, 0.95)
    return (s - s.min()) / (np.ptp(s) + 1e-9), [g for g in rings_from(comp) if hot[g].mean() > 0.5]


RIVALS = {"kit baseline": kit_baseline, "shared id within 3 days": shared_and_fast, "isolation forest": isolation}


def run(name, records):
    table = Table(records)
    s, rings = RIVALS[name](table)
    return table, np.asarray(s, float), rings
