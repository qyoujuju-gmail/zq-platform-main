<script setup lang="ts">
import { computed, ref, reactive, watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType } from '#/types/zq-smart-table/field'
import type { Record as TableRecord } from '#/types/zq-smart-table/table'
import RecordDetailDrawer from './RecordDetailDrawer.vue'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import { Plus, Settings2, ChevronRight, ChevronDown } from '@vben/icons'
import {
  ElTag,
  ElProgress,
  ElRate,
  ElSwitch,
  ElPopover,
  ElButton,
} from 'element-plus'

const { t } = useI18n()
const tableStore = useTableStore()

const detailRecordId = ref<string | null>(null)
const showDetail = ref(false)
const showFieldSettings = ref(false)
const collapsedCols = ref<Set<string>>(new Set())

const draggingRecordId = ref<string | null>(null)
const draggingFromColId = ref<string | null>(null)
const dragOverColId = ref<string | null>(null)
const dragOverRecordId = ref<string | null>(null)

function openDetail(recordId: string) {
  detailRecordId.value = recordId
  showDetail.value = true
}

const kanbanField = computed(() => {
  const table = tableStore.activeTable
  const view = tableStore.activeView
  if (!table || !view || !view.kanbanFieldId) return null
  return table.fields.find((f) => f.id === view.kanbanFieldId)
})

const columns = computed(() => {
  const field = kanbanField.value
  const table = tableStore.activeTable
  if (!field || !table || !field.options) return []
  const records = tableStore.getFilteredRecords()
  const cols = field.options.map((opt) => ({
    id: opt.id,
    label: opt.label,
    color: opt.color,
    records: records.filter((r) => r.values[field.id] === opt.id),
  }))
  const uncategorized = records.filter(
    (r) => !r.values[field.id] || !field.options!.find((o) => o.id === r.values[field.id]),
  )
  if (uncategorized.length > 0) {
    cols.unshift({
      id: '__uncategorized__',
      label: t('kanban.uncategorized'),
      color: '#bbbfc4',
      records: uncategorized,
    })
  }
  return cols
})

const titleField = computed(() => {
  const table = tableStore.activeTable
  if (!table) return null
  return table.fields.find((f) => f.type === FieldType.Text) || table.fields[0]
})

const cardFields = computed(() => {
  const table = tableStore.activeTable
  const view = tableStore.activeView
  if (!table || !view) return []
  return view.visibleFieldIds
    .map((id) => table.fields.find((f) => f.id === id))
    .filter(
      (f) =>
        f && f.visible && f.id !== titleField.value?.id && f.id !== view.kanbanFieldId,
    )
    .slice(0, 5) as typeof table.fields
})

function getRecordTitle(record: TableRecord): string {
  if (!titleField.value) return record.id
  return String(record.values[titleField.value.id] ?? '')
}

function getOptionInfo(
  fieldId: string,
  optionId: string,
): { label: string; color: string } | null {
  const table = tableStore.activeTable
  if (!table) return null
  const field = table.fields.find((f) => f.id === fieldId)
  const opt = field?.options?.find((o) => o.id === optionId)
  return opt ? { label: opt.label, color: opt.color } : null
}

const AVATAR_COLORS = [
  '#4e83fd',
  '#36b37e',
  '#ff991f',
  '#f54a45',
  '#8777d9',
  '#00b8d9',
]
function avatarColor(name: string): string {
  let hash = 0
  for (let i = 0; i < name.length; i++)
    hash = name.charCodeAt(i) + ((hash << 5) - hash)
  return AVATAR_COLORS[Math.abs(hash) % AVATAR_COLORS.length]!
}

function addRecordToColumn(columnId: string) {
  const view = tableStore.activeView
  if (!view || !view.kanbanFieldId) return
  const record = tableStore.addRecord()
  if (record && columnId !== '__uncategorized__') {
    tableStore.updateCellValue(record.id, view.kanbanFieldId, columnId)
  }
}

function toggleCollapse(colId: string) {
  const s = new Set(collapsedCols.value)
  if (s.has(colId)) s.delete(colId)
  else s.add(colId)
  collapsedCols.value = s
}

function handleCardDragStart(e: DragEvent, recordId: string, colId: string) {
  draggingRecordId.value = recordId
  draggingFromColId.value = colId
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', recordId)
  }
}

function handleCardDragEnd() {
  draggingRecordId.value = null
  draggingFromColId.value = null
  dragOverColId.value = null
  dragOverRecordId.value = null
}

function handleColDragOver(e: DragEvent, colId: string) {
  e.preventDefault()
  dragOverColId.value = colId
}

function handleCardDragOver(e: DragEvent, recordId: string) {
  e.preventDefault()
  e.stopPropagation()
  dragOverColId.value = null
  dragOverRecordId.value = recordId
}

function handleColDrop(e: DragEvent, targetColId: string) {
  e.preventDefault()
  const recordId = draggingRecordId.value
  if (!recordId) return
  const view = tableStore.activeView
  if (!view?.kanbanFieldId) return
  const newValue = targetColId === '__uncategorized__' ? null : targetColId
  tableStore.updateCellValue(recordId, view.kanbanFieldId, newValue)
  if (
    dragOverRecordId.value &&
    dragOverRecordId.value !== recordId
  ) {
    const table = tableStore.activeTable
    if (table) {
      const recs = table.records
      const srcIdx = recs.findIndex((r) => r.id === recordId)
      const tgtIdx = recs.findIndex((r) => r.id === dragOverRecordId.value)
      if (srcIdx !== -1 && tgtIdx !== -1) {
        const [moved] = recs.splice(srcIdx, 1)
        recs.splice(tgtIdx, 0, moved!)
      }
    }
  }
  handleCardDragEnd()
}

function toggleFieldVisibility(fieldId: string) {
  const view = tableStore.activeView
  if (!view) return
  const idx = view.visibleFieldIds.indexOf(fieldId)
  if (idx !== -1) view.visibleFieldIds.splice(idx, 1)
  else view.visibleFieldIds.push(fieldId)
}

// ==================== Per-column Virtual Scrolling ====================
const CARD_HEIGHT_EST = 110
const COLUMN_GAP = 8
const KANBAN_OVERSCAN = 5
const colScrollMap = reactive<Record<string, { top: number; height: number }>>({})

function handleColumnScroll(e: Event, colId: string) {
  const el = e.target as HTMLElement
  colScrollMap[colId] = { top: el.scrollTop, height: el.clientHeight }
}

watch(columns, (newCols) => {
  const validIds = new Set(newCols.map(c => c.id))
  for (const key of Object.keys(colScrollMap)) {
    if (!validIds.has(key)) delete colScrollMap[key]
  }
})

const colVirtualInfo = computed(() => {
  const result: Record<string, { records: TableRecord[]; topPad: number; bottomPad: number }> = {}
  for (const col of columns.value) {
    const total = col.records.length
    if (total <= 30) {
      result[col.id] = { records: col.records, topPad: 0, bottomPad: 0 }
      continue
    }
    const state = colScrollMap[col.id]
    if (!state) {
      result[col.id] = { records: col.records.slice(0, 30), topPad: 0, bottomPad: Math.max(0, (total - 30) * CARD_HEIGHT_EST - COLUMN_GAP) }
      continue
    }
    const startRaw = Math.floor(state.top / CARD_HEIGHT_EST)
    const visible = Math.ceil(state.height / CARD_HEIGHT_EST)
    const start = Math.max(0, startRaw - KANBAN_OVERSCAN)
    const end = Math.min(total, startRaw + visible + KANBAN_OVERSCAN)
    result[col.id] = {
      records: col.records.slice(start, end),
      topPad: Math.max(0, start * CARD_HEIGHT_EST - COLUMN_GAP),
      bottomPad: Math.max(0, (total - end) * CARD_HEIGHT_EST - COLUMN_GAP),
    }
  }
  return result
})
</script>

<template>
  <div
    v-if="!kanbanField"
    class="kanban-empty-state"
  >
    {{ tableStore.loading ? '' : t('kanban.noGroupField') }}
  </div>

  <div v-else class="kanban-root">
    <!-- 工具栏 -->
    <div class="kanban-toolbar">
      <div class="toolbar-info">
        <span class="group-label">{{ t('kanban.groupBy') }}:</span>
        <span class="group-value">{{ kanbanField.name }}</span>
      </div>
      <div class="toolbar-actions">
        <ElPopover
          v-model:visible="showFieldSettings"
          placement="bottom-end"
          :width="220"
          trigger="click"
        >
          <template #reference>
            <ElButton
              size="small"
              text
            >
              <Settings2 class="btn-icon" />
              {{ t('kanban.cardFields') }}
            </ElButton>
          </template>
          <div class="field-settings">
            <div class="field-settings-title">
              {{ t('kanban.showFields') }}
            </div>
            <div
              v-for="field in tableStore.activeTable?.fields.filter(
                (f) =>
                  f.id !== titleField?.id &&
                  f.id !== tableStore.activeView?.kanbanFieldId,
              )"
              :key="field.id"
              class="field-settings-item"
              @click="toggleFieldVisibility(field.id)"
            >
              <ElSwitch
                :model-value="
                  tableStore.activeView?.visibleFieldIds.includes(field.id)
                "
                size="small"
                @click.stop
              />
              <FieldIcon :type="field.type" :size="13" class="field-settings-icon" />
              <span class="field-settings-name">{{ field.name }}</span>
            </div>
          </div>
        </ElPopover>
      </div>
    </div>

    <!-- 列区域 -->
    <div class="kanban-columns">
      <div
        v-for="col in columns"
        :key="col.id"
        class="kanban-column"
        :class="{
          'is-collapsed': collapsedCols.has(col.id),
          'is-drag-over': dragOverColId === col.id,
        }"
        @dragover="handleColDragOver($event, col.id)"
        @drop="handleColDrop($event, col.id)"
      >
        <!-- 折叠状态 -->
        <div
          v-if="collapsedCols.has(col.id)"
          class="collapsed-column"
          @click="toggleCollapse(col.id)"
        >
          <ChevronRight class="collapse-icon" />
          <span class="collapsed-dot" :style="{ background: col.color }" />
          <span class="collapsed-label">{{ col.label }}</span>
          <span class="collapsed-count">{{ col.records.length }}</span>
        </div>

        <!-- 展开状态 -->
        <template v-else>
          <!-- 列头 -->
          <div class="column-header">
            <div
              class="collapse-btn"
              @click.stop="toggleCollapse(col.id)"
            >
              <ChevronDown class="collapse-icon" />
            </div>
            <span
              class="column-dot"
              :style="{ background: col.color }"
            />
            <span class="column-title">{{ col.label }}</span>
            <span class="column-count">{{ col.records.length }}</span>
          </div>

          <!-- 卡片列表 -->
          <div class="column-body" @scroll="handleColumnScroll($event, col.id)">
            <div
              v-if="col.records.length === 0"
              class="column-empty"
            >
              {{ t('common.noData') }}
            </div>

            <template v-else>
            <div v-if="colVirtualInfo[col.id]?.topPad" :style="{ height: (colVirtualInfo[col.id]?.topPad ?? 0) + 'px', flexShrink: '0' }" />
            <div
              v-for="record in (colVirtualInfo[col.id]?.records ?? col.records)"
              :key="record.id"
              draggable="true"
              class="kanban-card"
              :class="{
                'is-dragging': draggingRecordId === record.id,
                'is-drag-target':
                  dragOverRecordId === record.id &&
                  draggingRecordId !== record.id,
              }"
              @click="openDetail(record.id)"
              @dragstart="handleCardDragStart($event, record.id, col.id)"
              @dragend="handleCardDragEnd"
              @dragover="handleCardDragOver($event, record.id)"
            >
              <!-- 左侧色条 -->
              <div
                class="card-accent"
                :style="{ background: col.color }"
              />

              <div class="card-content">
                <!-- 标题 -->
                <div class="card-title">
                  {{ getRecordTitle(record) || t('table.noTitle') }}
                </div>

                <!-- 字段 -->
                <div v-if="cardFields.length > 0" class="card-fields">
                  <template v-for="field in cardFields" :key="field.id">
                    <div
                      v-if="
                        record.values[field.id] != null &&
                        record.values[field.id] !== ''
                      "
                      class="card-field-row"
                    >
                      <!-- 单选 -->
                      <template v-if="field.type === FieldType.SingleSelect">
                        <ElTag
                          v-if="
                            getOptionInfo(
                              field.id,
                              String(record.values[field.id]),
                            )
                          "
                          size="small"
                          effect="dark"
                          round
                          :color="
                            getOptionInfo(
                              field.id,
                              String(record.values[field.id]),
                            )!.color
                          "
                          class="card-tag"
                        >
                          {{
                            getOptionInfo(
                              field.id,
                              String(record.values[field.id]),
                            )!.label
                          }}
                        </ElTag>
                      </template>

                      <!-- 多选 -->
                      <template
                        v-else-if="field.type === FieldType.MultiSelect"
                      >
                        <div class="flex flex-wrap gap-1">
                          <ElTag
                            v-for="optId in (
                              record.values[field.id] as string[]
                            ).slice(0, 3)"
                            :key="optId"
                            size="small"
                            effect="dark"
                            round
                            :color="
                              getOptionInfo(field.id, optId)?.color ??
                              '#bbbfc4'
                            "
                            class="card-tag"
                          >
                            {{
                              getOptionInfo(field.id, optId)?.label ?? optId
                            }}
                          </ElTag>
                          <ElTag
                            v-if="
                              (record.values[field.id] as string[]).length > 3
                            "
                            size="small"
                            round
                            class="card-tag"
                          >
                            +{{
                              (record.values[field.id] as string[]).length - 3
                            }}
                          </ElTag>
                        </div>
                      </template>

                      <!-- 人员 -->
                      <template
                        v-else-if="field.type === FieldType.Person || field.type === FieldType.User"
                      >
                        <span
                          class="card-avatar"
                          :style="{
                            background: avatarColor(
                              String(record.values[field.id]),
                            ),
                          }"
                        >
                          {{
                            String(record.values[field.id]).charAt(0)
                          }}
                        </span>
                        <span class="card-field-text">{{
                          record.values[field.id]
                        }}</span>
                      </template>

                      <!-- 日期 -->
                      <template
                        v-else-if="field.type === FieldType.Date"
                      >
                        <FieldIcon
                          :type="field.type"
                          :size="11"
                          class="card-field-icon"
                        />
                        <span class="card-field-text">{{
                          record.values[field.id]
                        }}</span>
                      </template>

                      <!-- 进度 -->
                      <template
                        v-else-if="field.type === FieldType.Progress"
                      >
                        <ElProgress
                          :percentage="
                            Number(record.values[field.id] ?? 0)
                          "
                          :stroke-width="4"
                          :show-text="true"
                          class="card-progress"
                        />
                      </template>

                      <!-- 评分 -->
                      <template
                        v-else-if="field.type === FieldType.Rating"
                      >
                        <ElRate
                          :model-value="
                            Number(record.values[field.id] ?? 0)
                          "
                          :max="field.maxRating ?? 5"
                          disabled
                          size="small"
                          class="card-rate"
                        />
                      </template>

                      <!-- 复选框 (switch) -->
                      <template
                        v-else-if="field.type === FieldType.Checkbox"
                      >
                        <ElSwitch
                          :model-value="!!record.values[field.id]"
                          disabled
                          size="small"
                        />
                        <span class="card-field-text">{{
                          field.name
                        }}</span>
                      </template>

                      <!-- Link -->
                      <template
                        v-else-if="field.type === FieldType.Link"
                      >
                        <div class="flex flex-wrap gap-1">
                          <ElTag
                            v-for="item in (record.values[field.id] as any[] ?? [])"
                            :key="item.id"
                            size="small"
                            type="info"
                            round
                            class="card-tag"
                          >
                            {{ item.title || item.id }}
                          </ElTag>
                        </div>
                      </template>

                      <!-- Lookup -->
                      <template
                        v-else-if="field.type === FieldType.Lookup"
                      >
                        <div class="flex flex-wrap gap-1">
                          <ElTag
                            v-for="(v, i) in (record.values[field.id] as any[] ?? [])"
                            :key="i"
                            size="small"
                            type="info"
                            round
                            class="card-tag"
                          >
                            {{ v ?? '' }}
                          </ElTag>
                        </div>
                      </template>

                      <!-- Rollup -->
                      <template
                        v-else-if="field.type === FieldType.Rollup"
                      >
                        <span class="card-field-text">{{
                          record.values[field.id] ?? ''
                        }}</span>
                      </template>

                      <!-- 默认 -->
                      <template v-else>
                        <FieldIcon
                          :type="field.type"
                          :size="11"
                          class="card-field-icon"
                        />
                        <span class="card-field-text">{{
                          record.values[field.id]
                        }}</span>
                      </template>
                    </div>
                  </template>
                </div>
              </div>
            </div>
            <div v-if="colVirtualInfo[col.id]?.bottomPad" :style="{ height: (colVirtualInfo[col.id]?.bottomPad ?? 0) + 'px', flexShrink: '0' }" />
            </template>
          </div>

          <!-- 底部添加按钮 -->
          <div
            class="column-add-btn"
            @click="addRecordToColumn(col.id)"
          >
            <Plus class="add-icon" />
            <span>{{ t('kanban.addCard') }}</span>
          </div>
        </template>
      </div>
    </div>

    <RecordDetailDrawer
      v-model:visible="showDetail"
      v-model:record-id="detailRecordId"
    />
  </div>
</template>

<style scoped>
.kanban-empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: var(--el-text-color-secondary);
  font-size: 14px;
}

.kanban-root {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

/* ===== 工具栏 ===== */
.kanban-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  flex-shrink: 0;
}

.toolbar-info {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.group-label {
  color: var(--el-text-color-secondary);
}

.group-value {
  color: var(--el-text-color-primary);
  font-weight: 500;
}

.btn-icon {
  width: 14px;
  height: 14px;
  margin-right: 4px;
}

/* ===== 字段设置弹出层 ===== */
.field-settings {
  padding: 4px;
}

.field-settings-title {
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-secondary);
  padding: 4px 8px 8px;
}

.field-settings-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
}

.field-settings-item:hover {
  background: var(--el-fill-color-light);
}

.field-settings-icon {
  opacity: 0.5;
}

.field-settings-name {
  font-size: 12px;
  color: var(--el-text-color-primary);
}

/* ===== 列区域 ===== */
.kanban-columns {
  display: flex;
  gap: 12px;
  padding: 16px;
  height: 100%;
  overflow-x: auto;
  align-items: flex-start;
}

/* ===== 列 ===== */
.kanban-column {
  flex-shrink: 0;
  width: 280px;
  display: flex;
  flex-direction: column;
  max-height: 100%;
  border-radius: 8px;
  background: var(--el-fill-color-lighter);
  transition: box-shadow 0.2s;
}

.kanban-column.is-collapsed {
  width: 40px;
  cursor: pointer;
}

.kanban-column.is-drag-over {
  box-shadow: 0 0 0 2px var(--el-color-primary);
}

/* ===== 折叠列 ===== */
.collapsed-column {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 12px 8px;
  cursor: pointer;
  min-height: 120px;
}

.collapse-icon {
  width: 14px;
  height: 14px;
  color: var(--el-text-color-placeholder);
}

.collapsed-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}

.collapsed-label {
  writing-mode: vertical-rl;
  font-size: 12px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  letter-spacing: 2px;
}

.collapsed-count {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  padding: 1px 5px;
  border-radius: 8px;
}

/* ===== 列头 ===== */
.column-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  flex-shrink: 0;
}

.collapse-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s;
  flex-shrink: 0;
}

.collapse-btn:hover {
  background: var(--el-fill-color);
}

.column-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.column-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.column-count {
  font-size: 11px;
  color: var(--el-text-color-secondary);
  background: var(--el-fill-color);
  padding: 1px 6px;
  border-radius: 8px;
  flex-shrink: 0;
}

/* ===== 列内容 ===== */
.column-body {
  flex: 1;
  overflow-y: auto;
  padding: 0 8px 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 40px;
}

.column-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 0;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
}

/* ===== 卡片 ===== */
.kanban-card {
  display: flex;
  border-radius: 6px;
  overflow: hidden;
  cursor: grab;
  user-select: none;
  background: var(--el-bg-color);
  box-shadow: 0 1px 2px rgb(0 0 0 / 6%);
  transition: box-shadow 0.15s, transform 0.1s, opacity 0.15s;
}

.kanban-card:hover {
  box-shadow: 0 3px 8px rgb(0 0 0 / 10%);
  transform: translateY(-1px);
}

.kanban-card:active {
  cursor: grabbing;
}

.kanban-card.is-dragging {
  opacity: 0.4;
}

.kanban-card.is-drag-target {
  box-shadow: 0 0 0 2px var(--el-color-primary);
}

/* 左侧色条 */
.card-accent {
  width: 3px;
  flex-shrink: 0;
}

.card-content {
  flex: 1;
  padding: 10px 12px;
  min-width: 0;
}

.card-title {
  font-size: 13px;
  font-weight: 500;
  color: var(--el-text-color-primary);
  line-height: 1.5;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
}

.card-fields {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-top: 8px;
}

.card-field-row {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.card-tag {
  border: none !important;
  color: #fff !important;
  font-size: 11px !important;
}

.card-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  color: #fff;
  font-size: 10px;
  font-weight: 500;
  flex-shrink: 0;
}

.card-field-icon {
  opacity: 0.4;
  flex-shrink: 0;
}

.card-field-text {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-progress {
  flex: 1;
  min-width: 0;
}

.card-rate {
  height: 16px;
}

.card-rate :deep(.el-rate__icon) {
  font-size: 14px !important;
  margin-right: 1px;
}

/* ===== 添加卡片按钮 ===== */
.column-add-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 8px 12px;
  font-size: 12px;
  color: var(--el-text-color-placeholder);
  cursor: pointer;
  transition: color 0.15s;
  flex-shrink: 0;
}

.column-add-btn:hover {
  color: var(--el-color-primary);
}

.add-icon {
  width: 14px;
  height: 14px;
}
</style>
