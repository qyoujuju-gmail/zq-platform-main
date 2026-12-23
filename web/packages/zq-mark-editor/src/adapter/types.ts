import type { PdfExportSettings } from '../shared/pdf-export'

export interface MarkAssetPickResult {
  name: string
  bytes: ArrayBuffer
  mimeType?: string
  /** Optional id when host already registered the asset */
  id?: string
  url?: string
  size?: number
  relativePath?: string
}

export interface MarkAssetUploadResult {
  url: string
  name?: string
  id?: string
  relativePath?: string
  size?: number
}

export interface MarkPdfExportRequest {
  /** Full HTML from buildExportFullHTML(..., pdfSettings) */
  fullHtml: string
  title: string
  settings: PdfExportSettings
  /** Preview refresh: skip host toasts / download side effects */
  silent?: boolean
}

/** 与 core/fonts API 对齐 */
export interface MarkFontOption {
  label: string
  value: string
}

export interface MarkAssetAdapter {
  pickLocalFile?(opts?: {
    accept?: string
    filters?: { name: string; extensions: string[] }[]
  }): Promise<MarkAssetPickResult | null>
  uploadAsset?(
    file: File,
    meta?: { kind?: string; docPath?: string | null },
  ): Promise<MarkAssetUploadResult>
  resolveUrl?(
    src: string,
    opts?: { purpose?: 'display' | 'export' },
  ): string | Promise<string>
  openUrl?(url: string): void
  downloadBytes?(bytes: ArrayBuffer, fileName: string): void
  getSettings?(): Promise<Record<string, unknown>>
  /** Optional: import a local absolute path into managed assets (desktop hosts) */
  importLocalPath?(
    path: string,
  ): Promise<MarkAssetUploadResult | null>
  /**
   * Host PDF export (e.g. server printToPDF-equivalent).
   * Return bytes/Blob for package download, or void if host already saved/downloaded.
   */
  exportPdf?(opts: MarkPdfExportRequest): Promise<ArrayBuffer | Blob | void>
  /** PDF 导出字体列表（由宿主转调 core/fonts） */
  listFonts?(): Promise<MarkFontOption[]>
}

export const noopMarkAssetAdapter: MarkAssetAdapter = {}
