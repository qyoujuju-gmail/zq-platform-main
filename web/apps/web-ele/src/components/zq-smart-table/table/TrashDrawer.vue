<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { Trash2, RotateCcw } from '@vben/icons'
import ZqDrawer from '#/components/zq-drawer/zq-drawer.vue'
import {
  ElButton, ElCheckbox, ElEmpty,
  ElPagination, ElMessageBox, ElMessage,
} from 'element-plus'
import {
  getTrashRecordsApi,
  restoreTrashRecordsApi,
  permanentDeleteTrashRecordApi,
  emptyTrashApi,
  type TrashRecordItem,
} from '#/api/smart-table'
import dayjs from 'dayjs'

const props = defineProps<{
  visible: boolean
}>()
const emit = defineEmits<{
  (e: 'update:visible', val: boolean): void
}>()

const { t } = useI18n()
const tableStore = useTableStore()

const loading = ref(false)
const records = ref<TrashRecordItem[]>([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const selectedIds = ref<string[]>([])

const tableId = computed(() => tableStore.activeTableId)

const titleField = computed(() => {
  const table = tableStore.activeTable
  if (!table) return null
  return table.fields.find((f) => f.type === 'text') || table.fields[0]
})

function getRecordTitle(record: TrashRecordItem): string {
  if (!titleField.value) return record.id.slice(0, 8)
  return String(record.values[titleField.value.id] ?? '') || t('table.noTitle')
}

function formatTime(dt?: string): string {
  if (!dt) return '-'
  return dayjs(dt).format('YYYY-MM-DD HH:mm')
}

async function loadTrash() {
  if (!tableId.value) return
  loading.value = true
  try {
    const raw = await getTrashRecordsApi(tableId.value, page.value, pageSize.value)
    const data = (raw as any)?.data ?? raw
    records.value = data.items ?? []
    total.value = data.total ?? 0
  } catch {
    records.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (val) => {
  if (val) {
    page.value = 1
    selectedIds.value = []
    loadTrash()
  }
})

function handlePageChange(p: number) {
  page.value = p
  selectedIds.value = []
  loadTrash()
}

function toggleSelect(id: string) {
  const idx = selectedIds.value.indexOf(id)
  if (idx > -1) selectedIds.value.splice(idx, 1)
  else selectedIds.value.push(id)
}

function toggleSelectAll() {
  if (selectedIds.value.length === records.value.length) {
    selectedIds.value = []
  } else {
    selectedIds.value = records.value.map((r) => r.id)
  }
}

async function handleRestore(ids: string[]) {
  if (!tableId.value || ids.length === 0) return
  try {
    await restoreTrashRecordsApi(tableId.value, ids)
    ElMessage.success(t('trash.restoreSuccess'))
    selectedIds.value = selectedIds.value.filter((id) => !ids.includes(id))
    await loadTrash()
    tableStore.reloadRecords()
  } catch {
    // silent
  }
}

async function handlePermanentDelete(id: string) {
  if (!tableId.value) return
  try {
    await ElMessageBox.confirm(
      t('trash.permanentDeleteConfirm'),
      t('trash.permanentDelete'),
      { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
    )
    await permanentDeleteTrashRecordApi(tableId.value, id)
    ElMessage.success(t('trash.deleteSuccess'))
    selectedIds.value = selectedIds.value.filter((sid) => sid !== id)
    await loadTrash()
  } catch {
    // cancelled or error
  }
}

async function handleEmptyTrash() {
  if (!tableId.value) return
  try {
    await ElMessageBox.confirm(
      t('trash.emptyTrashConfirm'),
      t('trash.emptyTrash'),
      { type: 'warning', confirmButtonText: t('common.confirm'), cancelButtonText: t('common.cancel') },
    )
    await emptyTrashApi(tableId.value)
    ElMessage.success(t('trash.emptySuccess'))
    selectedIds.value = []
    await loadTrash()
  } catch {
    // cancelled or error
  }
}

function handleClose() {
  emit('update:visible', false)
}
</script>

<template>
  <ZqDrawer
    :model-value="visible"
    :title="t('trash.title')"
    size="640px"
    :show-footer="false"
    :close-on-click-modal="true"
    @update:model-value="(val: boolean) => !val && handleClose()"
  >
    <template #header-extra>
      <div class="flex items-center gap-2 mr-2">
        <ElButton
          v-if="selectedIds.length > 0"
          size="small"
          type="primary"
          @click="handleRestore(selectedIds)"
        >
          <RotateCcw class="w-3.5 h-3.5 mr-1" />
          {{ t('trash.batchRestore') }} ({{ selectedIds.length }})
        </ElButton>
        <ElButton
          v-if="total > 0"
          size="small"
          type="danger"
          plain
          @click="handleEmptyTrash"
        >
          <Trash2 class="w-3.5 h-3.5 mr-1" />
          {{ t('trash.emptyTrash') }}
        </ElButton>
      </div>
    </template>

    <div v-if="records.length === 0 && !loading" class="flex items-center justify-center py-16">
      <ElEmpty :description="t('trash.empty')" />
    </div>

    <div v-else class="flex flex-col h-full">
      <!-- Header with select all -->
      <div
        v-if="records.length > 0"
        class="flex items-center gap-2 px-3 py-2 text-xs"
        style="color: var(--el-text-color-secondary); border-bottom: 1px solid var(--el-border-color-lighter);"
      >
        <ElCheckbox
          :model-value="selectedIds.length === records.length && records.length > 0"
          :indeterminate="selectedIds.length > 0 && selectedIds.length < records.length"
          @change="toggleSelectAll"
        />
        <span>{{ t('trash.recordCount', { count: total }) }}</span>
      </div>

      <!-- Records list -->
      <div class="flex-1 overflow-y-auto">
        <div
          v-for="record in records"
          :key="record.id"
          class="trash-item flex items-center gap-3 px-3 py-2.5 transition-colors cursor-default"
          style="border-bottom: 1px solid var(--el-border-color-extra-light);"
        >
          <ElCheckbox
            :model-value="selectedIds.includes(record.id)"
            @change="toggleSelect(record.id)"
          />
          <div class="flex-1 min-w-0">
            <div class="text-sm truncate" style="color: var(--el-text-color-primary);">
              {{ getRecordTitle(record) }}
            </div>
            <div class="text-xs mt-0.5" style="color: var(--el-text-color-secondary);">
              {{ t('trash.deletedAt') }}: {{ formatTime(record.sys_update_datetime) }}
            </div>
          </div>
          <div class="flex items-center gap-1 flex-shrink-0">
            <ElButton
              size="small"
              text
              type="primary"
              @click="handleRestore([record.id])"
            >
              <RotateCcw class="w-3.5 h-3.5" />
            </ElButton>
            <ElButton
              size="small"
              text
              type="danger"
              @click="handlePermanentDelete(record.id)"
            >
              <Trash2 class="w-3.5 h-3.5" />
            </ElButton>
          </div>
        </div>
      </div>

      <!-- Pagination -->
      <div
        v-if="total > pageSize"
        class="flex justify-center py-3 flex-shrink-0"
        style="border-top: 1px solid var(--el-border-color-lighter);"
      >
        <ElPagination
          :current-page="page"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          small
          @current-change="handlePageChange"
        />
      </div>
    </div>
  </ZqDrawer>
</template>

<style scoped>
.trash-item:hover {
  background: var(--el-fill-color-light);
}
</style>
