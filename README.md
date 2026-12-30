# One Person, Many Phones

PS-02, Build for Billions. Team claudemaxxers (TB-102): Chinmay Pankaj Torvi, Himanshu, Taes Padhihary

Finds groups of loan applications that are really one person or one crew, and leaves alone the families, shops and
co-workers who share phones and banks for ordinary reasons.

| Tested on | This detector | Starter-kit baseline |
| --- | --- | --- |
| 15 files of three types locked away before training, run once at the end | **99.3** | not run |
| Our own submitted test set | **97.7** | 9.1 |
| Five styles from a separate generator (they guided our fixes, so not a blind test) | **93.3** | 37.9 |

Scores are out of 100, by the contest's formula. The weakest case is honest shops that serve many villages: 75. All
results, including what we miss, are in [report/RESULTS.md](report/RESULTS.md).

![The ring view: nine applications that look like one person](report/ringview.png)

Read more: [memo](report/memo.pdf), [slides](report/deck.pdf), [assumptions and sources](report/ASSUMPTIONS.md).

## Run

```bash
pip install -r requirements.txt
python run.py --input applications.csv --output scores.csv
```

`scores.csv` has one row per application:

| Column | Meaning |
| --- | --- |
| `application_id` | copied from the input |
| `fraud_score` | 0 to 1, higher is more suspicious. Use it to rank applications; it is not a probability |
| `ring_id` | `G001`, `G002` and so on for members of a suspected ring, otherwise empty |

A 5,000-row file takes 15 to 45 seconds on a laptop. Our latency budget is two minutes per decision: up to one minute
waiting for the next pass, then the pass itself. That is a design target worked out from the run time, not a measured
service.

Two pages for people:

```bash
python ringview.py --input applications.csv --output ringview.html     # one card per ring, for an analyst
python lab.py                                                           # the lab, at http://127.0.0.1:8765
```

## The lab

Change the world the detector works in and see what it catches. Only your own machine can reach the page.

- **Make a file:** set the honest crowd (families, shops, workplaces), the crews and the id format, then press Run.
- **See the result:** everyone who shares a phone, SIM or account is drawn, with the rings it reported and the ones it
  missed. Click a cluster to read its rows.
- **Compare runs:** each run stays in a strip at the bottom. The Model menu switches between the shipped average, either
  of its two models, and any other model in `models/`.
- **Bring your own:** open an `applications.csv` (with `labels.csv` if you have it), or another detector's `scores.csv`
  to see its answers drawn the same way.

## How it works

1. **Compare.** Each pair of applications is scored by how rarely a random pair in the same file looks this alike.
2. **Propose.** About 6,000 overlapping groups that might be rings.
3. **Judge.** Small tree models score 79 facts about each group. The shipped model averages two: one trained on our 500
   simulated files, one also on 180 files from a generator ChatGPT wrote.
4. **Report.** Keep the best of each overlapping pile, and report rings only while one more is expected to raise the
   score.
5. **Repair.** Join the pieces of long chains, and add complete groups of strangers on one phone that narrowly missed.

Families, returning customers, form-filling shops and co-workers are part of the training files, so sharing alone is not
treated as fraud. The [memo](report/memo.pdf) explains each step, with the formulas and the tests behind them.

ChatGPT proposed the shared-phone rule in step 5 (`recover` in `rings/detect.py`). With it, scores rose 4.5 points on 20
files of its benchmark and 2.0 on 12 file types of its other generator, and did not change on our own styles, our test
set or the organisers' sample. It costs 5 points where honest shops serve customers from many pin codes.

## When are two things the same?

* Phone, SIM or account: the ids are equal, or differ in at most three characters where fewer than 0.05 such pairs
  are expected by chance in this file. Chance is worked out position by position, so shared prefixes
  and running numbers are not mistaken for matches. This assumes ids drawn independently, which real ids may not be.
* Person: same birth date and similar name, or a near-miss birth date and a very similar name. Names are first folded
  for Indian spellings (Mohd and Mohammed, Choudhury and Chaudhary). When many people in the file share a birth date, as
  with 1 January, the name must match almost exactly.

## Deliberately not used

Row order and `application_id`, which can give labels away in a carelessly made file. Any sign of which file is being
scored. Splitting one ring into two halves, which the metric would count twice.

## Files

| Path | What it is |
| --- | --- |
| `run.py`, `rings/` | the entry point and the detector: `evidence`, `propose`, `describe`, `decide`, `detect`, `explain`; `tidy` patches blank or unreadable fields so one bad row cannot stop a file |
| `sim/world.py`, `sim/crews.py` | honest crowd and ring grammar |
| `sim/strangers.py` | test files in other styles, never used for training |
| `sim/chatgpt_suite.py` | ChatGPT's generator, unchanged; three of its file types are locked as a final test |
| `sim/counter.py` | honest groups that generator never makes, added to its training files only |
| `cv.py`, `compare.py` | five-fold cross-validation split by file type; head-to-head of models and the locked test (the ChatGPT benchmark group in `compare.py` needs `blind/`, which is not shipped, and is skipped without it) |
| `train.py`, `evaluate.py`, `replay.py` | training, the two held-out tests, scoring in order of arrival |
| `testset_report.py`, `tables.py` | our test set against ordinary detectors; writes the results page |
| `report/ASSUMPTIONS.md` | every assumption and its public source |
| `lab.py`, `viz/` | the lab: a local page to tune the generator and explore what the detector does |
| `figures.py` | computes the network pictures in the memo and deck from real files |
| `report/typst/` | sources of `memo.pdf` and `deck.pdf` (`typst compile report/typst/memo.typ report/memo.pdf`); add `--input theme=blue`, `purple` or `indigo` for another colour scheme, or change `theme` at the top of `conf.typ` |
| `report/RESULTS.md` | results, including what we miss |

## What is ours

Rare-value matching, linking people across records and allowing for innocent sharing are all established, for loan
applications too (Phua and others, 2009 and 2012). What we add is the combination: learning how well a candidate group
overlaps a true ring, scoring applications separately, and choosing how many rings to report from the contest's own
formula.

## Reading

Communal analysis suspicion scoring (Phua and others, 2009), Resilient identity crime detection (Phua and others, 2012),
SliceNDice (Nilforoshan and Shah, 2019), CrossSpot (Jiang and others, 2015), FRAUDAR (Hooi and others, 2016), CatchSync
(Jiang and others, 2014), CopyCatch (Beutel and others, 2013), InfoShield (Lee and others, 2021), record linkage (Fellegi
and Sunter, 1969), domain randomisation (Tobin and others, 2017), F1 thresholds (Lipton and others, 2014).

## Tools and licences

This project is under the [MIT licence](LICENSE). It uses numpy and scipy (BSD) at run time and scikit-learn (BSD) for
training. No public dataset and no pretrained model. AI tools: Claude Code for research, code and drafting. ChatGPT for
reviews, a test generator (`sim/chatgpt_suite.py`, used unchanged) and the `recover` rule above. Every number we quote
was measured by our own scripts.
