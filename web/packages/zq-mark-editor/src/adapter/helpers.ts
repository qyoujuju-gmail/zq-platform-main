import type {
  MarkAssetAdapter,
  MarkAssetPickResult,
  MarkAssetUploadResult,
  MarkFontOption,
} from './types'
import { getMarkAssetAdapter } from './runtime'

function filtersToAccept(
  filters?: { name: string; extensions: string[] }[],
): string | undefined {
  if (!filters?.length) return undefined
  const exts = filters.flatMap((f) => f.extensions.map((e) => `.${e.replace(/^\./, '')}`))
  return exts.length ? exts.join(',') : undefined
}

function mimeFromName(name: string): string {
  const lower = name.toLowerCase()
  if (/\.(png)$/.test(lower)) return 'image/png'
  if (/\.(jpe?g)$/.test(lower)) return 'image/jpeg'
  if (/\.(gif)$/.test(lower)) return 'image/gif'
  if (/\.(webp)$/.test(lower)) return 'image/webp'
  if (/\.(svg)$/.test(lower)) return 'image/svg+xml'
  if (/\.(mp4)$/.test(lower)) return 'video/mp4'
  if (/\.(webm)$/.test(lower)) return 'video/webm'
  if (/\.(mp3)$/.test(lower)) return 'audio/mpeg'
  if (/\.(wav)$/.test(lower)) return 'audio/wav'
  return 'application/octet-stream'
}

export function pickResultToFile(result: MarkAssetPickResult): File {
  const mime = result.mimeType || mimeFromName(result.name)
  return new File([result.bytes], result.name, { type: mime })
}

/** Browser fallback: open a hidden file input (cancel-safe) */
async function browserPickLocalFile(opts?: {
  accept?: string
  filters?: { name: string; extensions: string[] }[]
}): Promise<MarkAssetPickResult | null> {
  return new Promise((resolve) => {
    let settled = false
    const input = document.createElement('input')
    input.type = 'file'
    const accept = opts?.accept || filtersToAccept(opts?.filters)
    if (accept) input.accept = accept
    input.style.display = 'none'
    document.body.appendChild(input)

    const cleanup = () => {
      window.removeEventListener('focus', onWindowFocus)
      if (input.parentNode) input.parentNode.removeChild(input)
    }

    const finish = (value: MarkAssetPickResult | null) => {
      if (settled) return
      settled = true
      cleanup()
      resolve(value)
    }

    const onWindowFocus = () => {
      // Native file dialog cancel often does not fire `cancel`; detect after focus returns.
      // Longer delay avoids racing a still-open picker after a premature focus event.
      window.setTimeout(() => {
        if (!settled && !input.files?.length) finish(null)
      }, 800)
    }

    input.addEventListener('change', async () => {
      const file = input.files?.[0]
      if (!file) {
        finish(null)
        return
      }
      try {
        const bytes = await file.arrayBuffer()
        finish({
          name: file.name,
          bytes,
          mimeType: file.type || mimeFromName(file.name),
          size: file.size,
        })
      } catch {
        finish(null)
      }
    })
    input.addEventListener('cancel', () => finish(null))
    // Delay focus watcher: some browsers briefly blur/focus before the dialog opens.
    window.setTimeout(() => {
      if (!settled) window.addEventListener('focus', onWindowFocus)
    }, 700)
    input.click()
  })
}

function browserDownloadBytes(bytes: ArrayBuffer, fileName: string) {
  const blob = new Blob([bytes])
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fileName
  a.click()
  URL.revokeObjectURL(url)
}

export async function adapterPickLocalFile(
  opts?: {
    accept?: string
    filters?: { name: string; extensions: string[] }[]
  },
  adapter?: MarkAssetAdapter,
): Promise<(MarkAssetPickResult & MarkAssetUploadResult) | null> {
  const a = adapter || getMarkAssetAdapter()
  let picked: MarkAssetPickResult | null = null
  if (a.pickLocalFile) {
    picked = await a.pickLocalFile(opts)
  } else {
    picked = await browserPickLocalFile(opts)
  }
  if (!picked) return null

  // If host already returned a usable url, keep it
  if (picked.url) {
    return {
      ...picked,
      url: picked.url,
      id: picked.id,
      name: picked.name,
      size: picked.size ?? picked.bytes?.byteLength,
    }
  }

  if (!a.uploadAsset) {
    throw new Error('MarkAssetAdapter.uploadAsset is required to persist picked files')
  }

  const file = pickResultToFile(picked)
  const uploaded = await a.uploadAsset(file, { kind: 'pick' })

  return {
    ...picked,
    ...uploaded,
    name: uploaded.name || picked.name,
    size: uploaded.size ?? file.size,
  }
}

export async function adapterUploadFile(
  file: File,
  meta?: { kind?: string; docPath?: string | null },
  adapter?: MarkAssetAdapter,
): Promise<MarkAssetUploadResult> {
  const a = adapter || getMarkAssetAdapter()
  if (!a.uploadAsset) {
    throw new Error('MarkAssetAdapter.uploadAsset is required to persist files')
  }
  return a.uploadAsset(file, meta)
}

export async function adapterResolveUrl(
  src: string,
  adapter?: MarkAssetAdapter,
  opts?: { purpose?: 'display' | 'export' },
): Promise<string> {
  const a = adapter || getMarkAssetAdapter()
  if (a.resolveUrl) {
    const resolved = await a.resolveUrl(src, opts)
    // Host may return '' on failure — do not fall back to unusable zq-file: refs
    if (resolved === undefined || resolved === null) return src
    return resolved
  }
  return src
}

export function adapterOpenUrl(url: string, adapter?: MarkAssetAdapter) {
  const a = adapter || getMarkAssetAdapter()
  if (a.openUrl) {
    a.openUrl(url)
    return
  }
  window.open(url, '_blank', 'noopener,noreferrer')
}

export function adapterDownloadBytes(
  bytes: ArrayBuffer,
  fileName: string,
  adapter?: MarkAssetAdapter,
) {
  const a = adapter || getMarkAssetAdapter()
  if (a.downloadBytes) {
    a.downloadBytes(bytes, fileName)
    return
  }
  browserDownloadBytes(bytes, fileName)
}

export async function adapterExportPdf(
  opts: {
    fullHtml: string
    title: string
    settings: import('../shared/pdf-export').PdfExportSettings
    silent?: boolean
  },
  adapter?: MarkAssetAdapter,
): Promise<ArrayBuffer | Blob | void | undefined> {
  const a = adapter || getMarkAssetAdapter()
  if (!a.exportPdf) return undefined
  return a.exportPdf(opts)
}

export async function adapterListFonts(
  adapter?: MarkAssetAdapter,
): Promise<MarkFontOption[]> {
  const a = adapter || getMarkAssetAdapter()
  if (!a.listFonts) return []
  try {
    const list = await a.listFonts()
    if (!Array.isArray(list)) return []
    return list
      .filter((item) => item && typeof item.label === 'string')
      .map((item) => ({
        label: item.label,
        value: typeof item.value === 'string' ? item.value.trim() : '',
      }))
  } catch {
    return []
  }
}

export async function adapterGetSettings(
  adapter?: MarkAssetAdapter,
): Promise<Record<string, unknown>> {
  const a = adapter || getMarkAssetAdapter()
  if (a.getSettings) {
    return (await a.getSettings()) || { mdAssetMode: 'absolute' }
  }
  return { mdAssetMode: 'absolute' }
}

export async function adapterImportLocalPath(
  path: string,
  adapter?: MarkAssetAdapter,
): Promise<MarkAssetUploadResult | null> {
  const a = adapter || getMarkAssetAdapter()
  if (a.importLocalPath) {
    return a.importLocalPath(path)
  }
  return null
}

export async function adapterPersistDataUrl(
  dataUrl: string,
  adapter?: MarkAssetAdapter,
): Promise<MarkAssetUploadResult | null> {
  const a = adapter || getMarkAssetAdapter()
  if (!dataUrl.startsWith('data:')) return null
  if (!a.uploadAsset) return null
  try {
    const res = await fetch(dataUrl)
    const blob = await res.blob()
    const ext =
      blob.type.includes('svg')
        ? 'svg'
        : blob.type.includes('png')
          ? 'png'
          : blob.type.includes('jpeg') || blob.type.includes('jpg')
            ? 'jpg'
            : 'bin'
    const file = new File([blob], `diagram-preview.${ext}`, {
      type: blob.type || 'application/octet-stream',
    })
    return adapterUploadFile(file, { kind: 'diagram-preview' }, a)
  } catch {
    return null
  }
}

export async function adapterPersistTextAsset(
  text: string,
  ext: '.xml' | '.json',
  adapter?: MarkAssetAdapter,
): Promise<MarkAssetUploadResult | null> {
  const a = adapter || getMarkAssetAdapter()
  const mime = ext === '.json' ? 'application/json' : 'application/xml'
  const file = new File([text], `diagram${ext}`, { type: mime })
  if (!a.uploadAsset) return null
  try {
    return await a.uploadAsset(file, { kind: 'diagram-text' })
  } catch {
    return null
  }
}
