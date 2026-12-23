export { default as ZqMarkEditor } from './editor/ZqMarkEditor.vue'
/** @deprecated Prefer ZqMarkEditor */
export { default as ZqEditor } from './editor/ZqMarkEditor.vue'
export { default as ZqMarkDocument } from './chrome/ZqMarkDocument.vue'
export { default as ZqMarkTabs } from './chrome/ZqMarkTabs.vue'
export type { MarkDocTab } from './chrome/ZqMarkTabs.vue'

export type {
  FileUploadOptions,
  ZqEditorEmits,
  ZqEditorExpose,
  ZqEditorProps,
  SlashCommandItem,
  BlockMenuItem,
  TextColorItem,
  HighlightColorItem,
} from './editor/types'

export type {
  MarkAssetAdapter,
  MarkAssetPickResult,
  MarkAssetUploadResult,
  MarkFontOption,
  MarkPdfExportRequest,
} from './adapter/types'
export { noopMarkAssetAdapter } from './adapter/types'
export {
  provideMarkAssetAdapter,
  useMarkAssetAdapter,
  MARK_ASSET_ADAPTER_KEY,
} from './adapter/context'
export {
  setMarkAssetAdapter,
  getMarkAssetAdapter,
  registerMarkAssetAdapter,
} from './adapter/runtime'
export { desktopApi } from './adapter/desktop-api'
export {
  setSlashExcalidrawAvailable,
  isSlashExcalidrawAvailable,
} from './editor/extensions/slash-command/slash-excalidraw-state'

export {
  setMarkEditorLocale,
  getMarkEditorLocale,
  markEditorLocaleMessages,
  markEditorFullLocaleMessages,
  $t,
  i18n,
} from './i18n/t'
