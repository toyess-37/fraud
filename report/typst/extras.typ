#import "conf.typ": *

// Pieces shared by the memo and the deck.

#let good = rgb("#4d7c59")
#let bad = rgb("#b5443a")
#let sepia = rgb("#6b5537")

#let navy = night
#let clay = warm

// ---------------------------------------------------------------
// Charts, drawn with plain boxes
// ---------------------------------------------------------------

#let legend(names, colors, size: 8pt) = {
  set text(font: sans, size: size)
  names.zip(colors).map(((n, c)) => [#box(width: 0.75em, height: 0.75em, radius: 1pt, fill: c, baseline: 0.1em) #h(0.3em) #n]).join(h(1.4em))
}

// items: ((label, share), ...): one column each
#let colchart(items, height: 3cm, color: chart1, size: 7.5pt) = {
  set text(font: sans, size: size)
  grid(
    columns: items.len() * (1fr,),
    column-gutter: 6pt,
    row-gutter: 5pt,
    align: center + bottom,
    ..items.map(((l, f)) => stack(
      spacing: 6pt,
      [#calc.round(f * 100)%],
      rect(width: 100%, height: calc.max(f, 0.012) * height, fill: color, radius: (top: 1.5pt)),
    )),
    grid.hline(stroke: 0.6pt + ink),
    ..items.map(((l, f)) => pad(top: 0.6em, text(fill: muted)[#l])),
  )
}

// numbered steps in a row
#let pipeline(steps, size: 8.2pt) = {
  set text(font: sans, size: size)
  set align(left)
  set par(leading: 0.5em)
  grid(
    columns: steps.len() * (1fr,),
    column-gutter: 0.9em,
    ..steps.enumerate().map(((i, (title, body))) => block(width: 100%, inset: (top: 0.6em), stroke: (top: 1.2pt + if i < 3 { ink } else { primary }))[
      #text(font: mono, size: 0.85em, fill: muted)[#numbering("01", i + 1)]
      #v(-0.3em)
      #text(weight: "bold")[#title]
      #v(-0.3em)
      #text(fill: muted)[#body]
    ]),
  )
}

// ---------------------------------------------------------------
// Cover picture: honest applicants as faint dots, rings as linked clusters with contour lines around them
// ---------------------------------------------------------------

#let rand(seed, n) = {
  let s = seed
  let out = ()
  for i in range(n) {
    s = calc.rem(s * 1103515245 + 12345, 2147483648)
    out.push(s / 2147483648)
  }
  out
}

// the submitted test set, drawn by figures.py: dots are applications that share something, lines are the shares,
// circles are the rings the detector reported
#let net = json("net.json")

#let network(w, ht, data: net, dark: true, pad: 0.03, dot: 0.32) = {
  let net = data
  let s = calc.min(w / 1pt / net.width, ht / 1pt / net.height) * (1 - 2 * pad) * 1pt
  let ox = (w - net.width * s) / 2
  let oy = (ht - net.height * s) / 2
  let P(x, y) = (ox + x * s, oy + y * s)
  let honest = if dark { white.transparentize(45%) } else { muted.transparentize(35%) }
  let link = if dark { white.transparentize(72%) } else { muted.transparentize(65%) }
  let hoop = if dark { white.transparentize(15%) } else { ink }
  let r = calc.max(dot * s, 0.7pt)
  box(width: w, height: ht)[
    #for (a, b) in net.edges {
      let p = net.nodes.at(a)
      let q = net.nodes.at(b)
      place(top + left, line(start: P(p.at(0), p.at(1)), end: P(q.at(0), q.at(1)), stroke: 0.4pt + link))
    }
    #for (x, y, k, ok) in net.rings {
      let (px, py) = P(x, y)
      place(top + left, dx: px - k * s, dy: py - k * s, circle(radius: k * s,
        stroke: (paint: if ok == 1 { hoop } else { clay }, thickness: 0.7pt, dash: if ok == 1 { none } else { "dashed" })))
    }
    #for (x, y, ring) in net.nodes {
      let (px, py) = P(x, y)
      place(top + left, dx: px - r, dy: py - r, circle(radius: r, fill: if ring == 1 { clay } else { honest }))
    }
  ]
}

// ring G009 from our test set, copied from report/ringview.html
#let g009 = (
  ("15:46", "Kiran Mishra", "1987-10-27", "INDB0643861", "29,000", "A", 0.0),
  ("16:38", "K. Mishra", "1987-10-25", "INDB0643861", "30,000", "C", 0.1164),
  ("17:37", "Mishra Kiran", "1987-10-28", "IDIB0780328", "30,000", "B", 0.2459),
  ("18:33", "K. Mishra", "1987-10-20", "IOBA0677773", "29,500", "D", 0.3691),
  ("19:25", "Keeran Mishra", "1987-10-27", "IDIB0780328", "29,000", "B", 0.4855),
  ("20:21", "Keeran Mishra", "1987-10-27", "INDB0643861", "29,000", "A", 0.6077),
  ("21:17", "Kiran Misra", "1987-10-27", "IOBA0677773", "29,500", "D", 0.7311),
  ("22:11", "K. Mishra", "1987-10-27", "HDFC0805855", "29,500", "E", 0.8519),
  ("23:18", "Kira Mishra", "1987-10-25", "INDB0643861", "28,500", "C", 1.0),
)

#let acct-colour = (A: primary, B: primary2, C: acct.at(0), D: acct.at(1), E: muted)

// one ring, the way ringview.py shows it to an analyst
#let mk(n) = box(circle(radius: 0.75em, fill: clay, inset: 0pt)[#set align(center + horizon); #text(fill: white, weight: "bold", size: 0.85em)[#n]])

#let ringcard(size: 8.2pt, rows: true, marks: false) = {
  let m(n) = if marks { place(left, dx: -2.25em, dy: -0.15em, mk(n)) }
  set text(font: sans, size: size)
  set par(leading: 0.5em)
  set align(left)
  block(width: 100%, radius: 3pt, stroke: 0.6pt + rule, fill: white, inset: (x: 1.2em, y: 1em))[
    #grid(
      columns: (1fr, auto),
      text(fill: muted)[Ring G009, 31 October, over 8 hours],
      text(fill: muted)[Chance it is a ring #h(0.3em) #text(fill: ink, weight: "semibold")[99.6%]],
    )
    #v(0.1em)
    #m(1)
    #text(size: 1.6em, weight: "bold")[Nine applications that look like one person]
    #v(-0.2em)
    #text(fill: muted)[The name and birth date barely change. The phone, SIM and bank account change every time.]
    #v(0.5em)
    #m(2)
    #box(width: 100%, height: 2.4em)[
      #place(left + horizon, line(length: 100%, stroke: 0.6pt + rule))
      #for r in g009 {
        place(left + horizon, dx: r.at(6) * 97%, circle(radius: 0.38em, fill: acct-colour.at(r.at(5)), stroke: 1.5pt + white))
      }
      #place(left + bottom, dy: 0.9em, text(size: 0.85em, fill: muted)[15:46])
      #place(right + bottom, dy: 0.9em, text(size: 0.85em, fill: muted)[23:18])
    ]
    #v(0.6em)
    #if rows {
      m(3)
      show table: set text(size: size)
      table(
        columns: (auto, 1fr, auto, auto, auto, auto),
        inset: (x: 4pt, y: 3.2pt),
        table.header([Time], [Name as typed], [Birth date], [Branch], [Amount], [Account]),
        ..g009.map(r => (r.at(0), r.at(1), r.at(2), r.at(3), r.at(4),
          [#box(width: 0.6em, height: 0.6em, radius: 50%, fill: acct-colour.at(r.at(5))) #h(0.2em) #r.at(5)])).flatten()
      )
      v(0.4em)
    }
    #m(4)
    #text(weight: "semibold")[Innocent explanations it checked]
    #v(-0.3em)
    #set text(fill: muted)
    #grid(
      columns: (1fr, 1fr),
      column-gutter: 1.4em,
      row-gutter: 0.6em,
      [A family sharing a phone? Nine is more than most households send.],
      [The same customer again? A returning customer keeps one account. This one used five.],
      [A shop filling forms? No shop phone was used.],
      [Co-workers? They do not bank at one branch.],
    )
  ]
}


// ---------------------------------------------------------------
// Small drawings
// ---------------------------------------------------------------

#let glyph(g) = box(width: 12pt, height: 12pt, align(center + horizon, g))
#let person(c) = circle(radius: 4pt, fill: c)
#let phone(c) = rect(width: 6.5pt, height: 11pt, radius: 1.5pt, fill: c)

// one thing in the middle, n things around it
#let hub(w, ht, centre, others, n, spoke: muted) = box(width: w, height: ht)[
  #for i in range(n) {
    let a = i * 360deg / n - 90deg
    let x = w / 2 + calc.cos(a) * w * 0.36
    let y = ht / 2 + calc.sin(a) * ht * 0.38
    place(top + left, line(start: (w / 2, ht / 2), end: (x, y), stroke: 0.6pt + spoke))
    place(top + left, dx: x - 6pt, dy: y - 6pt, glyph(if type(others) == array { others.at(calc.rem(i, others.len())) } else { others }))
  }
  #place(top + left, dx: w / 2 - 6pt, dy: ht / 2 - 6pt, glyph(centre))
]

// dots in a row, linked one to the next; gap: index of the link that is missing
#let chain(w, n: 9, gap: none, hollow: 0, col: primary, r: 5pt) = box(width: w, height: 2 * r + 4pt)[
  #let step = (w - 2 * r) / (n - 1)
  #for i in range(n - 1) {
    if i != gap {
      place(left + horizon, dx: r + i * step, line(length: step, stroke: 0.9pt + muted))
    }
  }
  #for i in range(n) {
    place(left + horizon, dx: i * step, circle(radius: r, fill: if i < hollow { paper } else { col }, stroke: if i < hollow { 1pt + col } else { none }))
  }
]

// n small squares, the first k filled
#let units(n, k, cols: 20, size: 7pt, color: clay) = grid(
  columns: cols,
  gutter: 2.5pt,
  ..range(n).map(i => rect(width: size, height: size, radius: 1pt,
    fill: if i < k { color } else { none },
    stroke: if i < k { none } else { 0.5pt + muted.transparentize(45%) })),
)

// the same few dots at each step of the pipeline
#let stage(k, w, ht) = {
  let r = rand(11, 300)
  let centres = ((0.22, 0.3), (0.72, 0.28), (0.3, 0.74), (0.76, 0.72))
  let pts = ()
  for (c, q) in centres.enumerate() {
    for j in range(5) {
      pts.push((q.at(0) + (r.at(c * 20 + 2 * j) - 0.5) * 0.2, q.at(1) + (r.at(c * 20 + 2 * j + 1) - 0.5) * 0.26, c))
    }
  }
  for i in range(14) { pts.push((0.05 + 0.9 * r.at(200 + 2 * i), 0.06 + 0.88 * r.at(201 + 2 * i), -1)) }
  let P(p) = (p.at(0) * w, p.at(1) * ht)
  let scores = (0.92, 0.81, 0.31, 0.12)
  box(width: w, height: ht)[
    #if k >= 1 {
      for a in range(pts.len()) {
        for b in range(a + 1, pts.len()) {
          let pa = pts.at(a)
          let pb = pts.at(b)
          if calc.abs(pa.at(0) - pb.at(0)) + calc.abs(pa.at(1) - pb.at(1)) < 0.2 {
            place(top + left, line(start: P(pa), end: P(pb), stroke: 0.5pt + muted.transparentize(if k >= 4 { 75% } else { 45% })))
          }
        }
      }
    }
    #if k >= 2 {
      for (c, q) in centres.enumerate() {
        let col = if k >= 4 { if c < 2 { clay } else { rule } } else { primary }
        place(top + left, dx: q.at(0) * w - 0.15 * w, dy: q.at(1) * ht - 0.2 * ht,
          ellipse(width: 0.3 * w, height: 0.4 * ht, stroke: 0.9pt + col))
        if k == 3 {
          place(top + left, dx: q.at(0) * w - 0.12 * w, dy: q.at(1) * ht - 0.27 * ht,
            box(width: 0.24 * w, height: 3pt, fill: rule, radius: 1.5pt, place(left, box(width: scores.at(c) * 0.24 * w, height: 3pt, radius: 1.5pt, fill: primary))))
        }
      }
    }
    #for p in pts {
      let col = if k >= 4 { if p.at(2) == 0 or p.at(2) == 1 { clay } else { muted.transparentize(55%) } } else { ink }
      place(top + left, dx: p.at(0) * w - 2.2pt, dy: p.at(1) * ht - 2.2pt, circle(radius: 2.2pt, fill: col))
    }
  ]
}

// rows: ((label, ours, baseline), ...): two bars per row, the value at the end of each
#let pairbars(rows, names: ("Ours", "Starter-kit baseline"), colors: (chart1, warm), width: 8cm, max: 100, size: 8pt, thick: 6pt) = {
  let bar(v, c) = box(width: calc.max(v, 0.4) / max * width, height: thick, fill: c, radius: (right: 2pt))
  set text(font: sans, size: size)
  block(below: 0.8em)[#legend(names, colors, size: size)]
  grid(
    columns: (auto, width + 3.2em),
    column-gutter: 0.8em,
    row-gutter: 0.85em,
    align: (right + horizon, left + horizon),
    ..rows.map(((l, a, b)) => (
      l,
      stack(spacing: 2.5pt, [#bar(a, colors.at(0)) #h(0.3em) #text(weight: "bold")[#a]], [#bar(b, colors.at(1)) #h(0.3em) #text(fill: muted)[#b]]),
    )).flatten(),
  )
}
