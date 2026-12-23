import {
  desktopApi,
  setSlashExcalidrawAvailable,
} from '@zq/mark-editor';

/** Vite `public/` 下的 Excalidraw 嵌入页（zq-md `resources/excalidraw`） */
const EXCALIDRAW_INDEX_PATH = 'mark-plugins/excalidraw/index.html';

function withBase(path: string): string {
  const base = import.meta.env.VITE_BASE || '/';
  const prefix = base.endsWith('/') ? base : `${base}/`;
  return `${prefix}${path.replace(/^\//, '')}`;
}

function toAbsoluteAppUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) return path;
  const origin = typeof window === 'undefined' ? '' : window.location.origin;
  const pathname = path.startsWith('/') ? path : `/${path}`;
  return origin ? `${origin}${pathname}` : pathname;
}

async function probeExcalidrawHtml(url: string): Promise<boolean> {
  try {
    const response = await fetch(url, { method: 'GET' });
    if (!response.ok) return false;
    const text = await response.text();
    return (
      /id=["']root["']/.test(text) &&
      /Excalidraw/i.test(text) &&
      !/id=["']app["']/.test(text) &&
      text.includes('./assets/')
    );
  } catch {
    return false;
  }
}

/**
 * 把 public 静态包接到 @zq/mark-editor 的 desktopApi / 斜杠开关。
 * 无资源时斜杠项保持灰色。
 */
export async function initMarkPlugins(): Promise<void> {
  const excalidrawUrl = toAbsoluteAppUrl(withBase(EXCALIDRAW_INDEX_PATH));
  const excalidrawReady = await probeExcalidrawHtml(excalidrawUrl);

  desktopApi.getExcalidrawIndexUrl = async () =>
    excalidrawReady ? excalidrawUrl : null;
  setSlashExcalidrawAvailable(excalidrawReady);
}
