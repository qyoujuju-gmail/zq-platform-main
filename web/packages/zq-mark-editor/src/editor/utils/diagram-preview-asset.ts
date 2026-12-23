/**
 * 将 draw.io / Excalidraw 的 SVG data URL 落盘，
 * 返回可持久化 URL；无 adapter 时返回原 data URL。
 */
import {
  adapterPersistDataUrl,
  adapterPersistTextAsset,
} from '../../adapter'

export async function persistDiagramPreviewDataUrl(
  dataUrl: string,
): Promise<string> {
  if (typeof dataUrl !== 'string' || !dataUrl.startsWith('data:')) {
    return dataUrl
  }
  try {
    const r = await adapterPersistDataUrl(dataUrl)
    if (r?.url) return r.url
  } catch {
    /* ignore */
  }
  return dataUrl
}

/** 流程图 XML / Excalidraw scene JSON 等资源引用 */
export function isDiagramAssetUrl(s: string): boolean {
  return (
    typeof s === 'string' &&
    (s.startsWith('local-asset:') ||
      s.startsWith('blob:') ||
      s.startsWith('http://') ||
      s.startsWith('https://') ||
      s.startsWith('zq-file:') ||
      s.startsWith('zqfile:'))
  )
}

export async function fetchDiagramAssetText(url: string): Promise<string | null> {
  try {
    let fetchUrl = url
    if (url.startsWith('zq-file:') || url.startsWith('zqfile:')) {
      const { adapterResolveUrl } = await import('../../adapter')
      fetchUrl = (await adapterResolveUrl(url)) || ''
      if (!fetchUrl) return null
    }
    const r = await fetch(fetchUrl)
    if (!r.ok) return null
    return await r.text()
  } catch {
    return null
  }
}

/**
 * 将正文写入资源存储，返回 URL；无 uploadAsset 时返回原文。
 */
export async function persistDiagramTextAsset(
  text: string,
  ext: '.xml' | '.json',
): Promise<string> {
  if (typeof text !== 'string') return text
  try {
    const r = await adapterPersistTextAsset(text, ext)
    if (r?.url) return r.url
  } catch {
    /* ignore */
  }
  return text
}

/** 块缩略图 img 可用的 URL：data / http(s) / local-asset / blob / zq-file / 相对路径 */
export function diagramPreviewSrc(preview: unknown): string {
  if (typeof preview !== 'string' || !preview.trim()) return ''
  if (
    preview.startsWith('data:') ||
    preview.startsWith('local-asset:') ||
    preview.startsWith('blob:') ||
    preview.startsWith('http://') ||
    preview.startsWith('https://') ||
    preview.startsWith('zq-file:') ||
    preview.startsWith('zqfile:') ||
    preview.startsWith('/') ||
    preview.startsWith('./') ||
    preview.startsWith('../')
  ) {
    return preview
  }
  return ''
}
