import numpy as np

from rings.data import IDS

# One row of numbers per candidate cluster. Most are shares, ratios or bits of surprise measured against the rest of the
# same file, so they carry over to a file this model has never seen. Size, days and age spread are plain quantities.

HABITS = ("ifsc", "bank", "pin", "district", "amount", "channel", "surname", "given", "dob")


def top_value(code, count, c, n):
    # The commonest value inside the cluster, its share, and how surprising that share is given the rows outside.
    v, k = np.unique(code[c], return_counts=True)
    best = int(np.argmax(k))
    m, k = len(c), int(k[best])
    outside = (count[v[best]] - k + 0.5) / (n - m + 1)
    p = k / m
    if p <= outside:
        return p, 0.0, len(v) / m
    q = min(outside, 1 - 1e-9)
    kl = p * np.log2(p / q) + ((1 - p) * np.log2((1 - p) / (1 - q)) if p < 1 else 0.0)
    return p, m * kl, len(v) / m


def feature_names():
    names = ["size", "persons", "person_top", "accounts_per_person", "sims_per_person", "devices_per_person"]
    for kind in IDS:
        names += [kind + "_top", kind + "_distinct", kind + "_outside", kind + "_reused", kind + "_group_rank",
                  kind + "_spellings"]
    names += ["linked", "kinds_linked", "link_density", "linked_burst"]
    for h in HABITS:
        names += [h + "_top", h + "_bits", h + "_distinct"]
    names += ["amount_level", "amount_spread", "span_days", "crowd_share", "burst_bits", "gap_median", "gap_cv",
              "night", "birth_spread", "jan1", "same_day_share", "inside_total", "inside_soft", "loosest_member",
              "inside_name", "outside_total", "margin", "evidence_bits", "evidence_net", "evidence_per_row"]
    names += ["file_" + kind + "_shared" for kind in IDS] + ["file_repeat"]
    return names


class Describer:
    def __init__(self, evidence):
        self.ev, t = evidence, evidence.table
        self.t = t
        n = t.n
        self.amount_rank = np.searchsorted(np.sort(t.amount), t.amount, "right") / n
        self.clock = t.t % 1440
        self.shared = {k: (t.count[k][t.code[k]] > 1).mean() for k in IDS}
        self.repeat = (t.count["person"][t.code["person"]] > 1).mean()
        self.sizes = {k: np.sort(t.count[k][t.count[k] > 1]) for k in IDS}
        self.raw = {k: np.unique(np.array(t.raw[k]), return_inverse=True)[1].ravel() for k in IDS}
        self.linked = np.any([t.count[k][t.code[k]] > 1 for k in IDS], axis=0)
        self.linked_t = t.t[self.linked]
        self.jan1 = (t.dob[:, 1] == 1) & (t.dob[:, 2] == 1)
        self.names = feature_names()

    def one(self, c):
        t, ev, n, m = self.t, self.ev, self.t.n, len(c)
        out = [m]
        person, pc = np.unique(t.code["person"][c], return_counts=True)
        out += [len(person) / m, pc.max() / m]
        distinct = {k: len(np.unique(t.code[k][c])) for k in IDS}
        out += [distinct["account"] / len(person), distinct["sim"] / len(person), distinct["device"] / len(person)]

        linked, kinds, evidence = np.zeros(m, bool), 0, 0.0
        for kind in IDS:
            v, inv, k = np.unique(t.code[kind][c], return_inverse=True, return_counts=True)
            repeat = k[inv.ravel()] > 1
            linked |= repeat
            kinds += bool(repeat.any())
            outside = (t.count[kind][v] - k).sum()
            # How many other values in this file are shared by as many rows: is this a habit here, or an exception?
            peers = len(self.sizes[kind]) - np.searchsorted(self.sizes[kind], k.max()) if k.max() > 1 else 0
            out += [k.max() / m, len(v) / m, np.log1p(outside) if repeat.any() else 0.0, repeat.mean(), np.log1p(peers),
                    len(np.unique(self.raw[kind][c])) / len(v)]
            evidence += (m - len(v)) * np.log2(n)

        pick = c if m <= 70 else c[np.linspace(0, m - 1, 70).astype(int)]
        box = np.ix_(pick, pick)
        p = len(pick)
        hard, total, soft, name = ev.hard[box], ev.total[box], ev.soft[box], ev.name_bits[box]
        pairs = p * (p - 1)
        when = np.sort(t.t[c])
        crowd = np.searchsorted(self.linked_t, when[-1], "right") - np.searchsorted(self.linked_t, when[0])
        inside = int(self.linked[c].sum())
        tight = (inside - 1) * np.log2(len(self.linked_t) / max(crowd, 1)) / m if inside > 1 else 0.0
        out += [linked.mean(), kinds, (hard > 0).sum() / pairs, tight]

        for h in HABITS:
            share, bits, kinds_of = top_value(t.code[h], t.count[h], c, n)
            out += [share, bits / m, kinds_of]
            if h in ("ifsc", "pin", "amount", "given", "dob"):
                evidence += bits

        gaps = np.diff(when)
        crowd = np.searchsorted(t.t, when[-1], "right") - np.searchsorted(t.t, when[0])
        burst = (m - 1) * np.log2(n / crowd)
        evidence += burst
        hour = self.clock[c]
        ages = t.dob_day[c] / 365.25
        out += [self.amount_rank[c].mean(), np.log(t.amount[c]).std(), np.log1p((when[-1] - when[0]) / 1440), m / crowd,
                burst / m, np.log1p(np.median(gaps)), gaps.std() / (gaps.mean() + 1e-6), (hour < 300).mean(), ages.std(),
                self.jan1[c].mean(), np.unique(t.t[c] // 1440, return_counts=True)[1].max() / m]

        mean_total = total.sum(1) / (p - 1)
        rest = ev.total[pick].sum(1) - ev.total[np.ix_(pick, c)].sum(1)
        near = ev.total[pick].copy()
        near[:, c] = -99
        reach = np.partition(near, -3, axis=1)[:, -3:].mean(1)
        net = evidence - m * np.log2(n * np.e / m)
        out += [mean_total.mean(), soft.sum() / pairs, mean_total.min(), name.sum() / pairs - np.trace(name) / pairs,
                rest.mean() / max(1, n - m), mean_total.mean() - reach.mean(), evidence, net, net / m]
        out += [self.shared[k] for k in IDS] + [self.repeat]
        return out

    def table(self, sets):
        return np.array([self.one(c) for c in sets], dtype=np.float32)
