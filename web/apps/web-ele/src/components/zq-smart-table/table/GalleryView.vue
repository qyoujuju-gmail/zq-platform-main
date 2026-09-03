<script setup lang="ts">
import { computed, ref, onMounted, onUnmounted } from 'vue'
import { useTableStore } from '#/store/zq-smart-table'
import { useI18n } from '@vben/locales'
import { FieldType, type FieldConfig } from '#/types/zq-smart-table/field'
import type { Record as TableRecord, CellValue } from '#/types/zq-smart-table/table'
import RecordDetailDrawer from './RecordDetailDrawer.vue'
import FieldIcon from '#/components/zq-smart-table/icons/FieldIcon.vue'
import { ElTag, ElProgress, ElRate, ElSwitch } from 'element-plus'
import { Plus } from '@vben/icons'
import dayjs from 'dayjs'

const { t } = useI18n()
const tableStore = useTableStore()

const detailRecordId = ref<string | null>(null)
const showDetail = ref(false)

const records = computed(() => tableStore.getFilteredRecords())

const fields = computed(() => {
  const table = tableStore.activeTable
  const view = tableStore.activeView
  if (!table || !view) return []
  const ids = view.visibleFieldIds
  if (ids.length === 0) return table.fields.filter((f) => f.visible)
  return ids.map((id) => table.fields.find((f) => f.id === id)).filter(Boolean) as FieldConfig[]
})

const titleField = computed(() => {
  return fields.value[0] ?? null
})

const coverField = computed(() => {
  return fields.value.find((f) => f.type === FieldType.Image) ?? null
})

const displayFields = computed(() => {
  return fields.value.filter((f) => {
    if (titleField.value && f.id === titleField.value.id) return false
    if (coverField.value && f.id === coverField.value.id) return false
    return true
  }).slice(0, 6)
})

function getTitle(record: TableRecord): string {
  if (!titleField.value) return record.id
  return String(record.values[titleField.value.id] ?? '') || t('table.noTitle')
}

function getCoverUrl(record: TableRecord): string | null {
  if (!coverField.value) return null
  const val = record.values[coverField.value.id]
  if (!val) return null
  const id = Array.isArray(val) ? val[0] : val
  if (!id) return null
  return `/api/file_manager/access-token/url/${id}`
}

function formatFieldValue(value: CellValue, field: FieldConfig): string {
  if (value == null || value === '') return '-'
  switch (field.type) {
    case FieldType.SingleSelect: {
      const opt = field.options?.find((o) => o.id === value)
      return opt?.label ?? String(value)
    }
    case FieldType.MultiSelect: {
      if (!Array.isArray(value)) return String(value)
      return value.map((v) => {
        const opt = field.options?.find((o) => o.id === v)
        return opt?.label ?? String(v)
      }).join(', ')
    }
    case FieldType.Date: {
      const d = dayjs(String(value))
      return d.isValid() ? d.format(field.dateFormat || 'YYYY-MM-DD') : String(value)
    }
    case FieldType.Checkbox:
      return value ? t('gallery.yes') : t('gallery.no')
    case FieldType.Number: {
      const num = Number(value)
      if (isNaN(num)) return String(value)
      return num.toLocaleString('zh-CN')
    }
    case FieldType.Currency: {
      const num = Number(value)
      if (isNaN(num)) return String(value)
      const sym = field.currencySymbol ?? '¥'
      return `${sym}${num.toLocaleString('zh-CN', { minimumFractionDigits: 2 })}`
    }
    case FieldType.RichText: {
      const tmp = document.createElement('div')
      tmp.innerHTML = String(value)
      const text = tmp.textContent || tmp.innerText || ''
      return text.length > 50 ? `${text.slice(0, 50)}...` : text
    }
    case FieldType.Link: {
      if (!Array.isArray(value)) return String(value)
      return value.map((item: any) => item?.title || item?.id || '').join(', ')
    }
    case FieldType.Lookup: {
      if (!Array.isArray(value)) return String(value)
      return value.map((v: any) => String(v ?? '')).join(', ')
    }
    case FieldType.Rollup:
      return String(value)
    default:
      return String(value)
  }
}

function getOptionColor(value: CellValue, field: FieldConfig): string | null {
  if (field.type !== FieldType.SingleSelect || !value) return null
  const opt = field.options?.find((o) => o.id === value)
  return opt?.color ?? null
}

function getProgressValue(value: CellValue): number {
  return value != null ? Number(value) : 0
}

function progressColor(val: number): string {
  if (val >= 90) return '#34c724'
  if (val >= 60) return '#4e83fd'
  if (val >= 30) return '#ff7d00'
  return '#f54a45'
}

function openDetail(recordId: string) {
  detailRecordId.value = recordId
  showDetail.value = true
}

function handleAddRecord() {
  tableStore.addRecord()
}

// ==================== Virtual Scrolling ====================
const galleryContainerRef = ref<HTMLElement | null>(null)
const galleryScrollTop = ref(0)
const galleryClientHeight = ref(600)
const galleryContainerWidth = ref(800)

const ROW_HEIGHT_EST = computed(() => (coverField.value ? 350 : 220))
const GALLERY_OVERSCAN = 2

let galleryResizeObserver: ResizeObserver | null = null

onMounted(() => {
  const el = galleryContainerRef.value
  if (el) {
    galleryContainerWidth.value = el.clientWidth
    galleryClientHeight.value = el.clientHeight
    galleryResizeObserver = new ResizeObserver(() => {
      galleryContainerWidth.value = galleryContainerRef.value?.clientWidth ?? 800
    })
    galleryResizeObserver.observe(el)
  }
})

onUnmounted(() => {
  galleryResizeObserver?.disconnect()
})

function handleGalleryScroll() {
  const el = galleryContainerRef.value
  if (!el) return
  galleryScrollTop.value = el.scrollTop
  galleryClientHeight.value = el.clientHeight

  const distanceToBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  if (distanceToBottom < 300 && !tableStore.loadingMore) {
    tableStore.loadMoreRecords()
  }
}

const galleryCols = computed(() => {
  const available = galleryContainerWidth.value - 40
  return Math.max(1, Math.floor((available + 16) / (264 + 16)))
})

const galleryRowCount = computed(() => Math.ceil((records.value.length + 1) / galleryCols.value))

const galleryVisibleRange = computed(() => {
  const rh = ROW_HEIGHT_EST.value
  const total = galleryRowCount.value
  if (total <= 5) return { startRow: 0, endRow: total }
  const startRaw = Math.floor(galleryScrollTop.value / rh)
  const visible = Math.ceil(galleryClientHeight.value / rh)
  return {
    startRow: Math.max(0, startRaw - GALLERY_OVERSCAN),
    endRow: Math.min(total, startRaw + visible + GALLERY_OVERSCAN),
  }
})

const topSpacerHeight = computed(() => galleryVisibleRange.value.startRow * ROW_HEIGHT_EST.value)
const bottomSpacerHeight = computed(() =>
  Math.max(0, (galleryRowCount.value - galleryVisibleRange.value.endRow) * ROW_HEIGHT_EST.value),
)

const visibleGalleryRecords = computed(() => {
  const { startRow, endRow } = galleryVisibleRange.value
  const cols = galleryCols.value
  const startIdx = startRow * cols
  const endIdx = Math.min(records.value.length, endRow * cols)
  return records.value.slice(startIdx, endIdx)
})

const showAddCard = computed(() => {
  const { endRow } = galleryVisibleRange.value
  return records.value.length < endRow * galleryCols.value
})
</script>

<template>
  <div ref="galleryContainerRef" class="gallery-container" @scroll="handleGalleryScroll">
    <div v-if="topSpacerHeight > 0" :style="{ height: topSpacerHeight + 'px' }" />
    <div class="gallery-grid">
      <div
        v-for="record in visibleGalleryRecords"
        :key="record.id"
        class="gallery-card"
        @click="openDetail(record.id)"
      >
        <!-- 封面图 -->
        <div v-if="coverField" class="card-cover">
          <img
            v-if="getCoverUrl(record)"
            :src="getCoverUrl(record)!"
            :alt="getTitle(record)"
            class="cover-img"
          />
          <div v-else class="cover-placeholder">
            <span class="placeholder-text">{{ getTitle(record).charAt(0) }}</span>
          </div>
        </div>

        <!-- 卡片内容 -->
        <div class="card-body">
          <!-- 标题 -->
          <div class="card-title">{{ getTitle(record) }}</div>

          <!-- 字段列表 -->
          <div class="card-fields">
            <div
              v-for="field in displayFields"
              :key="field.id"
              class="field-row"
            >
              <div class="field-label">
                <FieldIcon :type="field.type" :size="12" />
                <span>{{ field.name }}</span>
              </div>
              <div class="field-value">
                <!-- 单选标签 -->
                <template v-if="field.type === FieldType.SingleSelect && record.values[field.id]">
                  <ElTag
                    size="small"
                    :color="getOptionColor(record.values[field.id], field) ?? undefined"
                    effect="dark"
                    round
                    class="gallery-tag"
                  >
                    {{ formatFieldValue(record.values[field.id], field) }}
                  </ElTag>
                </template>

                <!-- 多选标签 -->
                <template v-else-if="field.type === FieldType.MultiSelect && Array.isArray(record.values[field.id])">
                  <div class="flex flex-wrap gap-1">
                    <ElTag
                      v-for="optId in (record.values[field.id] as string[]).slice(0, 3)"
                      :key="String(optId)"
                      size="small"
                      :color="getOptionColor(optId, field) ?? undefined"
                      effect="dark"
                      round
                      class="gallery-tag"
                    >
                      {{ formatFieldValue(optId, field) }}
                    </ElTag>
                    <ElTag
                      v-if="(record.values[field.id] as string[]).length > 3"
                      size="small"
                      round
                      class="gallery-tag"
                    >
                      +{{ (record.values[field.id] as string[]).length - 3 }}
                    </ElTag>
                  </div>
                </template>

                <!-- 进度 -->
                <template v-else-if="field.type === FieldType.Progress && record.values[field.id] != null">
                  <ElProgress
                    :percentage="getProgressValue(record.values[field.id])"
                    :stroke-width="6"
                    :color="progressColor(getProgressValue(record.values[field.id]))"
                    :show-text="true"
                    class="gallery-progress"
                  />
                </template>

                <!-- 评分 -->
                <template v-else-if="field.type === FieldType.Rating && record.values[field.id] != null">
                  <ElRate
                    :model-value="Number(record.values[field.id])"
                    disabled
                    :max="field.maxRating ?? 5"
                    class="gallery-rate"
                  />
                </template>

                <!-- 复选框 (switch) -->
                <template v-else-if="field.type === FieldType.Checkbox">
                  <ElSwitch
                    :model-value="!!record.values[field.id]"
                    disabled
                    size="small"
                  />
                </template>

                <!-- Link -->
                <template v-else-if="field.type === FieldType.Link && Array.isArray(record.values[field.id])">
                  <div class="flex flex-wrap gap-1">
                    <ElTag
                      v-for="item in (record.values[field.id] as any[]).slice(0, 3)"
                      :key="item.id"
                      size="small"
                      type="info"
                      round
                      class="gallery-tag"
                    >
                      {{ item.title || item.id }}
                    </ElTag>
                    <ElTag
                      v-if="(record.values[field.id] as any[]).length > 3"
                      size="small"
                      round
                      class="gallery-tag"
                    >
                      +{{ (record.values[field.id] as any[]).length - 3 }}
                    </ElTag>
                  </div>
                </template>

                <!-- Lookup -->
                <template v-else-if="field.type === FieldType.Lookup && Array.isArray(record.values[field.id])">
                  <div class="flex flex-wrap gap-1">
                    <ElTag
                      v-for="(v, i) in (record.values[field.id] as any[]).slice(0, 3)"
                      :key="i"
                      size="small"
                      type="info"
                      round
                      class="gallery-tag"
                    >
                      {{ v ?? '' }}
                    </ElTag>
                  </div>
                </template>

                <!-- 默认文本 -->
                <template v-else>
                  <span class="field-value-text">
                    {{ formatFieldValue(record.values[field.id], field) }}
                  </span>
                </template>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 新增卡片 -->
      <div v-if="showAddCard" class="gallery-card gallery-card-add" @click="handleAddRecord">
        <div class="add-content">
          <Plus class="add-icon" />
          <span class="add-text">{{ t('table.addRecord') }}</span>
        </div>
      </div>
    </div>
    <div v-if="bottomSpacerHeight > 0" :style="{ height: bottomSpacerHeight + 'px' }" />

    <RecordDetailDrawer v-model:visible="showDetail" :record-id="detailRecordId" />
  </div>
</template>

<style scoped>
.gallery-container {
  height: 100%;
  overflow: auto;
  padding: 20px;
  background: var(--el-bg-color-page, var(--zq-bg-primary));
}

.gallery-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(264px, 1fr));
  gap: 16px;
}

.gallery-card {
  border-radius: 8px;
  overflow: hidden;
  cursor: pointer;
  transition: box-shadow 0.2s, transform 0.15s;
  background: var(--el-bg-color, var(--zq-bg-cell));
  border: 1px solid var(--el-border-color-lighter);
}

.gallery-card:hover {
  box-shadow: 0 4px 12px rgb(0 0 0 / 8%);
  transform: translateY(-1px);
}

/* 封面图 */
.card-cover {
  width: 100%;
  height: 160px;
  overflow: hidden;
  background: var(--el-fill-color-light);
}

.cover-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.cover-placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--el-color-primary-light-9);
}

.placeholder-text {
  font-size: 36px;
  font-weight: 600;
  color: var(--el-color-primary);
  opacity: 0.5;
}

/* 卡片内容 */
.card-body {
  padding: 14px 16px 16px;
}

.card-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  line-height: 1.5;
  margin-bottom: 10px;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
}

/* 字段列表 */
.card-fields {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.field-row {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  min-height: 22px;
}

.field-label {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 80px;
  flex-shrink: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  line-height: 22px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.field-label span {
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.field-value {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  color: var(--el-text-color-primary);
  line-height: 22px;
}

.field-value-text {
  display: block;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.gallery-tag {
  border: none !important;
  color: #fff !important;
  max-width: 100%;
}

.gallery-tag :deep(.el-tag__content) {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.gallery-progress {
  width: 100%;
}

.gallery-progress :deep(.el-progress__text) {
  font-size: 11px !important;
  min-width: 30px;
}

.gallery-rate {
  height: 22px;
}

.gallery-rate :deep(.el-rate__icon) {
  font-size: 14px !important;
  margin-right: 2px;
}

/* 新增卡片 */
.gallery-card-add {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 160px;
  border: 1px dashed var(--el-border-color);
  background: transparent;
}

.gallery-card-add:hover {
  border-color: var(--el-color-primary);
  box-shadow: none;
  transform: none;
}

.add-content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: var(--el-text-color-placeholder);
}

.gallery-card-add:hover .add-content {
  color: var(--el-color-primary);
}

.add-icon {
  width: 24px;
  height: 24px;
}

.add-text {
  font-size: 13px;
}
</style>
