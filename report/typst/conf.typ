// ---------------------------------------------------------------
// Palette
// ---------------------------------------------------------------
// Pick a colour scheme here, or at compile time with:  typst compile --input theme=blue memo.typ
#let theme = sys.inputs.at("theme", default: "teal")

// primary: headings, table headers   primary2: other end of the gradients   soft: stripes and notes
// night: panel behind the networks   chart1 and warm: the two series in every chart (checked for colour blindness)
// acct: two extra colours for the bank accounts in the ring card
#let palettes = (
  teal: (primary: "#0f5e59", primary2: "#14b8a6", soft: "#effaf8", night: "#0b2624",
         chart1: "#0d9488", warm: "#ea580c", warmname: "orange", acct: ("#7a6aa8", "#c9a227")),
  blue: (primary: "#1e4f86", primary2: "#3b9ad9", soft: "#f1f6fb", night: "#0f1e33",
         chart1: "#2a78b8", warm: "#e0703b", warmname: "copper", acct: ("#7a6aa8", "#3f8a86")),
  purple: (primary: "#5b21b6", primary2: "#c026d3", soft: "#faf4fe", night: "#1d1533",
           chart1: "#5b21b6", warm: "#d97706", warmname: "amber", acct: ("#3f8a86", "#c9a227")),
  indigo: (primary: "#3b3bb0", primary2: "#8b8bf0", soft: "#f3f3fd", night: "#17183a",
           chart1: "#5b5bd6", warm: "#e8833a", warmname: "orange", acct: ("#3f8a86", "#c2557a")),
)
#let pal = palettes.at(theme)

#let primary = rgb(pal.primary)
#let primary2 = rgb(pal.primary2)
#let soft = rgb(pal.soft)
#let ink = luma(28)
#let muted = rgb("#64748b")

#let accent-grad = gradient.linear(primary, primary2)

#let conf(doc) = {
  set page(
    paper: "a4",
    margin: (x: 1.6cm, top: 2.1cm, bottom: 2cm),
    numbering: "1",
    // thin gradient strip at the very top of every page
    background: place(top, rect(width: 100%, height: 5pt, fill: accent-grad)),
    footer: context {
      let page-num = counter(page).display(here().page-numbering())
      let upcoming = query(selector(heading.where(level: 2)).after(here()))
      let next-content = none

      if upcoming.len() > 0 and page-num != "1" {
        let next_cont = upcoming.first()
        next-content = text(size: 8pt, fill: muted)[
          #text(style: "italic")[Next:] #link(next_cont.location())[#text(fill: primary.lighten(15%), weight: "medium")[#next_cont.body]]
        ]
      }

      line(length: 100%, stroke: 0.5pt + luma(225))
      v(-0.3em)
      grid(
        columns: (1fr, auto, 1fr),
        align: (left + horizon, center + horizon, right + horizon),
        [],
        box(inset: (x: 0.6em, y: 0.25em), radius: 10pt, fill: soft.darken(4%), stroke: black.lighten(60%))[
          #text(size: 8.5pt, weight: "bold", fill: primary)[#page-num]
        ],
        next-content,
      )
    },
  )

  // ---------------- fonts ----------------
  // Geist has to be installed on the system (or uploaded, on typst.app); DejaVu Sans Mono ships with Typst
  set text(font: "Geist", size: 10pt, ligatures: false, fill: ink)
  show raw: set text(font: "DejaVu Sans Mono", size: 8.5pt)
  show math.equation: set text(font: "New Computer Modern Math")
  set par(leading: 0.72em, spacing: 1.1em, justify: true, linebreaks: "optimized")
  set list(marker: text(fill: primary)[•], indent: 0.4em)
  set enum(numbering: n => text(fill: primary, weight: "bold")[#n.], indent: 0.4em)
  show strong: set text(weight: "semibold")

  // ---------------- outline ----------------
  show outline.entry.where(level: 1): set block(above: 1.1em)
  show outline.entry.where(level: 1): set text(weight: "bold", fill: primary.darken(10%))
  show outline.entry.where(level: 3): set text(weight: "extralight")
  set outline.entry(fill: repeat(text(fill: luma(200))[.], gap: 0.35em))

  // ---------------- headings ----------------
  set heading(numbering: "1.1.")

  // H1: the outlined number from the old template, now in purple, with a fading rule
  show heading.where(level: 1): it => {
    let num = if it.numbering != none { counter(heading).display("1") } else { "" }
    block(width: 100%, above: 2em, below: 1.1em, breakable: false)[
      #grid(
        columns: (auto, 1fr),
        gutter: 0.9em,
        align: horizon,
        if num != "" [
          #box[
            #place(dx: 2.5pt, dy: 2.5pt)[
              #text(weight: "black", fill: white, stroke: 0.8pt + primary2.lighten(30%), size: 28pt)[#num]
            ]
            #text(weight: "black", fill: primary, size: 28pt)[#num]
          ]
        ],
        text(weight: "extrabold", size: 15pt, fill: ink)[#it.body],
      )
      #v(-0.4em)
      #line(length: 100%, stroke: 1.2pt + gradient.linear(primary, primary2.lighten(60%), white))
    ]
  }

  // H2: small purple bar + purple number
  show heading.where(level: 2): it => block(above: 1.6em, below: 0.85em, breakable: false)[
    //#box(width: 3.5pt, height: 0.95em, radius: 2pt, fill: accent-grad, baseline: 0.12em)
    //#h(0.5em)
    #if it.numbering != none {
      text(size: 12pt, weight: "bold", fill: primary)[#counter(heading).display(it.numbering)]
      h(0.35em)
    }
    #text(size: 12pt, weight: "bold", fill: ink)[#it.body]
  ]

  // H3: quiet, purple-grey
  show heading.where(level: 3): set text(size: 10.5pt, weight: "semibold", fill: primary.darken(25%).desaturate(40%))
  show heading.where(level: 3): set block(above: 1.3em, below: 0.7em)

  // ---------------- references and links ----------------
  show ref: it => text(fill: primary2.darken(20%), weight: "bold")[#it]
  show link: it => {
    if type(it.dest) == str {
      text(fill: rgb("#2563eb"))[#underline(offset: 2pt, stroke: 0.5pt + rgb("#2563eb").lighten(40%))[#it]]
    } else { it }
  }

  // ---------------- figures ----------------
  show figure: set block(above: 1.4em, below: 1.4em)
  show figure.where(kind: table): set figure.caption(position: top)
  // sticky, so that a caption above a table never stays behind on the previous page
  show figure.caption: it => block(inset: (x: 1.5em), sticky: it.kind == table)[
    #set par(justify: false)
    #text(size: 0.85em, weight: "bold", fill: primary)[
      #if it.kind == table { "Table" } else { "Figure" }
      #context it.counter.display(it.numbering)
    ]
    #h(0.4em)
    #text(size: 0.85em, fill: luma(70))[#it.body]
  ]

  // ---------------- tables ----------------
  set table(
    inset: (x: 8pt, y: 5.5pt),
    fill: (x, y) => if y == 0 { primary } else if calc.even(y) { soft },
    stroke: (x, y) => if y > 0 { (bottom: 0.4pt + luma(230)) },
  )
  show table.cell: set block(breakable: false)
  show table.cell.where(y: 0): set text(fill: white, weight: "bold", size: 0.95em)
  // rounded card around every table
  // a block, not a box, so that a long table can continue on the next page
  show table: it => block(radius: 6pt, clip: true, stroke: 0.6pt + primary.lighten(70%))[#it]

  // ---------------- code ----------------
  // code block with a small language tab on top
  show raw.where(block: true): it => block(
    width: 100%,
    radius: 6pt,
    clip: true,
    stroke: 0.6pt + luma(222),
    fill: rgb("#fcfbff"),
  )[
    #block(width: 100%, inset: (x: 10pt, y: 9pt), above: 0pt)[#it]
  ]
  show raw.where(block: false): it => box(
    fill: primary.lighten(93%),
    inset: (x: 3pt, y: 0pt),
    outset: (y: 3pt),
    radius: 3pt,
  )[#text(fill: primary.darken(30%))[#it]]

  doc
}

// ---------------------------------------------------------------
// Boxes: soft gradient card, coloured left edge, title as a small tag
// ---------------------------------------------------------------
#let colorbox(title: "", color: blue, body) = block(
  width: 100%,
  breakable: true,
  above: 1.2em,
  below: 1.2em,
  fill: gradient.linear(color.lighten(88%), color.lighten(96%)),
  stroke: (left: 3pt + color, rest: 0.5pt + color.lighten(65%)),
  radius: (right: 8pt),
  inset: (x: 1em, y: 0.85em),
)[
  #if title != "" [
    // #box(inset: (x: 0.55em, y: 0.28em), radius: 4pt, fill: color)[
    //   #text(fill: white, weight: "bold", size: 0.8em)[#title]
    // ]
    #text(fill: color.darken(50%), weight: "bold", size: 0.8em)[#title]
    
  ]
  #body
]

#let defbox(title: "", body) = colorbox(title: title, color: rgb("#4f46e5"), body)     // indigo
#let alertbox(title: "", body) = colorbox(title: title, color: rgb("#dc2626"), body)   // red
#let warnbox(title: "", body) = colorbox(title: title, color: rgb("#d97706"), body)    // amber
#let codebox(title: "", body) = colorbox(title: title, color: rgb("#475569"), body)    // slate
#let successbox(title: "", body) = colorbox(title: title, color: rgb("#16a34a"), body) // green
#let tipbox(title: "", body) = colorbox(title: title, color: rgb("#7c3aed"), body)     // violet
#let notebox(title: "", body) = colorbox(title: title, color: rgb("#a16207"), body)    // brown

// ---------------------------------------------------------------
// Added for this project: names the shared drawings use
// ---------------------------------------------------------------
#let paper = white
#let rule = luma(225)
#let sans = "Geist"
#let mono = "DejaVu Sans Mono"
#let serif = ("Georgia", "Libertinus Serif")
#let night = rgb(pal.night)
#let warm = rgb(pal.warm)
#let chart1 = rgb(pal.chart1)
#let acct = pal.acct.map(rgb)
#let warmname = pal.warmname   // so captions can name the colour
