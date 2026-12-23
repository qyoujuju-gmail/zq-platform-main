/** 预览分页切片：避免切断表格行等不可拆块，续页重复表头。 */

export interface PdfPreviewPageSlice {
  startY: number
  clipHeight: number
  repeatTheadHtml?: string
  repeatTheadHeight: number
  /** 当前页从表格中间续排（非表格首页） */
  isTableContinuation?: boolean
}

interface RelBox {
  top: number
  bottom: number
  el: Element
}

interface TableRegion {
  table: HTMLTableElement
  top: number
  headerBottom: number
  bottom: number
}

const AVOID_SELECTOR =
  'tr, h1, h2, h3, h4, img, pre, blockquote, .katex-display, .callout, .columns-block'

function relBox(el: Element, article: HTMLElement): RelBox {
  const ar = article.getBoundingClientRect()
  const r = el.getBoundingClientRect()
  return {
    top: r.top - ar.top + article.scrollTop,
    bottom: r.bottom - ar.top + article.scrollTop,
    el,
  }
}

function cellsBox(cells: Element[], article: HTMLElement): { top: number; bottom: number } | null {
  if (!cells.length) return null
  let top = Infinity
  let bottom = -Infinity
  for (const cell of cells) {
    const box = relBox(cell, article)
    top = Math.min(top, box.top)
    bottom = Math.max(bottom, box.bottom)
  }
  if (!Number.isFinite(top) || bottom <= top) return null
  return { top, bottom }
}

function tableHeaderRow(table: HTMLTableElement): HTMLTableRowElement | null {
  const theadRow = table.querySelector(':scope > thead > tr')
  if (theadRow instanceof HTMLTableRowElement) return theadRow

  const tbodyFirst = table.querySelector(':scope > tbody > tr')
  if (tbodyFirst instanceof HTMLTableRowElement && tbodyFirst.querySelector('th')) {
    return tbodyFirst
  }

  const first = table.querySelector(':scope > tr')
  if (first instanceof HTMLTableRowElement && first.querySelector('th')) return first

  const rows = [...table.querySelectorAll(':scope > tbody > tr, :scope > tr')]
  if (rows.length >= 2 && rows[0] instanceof HTMLTableRowElement) {
    return rows[0]
  }
  return null
}

function headerRowBox(
  headerRow: HTMLTableRowElement,
  article: HTMLElement,
): { top: number; bottom: number } | null {
  const fromCells = cellsBox([...headerRow.querySelectorAll('th, td')], article)
  if (fromCells) return fromCells
  const box = relBox(headerRow, article)
  if (box.bottom - box.top >= 1) return box
  return null
}

function collectTableRegions(article: HTMLElement): TableRegion[] {
  const regions: TableRegion[] = []
  for (const table of article.querySelectorAll('table')) {
    if (!(table instanceof HTMLTableElement)) continue
    const tableBox = relBox(table, article)
    const headerRow = tableHeaderRow(table)
    const headerBox = headerRow ? headerRowBox(headerRow, article) : null
    regions.push({
      table,
      top: tableBox.top,
      headerBottom: headerBox?.bottom ?? tableBox.top,
      bottom: tableBox.bottom,
    })
  }
  return regions
}

function findContinuationTable(regions: TableRegion[], y: number): HTMLTableElement | null {
  for (const region of regions) {
    if (y <= region.headerBottom + 0.5) continue
    if (y >= region.bottom - 0.5) continue
    return region.table
  }
  return null
}

function cloneTableHeader(table: HTMLTableElement, article: HTMLElement): {
  html: string
  height: number
} | null {
  const headerRow = tableHeaderRow(table)
  if (!headerRow) return null

  const box = headerRowBox(headerRow, article)
  const height = box ? Math.max(1, Math.ceil(box.bottom - box.top)) : 32
  const tableWidth = Math.max(1, Math.round(table.getBoundingClientRect().width))

  const origCells = [...headerRow.children] as HTMLElement[]
  const cellWidths = origCells.map((cell) => Math.max(1, Math.round(cell.getBoundingClientRect().width)))

  const row = headerRow.cloneNode(true) as HTMLTableRowElement
  const cloneCells = [...row.children] as HTMLElement[]
  cloneCells.forEach((cell, i) => {
    if (cellWidths[i]) cell.style.width = `${cellWidths[i]}px`
  })

  const html =
    `<table class="pdf-preview-repeat-table" style="width:${tableWidth}px;table-layout:fixed;border-collapse:collapse;margin:0">` +
    `<tbody>${row.outerHTML}</tbody></table>`

  return { html, height }
}

function snapCut(y: number, limit: number, boxes: RelBox[], pageH: number): number {
  let cut = limit
  for (const box of boxes) {
    if (box.top < y + 0.5) continue
    if (box.top >= limit - 0.5) continue
    if (box.bottom <= limit + 0.5) continue
    const h = box.bottom - box.top
    if (h > pageH - 1) continue
    cut = Math.min(cut, box.top)
  }
  if (cut <= y + 8) return limit
  return cut
}

function attachRepeatHeaders(
  slices: PdfPreviewPageSlice[],
  regions: TableRegion[],
  article: HTMLElement,
  repeatHeader: boolean,
  pageH: number,
): void {
  if (!repeatHeader || slices.length <= 1) return

  for (let i = 1; i < slices.length; i++) {
    const slice = slices[i]
    const table = findContinuationTable(regions, slice.startY)
    if (!table) continue
    slice.isTableContinuation = true
    if (slice.repeatTheadHtml || !repeatHeader) continue
    const cloned = cloneTableHeader(table, article)
    if (!cloned) continue
    slice.repeatTheadHtml = cloned.html
    slice.repeatTheadHeight = cloned.height
    slice.clipHeight = Math.max(1, Math.min(slice.clipHeight, pageH - cloned.height))
  }
}

export interface PdfPreviewPaginateOptions {
  splitAcrossPages?: boolean
  repeatHeader?: boolean
}

export function computePdfPreviewSlices(
  article: HTMLElement,
  contentBoxH: number,
  options?: PdfPreviewPaginateOptions,
): PdfPreviewPageSlice[] {
  const splitAcrossPages = options?.splitAcrossPages !== false
  const repeatHeader = options?.repeatHeader !== false
  const pageH = Math.max(1, contentBoxH)
  const total = Math.max(pageH, article.scrollHeight)
  const regions = collectTableRegions(article)
  const avoidSelector = splitAcrossPages
    ? AVOID_SELECTOR
    : `${AVOID_SELECTOR}, table`
  const boxes = [...article.querySelectorAll(avoidSelector)].map((el) =>
    relBox(el, article),
  )

  const slices: PdfPreviewPageSlice[] = []
  let y = 0
  let guard = 0
  while (y < total - 1 && guard++ < 200) {
    const continuationTable =
      splitAcrossPages ? findContinuationTable(regions, y) : null
    const isTableContinuation = !!continuationTable
    const repeated =
      repeatHeader && continuationTable
        ? cloneTableHeader(continuationTable, article)
        : null
    const theadH = repeated?.height ?? 0
    const avail = Math.max(1, pageH - theadH)
    const limit = y + avail
    const cut = snapCut(y, Math.min(limit, total), boxes, avail)
    slices.push({
      startY: y,
      clipHeight: Math.max(1, cut - y),
      repeatTheadHtml: repeated?.html,
      repeatTheadHeight: theadH,
      isTableContinuation,
    })
    if (cut <= y) break
    y = cut
  }

  const result =
    slices.length > 0
      ? slices
      : [{ startY: 0, clipHeight: pageH, repeatTheadHeight: 0 }]

  if (splitAcrossPages) {
    attachRepeatHeaders(result, regions, article, repeatHeader, pageH)
  }

  return result
}
