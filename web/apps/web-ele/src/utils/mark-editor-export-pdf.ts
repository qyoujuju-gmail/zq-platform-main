import type { MarkPdfExportRequest } from '@zq/mark-editor';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { exportMarkdownPdf } from '#/api/core/file';

/** 将导出 HTML 内相对 API 路径补全为绝对 URL（与服务端 PDF 生成一致） */
export function rewriteMarkExportHtmlForServer(fullHtml: string): string {
  const origin = window.location.origin;
  return fullHtml
    .replace(
      /(src|href)=(["'])(\/basic-api\/[^"']+)\2/gi,
      (_m, attr: string, q: string, path: string) =>
        `${attr}=${q}${origin}${path}${q}`,
    )
    .replace(
      /url\(\s*(['"]?)(\/basic-api\/[^"')]+)\1\s*\)/gi,
      (_m, q: string, path: string) => `url(${q}${origin}${path}${q})`,
    );
}

/**
 * 与文件 Markdown 编辑器相同的服务端 PDF 导出（/api/core/file_manager/export/markdown-pdf）
 */
export async function runMarkEditorServerPdfExport(
  opts: MarkPdfExportRequest,
): Promise<ArrayBuffer> {
  const { fullHtml, title, settings, silent } = opts;
  const loading = silent
    ? null
    : ElMessage({
        type: 'info',
        message: $t('file-manager.markExportPdfExporting'),
        duration: 0,
      });
  try {
    const html = rewriteMarkExportHtmlForServer(fullHtml);
    const blob = await exportMarkdownPdf(html, title, settings);
    if (!(blob instanceof Blob) || blob.size < 8) {
      throw new Error('invalid pdf response');
    }
    const ab = await blob.arrayBuffer();
    const magic = new TextDecoder().decode(ab.slice(0, 5));
    if (magic !== '%PDF-') {
      throw new Error('invalid pdf response');
    }
    if (!silent) {
      ElMessage.success($t('file-manager.markExportPdfSuccess'));
    }
    return ab;
  } catch (err) {
    if (!silent) {
      ElMessage.error($t('file-manager.markExportPdfFailed'));
    }
    throw err;
  } finally {
    loading?.close();
  }
}
