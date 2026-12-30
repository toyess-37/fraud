# One Person, Many Phones

PS-02, Build for Billions. Team: (name) - Team ID: TB-___

Finds groups of loan applications that are really one person or one crew, and leaves alone the families, shops and
co-workers who share phones and banks for ordinary reasons.

## Run

```bash
pip install -r requirements.txt
python run.py --input applications.csv --output scores.csv
python ringview.py --input applications.csv --output ringview.html     # analyst's one-screen view
python lab.py                                                           # the lab, see below
```

`lab.py` opens a page at http://127.0.0.1:8765 that only this machine can reach. Change the honest crowd (families,
returning customers, shops, workplaces, passed-on SIMs) and the crews, make a file, and the real detector runs on it.
The page draws everyone who shares a phone, SIM or account, marks the rings it reported and the ones it missed, and
lets you read any cluster row by row. It also takes your own `applications.csv`, with `labels.csv` if you have it.
Every run stays in a strip at the bottom so settings can be compared. The Model menu runs the shipped average, either of its two models alone, or any other model file saved in `models/` by `train.py`. The id format (16, 12 or 32 hex characters, 12 digits, tagged) can be changed too. To see another detector entirely, give its `scores.csv` (application_id, fraud_score, ring_id) with the applications file and the lab draws its answers instead of ours. It needs nothing beyond `requirements.txt`.

A 5,000-row file takes 15 to 45 seconds on a laptop, depending on what else it is doing. Our latency budget is two minutes per decision: up to one
minute waiting for the next pass, then the pass itself. That is a design target worked out from the run time, not a
measured service. This is a batch tool; how it does on applications as they arrive is in `report/RESULTS.md`.

## How it works

1. The file is its own yardstick. Two applications are compared on time, name, birth date, pin, branch, amount and
   ids. "How alike" is written in bits: how rarely does a random pair in this same file look this alike?
2. Rings are found like objects in a picture. The contest accepts a ring at Jaccard 0.5, which is how object
   detectors are judged. So about 6,000 overlapping groups are proposed, scored, and thinned to the best of each pile.
3. Innocent look-alikes are part of training. Families, returning customers, form-filling shops and co-workers are
   in every mix, and they overlap.
4. Trained on habits, not on attacks, by two teachers. Each of our 500 training files has a different honest crowd,
   and rings drawn from a grammar of how a crew treats each thing it cannot hide. A second model also learns from 180
   files of ChatGPT's generator, and the shipped model averages the two. A model learns the habits of whoever wrote its
   files: ChatGPT's generator never puts an honest shared phone across several pin codes, or an account in two
   people's names, so a model trained on it took both as proof of a ring. `sim/counter.py` adds such honest groups to
   its training files; scoring files are never changed.
5. Report a ring only if it is worth it. One more ring helps the score only while its chance of being right is above
   P*M/(M+n+1), where P is the precision so far, n the rings already reported and M the rings expected. In practice we
   try every cut-off and take the best.
6. A second look at shared phones. A group of strangers on one phone often scores too low as a ring even when
   each member scores high on their own. After the rings are chosen, `recover` in `rings/detect.py` adds such a group
   when it is complete, has 8 or more members, spreads over several pin codes, and 80% of its members are in the top
   2% of unassigned rows. This rule was proposed by ChatGPT and checked by us on the same files with and without it:
   +4.5 points on 20 files of its benchmark and +2.0 on 12 file types of its other generator, unchanged on our own
   styles, test set and the organisers' sample. It costs 5 points in files where honest shops serve customers from
   many pin codes, because such a shop is then built exactly like a ring.
7. Pieces of one chain are one ring. A long chain, where each member shares one id with the next, is often proposed
   as several pieces. Each reported ring is followed along shared phones, SIMs and accounts into rows already scoring
   at least as high as its weakest member, and reported groups that then share an id are joined.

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
| `rings/` | the detector: `evidence`, `propose`, `describe`, `decide`, `explain`; `tidy` patches blank or unreadable fields so one bad row cannot stop a file |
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

numpy and scipy (BSD) at run time, scikit-learn (BSD) for training. No public dataset and no pretrained model. AI tools:
Claude Code for research, code and drafting. ChatGPT for reviews, a test generator (`sim/chatgpt_suite.py`, used
unchanged) and the `recover` rule above. Every number we quote was measured by our own scripts.
