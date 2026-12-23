import type { PdfExportSettings } from './pdf-export'
import { pdfPageDimensionsPx, resolveTablePdfOptions } from './pdf-export'
import { getMarkEditorLocale } from '../i18n/t'

function escapeHtml(str: string): string {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

const DEFAULT_BODY_FONT =
  "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', " +
  "'Hiragino Sans GB', 'Microsoft YaHei', 'Helvetica Neue', Helvetica, Arial, sans-serif"

const GENERIC_FONT_FAMILIES = new Set([
  'serif',
  'sans-serif',
  'monospace',
  'cursive',
  'fantasy',
  'system-ui',
  'ui-serif',
  'ui-sans-serif',
  'ui-monospace',
  'ui-rounded',
  'emoji',
  'math',
  // 不含 fangsong：会与中文字体 FangSong（仿宋）冲突
])

/** 把单据字体接口的 CSS 栈转成可安全写入 stylesheet 的 font-family */
export function resolveExportFontFamily(raw?: string | null): string {
  const trimmed = (raw ?? '').trim()
  if (!trimmed || /[{};<>\\]/.test(trimmed)) return DEFAULT_BODY_FONT
  const parts = trimmed
    .split(',')
    .map((part) => part.trim().replace(/^['"]|['"]$/g, '').trim())
    .filter(Boolean)
  if (!parts.length) return DEFAULT_BODY_FONT
  const quoted: string[] = []
  for (const name of parts) {
    if (/[{};<>\\]/.test(name)) return DEFAULT_BODY_FONT
    if (GENERIC_FONT_FAMILIES.has(name.toLowerCase())) {
      quoted.push(name.toLowerCase())
      continue
    }
    if (/^[a-zA-Z][\w-]*$/.test(name)) {
      quoted.push(name)
      continue
    }
    quoted.push(`'${name.replace(/'/g, "\\'")}'`)
  }
  if (!quoted.length) return DEFAULT_BODY_FONT
  const hasGeneric = quoted.some((name) => GENERIC_FONT_FAMILIES.has(name))
  if (!hasGeneric) quoted.push('sans-serif')
  return quoted.join(', ')
}

export function getExportStyles(fontFamily?: string): string {
  const bodyFont = resolveExportFontFamily(fontFamily)
  return `
* { margin: 0; padding: 0; box-sizing: border-box; }

body {
  font-family: ${bodyFont};
  color: #1d1d1f;
  background: #ffffff;
  line-height: 1.7;
  -webkit-font-smoothing: antialiased;
}

.export-content {
  font-family: ${bodyFont};
  max-width: 800px;
  margin: 0 auto;
  padding: 2rem 3rem;
}

h1 { font-size: 2rem; font-weight: 700; margin: 1.5rem 0 0.5rem; line-height: 1.2; }
h2 { font-size: 1.5rem; font-weight: 600; margin: 1.25rem 0 0.5rem; line-height: 1.3; }
h3 { font-size: 1.25rem; font-weight: 600; margin: 1rem 0 0.5rem; line-height: 1.4; }
p { margin: 0.25rem 0; line-height: 1.7; min-height: 1em; }

ul { list-style: disc; padding-left: 1.5rem; margin: 0.25rem 0; }
ol { list-style: decimal; padding-left: 1.5rem; margin: 0.25rem 0; }
li { margin: 0.125rem 0; }
li p { margin: 0; }

ul[data-type='taskList'] {
  list-style: none;
  padding-left: 0;
}
ul[data-type='taskList'] li {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
}
ul[data-type='taskList'] li > label {
  flex-shrink: 0;
  margin-top: 0.25rem;
}
ul[data-type='taskList'] li > label input[type='checkbox'] {
  width: 1rem;
  height: 1rem;
  accent-color: #007aff;
}
ul[data-type='taskList'] li > div { flex: 1; min-width: 0; }
ul[data-type='taskList'] li[data-checked='true'] > div {
  text-decoration: line-through;
  color: #86868b;
}

blockquote {
  border-left: 3px solid #007aff;
  padding-left: 1rem;
  margin: 0.75rem 0;
  color: #494949;
}

code {
  background-color: rgba(0,0,0,0.03);
  padding: 0.125rem 0.375rem;
  border-radius: 4px;
  font-family: ui-monospace, 'SFMono-Regular', Menlo, Monaco, Consolas, monospace;
  font-size: 0.875em;
  color: #f56c6c;
}

pre {
  background-color: #f0f0f0;
  color: #1d1d1f;
  padding: 1rem;
  border-radius: 8px;
  overflow-x: auto;
  margin: 0.75rem 0;
}
pre code {
  background-color: transparent;
  padding: 0;
  color: inherit;
  font-size: 0.875rem;
}

a { color: #007aff; text-decoration: underline; }

hr {
  border: none;
  border-top: 1px solid rgba(0,0,0,0.09);
  margin: 1.5rem 0;
}

.columns-block {
  display: grid;
  gap: 12px;
  margin: 0.75rem 0;
}
.columns-block[data-columns='2'] {
  grid-template-columns: repeat(2, 1fr);
}
.columns-block[data-columns='3'] {
  grid-template-columns: repeat(3, 1fr);
}
.columns-block[data-columns='4'] {
  grid-template-columns: repeat(4, 1fr);
}
.column-block {
  min-width: 0;
}

table {
  border-collapse: collapse;
  width: 100%;
  margin: 0.75rem 0;
  font-size: 0.9375rem;
}
th, td {
  border: 1px solid rgba(0,0,0,0.12);
  padding: 0.5rem 0.75rem;
  text-align: left;
}
th {
  background-color: rgba(0,0,0,0.03);
  font-weight: 600;
}

img {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
  margin: 0.5rem 0;
}

.callout {
  padding: 1rem;
  border-radius: 8px;
  margin: 0.75rem 0;
  background-color: rgba(0,122,255,0.06);
  border-left: 4px solid #007aff;
}

.katex-display { margin: 1rem 0; overflow-x: auto; }

h1, h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
pre, blockquote, img, .katex-display, .callout, .columns-block {
  break-inside: avoid;
  page-break-inside: avoid;
}

@media print {
  body { background: white; }
  .export-content { max-width: none; padding: 0; }
  pre { white-space: pre-wrap; word-wrap: break-word; }
}
`
}

export function buildTablePaginationStyles(settings?: PdfExportSettings): string {
  const { splitAcrossPages, repeatHeader } = resolveTablePdfOptions(settings)
  const tableBreak = splitAcrossPages ? 'auto' : 'avoid'
  const theadDisplay = repeatHeader ? 'table-header-group' : 'table-row-group'
  return `
table {
  page-break-inside: ${tableBreak};
  break-inside: ${tableBreak};
}
thead { display: ${theadDisplay}; }
tfoot { display: table-footer-group; }
tr {
  break-inside: avoid;
  page-break-inside: avoid;
  page-break-after: auto;
}
`
}

export function shouldPromoteTableHeaders(_settings?: PdfExportSettings): boolean {
  // 预览分页需要稳定的 thead 结构；是否续页重复由 repeatHeader 单独控制
  return true
}

/** 预览纸张页间距（iframe 内 px，随 scale 一起缩放） */
export const PDF_PREVIEW_PAGE_GAP_PX = 24

/** 实际 PDF 打印：页边距/纸张由 printToPDF 控制，此处只处理内容区排版 */
function buildPdfPrintContentStyles(): string {
  return `
body {
  background: #ffffff;
}

.export-content {
  max-width: 100%;
  width: auto;
  margin-left: auto;
  margin-right: auto;
  padding: 0;
}
`
}

/**
 * 预览：先按内容区宽度排版以便测高，分页后改为纸张页堆叠（对齐打印模块 .zq-print-page）。
 * 边距在每张纸的 padding 上，与导出 @page margin 一致。
 */
function buildPdfPreviewStyles(settings: PdfExportSettings): string {
  const dims = pdfPageDimensionsPx(settings)

  return `
html, body {
  margin: 0;
  padding: 0;
  background: transparent;
}

body {
  width: ${dims.contentWidth}px;
}

.export-content {
  max-width: 100%;
  width: auto;
  margin: 0;
  padding: 0;
}

body.pdf-preview-stack {
  width: ${dims.pageWidth}px;
  background: transparent;
}

.pdf-preview-page {
  box-sizing: border-box;
  width: ${dims.pageWidth}px;
  height: ${dims.pageHeight}px;
  padding: ${dims.marginTop}px ${dims.marginRight}px ${dims.marginBottom}px ${dims.marginLeft}px;
  margin: 0 0 ${PDF_PREVIEW_PAGE_GAP_PX}px;
  background: #ffffff;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.12), 0 0 1px rgba(0, 0, 0, 0.08);
}

.pdf-preview-page:last-child {
  margin-bottom: 0;
}

.pdf-preview-page__clip {
  display: flex;
  flex-direction: column;
  width: ${dims.contentWidth}px;
  height: ${dims.contentHeight}px;
  overflow: hidden;
}

.pdf-preview-page__repeat-head {
  flex-shrink: 0;
  width: 100%;
  background: #ffffff;
}

.pdf-preview-page__body {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.pdf-preview-page__shift {
  width: ${dims.contentWidth}px;
  display: flow-root;
}

.pdf-preview-repeat-table {
  border-collapse: collapse;
  width: 100%;
  margin: 0;
  font-size: 0.9375rem;
}
.pdf-preview-repeat-table th,
.pdf-preview-repeat-table td {
  border: 1px solid rgba(0, 0, 0, 0.12);
  padding: 0.5rem 0.75rem;
  text-align: left;
  background-color: rgba(0, 0, 0, 0.03);
  font-weight: 600;
  vertical-align: top;
}

/* 表格续页：隐藏原文表头，避免误显示；续页重复开启时由 repeat-head 单独渲染 */
.export-content.is-table-continuation thead,
.export-content.is-table-continuation table > tbody > tr:first-child:has(th) {
  display: none;
}
`
}

/** TipTap 表头在 tbody 第一行；提升为 thead 后，预览/WeasyPrint 才能续页重复表头 */
export function promoteTableHeaders(html: string): string {
  if (!html || typeof DOMParser === 'undefined') return html
  const doc = new DOMParser().parseFromString(
    `<div id="zq-md-root">${html}</div>`,
    'text/html',
  )
  const root = doc.getElementById('zq-md-root')
  if (!root) return html
  root.querySelectorAll('table').forEach((table) => {
    if (table.querySelector(':scope > thead')) return
    const firstRow =
      table.querySelector(':scope > tbody > tr') ||
      table.querySelector(':scope > tr')
    if (!(firstRow instanceof HTMLTableRowElement)) return
    if (!firstRow.querySelector('th')) return
    const thead = doc.createElement('thead')
    thead.appendChild(firstRow)
    const tbody = table.querySelector(':scope > tbody')
    table.insertBefore(thead, tbody || table.firstChild)
  })
  return root.innerHTML
}

export function buildExportFullHTML(
  html: string,
  title: string,
  css?: string,
  pdfSettings?: PdfExportSettings,
  options?: { preview?: boolean },
): string {
  let pdfCss = ''
  if (pdfSettings) {
    pdfCss = options?.preview
      ? buildPdfPreviewStyles(pdfSettings)
      : buildPdfPrintContentStyles()
  }

  const bodyHtml = shouldPromoteTableHeaders(pdfSettings)
    ? promoteTableHeaders(html)
    : html

  const lang = escapeHtml(getMarkEditorLocale() || 'zh-CN')

  return `<!DOCTYPE html>
<html lang="${lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>${escapeHtml(title)}</title>
<style>
${getExportStyles(pdfSettings?.fontFamily)}
${buildTablePaginationStyles(pdfSettings)}
${pdfCss}
${css || ''}
</style>
</head>
<body>
<article class="export-content">
${bodyHtml}
</article>
</body>
</html>`
}
