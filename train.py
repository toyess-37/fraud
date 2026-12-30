import argparse
import hashlib
import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "2")

import pickle
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from rings import trees
from rings.decide import RISING, ROW_NAMES, keep_best, row_features
from rings.describe import feature_names
from rings.detect import MODEL, Case
from sim.counter import counter_cases
from sim.crews import FAMILIES, fill, improvised, named, plain, plain_recipes
from sim.files import as_records
from sim.world import REALISTIC, World


def source_version():
    # Saved features are only valid for the code that made them, so the code is part of the folder name.
    here = Path(__file__).resolve().parent
    files = sorted((here / "sim").glob("*.py")) + [here / "rings" / f for f in (
        "data.py", "evidence.py", "propose.py", "describe.py", "decide.py")] + [here / "train.py"]
    return hashlib.sha256(b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in files)).hexdigest()[:12]


CACHE = Path(os.environ.get("RING_CACHE", "cache")) / source_version()


# ChatGPT's benchmark generator (sim/chatgpt_suite.py) has fifteen file types. Three were drawn at random and never
# trained on, so they stay a fair test: random.Random(2026).sample(range(15), 3).
LOCKED = {"02_low_prevalence", "06_households", "09_dense_local_market"}


def suite_kinds():
    from sim import chatgpt_suite
    return ["suite " + p[0] for p in chatgpt_suite.PROFILES if p[0] not in LOCKED]


def suite_world(kind, seed, counter=False):
    from sim import chatgpt_suite as g
    profile = next(p for p in g.PROFILES if "suite " + p[0] == kind)
    rows = g.build(profile, seed, 1)
    if counter:
        rows = counter_cases(rows, seed)
    records = [{k: a[k] for k in g.FIELDS} for a in rows]
    rings = {a["application_id"]: a["ring_id"] for a in rows if a["ring_id"]}
    family = {a["application_id"]: a["family"] for a in rows if a["ring_id"]}
    return records, rings, family


def make_world(kind, seed):
    if kind.startswith("suite"):
        return suite_world(kind, seed, counter=True)
    # "mix": a random background with rings from the whole grammar. Any other kind is one named family on its own.
    w = World(seed, REALISTIC if kind != "mix" and seed % 2 else None)
    r = w.rng
    if kind == "mix" and seed % 5 < 2:
        choose = plain(plain_recipes(r))
    elif kind == "mix":
        share = r.choice([0.0, 0.3, 0.6])
        choose = lambda size: named(str(r.choice(list(FAMILIES))), size if r.random() < 0.3 else None) \
            if r.random() < share else improvised
    else:
        choose = lambda size: named(kind)
    while True:
        rows = w.build(fill(w, choose))
        if 0.02 <= sum(bool(x["ring"]) for x in rows) / len(rows) <= 0.1:
            break
    records, rings = as_records(rows, w.style["start"])
    family = {"A%05d" % (i + 1): x["family"] for i, x in enumerate(rows) if x["ring"]}
    return records, rings, family


def prepare(job):
    kind, seed = job
    path = CACHE / ("%s-%d.pkl" % (kind.replace(" ", "_"), seed))
    if path.exists():
        return path
    records, rings, family = make_world(kind, seed)
    return store(records, rings, family, path)


def store(records, rings, family, path):
    case = Case(records)
    truth = np.array([rings.get(i, "") for i in case.table.ids])
    iou, purity = label(case.sets, truth)
    with open(path, "wb") as f:
        pickle.dump(dict(sets=case.sets, source=case.source, facts=case.facts, context=case.context, truth=truth,
                         iou=iou, purity=purity, family=np.array([family.get(i, "") for i in case.table.ids])), f)
    return path


def label(sets, truth):
    names, code = np.unique(truth, return_inverse=True)
    sizes = np.bincount(code)
    honest = int(np.flatnonzero(names == "")[0])
    iou, purity = np.zeros(len(sets), np.float32), np.zeros(len(sets), np.float32)
    for i, c in enumerate(sets):
        k = np.bincount(code[c], minlength=len(names)).astype(float)
        purity[i] = 1 - k[honest] / len(c)
        k[honest] = 0
        iou[i] = (k / (sizes + len(c) - k)).max()
    return iou, purity


def load(paths):
    out = []
    for p in paths:
        with open(p, "rb") as f:
            out.append(SimpleNamespace(**pickle.load(f)))
    return out


def fit_clusters(cases, seed=0):
    from sklearn.ensemble import HistGradientBoostingClassifier as C, HistGradientBoostingRegressor as R
    rng = np.random.default_rng(seed)
    x, iou, purity, weight = [], [], [], []
    for c in cases:
        hot = (c.iou > 0.1) | (c.purity > 0.3)
        cold = np.flatnonzero(~hot)
        some = rng.choice(cold, size=min(len(cold), 1500), replace=False)
        pick = np.concatenate([np.flatnonzero(hot), some])
        x.append(c.facts[pick])
        iou.append(c.iou[pick])
        purity.append(c.purity[pick])
        weight.append(np.concatenate([np.ones(hot.sum()), np.full(len(some), len(cold) / max(1, len(some)))]))
    x, iou, purity, weight = np.concatenate(x), np.concatenate(iou), np.concatenate(purity), np.concatenate(weight)
    opts = dict(max_iter=260, learning_rate=0.07, max_leaf_nodes=24, min_samples_leaf=60, l2_regularization=5.0,
                max_features=0.4, early_stopping=False, random_state=seed)
    return dict(match=C(**opts).fit(x, iou >= 0.5, sample_weight=weight),
                iou=R(**opts).fit(x, iou, sample_weight=weight), purity=R(**opts).fit(x, purity, sample_weight=weight))


def portable(models):
    return {k: trees.Forest(trees.export(m)) for k, m in models.items()}


def rows_of(case, heads):
    match, iou, purity = (heads[k].predict(case.facts) for k in ("match", "iou", "purity"))
    kept = keep_best(case.sets, 0.5 * match + 0.5 * iou)
    return row_features(case.context, case.sets, match, iou, purity, kept)


def fit(cases, seed=0):
    # The row head learns from cluster scores made by heads that had not seen that world, as it will at run time.
    from sklearn.ensemble import HistGradientBoostingClassifier as C
    halves = cases[::2], cases[1::2]
    x, y = [], []
    for a, b in (halves, halves[::-1]):
        heads = portable(fit_clusters(a, seed))
        x += [rows_of(c, heads) for c in b]
        y += [c.truth != "" for c in b]
    up = [int(k in RISING) for k in ROW_NAMES]
    row = C(monotonic_cst=up, max_iter=150, learning_rate=0.06, max_leaf_nodes=16, min_samples_leaf=80, l2_regularization=5.0,
            early_stopping=False, random_state=seed).fit(np.concatenate(x), np.concatenate(y))
    return dict(fit_clusters(cases, seed), row=row)


def training_jobs(worlds, suite):
    jobs = [("mix", s) for s in range(1000, 1000 + worlds)]
    return jobs + [(k, 30000 + 100 * i + j) for i, k in enumerate(suite_kinds()) for j in range(suite)]


def prepare_all(jobs, workers=5):
    CACHE.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(workers) as pool:
        return list(pool.map(prepare, jobs))


def main():
    import sklearn
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=500)
    ap.add_argument("--suite", type=int, default=15, help="files per unlocked file type of the outside generator")
    a = ap.parse_args()
    t = time.time()
    jobs = training_jobs(a.worlds, a.suite)
    paths = prepare_all(jobs)
    print("worlds ready", round(time.time() - t), "s")
    # One model learns from our worlds alone, the other from ours and the outside generator's. Each picks up habits of
    # the worlds it saw (see README), and the average of the two did better on unseen files than either.
    ours = fit(load([p for j, p in zip(jobs, paths) if j[0] == "mix"]))
    both = fit(load(paths)) if a.suite else ours
    MODEL.parent.mkdir(exist_ok=True)
    trees.save(MODEL, {k: [trees.export(ours[k]), trees.export(both[k])] for k in ours}, feature_names(), ROW_NAMES,
               dict(code=source_version(), first_seed=1000, worlds=a.worlds, outside_files=a.suite, locked=sorted(LOCKED), numpy=np.__version__, scikit_learn=sklearn.__version__))
    print("saved", MODEL, round(MODEL.stat().st_size / 1e6, 1), "MB", round(time.time() - t), "s")


if __name__ == "__main__":
    main()
