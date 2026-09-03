<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ElInput, ElCheckbox, ElButton, ElIcon, ElTag, ElScrollbar, ElTabPane, ElTabs, ElSelect, ElOption } from 'element-plus'
import { Search, ArrowRight, Delete, Top, Bottom } from '@element-plus/icons-vue'
import { searchRecordsApi, type RecordSearchResultItem } from '#/api/smart-table'
import type { LinkedRecordItem } from '#/types/zq-smart-table/field'
import { $t } from '@vben/locales'
import { reorderLinksApi, getViewListApi } from '#/api/smart-table'

const props = defineProps<{
  linkedTableId: string
  modelValue: LinkedRecordItem[]
  visible: boolean
  recordId?: string
  linkType?: string
  displayFieldId?: string
  fieldId?: string
  viewId?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [items: LinkedRecordItem[]]
  'update:visible': [val: boolean]
  'expand': [recordId: string, linkedTableId: string]
}>()

const keyword = ref('')
const searchResults = ref<RecordSearchResultItem[]>([])
const loading = ref(false)
const activeTab = ref('linked')
const views = ref<{ id: string; name: string }[]>([])
const selectedViewId = ref('')
let searchTimer: ReturnType<typeof setTimeout> | null = null

/** Normalize modelValue: support both LinkedRecordItem[] and string[] */
const normalizedValue = computed<LinkedRecordItem[]>(() => {
  const mv = props.modelValue
  if (!mv) return []
  return mv.map((r: any) => (typeof r === 'string' ? { id: r, title: r } : r))
})

/** Working copy of selected items (commit on confirm) */
const draftItems = ref<LinkedRecordItem[]>([])

const draftIds = computed(() => new Set(draftItems.value.map((r) => r.id)))

const isSingleMode = computed(() =>
  props.linkType === 'oneToOne' || props.linkType === 'oneToMany'
)

/** Items in draft that are NOT in the current linked set: newly selected */
const newlyAddedIds = computed(() => {
  const currentIds = new Set(normalizedValue.value.map((r) => r.id))
  return new Set(draftItems.value.filter((r) => !currentIds.has(r.id)).map((r) => r.id))
})

watch(
  () => props.visible,
  (v) => {
    if (v) {
      draftItems.value = [...normalizedValue.value]
      keyword.value = ''
      activeTab.value = 'linked'
      loadViews()
      doSearch()
    }
  },
)

/** 加载目标表视图列表 */
async function loadViews() {
  if (!props.linkedTableId) return
  try {
    views.value = await getViewListApi(props.linkedTableId)
  } catch {
    views.value = []
  }
}

watch(
  () => props.linkedTableId,
  () => {
    keyword.value = ''
    if (props.visible) doSearch()
  },
)

async function doSearch() {
  if (!props.linkedTableId) return
  loading.value = true
  try {
    searchResults.value = await searchRecordsApi(props.linkedTableId, keyword.value, 50, props.fieldId, props.recordId, selectedViewId.value || undefined)
  } catch {
    searchResults.value = []
  } finally {
    loading.value = false
  }
}

function onKeywordChange() {
  if (searchTimer) clearTimeout(searchTimer)
  searchTimer = setTimeout(() => doSearch(), 300)
}

/** Draft items that are already in the current linked set */
const draftLinkedItems = computed<LinkedRecordItem[]>(() =>
  draftItems.value.filter((item) => normalizedValue.value.some((r) => r.id === item.id)),
)

/** Search results that are NOT in draft (available to add) */
const unlinkedResults = computed<RecordSearchResultItem[]>(() =>
  searchResults.value.filter((r) => !draftIds.value.has(r.id)),
)

function toggleRecord(record: RecordSearchResultItem) {
  if (isSingleMode.value) {
    if (draftIds.value.has(record.id)) {
      draftItems.value = []
    } else {
      draftItems.value = [{ id: record.id, title: record.title }]
    }
  } else {
    if (draftIds.value.has(record.id)) {
      draftItems.value = draftItems.value.filter((r) => r.id !== record.id)
    } else {
      draftItems.value.push({ id: record.id, title: record.title })
    }
  }
}

function removeLinked(id: string) {
  draftItems.value = draftItems.value.filter((r) => r.id !== id)
}

function moveLinked(id: string, direction: -1 | 1) {
  const idx = draftItems.value.findIndex((r) => r.id === id)
  if (idx === -1) return
  const newIdx = idx + direction
  if (newIdx < 0 || newIdx >= draftItems.value.length) return
  const items = [...draftItems.value]
  ;[items[idx], items[newIdx]] = [items[newIdx], items[idx]]
  draftItems.value = items
}

function handleConfirm() {
  emit('update:modelValue', [...draftItems.value])
  emit('update:visible', false)
  // 持久化排序：已关联记录的新顺序发往后端
  const linkedIds = draftItems.value.map((r) => r.id)
  if (props.fieldId && props.recordId && linkedIds.length > 0) {
    reorderLinksApi(props.fieldId, props.recordId, linkedIds).catch(() => {})
  }
}

function handleClose() {
  emit('update:visible', false)
}

function handleExpand(recordId: string) {
  emit('expand', recordId, props.linkedTableId)
}
</script>

<template>
  <Teleport to="body">
    <Transition name="link-dialog">
      <div v-if="visible" class="link-overlay" @click.self="handleClose">
        <div class="link-dialog">
          <!-- Header -->
          <div class="link-dialog-header">
            <span class="link-dialog-title">{{ $t('link.selectRecords') }}</span>
          </div>

          <!-- Search -->
          <div class="link-dialog-search">
            <el-input
              v-model="keyword"
              size="small"
              :placeholder="$t('link.searchPlaceholder')"
              clearable
              @input="onKeywordChange"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </div>

          <!-- View filter -->
          <div v-if="views.length > 0" class="link-dialog-view-filter">
            <el-select v-model="selectedViewId" size="small" clearable :placeholder="$t('link.selectViewFilter')" @change="doSearch">
              <el-option v-for="v in views" :key="v.id" :label="v.name" :value="v.id" />
            </el-select>
          </div>

          <!-- Tabs: linked / unlinked -->
          <div class="link-dialog-tabs">
            <el-tabs v-model="activeTab" class="zq-link-tabs">
              <el-tab-pane :label="`${$t('link.linkedRecords')} (${draftLinkedItems.length})`" name="linked">
                <div class="link-dialog-list">
                  <template v-if="draftLinkedItems.length === 0">
                    <div class="link-dialog-empty">{{ $t('common.noData') }}</div>
                  </template>
                  <template v-else>
                    <div
                      v-for="item in draftLinkedItems"
                      :key="item.id"
                      class="link-dialog-row"
                    >
                      <span class="link-dialog-row-title">{{ item.title || item.id }}</span>
                      <span class="link-dialog-row-move">
                        <el-icon :size="12" @click.stop="moveLinked(item.id, -1)"><Top /></el-icon>
                        <el-icon :size="12" @click.stop="moveLinked(item.id, 1)"><Bottom /></el-icon>
                      </span>
                      <span class="link-dialog-row-expand" @click.stop="handleExpand(item.id)">
                        <el-icon :size="14"><ArrowRight /></el-icon>
                      </span>
                      <span
                        class="link-dialog-row-remove"
                        @click.stop="removeLinked(item.id)"
                      >
                        <el-icon :size="14"><Delete /></el-icon>
                      </span>
                    </div>
                  </template>
                </div>
              </el-tab-pane>
              <el-tab-pane :label="`${$t('link.selectRecords')} (${unlinkedResults.length})`" name="unlinked">
                <div class="link-dialog-list">
                  <template v-if="loading">
                    <div class="link-dialog-empty">{{ $t('common.loading') }}</div>
                  </template>
                  <template v-else-if="unlinkedResults.length === 0">
                    <div class="link-dialog-empty">{{ $t('common.noData') }}</div>
                  </template>
                  <template v-else>
                    <div
                      v-for="item in unlinkedResults"
                      :key="item.id"
                      class="link-dialog-row"
                      :class="{
                        'link-dialog-row-selected': draftIds.has(item.id),
                        'link-dialog-row-disabled': isSingleMode && item.is_linked && !draftIds.has(item.id)
                      }"
                      @click="(isSingleMode && item.is_linked && !draftIds.has(item.id)) ? null : toggleRecord(item)"
                    >
                      <el-checkbox
                        :model-value="draftIds.has(item.id)"
                        size="small"
                        :disabled="isSingleMode && item.is_linked && !draftIds.has(item.id)"
                        @click.stop
                        @change="() => toggleRecord(item)"
                      />
                      <span class="link-dialog-row-title">{{ item.title || item.id }}</span>
                      <span v-if="item.extra_fields" class="link-dialog-row-extra">
                        <span v-for="(val, key) in item.extra_fields" :key="key" class="link-dialog-row-extra-item">{{ val }}</span>
                      </span>
                      <span v-if="isSingleMode && item.is_linked && !draftIds.has(item.id)" class="link-dialog-row-linked-tag">
                        {{ $t('link.alreadyLinked') }}
                      </span>
                      <span class="link-dialog-row-expand" @click.stop="handleExpand(item.id)">
                        <el-icon :size="14"><ArrowRight /></el-icon>
                      </span>
                    </div>
                  </template>
                </div>
              </el-tab-pane>
            </el-tabs>
          </div>

          <!-- Selected tags summary -->
          <div v-if="draftItems.length > 0" class="link-dialog-selected">
            <el-tag
              v-for="item in draftItems"
              :key="item.id"
              size="small"
              closable
              round
              type="info"
              @close="removeLinked(item.id)"
            >
              {{ item.title || item.id }}
            </el-tag>
          </div>

          <!-- Footer -->
          <div class="link-dialog-footer">
            <el-button size="small" @click="handleClose">{{ $t('common.cancel') }}</el-button>
            <el-button size="small" type="primary" @click="handleConfirm">
              {{ $t('common.confirm') }}
            </el-button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.link-overlay {
  position: fixed;
  inset: 0;
  z-index: 9999;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
}
.link-dialog {
  background: var(--zq-bg-primary, #fff);
  border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.15);
  width: 520px;
  max-width: 90vw;
  max-height: 80vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.link-dialog-header {
  padding: 14px 18px;
  font-size: 14px;
  font-weight: 600;
  color: var(--zq-text-primary, #1a1a1a);
  border-bottom: 1px solid var(--zq-border-color-light, #e8e8e8);
}
.link-dialog-search {
  padding: 10px 18px 0;
}
.link-dialog-view-filter {
  padding: 6px 18px 0;
}
.link-dialog-view-filter .el-select {
  width: 100%;
}
.link-dialog-tabs {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: 0 18px;
}
.link-dialog-tabs :deep(.el-tabs__content) {
  flex: 1;
  overflow: hidden;
}
.link-dialog-tabs :deep(.el-tab-pane) {
  height: 100%;
}
.link-dialog-list {
  height: 100%;
  overflow-y: auto;
  max-height: 280px;
}
.link-dialog-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.1s;
}
.link-dialog-row:hover {
  background: var(--zq-bg-cell-hover, #f0f4ff);
}
.link-dialog-row-selected {
  background: var(--zq-brand-color-light, #edf2ff);
}
.link-dialog-row-disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.link-dialog-row-disabled:hover {
  background: transparent;
}
.link-dialog-row-linked-tag {
  font-size: 11px;
  color: var(--zq-text-placeholder, #999);
  flex-shrink: 0;
  padding: 0 4px;
}
.link-dialog-row-extra {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}
.link-dialog-row-extra-item {
  font-size: 11px;
  color: var(--zq-text-placeholder, #999);
  background: var(--zq-bg-secondary, #f5f5f5);
  padding: 0 6px;
  border-radius: 3px;
  white-space: nowrap;
  max-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.link-dialog-row-title {
  flex: 1;
  font-size: 13px;
  color: var(--zq-text-primary, #1a1a1a);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.link-dialog-row-expand,
.link-dialog-row-remove,
.link-dialog-row-move {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 4px;
  color: var(--zq-text-placeholder, #999);
  opacity: 0;
  transition: all 0.15s;
}
.link-dialog-row:hover .link-dialog-row-expand,
.link-dialog-row:hover .link-dialog-row-remove,
.link-dialog-row:hover .link-dialog-row-move {
  opacity: 1;
}
.link-dialog-row-move {
  gap: 2px;
  width: 32px;
  opacity: 0.6;
}
.link-dialog-row-move .el-icon {
  border-radius: 3px;
  padding: 2px;
}
.link-dialog-row-move .el-icon:hover {
  background: var(--zq-bg-secondary, #f5f5f5);
  color: var(--zq-text-primary);
}
.link-dialog-row-expand:hover {
  background: var(--zq-bg-secondary, #f5f5f5);
  color: var(--zq-brand-color, #4e83fd);
}
.link-dialog-row-remove:hover {
  background: var(--zq-bg-secondary, #f5f5f5);
  color: var(--zq-danger-color, #f56c6c);
}
.link-dialog-selected {
  padding: 8px 18px;
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  border-top: 1px solid var(--zq-border-color-light, #e8e8e8);
}
.link-dialog-empty {
  text-align: center;
  padding: 32px 0;
  font-size: 13px;
  color: var(--zq-text-placeholder, #999);
}
.link-dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 18px;
  border-top: 1px solid var(--zq-border-color-light, #e8e8e8);
}

/* Transition */
.link-dialog-enter-active,
.link-dialog-leave-active {
  transition: all 0.15s ease;
}
.link-dialog-enter-from,
.link-dialog-leave-to {
  opacity: 0;
}
.link-dialog-enter-from .link-dialog,
.link-dialog-leave-to .link-dialog {
  transform: scale(0.95);
}
</style>
