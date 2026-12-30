"""Writes report/RESULTS.md from the saved measurements."""

import json
from pathlib import Path

# Turns the saved measurements into report/RESULTS.md, so no number in it is typed by hand.

R = Path("report")

# The saved measurements keep the names used when they were made; the page uses the memo's names.
NAMES = {
    "ours only": "Home", "shipped average": "Average (shipped)", "ours and outside": "Mixed",
    "benchmark, seeds 940-959": "Independent benchmark, seeds 940-959",
    "my styles, seeds 64-67": "Five styles, seeds 64-67",
    "ChatGPT suite, 12 unlocked types x2": "Outside generator, 12 open types x2",
    "small organiser-like rings": "Tiny rings of 3 to 5", "honest dispersed shops": "Shops serving many pin codes",
    "02_low_prevalence": "Low prevalence", "06_households": "Households sharing phones",
    "09_dense_local_market": "Dense local market",
}


def table(head, rows):
    line = lambda cells: "| " + " | ".join(str(c) for c in cells) + " |"
    return "\n".join([line(head), line(["---"] * len(head))] + [line(r) for r in rows])


def pct(v):
    return "%.1f%%" % (100 * v) if 0 < v < 0.01 else "%.0f%%" % (100 * v)


def unseen(d):
    rivals = list(next(iter(d.values()))["rivals"])
    rows = [[s, "%.1f" % v["ours"]["score"], pct(v["ours"]["recall"]), pct(v["ours"]["ring_precision"]),
             pct(v["ours"]["ring_recall"])] + [v["rivals"][r] for r in rivals] for s, v in d.items()]
    return table(["Style", "Score", "Recall at 2% FPR", "Ring precision", "Ring recall"] + rivals, rows)


def unseen_families(d):
    rows = [[s, f, pct(x["rows_caught"]), "%d of %d" % (round(x["rings_found"] * x["rings"]), x["rings"])]
            for s, v in d.items() for f, x in v["families"].items()]
    return table(["Style", "Attack family", "Applications caught", "Rings found"], rows)


def left_out(d):
    cells = lambda x: ["%.1f" % x["score"], pct(x["rows_caught"]), "%d of %d" % (round(x["rings_found"] * x["rings"]), x["rings"])]
    rows = [[f] + cells(v["held_out"]) + cells(v["trained_on"]) for f, v in d.items()]
    return table(["Family", "Score, never seen", "Applications caught", "Rings found", "Score, seen in training",
                  "Applications caught", "Rings found"], rows)


def testset(d):
    rows = [[k, "%.1f" % v["score"], pct(v["recall"]), pct(v["ring_precision"]), pct(v["ring_recall"])] for k, v in d.items()]
    return table(["Detector", "Score", "Recall at 2% FPR", "Ring precision", "Ring recall"], rows)


def replay(d):
    rows = [["Ring member number " + k.replace("-999", " and later"), pct(v[0]), v[1]] for k, v in d["by_place"].items()]
    rows += [["All ring members", pct(d["stopped_on_arrival"]), d["ring_members"]],
             ["Honest applicants (sample)", pct(d["honest_stopped"]), d["honest_sampled"]]]
    return table(["Who", "Stopped on arrival", "Count"], rows)


def choice(d):
    names = list(next(iter(d.values()))["models"])
    head = ["Files", "Count"] + ["%s: score (recall + ring precision + ring recall)" % NAMES[n] for n in names]
    cell = lambda x: "%.1f (%.1f + %.1f + %.1f)" % (x["score"], x["recall"], x["ring_precision"], x["ring_recall"])
    return table(head, [[NAMES[g], v["files"]] + [cell(v["models"][n]) for n in names] for g, v in d.items()])


def folds(d):
    rows = []
    for name in ("ours only", "ours and outside"):
        for part, label in (("our_files", "our files"), ("outside_files", "outside types never seen")):
            s = [r[name][part]["score"] for r in d]
            rows.append([NAMES[name], label, "%.1f" % (sum(s) / len(s)), "%.1f" % min(s)])
    return table(["Trained on", "Scored on", "Mean of 5 folds", "Worst fold"], rows)


def main():
    res, own, rep, fin, cv = (json.loads((R / f).read_text()) for f in ("results.json", "testset.json", "replay.json", "final.json", "cv.json"))
    text = """# Results

All numbers come from `evaluate.py`, `testset_report.py`, `replay.py`, `cv.py` and `compare.py`; `python tables.py`
writes this page.

## Which model ships

Five-fold cross-validation, split by whole file type: each fold holds out a fifth of our files and two or three of the
outside generator's twelve open file types. The home model learns from our files only, the mixed model from ours and the
outside generator's. These files are scored without the final step that joins pieces of a chain.

%s

Head-to-head on files none of the models trained on. The home model learned from our 500 files; the mixed model also
from 180 of the outside generator's files with honest counter-cases added; the shipped model averages the two. The
mixed model alone reports small pieces of long chains and honest shops spread over many pin codes as rings; the
average keeps most of its gain and less of that cost. Honest shops spread over many pin codes remain our weakest case.

%s

## Locked test

Three of the outside generator's fifteen file types were drawn at random before any training and run once, after the
shipped model was chosen. The home model is shown for reference.

%s

## Files in styles never used for training

Four files per style. We wrote these styles too, and fixed weaknesses after seeing an earlier batch, so this is a
development result and not a blind test. The files scored here use seeds 40-43 and the
whole detector. The head-to-head above uses four other files per style, seeds 64-67, so its average differs a little.

%s

%s

## One attack family left out

Separate small models, each trained on 20 files holding the other five families and tested on four files holding only
the sixth. The right half is the same test for a model trained on 20 files covering all six families. The model we ship saw
500 files with mixed habits, so this table describes the method and not that model. Scored
without the final step that joins pieces of a chain.

%s

## Our own test set

Made by the generator the detector was trained on, so our own score here has a home advantage.

%s

## Deciding as applications arrive

The same test set, replayed in time order. Each applicant is judged with only earlier applications in view, and stopped
if they rank in the top 3%% so far. The first 200 rows are skipped, because there is too little to compare with; three of
the 150 ring members fall there, which leaves 147.

%s

Worst time for one full pass over the file, five running at once: %.0f s.
""" % (folds(cv), choice(fin["compare"]), choice(fin["locked"]), unseen(res["unseen_styles"]), unseen_families(res["unseen_styles"]), left_out(res["left_out"]), testset(own),
       replay(rep), rep["seconds_worst"])
    (R / "RESULTS.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
