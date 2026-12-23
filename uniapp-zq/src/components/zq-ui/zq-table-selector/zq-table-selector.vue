<template>
  <view class="zq-table-selector">
    <!-- 已选数据标签列表 -->
    <view class="zq-table-selector__content" @click="handleOpen">
      <!-- 加载中状态 -->
      <view v-if="initialLoading" class="zq-table-selector__tags">
        <view class="zq-table-selector__tag zq-table-selector__loading-tag">
          <zq-loading :size="24" />
          <text class="zq-table-selector__tag-text">{{ t('common.loading') }}</text>
        </view>
      </view>
      <!-- 已选数据标签 -->
      <view v-else-if="selectedItems.length" class="zq-table-selector__tags">
        <view
          v-for="item in selectedItems"
          :key="item[valueField]"
          class="zq-table-selector__tag"
        >
          <zq-icon name="table-2" :size="16" color="var(--color-primary)" />
          <text class="zq-table-selector__tag-text">{{ getItemLabel(item) }}</text>
          <view
            v-if="!disabled && !readonly"
            class="zq-table-selector__tag-close"
            @click.stop="handleRemove(item[valueField])"
          >
            <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
          </view>
        </view>
      </view>
      <!-- 添加按钮 -->
      <view 
        v-if="!disabled && !readonly && (multiple || !selectedItems.length) && !initialLoading" 
        class="zq-table-selector__tag zq-table-selector__add"
      >
        <zq-icon name="plus" :size="20" color="var(--color-text-placeholder)" />
      </view>
      <!-- 占位符 -->
      <text v-if="!selectedItems.length && !initialLoading && (disabled || readonly)" class="zq-table-selector__placeholder">
        {{ placeholder || t('tableSelector.placeholder') }}
      </text>
    </view>

    <!-- 错误信息 -->
    <view v-if="error && errorMessage" class="zq-table-selector__error">
      <text>{{ errorMessage }}</text>
    </view>

    <!-- Popup 弹出层 -->
    <zq-popup
      v-model:show="popupVisible"
      position="bottom"
      round
      :custom-style="{ height: '90%' }"
    >
      <view class="zq-table-selector__popup">
        <!-- 头部 -->
        <view class="popup-header">
          <text class="popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ dialogTitle || t('tableSelector.selectData') }}</text>
          <view class="popup-header-right">
            <zq-loading v-if="loading && dataList.length === 0" :size="32" />
            <text v-else class="popup-confirm" @click="handleConfirm">{{ t('common.ok') }}</text>
          </view>
        </view>

        <!-- 搜索栏 -->
        <view class="popup-search">
          <zq-search-bar
            v-model="searchKeyword"
            :placeholder="t('tableSelector.searchPlaceholder')"
            @search="handleSearch"
            @clear="handleSearch"
          />
        </view>

        <!-- 已选数据（多选模式） -->
        <view v-if="multiple && tempSelected.length > 0" class="popup-selected">
          <view class="popup-selected-header">
            <text class="popup-selected-title">{{ t('form.selected') }} ({{ tempSelected.length }})</text>
            <text class="popup-selected-clear" @click="handleClearAll">{{ t('common.clear') }}</text>
          </view>
          <scroll-view scroll-x class="popup-selected-scroll">
            <view class="popup-selected-list">
              <view 
                v-for="item in tempSelected" 
                :key="item[valueField]" 
                class="popup-selected-tag"
              >
                <zq-icon name="table-2" :size="16" color="var(--color-primary)" />
                <text class="popup-selected-name">{{ getItemLabel(item) }}</text>
                <view class="popup-selected-remove" @click="handleRemoveTemp(item[valueField])">
                  <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
                </view>
              </view>
            </view>
          </scroll-view>
        </view>

        <!-- 数据列表 -->
        <scroll-view 
          scroll-y 
          class="popup-data-list"
          @scrolltolower="handleLoadMore"
        >
          <template v-if="loading && dataList.length === 0">
            <zq-skeleton v-for="i in 6" :key="i" :row="2" title />
          </template>
          <zq-empty v-else-if="dataList.length === 0" :description="t('common.noData')" />
          <template v-else>
            <view 
              v-for="item in dataList" 
              :key="item[valueField]" 
              class="popup-data-item"
              @click="handleItemClick(item)"
            >
              <view class="popup-data-info">
                <zq-icon name="table-2" :size="36" color="var(--color-primary)" />
                <view class="popup-data-detail">
                  <text class="popup-data-title">{{ getItemTitle(item) }}</text>
                  <text v-if="getItemSubtitle(item)" class="popup-data-subtitle">{{ getItemSubtitle(item) }}</text>
                </view>
              </view>
              <view class="popup-data-check">
                <zq-checkbox v-if="multiple" :model-value="isSelected(item[valueField])" />
                <zq-icon v-else-if="isSelected(item[valueField])" name="check" :size="18" color="var(--color-primary)" />
              </view>
            </view>
            <!-- 加载更多 -->
            <view v-if="loadingMore" class="popup-loading-more">
              <zq-loading :size="32" />
              <text class="popup-loading-text">{{ t('common.loading') }}</text>
            </view>
            <view v-else-if="!hasMore && dataList.length > 0" class="popup-no-more">
              <text class="popup-no-more-text">{{ t('common.noMoreData') }}</text>
            </view>
          </template>
        </scroll-view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { request } from '@/utils/request'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [String, Array],
    default: null
  },
  placeholder: {
    type: String,
    default: ''
  },
  // 数据源类型: static, dict, dataSource, formData
  dataSourceType: {
    type: String,
    default: 'static'
  },
  // 静态选项数据
  options: {
    type: Array,
    default: () => []
  },
  // 字典编码（dataSourceType = dict）
  dictCode: {
    type: String,
    default: ''
  },
  // 数据源编码（dataSourceType = dataSource）
  dataSourceCode: {
    type: String,
    default: ''
  },
  // 表单编码（dataSourceType = formData）
  formCode: {
    type: String,
    default: ''
  },
  // 值字段
  valueField: {
    type: String,
    default: 'value'
  },
  // 显示字段
  labelField: {
    type: String,
    default: 'label'
  },
  // 是否多选
  multiple: {
    type: Boolean,
    default: false
  },
  // 弹窗标题
  dialogTitle: {
    type: String,
    default: ''
  },
  // 显示列配置
  columns: {
    type: Array,
    default: () => []
  },
  // 搜索字段
  searchFields: {
    type: Array,
    default: () => []
  },
  // 是否禁用
  disabled: {
    type: Boolean,
    default: false
  },
  // 是否只读
  readonly: {
    type: Boolean,
    default: false
  },
  // 是否必填
  required: {
    type: Boolean,
    default: false
  },
  // 是否有错误
  error: {
    type: Boolean,
    default: false
  },
  // 错误信息
  errorMessage: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'select-item'])

// 弹窗状态
const popupVisible = ref(false)

// 数据列表
const dataList = ref([])
const loading = ref(false)
const loadingMore = ref(false)
const page = ref(1)
const pageSize = 20
const hasMore = ref(true)
const total = ref(0)

// 初始加载状态
const initialLoading = ref(false)

// 搜索关键词
const searchKeyword = ref('')

// 临时选中值（弹窗内使用）
const tempSelectedValues = ref(new Set())
// 选中项信息映射
const selectedItemsMap = ref(new Map())

// 已选数据列表
const selectedItems = computed(() => {
  if (!props.modelValue) return []
  const values = Array.isArray(props.modelValue) ? props.modelValue : [props.modelValue]
  return values.map(v => selectedItemsMap.value.get(String(v))).filter(Boolean)
})

// 临时选中的数据列表（用于弹窗内显示）
const tempSelected = computed(() => {
  return [...tempSelectedValues.value].map(v => selectedItemsMap.value.get(v)).filter(Boolean)
})

// 实际使用的显示字段
const effectiveDisplayFields = computed(() => {
  if (props.columns && props.columns.length > 0) {
    return props.columns.slice(0, 3).map(col => ({
      field: col.field,
      label: col.label
    }))
  }
  return [{ field: props.labelField, label: '' }]
})

// 检查是否选中
function isSelected(value) {
  return tempSelectedValues.value.has(String(value))
}

// 获取显示标签
function getItemLabel(item) {
  if (!item) return ''
  if (props.labelField && item[props.labelField]) {
    return item[props.labelField]
  }
  const fallbackFields = ['name', 'label', 'title', 'text']
  for (const field of fallbackFields) {
    if (item[field]) {
      return item[field]
    }
  }
  return item[props.valueField] || ''
}

// 获取列表项的主标题
function getItemTitle(item) {
  if (!item) return ''
  const fields = effectiveDisplayFields.value
  if (fields.length > 0) {
    const firstField = fields[0].field
    if (item[`${firstField}_name`]) {
      return item[`${firstField}_name`]
    }
    return item[firstField] || ''
  }
  return getItemLabel(item)
}

// 获取列表项的副标题
function getItemSubtitle(item) {
  if (!item) return ''
  const fields = effectiveDisplayFields.value
  if (fields.length <= 1) return ''
  
  const subtitles = []
  for (let i = 1; i < fields.length; i++) {
    const fieldConfig = fields[i]
    const field = fieldConfig.field
    let value = item[`${field}_name`] || item[field]
    if (value !== undefined && value !== null && value !== '') {
      const label = fieldConfig.label || field
      subtitles.push(`${label}: ${value}`)
    }
  }
  return subtitles.join(' | ')
}

// 初始化选中值
watch(
  () => props.modelValue,
  async (val) => {
    if (val) {
      const values = Array.isArray(val) ? val : [val]
      const missingValues = values.filter(v => !selectedItemsMap.value.has(String(v)))
      if (missingValues.length > 0) {
        initialLoading.value = true
        await loadInitialLabels(missingValues)
        initialLoading.value = false
      }
    } else {
      selectedItemsMap.value.clear()
    }
  },
  { immediate: true }
)

// 加载初始值对应的标签信息
async function loadInitialLabels(values) {
  try {
    const stringValues = values.map(String)
    
    if (props.dataSourceType === 'static' || props.options?.length > 0) {
      // 静态数据
      for (const item of props.options) {
        const value = String(item[props.valueField])
        if (stringValues.includes(value)) {
          selectedItemsMap.value.set(value, item)
        }
      }
    } else if (props.dataSourceType === 'formData' && props.formCode) {
      // 表单数据
      const ids = stringValues.join(',')
      const response = await request({
        url: `/api/core/form-data/${props.formCode}/list`,
        method: 'GET',
        data: {
          [`filter_${props.valueField}`]: ids,
          pageSize: stringValues.length
        }
      })
      const data = response?.items || []
      for (const item of data) {
        const value = String(item[props.valueField])
        selectedItemsMap.value.set(value, item)
      }
    } else if (props.dataSourceType === 'dict' && props.dictCode) {
      // 字典数据
      const response = await request({
        url: `/api/core/dict_item/by/dict_code/${props.dictCode}`,
        method: 'GET'
      })
      const data = response || []
      for (const item of data) {
        const value = String(item[props.valueField])
        if (stringValues.includes(value)) {
          selectedItemsMap.value.set(value, item)
        }
      }
    } else if (props.dataSourceType === 'dataSource' && props.dataSourceCode) {
      // 数据源
      const response = await request({
        url: `/api/core/data-source/execute/${props.dataSourceCode}`,
        method: 'GET'
      })
      const data = Array.isArray(response) ? response : response?.list || response?.data || []
      for (const item of data) {
        const value = String(item[props.valueField])
        if (stringValues.includes(value)) {
          selectedItemsMap.value.set(value, item)
        }
      }
    }
  } catch (error) {
    console.error('加载初始标签失败:', error)
  }
}

// 打开弹窗
function handleOpen() {
  if (props.disabled || props.readonly) return
  
  // 初始化临时选中值
  if (props.modelValue) {
    const values = Array.isArray(props.modelValue) ? props.modelValue : [props.modelValue]
    tempSelectedValues.value = new Set(values.map(String))
  } else {
    tempSelectedValues.value = new Set()
  }
  
  popupVisible.value = true
  resetAndLoad()
}

// 重置并加载数据
async function resetAndLoad() {
  page.value = 1
  hasMore.value = true
  dataList.value = []
  await loadData()
}

// 加载数据
async function loadData() {
  const isFirstPage = page.value === 1
  if (isFirstPage) {
    loading.value = true
  } else {
    loadingMore.value = true
  }
  
  try {
    let data = []
    let totalCount = 0
    
    if (props.dataSourceType === 'static' || props.options?.length > 0) {
      // 静态数据
      let staticData = [...(props.options || [])]
      if (searchKeyword.value) {
        const keyword = searchKeyword.value.toLowerCase()
        staticData = staticData.filter(item => {
          const label = String(item[props.labelField] || '').toLowerCase()
          const value = String(item[props.valueField] || '').toLowerCase()
          return label.includes(keyword) || value.includes(keyword)
        })
      }
      data = staticData
      totalCount = staticData.length
      hasMore.value = false
    } else if (props.dataSourceType === 'formData' && props.formCode) {
      // 表单数据
      const params = {
        page: page.value,
        pageSize: pageSize
      }
      if (searchKeyword.value) {
        const searchField = props.searchFields?.length > 0 ? props.searchFields[0] : props.labelField
        params[`${searchField}__like`] = searchKeyword.value
      }
      const response = await request({
        url: `/api/core/form-data/${props.formCode}/list`,
        method: 'GET',
        data: params
      })
      data = response?.items || []
      totalCount = response?.total || 0
    } else if (props.dataSourceType === 'dict' && props.dictCode) {
      // 字典数据
      const response = await request({
        url: `/api/core/dict_item/by/dict_code/${props.dictCode}`,
        method: 'GET'
      })
      data = response || []
      totalCount = data.length
      hasMore.value = false
    } else if (props.dataSourceType === 'dataSource' && props.dataSourceCode) {
      // 数据源
      const response = await request({
        url: `/api/core/data-source/execute/${props.dataSourceCode}`,
        method: 'GET'
      })
      data = Array.isArray(response) ? response : response?.list || response?.data || []
      totalCount = data.length
      hasMore.value = false
    }
    
    if (isFirstPage) {
      dataList.value = data
    } else {
      dataList.value = [...dataList.value, ...data]
    }
    
    total.value = totalCount
    
    // 更新 selectedItemsMap
    for (const item of data) {
      const value = String(item[props.valueField])
      if (tempSelectedValues.value.has(value)) {
        selectedItemsMap.value.set(value, item)
      }
    }
    
    if (props.dataSourceType === 'formData') {
      hasMore.value = dataList.value.length < totalCount
    }
  } catch (error) {
    console.error('加载数据失败:', error)
    uni.showToast({ title: t('common.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
    loadingMore.value = false
  }
}

// 加载更多
function handleLoadMore() {
  if (loading.value || loadingMore.value || !hasMore.value) return
  page.value++
  loadData()
}

// 搜索
function handleSearch() {
  resetAndLoad()
}

// 点击项
function handleItemClick(item) {
  const value = String(item[props.valueField])
  
  if (props.multiple) {
    if (tempSelectedValues.value.has(value)) {
      tempSelectedValues.value.delete(value)
    } else {
      tempSelectedValues.value.add(value)
      selectedItemsMap.value.set(value, item)
    }
    tempSelectedValues.value = new Set(tempSelectedValues.value)
  } else {
    if (tempSelectedValues.value.has(value)) {
      tempSelectedValues.value.clear()
    } else {
      tempSelectedValues.value = new Set([value])
      selectedItemsMap.value.clear()
      selectedItemsMap.value.set(value, item)
    }
  }
}

// 移除已选项
function handleRemove(value) {
  if (props.disabled || props.readonly) return
  
  const stringValue = String(value)
  const values = Array.isArray(props.modelValue) ? [...props.modelValue] : [props.modelValue]
  const index = values.findIndex(v => String(v) === stringValue)
  if (index > -1) {
    values.splice(index, 1)
    selectedItemsMap.value.delete(stringValue)
    
    const result = props.multiple ? values : (values[0] || null)
    emit('update:modelValue', result)
    emit('change', result)
    emitSelectItem()
  }
}

// 移除临时选中项
function handleRemoveTemp(value) {
  const stringValue = String(value)
  tempSelectedValues.value.delete(stringValue)
  tempSelectedValues.value = new Set(tempSelectedValues.value)
}

// 清空所有临时选中
function handleClearAll() {
  tempSelectedValues.value = new Set()
}

// 取消
function handleCancel() {
  popupVisible.value = false
}

// 确认
function handleConfirm() {
  const values = [...tempSelectedValues.value]
  const result = props.multiple ? values : (values[0] || null)
  
  emit('update:modelValue', result)
  emit('change', result)
  emitSelectItem()
  
  popupVisible.value = false
}

// 触发 select-item 事件
function emitSelectItem() {
  // 使用 tempSelected 而不是 selectedItems，因为此时 modelValue 可能还没更新
  const items = tempSelected.value
  if (props.multiple) {
    emit('select-item', items.length > 0 ? items : undefined)
  } else {
    emit('select-item', items[0] || undefined)
  }
}
</script>

<style lang="scss" scoped>
.zq-table-selector {
  width: 100%;
}

.zq-table-selector__content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16rpx;
  min-height: 48rpx;
}

.zq-table-selector__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}

.zq-table-selector__tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 28rpx;
  gap: 8rpx;
}

.zq-table-selector__loading-tag {
  background-color: var(--color-bg-page);
}

.zq-table-selector__tag-text {
  font-size: 26rpx;
  color: var(--color-text-primary);
  max-width: 200rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-table-selector__tag-close {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 4rpx;
}

.zq-table-selector__add {
  background-color: var(--color-bg-page);
  border: 2rpx dashed var(--color-border);
  width: 60rpx;
  justify-content: center;
}

.zq-table-selector__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

.zq-table-selector__error {
  padding: 8rpx 0;
  font-size: 24rpx;
  color: var(--color-error);
}

// 弹窗样式
.zq-table-selector__popup {
  height: 100%;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-card);
}

.popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
  font-weight: 500;
}

.popup-header-right {
  display: flex;
  align-items: center;
  min-width: 80rpx;
  justify-content: flex-end;
}

.popup-search {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
}

.popup-selected {
  padding: 16rpx 24rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-selected-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16rpx;
}

.popup-selected-title {
  font-size: 26rpx;
  color: var(--color-text-secondary);
}

.popup-selected-clear {
  font-size: 26rpx;
  color: var(--color-primary);
}

.popup-selected-scroll {
  white-space: nowrap;
}

.popup-selected-list {
  display: inline-flex;
  gap: 16rpx;
}

.popup-selected-tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 8rpx;
  gap: 8rpx;
}

.popup-selected-name {
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.popup-selected-remove {
  padding: 4rpx;
}

.popup-data-list {
  flex: 1;
  height: 0;
  background-color: var(--color-bg-card);
}

.popup-data-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20rpx 24rpx;
  border-bottom: 1rpx solid var(--color-divider);
  
  &:active {
    background-color: var(--color-bg-page);
  }
}

.popup-data-info {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
  gap: 16rpx;
}

.popup-data-detail {
  flex: 1;
  min-width: 0;
}

.popup-data-title {
  font-size: 28rpx;
  color: var(--color-text-primary);
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popup-data-subtitle {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-top: 8rpx;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popup-data-check {
  margin-left: 16rpx;
}

.popup-loading-more {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24rpx;
  gap: 12rpx;
}

.popup-loading-text {
  font-size: 24rpx;
  color: var(--color-text-secondary);
}

.popup-no-more {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24rpx;
}

.popup-no-more-text {
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}
</style>
