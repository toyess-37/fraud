import numpy as np
from scipy.cluster.hierarchy import linkage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial.distance import squareform

from rings.data import IDS

# A ring counts as found when the overlap with the truth is half or better, which is how object detectors are judged.
# So rings are looked for the way objects are: propose many overlapping candidates at every scale, score them, keep
# the best of each pile.

SMALLEST = 3


def tree_nodes(z, n, largest, lift=0.0):
    # Members of every merge in a dendrogram. "lift" skips merges that the next merge barely changes.
    member = [[i] for i in range(n)]
    parent_height = np.full(n + len(z), np.inf)
    for a, b, h, _ in z:
        parent_height[int(a)] = parent_height[int(b)] = h
    out = []
    for k, (a, b, h, size) in enumerate(z):
        size = int(size)
        if size > largest:
            member.append(None)
            continue
        m = member[int(a)] + member[int(b)]
        member.append(m)
        if size >= SMALLEST and parent_height[n + k] - h >= lift:
            out.append(m)
    return out


def average_tree(similarity):
    # Average linkage, with similarity in bits turned into a distance.
    top = float(similarity.max()) + 1.0
    d = top - similarity
    np.fill_diagonal(d, 0)
    return linkage(squareform(d, checks=False), "average")


def time_tree(t):
    # One-dimensional single linkage over log gaps: every burst inside a burst.
    gaps = np.diff(t)
    n = len(t)
    label, size = list(range(n)), {i: 1 for i in range(n)}
    z, nxt = [], n
    owner = list(range(n))

    def find(i):
        while owner[i] != i:
            owner[i] = owner[owner[i]]
            i = owner[i]
        return i

    for k in np.argsort(gaps, kind="stable"):
        a, b = find(int(k)), find(int(k) + 1)
        la, lb = label[a], label[b]
        size[nxt] = size[la] + size[lb]
        z.append((la, lb, float(np.log2(gaps[k] + 1)), size[nxt]))
        owner[b] = a
        label[a] = nxt
        nxt += 1
    return z


class Proposals:
    def __init__(self, evidence):
        self.ev, self.table = evidence, evidence.table
        self.largest = max(SMALLEST, int(0.12 * self.table.n))
        self.seen, self.sets, self.source = set(), [], []

    def add(self, members, source):
        c = np.unique(np.asarray(members, dtype=np.int32))
        if not SMALLEST <= len(c) <= self.largest:
            return
        key = c.tobytes()
        if key not in self.seen:
            self.seen.add(key)
            self.sets.append(c)
            self.source.append(source)

    def from_identifiers(self):
        t, n = self.table, self.table.n
        i, j = np.nonzero(np.triu(self.ev.hard > 0, 1))
        same = t.code["person"]
        _, first = np.unique(same, return_index=True)
        links = [(i, j, "shared id"),
                 (np.concatenate([i, np.arange(n)]), np.concatenate([j, first[same]]), "shared id or person")]
        for a, b, source in links:
            comp = connected_components(csr_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1]
            self.split_groups(comp, source)
        for kind in IDS + ("person",):
            self.split_groups(t.code[kind], "same " + kind)

    def split_groups(self, code, source):
        # A hub may be a shop full of honest customers with a ring standing in the queue, so each group is also
        # offered in pieces.
        order = np.argsort(code, kind="stable")
        cuts = np.flatnonzero(np.diff(code[order])) + 1
        for g in np.split(order, cuts):
            if len(g) < SMALLEST:
                continue
            self.add(g, source)
            if 4 <= len(g) <= 1500:
                for m in tree_nodes(average_tree(self.ev.soft[np.ix_(g, g)].astype(float)), len(g), len(g) - 1):
                    self.add(g[m], source + ", part")

    def from_bursts(self, per_key=250):
        # Rows that agree on something and arrive together.
        t = self.table
        c = t.code
        wide = lambda *ks: np.unique(np.stack([c[k] for k in ks]), axis=1, return_inverse=True)[1].ravel()
        keys = {"branch": c["ifsc"], "pin": c["pin"], "bank and amount": wide("bank", "amount"),
                "pin and amount": wide("pin", "amount"), "district and bank": wide("district", "bank"),
                "amount": c["amount"], "birth date": c["dob"], "surname and pin": wide("surname", "pin"),
                "everyone": np.zeros(t.n, int)}
        pools = {k: (np.arange(t.n), v) for k, v in keys.items()}
        # Rows that share a SIM with somebody, whoever that is: a crew rotating three SIMs shows up as a burst here.
        for kind in IDS + ("person",):
            some = np.flatnonzero(t.count[kind][c[kind]] > 1)
            pools["habit of sharing a " + kind] = (some, np.zeros(len(some), int))
        for name, (rows, code) in pools.items():
            found = []
            order = rows[np.lexsort((t.t[rows], code))]
            code = np.sort(code)
            for g in np.split(order, np.flatnonzero(np.diff(code)) + 1):
                if len(g) < SMALLEST:
                    continue
                for m in tree_nodes(time_tree(t.t[g]), len(g), self.largest, 0.3 if len(g) > 30 else 0.0):
                    m = g[np.sort(m)]
                    lo, hi = m[0], m[-1]
                    crowd = (np.searchsorted(t.t, t.t[hi], "right") - np.searchsorted(t.t, t.t[lo])) / t.n
                    expect = max(crowd * len(g), 1e-3)
                    found.append((len(m) * np.log2(len(m) / expect) if len(m) > expect else 0, m))
            found.sort(key=lambda x: -x[0])
            for score, m in found[:per_key]:
                self.add(m, "burst, same " + name)

    def from_trees(self):
        n = self.table.n
        for s, name in ((self.ev.total, "all evidence"), (self.ev.soft, "habits only")):
            for m in tree_nodes(average_tree(s.astype(float)), n, self.largest, 0.15):
                self.add(m, name)

    def run(self):
        self.from_identifiers()
        self.from_trees()
        self.from_bursts()
        return self.sets, self.source
