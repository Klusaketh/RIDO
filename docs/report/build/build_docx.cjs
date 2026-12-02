// Converts the report's Markdown source into a formatted .docx (A4, college report layout).
// Usage: node build_docx.cjs <report.md> <out.docx> [pagemap.json]
// pagemap.json (optional) maps entry ids to body page numbers for the static contents lists.
const fs = require('fs')
const path = require('path')
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, ShadingType, AlignmentType,
  HeadingLevel, LevelFormat, BorderStyle, Header, Footer, PageNumber, PageBreak, Bookmark, InternalHyperlink,
  TabStopType, TabStopPosition, LeaderType, NumberFormat, VerticalAlign, UnderlineType,
} = require('docx')

const [mdPath, outPath, mapPath] = process.argv.slice(2)
const baseDir = path.dirname(mdPath)
const pageMap = mapPath && fs.existsSync(mapPath) ? JSON.parse(fs.readFileSync(mapPath, 'utf8')) : null
const src = fs.readFileSync(mdPath, 'utf8')

// ---------- layout constants (DXA: 1440 = 1 inch)
const PAGE_W = 11906, PAGE_H = 16838 // A4
const M_LEFT = 1800, M_RIGHT = 1440, M_TOP = 1440, M_BOTTOM = 1440
const CONTENT_W = PAGE_W - M_LEFT - M_RIGHT // 8666 DXA = 6.02 in
const CONTENT_PX = Math.floor((CONTENT_W / 1440) * 96)
const BODY_FONT = 'Times New Roman', HEAD_FONT = 'Arial'
const INK = '1F2937', MUTED = '4B5563', RULE = 'A0AEC0', TH_FILL = 'E8ECF4', NOTE_FILL = 'F1F4F9'

// ---------- front matter
let meta = {}
let body = src
const fm = src.match(/^---\n([\s\S]*?)\n---\n/)
if (fm) {
  for (const line of fm[1].split('\n')) { const m = line.match(/^(\w+):\s*"(.*)"$/); if (m) meta[m[1]] = m[2] }
  body = src.slice(fm[0].length)
}

// ---------- inline markdown -> runs
function runs(text, base = {}) {
  const out = []
  const re = /(\*\*[^*]+\*\*|\*[^*\s][^*]*\*|`[^`]+`)/g
  let last = 0, m
  while ((m = re.exec(text))) {
    if (m.index > last) out.push(new TextRun({ text: text.slice(last, m.index), ...base }))
    const t = m[0]
    if (t.startsWith('**')) out.push(new TextRun({ text: t.slice(2, -2), bold: true, ...base }))
    else if (t.startsWith('`')) out.push(new TextRun({ text: t.slice(1, -1), font: 'Courier New', size: (base.size || 24) - 2, ...base, ...{ font: 'Courier New' } }))
    else out.push(new TextRun({ text: t.slice(1, -1), italics: true, ...base }))
    last = m.index + t.length
  }
  if (last < text.length) out.push(new TextRun({ text: text.slice(last), ...base }))
  return out
}
const plain = (t) => t.replace(/\*\*|`/g, '').replace(/\*([^*]+)\*/g, '$1')

// ---------- parse blocks
const lines = body.split('\n')
const blocks = []
for (let i = 0; i < lines.length;) {
  const l = lines[i]
  if (!l.trim()) { i++; continue }
  let m
  if ((m = l.match(/^(#{1,3})\s+(.*)$/))) { blocks.push({ t: 'h', level: m[1].length, text: m[2].trim() }); i++; continue }
  if ((m = l.match(/^!\[(.*)\]\((.*?)\)(\{width=(\d+)%\})?\s*$/))) { blocks.push({ t: 'img', cap: m[1], src: m[2], w: m[4] ? +m[4] : 100 }); i++; continue }
  if ((m = l.match(/^Table:\s*(.*)$/))) { blocks.push({ t: 'tcap', text: m[1] }); i++; continue }
  if (l.startsWith('|')) {
    const rows = []
    while (i < lines.length && lines[i].startsWith('|')) { rows.push(lines[i]); i++ }
    const cells = rows.filter((r) => !/^\|\s*-/.test(r)).map((r) => r.replace(/^\||\|$/g, '').split('|').map((c) => c.trim()))
    blocks.push({ t: 'table', head: cells[0], rows: cells.slice(1) }); continue
  }
  if (l.startsWith('>')) {
    const q = []
    while (i < lines.length && lines[i].startsWith('>')) { q.push(lines[i].replace(/^>\s?/, '')); i++ }
    blocks.push({ t: 'quote', lines: q }); continue
  }
  if (/^(\s*)[-]\s+/.test(l) || /^\d+\.\s+/.test(l)) {
    const ordered = /^\d+\.\s+/.test(l)
    const items = []
    while (i < lines.length && (ordered ? /^\d+\.\s+/.test(lines[i]) : /^-\s+/.test(lines[i]))) {
      items.push(lines[i].replace(/^(\d+\.|-)\s+/, '')); i++
    }
    blocks.push({ t: ordered ? 'ol' : 'ul', items }); continue
  }
  const para = []
  while (i < lines.length && lines[i].trim() && !/^(#|!\[|Table:|\||>|-\s|\d+\.\s)/.test(lines[i])) { para.push(lines[i].trim()); i++ }
  if (para.length) blocks.push({ t: 'p', text: para.join(' ') })
  else i++
}

// ---------- numbering for captions and ids for headings
let fig = 0, tab = 0, hid = 0, listInst = 0
const toc = [], lof = [], lot = []
for (const b of blocks) {
  if (b.t === 'h' && b.level <= 2) { b.id = `h${++hid}`; toc.push({ id: b.id, level: b.level, text: b.text }) }
  else if (b.t === 'h') b.id = `h${++hid}`
  if (b.t === 'img') { b.n = ++fig; b.id = `f${b.n}`; lof.push({ id: b.id, text: `Figure ${b.n}: ${plain(b.cap)}` }) }
  if (b.t === 'tcap') { b.n = ++tab; b.id = `t${b.n}`; lot.push({ id: b.id, text: `Table ${b.n}: ${plain(b.text)}` }) }
}

// ---------- block -> docx elements
const P = (opts) => new Paragraph(opts)
function image(b) {
  const file = path.join(baseDir, b.src)
  const buf = fs.readFileSync(file)
  const w0 = buf.readUInt32BE(16), h0 = buf.readUInt32BE(20) // PNG IHDR
  let w = Math.round(CONTENT_PX * b.w / 100), h = Math.round(w * h0 / w0)
  const maxH = 820 // keep image + caption on one page
  if (h > maxH) { h = maxH; w = Math.round(h * w0 / h0) }
  return [
    P({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 160, after: 60 }, children: [new ImageRun({ type: 'png', data: buf, transformation: { width: w, height: h }, altText: { title: b.cap, description: b.cap, name: path.basename(file) } })] }),
    P({ alignment: AlignmentType.CENTER, spacing: { after: 240 }, children: [new Bookmark({ id: b.id, children: [new TextRun({ text: `Figure ${b.n}: `, bold: true, size: 21, font: BODY_FONT }), ...runs(b.cap, { italics: true, size: 21, font: BODY_FONT })] })] }),
  ]
}
function table(b) {
  const n = b.head.length
  // column widths proportional to the longest text in each column, with sensible minimums
  const cols = b.head.map((h, c) => [h, ...b.rows.map((r) => r[c] || '')].map(plain))
  const minW = cols.map((col) => Math.max(...col.map((t) => Math.max(...t.split(/\s+/).map((w) => w.length)))) * 105 + 260)
  const want = cols.map((col) => Math.max(...col.map((t) => Math.min(t.length, 70))) * 105 + 260)
  const minSum = minW.reduce((a, c) => a + c, 0)
  const extra = want.map((w, c) => Math.max(w - minW[c], 0)), extraSum = extra.reduce((a, c) => a + c, 0) || 1
  const spare = Math.max(CONTENT_W - minSum, 0)
  const widths = minSum >= CONTENT_W ? minW.map((w) => Math.floor(CONTENT_W * w / minSum)) : minW.map((w, c) => Math.floor(w + spare * extra[c] / extraSum))
  widths[n - 1] += CONTENT_W - widths.reduce((a, c) => a + c, 0)
  const border = { style: BorderStyle.SINGLE, size: 4, color: RULE }
  const borders = { top: border, bottom: border, left: border, right: border }
  const cell = (text, c, head) => new TableCell({
    width: { size: widths[c], type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    shading: head ? { type: ShadingType.CLEAR, fill: TH_FILL, color: 'auto' } : undefined,
    margins: { top: 60, bottom: 60, left: 100, right: 100 },
    children: [P({ spacing: { before: 0, after: 0, line: 252 }, children: runs(text, { size: 20, font: BODY_FONT, bold: head || undefined }) })],
  })
  return new Table({
    width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: widths,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: b.head.map((h, c) => cell(h, c, true)) }),
      ...b.rows.map((r) => new TableRow({ cantSplit: true, children: b.head.map((_, c) => cell(r[c] || '', c, false)) }))],
  })
}
function heading(b) {
  const lvl = [null, HeadingLevel.HEADING_1, HeadingLevel.HEADING_2, HeadingLevel.HEADING_3][b.level]
  return P({ heading: lvl, pageBreakBefore: b.level === 1, children: [new Bookmark({ id: b.id, children: [new TextRun(plain(b.text))] })] })
}
function entryLine(e, indent, bold) {
  const page = pageMap ? String(pageMap[e.id] ?? '') : '00'
  return P({
    tabStops: [{ type: TabStopType.RIGHT, position: CONTENT_W, leader: LeaderType.DOT }],
    indent: { left: indent }, spacing: { before: bold ? 100 : 20, after: 20 },
    children: [new InternalHyperlink({ anchor: e.id, children: [new TextRun({ text: e.text, bold, font: BODY_FONT, size: 23, color: INK, underline: { type: UnderlineType.NONE } }), new TextRun({ text: `\t${page}`, bold, font: BODY_FONT, size: 23, color: INK, underline: { type: UnderlineType.NONE } })] })],
  })
}
const frontHeading = (t) => P({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 300 }, children: [new TextRun({ text: t, bold: true, font: HEAD_FONT, size: 30, color: INK })] })

const bodyEls = []
for (const b of blocks) {
  if (b.t === 'h') bodyEls.push(heading(b))
  else if (b.t === 'p') bodyEls.push(P({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 140, line: 330 }, children: runs(b.text) }))
  else if (b.t === 'ul') b.items.forEach((it) => bodyEls.push(P({ numbering: { reference: 'bullets', level: 0 }, alignment: AlignmentType.LEFT, spacing: { after: 70, line: 312 }, children: runs(it) })))
  else if (b.t === 'ol') { const inst = ++listInst; b.items.forEach((it) => bodyEls.push(P({ numbering: { reference: 'numbers', level: 0, instance: inst }, spacing: { after: 70, line: 312 }, children: runs(it) }))) }
  else if (b.t === 'img') bodyEls.push(...image(b))
  else if (b.t === 'tcap') bodyEls.push(P({ keepNext: true, alignment: AlignmentType.CENTER, spacing: { before: 200, after: 80 }, children: [new Bookmark({ id: b.id, children: [new TextRun({ text: `Table ${b.n}: `, bold: true, size: 21, font: BODY_FONT }), ...runs(b.text, { italics: true, size: 21, font: BODY_FONT })] })] }))
  else if (b.t === 'table') { bodyEls.push(table(b)); bodyEls.push(P({ spacing: { after: 120 }, children: [] })) }
  else if (b.t === 'quote') {
    const inst = ++listInst
    b.lines.forEach((ql, k) => {
      const first = k === 0, lastLine = k === b.lines.length - 1
      const common = { shading: { type: ShadingType.CLEAR, fill: NOTE_FILL, color: 'auto' }, border: { left: { style: BorderStyle.SINGLE, size: 18, color: '6B7FB3', space: 8 } }, spacing: { before: first ? 120 : 0, after: lastLine ? 200 : 40, line: 300 }, indent: { left: 240, right: 120 } }
      let m
      if ((m = ql.match(/^-\s+(.*)$/))) bodyEls.push(P({ ...common, numbering: { reference: 'quoteBullets', level: 0 }, children: runs(m[1], { size: 22 }) }))
      else bodyEls.push(P({ ...common, children: runs(ql, { size: 22 }) }))
    })
  }
}

// ---------- front matter section: title page, contents, lists
const students = (meta.students || '').split('·').map((s) => s.trim()).filter(Boolean)
const C = (text, o = {}) => P({ alignment: AlignmentType.CENTER, spacing: { before: o.before || 0, after: o.after ?? 120 }, children: [new TextRun({ text, font: o.font || BODY_FONT, size: o.size || 24, bold: o.bold, italics: o.italics, color: o.color || INK })] })
const titlePage = [
  C('A Project Report on', { before: 600, size: 26, italics: true, color: MUTED }),
  C('RIDO', { before: 200, size: 72, bold: true, font: HEAD_FONT, after: 60 }),
  C('Vehicle Rental Management System', { size: 36, bold: true, font: HEAD_FONT, after: 120 }),
  C('with AI-assisted search, recommendations, pricing and business insights', { size: 24, italics: true, color: MUTED, after: 500 }),
  C('Submitted in partial fulfilment of the requirements for the award of the degree of', { size: 23, color: MUTED }),
  C('BACHELOR OF TECHNOLOGY', { size: 26, bold: true, after: 60 }),
  C('in [Branch Name]', { size: 24, after: 420 }),
  C('Submitted by', { size: 23, italics: true, color: MUTED, after: 80 }),
  ...students.map((s) => C(s, { size: 25, bold: true, after: 40 })),
  C('Under the guidance of', { before: 380, size: 23, italics: true, color: MUTED, after: 80 }),
  C(meta.guide || '[Guide Name]', { size: 26, bold: true, after: 500 }),
  C(meta.department || '', { size: 25, bold: true, after: 60 }),
  C(meta.institution || '', { size: 24, after: 60 }),
  C(meta.year || '', { size: 24 }),
]
const tocEls = [frontHeading('Table of Contents'), ...toc.map((e) => entryLine({ ...e, text: plain(e.text) }, e.level === 1 ? 0 : 400, e.level === 1))]
const lofEls = [P({ children: [new PageBreak()] }), frontHeading('List of Figures'), ...lof.map((e) => entryLine(e, 0, false))]
const lotEls = [P({ children: [new PageBreak()] }), frontHeading('List of Tables'), ...lot.map((e) => entryLine(e, 0, false))]

const pageNumFooter = (fmt) => new Footer({ children: [P({ alignment: AlignmentType.CENTER, children: [new TextRun({ children: [PageNumber.CURRENT], font: BODY_FONT, size: 20, color: MUTED })] })] })
const runningHeader = new Header({ children: [P({ alignment: AlignmentType.RIGHT, border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: RULE, space: 4 } }, children: [new TextRun({ text: 'RIDO – Vehicle Rental Management System', font: BODY_FONT, size: 18, italics: true, color: MUTED })] })] })
const pageProps = (start, fmt) => ({ page: { size: { width: PAGE_W, height: PAGE_H }, margin: { top: M_TOP, bottom: M_BOTTOM, left: M_LEFT, right: M_RIGHT, header: 708, footer: 708 }, pageNumbers: { start, formatType: fmt } } })

const H = (size, before, after) => ({ run: { font: HEAD_FONT, size, bold: true, color: INK }, paragraph: { spacing: { before, after }, keepNext: true, keepLines: true } })
const doc = new Document({
  creator: 'RIDO project team', title: 'RIDO – Vehicle Rental Management System: Project Documentation',
  description: 'B.Tech project report for RIDO, a three-tier vehicle rental management system',
  styles: {
    default: { document: { run: { font: BODY_FONT, size: 24, color: INK } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...H(34, 0, 280), paragraph: { spacing: { before: 0, after: 280 }, keepNext: true, keepLines: true, outlineLevel: 0, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: '6B7FB3', space: 6 } } } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...H(28, 300, 140), paragraph: { spacing: { before: 300, after: 140 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: 'Heading3', name: 'Heading 3', basedOn: 'Normal', next: 'Normal', quickFormat: true, ...H(25, 220, 100), paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
    ],
  },
  numbering: { config: [
    { reference: 'bullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    { reference: 'numbers', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 540, hanging: 360 } } } }] },
    { reference: 'quoteBullets', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 600, hanging: 300 } } } }] },
    { reference: 'quoteNumbers', levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 640, hanging: 360 } } } }] },
  ] },
  features: { updateFields: false },
  sections: [
    { properties: { ...pageProps(1, NumberFormat.LOWER_ROMAN), titlePage: true }, footers: { default: pageNumFooter(), first: new Footer({ children: [] }) }, children: [...titlePage, P({ children: [new PageBreak()] }), ...tocEls, ...lofEls, ...lotEls] },
    { properties: pageProps(1, NumberFormat.DECIMAL), headers: { default: runningHeader }, footers: { default: pageNumFooter() }, children: bodyEls },
  ],
})

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(outPath, buf)
  fs.writeFileSync(outPath + '.entries.json', JSON.stringify({ toc, lof, lot }, null, 1))
  console.log(`wrote ${outPath}: ${toc.length} contents entries, ${lof.length} figures, ${lot.length} tables`)
})
