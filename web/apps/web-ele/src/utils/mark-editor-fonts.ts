import { listAvailableFonts } from '#/api/core/fonts';

/** Markdown / 分享页 PDF 导出：adapter.listFonts 实现 */
export function loadMarkEditorFonts() {
  return listAvailableFonts();
}
