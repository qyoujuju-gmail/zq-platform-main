<script setup lang="ts">
import {
  ref,
  watch,
  computed,
  nextTick,
  onMounted,
  onBeforeUnmount,
} from 'vue'
import type { Editor, JSONContent } from '@tiptap/vue-3'

import ZqMarkEditor from '../editor/ZqMarkEditor.vue'
import { ConfirmDialog } from '../ui'
import ExportPdfDialog from './export/ExportPdfDialog.vue'
import Outline from './Outline.vue'
import ZqMarkTabs from './ZqMarkTabs.vue'
import type { MarkDocTab } from './ZqMarkTabs.vue'
import type { MarkAssetAdapter } from '../adapter/types'
import { provideMarkAssetAdapter } from '../adapter/context'
import { noopMarkAssetAdapter } from '../adapter/types'
import { setMarkEditorLocale, $t } from '../i18n/t'
import { adapterDownloadBytes, adapterResolveUrl } from '../adapter/helpers'
import { buildExportFullHTML } from '../shared/export-html'
import type { PdfExportSettings } from '../shared/pdf-export'
import {
  Undo2,
  Redo2,
  Code,
  ChevronLeft,
  ChevronRight,
  ListTree,
  PanelLeft,
  PanelRight,
  Menu,
  Download,
} from '../icons'

export type { MarkDocTab }
export type OutlinePosition = 'left' | 'right'

const props = withDefaults(
  defineProps<{
    modelValue?: string
    readonly?: boolean
    disabled?: boolean
    assetAdapter?: MarkAssetAdapter
    title?: string
    placeholder?: string
    showToolbar?: boolean
    showExport?: boolean
    showSourceToggle?: boolean
    /** Show outline panel + toolbar toggle */
    showOutline?: boolean
    /** Initial outline visibility when showOutline is true */
    outlineDefaultVisible?: boolean
    /** Initial outline side */
    outlineDefaultPosition?: OutlinePosition
    locale?: string
    minHeight?: number | string
    maxHeight?: number | string
    /** compact: 固定高度区间；full: 随内容伸展 */
    mode?: 'compact' | 'full'
    /** Open document tabs (rendered below toolbar) */
    tabs?: MarkDocTab[]
    activeTabId?: string
    /**
     * Remount the inner editor when this changes (e.g. active file id),
     * without tearing down toolbar/tabs chrome.
     */
    editorKey?: string | number
    /** Show the body-overlay slot above the editor (below toolbar/tabs) */
    showBodyOverlay?: boolean
    /**
     * 是否显示顶栏（页签 + 菜单）。
     * 显式传入时覆盖默认：有页签或 showToolbar 时显示。
     * 宿主若用外部 WorkspaceShell 顶栏，可设为 false。
     */
    showChromeBar?: boolean
  }>(),
  {
    modelValue: '',
    readonly: false,
    disabled: false,
    assetAdapter: undefined,
    title: '',
    placeholder: '',
    showToolbar: true,
    showExport: true,
    showSourceToggle: true,
    showOutline: true,
    outlineDefaultVisible: true,
    outlineDefaultPosition: 'left',
    locale: undefined,
    minHeight: '100%',
    maxHeight: 600,
    mode: undefined,
    tabs: () => [],
    activeTabId: undefined,
    editorKey: undefined,
    showBodyOverlay: false,
    showChromeBar: undefined,
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
  change: [value: string]
  save: []
  ready: []
  'tab-select': [id: string]
  'tab-close': [id: string]
}>()

const showTabsBar = computed(() => (props.tabs?.length ?? 0) > 0)

const editorRef = ref<InstanceType<typeof ZqMarkEditor> | null>(null)
const editorScrollHostRef = ref<HTMLElement | null>(null)
const tiptapEditor = ref<Editor | undefined>()
const sourceMode = ref(false)
const sourceContent = ref('')
const sourceTextareaRef = ref<HTMLTextAreaElement | null>(null)
const sourceModeConfirmVisible = ref(false)
const chromeMenuOpen = ref(false)
const exportSubmenuOpen = ref(false)
const outlineSubmenuOpen = ref(false)
const chromeMenuBtnRef = ref<HTMLButtonElement | null>(null)
const chromeMenuStyle = ref<Record<string, string>>({})
const exportPdfVisible = ref(false)
const exportPdfHtml = ref('')
const exportPdfTitle = ref('')
const outlineVisible = ref(props.outlineDefaultVisible)
const outlinePosition = ref<OutlinePosition>(props.outlineDefaultPosition)
const outlineWidth = ref(props.outlineDefaultPosition === 'right' ? 200 : 240)
const outlineResizing = ref(false)

function applyOutlineDefaultsFromProps() {
  outlineVisible.value = props.outlineDefaultVisible
  outlinePosition.value = props.outlineDefaultPosition
  if (props.outlineDefaultPosition === 'right') {
    if (outlineWidth.value > 240) outlineWidth.value = 200
  } else if (outlineWidth.value < 200) {
    outlineWidth.value = 240
  }
}
let suppressSourceSync = false

const showChromeBar = computed(() => {
  if (props.showChromeBar != null) return props.showChromeBar
  return showTabsBar.value || props.showToolbar !== false
})

const editorMode = computed(() => props.mode ?? 'full')

const editorMaxHeight = computed(() =>
  editorMode.value === 'full' ? 'none' : props.maxHeight ?? 600,
)

function updateChromeMenuPosition() {
  const el = chromeMenuBtnRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  chromeMenuStyle.value = {
    position: 'fixed',
    top: `${Math.round(rect.bottom + 4)}px`,
    right: `${Math.round(window.innerWidth - rect.right)}px`,
    left: 'auto',
    zIndex: '4000',
  }
}

function closeChromeMenu() {
  chromeMenuOpen.value = false
  exportSubmenuOpen.value = false
  outlineSubmenuOpen.value = false
}

async function toggleChromeMenu() {
  chromeMenuOpen.value = !chromeMenuOpen.value
  if (!chromeMenuOpen.value) {
    exportSubmenuOpen.value = false
    outlineSubmenuOpen.value = false
    return
  }
  await nextTick()
  updateChromeMenuPosition()
}

const OUTLINE_MIN = 160
const OUTLINE_MAX = 400

function findScrollableParent(el: HTMLElement | null): HTMLElement | undefined {
  let node = el?.parentElement
  while (node) {
    const { overflowY } = getComputedStyle(node)
    if (
      overflowY === 'auto' ||
      overflowY === 'scroll' ||
      overflowY === 'overlay'
    ) {
      return node
    }
    node = node.parentElement
  }
  return undefined
}

const editorScrollEl = computed(() => {
  const host = editorScrollHostRef.value
  if (props.mode === 'full') {
    return findScrollableParent(host) ?? host ?? undefined
  }
  return host ?? undefined
})

const outlineShown = computed(
  () => props.showOutline && outlineVisible.value && !sourceMode.value,
)

const outlineVariant = computed(() =>
  outlinePosition.value === 'right' ? 'contents' : 'sidebar',
)

const outlineTitle = computed(() =>
  outlinePosition.value === 'right'
    ? $t('sidebar.contents')
    : $t('sidebar.outline'),
)

provideMarkAssetAdapter(computed(() => props.assetAdapter || noopMarkAssetAdapter))

const resolvedAdapter = computed(() => props.assetAdapter || noopMarkAssetAdapter)

watch(
  () => props.locale,
  (loc) => {
    if (loc) setMarkEditorLocale(loc)
  },
  { immediate: true },
)

watch(
  () => [props.outlineDefaultVisible, props.outlineDefaultPosition] as const,
  () => {
    applyOutlineDefaultsFromProps()
  },
)

const docTitle = computed(() => props.title || $t('exportPdf.untitled'))

function getMarkdown(): string {
  if (sourceMode.value) return sourceContent.value
  return editorRef.value?.getMarkdown?.() || ''
}

function getHTML(): string {
  return editorRef.value?.getHTML?.() || ''
}

/** Prefer live source markdown when exporting from source mode */
async function getExportHTML(): Promise<string> {
  if (sourceMode.value) {
    const editor = editorRef.value?.getEditor?.()
    if (editor) {
      // emitUpdate:false — do not push source sync / dirty side-effects while exporting
      editor.commands.setContent(sourceContent.value || '', { emitUpdate: false })
      await nextTick()
    }
    return editorRef.value?.getHTML?.() || ''
  }
  return getHTML()
}

function getJSON(): JSONContent {
  return editorRef.value?.getJSON?.() || { type: 'doc', content: [] }
}

function setContent(content: JSONContent | string) {
  if (sourceMode.value && typeof content === 'string') {
    sourceContent.value = content
    emitMarkdown(content)
    return
  }
  editorRef.value?.setContent?.(content)
}

function focus() {
  if (sourceMode.value) {
    sourceTextareaRef.value?.focus()
    return
  }
  editorRef.value?.focus?.()
}

function getEditor(): Editor | undefined {
  return editorRef.value?.getEditor?.()
}

function isEmpty(): boolean {
  if (sourceMode.value) return !sourceContent.value.trim()
  return editorRef.value?.isEmpty?.() ?? true
}

function emitMarkdown(md: string) {
  emit('update:modelValue', md)
  emit('change', md)
}

function onEditorReady(editor: Editor) {
  tiptapEditor.value = editor
  emit('ready')
}

function toggleOutline() {
  outlineVisible.value = !outlineVisible.value
}

function setOutlinePosition(pos: OutlinePosition) {
  outlinePosition.value = pos
  outlineVisible.value = true
  // Prefer a slightly narrower rail for docs-style right outline
  if (pos === 'right' && outlineWidth.value > 240) {
    outlineWidth.value = 200
  } else if (pos === 'left' && outlineWidth.value < 200) {
    outlineWidth.value = 240
  }
}

function hideOutline() {
  outlineVisible.value = false
}

function toggleOutlineCollapsed() {
  outlineVisible.value = !outlineVisible.value
}

function startOutlineResize(e: MouseEvent) {
  e.preventDefault()
  e.stopPropagation()
  // 折叠态拖动分割线：先展开再调宽
  if (!outlineVisible.value) {
    outlineVisible.value = true
  }
  outlineResizing.value = true
  const startX = e.clientX
  const startWidth = outlineWidth.value
  const onRight = outlinePosition.value === 'right'
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'

  const onMove = (ev: MouseEvent) => {
    const delta = onRight ? startX - ev.clientX : ev.clientX - startX
    outlineWidth.value = Math.min(
      OUTLINE_MAX,
      Math.max(OUTLINE_MIN, startWidth + delta),
    )
  }
  const onUp = () => {
    outlineResizing.value = false
    document.body.style.cursor = ''
    document.body.style.removeProperty('user-select')
    window.removeEventListener('mousemove', onMove)
    window.removeEventListener('mouseup', onUp)
  }
  window.addEventListener('mousemove', onMove)
  window.addEventListener('mouseup', onUp)
}

function onEditorChange() {
  if (sourceMode.value || suppressSourceSync) return
  const md = editorRef.value?.getMarkdown?.() || ''
  emitMarkdown(md)
}

watch(
  () => props.editorKey,
  () => {
    sourceMode.value = false
    sourceModeConfirmVisible.value = false
    closeChromeMenu()
  },
)

watch(
  () => props.modelValue,
  (v) => {
    if (sourceMode.value) {
      if (v !== sourceContent.value) sourceContent.value = v || ''
      return
    }
    // Editor handles string modelValue via useZqEditor; no-op here when same
  },
)

function toggleSourceMode() {
  if (sourceMode.value) {
    const md = sourceContent.value
    sourceMode.value = false
    void nextTick(() => {
      suppressSourceSync = true
      editorRef.value?.setContent?.(md)
      emitMarkdown(md)
      suppressSourceSync = false
    })
  } else {
    sourceModeConfirmVisible.value = true
  }
}

async function onConfirmSourceMode() {
  sourceModeConfirmVisible.value = false
  sourceContent.value = editorRef.value?.getMarkdown?.() || props.modelValue || ''
  sourceMode.value = true
  await nextTick()
  sourceTextareaRef.value?.focus()
}

function onCancelSourceMode() {
  sourceModeConfirmVisible.value = false
}

function onSourceInput() {
  emitMarkdown(sourceContent.value)
}

function undo() {
  editorRef.value?.getEditor?.()?.chain().focus().undo().run()
}

function redo() {
  editorRef.value?.getEditor?.()?.chain().focus().redo().run()
}

function downloadText(content: string, fileName: string, mime: string) {
  const blob = new Blob([content], { type: mime })
  void blob.arrayBuffer().then((buf) => {
    adapterDownloadBytes(buf, fileName)
  })
}

function blobToDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(reader.error || new Error('read failed'))
    reader.readAsDataURL(blob)
  })
}

/** Rewrite zq-file:* refs for export: prefer portable data: URLs, never blob: */
async function resolveExportHtml(html: string): Promise<string> {
  const refs = [...new Set(html.match(/zq-file:[A-Za-z0-9_-]+/gi) || [])]
  if (!refs.length) return html
  let out = html
  const INLINE_MAX_BYTES = 2 * 1024 * 1024
  for (const ref of refs) {
    try {
      const url = await adapterResolveUrl(ref, undefined, { purpose: 'export' })
      if (!url || url === ref) continue

      // Prefer inlining so exported HTML/Word works offline / after token expiry
      try {
        const res = await fetch(url)
        if (res.ok) {
          const blob = await res.blob()
          if (blob.size > 0 && blob.size <= INLINE_MAX_BYTES) {
            const dataUrl = await blobToDataUrl(blob)
            if (dataUrl.startsWith('data:')) {
              out = out.split(ref).join(dataUrl)
              continue
            }
          }
        }
      } catch {
        /* fall through to http(s) replacement */
      }

      if (url.startsWith('blob:')) {
        // Last resort: try convert blob → data; skip if still blob (unusable in file)
        try {
          const res = await fetch(url)
          if (res.ok) {
            const dataUrl = await blobToDataUrl(await res.blob())
            if (dataUrl.startsWith('data:')) {
              out = out.split(ref).join(dataUrl)
            }
          }
        } catch {
          /* keep original ref */
        }
        continue
      }

      out = out.split(ref).join(url)
    } catch {
      /* keep original ref */
    }
  }
  return out
}

async function exportHtml() {
  closeChromeMenu()
  const html = await getExportHTML()
  if (!html) return
  const resolved = await resolveExportHtml(html)
  const full = buildExportFullHTML(resolved, docTitle.value)
  downloadText(full, `${docTitle.value}.html`, 'text/html;charset=utf-8')
}

async function openExportPdf() {
  closeChromeMenu()
  const html = await getExportHTML()
  if (!html) return
  exportPdfHtml.value = await resolveExportHtml(html)
  exportPdfTitle.value = docTitle.value
  exportPdfVisible.value = true
}

async function onExportPdfConfirm(
  settings: PdfExportSettings,
  previewBytes?: ArrayBuffer,
) {
  exportPdfVisible.value = false
  const fileName = `${docTitle.value || 'document'}.pdf`
  const host = resolvedAdapter.value

  if (previewBytes && previewBytes.byteLength > 0) {
    adapterDownloadBytes(previewBytes, fileName, host)
    return
  }

  // Prefer already-resolved preview HTML; fall back to live editor HTML
  const html = exportPdfHtml.value || (await resolveExportHtml(await getExportHTML()))
  const full = buildExportFullHTML(html, docTitle.value, undefined, settings)

  // Host PDF pipeline (zq-md printToPDF / platform server export)
  if (host.exportPdf) {
    try {
      const result = await host.exportPdf({
        fullHtml: full,
        title: docTitle.value,
        settings,
      })
      if (result instanceof ArrayBuffer) {
        adapterDownloadBytes(result, fileName, host)
      } else if (result instanceof Blob) {
        adapterDownloadBytes(await result.arrayBuffer(), fileName, host)
      }
      // void = host already downloaded / saved
    } catch (err) {
      console.error('[zq-mark] exportPdf failed', err)
    }
    return
  }

  // Fallback: browser print dialog (web without adapter.exportPdf)
  const w = window.open('', '_blank')
  if (!w) {
    downloadText(full, `${docTitle.value}.html`, 'text/html;charset=utf-8')
    return
  }
  w.document.open()
  w.document.write(full)
  w.document.close()
  w.focus()
  setTimeout(() => {
    w.print()
  }, 300)
}

function onExportPdfCancel() {
  exportPdfVisible.value = false
}

async function exportWord() {
  closeChromeMenu()
  const html = await getExportHTML()
  if (!html) return
  try {
    const { asBlob } = await import('html-docx-js-typescript')
    const resolved = await resolveExportHtml(html)
    const full = buildExportFullHTML(resolved, docTitle.value)
    const result = await asBlob(full)
    const blob = result instanceof Blob ? result : new Blob([result as ArrayBuffer])
    const buf = await blob.arrayBuffer()
    adapterDownloadBytes(buf, `${docTitle.value}.docx`)
  } catch (e) {
    console.error('Word export failed', e)
  }
}

async function exportPng() {
  closeChromeMenu()
  const html = await getExportHTML()
  if (!html) return
  try {
    const mod = await import('html-to-image').catch(() => null)
    if (!mod?.toPng) {
      console.warn('[zq-mark-editor] PNG export failed to load html-to-image')
      await exportHtml()
      return
    }
    const resolved = await resolveExportHtml(html)
    const full = buildExportFullHTML(resolved, docTitle.value)
    const iframe = document.createElement('iframe')
    iframe.style.cssText = 'position:fixed;left:-99999px;top:0;width:800px;height:1200px;border:0'
    document.body.appendChild(iframe)
    const doc = iframe.contentDocument!
    doc.open()
    doc.write(full)
    doc.close()
    await new Promise((r) => setTimeout(r, 400))
    const dataUrl = await mod.toPng(doc.body, { pixelRatio: 2 })
    document.body.removeChild(iframe)
    const res = await fetch(dataUrl)
    const buf = await res.arrayBuffer()
    adapterDownloadBytes(buf, `${docTitle.value}.png`)
  } catch (e) {
    console.error('PNG export failed', e)
  }
}

function onDocClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (
    target.closest?.('.zq-mark-doc__chrome-menu') ||
    target.closest?.('.zq-mark-doc__chrome-dropdown')
  ) {
    return
  }
  closeChromeMenu()
}

function onChromeMenuReposition() {
  if (!chromeMenuOpen.value) return
  updateChromeMenuPosition()
}

onMounted(() => {
  window.addEventListener('click', onDocClick)
  window.addEventListener('resize', onChromeMenuReposition)
  window.addEventListener('scroll', onChromeMenuReposition, true)
})

onBeforeUnmount(() => {
  window.removeEventListener('click', onDocClick)
  window.removeEventListener('resize', onChromeMenuReposition)
  window.removeEventListener('scroll', onChromeMenuReposition, true)
})

defineExpose({
  getMarkdown,
  getHTML,
  getJSON,
  setContent,
  focus,
  getEditor,
  isEmpty,
})
</script>

<template>
  <div
    class="zq-mark-doc"
    :class="{
      'zq-mark-doc--readonly': readonly || disabled,
      'zq-mark-doc--height-full': mode === 'full',
      'zq-mark-doc--height-compact': mode === 'compact',
    }"
  >
    <div v-if="showChromeBar" class="zq-mark-doc__tabbar">
      <ZqMarkTabs
        v-if="showTabsBar"
        class="zq-mark-doc__tabs"
        :tabs="tabs"
        :active-id="activeTabId"
        @select="(id) => emit('tab-select', id)"
        @close="(id) => emit('tab-close', id)"
      />
      <div v-else class="zq-mark-doc__tabbar-spacer" />

      <div
        v-if="$slots['tabbar-actions']"
        class="zq-mark-doc__tabbar-actions"
      >
        <slot name="tabbar-actions" />
      </div>

      <div v-if="showToolbar !== false" class="zq-mark-doc__chrome-menu">
        <button
          ref="chromeMenuBtnRef"
          type="button"
          class="zq-mark-doc__btn"
          :title="$t('tabs.menu')"
          @click.stop="toggleChromeMenu"
        >
          <Menu :size="16" />
        </button>

        <Teleport to="body">
          <div
            v-if="chromeMenuOpen"
            class="zq-mark-doc__chrome-dropdown zq-mark-float"
            :style="chromeMenuStyle"
            @click.stop
          >
            <div
              v-if="$slots['toolbar-leading']"
              class="zq-mark-doc__chrome-slot"
              @click="closeChromeMenu"
            >
              <slot name="toolbar-leading" />
            </div>

            <div v-if="showOutline" class="zq-mark-doc__chrome-subwrap">
              <button
                type="button"
                class="zq-mark-doc__chrome-item zq-mark-doc__chrome-item--sub"
                :class="{ 'is-active': outlineVisible && !sourceMode }"
                :disabled="sourceMode"
                @click.stop="outlineSubmenuOpen = !outlineSubmenuOpen; exportSubmenuOpen = false"
              >
                <ListTree :size="14" />
                <span>{{ $t('sidebar.outline') }}</span>
                <ChevronRight :size="14" class="zq-mark-doc__chrome-chevron" />
              </button>
              <div v-if="outlineSubmenuOpen" class="zq-mark-doc__chrome-submenu">
                <button
                  type="button"
                  :class="{ 'is-active': outlineVisible && outlinePosition === 'left' }"
                  @click="setOutlinePosition('left'); closeChromeMenu()"
                >
                  <PanelLeft :size="14" />
                  <span>{{ $t('sidebar.positionLeft') }}</span>
                </button>
                <button
                  type="button"
                  :class="{ 'is-active': outlineVisible && outlinePosition === 'right' }"
                  @click="setOutlinePosition('right'); closeChromeMenu()"
                >
                  <PanelRight :size="14" />
                  <span>{{ $t('sidebar.positionRight') }}</span>
                </button>
                <button
                  type="button"
                  :class="{ 'is-active': !outlineVisible }"
                  @click="hideOutline(); closeChromeMenu()"
                >
                  <span>{{ $t('sidebar.hide') }}</span>
                </button>
              </div>
            </div>

            <button
              type="button"
              class="zq-mark-doc__chrome-item"
              :disabled="disabled || readonly || sourceMode"
              @click="undo(); closeChromeMenu()"
            >
              <Undo2 :size="14" />
              <span>{{ $t('menu.edit.undo') }}</span>
            </button>
            <button
              type="button"
              class="zq-mark-doc__chrome-item"
              :disabled="disabled || readonly || sourceMode"
              @click="redo(); closeChromeMenu()"
            >
              <Redo2 :size="14" />
              <span>{{ $t('menu.edit.redo') }}</span>
            </button>
            <button
              v-if="showSourceToggle"
              type="button"
              class="zq-mark-doc__chrome-item"
              :class="{ 'is-active': sourceMode }"
              :disabled="disabled"
              @click="toggleSourceMode(); closeChromeMenu()"
            >
              <Code :size="14" />
              <span>{{ $t('dialog.sourceModeTitle') }}</span>
            </button>

            <div
              v-if="$slots['toolbar-trailing']"
              class="zq-mark-doc__chrome-slot"
              @click="closeChromeMenu"
            >
              <slot name="toolbar-trailing" />
            </div>

            <div v-if="showExport" class="zq-mark-doc__chrome-subwrap">
              <button
                type="button"
                class="zq-mark-doc__chrome-item zq-mark-doc__chrome-item--sub"
                @click.stop="exportSubmenuOpen = !exportSubmenuOpen; outlineSubmenuOpen = false"
              >
                <Download :size="14" />
                <span>{{ $t('menu.file.export') }}</span>
                <ChevronRight :size="14" class="zq-mark-doc__chrome-chevron" />
              </button>
              <div v-if="exportSubmenuOpen" class="zq-mark-doc__chrome-submenu">
                <div
                  v-if="$slots['export-menu-prepend']"
                  class="zq-mark-doc__chrome-slot"
                  @click="closeChromeMenu"
                >
                  <slot name="export-menu-prepend" />
                </div>
                <div
                  v-if="$slots['export-menu-prepend']"
                  class="zq-mark-doc__chrome-divider"
                  aria-hidden="true"
                />
                <button type="button" @click="openExportPdf">
                  {{ $t('menu.file.exportPDF') }}
                </button>
                <button type="button" @click="exportHtml">
                  {{ $t('menu.file.exportHTML') }}
                </button>
                <button type="button" @click="exportWord">
                  {{ $t('menu.file.exportWord') }}
                </button>
                <button type="button" @click="exportPng">
                  {{ $t('menu.file.exportImage') }}
                </button>
              </div>
            </div>

            <div
              v-if="$slots['toolbar-end']"
              class="zq-mark-doc__chrome-slot"
              @click="closeChromeMenu"
            >
              <slot name="toolbar-end" />
            </div>
          </div>
        </Teleport>
      </div>
    </div>

    <div class="zq-mark-doc__body">
      <aside
        v-show="outlineShown"
        class="zq-mark-doc__outline"
        :class="`zq-mark-doc__outline--${outlinePosition}`"
        :style="{ width: `${outlineWidth}px` }"
      >
        <div class="zq-mark-doc__outline-header">
          <span class="zq-mark-doc__outline-title">{{ outlineTitle }}</span>
        </div>
        <Outline
          :editor="tiptapEditor"
          :scroll-container="editorScrollEl"
          :variant="outlineVariant"
        />
        <div
          class="zq-mark-doc__outline-resize"
          :class="{ 'is-active': outlineResizing }"
          @mousedown="startOutlineResize"
        >
          <button
            type="button"
            class="zq-mark-doc__outline-toggle"
            :title="$t('sidebar.collapsePanel')"
            @mousedown.stop
            @click.stop="toggleOutlineCollapsed"
          >
            <ChevronRight
              v-if="outlinePosition === 'right'"
              :size="14"
            />
            <ChevronLeft v-else :size="14" />
          </button>
        </div>
      </aside>

      <!-- 大纲折叠后保留分割条，用于展开 -->
      <div
        v-if="showOutline && !outlineVisible && !sourceMode"
        class="zq-mark-doc__outline-rail"
        :class="`zq-mark-doc__outline-rail--${outlinePosition}`"
        @mousedown="startOutlineResize"
      >
        <button
          type="button"
          class="zq-mark-doc__outline-toggle"
          :title="$t('sidebar.expandPanel')"
          @mousedown.stop
          @click.stop="toggleOutlineCollapsed"
        >
          <ChevronLeft
            v-if="outlinePosition === 'right'"
            :size="14"
          />
          <ChevronRight v-else :size="14" />
        </button>
      </div>

      <div class="zq-mark-doc__main">
        <textarea
          v-show="sourceMode"
          ref="sourceTextareaRef"
          v-model="sourceContent"
          class="zq-mark-doc__source"
          :disabled="disabled || readonly"
          spellcheck="false"
          @input="onSourceInput"
        />
        <div
          v-show="!sourceMode"
          ref="editorScrollHostRef"
          class="zq-mark-doc__scroll"
          :class="{
            'zq-mark-doc__scroll--compact': mode !== 'full',
            'zq-mark-doc__scroll--auto': mode === 'full',
          }"
        >
          <div class="zq-mark-doc__editor">
            <ZqMarkEditor
              :key="editorKey ?? 'zq-mark-editor'"
              ref="editorRef"
              :model-value="modelValue"
              :mode="editorMode"
              :placeholder="placeholder"
              :readonly="readonly"
              :disabled="disabled"
              :min-height="minHeight"
              :max-height="editorMaxHeight"
              @ready="onEditorReady"
              @change="onEditorChange"
            />
          </div>
        </div>
        <!-- Host overlays (loading / empty / error) stay below toolbar+tabs -->
        <div v-if="showBodyOverlay" class="zq-mark-doc__body-overlay">
          <slot name="body-overlay" />
        </div>
      </div>
    </div>

    <ConfirmDialog
      :visible="sourceModeConfirmVisible"
      :title="$t('dialog.sourceModeTitle')"
      :message="$t('dialog.sourceModeMessage')"
      :confirm-text="$t('dialog.sourceModeConfirm')"
      :cancel-text="$t('dialog.cancel')"
      @confirm="onConfirmSourceMode"
      @cancel="onCancelSourceMode"
    />

    <ExportPdfDialog
      v-if="exportPdfVisible"
      :visible="true"
      :title="exportPdfTitle"
      :html="exportPdfHtml"
      @export="onExportPdfConfirm"
      @cancel="onExportPdfCancel"
    />
  </div>
</template>

<style scoped>
.zq-mark-doc {
  display: flex;
  flex-direction: column;
  height: 100%;
  min-height: 240px;
  color: var(--text-primary, #1d1d1f);
  /* 不要在根节点 overflow:hidden，否则浮层 backdrop-filter 采不到背后内容 */
  overflow: visible;
}

.zq-mark-doc--height-full {
  height: auto;
}

.zq-mark-doc--height-compact {
  height: 100%;
}

.zq-mark-doc__tabbar {
  display: flex;
  align-items: center;
  height: 42px;
  min-height: 42px;
  flex-shrink: 0;
  gap: 0;
  /* 与 EditorWorkspaceShell 顶栏右侧边距一致 */
  padding: 0 8px 0 4px;
  background: transparent;
}

.zq-mark-doc__tabs {
  flex: 1;
  min-width: 0;
  height: 100%;
  border-bottom: none;
}

.zq-mark-doc__tabs :deep(.zq-mark-tabs) {
  height: 100%;
  border-bottom: none;
}

.zq-mark-doc__tabbar-spacer {
  flex: 1;
  min-width: 0;
}

.zq-mark-doc__tabbar-actions {
  display: flex;
  flex-shrink: 0;
  align-items: center;
  /* 与 .zq-editor-workspace__chrome-actions 一致 */
  gap: 2px;
  padding: 0;
}

.zq-mark-doc__chrome-menu {
  position: relative;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  /* 与 chrome-actions 内 gap:2px + padding:0 2px 对齐（左侧 2px = 与全屏按钮间距） */
  padding: 0 2px 0 2px;
}

.zq-mark-doc__chrome-menu .zq-mark-doc__btn {
  width: 32px;
  height: 32px;
  min-width: 32px;
  padding: 0;
}

.zq-mark-doc__btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  height: 30px;
  min-width: 30px;
  padding: 0 8px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-secondary, #3a3a3c);
  cursor: pointer;
}

.zq-mark-doc__btn:hover:not(:disabled) {
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
  color: var(--text-primary, #1d1d1f);
}

.zq-mark-doc__btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.zq-mark-doc__chrome-dropdown {
  min-width: 200px;
  padding: 4px;
  border-radius: 8px;
  border: 1px solid var(--border-color, rgba(0, 0, 0, 0.08));
  /* 默认实色；html.glass-overlay 时由 glass.css 覆盖为毛玻璃 */
  background: var(--el-bg-color, var(--bg-editor, #fff));
  box-shadow: var(--el-box-shadow-light, 0 2px 12px rgba(0, 0, 0, 0.08));
}

.zq-mark-doc__chrome-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-primary, #1d1d1f);
  cursor: pointer;
  font-size: 13px;
}

.zq-mark-doc__chrome-item:hover:not(:disabled) {
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
}

.zq-mark-doc__chrome-item:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.zq-mark-doc__chrome-item.is-active {
  color: var(--accent-color, #007aff);
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
}

.zq-mark-doc__chrome-item--sub {
  position: relative;
}

.zq-mark-doc__chrome-chevron {
  margin-left: auto;
  opacity: 0.55;
}

.zq-mark-doc__chrome-subwrap {
  position: relative;
}

.zq-mark-doc__chrome-submenu {
  position: absolute;
  top: 0;
  right: calc(100% + 4px);
  z-index: 31;
  min-width: 168px;
  padding: 4px;
  border-radius: 8px;
  border: 1px solid var(--border-color, rgba(0, 0, 0, 0.08));
  /* 默认实色；html.glass-overlay 时由 glass.css 覆盖为毛玻璃 */
  background: var(--el-bg-color, var(--bg-editor, #fff));
  box-shadow: var(--el-box-shadow-light, 0 2px 12px rgba(0, 0, 0, 0.08));
}

.zq-mark-doc__chrome-submenu button {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-primary, #1d1d1f);
  cursor: pointer;
  font-size: 13px;
}

.zq-mark-doc__chrome-submenu button:hover {
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
}

.zq-mark-doc__chrome-submenu button.is-active {
  color: var(--accent-color, #007aff);
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
}

.zq-mark-doc__chrome-divider {
  height: 1px;
  margin: 4px 6px;
  background: var(--border-color, rgba(0, 0, 0, 0.06));
}

.zq-mark-doc__chrome-slot :slotted(button) {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  text-align: left;
  padding: 8px 10px;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--text-primary, #1d1d1f);
  cursor: pointer;
  font-size: 13px;
}

.zq-mark-doc__chrome-slot :slotted(button:hover:not(:disabled)) {
  background: var(--bg-hover, rgba(0, 0, 0, 0.04));
}

.zq-mark-doc__chrome-slot :slotted(button:disabled) {
  opacity: 0.4;
  cursor: not-allowed;
}

.zq-mark-doc__body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: row;
  position: relative;
  overflow: hidden;
  border-radius: 12px;
  background: var(--bg-editor, #fff);
}

.zq-mark-doc--height-full .zq-mark-doc__body {
  flex: 0 0 auto;
  overflow: visible;
}

.zq-mark-doc__outline {
  position: relative;
  /* 高于正文，避免分割条/toggle 被编辑区盖住 */
  z-index: 5;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  min-height: 0;
  /* 允许 resize toggle 溢出到线的另一侧；内容区由 Outline 自己裁剪 */
  overflow: visible;
}

.zq-mark-doc__outline--left {
  order: 0;
  background: var(--bg-sidebar, var(--el-bg-color-page, #fafafa));
  border-right: 1px solid var(--border-color, rgba(0, 0, 0, 0.06));
}

.zq-mark-doc__outline--right {
  order: 2;
  background: var(--bg-editor, #fff);
  border-left: 1px solid transparent;
  padding: 8px 12px 16px 16px;
}

.zq-mark-doc__outline-header {
  flex-shrink: 0;
  display: flex;
  align-items: flex-end;
  padding: 10px 12px 8px;
}

.zq-mark-doc__outline--right .zq-mark-doc__outline-header {
  padding: 12px 0 10px;
}

.zq-mark-doc__outline-title {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  color: var(--text-tertiary, #8e8e93);
}

.zq-mark-doc__outline--right .zq-mark-doc__outline-title {
  font-size: 12px;
  letter-spacing: 0.6px;
  color: var(--text-secondary, #909399);
}

.zq-mark-doc__outline-resize {
  position: absolute;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 6px;
  height: 100%;
  cursor: col-resize;
}

.zq-mark-doc__outline--left .zq-mark-doc__outline-resize {
  right: -3px;
}

.zq-mark-doc__outline--right .zq-mark-doc__outline-resize {
  left: -3px;
}

/* 细竖线，避免整条 6px 色块压住箭头 */
.zq-mark-doc__outline-resize::before {
  content: '';
  position: absolute;
  inset: 0;
  width: 1px;
  margin: 0 auto;
  background: transparent;
  transition: background 0.15s ease;
}

.zq-mark-doc__outline-resize:hover::before,
.zq-mark-doc__outline-resize.is-active::before {
  background: color-mix(in srgb, var(--accent-color, #007aff) 55%, transparent);
}

.zq-mark-doc__outline-toggle {
  position: absolute;
  top: 50%;
  left: 50%;
  z-index: 2;
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 36px;
  padding: 0;
  border: 1px solid hsl(var(--foreground) / 0.12);
  border-radius: 999px;
  /* 浅色：深色半透明；深色：浅色半透明（随 --foreground 反转） */
  background: hsl(var(--foreground) / 0.55);
  color: hsl(var(--background));
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08);
  opacity: 0;
  pointer-events: none;
  cursor: pointer;
  /* 默认偏慢：用于鼠标移出时淡出 */
  transition:
    opacity 0.4s ease,
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease,
    transform 0.15s ease;
}

/* 右侧大纲展开：箭头贴线右侧（大纲内）；折叠轨：贴线左侧（朝正文） */
.zq-mark-doc__outline--right .zq-mark-doc__outline-toggle,
.zq-mark-doc__outline-rail--right .zq-mark-doc__outline-toggle {
  transform: translate(1px, -50%);
}

.zq-mark-doc__outline-rail--right .zq-mark-doc__outline-toggle {
  transform: translate(calc(-100% - 1px), -50%);
}

/* 左侧大纲展开：箭头贴线左侧；折叠轨：贴线右侧 */
.zq-mark-doc__outline--left .zq-mark-doc__outline-toggle {
  transform: translate(calc(-100% - 1px), -50%);
}

.zq-mark-doc__outline-rail--left .zq-mark-doc__outline-toggle {
  transform: translate(1px, -50%);
}

.zq-mark-doc__outline-resize:hover .zq-mark-doc__outline-toggle,
.zq-mark-doc__outline-resize.is-active .zq-mark-doc__outline-toggle,
.zq-mark-doc__outline-rail:hover .zq-mark-doc__outline-toggle {
  opacity: 1;
  pointer-events: auto;
  transition:
    opacity 0.15s ease,
    color 0.15s ease,
    border-color 0.15s ease,
    background 0.15s ease,
    transform 0.15s ease;
}

.zq-mark-doc__outline-toggle:hover {
  color: hsl(var(--background));
  border-color: hsl(var(--foreground) / 0.2);
  background: hsl(var(--foreground) / 0.72);
}

.zq-mark-doc__outline-rail {
  position: relative;
  z-index: 50;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  width: 10px;
  cursor: pointer;
  order: 2;
}

.zq-mark-doc__outline-rail--left {
  order: 0;
}

.zq-mark-doc__outline-rail--right {
  order: 2;
}

.zq-mark-doc__outline-rail::before {
  content: '';
  position: absolute;
  inset: 0;
  width: 1px;
  margin: 0 auto;
  background: transparent;
  transition: background 0.15s ease;
}

.zq-mark-doc__outline-rail:hover::before {
  background: color-mix(in srgb, var(--accent-color, #007aff) 55%, transparent);
}

.zq-mark-doc__main {
  order: 1;
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

.zq-mark-doc--height-full .zq-mark-doc__main {
  overflow: visible;
  min-height: auto;
}

.zq-mark-doc__body-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-editor, #fff);
}

.zq-mark-doc__scroll {
  flex: 1;
  min-height: 0;
  height: 100%;
  box-sizing: border-box;
}

.zq-mark-doc__scroll--compact {
  overflow-y: auto;
  overflow-x: hidden;
}

.zq-mark-doc__scroll--compact::-webkit-scrollbar {
  width: 6px;
}

.zq-mark-doc__scroll--compact::-webkit-scrollbar-thumb {
  background: var(--scrollbar-thumb, rgba(0, 0, 0, 0.12));
  border-radius: 3px;
}

.zq-mark-doc__scroll--auto {
  flex: 0 0 auto;
  height: auto;
  overflow: visible;
}

.zq-mark-doc__main :deep(.zq-scrollbar) {
  flex: 1;
  min-height: 0;
  height: 100%;
}

.zq-mark-doc__editor {
  min-height: 100%;
}

.zq-mark-doc--height-full .zq-mark-doc__editor {
  min-height: auto;
}

.zq-mark-doc__editor :deep(.zq-editor--full) {
  min-height: 100%;
}

.zq-mark-doc--height-full .zq-mark-doc__editor :deep(.zq-editor--full) {
  min-height: auto;
}

.zq-mark-doc--height-full .zq-mark-doc__source {
  height: auto;
  min-height: 320px;
}

.zq-mark-doc__source {
  width: 100%;
  height: 100%;
  min-height: 320px;
  border: none;
  resize: none;
  padding: 16px 20px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 13px;
  line-height: 1.6;
  background: var(--bg-editor, #fff);
  color: var(--text-primary, #1d1d1f);
  outline: none;
}
</style>
