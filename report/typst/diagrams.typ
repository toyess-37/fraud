#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge
#import "conf.typ": *

// Boxes come in three kinds: data, a step with no learning in it, and a trained model.
#let data-box(pos, body, name: none, w: auto) = node(pos, body, name: name, width: w, corner-radius: 4pt,
  fill: white, stroke: (paint: muted, thickness: 0.6pt, dash: "dashed"), inset: 7pt)
#let step-box(pos, body, name: none, w: auto) = node(pos, body, name: name, width: w, corner-radius: 4pt,
  fill: soft, stroke: 0.6pt + primary.lighten(40%), inset: 7pt)
#let model-box(pos, body, name: none, w: auto) = node(pos, body, name: name, width: w, corner-radius: 4pt,
  fill: primary, stroke: none, inset: 7pt)

#let title(t, sub) = [#text(weight: "bold")[#t] \ #text(size: 0.88em, fill: muted)[#sub]]
#let wtitle(t, sub) = [#text(weight: "bold", fill: white)[#t] \ #text(size: 0.88em, fill: white.transparentize(20%))[#sub]]

#let key(size: 7.5pt) = {
  set text(size: size, fill: muted)
  let sw(f, s) = box(width: 1.2em, height: 0.8em, fill: f, stroke: s, radius: 2pt, baseline: 0.1em)
  [#sw(white, (paint: muted, thickness: 0.6pt, dash: "dashed")) data #h(1.2em)
   #sw(soft, 0.6pt + primary.lighten(40%)) fixed step, nothing learned #h(1.2em)
   #sw(primary, none) trained model]
}

// Training: where the files come from and what is learned from them.
#let trainflow(size: 7.6pt) = {
  set text(size: size)
  set par(justify: false, leading: 0.5em)
  let w = 4.1cm
  diagram(
    spacing: (0.75cm, 0.5cm),
    edge-stroke: 0.7pt + muted,
    mark-scale: 70%,
    data-box((0, 0), title[Our generator][500 files, 5,000 rows each, every one with a different honest crowd and crews], name: <ours>, w: w),
    data-box((0, 1), title[Outside generator][written by ChatGPT, 12 of its 15 file types, 15 files each = 180], name: <out>, w: w),
    step-box((0, 2), title[Honest counter-cases][roaming shops and families sharing an account, added to the 180 only], name: <ctr>, w: w),
    edge(<out>, <ctr>, "-|>"),
    step-box((1, 1), title[Run-time front end][the same code as at test time: bits, about 6,000 candidate groups, 79 facts each], name: <front>, w: w),
    edge(<ours>, <front>, "-|>"),
    edge(<ctr>, <front>, "-|>"),
    step-box((2, 1), title[Labels per group][overlap with the best true ring (Jaccard), share of ring members], name: <lab>, w: 3.6cm),
    edge(<front>, <lab>, "-|>"),
    model-box((3, 0), wtitle[Home model][trained on the 500 files only], name: <home>, w: 3.4cm),
    model-box((3, 2), wtitle[Mixed model][trained on all 680 files], name: <mix>, w: 3.4cm),
    edge(<lab>, <home>, "-|>"),
    edge(<lab>, <mix>, "-|>"),
    data-box((3, 1), title[models/heads.json][both models as plain tree tables, about 11 MB], name: <json>, w: 3.4cm),
    edge(<home>, <json>, "-|>"),
    edge(<mix>, <json>, "-|>"),
  )
}

// What happens inside one model.
#let heads(size: 7.6pt) = {
  set text(size: size)
  set par(justify: false, leading: 0.5em)
  diagram(
    spacing: (0.7cm, 0.45cm),
    edge-stroke: 0.7pt + muted,
    mark-scale: 70%,
    data-box((0, 1), title[79 facts][for one candidate group], name: <f>, w: 2.6cm),
    model-box((1, 0), wtitle[Is it a ring?][classifier: overlap ≥ 0.5], name: <m>, w: 3.3cm),
    model-box((1, 1), wtitle[How much overlap?][regression on Jaccard], name: <i>, w: 3.3cm),
    model-box((1, 2), wtitle[How pure?][regression on member share], name: <p>, w: 3.3cm),
    edge(<f>, <m>, "-|>"), edge(<f>, <i>, "-|>"), edge(<f>, <p>, "-|>"),
    data-box((2, 0.5), title[Row facts][what each application inherits from its best groups and neighbours], name: <rf>, w: 3.4cm),
    edge(<m>, <rf>, "-|>"), edge(<i>, <rf>, "-|>"), edge(<p>, <rf>, "-|>"),
    model-box((3, 0.5), wtitle[Row model][classifier, fraud score per application, monotone in the strong signals], name: <row>, w: 3.6cm),
    edge(<rf>, <row>, "-|>"),
  )
}

// Test time: one file in, scores and rings out.
#let runflow(size: 7.6pt, w: 3.85cm, gap: (0.55cm, 0.75cm)) = {
  set text(size: size)
  set par(justify: false, leading: 0.5em)
  diagram(
    spacing: gap,
    edge-stroke: 0.7pt + muted,
    mark-scale: 70%,
    data-box((0, 0), title[applications.csv][5,000 rows, 11 columns], name: <in>, w: w),
    step-box((1, 0), title[Read and clean][names folded for Indian spellings; row order and application id dropped], name: <read>, w: w),
    step-box((2, 0), title[Compare][pairs of applications scored in bits against this file], name: <ev>, w: w),
    step-box((3, 0), title[Propose][trees, shared ids and time bursts give about 6,000 groups], name: <prop>, w: w),
    edge(<in>, <read>, "-|>"), edge(<read>, <ev>, "-|>"), edge(<ev>, <prop>, "-|>"),
    step-box((3, 1), title[Describe][79 facts per group, mostly ratios and bits], name: <desc>, w: w),
    edge(<prop>, <desc>, "-|>"),
    model-box((2, 1), wtitle[Score groups][both models, chances averaged], name: <score>, w: w),
    edge(<desc>, <score>, "-|>"),
    step-box((1, 1), title[Keep the best of each pile][drop any group that mostly repeats a better one], name: <nms>, w: w),
    edge(<score>, <nms>, "-|>"),
    step-box((0, 1), title[Choose how many][report while the next ring still raises the expected score], name: <cut>, w: w),
    edge(<nms>, <cut>, "-|>"),
    model-box((0, 2), wtitle[Score applications][row model, ties broken by weaker signals], name: <rows>, w: w),
    edge(<cut>, <rows>, "-|>"),
    step-box((1, 2), title[Repair rings][follow chains, join pieces, add complete shared-phone groups], name: <fix>, w: w),
    edge(<rows>, <fix>, "-|>"),
    data-box((2, 2), title[output.csv][fraud score and ring id per row], name: <out>, w: w),
    edge(<fix>, <out>, "-|>"),
    data-box((3, 2), title[ringview.html][a sentence and timeline per ring], name: <view>, w: w),
    edge(<out>, <view>, "-|>"),
  )
}
