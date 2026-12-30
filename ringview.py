"""Writes the analyst's page: one card per suspected ring, as a single HTML file."""

import argparse
import json
from pathlib import Path

from rings.data import read_csv
from rings.detect import detect
from rings.explain import ring_story
from rings.tidy import tidy

# Builds the analyst's one-screen view as a single HTML file that opens without a server or a network.


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="testcases/applications.csv")
    ap.add_argument("--output", default="report/ringview.html")
    a = ap.parse_args()
    case, score, rings, chance = detect(tidy(read_csv(a.input)))
    stories = [ring_story(case, c, p, "G%03d" % (k + 1)) for k, (c, p) in enumerate(zip(rings, chance))]
    page = Path(__file__).with_name("ringview.template.html").read_text(encoding="utf-8")
    data = json.dumps(dict(total=case.table.n, rings=stories), ensure_ascii=False).replace("</", "<\\/")
    Path(a.output).write_text(page.replace("/*DATA*/null", data), encoding="utf-8")
    print(len(stories), "rings written to", a.output)


if __name__ == "__main__":
    main()
