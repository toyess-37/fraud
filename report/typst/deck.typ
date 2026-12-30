#import "conf.typ": primary, primary2, soft, ink, muted, rule, sans, mono, night, warm, warmname, accent-grad, chart1
#import "extras.typ": *
#import "diagrams.typ": runflow, key

// fill these in before submitting
#let team_name = [claudemaxxers]
#let team_id = [TB-102]
#let members = [Chinmay Pankaj Torvi, \ Himanshu, \ Taes Padhihary]
#let repo = "https://github.com/toyess-37/fraud"

#set document(title: "One Person, Many Phones")

// ---------------- page and text ----------------
#set page(
  paper: "presentation-16-9",
  margin: (x: 1.6cm, top: 1.3cm, bottom: 1.2cm),
  background: place(top, rect(width: 100%, height: 5pt, fill: accent-grad)),
  footer: context {
    set text(size: 9pt, fill: muted)
    grid(
      columns: (1fr, auto),
      [Build for Billions, PS-02 #h(0.5em) | #h(0.5em) #team_name],
      text(fill: primary, weight: "bold")[#counter(page).display()],
    )
  },
)
#set text(font: "Geist", size: 17pt, fill: ink, ligatures: false)
#show raw: set text(font: "DejaVu Sans Mono", size: 0.85em)
#show math.equation: set text(font: "New Computer Modern Math")
#set par(leading: 0.65em, justify: false)
#set list(marker: text(fill: primary)[•], spacing: 0.7em)
#show strong: set text(weight: "semibold")
#show raw.where(block: false): it => box(
  fill: primary.lighten(92%), inset: (x: 3pt), outset: (y: 3pt), radius: 3pt,
)[#text(fill: primary.darken(25%))[#it]]

#set table(
  align: left,
  inset: (x: 8pt, y: 5pt),
  fill: (x, y) => if y == 0 { primary } else if calc.even(y) { soft },
  stroke: (x, y) => if y > 0 { (bottom: 0.4pt + luma(230)) },
)
#show table: set text(size: 15pt)
#show table.cell.where(y: 0): set text(fill: white, weight: "bold")
#show table: it => box(radius: 6pt, clip: true, stroke: 0.6pt + primary.lighten(70%))[#it]

// ---------------- one slide ----------------
#let slide(title: none, body) = {
  pagebreak(weak: true)
  if title != none {
    text(size: 24pt, weight: "bold", fill: primary)[#title]
    v(0.5em)
  }
  body
  v(1fr)
}

// a small coloured note, like the boxes in the report
#let note(color: primary, body) = block(
  width: 100%,
  fill: color.lighten(92%),
  stroke: (left: 3pt + color),
  inset: (x: 0.8em, y: 0.6em),
  radius: (right: 6pt),
)[#body]

#let aside(body) = text(size: 14pt, fill: muted)[#body]
#let caption(body) = align(center, text(size: 14pt, fill: muted)[#body])

// =================================================================

#slide[
  #grid(
    columns: (1fr, 1.05fr),
    column-gutter: 1.4em,
    [
      #v(1fr)
      #text(size: 34pt, weight: "bold")[One Person, \ Many Phones]
      #v(0.2em)
      #text(size: 18pt, fill: muted)[Finding loan fraud rings without punishing the people who share phones for ordinary reasons]
      #v(1em)
      #line(length: 25%, stroke: 3pt + accent-grad)
      #v(1em)
      #text(size: 16pt)[*Team #team_name*, #team_id \ #members]
      #v(1fr)
      #text(size: 12pt, fill: muted)[#link(repo)[#repo.slice(8)]]
    ],
    [
      #v(0.6em)
      #box(width: 100%, height: 11.2cm, fill: night, radius: 10pt, clip: true, layout(s => network(s.width, s.height, pad: 0.06)))
      #v(-0.2em)
      #text(size: 10.5pt, fill: muted)[Our test set as the detector sees it. #upper(warmname.first())#warmname.slice(1) dots are ring members; circles are the rings it reported.]
    ],
  )
]

#slide(title: [One of these is fraud. The other is a family.])[
  #grid(
    columns: (1fr, 1fr, 1.15fr),
    column-gutter: 1.6em,
    align: top,
    [
      #align(center, hub(7cm, 6cm, person(clay), phone(ink), 9))
      #caption[One person, nine phones, five bank accounts, in eight hours.]
    ],
    [
      #align(center, hub(7cm, 6cm, phone(ink), (person(primary), person(primary.lighten(30%)), person(primary.darken(15%)), person(primary.lighten(55%))), 4))
      #caption[Four people in one family, one handset, one pin code.]
    ],
    [
      #set text(size: 17pt)
      A small-loan app decides in minutes. Rings use that speed: one person applies again and again with a wiped phone, a fresh SIM, a name typed a little differently.

      Honest people share too. Our job is to stop the first without stopping the second.
    ],
  )
  #v(1.2em)
  #aside[How each file is scored, out of 100]
  #v(-0.2em)
  #let seg(c, t) = box(width: 100%, height: 30pt, fill: c, radius: 2pt, inset: (x: 7pt), align(horizon, text(size: 13.5pt, fill: white, weight: "semibold")[#t]))
  #grid(
    columns: (2fr, 1fr, 1fr),
    column-gutter: 3pt,
    seg(primary, [50 #h(0.4em) fraud rows caught, at 2% false alarms]),
    seg(clay, [25 #h(0.4em) reported rings are real]),
    seg(clay.darken(18%), [25 #h(0.4em) real rings are found]),
  )
]

#slide(title: [99.3 out of 100 on files locked away before training])[
  #let big(n, c, t) = [
    #text(size: 66pt, weight: "bold", fill: c)[#n]
    #v(-1.5em)
    #text(size: 17pt)[#t]
  ]
  #v(0.6em)
  #grid(
    columns: (1.25fr, 1fr, 1fr),
    column-gutter: 1.8em,
    big([99.3], primary, [*Locked files.* 15 files from a generator we did not write, of three types never trained on. Run once, at the end.]),
    big([97.7], chart1, [*Our own test set.* All 10 rings found, with one honest shop reported by mistake.]),
    big([9.1], warm, [*Starter-kit baseline* on that same test set. It flags honest shops and families first.]),
  )
  #v(1.4em)
  #grid(
    columns: (1.25fr, 1.9fr),
    column-gutter: 1.8em,
    align: horizon,
    table(
      columns: (1fr, auto),
      align: (left, right),
      table.header([Locked file type], [Score]),
      [Low prevalence], [100.0],
      [Households sharing phones], [99.6],
      [Dense local market], [98.3],
    ),
    note(color: warm)[#set text(size: 16pt); *Not solved:* when honest shops serve many villages, the score drops to 75. More on slide 9.],
  )
]

#slide(title: [We treated rings the way a camera treats faces])[
  #let steps = (
    ([Compare], [12.5 million pairs, each scored against this same file]),
    ([Propose], [about 6,000 groups that might be rings, many overlapping]),
    ([Describe], [79 facts per group: what is shared, how tightly, how fast]),
    ([Judge], [small tree models rate how likely each is a ring]),
    ([Report], [the best group from each pile, until one more stops paying]),
  )
  #v(0.2em)
  #grid(
    columns: 5 * (1fr,),
    column-gutter: 1em,
    ..steps.enumerate().map(((i, (t, b))) => [
      #box(width: 100%, height: 3.6cm, fill: white, radius: 4pt, stroke: 0.5pt + rule, inset: 6pt, layout(s => stage(i, s.width, s.height)))
      #v(0.2em)
      #text(size: 18pt, weight: "bold")[#t]
      #v(-0.6em)
      #text(size: 14.5pt, fill: muted)[#b]
    ]),
  )
  #v(0.4em)
  #set text(size: 15pt)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.2em,
    note[*Why this recipe.* The contest counts a ring as found when it overlaps a real one by half, which is how face detectors are graded.],
    note[*Two models, averaged.* One learned from 500 of our simulated files, the other also from 180 files of a generator ChatGPT wrote.],
  )
]

#slide(title: [What an analyst sees])[
  #v(-0.4em)
  #grid(
    columns: (3fr, 1fr),
    column-gutter: 1.6em,
    pad(left: 1.4em, ringcard(size: 9.6pt, marks: true)),
    [
      #set text(size: 15pt)
      #grid(
        columns: (auto, 1fr),
        column-gutter: 0.6em,
        row-gutter: 1.1em,
        mk(1), [One sentence a non-expert can read.],
        mk(2), [When it happened, one dot per application, coloured by bank account.],
        mk(3), [The rows exactly as they were typed.],
        mk(4), [The innocent explanations, checked one by one.],
      )
      #v(0.8em)
      #aside[`python ringview.py` writes one page like this per file.]
    ],
  )
]

#slide(title: [A lab for whoever writes the next generator])[
  #let crowded = json("crowded.json")
  #grid(
    columns: (1fr, 1.55fr),
    column-gutter: 2em,
    [
      #set text(size: 16pt)
      `python lab.py` opens a page on your own machine. Move the sliders for families, shops and workplaces, choose the crews, and it makes a file, runs the real detector and draws the result.

      Here we made the villages crowded: 30 shops serving customers from far away, and families who use them too. The shops melt into one honest tangle, and the detector reports parts of it as rings.

      #v(0.2em)
      #aside[Score #calc.round(crowded.score.score, digits: 1) instead of 97.7. Click any circle in the lab to read its rows.]
    ],
    [
      #box(width: 100%, height: 10.4cm, fill: night, radius: 10pt, clip: true, layout(s => network(s.width, s.height, data: crowded, pad: 0.04, dot: 0.36)))
      #v(0.2em)
      #aside[#upper(warmname.first())#warmname.slice(1) dots are real rings. Solid circles are rings the detector got right; dashed ones are honest groups it reported.]
    ],
  )
]

#slide(title: [Beats the baseline on all five styles])[
  #grid(
    columns: (1.45fr, 1fr),
    column-gutter: 1.8em,
    [
      #pairbars((
        ([Textbook], 96.3, 89.5),
        ([Crowded], 92.1, 20.4),
        ([Quiet], 97.8, 0.0),
        ([Chained], 81.0, 75.8),
        ([Cloned], 99.1, 3.6),
      ), width: 10.2cm, size: 16pt, thick: 12pt)
      #aside[Five styles we wrote to break our own assumptions, four files each.]
    ],
    [
      #set text(size: 17pt)
      The starter kit only copes when rings look like the textbook. When rings share less, or the crowd shares more, it falls apart.

      #note(color: warm)[#set text(size: 15pt); *Not a blind test.* We fixed weaknesses after seeing earlier files in these styles. The locked files on slide 3 are the blind one.]
    ],
  )
]

#slide(title: [Most of a ring is stopped at the door])[
  #grid(
    columns: (1.3fr, 1fr),
    column-gutter: 2.2em,
    [
      #colchart((([1st], 0.0), ([2nd], 0.11), ([3rd], 0.44), ([4 to 5], 0.60), ([6 to 10], 0.71), ([11 on], 0.83)), height: 6.6cm, size: 16pt)
      #v(0.4em)
      #aside[Ring members stopped as they arrive, by their place in the ring.]
    ],
    [
      #set text(size: 18pt)
      We replayed the test set in time order, judging each applicant with only the earlier rows in view.

      *64%* of ring members were stopped on arrival, and *0.5%* of honest applicants.

      #v(0.5em)
      #block(chain(7.5cm, n: 10, hollow: 1, r: 4.5pt))
      #aside[The first member always gets through: there is nothing yet to compare them with.]
    ],
  )
]

#slide(title: [Where it still fails])[
  #let item(pic, t, b) = grid(
    columns: (5cm, 1fr),
    column-gutter: 1em,
    align: (center + horizon, left + horizon),
    pic,
    [#text(size: 19pt, weight: "bold")[#t] \ #text(size: 16.5pt, fill: ink.lighten(15%))[#b]],
  )
  #v(0.4em)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 2.2em,
    row-gutter: 2.4em,
    item(hub(4.8cm, 3.8cm, phone(ink), (person(primary), person(clay), person(muted), person(primary.lighten(40%)), person(clay.lighten(30%))), 10), [Shops that serve many villages], [One phone, customers from a dozen pin codes. It looks exactly like a ring. Stress test: 75.]),
    item(chain(4.4cm, n: 9, gap: 4, r: 3.5pt), [Long, thin chains], [Each member shares one thing with the next, so the ring breaks into pieces. Our weakest style: 81.]),
    item(stack(spacing: 10pt, chain(4.4cm, n: 9, gap: 3, r: 3.5pt, col: primary.lighten(30%)), chain(4.4cm, n: 9, gap: 5, r: 3.5pt, col: primary.lighten(30%))), [Families we never trained on], [Their applications are still caught, 86 to 100% of them, but the rings come out split.]),
    item(chain(4.4cm, n: 9, hollow: 3, r: 3.5pt), [The first few members], [Only 19% of each ring's first three are stopped as they arrive.]),
  )
]

#slide(title: [Three commands to try it yourself])[
  #let cmd(c, what) = grid(
    columns: (12.5cm, 1fr),
    column-gutter: 1.4em,
    align: (left + horizon, left + horizon),
    box(width: 100%, fill: primary.lighten(92%), stroke: 0.6pt + primary.lighten(70%), radius: 6pt, inset: (x: 12pt, y: 10pt), text(fill: primary.darken(25%), raw(c, lang: none))),
    text(size: 16pt)[#what],
  )
  #v(0.4em)
  #stack(
    spacing: 1.1em,
    cmd("python run.py --input f.csv --output o.csv", [The entry itself: a score and a ring for every row, in well under a minute.]),
    cmd("python ringview.py", [The analyst's page: one card per ring, with the innocent explanations it ruled out.]),
    cmd("python lab.py", [The lab: change the world, make a file, and watch what is caught and what slips through.]),
  )
  #v(1.4em)
  #set text(size: 15pt)
  The scores on these slides come from `testset_report.py`, `evaluate.py`, `compare.py`, `cv.py` and `replay.py`, all in the repository.

  #aside[The memo gives a source for every assumption and says plainly which numbers are our own guesses. We used Claude Code for research, code and drafting, and ChatGPT for reviews, an outside test generator and the shared-phone rule.]
]

// ---------------- appendix, for questions ----------------

#slide(title: [Appendix: how it runs, and what it learned from])[
  #v(-0.2em)
  #align(center, runflow(size: 10pt, w: 5.3cm, gap: (0.85cm, 0.6cm)))
  #v(0.1em)
  #align(center, key(size: 10pt))
  #v(0.3em)
  #grid(
    columns: (1fr, 1fr),
    column-gutter: 1.4em,
    note[#set text(size: 12.5pt); *Trained on 680 simulated files.* 500 from our generator, each with a randomly drawn honest crowd and crews, and 180 from a generator ChatGPT wrote independently.],
    note[#set text(size: 12.5pt); *Two models, averaged.* One learned from our files only, one from all 680. Honest roaming shops were added to the outside files so the mixed model does not learn that roaming means fraud.],
  )
]

#slide(title: [Appendix: one attack family left out of training])[
  #grid(
    columns: (1.5fr, 1fr),
    column-gutter: 2em,
    table(
      columns: (auto, auto, auto, auto),
      align: (left, right, right, right),
      table.header([Family left out], [Score], [Rows caught], [Rings found]),
      [Branch camp], [96.8], [95%], [50 of 52],
      [Reset farm], [91.1], [100%], [37 of 52],
      [One till], [79.1], [100%], [37 of 52],
      [Shop cover], [73.1], [99%], [19 of 52],
      [Relay], [59.2], [86%], [22 of 52],
      [Slow drip], [54.9], [97%], [15 of 52],
    ),
    [
      #set text(size: 16pt)
      Small models were trained on 20 files holding five families and tested on four files holding only the sixth, without the step that joins pieces of a chain.

      Rows are still caught. Grouping them into the right rings is what suffers. This tests the method, not the shipped model.
    ],
  )
]

#slide(title: [Appendix: which model ships])[
  #table(
    columns: (1.6fr, auto, 1fr, 1fr, 1fr),
    align: (left, right, right, right, right),
    table.header([Unseen files], [Count], [Home], [Average (shipped)], [Mixed]),
    [Independent benchmark], [20], [99.0], [99.9], [99.6],
    [Outside generator, 12 open types], [24], [91.6], [99.3], [99.7],
    [Tiny rings of 3 to 5], [4], [94.4], [95.2], [94.6],
    [Five styles], [20], [95.4], [94.5], [92.9],
    [Shops serving many pin codes], [4], [80.1], [75.1], [74.8],
  )
  #v(0.5em)
  #aside[In five-fold cross-validation by file type, adding the outside files raised unseen outside types from 90.1 to 95.5, and moved our own files from 91.8 to 91.4.]
]
