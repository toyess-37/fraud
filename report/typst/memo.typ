#import "conf.typ": *
#import "extras.typ": *
#import "diagrams.typ": trainflow, heads, runflow, key

// fill these in before submitting
#let team_name = [(team name)]
#let team_id = [TB-\_\_\_]
#let members = [(member names)]
#let repo = "https://github.com/(user)/(repo)"

// a path in the repository, linked to its page on GitHub
#let src(p) = link(repo + "/blob/main/" + p)[#raw(p)]

#set document(title: "One Person, Many Phones")
#show: conf
#set table(align: left)
#show table: set par(justify: false)
#show figure.where(kind: table): set block(breakable: true)

// ---------------- opening ----------------
#text(size: 22pt, weight: "bold", fill: rgb("#1a1a1a"))[One Person, Many Phones #h(1fr) #text(size: 13pt, weight: "regular", fill: muted)[PS-02 Memo]]
#v(-0.4em)
#text(size: 11pt, fill: muted)[#members #h(0.6em) #text(fill: luma(200))[|] #h(0.6em) Team *#team_name*, #team_id #h(1fr) #datetime.today().display("[day] [month repr:long] [year]")]

#line(length: 100%, stroke: 3pt + accent-grad)
#v(0.4em)

#figure(
  layout(size => box(width: size.width, height: 5.8cm, fill: night, radius: 8pt, clip: true, network(size.width, 5.8cm))),
  caption: [Our submitted test set as the detector sees it. Each dot is an application that shares a phone, SIM or bank account with at least one other, and each line is one of those shares. #upper(warmname.first())#warmname.slice(1) dots belong to real rings. Circles are the 11 rings the detector reported; the dashed one is its only mistake, a shop's phone. The 4,251 applications that share nothing with anyone are left out.],
)

#block(
  fill: gradient.linear(soft, primary.lighten(90%), angle: 30deg),
  stroke: 0.5pt + primary.lighten(75%),
  inset: 1.2em,
  radius: 10pt,
)[
#text(size: 10pt)[
*In short.* We built a detector that reads a file of loan applications and finds the groups that are really one person or one crew applying again and again. It gives every application a fraud score and every suspected ring an id. It runs on numpy and scipy, in 15 to 45 seconds for a 5,000-row file on a laptop.

The hard part is not the rings but the honest people who look like them: families on one phone, village shops that fill in forms for their customers, co-workers who bank at one branch. The detector measures every resemblance against the file it is reading, proposes thousands of candidate groups, and uses small tree models to judge which are rings. It was trained only on simulated files, from our own generator and from a second one written independently.

On our submitted test set it scores 97.7 out of 100, where the organisers' starter-kit baseline scores 9.1. On 15 files from file types locked away before training it scores 99.3. Its weakest cases, shops serving many villages and long thin chains, are described in @fails.

Code: #link(repo)[#repo.slice(8)]]]

#v(0.6em)
#outline(title: text(fill: primary)[Contents], depth: 1)

= The problem <problem>

A small-loan app decides in minutes. Fraud rings exploit that speed by applying many times, each time with a wiped phone, a fresh SIM or a name typed a little differently. The task (PS-02 of Build for Billions) is to find them.

Each input file holds about 5,000 applications from a window of up to 90 days. Every row has a time, name, birth date, pin code, device id, SIM id, payout account, IFSC code, amount and channel; the three ids are opaque strings. For every row we return a fraud score and, optionally, a ring id. A file is scored as

$ "score" = 50 dot "recall at 2% FPR" + 25 dot "ring precision" + 25 dot "ring recall" $

where a reported ring counts as correct when its overlap with a true ring, measured as a Jaccard index, is at least 0.5. Two features of this formula shaped the design. The Jaccard test at 0.5 is exactly how object detectors are judged in computer vision, so we borrowed their approach: propose many overlapping candidates, score them, keep the best of each pile. And the 2% false-positive bar is set on the file itself, so about 95 honest rows may score above it at no cost; row scores need the right order, not calibrated values.

The detector will be scored on files from other teams' generators, which we have never seen. Anything tuned to our own data would look excellent at home and fail elsewhere. Most of what follows is about that risk.

= Data <data>

No public dataset of Indian loan applications with ring labels exists, so all training and testing used simulated files. We used no pretrained model.

== Training data

The shipped model learned from 680 files of 5,000 rows each, from two independent generators.

#figure(
  table(
    columns: (1fr, 0.55fr, 1.9fr),
    table.header([Source], [Files], [What is in them]),
    [Our generator \ #src("sim/world.py"), #src("sim/crews.py")], [500], [Seeds 1000 to 1499. Every file draws its own style at random: window from 7 to 89 days, 8 to 102 towns, five id formats, four ways of rounding amounts, and an amount of honest sharing from none to seven times our default. Rings make up 2 to 10% of rows. Some are drawn from six named attack families, the rest improvised from the same parts.],
    [Outside generator \ #src("sim/chatgpt_suite.py")], [180], [Written by ChatGPT for this project without access to our generator, and used unchanged. It has 15 file types; 3 were drawn at random and locked away before training, and 15 files were made from each of the other 12.],
    [Honest counter-cases \ #src("sim/counter.py")], [added to the 180], [Shops whose customers come from many pin codes, and families paid into one shared account. The outside generator never makes either, which taught a model that both always mean fraud. Added to its training files only.],
  ),
  caption: [Training data. `python train.py` regenerates all of it from the seeds and fits both models.],
)

Drawing the style at random for every file (domain randomisation @tobin) is deliberate: the model cannot learn the quirks of any one generator, including ours, because there is no single generator to learn.

*What the generator assumes.* A source can show that something happens without saying how often, so each assumption separates the two. Full reasoning and sources are in #src("report/ASSUMPTIONS.md"). Two rules come from regulation: a loan must be paid into the borrower's own account @rbi, so every ring leaves some trace in the account column; and a lending app may not read contacts, call logs or telephony data @rbi, so no such field exists.

#figure(
  table(
    columns: (0.85fr, 1fr, 1.65fr),
    table.header([Honest behaviour], [Default value], [Basis]),
    [Ticket size], [1,000 to 50,000, mean near 12,800], [Average digital personal loan from NBFCs: 9,786 in FY25, 18,802 in April to June 2026 @bt @ibef],
    [Families on one phone], [3.5% of rows], [76.3% of rural women used a mobile in the last three months, but only 48.4% own one @cms. The rate is ours],
    [Shops filling in forms], [9 shops, 6 to 45 customers each], [5.8 lakh village entrepreneurs; ₹3,000 crore lent through them since July 2023 @meity. The count is ours],
    [Co-workers], [5 workplaces, one pin code and salary branch each], [Ours, added because they resemble a "branch camp" ring],
    [Repeat applications], [4% of rows], [Ours: same person and account, sometimes a new phone],
    [Born on 1 January], [6% of people], [UIDAI records 1 January when only an age is known @uidai],
    [One SIM, two strangers], [0.2% of rows], [Ours. A number rests at least 90 days before reissue @trai, longer than a file],
  ),
  caption: [The honest crowd, at the default settings used for the submitted test set.],
)

#figure(
  table(
    columns: (0.7fr, 1.5fr, 1.5fr),
    table.header([Attack family], [What the crew does], [Basis]),
    [One till], [Many faces paid into a few accounts, 2 to 5 loans each], [8.5 lakh mule accounts across 700 branches @cbi],
    [Reset farm], [One operator wipes the phone and buys a new SIM each time, retyping the name with small edits], [Telecom department's ASTR finds one face under many names @astr],
    [Relay], [Each application shares one thing with the one before; nothing is used three times], [Ours: how a crew would dodge "three per device" rules],
    [Branch camp], [Recruits with their own phones open fresh accounts at one branch, minutes apart], [Hypothetical, from the same CBI figures @cbi],
    [Shop cover], [The ring files from a busy shop's phone, between real customers], [Ours],
    [Slow drip], [A handler keeps a few SIMs and phones and files one application every few days], [A Delhi police case @delhi],
  ),
  caption: [The six named attack families. Ring members are 3% of rows in our test set; TransUnion put suspected fraud at 3.1% of new accounts in India in 2025 @tu.],
)

The generator is kinder than real life in some ways. Names, towns and banks come from short lists. Nobody honest makes odd mistakes, and crews never change habits halfway or adapt to the detector.

== Test files

Every test file was made with seeds that no model trained on. Each set answers a different question.

#figure(
  table(
    columns: (1.15fr, 1.5fr, 0.5fr, 1.35fr),
    table.header([Set], [How it was made], [Files], [What it tests]),
    [Submitted test set, #src("testcases/")], [Our generator at default settings, seed 2026, 10 rings and 150 ring members by #src("make_testset.py")], [1], [The contest deliverable],
    [Five styles], [#src("sim/strangers.py"), a separate generator with different crews and crowds; seeds 64 to 67], [20], [Crews and crowds of kinds we did not train on],
    [Outside, open types], [The outside generator, its 12 trained types with new seeds], [24], [Outside data of familiar kinds],
    [Outside, locked types], [The outside generator's 3 locked types: low prevalence, households, dense local market], [15], [The final test, run once],
    [Independent benchmark], [A third generator ChatGPT wrote separately as a benchmark; kept outside the repository], [20], [Someone else's idea of a ring],
    [Stress tests], [Our generator with 30 shops serving many pin codes, or with 30 tiny rings of 3 to 5], [8], [Known weak spots],
    [One family left out], [Our generator, one attack family per file], [24], [A family the model never saw],
  ),
  caption: [Test files. All are rebuilt from seeds by #src("evaluate.py") and #src("compare.py").],
)

= What is in the repository <repo>

#block(breakable: false, figure(
  table(
    columns: (1.05fr, 2.4fr),
    table.header([Path], [What it does]),
    [#src("run.py")], [The entry point: reads an applications file, writes a score and ring id per row],
    [#src("rings/")], [The detector. `data` reads and cleans the file, `evidence` compares rows in bits, `propose` builds candidate groups, `describe` writes the 79 facts per group, `decide` picks the rings and scores rows, `detect` runs the whole chain and the repairs, `trees` reads the saved models with numpy, `explain` writes each ring's sentence],
    [#src("models/heads.json")], [The two trained models as plain tables of tree splits],
    [#src("sim/")], [The generators: `world` (honest crowd), `crews` (attack families), `people` (names and places), `strangers` (the five test styles), `chatgpt_suite` (outside generator), `counter` (honest counter-cases), `files` (writes the CSVs)],
    [#src("train.py")], [Makes the training files and fits both models],
    [#src("cv.py"), #src("compare.py")], [Five-fold cross-validation by file type; head-to-head of models and the locked test],
    [#src("evaluate.py"), #src("replay.py")], [The five styles, the left-out families and scoring in order of arrival],
    [#src("rivals.py"), #src("testset_report.py")], [Simple detectors to compare against, and the test set scored by each],
    [#src("score.py")], [The contest's scoring formula],
    [#src("tables.py")], [Writes every result into #src("report/RESULTS.md")],
    [#src("ringview.py")], [Writes the one-page analyst view of a file's rings],
    [#src("lab.py"), #src("viz/")], [The lab: a local page for tuning the generator and watching the detector (@lab)],
    [#src("figures.py")], [Computes the network pictures in this memo and the deck],
  ),
  caption: [Files and what they do. `requirements.txt` is for running the detector; `requirements-train.txt` adds scikit-learn for training.],
))

= How it works <method>

The detector has two parts that never mix. A fixed front end turns a file into candidate groups and facts about them; nothing in it is learned, and every threshold is set by the file being read. Trained models then judge those groups. The same front end runs in training and at test time.

== Training

Each training file goes through the front end, and every candidate group is labelled with its overlap with the closest true ring and the share of its members who are in some ring. The models learn to predict those labels.

We train two models and ship their average. The home model learned from our 500 files; the mixed model from all 680. Each picks up habits of the files it saw. Before we added the counter-cases, the mixed model reported 96 of 120 honest roaming shops as rings, against 21 for the home model, because its generator never puts an honest shared phone across several pin codes. With the counter-cases and averaging, the shipped model keeps most of the mixed model's gain on outside data at a small cost on ours (@findings).

#figure(
  block(width: 100%, inset: (y: 0.4em), trainflow()),
  caption: [Training. Both models see the same kinds of facts; they differ only in which files they learned from.],
)

#figure(
  block(width: 100%, inset: (y: 0.4em), heads()),
  caption: [Inside one model. Four gradient-boosted tree models: three judge groups, one scores applications.],
)

All four are histogram gradient-boosted trees from scikit-learn @sklearn. The group models use 260 rounds of trees with at most 24 leaves, at least 60 groups per leaf, strong L2 regularisation and 40% of the facts per split, so no tree can lean on one generator's quirk. The row model is constrained to be monotone in the strong signals: a row can never score lower for being in a more convincing group. It is trained on group scores from models that had not seen that file (two halves, each scored by a model fitted on the other), so it learns from the kind of imperfect scores it will meet at test time. After training, the trees are exported to JSON and read back by 60 lines of numpy, so the detector itself needs no scikit-learn.

== At test time

#figure(
  block(width: 100%, inset: (y: 0.4em), runflow()),
  caption: [One file in, scores and rings out. Read left to right, then right to left, then left to right.],
)

#key()

*The file is its own yardstick.* Two applications are compared on time, name, birth date, pin code, branch, amount and the three ids, and each comparison is turned into bits of surprise: how rarely does a random pair from this same file look at least this alike?

$ b_(i j) = -log_2 Pr["a random pair in this file is at least this alike"] - "mean" $

A shared phone means little in a file where one phone in ten is shared, and a lot where nobody shares. Two ids count as the same when equal, or when they differ in at most three characters and fewer than 0.05 such near-misses are expected by chance, worked out position by position so shared prefixes are not mistaken for matches. Two people count as the same when their birth dates and names are close, after folding Indian spellings (Mohd and Mohammed, Choudhury and Chaudhary); when many people share a birth date, as with 1 January, names must match almost exactly. This idea, matching on how rare an agreement is, goes back to record linkage @fellegi and to identity-crime detection for credit applications @phua09 @phua12.

*Proposing groups.* About 6,000 overlapping candidates come from three sources: every merge of an average-linkage tree built on the bits, every set of rows sharing a phone, SIM, account or person (also offered in pieces, since a ring may stand in an honest shop's queue), and bursts of rows that agree on something and arrive close together.

*Describing them.* Each group gets 79 numbers: what it shares and how surprising that is here, how tightly and how fast, how many pin codes and branches it spans. Almost all are ratios or bits relative to the file, which is why they carry over to files from other generators.

*Choosing.* After the models score the groups, any group that mostly repeats a better one is dropped, as in object detection. Then comes the question of how many to report. If precision so far is $P$, $n$ rings are reported and about $M$ are expected, one more ring that is right with chance $p$ raises the expected score only when

$ p > (P dot M) / (M + n + 1) . $

The cut-off therefore changes from file to file; in practice we try every cut-off and keep the best @lipton.

*Repairs.* Three rules run last. A long chain is often proposed in pieces, so each ring is followed along shared ids into rows already scoring at least as high as its weakest member, and rings that then share an id are joined. A complete group of eight or more strangers on one phone, spread over several pin codes, with most members already in the top 2%, is added even if it narrowly missed the cut; ChatGPT proposed this rule and we kept it after testing with and without it. Near-ties between rows are broken by weaker signals, so equal scores do not use up the 2% allowance. We deliberately ignore row order and application id, which can leak labels in a carelessly made file.

= Findings and analysis <findings>

Every number here was produced by the scripts named in @data and collected in #src("report/RESULTS.md").

== Against simpler detectors

#figure(
  table(
    columns: (1.4fr, auto, auto, auto, auto),
    align: (left, right, right, right, right),
    table.header([Detector, on our test set], [Score], [Recall at 2% FPR], [Ring precision], [Ring recall]),
    [This detector], [*97.7*], [100%], [91%], [100%],
    [Starter-kit baseline], [9.1], [0%], [6%], [30%],
    [Same id within 3 days], [9.5], [7%], [5%], [20%],
    [Isolation forest], [19.9], [33%], [4%], [10%],
  ),
  caption: [Our own test set favours our detector, since it comes from the generator we trained on. The gap is still large: simple rules flag the honest shops and families first.],
)

#grid(
  columns: (1.1fr, 1fr),
  column-gutter: 1.6em,
  figure(
    pairbars((
      ([Textbook], 96.3, 89.5),
      ([Crowded], 92.1, 20.4),
      ([Quiet], 97.8, 0.0),
      ([Chained], 79.4, 75.8),
      ([Cloned], 100.0, 3.6),
    ), width: 4.6cm, size: 8pt),
    caption: [The five styles, four files each.],
  ),
  [
    #v(0.6em)
    On the five styles from a separate generator, the baseline only copes when rings look like the textbook. Crowded files bury it in honest sharing, quiet rings share nothing a fixed rule can see, and cloned device ids make every phone look shared. We fixed weaknesses after seeing an earlier batch of these styles, so this is a development result, not a blind one.
  ],
)

== Choosing the model

Cross-validation was split by whole file type, never by row or file, so a model is always scored on kinds of file it never trained on: each fold holds out a fifth of our files and two or three of the outside generator's twelve types.

#figure(
  table(
    columns: (1fr, 1.2fr, auto, auto),
    align: (left, left, right, right),
    table.header([Trained on], [Scored on], [Mean of 5 folds], [Worst fold]),
    [Our files], [our files], [91.8], [90.3],
    [Our files], [outside types never seen], [90.1], [84.6],
    [Ours and outside], [our files], [91.4], [89.5],
    [Ours and outside], [outside types never seen], [95.5], [89.7],
  ),
  caption: [Outside files add 5 points on unseen outside types and cost 0.4 on ours.],
)

#figure(
  table(
    columns: (1.7fr, auto, auto, auto, auto),
    align: (left, right, right, right, right),
    table.header([Unseen files], [Count], [Home], [Average (shipped)], [Mixed]),
    [Independent benchmark], [20], [99.0], [*99.9*], [99.6],
    [Outside generator, 12 open types], [24], [91.6], [*99.3*], [99.7],
    [Tiny rings of 3 to 5], [4], [94.4], [*95.2*], [94.6],
    [Five styles], [20], [95.4], [*94.5*], [92.9],
    [Shops serving many pin codes], [4], [80.1], [*75.1*], [74.8],
  ),
  caption: [Head-to-head. The average is never the worst and is best or close on outside data.],
)

The three outside file types locked before training were run once, after this choice: 100.0 on low prevalence, 99.6 on households sharing phones (with no false rings) and 98.3 on a dense local market, 99.3 overall. The home model alone scores 97.5 on the same files.

== Harder tests

*A family never seen.* The brief asks for this test. Small models were trained on 20 files with five families and tested on four files of the sixth.

#figure(
  table(
    columns: (1fr, auto, auto, auto, auto),
    align: (left, right, right, right, right),
    table.header([Family left out], [Score], [Applications caught], [Rings found], [Score when seen]),
    [Branch camp], [96.8], [95%], [50 of 52], [96.9],
    [Reset farm], [91.1], [100%], [37 of 52], [99.4],
    [One till], [79.1], [100%], [37 of 52], [94.9],
    [Shop cover], [73.1], [99%], [19 of 52], [99.0],
    [Relay], [59.2], [86%], [22 of 52], [99.4],
    [Slow drip], [54.9], [97%], [15 of 52], [99.0],
  ),
  caption: [An unseen family is still caught row by row; drawing its rings correctly is what suffers.],
)

*Deciding as applications arrive.* We replayed the test set in time order, judging each applicant with only earlier rows in view and stopping anyone in the top 3% so far.

#grid(
  columns: (1.2fr, 1fr),
  column-gutter: 1.6em,
  figure(
    colchart((([1st], 0.0), ([2nd], 0.11), ([3rd], 0.44), ([4 to 5], 0.60), ([6 to 10], 0.71), ([11 on], 0.83)), height: 2.5cm),
    caption: [Ring members stopped on arrival, by their place in the ring.],
  ),
  [
    #v(0.4em)
    64% of ring members were stopped on arrival, against 0.5% of 400 honest applicants sampled. A ring's first member always gets through, since there is nothing yet to compare with. One full pass over 5,000 rows took at most 34 seconds with five running at once, so a pass every minute is realistic.
  ],
)

== Where it fails <fails>

#figure(
  table(
    columns: (0.9fr, 1.6fr, 1fr),
    table.header([Case], [Why it fails], [How badly]),
    [Shops serving many villages], [A shop's phone used by customers from a dozen pin codes is built exactly like a ring of strangers on one phone. No rule separates them; we can only choose how many to report.], [Score 75 with 30 such shops per file; ring precision falls to 10%],
    [Long, thin chains], [When each member shares one id with the next and nothing is used three times, rings are proposed in pieces. Joining pieces helps, but pieces linked only through low-scoring rows stay apart.], [79 on chained files, ring recall 62%],
    [Unseen families], [Rows are caught, but rings are split or merged.], [15 to 22 of 52 rings found for relay, shop cover, slow drip],
    [First arrivals], [Nothing to compare with yet.], [19% of each ring's first three members stopped],
    [Rings with no shared trace], [A slow pool of strangers paid into a few accounts over months shares nothing else visible. We chose not to force such groups together.], [0 of 16 found],
  ),
  caption: [Known failures, from the tests above.],
)

The first is the one that matters most in practice. The locked households test produced no false rings, but we cannot know how common roaming shops are in real files. An analyst can tell them apart, which is why every reported ring comes with an explanation.

= Tools for people <tools>

== The ring view

`python ringview.py --input applications.csv --output ringview.html` writes one page per file that someone without our background can follow in 30 seconds: a sentence for each ring, a timeline, the rows as they were typed, and the innocent explanations the detector checked.

#figure(ringcard(), kind: image, caption: [Ring G009 from our test set, as the ring view shows it. Each dot is an application, coloured by the bank account it was paid into.])

The page is honest about its doubts. The one false ring on our test set, G011, is thirteen strangers who used one phone over 82 days; the page gives it a 6% chance and lists "a shop filling in forms" as an explanation that fits. An analyst would let those people through, which is the right call.

== The lab <lab>

`python lab.py` opens a page at `http://127.0.0.1:8765`, served by Python's standard library and reachable only from the same machine. It needs nothing beyond `requirements.txt`. Its purpose is to let anyone, including a team writing another generator, change the world the detector works in and see what changes in its behaviour.

*How to use it.* Choose a starting point, move the sliders, edit the list of crews, and press Run. The lab makes a file with the generator, runs the real detector on it (25 to 60 seconds for 3,000 to 5,000 rows) and draws everyone who shares a phone, SIM or account with someone. Circles mark the rings the detector reported, solid if right and dashed if wrong; dotted red outlines mark real rings it missed. Zoom and pan, hover for a row's details, and click any cluster to read its rows with the shared values marked. The colouring switches between what really happened, the detector's score, and why people share (family, returning customer, shop, workplace, passed-on SIM, ring). Every run is kept in a strip at the bottom with its score, so settings can be compared. The lab also accepts your own `applications.csv`, with `labels.csv` if you have it. A menu chooses the model: the shipped average, either of its two models alone, or any other model file in `models/`. Another team can also load its own detector's `scores.csv` and see its answers drawn the same way.

#figure(
  table(
    columns: (1.2fr, 2fr),
    table.header([Control], [What to watch as you raise it]),
    [Families on one phone, returning customers], [More small honest groups. Score should hold; if dashed circles appear on families, the detector is over-trusting shared phones],
    [Village shops, largest queue], [Bigger honest hubs. Watch whether shop cover rings, which hide inside a shop's queue, are still found],
    [Shop customers from the shop's own town], [Lower it and shops serve many pin codes: the known failure. Dashed circles appear on shops],
    [Families who also use a shop's phone], [Families and shops merge into larger tangles that rings can hide in],
    [Workplaces banking at one branch], [Honest look-alikes of branch camp rings. Watch branch camp precision],
    [SIMs passed to a stranger], [Honest pairs that share a SIM, like slow drip handlers],
    [Crews: family and size], [Which rings are found, split or missed. Relay and slow drip are the hardest],
    [Applications in the file, seed], [Smaller files give the detector less to measure against; a new seed shows run-to-run spread],
    [Phone, SIM and account ids], [Shorter or numeric ids make near-misses common by chance, so the detector falls back to exact matches. The score should barely move; if it does, the detector is leaning on the shape of ids],
  ),
  caption: [The lab's controls.],
)

The four starting points each make one point. *Our test set* reproduces the submitted file and its 97.7. *Crowded villages* (30 shops with mostly distant customers, more families, more overlap) shows the shop failure: the score falls to 83.6 as shops merge into one honest tangle. *Nobody shares* removes the honest crowd, and the rings stand out alone. *Quiet rings only* keeps the hardest crews, relay and slow drip, so their pieces and misses are easy to inspect.

#figure(
  layout(s => box(width: s.width, height: 7cm, fill: night, radius: 8pt, clip: true, network(s.width, 7cm, data: json("crowded.json"), pad: 0.04, dot: 0.36))),
  caption: [The lab's crowded villages setting. The shops merge into one large honest tangle in the middle; dashed circles are honest groups reported as rings.],
)

= Tools, help and prior work

The detector runs on numpy and scipy; training also uses scikit-learn. We used Claude Code for research, code and drafting, and ChatGPT for reviews, for the outside generator in `sim/chatgpt_suite.py` (used unchanged), for the independent benchmark, and for the shared-phone repair rule. Every result was measured by our own scripts.

Matching on rare values, linking people across records and allowing for innocent sharing are established ideas, also for loan applications @fellegi @phua09 @phua12. So is finding dense, synchronised groups @copycatch @catchsync @crossspot @fraudar @slicendice. What we add is the combination: treating rings as objects to detect, training group scores on their overlap with true rings, scoring applications separately, choosing how many rings to report from the contest's own formula, and training on randomised worlds from two independent generators.

#heading(numbering: none, outlined: false)[Sources]
#bibliography("refs.yml", title: none, style: "ieee")
