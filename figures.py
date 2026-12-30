"""Computes the network pictures used in the memo and the deck."""

import json
from pathlib import Path

import numpy as np

from viz.scene import make_file, scene
from make_testset import PLAN

# The network picture used on the memo cover and the deck's dark slides, computed from the submitted test set. Every
# dot is a real application that shares a phone, SIM or account with another one; the 4,000-odd that share nothing
# are left out.


def dump(s, path):
    nodes = s["nodes"]
    out = dict(
        width=s["width"], height=s["height"], alone=s["alone"], n=s["n"], score=s["score"],
        nodes=[[n["x"], n["y"], 1 if n["ring"] else 0] for n in nodes],
        edges=[[a, b] for a, b, k in s["edges"] if k != "ifsc"],
        rings=[],
    )
    for r in s["reported"]:
        p = np.array([[nodes[i]["x"], nodes[i]["y"]] for i in r["members"]])
        c = p.mean(0)
        out["rings"].append([round(float(c[0]), 2), round(float(c[1]), 2),
                             round(float(np.linalg.norm(p - c, axis=1).max()) + 1.4, 2), 1 if r["ok"] else 0])
    Path(path).write_text(json.dumps(out), encoding="utf-8")
    print(path, len(out["nodes"]), "dots,", len(out["rings"]), "reported rings, score", round(s["score"]["score"], 1))


def main():
    records, truth = make_file(2026, {}, PLAN)
    dump(scene(records, truth, aspect=2.0), "report/typst/net.json")
    # The lab's "crowded villages" preset: many roaming shops, and families who also use them.
    crowded = dict(n=3000, shops=30, shop_size=[6, 80], local=0.2, household=0.1, overlap=0.3)
    records, truth = make_file(2026, crowded, PLAN)
    dump(scene(records, truth, seed=2026, aspect=1.5), "report/typst/crowded.json")


if __name__ == "__main__":
    main()
