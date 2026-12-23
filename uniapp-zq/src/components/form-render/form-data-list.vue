<template>
  <view class="form-data-list" :style="themeVars">
    <!-- 工具栏自定义按钮 -->
    <view v-if="toolbarCustomButtons.length" class="form-data-list__toolbar">
      <scroll-view scroll-x class="form-data-list__toolbar-scroll">
        <view class="form-data-list__toolbar-inner">
          <zq-button
            v-for="btn in toolbarCustomButtons"
            :key="btn.id"
            :type="btn.type || 'default'"
            size="small"
            :plain="btn.plain !== false"
            @click="handleCustomButton(btn)"
          >
            {{ btn.name }}
          </zq-button>
        </view>
      </scroll-view>
    </view>

    <!-- 搜索栏 -->
    <view v-if="showSearch" class="form-data-list__search">
      <zq-search-bar
        v-model="searchKeyword"
        :placeholder="t('form.searchPlaceholder')"
        @search="handleSearch"
        @clear="handleSearch"
      />
    </view>

    <!-- 加载状态 -->
    <view v-if="loading && !dataList.length" class="form-data-list__loading">
      <zq-loading />
    </view>

    <!-- 空状态 -->
    <view v-else-if="!dataList.length" class="form-data-list__empty">
      <zq-empty :description="t('form.noData')" />
    </view>

    <!-- 数据列表 -->
    <scroll-view
      v-else
      class="form-data-list__scroll"
      scroll-y
      :refresher-enabled="enableRefresh"
      :refresher-triggered="refreshing"
      @refresherrefresh="handleRefresh"
      @scrolltolower="handleLoadMore"
    >
      <view class="form-data-list__content">
        <zq-card
          v-for="item in dataList"
          :key="item.id"
          class="form-data-list__card"
          @click="handleItemClick(item)"
        >
          <view class="form-data-list__card-body">
            <view class="form-data-list__card-title">
              <text class="form-data-list__card-title-text">
                {{ getDisplayTitle(item) }}
              </text>
              <zq-tag v-if="getStatusTag(item)" :type="getStatusTag(item).type" size="small">
                {{ getStatusTag(item).label }}
              </zq-tag>
            </view>
            <view v-if="getDisplayDesc(item)" class="form-data-list__card-desc">
              <text>{{ getDisplayDesc(item) }}</text>
            </view>
            <view class="form-data-list__card-footer">
              <text class="form-data-list__card-time">
                {{ formatTime(item.sys_create_datetime) }}
              </text>
            </view>
          </view>
          <template v-if="hasRowActions(item)" #footer>
            <list-row-actions
              :custom-buttons="getVisibleRowCustomButtons(item)"
              :sub-table-buttons="getVisibleSubTableButtons(item)"
              :show-view="effectiveButtons.showView"
              :show-edit="effectiveButtons.showEdit"
              :show-delete="effectiveButtons.showDelete"
              :sub-table-label="t('form.subTableData')"
              @custom="(btn) => handleCustomButton(btn, item)"
              @sub-table="(btn) => handleSubTableButton(btn, item)"
              @view="handleView(item)"
              @edit="handleEdit(item)"
              @delete="handleDelete(item)"
            />
          </template>
        </zq-card>
      </view>

      <view v-if="hasMore" class="form-data-list__load-more">
        <zq-loading v-if="loadingMore" size="small" />
        <text v-else class="form-data-list__load-more-text">{{ t('form.loadMore') }}</text>
      </view>
      <view v-else-if="dataList.length" class="form-data-list__no-more">
        <text>{{ t('form.noMoreData') }}</text>
      </view>
    </scroll-view>

    <!-- 新增按钮（受列表属性 + 权限控制） -->
    <view v-if="effectiveButtons.showAdd" class="form-data-list__fab" @click="handleAdd">
      <zq-icon name="plus" :size="24" color="var(--color-white, #ffffff)" />
    </view>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import {
  useListButtons,
  resolveCardFieldKey,
  executeListCustomButton,
  openSubTableList,
} from '@/composables/useListConfig'
import {
  getFormDataListApi,
  deleteFormDataApi,
  getFormPermissionsApi,
} from '@/api/form'
import { useUserStore } from '@/stores/user'
import {
  buildDefaultFiltersQueryParam,
  getDefaultFilterContext,
} from '@/utils/default-filter-helpers'
import { useFileNameCache } from '@/composables/useFileNameCache'
import { parseListLikeValue } from '@/utils/parse-list-like-value'

const { t } = useI18n()
const { themeVars } = useTheme()
const userStore = useUserStore()

const props = defineProps({
  formCode: {
    type: String,
    required: true,
  },
  formMeta: {
    type: Object,
    default: () => ({}),
  },
  showSearch: {
    type: Boolean,
    default: true,
  },
  enableRefresh: {
    type: Boolean,
    default: true,
  },
  pageSize: {
    type: Number,
    default: 20,
  },
})

const emit = defineEmits(['add', 'view', 'edit', 'delete', 'loaded'])

const loading = ref(false)
const loadingMore = ref(false)
const refreshing = ref(false)
const dataList = ref([])
const total = ref(0)
const page = ref(1)
const searchKeyword = ref('')
const permissions = ref({
  view: false,
  add: false,
  edit: false,
  delete: false,
  export: false,
  import: false,
})

const listConfig = computed(() => props.formMeta?.list_config || {})

const {
  effectiveButtons,
  toolbarCustomButtons,
  getVisibleRowCustomButtons,
  getVisibleSubTableButtons,
} = useListButtons(listConfig, permissions)

const hasMore = computed(() => dataList.value.length < total.value)

const { getCachedFileNames, prefetchFileNamesForItems } = useFileNameCache()

const displayColumns = computed(() => {
  const columns = listConfig.value.columns || []
  return columns.filter((col) => col.showInList !== false)
})

function getFieldDisplayValue(item, field, col = null) {
  if (!item || !field) return ''
  if (
    col?.displayField &&
    item[col.displayField] !== undefined &&
    item[col.displayField] !== null &&
    item[col.displayField] !== ''
  ) {
    const displayValue = item[col.displayField]
    return Array.isArray(displayValue)
      ? displayValue.filter((v) => v !== null && v !== '').join(', ')
      : String(displayValue)
  }
  const labelField = `${field}_label`
  if (item[labelField] !== undefined && item[labelField] !== null && item[labelField] !== '') {
    return Array.isArray(item[labelField])
      ? item[labelField].filter((v) => v !== null && v !== '').join(', ')
      : String(item[labelField])
  }
  const nameField = `${field}_name`
  if (item[nameField] !== undefined && item[nameField] !== null && item[nameField] !== '') {
    return Array.isArray(item[nameField])
      ? item[nameField].filter((v) => v !== null && v !== '').join(', ')
      : String(item[nameField])
  }
  const value = item[field]
  if (value === null || value === undefined || value === '') return ''
  if (col?.originalComponent === 'file-selector') {
    const cached = getCachedFileNames(value)
    if (cached) return cached
    const ids = parseListLikeValue(value)
    return ids.length ? ids.join(', ') : ''
  }
  if (Array.isArray(value)) {
    return value.filter((v) => v !== null && v !== '').join(', ')
  }
  return String(value)
}

function getDisplayTitle(item) {
  const titleKey = resolveCardFieldKey(listConfig.value.cardFields?.title)
  if (titleKey) {
    const titleCol = displayColumns.value.find((c) => c.field === titleKey)
    const value = getFieldDisplayValue(item, titleKey, titleCol)
    if (value) return value
  }
  const firstCol = displayColumns.value[0]
  if (firstCol) {
    return getFieldDisplayValue(item, firstCol.field, firstCol) || item.id
  }
  return item.name || item.title || item.id
}

function getDisplayDesc(item) {
  const descKey = resolveCardFieldKey(listConfig.value.cardFields?.description)
  if (descKey) {
    const descCol = displayColumns.value.find((c) => c.field === descKey)
    const value = getFieldDisplayValue(item, descKey, descCol)
    if (value) return value
  }
  if (item.description) return item.description
  return ''
}

function getStatusTag(item) {
  const statusKey = resolveCardFieldKey(listConfig.value.cardFields?.status)
  if (!statusKey || !item[statusKey]) return null
  const statusMap = {
    draft: { type: 'info', label: t('form.statusDraft') },
    pending: { type: 'warning', label: t('form.statusPending') },
    approved: { type: 'success', label: t('form.statusApproved') },
    rejected: { type: 'danger', label: t('form.statusRejected') },
    completed: { type: 'success', label: t('form.statusCompleted') },
  }
  return statusMap[item[statusKey]] || null
}

function formatTime(datetime) {
  if (!datetime) return ''
  let dateStr = datetime
  if (typeof datetime === 'string' && datetime.includes('-')) {
    dateStr = datetime.replace(/-/g, '/')
  }
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return datetime
  const now = new Date()
  if (date.getDate() === now.getDate() && date.getMonth() === now.getMonth()) {
    return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  }
  return `${date.getMonth() + 1}-${date.getDate()} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function hasRowActions(item) {
  return (
    effectiveButtons.value.showView ||
    effectiveButtons.value.showEdit ||
    effectiveButtons.value.showDelete ||
    getVisibleRowCustomButtons(item).length > 0 ||
    getVisibleSubTableButtons(item).length > 0
  )
}

async function loadPermissions() {
  try {
    const res = await getFormPermissionsApi(props.formCode)
    permissions.value = res
  } catch (e) {
    console.error('加载权限失败:', e)
    permissions.value = { view: true, add: false, edit: false, delete: false }
  }
}

async function loadData(isRefresh = false) {
  if (isRefresh) {
    page.value = 1
    refreshing.value = true
  } else if (page.value === 1) {
    loading.value = true
  } else {
    loadingMore.value = true
  }

  try {
    const params = {
      page: page.value,
      pageSize: props.pageSize,
    }

    Object.assign(
      params,
      buildDefaultFiltersQueryParam(listConfig.value.table, getDefaultFilterContext(userStore)),
    )

    if (searchKeyword.value) {
      const firstCol = displayColumns.value[0]
      if (firstCol) {
        params[`${firstCol.field}__like`] = searchKeyword.value
      }
    }

    const res = await getFormDataListApi(props.formCode, params)

    if (isRefresh || page.value === 1) {
      dataList.value = res.items || []
    } else {
      dataList.value = [...dataList.value, ...(res.items || [])]
    }
    total.value = res.total || 0
    await prefetchFileNamesForItems(dataList.value, displayColumns.value)
    emit('loaded', { items: dataList.value, total: total.value })
  } catch (e) {
    console.error('加载数据失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
    loadingMore.value = false
    refreshing.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadData()
}

function handleRefresh() {
  loadData(true)
}

function handleLoadMore() {
  if (loadingMore.value || !hasMore.value) return
  page.value++
  loadData()
}

function handleItemClick(item) {
  if (effectiveButtons.value.showView) {
    handleView(item)
  } else if (effectiveButtons.value.showEdit) {
    handleEdit(item)
  }
}

function handleView(item) {
  emit('view', item)
}

function handleEdit(item) {
  emit('edit', item)
}

async function handleDelete(item) {
  try {
    await new Promise((resolve, reject) => {
      uni.showModal({
        title: t('common.confirm'),
        content: t('form.deleteConfirm'),
        success: (res) => {
          if (res.confirm) resolve()
          else reject(new Error('cancel'))
        },
        fail: reject,
      })
    })

    uni.showLoading({ title: '' })
    await deleteFormDataApi(props.formCode, item.id)
    uni.hideLoading()
    uni.showToast({ title: t('form.deleteSuccess'), icon: 'success' })
    loadData(true)
    emit('delete', item)
  } catch (e) {
    uni.hideLoading()
    if (e.message !== 'cancel') {
      uni.showToast({ title: t('form.deleteFailed'), icon: 'none' })
    }
  }
}

function handleAdd() {
  emit('add')
}

function handleCustomButton(btn, row = null) {
  executeListCustomButton(btn, row, {
    t,
    formCode: props.formCode,
    onReload: () => loadData(true),
  })
}

function handleSubTableButton(btn, row) {
  openSubTableList(btn, row, { t })
}

function refresh() {
  loadData(true)
}

defineExpose({
  refresh,
  loadData,
})

watch(
  () => props.formCode,
  () => {
    if (props.formCode) {
      loadPermissions()
      loadData()
    }
  },
  { immediate: true },
)

onMounted(() => {
  if (props.formCode) {
    loadPermissions()
    loadData()
  }
})
</script>

<style lang="scss" scoped>
.form-data-list {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-page);
}

.form-data-list__toolbar {
  flex-shrink: 0;
  padding: 12rpx 24rpx 0;
  background-color: var(--color-bg-card);
}

.form-data-list__toolbar-scroll {
  white-space: nowrap;
}

.form-data-list__toolbar-inner {
  display: inline-flex;
  gap: 16rpx;
  padding-bottom: 12rpx;
}

.form-data-list__search {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
}

.form-data-list__loading,
.form-data-list__empty {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400rpx;
}

.form-data-list__scroll {
  flex: 1;
  height: 0;
}

.form-data-list__content {
  padding: 16rpx 24rpx;
}

.form-data-list__card {
  margin-bottom: 16rpx;
}

.form-data-list__card-body {
  padding: 8rpx 0;
}

.form-data-list__card-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12rpx;
}

.form-data-list__card-title-text {
  font-size: 30rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.form-data-list__card-desc {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 12rpx;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.form-data-list__card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.form-data-list__card-time {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

:deep(.list-row-actions) {
  width: 100%;
  justify-content: flex-end;
}

.form-data-list__load-more,
.form-data-list__no-more {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 24rpx;
}

.form-data-list__load-more-text {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.form-data-list__no-more text {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
}

.form-data-list__fab {
  position: fixed;
  right: 32rpx;
  bottom: calc(env(safe-area-inset-bottom) + 120rpx);
  width: 100rpx;
  height: 100rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  justify-content: center;
  align-items: center;
  box-shadow: 0 4rpx 16rpx rgba(0, 0, 0, 0.2);
}
</style>
