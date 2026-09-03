<script setup lang="ts">
import { ref, computed, nextTick, watch, onBeforeUnmount } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useWikiStore } from '#/store/wiki'
import { SmartItemType, type Table } from '#/types/zq-smart-table/table'
import { useI18n } from '@vben/locales'
import { useRouter, useRoute } from 'vue-router'
import { getFileUrl } from '#/composables/useFileUrl'
import {
  Grid,
  FileText,
  Search,
  ChevronDown,
  ChevronRight,
  Plus,
  Ellipsis,
  Pencil,
  Trash2,
  ChevronsLeft,
  FilePlus2,
  BookOpen,
} from '@vben/icons'
import { ElMessageBox } from 'element-plus'
import TemplateDialog from './TemplateDialog.vue'
import TemplateSelectDialog from '../document/TemplateSelectDialog.vue'
import type { TableTemplate } from '../templates/table-templates'
import type { DocumentTemplate } from '../templates/document-templates'

type TreeNode = Table & { children: TreeNode[] }
interface FlatNode {
  id: string
  name: string
  type: SmartItemType
  depth: number
  hasChildren: boolean
  parentId: string | null | undefined
}

const { t } = useI18n()
const tableStore = useTableStore()
const wikiStore = useWikiStore()
const router = useRouter()
const route = useRoute()

const isWikiMode = computed(() => route.path.startsWith('/wiki/'))

const wikiSpaceAvatarUrl = ref('')
const currentWikiSpace = computed(() => {
  if (!isWikiMode.value) return null
  const spaceId = route.params.spaceId as string
  return wikiStore.spaces.find((s) => s.id === spaceId) ?? null
})

watch(isWikiMode, async (val) => {
  if (val && wikiStore.spaces.length === 0) {
    await wikiStore.loadSpaces()
  }
}, { immediate: true })

watch(() => currentWikiSpace.value?.avatar, async (avatarId) => {
  wikiSpaceAvatarUrl.value = avatarId ? await getFileUrl(avatarId) : ''
}, { immediate: true })

const SIDEBAR_DEFAULT = 256
const SIDEBAR_MIN = 200
const SIDEBAR_MAX = 480

const sidebarWidth = ref(SIDEBAR_DEFAULT)
const isResizing = ref(false)
const searchText = ref('')

function onResizeStart(e: MouseEvent) {
  e.preventDefault()
  isResizing.value = true
  const startX = e.clientX
  const startW = sidebarWidth.value

  function onMouseMove(ev: MouseEvent) {
    const delta = ev.clientX - startX
    sidebarWidth.value = Math.min(SIDEBAR_MAX, Math.max(SIDEBAR_MIN, startW + delta))
  }

  function onMouseUp() {
    isResizing.value = false
    document.removeEventListener('mousemove', onMouseMove)
    document.removeEventListener('mouseup', onMouseUp)
    document.body.style.cursor = ''
    document.body.style.userSelect = ''
  }

  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}

function onResizeDblClick() {
  sidebarWidth.value = SIDEBAR_DEFAULT
}

onBeforeUnmount(() => {
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
})

const renamingId = ref<string | null>(null)
const renameValue = ref('')
const renameInputEl = ref<HTMLInputElement | null>(null)
function setRenameRef(el: any) {
  renameInputEl.value = el as HTMLInputElement
}

const showTemplateDialog = ref(false)

const expandedIds = ref<Set<string>>(new Set())
function toggleExpand(id: string) {
  const s = new Set(expandedIds.value)
  if (s.has(id)) {
    s.delete(id)
  } else {
    s.add(id)
  }
  expandedIds.value = s
}

const routePrefix = computed(() => {
  if (isWikiMode.value) {
    const spaceId = route.params.spaceId as string
    return `/wiki/${spaceId}`
  }
  return '/zq-smart-table'
})
const isTablePage = computed(() => route.path.startsWith('/zq-smart-table/') || isWikiMode.value)
const activeRouteTableId = computed(() => route.params.tableId as string | undefined)

function filterTree(nodes: TreeNode[], q: string): TreeNode[] {
  if (!q) return nodes
  const result: TreeNode[] = []
  for (const node of nodes) {
    const childMatch = filterTree(node.children, q)
    if (node.name.toLowerCase().includes(q) || childMatch.length > 0) {
      result.push({ ...node, children: childMatch })
    }
  }
  return result
}

function flattenTree(nodes: TreeNode[], depth: number, expanded: Set<string>): FlatNode[] {
  const result: FlatNode[] = []
  for (const node of nodes) {
    const hasChildren = node.children && node.children.length > 0
    result.push({
      id: node.id,
      name: node.name,
      type: node.type,
      depth,
      hasChildren,
      parentId: node.parentId,
    })
    if (hasChildren && expanded.has(node.id)) {
      result.push(...flattenTree(node.children, depth + 1, expanded))
    }
  }
  return result
}

const flatList = computed(() => {
  const q = searchText.value.trim().toLowerCase()
  const tree = filterTree(tableStore.tableTree as TreeNode[], q)
  if (q) {
    // When searching, show all matching nodes expanded
    return flattenTree(tree, 0, new Set(collectAllIds(tree)))
  }
  return flattenTree(tree, 0, expandedIds.value)
})

function collectAllIds(nodes: TreeNode[]): string[] {
  const ids: string[] = []
  for (const n of nodes) {
    ids.push(n.id)
    if (n.children) ids.push(...collectAllIds(n.children))
  }
  return ids
}

const hasSearchResults = computed(() => flatList.value.length > 0)

watch(() => tableStore.tableTree, (tree) => {
  if (expandedIds.value.size === 0 && tree.length > 0) {
    const ids = new Set<string>()
    function walk(nodes: TreeNode[]) {
      for (const n of nodes) {
        if (n.children && n.children.length > 0) {
          ids.add(n.id)
          walk(n.children as TreeNode[])
        }
      }
    }
    walk(tree as TreeNode[])
    expandedIds.value = ids
  }
}, { immediate: true })

// Drag state
const dragId = ref<string | null>(null)
const dropTargetId = ref<string | null>(null)
const dropPosition = ref<'inside' | 'before' | 'after' | null>(null)

function onDragStart(e: DragEvent, id: string) {
  dragId.value = id
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', id)
  }
}

function onDragOver(e: DragEvent, id: string) {
  e.preventDefault()
  if (dragId.value === id) return

  dropTargetId.value = id
  const rect = (e.currentTarget as HTMLElement).getBoundingClientRect()
  const y = e.clientY - rect.top
  const h = rect.height

  if (y < h * 0.25) {
    dropPosition.value = 'before'
  } else if (y > h * 0.75) {
    dropPosition.value = 'after'
  } else {
    dropPosition.value = 'inside'
  }
}

function onDragLeave() {
  dropTargetId.value = null
  dropPosition.value = null
}

function onDrop(e: DragEvent) {
  e.preventDefault()
  if (!dragId.value || !dropTargetId.value || dragId.value === dropTargetId.value) {
    resetDrag()
    return
  }

  const targetItem = tableStore.tables.find(t => t.id === dropTargetId.value)
  if (!targetItem) { resetDrag(); return }

  const draggedId = dragId.value

  if (dropPosition.value === 'inside') {
    const children = tableStore.tables.filter(
      (t) => (t.parentId ?? null) === dropTargetId.value && t.id !== draggedId,
    )
    const lastChild = children.length > 0 ? children[children.length - 1] : null
    tableStore.moveTable(draggedId, dropTargetId.value, lastChild?.id ?? null)
    expandedIds.value = new Set([...expandedIds.value, dropTargetId.value])
  } else {
    const newParentId = targetItem.parentId ?? null
    const siblings = tableStore.tables.filter(
      (t) => (t.parentId ?? null) === newParentId && t.id !== draggedId,
    )
    const targetIdx = siblings.findIndex((s) => s.id === dropTargetId.value)

    let afterId: string | null = null
    if (dropPosition.value === 'before') {
      afterId = targetIdx > 0 ? (siblings[targetIdx - 1]?.id ?? null) : null
    } else {
      afterId = dropTargetId.value
    }
    tableStore.moveTable(draggedId, newParentId, afterId)
  }
  resetDrag()
}

function resetDrag() {
  dragId.value = null
  dropTargetId.value = null
  dropPosition.value = null
}

function getItemDropClass(nodeId: string) {
  if (dropTargetId.value !== nodeId) return ''
  if (dropPosition.value === 'inside') return 'drop-inside'
  if (dropPosition.value === 'before') return 'drop-before'
  if (dropPosition.value === 'after') return 'drop-after'
  return ''
}

// Actions
const showDocTemplateDialog = ref(false)

async function handleAddDocument() {
  const name = t('document.untitled')
  const newId = await tableStore.addDocument(name)
  if (newId) {
    await tableStore.loadTableFull(newId)
    router.push(`${routePrefix.value}/${newId}`)
  }
}

async function handleSelectDocTemplate(template: DocumentTemplate) {
  const name = template.name || t('document.untitled')
  const newId = await tableStore.addDocumentFromTemplate(name, template.content)
  if (newId) {
    await tableStore.loadTableFull(newId)
    router.push(`${routePrefix.value}/${newId}`)
  }
}

async function handleBlankDocFromDialog() {
  await handleAddDocument()
}

async function handleAddSubPage(parentId: string) {
  const name = t('document.untitled')
  const newId = await tableStore.addSubPage(parentId, name)
  if (newId) {
    expandedIds.value = new Set([...expandedIds.value, parentId])
    await tableStore.loadTableFull(newId)
    router.push(`${routePrefix.value}/${newId}`)
  }
}

async function handleSelectTemplate(template: TableTemplate) {
  const newId = await tableStore.addTableFromTemplate(template)
  if (newId) {
    tableStore.creatingFromTemplate = true
    try {
      await tableStore.loadTableFull(newId)
    } finally {
      tableStore.creatingFromTemplate = false
    }
    router.push(`${routePrefix.value}/${newId}`)
  }
}

function handleSelectTable(tableId: string) {
  if (renamingId.value === tableId) return
  tableStore.activeTableId = tableId
  router.push(`${routePrefix.value}/${tableId}`)
}

function startRename(tableId: string, currentName: string) {
  renamingId.value = tableId
  renameValue.value = currentName
  nextTick(() => {
    renameInputEl.value?.focus()
    renameInputEl.value?.select()
  })
}

async function confirmRename(tableId: string) {
  if (renameValue.value.trim()) {
    const table = tableStore.tables.find((item) => item.id === tableId)
    if (table) {
      table.name = renameValue.value.trim()
      const { updateTableApi } = await import('#/api/smart-table')
      updateTableApi(tableId, { name: table.name }).catch(() => {})
    }
  }
  renamingId.value = null
}

function handleDeleteTable(tableId: string, tableName: string) {
  ElMessageBox.confirm(
    t('sidebar.deleteTableConfirm', { name: tableName }),
    t('sidebar.deleteTable'),
    {
      confirmButtonText: t('common.confirm'),
      cancelButtonText: t('common.cancel'),
      type: 'warning',
    },
  )
    .then(async () => {
      await tableStore.deleteTable(tableId)
      if (tableStore.tables.length > 0) {
        const firstId = tableStore.tables[0]!.id
        router.push(`${routePrefix.value}/${firstId}`)
      }
    })
    .catch(() => {})
}

function handleContextCommand(command: string, tableId: string, tableName: string) {
  if (command === 'rename') {
    startRename(tableId, tableName)
  } else if (command === 'delete') {
    handleDeleteTable(tableId, tableName)
  } else if (command === 'addSubPage') {
    handleAddSubPage(tableId)
  }
}

function getNodeIcon(type: SmartItemType) {
  return type === SmartItemType.Document ? FileText : Grid
}
</script>

<template>
  <div
    class="zq-sidebar"
    :class="{ 'is-resizing': isResizing }"
    :style="{ width: `${sidebarWidth}px` }"
  >
    <div class="zq-sidebar__inner" :style="{ width: `${sidebarWidth}px` }">
      <!-- Wiki back button -->
      <div v-if="isWikiMode" class="zq-sidebar__wiki-back">
        <button class="zq-sidebar__back-btn" @click="router.push('/wiki')">
          <ChevronsLeft class="w-4 h-4" />
          <span>{{ t('wiki.backToList') }}</span>
        </button>
      </div>

      <!-- Header -->
      <div class="zq-sidebar__header">
        <div class="zq-sidebar__brand">
          <template v-if="isWikiMode && currentWikiSpace">
            <img
              v-if="wikiSpaceAvatarUrl"
              :src="wikiSpaceAvatarUrl"
              :alt="currentWikiSpace.name"
              class="zq-sidebar__wiki-avatar"
            />
            <div v-else class="zq-sidebar__wiki-avatar-fallback">
              <BookOpen class="w-4 h-4" />
            </div>
            <span class="zq-sidebar__brand-title">{{ currentWikiSpace.name }}</span>
          </template>
          <template v-else>
            <div class="zq-sidebar__logo">ZQ</div>
            <span class="zq-sidebar__brand-title">{{ t('app.title') }}</span>
          </template>
        </div>
      </div>

      <!-- Search -->
      <div class="zq-sidebar__search">
        <Search class="zq-sidebar__search-icon" />
        <input
          v-model="searchText"
          class="zq-sidebar__search-input"
          :placeholder="t('sidebar.searchPlaceholder')"
        />
      </div>

      <!-- Tree content (flat rendering) -->
      <div class="zq-sidebar__content">
        <template v-if="flatList.length > 0">
          <div
            v-for="node in flatList"
            :key="node.id"
            class="zq-sidebar__item"
            :style="{ '--depth': node.depth }"
            :class="[
              {
                'is-active': activeRouteTableId === node.id && isTablePage,
                'is-dragging': dragId === node.id,
              },
              getItemDropClass(node.id),
            ]"
            draggable="true"
            @dragstart="onDragStart($event, node.id)"
            @dragover="onDragOver($event, node.id)"
            @dragleave="onDragLeave"
            @drop="onDrop($event)"
            @dragend="resetDrag"
            @click="handleSelectTable(node.id)"
          >
            <!-- <div class="zq-sidebar__drag-handle">
              <GripVertical class="w-3 h-3" />
            </div> -->

            <button
              v-if="node.hasChildren"
              class="zq-sidebar__expand-toggle"
              @click.stop="toggleExpand(node.id)"
            >
              <component
                :is="expandedIds.has(node.id) ? ChevronDown : ChevronRight"
                class="w-3.5 h-3.5"
              />
            </button>
            <span v-else class="zq-sidebar__expand-spacer" />

            <component :is="getNodeIcon(node.type)" class="zq-sidebar__item-icon" />

            <input
              v-if="renamingId === node.id"
              :ref="setRenameRef"
              v-model="renameValue"
              class="zq-sidebar__rename-input"
              @blur="confirmRename(node.id)"
              @keyup.enter="confirmRename(node.id)"
              @keyup.escape="renamingId = null"
              @click.stop
            />
            <span v-else class="zq-sidebar__item-name">{{ node.name }}</span>

            <el-dropdown
              v-if="renamingId !== node.id"
              trigger="click"
              class="zq-sidebar__item-actions"
              @command="(cmd: string) => handleContextCommand(cmd, node.id, node.name)"
            >
              <button class="zq-sidebar__more-btn" @click.stop>
                <Ellipsis class="w-3.5 h-3.5" />
              </button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="addSubPage">
                    <div class="flex items-center gap-2">
                      <FilePlus2 class="w-3.5 h-3.5" />
                      <span>{{ t('sidebar.newSubPage') }}</span>
                    </div>
                  </el-dropdown-item>
                  <el-dropdown-item command="rename">
                    <div class="flex items-center gap-2">
                      <Pencil class="w-3.5 h-3.5" />
                      <span>{{ t('common.rename') }}</span>
                    </div>
                  </el-dropdown-item>
                  <el-dropdown-item command="delete" divided>
                    <div class="flex items-center gap-2" style="color: var(--zq-danger-color)">
                      <Trash2 class="w-3.5 h-3.5" />
                      <span>{{ t('common.delete') }}</span>
                    </div>
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </template>

        <!-- No results -->
        <div v-if="searchText && !hasSearchResults" class="zq-sidebar__no-results">
          <Search class="w-8 h-8" style="color: var(--zq-text-placeholder)" />
          <span>{{ t('sidebar.noResults') }}</span>
        </div>

        <!-- Empty state -->
        <div v-if="!searchText && flatList.length === 0" class="zq-sidebar__empty">
          {{ t('sidebar.emptyTables') }}
        </div>
      </div>

      <!-- Bottom actions -->
      <div class="zq-sidebar__footer">
        <button class="zq-sidebar__footer-btn" @click="showTemplateDialog = true">
          <Plus class="w-4 h-4" />
          <span>{{ t('sidebar.newTable') }}</span>
        </button>
        <button class="zq-sidebar__footer-btn" @click="showDocTemplateDialog = true">
          <Plus class="w-4 h-4" />
          <span>{{ t('sidebar.newDocument') }}</span>
        </button>
        <button v-if="!isWikiMode" class="zq-sidebar__footer-btn" @click="router.push('/wiki')">
          <BookOpen class="w-4 h-4" />
          <span>{{ t('wiki.title') }}</span>
        </button>
      </div>
    </div>

    <!-- Resize handle -->
    <div
      class="zq-sidebar__resize-handle"
      @mousedown="onResizeStart"
      @dblclick="onResizeDblClick"
    />

    <TemplateDialog v-model="showTemplateDialog" @select="handleSelectTemplate" />
    <TemplateSelectDialog
      v-model="showDocTemplateDialog"
      @select="handleSelectDocTemplate"
      @blank="handleBlankDocFromDialog"
    />
  </div>
</template>

<style scoped>
.zq-sidebar {
  position: relative;
  flex-shrink: 0;
  transition: width 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: visible;
  z-index: 20;
}

.zq-sidebar.is-resizing {
  transition: none;
}

.zq-sidebar__inner {
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--zq-bg-sidebar);
  border-right: 1px solid var(--zq-border-color-light);
}

/* Resize handle */
.zq-sidebar__resize-handle {
  position: absolute;
  top: 0;
  right: -3px;
  width: 3px;
  height: 100%;
  cursor: col-resize;
  z-index: 30;
  transition: background-color 0.15s;
}

.zq-sidebar__resize-handle:hover,
.zq-sidebar.is-resizing .zq-sidebar__resize-handle {
  background-color: var(--zq-brand-color);
}

/* Wiki back */
.zq-sidebar__wiki-back {
  flex-shrink: 0;
  padding: 8px 8px 0;
}

.zq-sidebar__back-btn {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 6px 10px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--zq-text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s;
}

.zq-sidebar__back-btn:hover {
  background: var(--zq-bg-cell-hover);
  color: var(--zq-brand-color);
}

/* Wiki avatar */
.zq-sidebar__wiki-avatar {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  object-fit: cover;
  flex-shrink: 0;
}

.zq-sidebar__wiki-avatar-fallback {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--zq-brand-color-light);
  color: var(--zq-brand-color);
  flex-shrink: 0;
}

/* Header */
.zq-sidebar__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 12px 8px;
  flex-shrink: 0;
}

.zq-sidebar__brand {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.zq-sidebar__logo {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-weight: 700;
  font-size: 12px;
  background: var(--zq-brand-color);
  flex-shrink: 0;
}

.zq-sidebar__brand-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--zq-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* Search */
.zq-sidebar__search {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 4px 12px 8px;
  padding: 7px 10px;
  border-radius: 8px;
  background: var(--zq-bg-primary);
  border: 1px solid transparent;
  transition: all 0.15s;
}

.zq-sidebar__search:focus-within {
  border-color: var(--zq-brand-color);
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--zq-brand-color) 15%, transparent);
}

.zq-sidebar__search-icon {
  width: 14px;
  height: 14px;
  color: var(--zq-text-placeholder);
  flex-shrink: 0;
}

.zq-sidebar__search-input {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  font-size: 13px;
  color: var(--zq-text-primary);
  line-height: 1;
}

.zq-sidebar__search-input::placeholder {
  color: var(--zq-text-placeholder);
}

/* Scrollable content */
.zq-sidebar__content {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 4px 0 16px;
}

.zq-sidebar__content::-webkit-scrollbar {
  width: 4px;
}

.zq-sidebar__content::-webkit-scrollbar-thumb {
  background: var(--zq-border-color);
  border-radius: 4px;
}

.zq-sidebar__content::-webkit-scrollbar-thumb:hover {
  background: var(--zq-text-placeholder);
}

/* Tree items */
.zq-sidebar__item {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 5px 8px 5px calc(8px + var(--depth, 0) * 16px);
  margin: 1px 8px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  color: var(--zq-text-primary);
  transition: background-color 0.15s, color 0.15s;
  position: relative;
  user-select: none;
}

.zq-sidebar__item:hover {
  background: var(--zq-bg-cell-hover);
}

.zq-sidebar__item.is-active {
  background: var(--zq-brand-color-light);
  color: var(--zq-brand-color);
}

.zq-sidebar__item.is-active::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 0 2px 2px 0;
  background: var(--zq-brand-color);
}

.zq-sidebar__item.is-dragging {
  opacity: 0.4;
}

.zq-sidebar__item.drop-inside {
  background: color-mix(in srgb, var(--zq-brand-color) 12%, transparent);
  outline: 2px solid var(--zq-brand-color);
  outline-offset: -2px;
  border-radius: 6px;
}

.zq-sidebar__item.drop-before {
  box-shadow: inset 0 2px 0 0 var(--zq-brand-color);
}

.zq-sidebar__item.drop-after {
  box-shadow: inset 0 -2px 0 0 var(--zq-brand-color);
}

.zq-sidebar__drag-handle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  flex-shrink: 0;
  color: var(--zq-text-placeholder);
  opacity: 0;
  cursor: grab;
  transition: opacity 0.1s;
}

.zq-sidebar__item:hover .zq-sidebar__drag-handle {
  opacity: 1;
}

.zq-sidebar__expand-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--zq-text-placeholder);
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.15s;
}

.zq-sidebar__expand-toggle:hover {
  background: var(--zq-bg-cell-hover);
  color: var(--zq-text-secondary);
}

.zq-sidebar__expand-spacer {
  width: 18px;
  flex-shrink: 0;
}

.zq-sidebar__item-icon {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
  opacity: 0.7;
}

.zq-sidebar__item.is-active .zq-sidebar__item-icon {
  opacity: 1;
}

.zq-sidebar__item-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.4;
}

.zq-sidebar__rename-input {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  line-height: 1.4;
  padding: 1px 6px;
  border-radius: 4px;
  border: 1px solid var(--zq-brand-color);
  outline: none;
  background: var(--zq-bg-primary);
  color: var(--zq-text-primary);
}

.zq-sidebar__item-actions {
  flex-shrink: 0;
  margin-left: auto;
}

.zq-sidebar__more-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 24px;
  border-radius: 4px;
  border: none;
  background: transparent;
  color: var(--zq-text-placeholder);
  cursor: pointer;
  opacity: 0;
  transition: all 0.15s;
  flex-shrink: 0;
}

.zq-sidebar__item:hover .zq-sidebar__more-btn {
  opacity: 1;
}

.zq-sidebar__more-btn:hover {
  background: var(--zq-bg-secondary);
  color: var(--zq-text-secondary);
}

/* Empty & No Results */
.zq-sidebar__empty {
  padding: 24px 16px;
  font-size: 13px;
  color: var(--zq-text-placeholder);
  text-align: center;
}

.zq-sidebar__no-results {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 32px 16px;
  font-size: 13px;
  color: var(--zq-text-placeholder);
}

/* Footer */
.zq-sidebar__footer {
  flex-shrink: 0;
  border-top: 1px solid var(--zq-border-color-light);
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.zq-sidebar__footer-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 7px 12px;
  border-radius: 6px;
  border: none;
  background: transparent;
  color: var(--zq-text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s;
}

.zq-sidebar__footer-btn:hover {
  background: var(--zq-bg-cell-hover);
  color: var(--zq-text-primary);
}

</style>
