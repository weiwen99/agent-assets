// 手机长图海报模板 · 纸感版（1080 px 宽，高度随内容）
//
// 视觉语言：纸白底、宋体标题与数字、砖红强调、细线分区；不用卡片、阴影、渐变。
// 只改文案与数据，不改本文件顶部的 token 与版式顺序。
//
// 渲染：<skill-directory>/scripts/render-typst.sh <skill-directory>/assets/poster.typ out.png
// 需要字体 Noto Serif CJK SC / Noto Sans CJK SC；运行环境可能由服务环境提供
// TYPST_FONT_PATHS，其它环境用 TYPST_FONT_PATHS 指定目录或安装到系统字体目录。

#set page(width: 1080pt, height: auto, margin: 0pt, fill: rgb("#fefbf6"))
#set text(
  font: ("Noto Serif CJK SC", "Noto Sans CJK SC"),
  size: 24pt,
  fill: rgb("#1c1a17"),
  lang: "zh",
  region: "cn",
  number-width: "tabular",
)
#set par(leading: 0.68em, spacing: 1.1em, justify: true)

#let ink = rgb("#1c1a17")
#let muted = rgb("#7b7164")
#let faint = rgb("#a79b8b")
#let rule = rgb("#d8ccb9")
#let track = rgb("#e8ddcc")
#let accent = rgb("#c66441")
#let accent-deep = rgb("#a02224")
#let highlight = rgb("#fbeeea")
#let codebg = rgb("#f0e4cc")
#let good = rgb("#2f7d5b")
#let bad = rgb("#b3261e")
#let serif = "Noto Serif CJK SC"
#let sans = "Noto Sans CJK SC"
#let mono = "DejaVu Sans Mono"

// 比例条：pct 用真实比例（0..1）；接近 0 时保留最小可见宽度。
#let bar(pct, color: accent) = box(width: 100%, height: 12pt, fill: track, radius: 6pt)[
  #box(width: calc.max(pct * 100%, 0.6%), height: 12pt, fill: color, radius: 6pt)
]

// 状态标签：绿=健康/已核验，红=故障/未公开，砖红=推算/估计。
#let status(color, label) = box[
  #box(baseline: 0.28em)[#circle(radius: 4.5pt, fill: color)]#h(8pt)#text(
    font: sans,
    size: 21pt,
    fill: color,
  )[#label]
]

#let section-head(title, hint: none) = {
  grid(
    columns: (6pt, 1fr, auto),
    align: (left + horizon, left + horizon, right + horizon),
    gutter: 14pt,
    [ #box(width: 6pt, height: 32pt, fill: accent-deep) ],
    [ #text(font: serif, weight: "bold", size: 33pt)[#title] ],
    [ #if hint != none { text(font: sans, size: 19pt, fill: muted)[#hint] } ],
  )
  v(16pt)
}

// 序号列表行：整数序号、主题、注释、真实比例条、右对齐数值。
#let list-row(n, title, note, pct, value, unknown: false) = {
  grid(
    columns: (26pt, 1fr, 220pt, 170pt),
    align: (left + top, left + top, left + horizon, right + horizon),
    gutter: 0pt,
    [ #text(font: serif, size: 21pt, fill: faint)[#n] ],
    [
      #text(font: serif, weight: "bold", size: 26pt)[#title]
      #v(3pt)
      #text(font: sans, size: 17pt, fill: muted)[#note]
    ],
    [
      #if unknown {
        line(length: 100%, stroke: (paint: rule, thickness: 0.75pt, dash: "dotted"))
      } else {
        bar(pct)
      }
    ],
    [ #text(font: sans, size: 18pt, fill: if unknown { bad } else { muted })[#value] ],
  )
  v(13pt)
  line(length: 100%, stroke: 0.75pt + rule)
}

#block(width: 100%, inset: (x: 64pt, top: 50pt, bottom: 56pt))[
  // ── 报头：栏目名 + 品牌或日期 ─────────────────────────────────────────
  #grid(
    columns: (1fr, auto),
    align: (left + horizon, right + horizon),
    [ #text(font: sans, size: 19pt, tracking: 0.16em, fill: muted)[栏目名 · 报告类型] ],
    [ #text(font: serif, weight: "bold", size: 22pt)[来源或日期] ],
  )

  // ── 标题与导语 ───────────────────────────────────────────────────────
  #v(24pt)
  #text(font: serif, weight: "bold", size: 72pt)[一句话结论标题]

  #v(16pt)
  #text(font: sans, size: 26pt, fill: rgb("#4a443c"))[
    第一行导语：对象与最关键的事实。\
    第二行导语：量级或时间口径。
  ]

  // ── 代码或原文引用条 ─────────────────────────────────────────────────
  #v(26pt)
  #block(width: 100%, fill: codebg, radius: 3pt, inset: (x: 26pt, y: 19pt))[
    #text(font: mono, size: 22pt)[字段或命令 = ]#text(font: mono, size: 22pt, weight: "bold")[值]
  ]

  // ── 关键数字：四栏 ───────────────────────────────────────────────────
  #v(30pt)
  #grid(
    columns: (1fr, 1fr, 1fr, 1fr),
    stroke: (x, y) => if x == 0 { none } else { (left: 0.75pt + rule) },
    [
      #align(center)[
        #text(font: serif, weight: "bold", size: 58pt)[0.00]#text(size: 22pt, fill: muted)[ 单位]
        #v(4pt)
        #text(font: sans, size: 19pt, fill: muted)[关键数字一]
        #v(2pt)
        #text(font: sans, size: 17pt, fill: faint)[口径或换算]
      ]
    ],
    [
      #align(center)[
        #text(font: serif, weight: "bold", size: 58pt)[0.0]#text(size: 22pt, fill: muted)[%]
        #v(4pt)
        #text(font: sans, size: 19pt, fill: muted)[关键数字二]
        #v(2pt)
        #text(font: sans, size: 17pt, fill: faint)[上限或对照]
      ]
    ],
    [
      #align(center)[
        #text(font: serif, weight: "bold", size: 58pt)[0,000]#text(size: 22pt, fill: muted)[ 单位]
        #v(4pt)
        #text(font: sans, size: 19pt, fill: muted)[关键数字三]
        #v(2pt)
        #text(font: sans, size: 17pt, fill: faint)[口径或换算]
      ]
    ],
    [
      #align(center)[
        #text(font: serif, weight: "bold", size: 58pt)[0]#text(size: 22pt, fill: muted)[ 单位]
        #v(4pt)
        #text(font: sans, size: 19pt, fill: muted)[关键数字四]
        #v(2pt)
        #text(font: sans, size: 17pt, fill: faint)[口径或换算]
      ]
    ],
  )

  // ── 证据一：一个比例 + 四个状态 ───────────────────────────────────────
  #v(38pt)
  #section-head("关键证据", hint: "采集方法")
  #grid(
    columns: (1fr, auto),
    align: (left + horizon, right + horizon),
    [ #text(font: serif, weight: "bold", size: 52pt, fill: good)[0.0%]#text(
        size: 20pt,
        fill: muted,
      )[ 已用] ],
    [
      #text(font: sans, size: 19pt, fill: muted)[剩余 100%]
      #v(2pt)
      #text(font: sans, size: 19pt, fill: muted)[标称上限 000，已用 00]
    ],
  )
  #v(10pt)
  #bar(0.015, color: good)
  #v(6pt)
  #grid(
    columns: (1fr, 1fr),
    align: (left + horizon, right + horizon),
    [ #text(font: sans, size: 17pt, fill: faint)[起点] ],
    [ #text(font: sans, size: 17pt, fill: faint)[上限] ],
  )
  #v(20pt)
  #block(width: 100%, stroke: (left: 3pt + accent), inset: (left: 20pt, y: 4pt))[
    #text(font: sans, size: 22pt)[
      按当前速率推算的结论句；写明推算口径，不把估计写成实测。
    ]
  ]

  #v(22pt)
  #grid(
    columns: (1fr, 1fr, 1fr, 1fr),
    stroke: (x, y) => if x == 0 { none } else { (left: 0.75pt + rule) },
    [
      #block(inset: (x: 14pt, y: 8pt))[
        #text(font: sans, size: 17pt, fill: muted)[状态一]#v(4pt)#text(
          font: serif,
          weight: "bold",
          size: 30pt,
          fill: good,
        )[正常]
      ]
    ],
    [
      #block(inset: (x: 14pt, y: 8pt))[
        #text(font: sans, size: 17pt, fill: muted)[状态二]#v(4pt)#text(
          font: serif,
          weight: "bold",
          size: 30pt,
          fill: good,
        )[0]
      ]
    ],
    [
      #block(inset: (x: 14pt, y: 8pt))[
        #text(font: sans, size: 17pt, fill: muted)[状态三]#v(4pt)#text(
          font: serif,
          weight: "bold",
          size: 30pt,
          fill: good,
        )[0]
      ]
    ],
    [
      #block(inset: (x: 14pt, y: 8pt))[
        #text(font: sans, size: 17pt, fill: muted)[状态四]#v(4pt)#text(
          font: serif,
          weight: "bold",
          size: 30pt,
          fill: good,
        )[无]
      ]
    ],
  )

  // ── 证据二：序号列表与真实比例（8 行为准，可增减） ────────────────────
  #v(38pt)
  #section-head("分项与占比", hint: "条越长占比越大")
  #list-row("1", "分项名称", "口径或说明", 0.62, "0 项 · 000 行")
  #list-row("2", "分项名称", "口径或说明", 0.25, "0 项 · 000 行")
  #list-row("3", "分项名称", "口径或说明", 0.92, "0 项 · 000 行")
  #list-row("4", "分项名称", "口径或说明", 0.48, "0 项 · 000 行")
  #list-row("5", "分项名称", "口径或说明", 0.66, "0 项 · 000 行")
  #list-row("6", "分项名称", "口径或说明", 0.0, "未公开", unknown: true)
  #list-row("7", "分项名称", "口径或说明", 0.18, "0 项 · 000 行")
  #list-row("8", "分项名称", "口径或说明", 0.34, "0 项 · 000 行")

  #v(10pt)
  #text(font: sans, size: 18pt, fill: muted)[补充说明：未列入上表的部分及其范围。]

  // ── 核验状态：一行为一项，异常行用浅底 ───────────────────────────────
  #v(38pt)
  #section-head("核验状态", hint: "逐项核对")
  #table(
    columns: (1fr, 160pt, 1.25fr),
    stroke: none,
    inset: (x: 8pt, y: 14pt),
    align: (left + horizon, left + horizon, left + horizon),
    [项目一], [#status(good, "已核验")], [来源与范围],
    table.hline(stroke: 0.75pt + rule),
    [项目二], [#status(good, "已核验")], [来源与范围],
    table.hline(stroke: 0.75pt + rule),
    [项目三], [#status(good, "已核验")], [来源与范围],
    table.hline(stroke: 0.75pt + rule),
    table.cell(fill: highlight)[项目四], table.cell(fill: highlight)[#status(
        bad,
        "未公开",
      )], table.cell(fill: highlight)[不能核验的原因],
    table.hline(stroke: 0.75pt + rule),
    [项目五], [#status(accent, "推算")], [推算口径与边界],
    table.hline(stroke: 0.75pt + rule),
  )

  // ── 记录或口径：键值表 ───────────────────────────────────────────────
  #v(38pt)
  #section-head("记录与口径", hint: "累计值")
  #table(
    columns: (1fr, 1fr),
    stroke: none,
    inset: (x: 8pt, y: 15pt),
    align: (left + horizon, right + horizon),
    [字段一], [0,000 单位],
    table.hline(stroke: 0.75pt + rule),
    [字段二], [0 单位],
    table.hline(stroke: 0.75pt + rule),
    [字段三], [#text(fill: good)[正常]],
    table.hline(stroke: 0.75pt + rule),
    [字段四], [0.0 单位],
    table.hline(stroke: 0.75pt + rule),
    [字段五], [≈0 单位],
    table.hline(stroke: 0.75pt + rule),
    [字段六], [#text(fill: good)[已启用]],
    table.hline(stroke: 0.75pt + rule),
  )

  // ── 结论：三条可转述的话 ─────────────────────────────────────────────
  #v(38pt)
  #line(length: 100%, stroke: 0.75pt + rule)
  #v(24pt)
  #text(font: serif, weight: "bold", size: 33pt)[结论]
  #v(16pt)
  #grid(
    columns: (28pt, 1fr),
    row-gutter: 18pt,
    align: (left + top, left + top),
    [ #text(font: serif, size: 23pt, fill: accent)[1] ],
    [ #text(font: sans, size: 26pt)[*结论一。* 支撑事实与是否需要处理。] ],
    [ #text(font: serif, size: 23pt, fill: accent)[2] ],
    [ #text(font: sans, size: 26pt)[*结论二。* 风险项与下一步动作。] ],
    [ #text(font: serif, size: 23pt, fill: accent)[3] ],
    [ #text(font: sans, size: 26pt)[*结论三。* 结构性限制与影响范围。] ],
  )

  // ── 页脚：来源、时间、方法 ───────────────────────────────────────────
  #v(34pt)
  #line(length: 100%, stroke: 0.75pt + rule)
  #v(14pt)
  #text(font: sans, size: 17pt, fill: muted)[数据来源：采集方法 · 对象与位置 · 采集时间]
  #v(3pt)
  #text(font: sans, size: 17pt, fill: muted)[规格来源：标称参数出处]
  #v(3pt)
  #text(font: sans, size: 17pt, fill: muted)[未验证项与口径限制。]
]
