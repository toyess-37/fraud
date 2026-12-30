"""The lab's local web server: makes files, runs the detector and serves the page."""

import argparse
import csv
import io
import json
import os
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")

from rings import trees
from rings.decide import ROW_NAMES
from rings.describe import feature_names
from viz.scene import FAMILIES, KNOBS, make_file, scene
from make_testset import PLAN
from sim.world import REALISTIC

# A local workbench: turn the generator's knobs, run the real detector on the file it makes, and look at what was
# caught and what was not. Only this machine can reach it. Run: python lab.py

PAGE = Path(__file__).with_name("viz") / "lab.html"
MODELS = Path(__file__).with_name("models")
busy = threading.Lock()
loaded = {}


def model_choices():
    # Every model file in models/. A file holding two models (as heads.json does) is offered as their average and as
    # each one alone, so their difference can be seen. Anything saved by train.py, under any name, shows up here.
    out = []
    for f in sorted(MODELS.glob("*.json")):
        try:
            heads = json.loads(f.read_text())["heads"]
        except (ValueError, KeyError):
            continue
        pairs = isinstance(heads["match"], list)
        if f.name == "heads.json" and pairs:
            out += [("heads.json", None, "Shipped: average of both models"), ("heads.json", 0, "Home model only"),
                    ("heads.json", 1, "Mixed model only")]
        elif pairs:
            out += [(f.name, None, f.stem + ": average"), (f.name, 0, f.stem + ": first"), (f.name, 1, f.stem + ": second")]
        else:
            out.append((f.name, None, f.stem))
    return out


def heads_for(label):
    for name, which, text in model_choices():
        if text == label:
            break
    else:
        return None
    if label not in loaded:
        saved = json.loads((MODELS / name).read_text())
        if saved.get("facts") != list(feature_names()) or saved.get("row_facts") != list(ROW_NAMES):
            raise ValueError("%s was trained on different facts than this code computes" % name)
        pick = lambda v: (trees.Average([trees.Forest(x) for x in v]) if which is None else trees.Forest(v[which])) \
            if isinstance(v, list) else trees.Forest(v)
        loaded[label] = {k: pick(v) for k, v in saved["heads"].items()}
    return loaded[label]


def answers_of(text):
    # Output of any detector in the contest format: application_id, fraud_score, ring_id.
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        out[r["application_id"].strip()] = (float(r.get("fraud_score") or 0), (r.get("ring_id") or "").strip())
    return out


def defaults():
    knobs = {k: (list(REALISTIC[k]) if k == "shop_size" else REALISTIC[k]) for k in KNOBS}
    knobs["n"] = 3000
    return dict(knobs=knobs, plan=[list(p) for p in PLAN], families=FAMILIES, seed=2026,
                models=[t for _, _, t in model_choices()])


def own_file(body):
    # A file someone made elsewhere, with its labels if they have them.
    records = [{k: (v or "").strip() for k, v in r.items() if k} for r in csv.DictReader(io.StringIO(body["applications"]))]
    truth = None
    if body.get("labels"):
        ring = {r["application_id"]: r["ring_id"] for r in csv.DictReader(io.StringIO(body["labels"])) if r.get("ring_id")}
        truth = {r["application_id"]: dict(ring=ring.get(r["application_id"], ""), family=ring.get(r["application_id"], ""),
                                           story="ring" if r["application_id"] in ring else "")
                 for r in records}
    return records, truth


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/defaults":
            self.send(200, defaults())
        else:
            self.send(404, {"error": "not found"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with busy:
                if self.path == "/run":
                    records, truth = make_file(int(body["seed"]), body["knobs"], body["plan"])
                elif self.path == "/file":
                    records, truth = own_file(body)
                else:
                    return self.send(404, {"error": "not found"})
                # The page sends the shape of its canvas so the picture fills it.
                aspect = min(3.0, max(0.6, float(body.get("aspect", 1.6))))
                answers = answers_of(body["answers"]) if body.get("answers") else None
                heads = None if answers else heads_for(body.get("model", ""))
                out = scene(records, truth, seed=int(body.get("seed", 0)), aspect=aspect, heads=heads, answers=answers)
                out["model"] = "answers from " + body.get("answers_name", "scores.csv") if answers else body.get("model") or "Shipped"
                self.send(200, out)
        except Exception as e:
            self.send(400, {"error": "%s: %s" % (type(e).__name__, e)})

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = "http://127.0.0.1:%d/" % a.port
    print("Lab running at", url, "(Ctrl+C to stop)")
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
