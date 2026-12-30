"""Reads and runs the saved tree models with numpy alone."""

import json

import numpy as np

# Boosted trees trained offline with scikit-learn, stored as plain numbers and evaluated here with numpy alone, so the
# evaluation machine needs no model library and no pickle.


class Forest:
    """One boosted-tree model held as plain arrays."""
    def __init__(self, data):
        self.base, self.kind = data["base"], data["kind"]
        self.trees = [{k: np.array(v) for k, v in t.items()} for t in data["trees"]]

    def predict(self, x):
        x = np.asarray(x, dtype=np.float64)
        rows = np.arange(len(x))
        score = np.full(len(x), self.base)
        for t in self.trees:
            at = np.zeros(len(x), dtype=np.int64)
            while True:
                inner = ~t["leaf"][at]
                if not inner.any():
                    break
                go_left = x[rows, t["feature"][at]] <= t["threshold"][at]
                at = np.where(inner, np.where(go_left, t["left"][at], t["right"][at]), at)
            score += t["value"][at]
        return 1 / (1 + np.exp(-score)) if self.kind == "probability" else np.clip(score, 0, 1)


def export(model):
    """Turns a fitted scikit-learn model into plain numbers."""
    trees = []
    for (p,) in model._predictors:
        nd = p.nodes
        cut = np.where(np.isfinite(nd["num_threshold"]), nd["num_threshold"], 1e300)
        trees.append(dict(feature=nd["feature_idx"].tolist(), threshold=cut.tolist(),
                          left=nd["left"].tolist(), right=nd["right"].tolist(), leaf=(nd["is_leaf"] == 1).tolist(),
                          value=[round(float(v), 7) for v in nd["value"]]))
    kind = "probability" if hasattr(model, "classes_") else "number"
    return dict(base=float(np.ravel(model._baseline_prediction)[0]), kind=kind, trees=trees)


class Average:
    """Two models trained on different simulated worlds, each with blind spots of its own; their chances are averaged.
    """
    def __init__(self, forests):
        self.forests = forests

    def predict(self, x):
        return np.mean([f.predict(x) for f in self.forests], axis=0)


def save(path, heads, facts, row_facts, made):
    """Writes the models with the names of the facts they expect."""
    with open(path, "w") as f:
        json.dump(dict(made=made, facts=facts, row_facts=row_facts, heads=heads), f, separators=(",", ":"))


def load(path, facts, row_facts):
    """A model read against the wrong columns still returns numbers, so the column names travel with it."""
    with open(path) as f:
        saved = json.load(f)
    if saved.get("facts") != list(facts) or saved.get("row_facts") != list(row_facts):
        raise ValueError("%s was trained on different facts; run train.py again" % path)
    return {k: Average([Forest(x) for x in v]) if isinstance(v, list) else Forest(v) for k, v in saved["heads"].items()}
