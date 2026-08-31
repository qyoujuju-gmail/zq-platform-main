<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch, nextTick } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType, FIELD_TYPE_LABELS, type LinkedRecordItem } from '#/types/zq-smart-table/field'
import type { FieldConfig } from '#/types/zq-smart-table/field'
import type { Record as TableRecord, CellValue } from '#/types/zq-smart-table/table'
import { ElButton, ElIcon, ElMessageBox, ElTooltip, ElMessage, ElTag } from 'element-plus'
import ZqDrawer from '#/components/zq-drawer/zq-drawer.vue'
import CellRenderer from './CellRenderer.vue'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import { UserAvatar } from '#/components/user-avatar'
import { MentionDropdown } from '#/components/mention-dropdown'
import { Clock, Delete, ArrowLeft, ArrowRight, ArrowRight as ExpandArrow, InfoFilled, ChatDotRound } from '@element-plus/icons-vue'
import {
  getCommentsApi, createCommentApi, updateCommentApi, deleteCommentApi,
  type CommentItem,
  getAuditLogsApi,
  type AuditLogItem, type AuditLogListResponse,
} from '#/api/smart-table'
import type { User } from '#/api/core/user'

const RichTextEditor = defineAsyncComponent(() => import('#/components/zq-form/rich-text-editor/rich-text-editor.vue'))
const UserSelector = defineAsyncComponent(() => import('#/components/zq-form/user-selector/user-selector.vue'))
const DeptSelector = defineAsyncComponent(() => import('#/components/zq-form/dept-selector/dept-selector.vue'))
const RegionSelector = defineAsyncComponent(() => import('#/components/zq-form/region-selector/region-selector.vue'))
const ImageSelector = defineAsyncComponent(() => import('#/components/zq-form/image-selector/image-selector.vue'))
const FileSelector = defineAsyncComponent(() => import('#/components/zq-form/file-selector/file-selector.vue'))
const LinkRecordSelector = defineAsyncComponent(() => import('#/components/zq-smart-table/table/LinkRecordSelector.vue'))

const props = defineProps<{
  visible: boolean
  recordId: string | null
  externalTableId?: string  // for linked records from a different table
}>()

const emit = defineEmits<{
  'update:visible': [val: boolean]
  'update:recordId': [val: string | null]
  'update:externalTableId': [val: string]
}>()

const { t } = useI18n()

const REGION_LEVEL_MAP: Record<string, number> = { province: 1, city: 2, district: 3 }
function toRegionLevel(level?: string): number {
  return REGION_LEVEL_MAP[level ?? 'district'] ?? 3
}

/** Normalize link value: supports string[], LinkedRecordItem[], or mixed */
function normalizeLinkItems(val: unknown): LinkedRecordItem[] {
  if (!val) return []
  if (!Array.isArray(val)) return []
  return val.map((r: any) => {
    if (typeof r === 'string') return { id: r, title: r }
    if (r && typeof r === 'object' && r.id) return { id: r.id, title: r.title || r.id }
    return { id: String(r), title: String(r) }
  })
}

function getLinkValue(fieldId: string): LinkedRecordItem[] {
  if (!displayRecord.value) return []
  const val = displayRecord.value.values[fieldId]
  return normalizeLinkItems(val)
}
const tableStore = useTableStore()

const allRecords = computed(() => tableStore.getFilteredRecords())

/** The actual table this record belongs to (may differ from activeTable for linked records) */
const recordTableId = computed(() => {
  // externalTableId is set when expanding a linked record from another table
  if (props.externalTableId) return props.externalTableId
  return tableStore.activeTable?.id ?? ''
})

const record = computed<TableRecord | undefined>(() => {
  if (!props.recordId || !tableStore.activeTable) return undefined
  return tableStore.activeTable.records.find((r) => r.id === props.recordId)
})

/** For linked records not in the current table, load from the linked table's records */
const externalRecord = computed<TableRecord | undefined>(() => {
  if (!props.recordId || !props.externalTableId) return undefined
  const externalTable = tableStore.tables.find(t => t.id === props.externalTableId)
  if (!externalTable) return undefined
  return (externalTable as any).records?.find((r: any) => r.id === props.recordId)
})

/** Remove duplicate computed - externalRecord is defined above */

/** For linked records not in the current table, show basic info from cell values */
const linkedRecordFallback = ref<LinkedRecordItem | null>(null)

watch(() => props.recordId, async (rid) => {
  linkedRecordFallback.value = null
  comments.value = []
  replyTo.value = null
  editingComment.value = null
  // Reset history
  historyItems.value = []
  historyTotal.value = 0
  historyPage.value = 1
  // If this is an external linked record, ensure the linked table data is loaded
  if (rid && props.externalTableId) {
    const externalTable = tableStore.tables.find(t => t.id === props.externalTableId)
    if (externalTable && !(externalTable as any).records?.length) {
      await tableStore.loadTableFull(props.externalTableId)
    }
  }
  if (rid && rightPanelOpen.value === 'comment') await loadComments(rid)
  if (rid && rightPanelOpen.value === 'history') await loadHistory(rid)
})

watch(() => props.externalTableId, async (etId) => {
  if (!props.recordId || !etId) return
  const externalTable = tableStore.tables.find(t => t.id === etId)
  if (externalTable && !(externalTable as any).records?.length) {
    await tableStore.loadTableFull(etId)
  }
})

/** The effective record to display: current table record, or external linked record */
const displayRecord = computed<TableRecord | undefined>(() => {
  return record.value || externalRecord.value
})

const currentIndex = computed(() => {
  if (!props.recordId) return -1
  return allRecords.value.findIndex((r) => r.id === props.recordId)
})

const hasPrev = computed(() => currentIndex.value > 0)
const hasNext = computed(() => currentIndex.value >= 0 && currentIndex.value < allRecords.value.length - 1)

/** Fields of the table this record actually belongs to */
const fields = computed<FieldConfig[]>(() => {
  if (props.externalTableId) {
    const externalTable = tableStore.tables.find(t => t.id === props.externalTableId)
    return (externalTable as any)?.fields ?? []
  }
  return tableStore.activeTable?.fields ?? []
})

/** Get the first non-link field value as display title */
function getRecordTitle(rec: TableRecord | undefined): string {
  if (!rec || !props.recordId) return props.recordId ?? ''
  const firstField = fields.value.find(f => f.type !== 'link' && f.type !== 'lookup' && f.type !== 'rollup')
  if (!firstField) return props.recordId ?? ''
  return String(rec.values[firstField.id] ?? '') || (props.recordId ?? '')
}

const title = computed(() => {
  if (!props.recordId) return ''
  if (!displayRecord.value) return props.recordId
  return getRecordTitle(displayRecord.value)
})

const rightPanelOpen = ref<'comment' | 'history' | null>(null)

const drawerSize = computed(() => rightPanelOpen.value ? '920px' : '520px')

function togglePanel(mode: 'comment' | 'history') {
  rightPanelOpen.value = rightPanelOpen.value === mode ? null : mode
  if (rightPanelOpen.value === 'comment' && props.recordId) {
    loadComments(props.recordId)
  }
  if (rightPanelOpen.value === 'history' && props.recordId) {
    loadHistory(props.recordId)
  }
}

function handleUpdate(fieldId: string, value: CellValue) {
  if (!props.recordId) return
  // Don't allow editing records from other tables
  if (props.externalTableId) return
  tableStore.updateCellValue(props.recordId, fieldId, value)
}

function handleClose() {
  emit('update:visible', false)
}

function goPrev() {
  if (!hasPrev.value) return
  emit('update:recordId', allRecords.value[currentIndex.value - 1].id)
}

function goNext() {
  if (!hasNext.value) return
  emit('update:recordId', allRecords.value[currentIndex.value + 1].id)
}

function handleDelete() {
  if (!props.recordId) return
  ElMessageBox.confirm(
    t('table.deleteRecordConfirm'),
    { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
  ).then(() => {
    const rid = props.recordId!
    if (hasNext.value) {
      emit('update:recordId', allRecords.value[currentIndex.value + 1].id)
    } else if (hasPrev.value) {
      emit('update:recordId', allRecords.value[currentIndex.value - 1].id)
    } else {
      emit('update:visible', false)
    }
    tableStore.deleteRecord(rid)
  }).catch(() => {})
}

// ==================== Link record selector ====================
const linkSelectorVisible = ref(false)
const linkSelectorFieldId = ref<string>('')
const linkSelectorLinkType = ref<string>('manyToMany')

function openLinkSelector(fieldId: string) {
  linkSelectorFieldId.value = fieldId
  const field = fields.value.find(f => f.id === fieldId)
  linkSelectorLinkType.value = (field as any)?.linkType ?? 'manyToMany'
  linkSelectorVisible.value = true
}

function handleLinkSelectorUpdate(selectedItems: LinkedRecordItem[]) {
  if (!props.recordId || !linkSelectorFieldId.value) return
  tableStore.updateCellValue(props.recordId, linkSelectorFieldId.value, selectedItems)
}

function handleLinkExpand(id: string, linkedTableIdOrField?: string | any) {
  // Support both calling patterns:
  // 1. handleLinkExpand(id, linkedTableId) - from LinkRecordSelector expand event
  // 2. handleLinkExpand(id, field) - from inline link tag in drawer template
  let tableId = props.externalTableId || ''
  if (typeof linkedTableIdOrField === 'string') {
    tableId = linkedTableIdOrField
  } else if (linkedTableIdOrField?.linkedTableId) {
    tableId = linkedTableIdOrField.linkedTableId
  }

  // Update recordId and externalTableId to load the linked record
  emit('update:recordId', id)
  if (tableId) {
    emit('update:externalTableId', tableId)
  }
}

// ==================== Comment ====================

const comments = ref<CommentItem[]>([])
const commentLoading = ref(false)
const commentText = ref('')
const commentMentions = ref<string[]>([])
const replyTo = ref<CommentItem | null>(null)
const editingComment = ref<CommentItem | null>(null)
const editText = ref('')
const editMentions = ref<string[]>([])
const commentInputRef = ref<HTMLTextAreaElement | null>(null)

// @mention
const mentionVisible = ref(false)
const mentionQuery = ref('')
let mentionStartIdx = -1
const mentionRef = ref<InstanceType<typeof MentionDropdown> | null>(null)

const commentCount = computed(() => {
  let count = comments.value.length
  for (const c of comments.value) count += c.replies?.length ?? 0
  return count
})

watch(() => props.visible, (v) => {
  if (v && props.recordId && rightPanelOpen.value === 'comment') loadComments(props.recordId)
  if (!v) rightPanelOpen.value = null
})

async function loadComments(recordId: string) {
  commentLoading.value = true
  try {
    comments.value = await getCommentsApi(recordId)
  } catch { /* ignore */ }
  commentLoading.value = false
}

async function submitComment() {
  const rid = props.recordId
  if (!rid || !commentText.value.trim()) return

  try {
    const newComment = await createCommentApi(rid, {
      content: commentText.value.trim(),
      mentions: commentMentions.value,
      parent_id: replyTo.value?.id,
    })

    if (replyTo.value) {
      const parent = comments.value.find(c => c.id === replyTo.value!.id)
        || comments.value.find(c => c.id === replyTo.value!.parent_id)
      if (parent) {
        if (!parent.replies) parent.replies = []
        parent.replies.push(newComment)
      } else {
        comments.value.push(newComment)
      }
    } else {
      comments.value.push(newComment)
    }

    commentText.value = ''
    commentMentions.value = []
    replyTo.value = null
  } catch {
    ElMessage.error(t('comment.postFailed'))
  }
}

function startReply(comment: CommentItem) {
  replyTo.value = comment
  nextTick(() => commentInputRef.value?.focus())
}

function cancelReply() {
  replyTo.value = null
}

function startEdit(comment: CommentItem) {
  editingComment.value = comment
  editText.value = comment.content
  editMentions.value = [...(comment.mentions || [])]
}

function cancelEdit() {
  editingComment.value = null
  editText.value = ''
  editMentions.value = []
}

async function saveEdit() {
  if (!editingComment.value || !editText.value.trim()) return
  try {
    const updated = await updateCommentApi(editingComment.value.id, {
      content: editText.value.trim(),
      mentions: editMentions.value,
    })
    const target = findComment(editingComment.value.id)
    if (target) {
      target.content = updated.content
      target.mentions = updated.mentions
    }
    cancelEdit()
  } catch {
    ElMessage.error(t('comment.updateFailed'))
  }
}

async function deleteComment(comment: CommentItem) {
  try {
    await ElMessageBox.confirm(t('comment.deleteConfirm'), {
      type: 'warning',
      confirmButtonText: t('common.confirm'),
      cancelButtonText: t('common.cancel'),
    })
  } catch { return }

  try {
    await deleteCommentApi(comment.id)
    if (comment.parent_id) {
      const parent = comments.value.find(c => c.id === comment.parent_id)
      if (parent) {
        parent.replies = parent.replies.filter(r => r.id !== comment.id)
      }
    } else {
      comments.value = comments.value.filter(c => c.id !== comment.id)
    }
  } catch {
    ElMessage.error(t('comment.deleteFailed'))
  }
}

function findComment(id: string): CommentItem | undefined {
  for (const c of comments.value) {
    if (c.id === id) return c
    for (const r of (c.replies || [])) {
      if (r.id === id) return r
    }
  }
  return undefined
}

function formatTimeAgo(dateStr?: string): string {
  if (!dateStr) return ''
  const now = Date.now()
  const d = new Date(dateStr).getTime()
  const diff = Math.floor((now - d) / 1000)
  if (diff < 60) return t('comment.justNow')
  if (diff < 3600) return t('comment.minutesAgo', { n: Math.floor(diff / 60) })
  if (diff < 86400) return t('comment.hoursAgo', { n: Math.floor(diff / 3600) })
  return t('comment.daysAgo', { n: Math.floor(diff / 86400) })
}

// ==================== Record History ====================

const historyItems = ref<AuditLogItem[]>([])
const historyTotal = ref(0)
const historyPage = ref(1)
const historyLoading = ref(false)
const historyLoadMoreLoading = ref(false)
/** 展开状态单独用响应式 Set 管理：historyGroups 是 computed，其返回的分组对象不是响应式，直接改它的属性不会触发视图更新 */
const expandedGroups = ref<Set<number>>(new Set())

/** Group audit log items by (user_id, 60s window) for NocoDB-style display */
interface HistoryGroup {
  user_id: string
  user_name: string
  sys_create_datetime: string
  items: AuditLogItem[]
}

async function loadHistory(recordId: string, append = false) {
  if (!append) {
    historyLoading.value = true
    historyPage.value = 1
    expandedGroups.value = new Set()
  } else {
    historyLoadMoreLoading.value = true
    historyPage.value += 1
  }
  try {
    const res = await getAuditLogsApi(recordId, historyPage.value, 50)
    const fetched = res.items || []
    if (append) {
      historyItems.value = [...historyItems.value, ...fetched]
    } else {
      historyItems.value = fetched
    }
    historyTotal.value = res.total || 0
  } catch {
    if (!append) historyItems.value = []
  } finally {
    historyLoading.value = false
    historyLoadMoreLoading.value = false
  }
}

const historyGroups = computed<HistoryGroup[]>(() => {
  const groups: HistoryGroup[] = []
  let currentGroup: HistoryGroup | null = null
  for (const item of historyItems.value) {
    if (!currentGroup
      || currentGroup.user_id !== item.user_id
      || timeDiffSeconds(currentGroup.sys_create_datetime, item.sys_create_datetime) > 60) {
      currentGroup = {
        user_id: item.user_id,
        user_name: item.user_name || '',
        sys_create_datetime: item.sys_create_datetime || '',
        items: [],
      }
      groups.push(currentGroup)
    }
    currentGroup.items.push(item)
  }
  return groups
})

function timeDiffSeconds(a?: string, b?: string): number {
  if (!a || !b) return 999
  return Math.abs(new Date(a).getTime() - new Date(b).getTime()) / 1000
}

function toggleGroup(gIdx: number) {
  const next = new Set(expandedGroups.value)
  if (next.has(gIdx)) {
    next.delete(gIdx)
  } else {
    next.add(gIdx)
  }
  expandedGroups.value = next
}

function formatChangeType(item: AuditLogItem): string {
  switch (item.change_type) {
    case 'record_create': return t('recordHistory.createdRecord')
    case 'record_delete': return t('recordHistory.deletedRecord')
    case 'record_restore': return t('recordHistory.restoredRecord')
    case 'link_change': return t('recordHistory.changedLink')
    case 'batch_update': return t('recordHistory.batchUpdate')
    default: return ''
  }
}

function formatHistoryValue(val: any): string {
  if (val === null || val === undefined) return t('recordHistory.emptyValue')
  if (typeof val === 'string') return val
  if (typeof val === 'number' || typeof val === 'boolean') return String(val)
  if (Array.isArray(val)) {
    return val.map((v: any) => {
      if (typeof v === 'object' && v !== null) return v.title || v.id || JSON.stringify(v)
      return String(v)
    }).join(', ')
  }
  if (typeof val === 'object') {
    // Show title for linked record objects, or stringify
    if (val.title) return val.title
    try { return JSON.stringify(val) } catch { return String(val) }
  }
  return String(val)
}

// @mention handlers
function handleCommentInput(e: Event) {
  const textarea = e.target as HTMLTextAreaElement
  const val = textarea.value
  const cursor = textarea.selectionStart ?? 0
  const before = val.substring(0, cursor)
  const atIdx = before.lastIndexOf('@')

  if (atIdx >= 0 && (atIdx === 0 || /\s/.test(before[atIdx - 1]!))) {
    const query = before.substring(atIdx + 1)
    if (query.length <= 20 && !/\s/.test(query)) {
      mentionStartIdx = atIdx
      mentionQuery.value = query
      mentionVisible.value = true
      return
    }
  }
  mentionVisible.value = false
}

function handleCommentKeydown(e: KeyboardEvent) {
  if (mentionVisible.value && mentionRef.value?.handleKeydown(e)) {
    return
  }
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    submitComment()
  }
}

function handleCommentBlur() {
  setTimeout(() => { mentionVisible.value = false }, 200)
}

function handleMentionSelect(user: User) {
  const name = user.name || user.username
  const before = commentText.value.substring(0, mentionStartIdx)
  const cursorPos = commentInputRef.value?.selectionStart ?? mentionStartIdx
  const after = commentText.value.substring(cursorPos)
  commentText.value = `${before}@${name} ${after}`
  if (!commentMentions.value.includes(user.id)) {
    commentMentions.value.push(user.id)
  }
  nextTick(() => {
    const pos = before.length + name.length + 2
    commentInputRef.value?.setSelectionRange(pos, pos)
    commentInputRef.value?.focus()
  })
}
</script>

<template>
  <ZqDrawer
    :model-value="visible"
    :title="title"
    :size="drawerSize"
    :show-footer="false"
    :show-fullscreen-button="true"
    :close-on-click-modal="true"
    @update:model-value="(val: boolean) => !val && handleClose()"
  >
    <template #header-extra>
      <div v-if="!props.externalTableId" class="flex items-center gap-1 flex-shrink-0 mr-2">
        <span class="text-[11px] mr-1" style="color: var(--zq-text-placeholder);">
          {{ currentIndex + 1 }} / {{ allRecords.length }}
        </span>
        <ElButton size="small" text :disabled="!hasPrev" @click="goPrev">
          <ElIcon :size="14"><ArrowLeft /></ElIcon>
        </ElButton>
        <ElButton size="small" text :disabled="!hasNext" @click="goNext">
          <ElIcon :size="14"><ArrowRight /></ElIcon>
        </ElButton>
        <ElButton size="small" text type="danger" @click="handleDelete">
          <ElIcon :size="14"><Delete /></ElIcon>
        </ElButton>

        <div class="w-px h-4 mx-1" style="background: var(--zq-border-color-light);" />
      </div>

      <!-- Comment toggle button -->
      <ElTooltip :content="t('comment.title')" placement="bottom">
        <ElButton
          size="small"
          text
          :type="rightPanelOpen === 'comment' ? 'primary' : undefined"
          @click="togglePanel('comment')"
        >
          <ElIcon :size="14"><ChatDotRound /></ElIcon>
          <span v-if="commentCount > 0" class="text-[10px] ml-0.5">{{ commentCount }}</span>
        </ElButton>
      </ElTooltip>

      <!-- History toggle button -->
      <ElTooltip :content="t('recordHistory.title')" placement="bottom">
        <ElButton
          size="small"
          text
          :type="rightPanelOpen === 'history' ? 'primary' : undefined"
          @click="togglePanel('history')"
        >
          <ElIcon :size="14"><Clock /></ElIcon>
        </ElButton>
      </ElTooltip>
    </template>

    <!-- Two-column layout: fields | right panel -->
    <div class="flex" :class="rightPanelOpen ? 'zq-drawer-with-comment h-full' : ''">
      <!-- Left: Record fields -->
      <div class="flex-1 min-w-0 overflow-auto" :class="rightPanelOpen ? 'p-5' : ''">
        <div v-if="!record && !externalRecord && props.recordId" class="flex items-center justify-center py-20 text-xs" style="color: var(--zq-text-placeholder);">
          {{ t('common.loading') }}
        </div>
        <div v-else-if="!record && externalRecord" class="text-[10px] px-5 pt-3" style="color: var(--zq-text-placeholder);">
          {{ $t('link.targetTable') }}: {{ tableStore.tables.find(t => t.id === props.externalTableId)?.name ?? '' }}
        </div>
        <div v-if="displayRecord" class="space-y-1">
          <div
            v-for="field in fields"
            :key="field.id"
            class="flex rounded-lg px-3 py-3 transition-colors hover:bg-black/3 dark:hover:bg-white/3"
          >
            <div class="w-36 flex-shrink-0 flex items-start gap-2 pt-1">
              <FieldIcon :type="field.type" :size="14" class="zq-drawer-field-icon mt-0.5" />
              <div>
                <div class="flex items-center gap-1">
                  <span class="text-xs font-medium" style="color: var(--zq-text-secondary);">{{ field.name }}</span>
                  <ElTooltip v-if="field.description" :content="field.description" placement="top" :show-after="300">
                    <ElIcon :size="11" class="cursor-help opacity-50 hover:opacity-80"><InfoFilled /></ElIcon>
                  </ElTooltip>
                </div>
                <div class="text-[10px] mt-0.5" style="color: var(--zq-text-placeholder);">{{ t(FIELD_TYPE_LABELS[field.type]) }}</div>
              </div>
            </div>

            <div class="flex-1 min-w-0 flex items-center">
              <template v-if="field.type === FieldType.CreatedTime">
                <span class="text-xs" style="color: var(--zq-text-secondary);">{{ displayRecord.createdTime }}</span>
              </template>
              <template v-else-if="field.type === FieldType.ModifiedTime">
                <span class="text-xs" style="color: var(--zq-text-secondary);">{{ displayRecord.modifiedTime }}</span>
              </template>
              <template v-else-if="field.type === FieldType.CreatedBy">
                <span class="text-xs" style="color: var(--zq-text-secondary);">{{ displayRecord.createdBy ?? '' }}</span>
              </template>
              <template v-else-if="field.type === FieldType.ModifiedBy">
                <span class="text-xs" style="color: var(--zq-text-secondary);">{{ displayRecord.modifiedBy ?? '' }}</span>
              </template>
              <template v-else-if="field.type === FieldType.AutoNumber || field.type === FieldType.Formula">
                <CellRenderer :field="field" :value="displayRecord.values[field.id]" :record-id="displayRecord.id" :editing="false" @update="(val) => handleUpdate(field.id, val)" @start-edit="() => {}" @end-edit="() => {}" />
              </template>
              <template v-else-if="field.type === FieldType.RichText">
                <div class="w-full">
                  <RichTextEditor :model-value="String(displayRecord.values[field.id] ?? '')" :placeholder="field.name" min-height="100" max-height="300" @update:model-value="(v: string) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.User">
                <div class="w-full">
                  <UserSelector :model-value="displayRecord.values[field.id] as string | string[] | undefined" :multiple="field.multiple" :placeholder="field.name" display-mode="select" @update:model-value="(v: any) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.Department">
                <div class="w-full">
                  <DeptSelector :model-value="displayRecord.values[field.id] as string | string[] | undefined" :multiple="field.multiple" :placeholder="field.name" @update:model-value="(v: any) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.Region">
                <div class="w-full">
                  <RegionSelector :model-value="displayRecord.values[field.id] as string[] | undefined" :level="toRegionLevel(field.regionLevel)" :placeholder="field.name" @update:model-value="(v: any) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.Image">
                <div class="w-full">
                  <ImageSelector :model-value="displayRecord.values[field.id] as string | string[] | undefined" multiple :placeholder="field.name" source="smart-table" @update:model-value="(v: any) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.Attachment">
                <div class="w-full">
                  <FileSelector :model-value="displayRecord.values[field.id] as string | string[] | undefined" multiple :placeholder="field.name" show-size show-icon source="smart-table" :show-server-files="true" @update:model-value="(v: any) => handleUpdate(field.id, v)" />
                </div>
              </template>
              <template v-else-if="field.type === FieldType.Checkbox || field.type === FieldType.Rating">
                <CellRenderer :field="field" :value="displayRecord.values[field.id]" :record-id="displayRecord.id" :editing="false" @update="(val) => handleUpdate(field.id, val)" @start-edit="() => {}" @end-edit="() => {}" />
              </template>
              <template v-else-if="field.type === FieldType.Progress">
                <CellRenderer :field="field" :value="displayRecord.values[field.id]" :record-id="displayRecord.id" :editing="true" @update="(val) => handleUpdate(field.id, val)" @start-edit="() => {}" @end-edit="() => {}" />
              </template>
              <template v-else-if="field.type === FieldType.Link">
                <div class="w-full flex flex-wrap gap-1 items-center min-h-[22px]">
                  <template v-for="item in getLinkValue(field.id)" :key="item.id">
                    <el-tag size="small" type="info" round closable @close="handleUpdate(field.id, getLinkValue(field.id).filter(r => r.id !== item.id))">
                      {{ item.title }}
                      <span
                        class="inline-flex items-center justify-center ml-1 rounded-full cursor-pointer hover:opacity-70"
                        @click.stop="handleLinkExpand(item.id, field)"
                      >
                        <el-icon :size="12"><ExpandArrow /></el-icon>
                      </span>
                    </el-tag>
                  </template>
                  <el-button size="small" text @click="openLinkSelector(field.id)">
                    {{ t('link.selectRecords') }}
                  </el-button>
                </div>
              </template>
              <template v-else>
                <CellRenderer :field="field" :value="displayRecord.values[field.id]" :record-id="displayRecord.id" :editing="true" @update="(val) => handleUpdate(field.id, val)" @start-edit="() => {}" @end-edit="() => {}" />
              </template>
            </div>
          </div>

          <!-- Timestamps -->
          <div class="border-t mt-4 pt-4 px-3 space-y-2" style="border-color: var(--zq-border-color-light);">
            <div class="flex items-center text-xs gap-1" style="color: var(--zq-text-placeholder);">
              <ElIcon :size="12"><Clock /></ElIcon>
              <span class="w-32">{{ t('field.createdTime') }}</span>
              <span>{{ displayRecord.createdTime }}</span>
            </div>
            <div class="flex items-center text-xs gap-1" style="color: var(--zq-text-placeholder);">
              <ElIcon :size="12"><Clock /></ElIcon>
              <span class="w-32">{{ t('field.modifiedTime') }}</span>
              <span>{{ displayRecord.modifiedTime }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Right: Comment panel (Feishu style) -->
      <div
        v-if="rightPanelOpen === 'comment'"
        class="zq-comment-panel flex flex-col"
        style="width: 380px; flex-shrink: 0; border-left: 1px solid var(--zq-border-color-light); background: var(--zq-bg-primary);"
      >
        <!-- Comment panel header -->
        <div class="flex items-center gap-2 px-4 py-3 flex-shrink-0" style="border-bottom: 1px solid var(--zq-border-color-light);">
          <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('comment.title') }}</span>
          <span v-if="commentCount > 0" class="text-xs" style="color: var(--zq-text-placeholder);">({{ commentCount }})</span>
        </div>

        <!-- Comment list (scrollable) -->
        <div class="flex-1 overflow-auto px-4 py-3">
          <div v-if="comments.length === 0 && !commentLoading" class="flex flex-col items-center justify-center py-12">
            <ElIcon :size="32" style="color: var(--zq-text-placeholder); opacity: 0.4;"><ChatDotRound /></ElIcon>
            <div class="text-xs mt-2" style="color: var(--zq-text-placeholder);">{{ t('comment.noComments') }}</div>
          </div>

          <div v-else class="space-y-4">
            <template v-for="comment in comments" :key="comment.id">
              <div class="group/comment">
                <div class="flex items-center gap-1.5">
                  <UserAvatar :user-id="comment.user_id" :size="28" :font-size="12" :shadow="false" :show-popover="true" show-info hide-username info-position="right" auto-load />
                  <span class="text-[11px] flex-shrink-0" style="color: var(--zq-text-placeholder);">{{ formatTimeAgo(comment.sys_create_datetime) }}</span>
                </div>
                <div class="pl-9 mt-1">
                  <template v-if="editingComment?.id === comment.id">
                    <textarea
                      v-model="editText"
                      class="w-full p-2 text-[13px] rounded-lg border resize-none outline-none"
                      style="background: var(--zq-bg-secondary); border-color: var(--zq-border-color); color: var(--zq-text-primary);"
                      rows="2"
                    />
                    <div class="flex gap-1.5 mt-1.5">
                      <ElButton size="small" type="primary" @click="saveEdit">{{ t('comment.saveEdit') }}</ElButton>
                      <ElButton size="small" @click="cancelEdit">{{ t('comment.cancelEdit') }}</ElButton>
                    </div>
                  </template>
                  <template v-else>
                    <div class="text-[13px] whitespace-pre-wrap break-words leading-relaxed" style="color: var(--zq-text-primary);">{{ comment.content }}</div>
                    <div class="flex items-center gap-3 mt-1.5 opacity-0 group-hover/comment:opacity-100 transition-opacity">
                      <span class="text-[11px] cursor-pointer hover:underline" style="color: var(--zq-brand-color);" @click="startReply(comment)">{{ t('comment.reply') }}</span>
                      <span class="text-[11px] cursor-pointer hover:underline" style="color: var(--zq-text-placeholder);" @click="startEdit(comment)">{{ t('comment.edit') }}</span>
                      <span class="text-[11px] cursor-pointer hover:underline" style="color: var(--zq-danger-color, var(--el-color-danger));" @click="deleteComment(comment)">{{ t('comment.delete') }}</span>
                    </div>
                  </template>
                </div>

                <!-- Replies -->
                <div v-if="comment.replies && comment.replies.length > 0" class="ml-9 mt-3 space-y-3 pl-3" style="border-left: 2px solid var(--zq-border-color-light);">
                  <div v-for="reply in comment.replies" :key="reply.id" class="group/reply">
                    <div class="flex items-center gap-1.5">
                      <UserAvatar :user-id="reply.user_id" :size="22" :font-size="9" :shadow="false" :show-popover="true" show-info hide-username info-position="right" auto-load />
                      <span class="text-[10px] flex-shrink-0" style="color: var(--zq-text-placeholder);">{{ formatTimeAgo(reply.sys_create_datetime) }}</span>
                    </div>
                    <div class="pl-[30px] mt-0.5">
                      <template v-if="editingComment?.id === reply.id">
                        <textarea
                          v-model="editText"
                          class="w-full p-2 text-xs rounded-lg border resize-none outline-none"
                          style="background: var(--zq-bg-secondary); border-color: var(--zq-border-color); color: var(--zq-text-primary);"
                          rows="2"
                        />
                        <div class="flex gap-1 mt-1">
                          <ElButton size="small" type="primary" @click="saveEdit">{{ t('comment.saveEdit') }}</ElButton>
                          <ElButton size="small" @click="cancelEdit">{{ t('comment.cancelEdit') }}</ElButton>
                        </div>
                      </template>
                      <template v-else>
                        <div class="text-xs whitespace-pre-wrap break-words" style="color: var(--zq-text-primary);">{{ reply.content }}</div>
                        <div class="flex items-center gap-3 mt-1 opacity-0 group-hover/reply:opacity-100 transition-opacity">
                          <span class="text-[10px] cursor-pointer hover:underline" style="color: var(--zq-brand-color);" @click="startReply(comment)">{{ t('comment.reply') }}</span>
                          <span class="text-[10px] cursor-pointer hover:underline" style="color: var(--zq-text-placeholder);" @click="startEdit(reply)">{{ t('comment.edit') }}</span>
                          <span class="text-[10px] cursor-pointer hover:underline" style="color: var(--zq-danger-color, var(--el-color-danger));" @click="deleteComment(reply)">{{ t('comment.delete') }}</span>
                        </div>
                      </template>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </div>
        </div>

        <!-- Comment input (chat style) -->
        <div class="flex-shrink-0 px-4 py-3" style="border-top: 1px solid var(--zq-border-color-light);">
          <div v-if="replyTo" class="flex items-center gap-1.5 mb-2 px-1">
            <span class="text-[11px]" style="color: var(--zq-brand-color);">{{ t('comment.reply') }}</span>
            <UserAvatar :user-id="replyTo.user_id" :size="16" :font-size="7" :shadow="false" :show-popover="false" show-info hide-username info-position="right" auto-load />
            <span class="text-[11px] cursor-pointer hover:opacity-70" style="color: var(--zq-text-placeholder);" @click="cancelReply">&times;</span>
          </div>
          <div
            class="zq-comment-input-wrap flex items-end rounded-2xl px-3 py-1.5 transition-colors"
            style="background: var(--zq-bg-secondary); border: 1px solid var(--zq-border-color);"
          >
            <textarea
              ref="commentInputRef"
              v-model="commentText"
              class="flex-1 text-[13px] resize-none outline-none bg-transparent py-1 leading-5"
              style="color: var(--zq-text-primary); max-height: 120px;"
              :placeholder="t('comment.placeholder')"
              rows="1"
              @input="handleCommentInput"
              @keydown="handleCommentKeydown"
              @blur="handleCommentBlur"
            />
            <button
              class="flex-shrink-0 w-7 h-7 flex items-center justify-center rounded-full ml-1 transition-colors"
              :class="commentText.trim() ? 'cursor-pointer' : 'cursor-not-allowed opacity-40'"
              :style="commentText.trim() ? 'background: var(--zq-brand-color); color: #fff;' : 'background: var(--zq-border-color-light); color: var(--zq-text-placeholder);'"
              :disabled="!commentText.trim()"
              @click="submitComment"
            >
              <ElIcon :size="14"><ArrowRight /></ElIcon>
            </button>
          </div>
          <div class="text-[10px] mt-1 px-1" style="color: var(--zq-text-placeholder);">
            Enter {{ t('comment.send') }}，Shift+Enter {{ t('common.newLine') }}
          </div>
        </div>
      </div>

      <!-- Right: History panel (NocoDB style) -->
      <div
        v-if="rightPanelOpen === 'history'"
        class="zq-history-panel flex flex-col"
        style="width: 380px; flex-shrink: 0; border-left: 1px solid var(--zq-border-color-light); background: var(--zq-bg-primary);"
      >
        <!-- History panel header -->
        <div class="flex items-center gap-2 px-4 py-3 flex-shrink-0" style="border-bottom: 1px solid var(--zq-border-color-light);">
          <span class="text-sm font-medium" style="color: var(--zq-text-primary);">{{ t('recordHistory.title') }}</span>
          <span v-if="historyTotal > 0" class="text-xs" style="color: var(--zq-text-placeholder);">({{ historyTotal }})</span>
        </div>

        <!-- History list (scrollable) -->
        <div class="flex-1 overflow-auto px-4 py-3">
          <div v-if="historyItems.length === 0 && !historyLoading" class="flex flex-col items-center justify-center py-12">
            <ElIcon :size="32" style="color: var(--zq-text-placeholder); opacity: 0.4;"><Clock /></ElIcon>
            <div class="text-xs mt-2" style="color: var(--zq-text-placeholder);">{{ t('recordHistory.noHistory') }}</div>
          </div>

          <!-- Loading state -->
          <div v-if="historyLoading" class="flex items-center justify-center py-12">
            <div class="text-xs" style="color: var(--zq-text-placeholder);">{{ t('common.loading') }}</div>
          </div>

          <!-- History groups -->
          <div v-else class="space-y-3">
            <div
              v-for="(group, gIdx) in historyGroups"
              :key="gIdx"
              class="rounded-lg overflow-hidden"
              style="border: 1px solid var(--zq-border-color-light);"
            >
              <!-- Group header -->
              <div
                class="flex items-center gap-2 px-3 py-2 cursor-pointer select-none transition-colors hover:bg-black/3 dark:hover:bg-white/3"
                @click="toggleGroup(gIdx)"
              >
                <UserAvatar :user-id="group.user_id" :size="22" :font-size="10" :shadow="false" :show-popover="true" show-info hide-username info-position="right" auto-load />
                <span class="text-xs font-medium flex-1 min-w-0 truncate" style="color: var(--zq-text-primary);">
                  {{ group.user_name || group.user_id }}
                </span>
                <span class="text-[10px] flex-shrink-0" style="color: var(--zq-text-placeholder);">{{ formatTimeAgo(group.sys_create_datetime) }}</span>
                <ElIcon :size="12" class="flex-shrink-0 transition-transform" :class="expandedGroups.has(gIdx) ? 'rotate-90' : ''" style="color: var(--zq-text-placeholder);">
                  <ArrowRight />
                </ElIcon>
              </div>

              <!-- Group body (collapsible) -->
              <div v-show="expandedGroups.has(gIdx)" style="border-top: 1px solid var(--zq-border-color-light);">
                <!-- Group summary line -->
                <div v-if="group.items.length > 1" class="px-3 py-1.5 text-[11px]" style="color: var(--zq-text-secondary); background: var(--zq-bg-secondary);">
                  {{ t('recordHistory.changedFields', { count: group.items.length }) }}
                </div>
                <div v-else class="px-3 py-1.5 text-[11px]" style="color: var(--zq-text-secondary); background: var(--zq-bg-secondary);">
                  {{ formatChangeType(group.items[0]) }}
                </div>

                <!-- Item details -->
                <div class="divide-y" style="border-color: var(--zq-border-color-lighter, var(--zq-border-color-light));">
                  <div
                    v-for="(item, iIdx) in group.items"
                    :key="iIdx"
                    class="px-3 py-2 text-xs leading-relaxed"
                  >
                    <div class="flex items-start gap-1">
                      <span class="font-medium flex-shrink-0" style="color: var(--zq-text-secondary); width: 80px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                        {{ item.field_name || t('recordHistory.batchUpdate') }}
                      </span>
                      <div class="flex-1 min-w-0">
                        <template v-if="item.change_type === 'record_create' || item.change_type === 'record_restore'">
                          <span style="color: var(--zq-text-placeholder);">{{ formatChangeType(item) }}</span>
                        </template>
                        <template v-else-if="item.change_type === 'record_delete'">
                          <span style="color: var(--zq-text-placeholder);">{{ formatChangeType(item) }}</span>
                        </template>
                        <template v-else-if="item.change_type === 'batch_update' && item.old_value && typeof item.old_value === 'object'">
                          <div v-for="(oldV, fId) in item.old_value" :key="fId" class="mb-1 last:mb-0">
                            <span style="color: var(--zq-text-placeholder);">{{ fId }}: </span>
                            <span style="color: var(--zq-text-secondary);">{{ formatHistoryValue(oldV) }}</span>
                            <span class="mx-1" style="color: var(--zq-text-placeholder);">→</span>
                            <span style="color: var(--zq-text-primary);">{{ formatHistoryValue(item.new_value?.[fId]) }}</span>
                          </div>
                        </template>
                        <template v-else>
                          <span style="color: var(--zq-text-secondary);">{{ formatHistoryValue(item.old_value) }}</span>
                          <span class="mx-1" style="color: var(--zq-text-placeholder);">→</span>
                          <span style="color: var(--zq-text-primary);">{{ formatHistoryValue(item.new_value) }}</span>
                        </template>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <!-- Load more -->
            <div v-if="historyItems.length < historyTotal" class="text-center py-2">
              <ElButton size="small" text :loading="historyLoadMoreLoading" @click="loadHistory(props.recordId!, true)">
                {{ t('recordHistory.loadMore') }}
              </ElButton>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- @mention dropdown -->
    <MentionDropdown
      ref="mentionRef"
      v-model:visible="mentionVisible"
      :query="mentionQuery"
      :anchor-el="commentInputRef"
      placement="top"
      @select="handleMentionSelect"
    />

    <!-- Link record selector -->
    <LinkRecordSelector
      :linked-table-id="((fields.find(f => f.id === linkSelectorFieldId)) as any)?.linkedTableId ?? ''"
      :model-value="getLinkValue(linkSelectorFieldId)"
      :visible="linkSelectorVisible"
      :link-type="linkSelectorLinkType"
      :field-id="linkSelectorFieldId"
      @update:model-value="handleLinkSelectorUpdate"
      @update:visible="linkSelectorVisible = $event"
      @expand="handleLinkExpand"
    />
  </ZqDrawer>
</template>
