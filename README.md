# One Person, Many Phones

PS-02, Build for Billions. Team claudemaxxers (TB-102): Chinmay Pankaj Torvi, Himanshu, Taes Padhihary

This program reads a file of loan applications and finds the groups that are really one person or one crew applying again
and again. It gives every application a fraud score and every suspected ring an id. It tries to leave alone the families,
shops and co-workers who share phones and banks for ordinary reasons.

![The ring view: nine applications that look like one person](report/ringview.png)

**Where to go:** [try it](#try-it) | [find your way around the code](#where-the-code-is) |
[how it works](#how-it-works) | [train it](#train-it) | [test it](#test-it) | [results](#results) |
[memo](report/memo.pdf) | [slides](report/deck.pdf)

## Try it

You need Python 3.11 or newer (we used 3.14). Run everything from the top folder of the repository. The trained model is
already included, so there is nothing to train first.

```bash
git clone https://github.com/toyess-37/fraud.git
cd fraud
pip install -r requirements.txt
```

**1. Run the detector** on the sample file, or on your own file with the same columns. 5,000 rows take 15 to 45 seconds.

```bash
python run.py --input testcases/applications.csv --output scores.csv
```

| Column in `scores.csv` | Meaning |
| --- | --- |
| `application_id` | copied from the input |
| `fraud_score` | 0 to 1, higher is more suspicious. Use it to rank applications; it is not a probability |
| `ring_id` | `G001`, `G002` and so on for members of a suspected ring, otherwise empty |

**2. See why each ring was reported.** This writes one web page; open it in a browser.

```bash
python ringview.py --input testcases/applications.csv --output ringview.html
```

**3. Experiment in the lab.** This opens a page at http://127.0.0.1:8765 that only your machine can reach.

```bash
python lab.py
```

Set how many families, shops and crews there are and press Run. The lab makes a file, runs the detector on it, and draws
the rings it found and the ones it missed. You can also load your own `applications.csv`. Add `labels.csv` and it is scored
too.

## Where the code is

```text
run.py            start here: file in, scores out
rings/            the detector
sim/              the generators that make training and test files
models/           the trained model
train.py          training
evaluate.py, compare.py, cv.py, replay.py, testset_report.py      testing
testcases/        our submitted test set, with its labels
ringview.py, lab.py, viz/      pages for people
report/           memo, slides, results, assumptions
```

**The detector**, in the order the code runs:

| File | What it does |
| --- | --- |
| `rings/data.py`, `rings/tidy.py` | read the file; patch blank or unreadable fields so one bad row cannot stop it |
| `rings/evidence.py` | compares every pair of applications |
| `rings/propose.py` | proposes groups that might be rings |
| `rings/describe.py` | works out 79 facts about each group |
| `rings/trees.py` | runs the trained model on those facts |
| `rings/decide.py` | chooses which groups to report and prepares the facts for scoring each application |
| `rings/detect.py` | runs all of the above, then the repairs. **Read this one first** |
| `rings/explain.py` | writes the plain-language story of each ring |

**The generators:**

| File | What it makes | Used for |
| --- | --- | --- |
| `sim/world.py`, `sim/crews.py`, `sim/people.py` | our honest crowd, our fraud crews, names and places | training, and our submitted test set |
| `sim/chatgpt_suite.py` | 15 file types. **Written by ChatGPT, used unchanged** | 12 types for training, 3 locked for the final test |
| `sim/counter.py` | honest groups ChatGPT's generator never makes | training only |
| `sim/strangers.py` | five other styles of file | testing only |

**The rest:** `score.py` is the contest's formula, `rivals.py` holds the simple detectors we compare against (including the
starter-kit baseline), `make_testset.py` makes `testcases/`, `tables.py` writes the results page and `figures.py` computes
the network pictures in the memo and slides.

## How it works

1. **Compare.** Each pair of applications is scored by how rarely a random pair in the same file looks this alike.
2. **Propose.** About 6,000 overlapping groups that might be rings.
3. **Judge.** Small tree models score 79 facts about each group.
4. **Report.** Keep the best of each overlapping pile, and report rings only while one more is expected to raise the
   score.
5. **Repair.** Join the pieces of long chains, and add complete groups of strangers on one phone that narrowly missed.

The [memo](report/memo.pdf) explains each step, with the formulas.

ChatGPT proposed the shared-phone rule in step 5 (`recover` in `rings/detect.py`). With it, scores rose 4.5 points on 20
files of its benchmark and 2.0 on 12 file types of its other generator, and did not change on our own styles, our test
set or the organisers' sample. It costs 5 points where honest shops serve customers from many pin codes.

### When are two things the same?

* Phone, SIM or account: the ids are equal, or differ in at most three characters where fewer than 0.05 such pairs
  are expected by chance in this file. Chance is worked out position by position, so shared prefixes
  and running numbers are not mistaken for matches. This assumes ids drawn independently, which real ids may not be.
* Person: same birth date and similar name, or a near-miss birth date and a very similar name. Names are first folded
  for Indian spellings (Mohd and Mohammed, Choudhury and Chaudhary). When many people in the file share a birth date, as
  with 1 January, the name must match almost exactly.

### Deliberately not used

Row order and `application_id`, which can give labels away in a carelessly made file. Any sign of which file is being
scored. Splitting one ring into two halves, which the metric would count twice.

## Train it

You only need this to rebuild the model or change it. Training also needs scikit-learn:

```bash
pip install -r requirements-train.txt
python train.py --worlds 4 --suite 1     # a quick trial on 16 files: checks that training works, gives a poor model
python train.py                          # the real thing: 680 files
```

**Both commands replace `models/heads.json`, the model we ship.** `git checkout models/heads.json` brings it back.

There is no public dataset of Indian loan applications with fraud rings marked, so all training files are simulated.
`train.py` makes them from fixed seeds and fits two models. The shipped detector averages the two:

| Model | Learns from |
| --- | --- |
| Home | 500 files from our generator, each with a different honest crowd and different crews |
| Mixed | the same 500, plus 180 from ChatGPT's generator |

Families, returning customers, form-filling shops and co-workers are in the training files, so sharing alone is not
treated as fraud. Our assumptions about the honest crowd, and where each comes from, are in
[report/ASSUMPTIONS.md](report/ASSUMPTIONS.md).

## Test it

Install `requirements-train.txt` first; some of the comparisons use scikit-learn. No test file was used for training.

| Question | Command | Time |
| --- | --- | --- |
| How does it do on our submitted test set, against simpler detectors? | `python testset_report.py` | under a minute |
| How does it do on file types locked away before training? | `python compare.py locked shipped=models/heads.json` | about 2 minutes |
| How does it do on five other styles of file (`sim/strangers.py`)? | `python evaluate.py --only unseen` | about 2 minutes |
| Can it catch a kind of crew it never saw? | `python evaluate.py --only left_out` | long: trains 7 small models |
| How much of a ring is stopped as applications arrive? | `python replay.py` | long: about 550 runs of the detector |
| Do ChatGPT's files help training? | `python cv.py` | long: trains 10 models |
| Which of two models is better? (`other.json` stands for one you trained) | `python compare.py open a=models/heads.json b=models/other.json` | several minutes |

Times are from our laptop. `compare.py` prints its results; the others also save theirs in `report/`, replacing ours.
`python tables.py` then rewrites [report/RESULTS.md](report/RESULTS.md) from the saved results.

**To test on your own labelled file,** run `python lab.py` and load `applications.csv` and `labels.csv`. The labels file
needs two columns, `application_id` and `ring_id`, with one row per ring member.

**One result cannot be reproduced from this repository.** The "Independent benchmark" row in our results used a third
generator, also written by ChatGPT, which we have not included. `compare.py open` says so and skips it.

## Results

Scores are out of 100, by the contest's formula: 50 for catching fraud rows with 2% false alarms, 25 for reported rings
being real, 25 for real rings being found.

| Tested on | This detector | Starter-kit baseline |
| --- | --- | --- |
| 15 files of three types locked away before training | **99.3** | not run |
| Our submitted test set, made by the generator we trained on | **97.7** | 9.1 |
| Five other styles we wrote for testing, which guided some of our fixes | **93.3** | 37.9 |
| Files where honest shops serve many villages, our weakest case | **75.1** | not run |

Everything else, including what it misses, is in [report/RESULTS.md](report/RESULTS.md).

## Rebuild the memo and slides

The sources are in `report/typst/`. You need [Typst](https://typst.app) and the Geist font.

```bash
typst compile report/typst/memo.typ report/memo.pdf
typst compile report/typst/deck.typ report/deck.pdf
```

## What is new here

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
reviews, a second generator (`sim/chatgpt_suite.py`, used unchanged) and the `recover` rule above. Every number we quote
was measured by our own scripts.
