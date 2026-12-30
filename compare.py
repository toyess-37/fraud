"""Compares saved models on files none of them trained on, and runs the locked test."""

import os

for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(v, "2")

import argparse
import importlib.util
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from evaluate import per_family
from rings import trees
from rings.detect import Case, judge
from score import contest_score
from sim.crews import named, run_crew
from sim.files import as_records
from sim.strangers import STYLES
from sim.world import REALISTIC, World
from train import LOCKED, suite_kinds, suite_world

# Head-to-head of saved models on files none of them trained on, and the one-time run on the three locked file types.
#   python compare.py open ours=models/a.json both=models/a.json+models/b.json
#   python compare.py locked shipped=models/heads.json
# "a.json+b.json" averages two models, as the shipped one does. A file that already holds two models (heads.json) is
# averaged too. The ChatGPT benchmark group needs blind/rival_benchmark.py, which is not shipped; without it that group
# is left out and everything else still runs.

BENCHMARK = Path("blind/rival_benchmark.py")


def bench(seed):
    spec = importlib.util.spec_from_file_location("rival_benchmark", BENCHMARK)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rows = m.rival(seed)
    ring = {r["application_id"]: r.pop("ring") for r in rows}
    kinds = ["account", "identity", "branch", "phone"]
    family = {k: kinds[(int(v[1:]) - 2) % 4] for k, v in ring.items() if v}
    records = [{a: str(b) for a, b in r.items()} for r in rows]
    return records, {k: v for k, v in ring.items() if v}, family


def ours(style, families, seed, farm=False, small=False):
    w = World(seed, style)
    crews = [named(f) for f in families]
    if farm:
        spec = dict(size=20, family="phone ring", device="one", sim="fresh", account="fresh", who="strangers",
                    where="anywhere", branch="any", amount="honest", when=("any", 0))
        crews = [lambda w, h: run_crew(w, h, spec)] * 3 + crews
    if small:
        r, crews = w.rng, []
        for i in range(30):
            k = ("account", "phone", "edits")[i % 3]
            spec = dict(size=int(r.integers(3, 6)), family="small " + k, device="fresh" if k == "account" else "one",
                        sim="fresh", account="one" if k == "account" else "fresh",
                        who="edits" if k == "edits" else "strangers", where="anywhere", branch="any", amount="honest",
                        when=("cadence", float(r.uniform(8, 130))))
            crews.append(lambda w, h, spec=spec: run_crew(w, h, spec))
    rows = w.build(crews)
    records, ring = as_records(rows, style["start"])
    return records, ring, {"A%05d" % (i + 1): x["family"] for i, x in enumerate(rows) if x["ring"]}


def make(group, arg):
    if group.startswith("ChatGPT benchmark"):
        return bench(arg)
    if group.startswith("my styles"):
        return STYLES[arg[0]](arg[1])
    if group.startswith("ChatGPT suite") or group.startswith("LOCKED: "):
        return suite_world(arg[0], arg[1])
    if group == "small organiser-like rings":
        return ours(REALISTIC, [], arg, small=True)
    if group == "honest dispersed shops":
        return ours(dict(REALISTIC, shops=30, shop_size=(12, 45), local=0.0), ["branch camp", "reset farm", "one till"], arg)
    raise ValueError(group)


def load(spec):
    forests = []
    for path in spec.split("+"):
        heads = json.loads(Path(path).read_text())["heads"]
        forests.append({k: [trees.Forest(x) for x in (v if isinstance(v, list) else [v])] for k, v in heads.items()})
    return {k: trees.Average([f for h in forests for f in h[k]]) for k in forests[0]}


def job(task):
    group, arg, models = task
    if group.startswith("ChatGPT suite"):
        assert arg[0] not in LOCKED
    records, ring, family = make(group, arg)
    case = Case(records)
    case.truth = np.array([ring.get(i, "") for i in case.table.ids])
    case.family = np.array([family.get(i, "") for i in case.table.ids])
    real = [set(np.flatnonzero(case.truth == g)) for g in set(case.truth) - {""}]
    out = {}
    for name, spec in models.items():
        score, rings, _ = judge(case, load(spec))
        score = np.round(score, 9)
        wrong = sum(not any(len(set(c) & t) / len(set(c) | t) >= 0.5 for t in real) for c in rings)
        out[name] = (contest_score(score, rings, case.truth), wrong,
                     {k: tuple(v) for k, v in per_family(score, rings, case).items()})
    return group, out


def tasks(locked):
    if locked:
        return [("LOCKED: " + k, ("suite " + k, 50000 + 100 * i + j)) for i, k in enumerate(sorted(LOCKED)) for j in range(5)]
    out = []
    if BENCHMARK.exists():
        out += [("ChatGPT benchmark, seeds 940-959", s) for s in range(940, 960)]
    else:
        print("%s not found, so the ChatGPT benchmark group is left out" % BENCHMARK)
    out += [("my styles, seeds 64-67", (s, k)) for s in STYLES for k in range(64, 68)]
    out += [("ChatGPT suite, 12 unlocked types x2", (k, 41000 + 100 * i + j)) for i, k in enumerate(suite_kinds())
            for j in range(2)]
    out += [("small organiser-like rings", k) for k in range(101, 105)]
    out += [("honest dispersed shops", k) for k in range(131, 135)]
    return out


def main():
    ap = argparse.ArgumentParser(description="Compare saved models on files none of them trained on.")
    ap.add_argument("mode", choices=["open", "locked"])
    ap.add_argument("models", nargs="+", metavar="name=model.json[+other.json]")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if any("=" not in m for m in a.models):
        ap.error("each model is given as name=path")
    models = dict(m.split("=", 1) for m in a.models)
    for spec in models.values():
        for path in spec.split("+"):
            if not Path(path).exists():
                ap.error("no such model file: " + path)

    results = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for group, out in pool.map(job, [(g, x, models) for g, x in tasks(a.mode == "locked")]):
            results.setdefault(group, []).append(out)

    every = {n: [] for n in models}
    for group, files in results.items():
        line = "%-38s %2d files" % (group, len(files))
        for n in models:
            s = [f[n][0] for f in files]
            every[n] += [x["score"] for x in s]
            line += " | %s %.1f = recall %.1f + prec %.1f + ringrec %.1f" % (
                n, np.mean([x["score"] for x in s]), 50 * np.mean([x["recall"] for x in s]),
                25 * np.mean([x["ring_precision"] for x in s]), 25 * np.mean([x["ring_recall"] for x in s]))
        print(line)
        found = {}
        for f in files:
            for n in models:
                for fam, cell in f[n][2].items():
                    found.setdefault(fam, {}).setdefault(n, np.zeros(4))
                    found[fam][n] += np.array(cell)
        print("      rings found:", {fam: " / ".join("%s %d of %d" % (n, d[n][2], d[n][3]) for n in models)
                                     for fam, d in found.items()})

    names = list(models)
    if len(names) == 2:
        x, y = np.array(every[names[0]]), np.array(every[names[1]])
        print("all files: %s %.2f, %s %.2f; %s better in %d, worse in %d of %d" % (
            names[0], x.mean(), names[1], y.mean(), names[1], (y > x + 1e-9).sum(), (y < x - 1e-9).sum(), len(x)))


if __name__ == "__main__":
    main()
