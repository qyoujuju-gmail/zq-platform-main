<script setup lang="ts">
import '#/styles/zq-smart-table/index.css'
import { computed, ref, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { ViewType, SmartItemType } from '#/types/zq-smart-table/table'
import { ThemeToggle, LanguageToggle, UserDropdown } from '@vben/layouts'
import { useUserStore } from '@vben/stores'
import { useAuthStore } from '#/store'
import { getFileUrl } from '#/composables/useFileUrl'
import ViewTabs from '#/components/zq-smart-table/toolbar/ViewTabs.vue'
import TableToolbar from '#/components/zq-smart-table/toolbar/TableToolbar.vue'
import TableGrid from '#/components/zq-smart-table/table/TableGrid.vue'
import KanbanView from '#/components/zq-smart-table/table/KanbanView.vue'
import GalleryView from '#/components/zq-smart-table/table/GalleryView.vue'
import FormView from '#/components/zq-smart-table/table/FormView.vue'
import CalendarView from '#/components/zq-smart-table/table/CalendarView.vue'
import GanttView from '#/components/zq-smart-table/table/GanttView.vue'
import PermissionDialog from '#/components/zq-smart-table/permission/PermissionDialog.vue'
import VersionHistoryPanel from '#/components/zq-smart-table/document/VersionHistoryPanel.vue'
import VersionPreviewDialog from '#/components/zq-smart-table/document/VersionPreviewDialog.vue'
import SaveAsTemplateDialog from '#/components/zq-smart-table/document/SaveAsTemplateDialog.vue'
import { ZqEditor } from '#/components/zq-editor'
import { useDocExport } from '#/components/zq-editor/composables/use-doc-export'
import { Share2, Grid, FileText, Clock, ListTree, PanelLeft, Download, FilePlus2, History, LayoutTemplate, MoreVertical } from '@vben/icons'
import { ElDropdown, ElDropdownMenu, ElDropdownItem, ElMessage } from 'element-plus'
import type { JSONContent } from '@tiptap/vue-3'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)

const props = withDefaults(defineProps<{
  showHeader?: boolean
  subPageRoute?: string
  sidebarOpen?: boolean
}>(), {
  showHeader: true,
  subPageRoute: '/zq-smart-table',
  sidebarOpen: true,
})

const emit = defineEmits<{
  'toggle-sidebar': []
}>()

const { t, locale } = useI18n()
const tableStore = useTableStore()
const userStore = useUserStore()
const authStore = useAuthStore()
const router = useRouter()

const showPermission = ref(false)

const currentViewType = computed(() => tableStore.activeView?.type)
const activeItemType = computed(() => tableStore.activeTable?.type ?? SmartItemType.Table)
const isDocument = computed(() => activeItemType.value === SmartItemType.Document)

const documentContent = ref<JSONContent | undefined>(undefined)
const docTitleEditing = ref(false)
const docTitleInput = ref<HTMLInputElement>()
const docBodyRef = ref<HTMLElement>()
const docEditorRef = ref<InstanceType<typeof ZqEditor>>()

const { exportMarkdown, exportPdf, exportWord } = useDocExport()
const exporting = ref(false)

// ==================== Version History ====================
const versionPanelOpen = ref(false)
const versionPreviewVisible = ref(false)
const previewVersionId = ref('')

function toggleVersionPanel() {
  versionPanelOpen.value = !versionPanelOpen.value
}

function handleVersionPreview(versionId: string) {
  previewVersionId.value = versionId
  versionPreviewVisible.value = true
}

async function handleVersionRestored() {
  const tableId = tableStore.activeTable?.id
  if (tableId) {
    await tableStore.loadTableFull(tableId)
    syncDocumentContent()
  }
}

// ==================== Save As Template ====================
const saveAsTemplateVisible = ref(false)

function handleSaveAsTemplate() {
  saveAsTemplateVisible.value = true
}

async function handleAddSubPage() {
  const parentId = tableStore.activeTable?.id
  if (!parentId) return
  const name = t('document.untitled')
  const newId = await tableStore.addSubPage(parentId, name)
  if (newId) {
    await tableStore.loadTableFull(newId)
    router.push(`${props.subPageRoute}/${newId}`)
  }
}

async function handleExport(format: string) {
  const editor = docEditorRef.value?.getEditor()
  const title = tableStore.activeTable?.name || t('document.untitled')
  const tableId = tableStore.activeTable?.id
  if (!editor || !tableId || exporting.value) return

  exporting.value = true
  const loadingMsg = ElMessage({
    message: t('document.exporting'),
    type: 'info',
    duration: 0,
    icon: undefined,
  })

  try {
    if (format === 'markdown') {
      exportMarkdown(editor, title)
    } else if (format === 'pdf') {
      await exportPdf(editor, title, tableId)
    } else if (format === 'word') {
      await exportWord(editor, title)
    }
    loadingMsg.close()
    ElMessage.success(t('document.exportSuccess'))
  } catch (e) {
    loadingMsg.close()
    ElMessage.error(t('document.exportFailed'))
    console.error('Export failed:', e)
  } finally {
    exporting.value = false
  }
}

function handleDocMenuCommand(cmd: string) {
  switch (cmd) {
    case 'newSubPage':
      void handleAddSubPage()
      break
    case 'versionHistory':
      toggleVersionPanel()
      break
    case 'saveTemplate':
      handleSaveAsTemplate()
      break
    case 'exportMarkdown':
      void handleExport('markdown')
      break
    case 'exportPdf':
      void handleExport('pdf')
      break
    case 'exportWord':
      void handleExport('word')
      break
    default:
      break
  }
}

const avatar = ref('')

async function loadAvatarUrl() {
  const avatarPath = userStore.userInfo?.avatar
  avatar.value = avatarPath ? await getFileUrl(avatarPath) : ''
}

watch(() => userStore.userInfo?.avatar, () => loadAvatarUrl(), { immediate: true })

const creatorAvatarUrl = ref('')
watch(() => tableStore.activeTable?.creatorAvatar, async (v) => {
  creatorAvatarUrl.value = v ? await getFileUrl(v) : ''
}, { immediate: true })

const formattedUpdateTime = computed(() => {
  const active = tableStore.activeTable
  if (!active?.updatedAt) return ''
  const dayjsLocale = locale.value === 'zh' || locale.value === 'zh-CN' ? 'zh-cn' : 'en'
  const updateTime = dayjs(active.updatedAt)
  const now = dayjs()
  if (now.diff(updateTime, 'day') < 1) {
    return t('document.modifiedToday')
  }
  if (now.diff(updateTime, 'day') < 2) {
    return t('document.modifiedYesterday')
  }
  return updateTime.locale(dayjsLocale).fromNow() + t('document.modified')
})

// ==================== TOC (Table of Contents) ====================

interface TocItem {
  id: string
  text: string
  level: number
  index: number
}

const tocOpen = ref(true)
const tocItems = ref<TocItem[]>([])
const activeTocId = ref('')

function extractHeadings(content?: JSONContent) {
  const items: TocItem[] = []
  if (!content?.content) return items
  let idx = 0
  for (const node of content.content) {
    if (node.type === 'heading' && node.attrs?.level && node.attrs.level <= 6) {
      const text = extractTextFromNode(node)
      if (text.trim()) {
        items.push({
          id: `toc-heading-${idx}`,
          text: text.trim(),
          level: node.attrs.level as number,
          index: idx,
        })
      }
      idx++
    }
  }
  return items
}

function extractTextFromNode(node: JSONContent): string {
  if (node.text) return node.text
  if (!node.content) return ''
  return node.content.map(extractTextFromNode).join('')
}

watch(documentContent, (content) => {
  tocItems.value = extractHeadings(content)
}, { deep: true })

const HEADING_SELECTOR = 'h1, h2, h3, h4, h5, h6'

function scrollToHeading(item: TocItem) {
  const editorEl = docBodyRef.value?.querySelector('.ProseMirror')
  if (!editorEl) return
  const headings = editorEl.querySelectorAll(HEADING_SELECTOR)
  const target = headings[item.index]
  if (!target) return
  activeTocId.value = item.id
  target.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

function handleDocBodyScroll() {
  if (!tocItems.value.length) return
  const editorEl = docBodyRef.value?.querySelector('.ProseMirror')
  if (!editorEl) return
  const headings = editorEl.querySelectorAll(HEADING_SELECTOR)
  const bodyRect = docBodyRef.value?.getBoundingClientRect()
  if (!bodyRect) return
  const offset = 80

  let activeIdx = 0
  headings.forEach((el, i) => {
    const rect = el.getBoundingClientRect()
    if (rect.top <= bodyRect.top + offset) {
      activeIdx = i
    }
  })

  if (tocItems.value[activeIdx]) {
    activeTocId.value = tocItems.value[activeIdx]!.id
  }
}

const hasToc = computed(() => tocItems.value.length > 0)

// ==================== Common ====================

async function handleLogout() {
  await authStore.logout(false)
}

// ==================== Document content sync ====================

function syncDocumentContent() {
  const active = tableStore.activeTable
  if (active?.type === SmartItemType.Document) {
    documentContent.value = active.content ?? undefined
  }
}

watch(() => tableStore.activeTable?.id, () => {
  syncDocumentContent()
}, { immediate: true })

function handleDocumentChange(content: JSONContent) {
  documentContent.value = content
  tableStore.updateDocumentContent(content)
}

function startTitleEdit() {
  docTitleEditing.value = true
  nextTick(() => {
    docTitleInput.value?.focus()
    docTitleInput.value?.select()
  })
}

async function finishTitleEdit() {
  docTitleEditing.value = false
  const active = tableStore.activeTable
  if (!active) return
  const newName = docTitleInput.value?.value?.trim()
  if (newName && newName !== active.name) {
    await tableStore.renameTable(active.id, newName)
  }
}

function handleTitleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter') {
    finishTitleEdit()
  } else if (e.key === 'Escape') {
    docTitleEditing.value = false
  }
}

function getCreatorInitial() {
  const name = tableStore.activeTable?.creatorName
  if (!name) return '?'
  return name.charAt(0).toUpperCase()
}

defineExpose({ syncDocumentContent })
</script>

<template>
  <div class="flex-1 flex flex-col h-full overflow-hidden" style="background: var(--zq-bg-primary);">

    <!-- ===================== CREATING FROM TEMPLATE ===================== -->
    <div
      v-if="tableStore.creatingFromTemplate"
      v-loading="true"
      :element-loading-text="t('template.creating')"
      class="flex-1 flex items-center justify-center"
    />

    <!-- ===================== TABLE MODE ===================== -->
    <template v-else-if="!isDocument && tableStore.activeTable">
      <!-- Table Header -->
      <div class="flex items-center gap-2 px-4 pt-3 pb-1">
        <button
          class="doc-topbar__toc-btn"
          :title="t('sidebar.toggle')"
          @click="emit('toggle-sidebar')"
        >
          <PanelLeft class="w-4 h-4" :class="{ 'is-flipped': !props.sidebarOpen }" />
        </button>
        <Grid class="w-5 h-5 flex-shrink-0" style="color: var(--zq-text-secondary);" />
        <h2 class="text-base font-semibold" style="color: var(--zq-text-primary);">{{ tableStore.activeTable.name }}</h2>
        <div class="flex-1" />
        <div class="flex items-center">
          <button
            v-if="tableStore.isOwnerOrManager"
            class="share-btn"
            @click="showPermission = true"
          >
            <Share2 class="share-icon" />
            {{ t('permission.title') }}
          </button>
          <template v-if="showHeader">
            <ThemeToggle class="mr-1 mt-[2px]" />
            <LanguageToggle class="mr-1" />
            <UserDropdown
              :avatar="avatar"
              :menus="[]"
              :text="userStore.userInfo?.realName"
              :description="userStore.userInfo?.email || userStore.userInfo?.username || ''"
              tag-text="Pro"
              @logout="handleLogout"
            />
          </template>
        </div>
      </div>

      <ViewTabs />
      <TableToolbar v-if="currentViewType !== ViewType.Form && currentViewType !== ViewType.Calendar && currentViewType !== ViewType.Gantt" />

      <div v-loading="tableStore.loading && !currentViewType" class="flex-1 overflow-hidden">
        <TableGrid v-if="currentViewType === ViewType.Grid" />
        <KanbanView v-else-if="currentViewType === ViewType.Kanban" />
        <GalleryView v-else-if="currentViewType === ViewType.Gallery" />
        <FormView v-else-if="currentViewType === ViewType.Form" />
        <CalendarView v-else-if="currentViewType === ViewType.Calendar" />
        <GanttView v-else-if="currentViewType === ViewType.Gantt" />
        <div v-else-if="!tableStore.loading" class="flex items-center justify-center h-full" style="color: var(--zq-text-secondary);">
          {{ t('common.noData') }}
        </div>
      </div>
    </template>

    <!-- ===================== DOCUMENT MODE ===================== -->
    <template v-else-if="isDocument && tableStore.activeTable">
      <!-- Document Top Bar -->
      <div class="doc-topbar">
        <div class="doc-topbar__left">
          <button
            class="doc-topbar__toc-btn"
            :title="t('sidebar.toggle')"
            @click="emit('toggle-sidebar')"
          >
            <PanelLeft class="w-4 h-4" :class="{ 'is-flipped': !props.sidebarOpen }" />
          </button>
          <button
            v-if="hasToc"
            class="doc-topbar__toc-btn"
            :class="{ 'is-active': tocOpen }"
            :title="t('document.toc')"
            @click="tocOpen = !tocOpen"
          >
            <ListTree class="w-4 h-4" />
          </button>
          <FileText class="w-4 h-4" style="color: var(--zq-text-tertiary);" />
          <span class="doc-topbar__title">{{ tableStore.activeTable.name }}</span>
          <span
            v-if="tableStore.documentEdited"
            class="doc-topbar__status"
          >
            {{ tableStore.documentSaving ? t('document.saving') : t('document.autoSaved') }}
          </span>
        </div>
        <div class="doc-topbar__right">
          <ElDropdown
            trigger="click"
            placement="bottom-start"
            popper-class="doc-topbar-more-dropdown"
            @command="handleDocMenuCommand"
          >
            <button
              type="button"
              class="doc-topbar__menu-trigger"
              :title="t('document.moreActions')"
            >
              <MoreVertical class="doc-topbar__menu-trigger-icon" />
            </button>
            <template #dropdown>
              <ElDropdownMenu>
                <ElDropdownItem command="newSubPage">
                  <span class="doc-menu-item">
                    <FilePlus2 class="doc-menu-item__icon" />
                    {{ t('sidebar.newSubPage') }}
                  </span>
                </ElDropdownItem>
                <ElDropdownItem command="versionHistory">
                  <span class="doc-menu-item" :class="{ 'doc-menu-item--active': versionPanelOpen }">
                    <History class="doc-menu-item__icon" />
                    {{ t('version.title') }}
                  </span>
                </ElDropdownItem>
                <ElDropdownItem command="saveTemplate">
                  <span class="doc-menu-item">
                    <LayoutTemplate class="doc-menu-item__icon" />
                    {{ t('template.saveAsTemplate') }}
                  </span>
                </ElDropdownItem>
                <ElDropdownItem divided command="exportMarkdown" :disabled="exporting">
                  <span class="doc-menu-item">
                    <Download class="doc-menu-item__icon" />
                    {{ t('document.exportMarkdown') }}
                  </span>
                </ElDropdownItem>
                <ElDropdownItem command="exportPdf" :disabled="exporting">
                  <span class="doc-menu-item">
                    <Download class="doc-menu-item__icon" />
                    {{ t('document.exportPdf') }}
                  </span>
                </ElDropdownItem>
                <ElDropdownItem command="exportWord" :disabled="exporting">
                  <span class="doc-menu-item">
                    <Download class="doc-menu-item__icon" />
                    {{ t('document.exportWord') }}
                  </span>
                </ElDropdownItem>
              </ElDropdownMenu>
            </template>
          </ElDropdown>
          <button
            v-if="tableStore.isOwnerOrManager"
            type="button"
            class="share-btn"
            @click="showPermission = true"
          >
            <Share2 class="share-icon" />
            {{ t('permission.title') }}
          </button>
          <template v-if="showHeader">
            <ThemeToggle class="mr-1 mt-[2px]" />
            <LanguageToggle class="mr-1" />
            <UserDropdown
              :avatar="avatar"
              :menus="[]"
              :text="userStore.userInfo?.realName"
              :description="userStore.userInfo?.email || userStore.userInfo?.username || ''"
              tag-text="Pro"
              @logout="handleLogout"
            />
          </template>
        </div>
      </div>

      <!-- Document layout: TOC + Content + Version Panel -->
      <div class="doc-layout">
        <!-- TOC Panel -->
        <transition name="toc-slide">
          <aside v-if="tocOpen && hasToc" class="doc-toc">
            <div class="doc-toc__header">
              <span class="doc-toc__label">{{ t('document.toc') }}</span>
              <button class="doc-toc__close" @click="tocOpen = false">
                <PanelLeft class="w-3.5 h-3.5" />
              </button>
            </div>
            <nav class="doc-toc__nav">
              <button
                v-for="item in tocItems"
                :key="item.id"
                class="doc-toc__item"
                :class="{
                  'is-active': activeTocId === item.id,
                  [`doc-toc__item--h${item.level}`]: true,
                }"
                @click="scrollToHeading(item)"
              >
                {{ item.text }}
              </button>
            </nav>
          </aside>
        </transition>

        <!-- Document Content Area -->
        <div ref="docBodyRef" class="doc-body" @scroll="handleDocBodyScroll">
          <div class="doc-container">
            <!-- Document Title -->
            <div class="doc-title-area">
              <input
                v-if="docTitleEditing"
                ref="docTitleInput"
                class="doc-title-input"
                :value="tableStore.activeTable.name"
                :placeholder="t('document.titlePlaceholder')"
                @blur="finishTitleEdit"
                @keydown="handleTitleKeydown"
              />
              <h1
                v-else
                class="doc-title"
                @click="startTitleEdit"
              >
                {{ tableStore.activeTable.name || t('document.titlePlaceholder') }}
              </h1>
            </div>

            <!-- Document Metadata -->
            <div class="doc-meta">
              <div class="doc-meta__avatar">
                <img
                  v-if="creatorAvatarUrl"
                  :src="creatorAvatarUrl"
                  :alt="tableStore.activeTable.creatorName"
                  class="doc-meta__avatar-img"
                />
                <span v-else class="doc-meta__avatar-fallback">
                  {{ getCreatorInitial() }}
                </span>
              </div>
              <span class="doc-meta__name">{{ tableStore.activeTable.creatorName || t('document.unknownUser') }}</span>
              <span v-if="formattedUpdateTime" class="doc-meta__separator">|</span>
              <span v-if="formattedUpdateTime" class="doc-meta__time">
                <Clock class="w-3.5 h-3.5 mr-0.5" />
                {{ formattedUpdateTime }}
              </span>
            </div>

            <!-- Divider -->
            <div class="doc-divider" />

            <!-- Editor -->
            <ZqEditor
              ref="docEditorRef"
              :key="tableStore.activeTable.id"
              :model-value="documentContent"
              mode="full"
              :placeholder="t('document.placeholder')"
              @change="handleDocumentChange"
            />
          </div>
        </div>

        <!-- Version History Panel -->
        <VersionHistoryPanel
          :table-id="tableStore.activeTable?.id ?? ''"
          :visible="versionPanelOpen"
          @close="versionPanelOpen = false"
          @preview="handleVersionPreview"
          @restored="handleVersionRestored"
        />
      </div>
    </template>

    <!-- Loading / Empty -->
    <div
      v-else-if="!tableStore.activeTable && !tableStore.loading"
      class="flex-1 flex items-center justify-center"
      style="color: var(--zq-text-secondary);"
    >
      {{ t('common.noData') }}
    </div>

    <PermissionDialog v-model="showPermission" />

    <!-- Version Preview Dialog -->
    <VersionPreviewDialog
      v-model="versionPreviewVisible"
      :version-id="previewVersionId"
      :table-id="tableStore.activeTable?.id ?? ''"
      @restored="handleVersionRestored"
    />

    <!-- Save As Template Dialog -->
    <SaveAsTemplateDialog
      v-model="saveAsTemplateVisible"
      :document-id="tableStore.activeTable?.id ?? ''"
      :document-name="tableStore.activeTable?.name ?? ''"
    />
  </div>
</template>

<style scoped>
/* ==================== Shared ==================== */
.share-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-right: 8px;
  padding: 6px 14px;
  font-size: 13px;
  color: var(--el-color-primary);
  background: var(--el-color-primary-light-9);
  border: 1px solid var(--el-color-primary-light-5);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
}

.share-btn:hover {
  background: var(--el-color-primary-light-7);
}

.share-icon {
  width: 14px;
  height: 14px;
}

/* ==================== Document Top Bar ==================== */
.doc-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
}

.doc-topbar__left {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.doc-topbar__toc-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--zq-text-tertiary);
  cursor: pointer;
  transition: all 0.15s;
}

.doc-topbar__toc-btn:hover {
  background: var(--el-fill-color-light);
  color: var(--zq-text-secondary);
}

.doc-topbar__toc-btn .is-flipped {
  transform: rotate(180deg);
}

.doc-topbar__toc-btn.is-active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
}

.doc-topbar__title {
  font-size: 13px;
  color: var(--zq-text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 300px;
}

.doc-topbar__status {
  font-size: 12px;
  color: var(--zq-text-placeholder);
  white-space: nowrap;
}

.doc-topbar__right {
  display: flex;
  align-items: center;
  flex-shrink: 0;
}

.doc-topbar__menu-trigger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  margin-right: 8px;
  padding: 0;
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  background: var(--zq-bg-primary);
  color: var(--zq-text-secondary);
  cursor: pointer;
  transition:
    color 0.15s,
    border-color 0.15s,
    background-color 0.15s;
}

.doc-topbar__menu-trigger:hover {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary-light-5);
  background: var(--el-color-primary-light-9);
}

.doc-topbar__menu-trigger-icon {
  width: 18px;
  height: 18px;
}

/* ==================== Document Layout ==================== */
.doc-layout {
  display: flex;
  flex: 1;
  overflow: hidden;
}

/* ==================== TOC Panel ==================== */
.doc-toc {
  width: 220px;
  min-width: 220px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--zq-bg-primary);
}

.doc-toc__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px 8px;
  flex-shrink: 0;
}

.doc-toc__label {
  font-size: 12px;
  font-weight: 600;
  color: var(--zq-text-tertiary);
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.doc-toc__close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--zq-text-tertiary);
  cursor: pointer;
  transition: all 0.15s;
}

.doc-toc__close:hover {
  background: var(--el-fill-color-light);
  color: var(--zq-text-secondary);
}

.doc-toc__nav {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 12px;
}

.doc-toc__item {
  display: block;
  width: 100%;
  text-align: left;
  padding: 5px 8px;
  margin: 1px 0;
  font-size: 13px;
  line-height: 1.4;
  color: var(--zq-text-secondary);
  border: none;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.doc-toc__item:hover {
  background: var(--el-fill-color-light);
  color: var(--zq-text-primary);
}

.doc-toc__item.is-active {
  background: var(--el-color-primary-light-9);
  color: var(--el-color-primary);
  font-weight: 500;
}

.doc-toc__item--h1 { padding-left: 8px; font-weight: 500; }
.doc-toc__item--h2 { padding-left: 20px; }
.doc-toc__item--h3 { padding-left: 32px; font-size: 12px; }
.doc-toc__item--h4 { padding-left: 44px; font-size: 12px; }
.doc-toc__item--h5 { padding-left: 56px; font-size: 11px; }
.doc-toc__item--h6 { padding-left: 68px; font-size: 11px; }

/* TOC transition */
.toc-slide-enter-active,
.toc-slide-leave-active {
  transition: all 0.25s ease;
  overflow: hidden;
}

.toc-slide-enter-from,
.toc-slide-leave-to {
  width: 0;
  min-width: 0;
  opacity: 0;
}

/* ==================== Document Body ==================== */
.doc-body {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
}

.doc-container {
  max-width: 900px;
  width: 100%;
  margin: 0 auto;
  padding: 22px 22px 0;
}

/* ==================== Document Title ==================== */
.doc-title-area { margin-bottom: 16px; }

.doc-title {
  font-size: 36px;
  font-weight: 700;
  line-height: 1.3;
  color: var(--zq-text-primary);
  cursor: text;
  margin: 0;
  padding: 0 28px;
  word-break: break-word;
}

.doc-title-input {
  display: block;
  width: 100%;
  font-size: 36px;
  font-weight: 700;
  line-height: 1.3;
  color: var(--zq-text-primary);
  background: transparent;
  border: none;
  outline: none;
  padding: 0 28px;
  margin: 0;
  font-family: inherit;
}

/* ==================== Document Metadata ==================== */
.doc-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
  padding: 0 28px;
}

.doc-meta__avatar {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  overflow: hidden;
  flex-shrink: 0;
}

.doc-meta__avatar-img { width: 100%; height: 100%; object-fit: cover; }

.doc-meta__avatar-fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  height: 100%;
  font-size: 12px;
  font-weight: 600;
  color: #fff;
  background: var(--el-color-primary);
  border-radius: 50%;
}

.doc-meta__name { font-size: 13px; font-weight: 500; color: var(--zq-text-secondary); }
.doc-meta__separator { color: var(--el-border-color); font-size: 13px; }
.doc-meta__time { display: flex; align-items: center; font-size: 13px; color: var(--zq-text-tertiary); }

/* ==================== Document Divider ==================== */
.doc-divider { margin-bottom: 16px; }
</style>

<style>
.doc-topbar-more-dropdown.el-popper {
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  background-color: var(--el-bg-color-overlay);
  box-shadow: var(--el-box-shadow-light);
  padding: 0;
}

.doc-topbar-more-dropdown .el-dropdown-menu {
  margin: 0;
  padding: 4px;
  min-width: 208px;
  border: none;
  background-color: transparent;
  box-shadow: none;
}

.doc-topbar-more-dropdown .el-dropdown-menu__item {
  margin: 0;
  padding: 0;
  height: auto;
  min-height: 0;
  line-height: 1.4;
  font-size: 13px;
  color: var(--el-text-color-primary);
}

.doc-topbar-more-dropdown .el-dropdown-menu__item:not(.is-disabled):hover,
.doc-topbar-more-dropdown .el-dropdown-menu__item:not(.is-disabled):focus {
  background-color: var(--el-fill-color-light);
  color: var(--el-text-color-primary);
}

.doc-topbar-more-dropdown .el-dropdown-menu__item.is-disabled {
  cursor: not-allowed;
  opacity: 0.55;
}

.doc-topbar-more-dropdown .doc-menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  box-sizing: border-box;
  padding: 8px 12px;
  white-space: nowrap;
}

.doc-topbar-more-dropdown .doc-menu-item__icon {
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  color: var(--el-text-color-secondary);
}

.doc-topbar-more-dropdown .el-dropdown-menu__item:not(.is-disabled):hover .doc-menu-item__icon {
  color: var(--el-color-primary);
}

.doc-topbar-more-dropdown .doc-menu-item--active,
.doc-topbar-more-dropdown .doc-menu-item--active .doc-menu-item__icon {
  color: var(--el-color-primary);
}
</style>
