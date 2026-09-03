<script setup lang="ts">
import { ref, nextTick, onMounted, onUnmounted } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { ViewType } from '#/types/zq-smart-table/table'
import { ElMessageBox } from 'element-plus'
import {
  Plus,
  Grid,
  LayoutGrid,
  Image,
  ClipboardPen,
  Calendar,
  BarChart2,
  Pencil,
  Copy,
  Trash2,
} from '@vben/icons'
import type { Component } from 'vue'

const { t } = useI18n()
const tableStore = useTableStore()

function uid(): string {
  return Date.now().toString(36) + Math.random().toString(36).slice(2, 8)
}

const viewIconMap: Record<ViewType, Component> = {
  [ViewType.Grid]: Grid,
  [ViewType.Kanban]: LayoutGrid,
  [ViewType.Gallery]: Image,
  [ViewType.Form]: ClipboardPen,
  [ViewType.Calendar]: Calendar,
  [ViewType.Gantt]: BarChart2,
}

const viewCtxVisible = ref(false)
const viewCtxPos = ref({ x: 0, y: 0 })
const viewCtxId = ref<string | null>(null)

const renamingViewId = ref<string | null>(null)
const renamingViewValue = ref('')
const renameInputRef = ref<HTMLInputElement | null>(null)

const showAddMenu = ref(false)
const addMenuPos = ref({ x: 0, y: 0 })
const addBtnRef = ref<HTMLElement | null>(null)

function handleViewContextMenu(e: MouseEvent, viewId: string) {
  e.preventDefault()
  e.stopPropagation()
  viewCtxId.value = viewId
  viewCtxPos.value = { x: e.clientX, y: e.clientY }
  viewCtxVisible.value = true
}

function handleViewCtxCmd(cmd: string) {
  const vid = viewCtxId.value
  viewCtxVisible.value = false
  if (!vid) return
  const table = tableStore.activeTable
  if (!table) return
  const view = table.views.find((v) => v.id === vid)
  if (!view) return

  switch (cmd) {
    case 'rename':
      renamingViewId.value = vid
      renamingViewValue.value = view.name
      nextTick(() => renameInputRef.value?.focus())
      break
    case 'duplicate':
      tableStore.duplicateView(vid)
      break
    case 'delete':
      if (table.views.length <= 1) return
      ElMessageBox.confirm(
        t('view.deleteViewConfirm', { name: view.name }),
        {
          type: 'warning',
          confirmButtonText: t('common.confirm'),
          cancelButtonText: t('common.cancel'),
        },
      )
        .then(() => tableStore.deleteView(vid))
        .catch(() => {})
      break
  }
}

function confirmViewRename() {
  if (renamingViewId.value && renamingViewValue.value.trim()) {
    tableStore.renameView(renamingViewId.value, renamingViewValue.value.trim())
  }
  renamingViewId.value = null
  renamingViewValue.value = ''
}

function handleClickOutsideViewCtx(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (viewCtxVisible.value && !target.closest('.zq-view-context-menu')) {
    viewCtxVisible.value = false
  }
  if (showAddMenu.value && !target.closest('.add-view-menu') && !target.closest('.add-view-trigger')) {
    showAddMenu.value = false
  }
}

onMounted(() =>
  document.addEventListener('mousedown', handleClickOutsideViewCtx, true),
)
onUnmounted(() =>
  document.removeEventListener('mousedown', handleClickOutsideViewCtx, true),
)

const addViewOptions: Array<{ type: ViewType; icon: Component; labelKey: string }> = [
  { type: ViewType.Grid, icon: Grid, labelKey: 'view.grid' },
  { type: ViewType.Kanban, icon: LayoutGrid, labelKey: 'view.kanban' },
  { type: ViewType.Gallery, icon: Image, labelKey: 'view.gallery' },
  { type: ViewType.Form, icon: ClipboardPen, labelKey: 'view.form' },
  { type: ViewType.Calendar, icon: Calendar, labelKey: 'view.calendar' },
  { type: ViewType.Gantt, icon: BarChart2, labelKey: 'view.gantt' },
]

function toggleAddMenu() {
  if (showAddMenu.value) {
    showAddMenu.value = false
    return
  }
  if (addBtnRef.value) {
    const rect = addBtnRef.value.getBoundingClientRect()
    addMenuPos.value = { x: rect.left, y: rect.bottom + 4 }
  }
  showAddMenu.value = true
}

function addView(type: ViewType) {
  showAddMenu.value = false
  const table = tableStore.activeTable
  if (!table) return
  const nameMap: Record<ViewType, string> = {
    [ViewType.Grid]: t('view.grid'),
    [ViewType.Kanban]: t('view.kanban'),
    [ViewType.Gallery]: t('view.gallery'),
    [ViewType.Form]: t('view.form'),
    [ViewType.Calendar]: t('view.calendar'),
    [ViewType.Gantt]: t('view.gantt'),
  }
  const view: any = {
    id: uid(),
    name: nameMap[type],
    type,
    filters: [],
    sorts: [],
    groups: [],
    visibleFieldIds: table.fields.map((f) => f.id),
  }
  if (type === ViewType.Kanban) {
    const selectField = table.fields.find((f) => f.type === 'singleSelect')
    view.kanbanFieldId = selectField?.id
  }
  if (type === ViewType.Gantt) {
    const dateFields = table.fields.filter((f) => f.type === 'date')
    view.ganttStartFieldId = dateFields[0]?.id
    view.ganttEndFieldId = dateFields[1]?.id ?? dateFields[0]?.id
  }
  tableStore.addView(view)
}
</script>

<template>
  <div v-if="tableStore.activeTable" class="chrome-tabs-bar">
    <div class="chrome-tabs-scroll">
      <div
        v-for="(view, idx) in tableStore.activeTable.views"
        :key="view.id"
        class="chrome-tab"
        :class="{ active: tableStore.activeTable.activeViewId === view.id }"
        @click="tableStore.setActiveView(view.id)"
        @contextmenu="handleViewContextMenu($event, view.id)"
      >
        <component :is="viewIconMap[view.type]" class="tab-icon" />
        <template v-if="renamingViewId === view.id">
          <input
            ref="renameInputRef"
            v-model="renamingViewValue"
            class="rename-input"
            @blur="confirmViewRename"
            @keyup.enter="confirmViewRename"
            @keyup.escape="renamingViewId = null"
            @click.stop
          />
        </template>
        <span v-else class="tab-label">{{ view.name }}</span>
      </div>

      <!-- 添加按钮 -->
      <div
        ref="addBtnRef"
        class="chrome-tab-add"
        @click="toggleAddMenu"
      >
        <Plus class="add-icon" />
      </div>
    </div>

    <!-- 添加视图菜单 -->
    <Teleport to="body">
      <div
        v-if="showAddMenu"
        class="add-view-menu"
        :style="{
          position: 'fixed',
          left: addMenuPos.x + 'px',
          top: addMenuPos.y + 'px',
        }"
      >
        <div
          v-for="opt in addViewOptions"
          :key="opt.type"
          class="add-menu-item"
          @click="addView(opt.type)"
        >
          <component :is="opt.icon" class="menu-item-icon" />
          <span>{{ t(opt.labelKey) }}</span>
        </div>
      </div>
    </Teleport>
  </div>

  <!-- 视图右键菜单 -->
  <Teleport to="body">
    <div
      v-if="viewCtxVisible && viewCtxId"
      class="zq-view-context-menu"
      :style="{ left: viewCtxPos.x + 'px', top: viewCtxPos.y + 'px' }"
    >
      <div class="ctx-item" @click="handleViewCtxCmd('rename')">
        <Pencil class="ctx-icon" />
        <span>{{ t('view.renameView') }}</span>
      </div>
      <div class="ctx-item" @click="handleViewCtxCmd('duplicate')">
        <Copy class="ctx-icon" />
        <span>{{ t('view.duplicateView') }}</span>
      </div>
      <div class="ctx-divider" />
      <div
        class="ctx-item ctx-danger"
        :class="{
          disabled:
            tableStore.activeTable &&
            tableStore.activeTable.views.length <= 1,
        }"
        @click="handleViewCtxCmd('delete')"
      >
        <Trash2 class="ctx-icon" />
        <span>{{ t('view.deleteView') }}</span>
      </div>
    </div>
  </Teleport>
</template>

<style scoped>
/* ===== Chrome 风格 Tab Bar ===== */
.chrome-tabs-bar {
  display: flex;
  align-items: flex-end;
  padding: 6px 8px 0;
  background: var(--el-fill-color-lighter);
  flex-shrink: 0;
  position: relative;
}

.chrome-tabs-scroll {
  display: flex;
  align-items: flex-end;
  overflow-x: auto;
  gap: 0;
}

.chrome-tabs-scroll::-webkit-scrollbar {
  height: 0;
  display: none;
}

/* ===== Chrome Tab ===== */
.chrome-tab {
  position: relative;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 12px 18px;
  font-size: 13px;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  white-space: nowrap;
  user-select: none;
  border-radius: 10px 10px 0 0;
  transition: background 0.2s, color 0.2s;
  min-width: 0;
  z-index: 0;
}

.chrome-tab:hover:not(.active) {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
  border-radius: 10px 10px 0 0;
}

/* 活动标签 */
.chrome-tab.active {
  background: var(--el-bg-color);
  color: var(--el-color-primary);
  font-weight: 500;
  z-index: 2;
}

/* 左侧反向圆角 */
.chrome-tab.active::before {
  content: '';
  position: absolute;
  bottom: 0;
  left: -8px;
  width: 8px;
  height: 8px;
  background: transparent;
  border-bottom-right-radius: 8px;
  box-shadow: 2px 0 0 0 var(--el-bg-color);
  pointer-events: none;
}

/* 右侧反向圆角 */
.chrome-tab.active::after {
  content: '';
  position: absolute;
  bottom: 0;
  right: -8px;
  width: 8px;
  height: 8px;
  background: transparent;
  border-bottom-left-radius: 8px;
  box-shadow: -2px 0 0 0 var(--el-bg-color);
  pointer-events: none;
}

.tab-icon {
  width: 15px;
  height: 15px;
  flex-shrink: 0;
}

.tab-label {
  line-height: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}

.rename-input {
  font-size: 13px;
  font-weight: 500;
  outline: none;
  border: none;
  border-bottom: 1px solid var(--el-color-primary);
  background: transparent;
  color: var(--el-text-color-primary);
  width: 80px;
  padding: 0;
  line-height: 1.2;
}

/* ===== 添加按钮 ===== */
.chrome-tab-add {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  margin-left: 4px;
  margin-bottom: 6px;
  border-radius: 50%;
  cursor: pointer;
  color: var(--el-text-color-secondary);
  transition: all 0.15s;
  flex-shrink: 0;
}

.chrome-tab-add:hover {
  background: var(--el-fill-color);
  color: var(--el-text-color-primary);
}

.add-icon {
  width: 16px;
  height: 16px;
}

/* ===== 添加视图菜单 ===== */
.add-view-menu {
  z-index: 9999;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgb(0 0 0 / 10%);
  padding: 4px;
  min-width: 150px;
}

.add-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--el-text-color-primary);
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
}

.add-menu-item:hover {
  background: var(--el-fill-color-light);
}

.menu-item-icon {
  width: 15px;
  height: 15px;
  color: var(--el-text-color-secondary);
}

/* ===== 右键菜单 ===== */
.zq-view-context-menu {
  position: fixed;
  z-index: 9999;
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgb(0 0 0 / 10%);
  padding: 4px;
  min-width: 150px;
}

.ctx-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--el-text-color-primary);
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
}

.ctx-item:hover {
  background: var(--el-fill-color-light);
}

.ctx-icon {
  width: 14px;
  height: 14px;
  color: var(--el-text-color-secondary);
}

.ctx-danger {
  color: var(--el-color-danger);
}

.ctx-danger .ctx-icon {
  color: var(--el-color-danger);
}

.ctx-danger:hover {
  background: var(--el-color-danger-light-9);
}

.ctx-item.disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.ctx-item.disabled:hover {
  background: transparent;
}

.ctx-divider {
  height: 1px;
  margin: 4px 8px;
  background: var(--el-border-color-lighter);
}
</style>
