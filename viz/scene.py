"""Lays out one file as a picture: who shares what, which rows are rings, what was reported."""

import time
from collections import Counter, defaultdict

import numpy as np

from rings.detect import Case, detect
from rings.explain import ring_story
from score import contest_score
from sim.crews import named
from sim.files import as_records
from sim.world import REALISTIC, World

# Turns one generated file into something you can look at: who shares what with whom, which rows are rings, which
# rings the detector reported, and where the two disagree. Used by lab.py and by figures.py.

FAMILIES = ["one till", "reset farm", "relay", "branch camp", "shop cover", "slow drip"]
KNOBS = ("n", "household", "repeat", "shops", "shop_size", "workplaces", "local", "overlap", "passed_on", "id_form")


def make_file(seed, knobs, plan):
    style = dict(REALISTIC)
    for k in KNOBS:
        if k in knobs:
            style[k] = tuple(knobs[k]) if k == "shop_size" else knobs[k]
    w = World(seed, style)
    rows = w.build([named(f, int(size)) for f, size in plan])
    records, _ = as_records(rows, style["start"])
    truth = {r["application_id"]: dict(ring=x["ring"], family=x["family"], story=x["story"]) for r, x in zip(records, rows)}
    return records, truth


class Joiner:
    def __init__(self, n):
        self.up = list(range(n))

    def find(self, a):
        while self.up[a] != a:
            self.up[a] = self.up[self.up[a]]
            a = self.up[a]
        return a

    def join(self, a, b):
        self.up[self.find(a)] = self.find(b)


def jaccard(a, b):
    return len(a & b) / len(a | b)


def spring(m, edges, rng, steps=90):
    # Fruchterman and Reingold: linked rows pull together, every pair pushes apart.
    if m == 1:
        return np.zeros((1, 2))
    steps = steps if m < 300 else 45
    p = rng.normal(0, 1, (m, 2)) * np.sqrt(m)
    k = 1.0
    heat = np.sqrt(m)
    e = np.array(edges, dtype=int).reshape(-1, 2)
    for s in range(steps):
        d = p[:, None, :] - p[None, :, :]
        dist = np.maximum(np.linalg.norm(d, axis=2), 0.01)
        push = (d / dist[..., None] * (k * k / dist)[..., None]).sum(1)
        if len(e):
            v = p[e[:, 0]] - p[e[:, 1]]
            dv = np.maximum(np.linalg.norm(v, axis=1), 0.01)
            f = v / dv[:, None] * (dv * dv / k)[:, None]
            np.add.at(push, e[:, 0], -f)
            np.add.at(push, e[:, 1], f)
        push -= p * 0.05
        size = np.maximum(np.linalg.norm(push, axis=1), 1e-9)
        p += push / size[:, None] * np.minimum(size, heat)[:, None]
        heat *= 0.95
    return p - p.mean(0)


def scene(records, truth=None, seed=0, aspect=1.6, heads=None, answers=None):
    truth = truth or {}
    t0 = time.time()
    if answers is None:
        case, score, rings, chance = detect(records, heads)
    else:
        # Another detector's output (application_id, fraud_score, ring_id): drawn the same way, nothing of ours is run
        # except the reading of the file, which the pictures and ring sentences need.
        case = Case(records)
        ids = case.table.ids
        score = np.array([float(answers.get(a, (0.0, ""))[0]) for a in ids])
        by = defaultdict(list)
        for r, a in enumerate(ids):
            g = answers.get(a, (0.0, ""))[1]
            if g:
                by[g].append(r)
        rings = [m for m in by.values() if len(m) > 1]
        chance = [float(np.mean(score[m])) for m in rings]
    secs = time.time() - t0
    t = case.table
    n = t.n
    info = [truth.get(a, {}) for a in t.ids]
    label = np.array([x.get("ring", "") for x in info])
    result = contest_score(score, rings, label) if truth else None

    honest = np.sort(score[label == ""])[::-1] if truth else np.sort(score)[::-1]
    bar = honest[int(np.floor(0.02 * len(honest)))] if len(honest) else 1.0
    rank = np.argsort(np.argsort(-score)) / max(1, n - 1)

    real = defaultdict(set)
    for r, g in enumerate(label):
        if g:
            real[g].add(r)
    found = [set(c) for c in rings]
    pred_of = {r: k for k, c in enumerate(found) for r in c}

    # Groups: rows that share a phone, SIM or account, or sit in one ring, real or reported.
    J = Joiner(n)
    for kind in ("device", "sim", "account"):
        first = {}
        for r in range(n):
            c = t.code[kind][r]
            if t.count[kind][c] > 1:
                if c in first:
                    J.join(r, first[c])
                else:
                    first[c] = r
    for members in list(real.values()) + found:
        m = sorted(members)
        for r in m[1:]:
            J.join(r, m[0])
    groups = defaultdict(list)
    for r in range(n):
        groups[J.find(r)].append(r)
    groups = sorted((sorted(g, key=lambda r: t.t[r]) for g in groups.values() if len(g) > 1), key=len, reverse=True)

    rng = np.random.default_rng(seed)
    laid, edges = [], []
    for g in groups:
        at = {r: i for i, r in enumerate(g)}
        drawn, pull = [], []
        for kind in ("device", "sim", "account", "ifsc"):
            by = defaultdict(list)
            for r in g:
                by[t.code[kind][r]].append(r)
            for v in by.values():
                if kind == "ifsc" and not (len(v) > 1 and any(label[r] or r in pred_of for r in v)):
                    continue
                for b in v[1:]:
                    drawn.append((at[v[0]], at[b], kind))
        for members in list(real.values()) + found:
            m = [at[r] for r in g if r in members]
            pull += list(zip(m, m[1:]))
        p = spring(len(g), [(a, b) for a, b, _ in drawn] + pull, rng)
        laid.append((g, p, float(np.linalg.norm(p, axis=1).max()) + 1.2))
        edges += [[g[a], g[b], k] for a, b, k in drawn]

    # Shelf packing, biggest first, into a box of the requested shape.
    area = sum((2 * rad) ** 2 for _, _, rad in laid)
    width = max(2 * max((rad for _, _, rad in laid), default=1), float(np.sqrt(area * aspect)))
    nodes, boxes = {}, []
    x0 = y0 = row_h = 0.0
    for gi, (g, p, rad) in enumerate(laid):
        if x0 + 2 * rad > width and x0 > 0:
            x0, y0, row_h = 0.0, y0 + row_h, 0.0
        cx, cy = x0 + rad, y0 + rad
        x0 += 2 * rad
        row_h = max(row_h, 2 * rad)
        boxes.append(dict(x=round(cx, 2), y=round(cy, 2), r=round(rad, 2), size=len(g)))
        for i, r in enumerate(g):
            nodes[r] = (gi, cx + p[i, 0], cy + p[i, 1])

    ids = sorted(nodes, key=lambda r: t.t[r])
    slot = {r: i for i, r in enumerate(ids)}
    rec = t.records
    out_nodes = []
    for r in ids:
        g, x, y = nodes[r]
        q = rec[r]
        out_nodes.append(dict(
            x=round(float(x), 2), y=round(float(y), 2), g=g, id=q["application_id"], name=q["name"], dob=q["dob"],
            ts=q["ts"][:16].replace("T", " "), pin=q["pin_code"], ifsc=q["ifsc"], amount=q["amount"],
            device=q["device_id"][-6:], sim=q["sim_hash"][-6:], account=q["payout_account_hash"][-6:],
            ring=info[r].get("ring", ""), family=info[r].get("family", ""), story=info[r].get("story", ""),
            pred=("G%03d" % (pred_of[r] + 1)) if r in pred_of else "", score=round(float(score[r]), 4),
            rank=round(float(rank[r]), 4), flagged=bool(score[r] > bar)))

    reported = []
    for k, (c, p) in enumerate(zip(found, chance)):
        best = max(((jaccard(c, s), g) for g, s in real.items()), default=(0.0, ""))
        story = ring_story(case, c, p, "G%03d" % (k + 1))
        reported.append(dict(id="G%03d" % (k + 1), chance=round(float(p), 3), size=len(c), match=best[1],
                             jaccard=round(best[0], 3), ok=best[0] >= 0.5, headline=story["headline"], sub=story["sub"],
                             members=[slot[r] for r in c if r in slot]))
    actual = []
    for g, s in sorted(real.items(), key=lambda kv: int(kv[0][1:])):
        best = max((jaccard(s, c) for c in found), default=0.0)
        fam = Counter(info[r].get("family", "") for r in s).most_common(1)[0][0]
        actual.append(dict(id=g, family=fam, size=len(s), jaccard=round(best, 3), found=best >= 0.5,
                           caught=round(float(np.mean([score[r] > bar for r in s])), 3),
                           members=[slot[r] for r in s if r in slot]))

    stories = Counter(x.get("story", "") or "unknown" for x in info)
    return dict(n=n, secs=round(secs, 1), score=result, groups=boxes, nodes=out_nodes,
                edges=[[slot[a], slot[b], k] for a, b, k in edges], reported=reported, actual=actual,
                alone=n - len(out_nodes), stories=dict(stories), width=round(width, 1), height=round(y0 + row_h, 1))
