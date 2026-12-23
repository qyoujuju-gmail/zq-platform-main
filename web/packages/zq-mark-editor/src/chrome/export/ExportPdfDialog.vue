<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import VueOfficePdf from '@vue-office/pdf'
import { $t as t } from '../../i18n/t'
import {
  ElButton,
  ElForm,
  ElFormItem,
  ElInputNumber,
  ElOption,
  ElRadioButton,
  ElRadioGroup,
  ElSelect,
  ElSwitch,
} from 'element-plus'
import { adapterExportPdf, adapterListFonts } from '../../adapter/helpers'
import type { MarkFontOption } from '../../adapter/types'
import { getMarkAssetAdapter } from '../../adapter/runtime'
import { buildExportFullHTML } from '../../shared/export-html'
import {
  clampMarginInches,
  DEFAULT_PDF_EXPORT_SETTINGS,
  pdfMarginInches,
  type PdfExportSettings,
  type PdfMarginPreset,
  type PdfPaperSize,
} from '../../shared/pdf-export'

const PREVIEW_DEBOUNCE_MS = 400

const props = defineProps<{
  visible: boolean
  title: string
  html: string
}>()

const emit = defineEmits<{
  export: [settings: PdfExportSettings, previewBytes?: ArrayBuffer]
  cancel: []
}>()

function createDefaultSettings(): PdfExportSettings {
  return { ...DEFAULT_PDF_EXPORT_SETTINGS }
}

const FONT_DEFAULT_VALUE = '__zq_mark_font_default__'

const settings = ref<PdfExportSettings>(createDefaultSettings())
const overlayRef = ref<HTMLDivElement | null>(null)
const browserPdfIframeRef = ref<HTMLIFrameElement | null>(null)
const previewLoading = ref(false)
const previewError = ref('')
const previewBytes = ref<ArrayBuffer | null>(null)
const previewBlobUrl = ref('')
const previewStamp = ref(0)
/** 浏览器原生 PDF 预览不可用时回退到 VueOffice */
const useVueOfficePreview = ref(false)
const exporting = ref(false)
const fontOptions = ref<MarkFontOption[]>([
  { label: t('exportPdf.fontDefault'), value: FONT_DEFAULT_VALUE },
])
const fontLoading = ref(false)
let fontsSeq = 0

const selectedFont = computed({
  get: () => settings.value.fontFamily || FONT_DEFAULT_VALUE,
  set: (value: string) => {
    settings.value.fontFamily =
      !value || value === FONT_DEFAULT_VALUE ? '' : value
  },
})

const PAPER_OPTIONS: PdfPaperSize[] = ['A4', 'A3', 'A5', 'Letter', 'Legal']
const MARGIN_OPTIONS: PdfMarginPreset[] = ['normal', 'narrow', 'wide', 'minimal', 'custom']

const useServerPreview = computed(() => Boolean(getMarkAssetAdapter().exportPdf))

const fallbackHtml = computed(() =>
  buildExportFullHTML(props.html, props.title, undefined, settings.value, {
    preview: true,
  }),
)

function clampedSettings(): PdfExportSettings {
  return {
    ...settings.value,
    marginTop: clampMarginInches(settings.value.marginTop),
    marginBottom: clampMarginInches(settings.value.marginBottom),
    marginLeft: clampMarginInches(settings.value.marginLeft),
    marginRight: clampMarginInches(settings.value.marginRight),
    tableRepeatHeader:
      settings.value.tableSplitAcrossPages && settings.value.tableRepeatHeader,
    fontFamily:
      settings.value.fontFamily === FONT_DEFAULT_VALUE
        ? ''
        : settings.value.fontFamily || '',
  }
}

function defaultFontOption(): MarkFontOption {
  return { label: t('exportPdf.fontDefault'), value: FONT_DEFAULT_VALUE }
}

function normalizeFontOptions(list: MarkFontOption[]): MarkFontOption[] {
  const seen = new Set<string>()
  const mapped: MarkFontOption[] = []
  for (const item of list) {
    const isDefault = !item.value || item.value === FONT_DEFAULT_VALUE
    const value = isDefault ? FONT_DEFAULT_VALUE : item.value
    if (seen.has(value)) continue
    seen.add(value)
    mapped.push({
      label: isDefault ? t('exportPdf.fontDefault') : item.label,
      value,
    })
  }
  if (!seen.has(FONT_DEFAULT_VALUE)) mapped.unshift(defaultFontOption())
  return mapped
}

async function loadFonts() {
  const seq = ++fontsSeq
  fontLoading.value = true
  try {
    const list = await adapterListFonts()
    if (seq !== fontsSeq) return
    fontOptions.value = normalizeFontOptions(list)
  } catch {
    if (seq !== fontsSeq) return
    fontOptions.value = [defaultFontOption()]
  } finally {
    if (seq === fontsSeq) fontLoading.value = false
  }
}

function revokePreviewBlobUrl() {
  if (previewBlobUrl.value) {
    URL.revokeObjectURL(previewBlobUrl.value)
    previewBlobUrl.value = ''
  }
}

function applyPreviewBytes(bytes: ArrayBuffer) {
  previewBytes.value = bytes
  previewStamp.value += 1
  previewError.value = ''
  useVueOfficePreview.value = false
  revokePreviewBlobUrl()
  if (
    typeof navigator.pdfViewerEnabled === 'boolean' &&
    !navigator.pdfViewerEnabled
  ) {
    useVueOfficePreview.value = true
    return
  }
  const blob = new Blob([bytes], { type: 'application/pdf' })
  previewBlobUrl.value = URL.createObjectURL(blob)
}

function switchToVueOfficePreview() {
  if (!previewBytes.value) return
  useVueOfficePreview.value = true
  revokePreviewBlobUrl()
}

let previewTimer: ReturnType<typeof setTimeout> | null = null
let browserPdfProbeTimer: ReturnType<typeof setTimeout> | null = null
let previewSeq = 0

function onBrowserPdfIframeLoad() {
  if (browserPdfProbeTimer) clearTimeout(browserPdfProbeTimer)
  browserPdfProbeTimer = setTimeout(() => {
    browserPdfProbeTimer = null
    if (useVueOfficePreview.value || !previewBlobUrl.value) return
    const iframe = browserPdfIframeRef.value
    if (!iframe) return
    try {
      const doc = iframe.contentDocument
      if (!doc) return
      const embed = doc.querySelector('embed, object')
      if (embed && embed.clientHeight < 4) {
        switchToVueOfficePreview()
      }
    } catch {
      // 跨域或插件环境无法探测，保留浏览器预览
    }
  }, 600)
}

function onBrowserPdfIframeError() {
  switchToVueOfficePreview()
}

function onVueOfficePreviewError() {
  previewError.value = t('exportPdf.previewFailed')
}

async function loadServerPreview() {
  if (!props.visible || !useServerPreview.value || !props.html) return
  const seq = ++previewSeq
  previewLoading.value = true
  previewError.value = ''
  previewBytes.value = null
  useVueOfficePreview.value = false
  revokePreviewBlobUrl()
  try {
    const current = clampedSettings()
    const fullHtml = buildExportFullHTML(
      props.html,
      props.title,
      undefined,
      current,
    )
    const result = await adapterExportPdf({
      fullHtml,
      title: props.title,
      settings: current,
      silent: true,
    })
    if (seq !== previewSeq || !props.visible) return
    let bytes: ArrayBuffer | null = null
    if (result instanceof ArrayBuffer) bytes = result
    else if (result instanceof Blob) bytes = await result.arrayBuffer()
    if (!bytes || bytes.byteLength < 8) {
      throw new Error('invalid pdf')
    }
    const magic = new TextDecoder().decode(bytes.slice(0, 5))
    if (magic !== '%PDF-') throw new Error('invalid pdf')
    applyPreviewBytes(bytes)
  } catch {
    if (seq !== previewSeq || !props.visible) return
    previewBytes.value = null
    previewError.value = t('exportPdf.previewFailed')
  } finally {
    if (seq === previewSeq) previewLoading.value = false
  }
}

function scheduleServerPreview() {
  if (!useServerPreview.value) return
  if (previewTimer) clearTimeout(previewTimer)
  previewTimer = setTimeout(() => {
    previewTimer = null
    void loadServerPreview()
  }, PREVIEW_DEBOUNCE_MS)
}

watch(
  () => props.visible,
  (v) => {
    if (previewTimer) {
      clearTimeout(previewTimer)
      previewTimer = null
    }
    previewSeq += 1
    if (v) {
      settings.value = createDefaultSettings()
      previewError.value = ''
      previewBytes.value = null
      useVueOfficePreview.value = false
      revokePreviewBlobUrl()
      overlayRef.value?.focus()
      void loadFonts()
      if (useServerPreview.value) {
        previewLoading.value = true
        scheduleServerPreview()
      }
      return
    }
    previewLoading.value = false
    previewError.value = ''
    previewBytes.value = null
    useVueOfficePreview.value = false
    revokePreviewBlobUrl()
  },
  { immediate: true },
)

watch(
  () => [
    props.html,
    settings.value.paperSize,
    settings.value.orientation,
    settings.value.margins,
    settings.value.marginTop,
    settings.value.marginBottom,
    settings.value.marginLeft,
    settings.value.marginRight,
    settings.value.tableSplitAcrossPages,
    settings.value.tableRepeatHeader,
    settings.value.fontFamily,
  ],
  () => {
    if (!props.visible || !useServerPreview.value) return
    previewLoading.value = true
    scheduleServerPreview()
  },
)

watch(
  () => settings.value.tableSplitAcrossPages,
  (split) => {
    if (!split) settings.value.tableRepeatHeader = false
  },
)

onBeforeUnmount(() => {
  if (previewTimer) clearTimeout(previewTimer)
  if (browserPdfProbeTimer) clearTimeout(browserPdfProbeTimer)
  previewSeq += 1
  fontsSeq += 1
  revokePreviewBlobUrl()
})

function applyMarginPreset(preset: PdfMarginPreset) {
  if (preset === 'custom') return
  const m = pdfMarginInches(preset)
  settings.value.marginTop = m.top
  settings.value.marginBottom = m.bottom
  settings.value.marginLeft = m.left
  settings.value.marginRight = m.right
}

function onMarginPresetChange() {
  applyMarginPreset(settings.value.margins)
}

function onMarginFieldChange(
  field: 'marginTop' | 'marginBottom' | 'marginLeft' | 'marginRight',
  value: number | undefined | null,
) {
  settings.value.margins = 'custom'
  settings.value[field] = clampMarginInches(Number(value) || 0)
}

async function onExport() {
  const current = clampedSettings()
  if (useServerPreview.value) {
    exporting.value = true
    try {
      if (previewTimer) {
        clearTimeout(previewTimer)
        previewTimer = null
        await loadServerPreview()
      } else if (previewLoading.value) {
        const seq = previewSeq
        await new Promise<void>((resolve) => {
          const tick = () => {
            if (!previewLoading.value || seq !== previewSeq) resolve()
            else setTimeout(tick, 50)
          }
          tick()
        })
      }
      emit('export', current, previewBytes.value ?? undefined)
    } finally {
      exporting.value = false
    }
    return
  }
  emit('export', current)
}

function onCancel() {
  emit('cancel')
}

function onOverlayClick(e: MouseEvent) {
  if ((e.target as HTMLElement).classList.contains('export-pdf-overlay')) {
    onCancel()
  }
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') onCancel()
}
</script>

<template>
  <Teleport to="body">
    <Transition name="export-pdf">
      <div
        v-if="visible"
        ref="overlayRef"
        class="export-pdf-overlay"
        tabindex="-1"
        @mousedown="onOverlayClick"
        @keydown="onKeydown"
      >
        <div class="export-pdf-dialog" @mousedown.stop>
          <header class="export-pdf-header">
            <div class="export-pdf-header__info">
              <h2 class="export-pdf-header__title">{{ title || t('exportPdf.untitled') }}</h2>
              <span class="export-pdf-header__subtitle">{{ t('exportPdf.subtitle') }}</span>
            </div>
            <div class="export-pdf-header__actions">
              <ElButton type="primary" :loading="exporting" @click="onExport">
                {{ t('exportPdf.export') }}
              </ElButton>
              <ElButton @click="onCancel">{{ t('exportPdf.close') }}</ElButton>
            </div>
          </header>

          <div class="export-pdf-body">
            <section class="export-pdf-preview">
              <div class="export-pdf-preview__viewport">
                <iframe
                  v-if="useServerPreview && previewBlobUrl && !useVueOfficePreview"
                  ref="browserPdfIframeRef"
                  class="export-pdf-preview__pdf"
                  :src="previewBlobUrl"
                  title="PDF preview"
                  @load="onBrowserPdfIframeLoad"
                  @error="onBrowserPdfIframeError"
                />
                <div
                  v-else-if="useServerPreview && previewBytes && useVueOfficePreview"
                  class="export-pdf-preview__office"
                >
                  <VueOfficePdf
                    :key="previewStamp"
                    :src="previewBytes"
                    @error="onVueOfficePreviewError"
                  />
                </div>
                <iframe
                  v-else-if="!useServerPreview"
                  class="export-pdf-preview__pdf"
                  :srcdoc="fallbackHtml"
                  title="PDF preview"
                />
                <div
                  v-if="useServerPreview && previewLoading"
                  class="export-pdf-preview__status"
                >
                  {{ t('exportPdf.previewing') }}
                </div>
                <div
                  v-else-if="
                    useServerPreview &&
                    previewError &&
                    (!previewBytes || useVueOfficePreview)
                  "
                  class="export-pdf-preview__status is-error"
                >
                  {{ previewError }}
                </div>
              </div>
            </section>

            <aside class="export-pdf-settings">
              <ElForm label-position="top" @submit.prevent>
                <ElFormItem :label="t('exportPdf.paperSize')">
                  <ElSelect v-model="settings.paperSize" class="export-pdf-field" :teleported="false">
                    <ElOption
                      v-for="opt in PAPER_OPTIONS"
                      :key="opt"
                      :label="opt"
                      :value="opt"
                    />
                  </ElSelect>
                </ElFormItem>

                <ElFormItem :label="t('exportPdf.fontFamily')">
                  <ElSelect
                    v-model="selectedFont"
                    class="export-pdf-field"
                    :teleported="false"
                    :loading="fontLoading"
                    filterable
                  >
                    <ElOption
                      v-for="opt in fontOptions"
                      :key="opt.value"
                      :label="opt.label"
                      :value="opt.value"
                    />
                  </ElSelect>
                </ElFormItem>

                <ElFormItem :label="t('exportPdf.margins')">
                  <ElSelect
                    v-model="settings.margins"
                    class="export-pdf-field"
                    :teleported="false"
                    @change="onMarginPresetChange"
                  >
                    <ElOption
                      v-for="opt in MARGIN_OPTIONS"
                      :key="opt"
                      :label="t(`exportPdf.margin.${opt}`)"
                      :value="opt"
                    />
                  </ElSelect>
                  <div class="export-pdf-margin-grid">
                    <label class="export-pdf-margin-field">
                      <span class="export-pdf-margin-field__label">{{ t('exportPdf.marginTop') }}</span>
                      <ElInputNumber
                        v-model="settings.marginTop"
                        class="export-pdf-field"
                        :min="0"
                        :max="2"
                        :step="0.1"
                        :precision="2"
                        controls-position="right"
                        @change="(v) => onMarginFieldChange('marginTop', v)"
                      />
                    </label>
                    <label class="export-pdf-margin-field">
                      <span class="export-pdf-margin-field__label">{{ t('exportPdf.marginBottom') }}</span>
                      <ElInputNumber
                        v-model="settings.marginBottom"
                        class="export-pdf-field"
                        :min="0"
                        :max="2"
                        :step="0.1"
                        :precision="2"
                        controls-position="right"
                        @change="(v) => onMarginFieldChange('marginBottom', v)"
                      />
                    </label>
                    <label class="export-pdf-margin-field">
                      <span class="export-pdf-margin-field__label">{{ t('exportPdf.marginLeft') }}</span>
                      <ElInputNumber
                        v-model="settings.marginLeft"
                        class="export-pdf-field"
                        :min="0"
                        :max="2"
                        :step="0.1"
                        :precision="2"
                        controls-position="right"
                        @change="(v) => onMarginFieldChange('marginLeft', v)"
                      />
                    </label>
                    <label class="export-pdf-margin-field">
                      <span class="export-pdf-margin-field__label">{{ t('exportPdf.marginRight') }}</span>
                      <ElInputNumber
                        v-model="settings.marginRight"
                        class="export-pdf-field"
                        :min="0"
                        :max="2"
                        :step="0.1"
                        :precision="2"
                        controls-position="right"
                        @change="(v) => onMarginFieldChange('marginRight', v)"
                      />
                    </label>
                  </div>
                  <span class="export-pdf-margin-unit">{{ t('exportPdf.marginUnit') }}</span>
                </ElFormItem>

                <ElFormItem :label="t('exportPdf.orientation')">
                  <ElRadioGroup v-model="settings.orientation" class="export-pdf-orientation">
                    <ElRadioButton value="portrait">
                      {{ t('exportPdf.portrait') }}
                    </ElRadioButton>
                    <ElRadioButton value="landscape">
                      {{ t('exportPdf.landscape') }}
                    </ElRadioButton>
                  </ElRadioGroup>
                </ElFormItem>

                <ElFormItem :label="t('exportPdf.tableProps')" class="export-pdf-table-props-wrap">
                  <div class="export-pdf-table-props">
                    <ElFormItem :label="t('exportPdf.tableSplitAcrossPages')">
                      <ElSwitch v-model="settings.tableSplitAcrossPages" />
                    </ElFormItem>
                    <ElFormItem :label="t('exportPdf.tableRepeatHeader')">
                      <ElSwitch
                        v-model="settings.tableRepeatHeader"
                        :disabled="!settings.tableSplitAcrossPages"
                      />
                    </ElFormItem>
                  </div>
                </ElFormItem>
              </ElForm>
            </aside>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.export-pdf-overlay {
  position: fixed;
  inset: 0;
  z-index: 10000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.45);
  backdrop-filter: blur(2px);
  outline: none;
}

.export-pdf-dialog {
  width: min(1040px, calc(100vw - 48px));
  height: min(720px, calc(100vh - 48px));
  display: flex;
  flex-direction: column;
  background: var(--bg-editor);
  border: 1px solid var(--border-color);
  border-radius: 12px;
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.22);
  overflow: hidden;
}

.export-pdf-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-color);
  background: var(--bg-sidebar);
}

.export-pdf-header__title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.export-pdf-header__subtitle {
  display: block;
  margin-top: 2px;
  font-size: 12px;
  color: var(--text-tertiary);
}

.export-pdf-header__actions {
  display: flex;
  gap: 8px;
  flex-shrink: 0;
}

.export-pdf-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 1fr 280px;
}

.export-pdf-preview {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  border-right: 1px solid var(--border-color);
  background: color-mix(in srgb, var(--bg-hover) 40%, var(--bg-editor));
}

.export-pdf-preview__viewport {
  position: relative;
  flex: 1;
  min-height: 0;
  overflow: hidden;
}

.export-pdf-preview__pdf {
  display: block;
  width: 100%;
  height: 100%;
  border: none;
  background: var(--bg-editor);
}

.export-pdf-preview__office {
  width: 100%;
  height: 100%;
  overflow: auto;
  background: var(--bg-editor);
}

.export-pdf-preview__status {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px;
  font-size: 13px;
  color: var(--text-secondary);
  background: color-mix(in srgb, var(--bg-editor) 72%, transparent);
}

.export-pdf-preview__status.is-error {
  color: var(--el-color-danger);
}

.export-pdf-settings {
  padding: 16px 18px;
  overflow-y: auto;
}

.export-pdf-settings :deep(.el-form-item) {
  margin-bottom: 16px;
}

.export-pdf-field {
  width: 100%;
}

.export-pdf-settings :deep(.el-form-item__label) {
  color: var(--el-text-color-regular);
}

.export-pdf-margin-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-top: 8px;
}

.export-pdf-margin-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.export-pdf-margin-field__label {
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.export-pdf-margin-field :deep(.el-input-number) {
  width: 100%;
}

.export-pdf-margin-unit {
  display: block;
  margin-top: 6px;
  font-size: 11px;
  color: var(--el-text-color-secondary);
}

.export-pdf-orientation {
  display: flex;
  width: 100%;
}

.export-pdf-orientation :deep(.el-radio-button) {
  flex: 1;
}

.export-pdf-orientation :deep(.el-radio-button__inner) {
  width: 100%;
}

.export-pdf-table-props-wrap {
  margin-bottom: 0;
}

.export-pdf-table-props {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 12px;
  width: 100%;
}

.export-pdf-table-props :deep(.el-form-item) {
  margin-bottom: 0;
}

.export-pdf-table-props :deep(.el-form-item__label) {
  margin-bottom: 6px;
  line-height: 1.4;
}

.export-pdf-enter-active {
  transition: opacity 0.15s ease;
}

.export-pdf-enter-active .export-pdf-dialog {
  transition: transform 0.15s ease, opacity 0.15s ease;
}

.export-pdf-leave-active {
  transition: opacity 0.1s ease;
}

.export-pdf-enter-from {
  opacity: 0;
}

.export-pdf-enter-from .export-pdf-dialog {
  transform: scale(0.97);
  opacity: 0;
}

.export-pdf-leave-to {
  opacity: 0;
}

@media (max-width: 860px) {
  .export-pdf-body {
    grid-template-columns: 1fr;
    grid-template-rows: 1fr auto;
  }

  .export-pdf-settings {
    max-height: 240px;
    border-top: 1px solid var(--border-color);
  }
}
</style>
