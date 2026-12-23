<template>
  <view class="page" :style="themeVars">
    <zq-navbar :title="formName || t('form.list')" show-back />

    <!-- 工具栏自定义按钮 -->
    <view v-if="toolbarCustomButtons.length" class="list-toolbar">
      <scroll-view scroll-x class="list-toolbar__scroll">
        <view class="list-toolbar__inner">
          <zq-button
            v-for="btn in toolbarCustomButtons"
            :key="btn.id"
            :type="btn.type || 'default'"
            size="small"
            plain
            @click="handleCustomButton(btn)"
          >
            {{ btn.name }}
          </zq-button>
        </view>
      </scroll-view>
    </view>

    <!-- 搜索和筛选栏 -->
    <view class="toolbar">
      <view class="toolbar__search">
        <zq-search-bar
          v-model="searchKeyword"
          :placeholder="t('form.searchPlaceholder')"
          @search="handleSearch"
          @clear="handleSearch"
        />
      </view>
      <view v-if="hasQueryFields" class="toolbar__filter" @click="showFilter = true">
        <zq-badge :value="activeFilterCount" :max="9" type="primary">
          <zq-icon name="filter" :size="18" :color="hasActiveFilter ? 'var(--color-primary)' : 'var(--color-text-secondary)'" />
        </zq-badge>
      </view>
    </view>

    <!-- 加载状态 -->
    <view v-if="loading && !dataList.length" class="loading-state">
      <zq-loading type="zq" vertical :text="t('common.loading')" />
    </view>

    <!-- 空状态 -->
    <view v-else-if="!dataList.length" class="empty-state">
      <zq-empty :description="t('form.noData')" />
    </view>

    <!-- 数据列表 -->
    <scroll-view
      v-else
      class="data-scroll"
      scroll-y
      :refresher-enabled="true"
      :refresher-triggered="refreshing"
      @refresherrefresh="handleRefresh"
      @scrolltolower="handleLoadMore"
    >
      <view class="data-list">
        <view
          v-for="item in dataList"
          :key="item.id"
          class="data-card"
          @click="handleItemClick(item)"
        >
          <view class="data-card__content">
            <!-- 用户头像（如果第一列是用户字段且配置了显示头像） -->
            <view v-if="shouldShowAvatar" class="data-card__avatar">
              <zq-user-avatar
                :user-id="getAvatarUserId(item)"
                :name="getDisplayTitle(item)"
                :size="80"
                :font-size="28"
                :auto-load="true"
                :show-name="false"
                :clickable="false"
              />
            </view>
            
            <view class="data-card__main">
              <view class="data-card__header">
                <text class="data-card__title">{{ getDisplayTitle(item) }}</text>
                <zq-tag v-if="getStatusTag(item)" :type="getStatusTag(item).type" size="small">
                  {{ getStatusTag(item).label }}
                </zq-tag>
              </view>
              <view v-if="getDisplayDesc(item)" class="data-card__desc">
                <text>{{ getDisplayDesc(item) }}</text>
              </view>
              <view class="data-card__footer">
                <text class="data-card__time">{{ formatTime(item.sys_create_datetime) }}</text>
                <list-row-actions
                  v-if="hasRowActions(item)"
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
              </view>
            </view>
          </view>
        </view>
      </view>

      <!-- 加载更多 -->
      <view v-if="hasMore" class="load-more">
        <zq-loading v-if="loadingMore" type="zq" />
        <text v-else class="load-more__text">{{ t('form.loadMore') }}</text>
      </view>
      <view v-else-if="dataList.length" class="no-more">
        <text class="no-more__text">{{ t('form.noMoreData') }}</text>
      </view>
    </scroll-view>

    <!-- 新增按钮（列表属性 + 权限） -->
    <view v-if="effectiveButtons.showAdd" class="fab" @click="handleAdd">
      <zq-icon name="plus" :size="24" color="var(--color-white, #ffffff)" />
    </view>

    <!-- 筛选弹窗 -->
    <zq-popup v-model:show="showFilter" position="right" width="85%">
      <view class="filter-panel">
        <view class="filter-panel__header">
          <text class="filter-panel__title">{{ t('form.filter') }}</text>
          <view class="filter-panel__actions">
            <text class="filter-panel__reset" @click="handleResetFilter">{{ t('common.reset') }}</text>
            <text class="filter-panel__close" @click="showFilter = false">
              <zq-icon name="x" :size="20" color="var(--color-text-secondary)" />
            </text>
          </view>
        </view>
        
        <!-- 已选筛选条件标签 -->
        <view v-if="activeFilterCount > 0" class="filter-tags">
          <scroll-view class="filter-tags__scroll" scroll-x>
            <view class="filter-tags__list">
              <zq-tag
                v-for="tag in activeFilterTags"
                :key="tag.field"
                type="primary"
                plain
                round
                closeable
                @close="handleRemoveFilter(tag.field)"
              >
                {{ tag.label }}: {{ tag.value }}
              </zq-tag>
            </view>
          </scroll-view>
        </view>
        
        <scroll-view class="filter-panel__body" scroll-y>
          <view v-for="field in queryFields" :key="field.field" class="filter-item">
            <!-- Input 输入框 -->
            <template v-if="getFilterComponentType(field) === 'input'">
              <view class="filter-item__label">{{ field.label }}</view>
              <zq-input
                v-model="filterValues[field.field]"
                :placeholder="t('form.pleaseInput')"
                clearable
                :border="false"
              />
            </template>
            
            <!-- Select 下拉选择 -->
            <template v-else-if="getFilterComponentType(field) === 'select'">
              <zq-selector
                v-model="filterValues[field.field]"
                :label="field.label"
                :placeholder="t('form.pleaseSelect')"
                :options="field.options || []"
                :multiple="field.multiple || field.type === 'in'"
                :filterable="(field.options || []).length > 10"
                :border="false"
              />
            </template>
            
            <!-- Date 日期选择 -->
            <template v-else-if="getFilterComponentType(field) === 'date'">
              <template v-if="field.type === 'range'">
                <!-- 日期范围选择 -->
                <view class="filter-item__label">{{ field.label }}</view>
                <view class="filter-date-range">
                  <zq-date-picker
                    v-model="filterValues[field.field + '_start']"
                    :placeholder="t('form.startDate')"
                    :max="filterValues[field.field + '_end']"
                    :border="false"
                  />
                  <text class="filter-date-range__separator">{{ t('form.to') }}</text>
                  <zq-date-picker
                    v-model="filterValues[field.field + '_end']"
                    :placeholder="t('form.endDate')"
                    :min="filterValues[field.field + '_start']"
                    :border="false"
                  />
                </view>
              </template>
              <template v-else>
                <!-- 单日期选择 -->
                <zq-date-picker
                  v-model="filterValues[field.field]"
                  :label="field.label"
                  :placeholder="t('form.pleaseSelect')"
                  :border="false"
                />
              </template>
            </template>
            
            <!-- User 用户选择器 -->
            <template v-else-if="getFilterComponentType(field) === 'user'">
              <zq-user-selector
                v-model="filterValues[field.field]"
                :label="field.label"
                :placeholder="t('form.selectUser')"
                :multiple="true"
                :border="false"
              />
            </template>
            
            <!-- Dept 部门选择器 -->
            <template v-else-if="getFilterComponentType(field) === 'dept'">
              <zq-dept-selector
                v-model="filterValues[field.field]"
                :label="field.label"
                :placeholder="t('form.selectDept')"
                :multiple="true"
                :border="false"
              />
            </template>
            
            <!-- 默认 Input -->
            <template v-else>
              <view class="filter-item__label">{{ field.label }}</view>
              <zq-input
                v-model="filterValues[field.field]"
                :placeholder="t('form.pleaseInput')"
                clearable
                :border="false"
              />
            </template>
          </view>
        </scroll-view>
        
        <view class="filter-panel__footer">
          <zq-button type="default" block @click="handleResetFilter">{{ t('common.reset') }}</zq-button>
          <zq-button type="primary" block @click="handleApplyFilter">{{ t('form.applyFilter') }}</zq-button>
        </view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { useI18n } from 'vue-i18n'
import { useTheme } from '@/composables/useTheme'
import {
  useListButtons,
  resolveCardFieldKey,
  executeListCustomButton,
  openSubTableList,
} from '@/composables/useListConfig'
import {
  getFormByCodeApi,
  getFormDataListApi,
  deleteFormDataApi,
  getFormPermissionsApi,
} from '@/api/form'
import { useUserStore } from '@/stores/user'
import {
  buildDefaultFiltersQueryParam,
  getDefaultFilterContext,
} from '@/utils/default-filter-helpers'

const { t } = useI18n()
const { themeVars } = useTheme()
const userStore = useUserStore()

// 路由参数
const formCode = ref('')
const formName = ref('')
const subTableFilterField = ref('')
const subTableFilterValue = ref('')

// 表单元数据
const formMeta = ref(null)

// 状态
const loading = ref(false)
const loadingMore = ref(false)
const refreshing = ref(false)
const dataList = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const searchKeyword = ref('')
const showFilter = ref(false)
const filterValues = reactive({})
const permissions = ref({
  view: false,
  add: false,
  edit: false,
  delete: false
})

// 计算属性
const hasMore = computed(() => dataList.value.length < total.value)

const listConfig = computed(() => formMeta.value?.list_config || {})

const {
  effectiveButtons,
  toolbarCustomButtons,
  getVisibleRowCustomButtons,
  getVisibleSubTableButtons,
} = useListButtons(listConfig, permissions)

const queryFields = computed(() => {
  const fields = listConfig.value.queryFields || []
  return fields.filter(f => f.showInQuery !== false)
})

const hasQueryFields = computed(() => queryFields.value.length > 0)

const hasActiveFilter = computed(() => {
  return Object.keys(filterValues).some(key => {
    const v = filterValues[key]
    if (Array.isArray(v)) return v.length > 0
    return v !== '' && v !== null && v !== undefined
  })
})

// 已激活的筛选条件数量
const activeFilterCount = computed(() => {
  let count = 0
  queryFields.value.forEach(field => {
    const componentType = getFilterComponentType(field)
    if (componentType === 'date' && field.type === 'range') {
      // 日期范围：检查 _start 和 _end
      if (filterValues[field.field + '_start'] || filterValues[field.field + '_end']) {
        count++
      }
    } else {
      const v = filterValues[field.field]
      if (Array.isArray(v) ? v.length > 0 : (v !== '' && v !== null && v !== undefined)) {
        count++
      }
    }
  })
  return count
})

// 已激活的筛选条件标签（用于显示）
const activeFilterTags = computed(() => {
  const tags = []
  queryFields.value.forEach(field => {
    const componentType = getFilterComponentType(field)
    
    if (componentType === 'date' && field.type === 'range') {
      const start = filterValues[field.field + '_start']
      const end = filterValues[field.field + '_end']
      if (start || end) {
        tags.push({
          field: field.field,
          label: field.label,
          value: `${start || '...'} ~ ${end || '...'}`
        })
      }
    } else {
      const v = filterValues[field.field]
      if (Array.isArray(v) ? v.length > 0 : (v !== '' && v !== null && v !== undefined)) {
        let displayValue = v
        
        // 处理选项类型的显示
        if (field.options && field.options.length > 0) {
          if (Array.isArray(v)) {
            displayValue = v.map(val => {
              const opt = field.options.find(o => o.value === val)
              return opt ? opt.label : val
            }).join(', ')
          } else {
            const opt = field.options.find(o => o.value === v)
            displayValue = opt ? opt.label : v
          }
        } else if (Array.isArray(v)) {
          displayValue = v.length + t('form.items')
        }
        
        tags.push({
          field: field.field,
          label: field.label,
          value: String(displayValue).length > 15 
            ? String(displayValue).substring(0, 15) + '...' 
            : displayValue
        })
      }
    }
  })
  return tags
})

// 根据字段配置获取筛选组件类型
function getFilterComponentType(field) {
  const component = field.originalComponent || field.component || ''
  
  // 日期类型
  if (['date', 'date-picker', 'datetime', 'datetime-picker'].includes(component)) {
    return 'date'
  }
  
  // 选择器类型（有 options）
  if (component === 'select' || component === 'radio' || component === 'checkbox' || field.options) {
    return 'select'
  }
  
  // 用户选择器
  if (['user-select', 'user-selector'].includes(component)) {
    return 'user'
  }
  
  // 部门选择器
  if (['dept-select', 'dept-selector', 'department-selector'].includes(component)) {
    return 'dept'
  }
  
  // 默认输入框
  return 'input'
}

// 移除单个筛选条件
function handleRemoveFilter(fieldKey) {
  const field = queryFields.value.find(f => f.field === fieldKey)
  if (!field) return
  
  const componentType = getFilterComponentType(field)
  if (componentType === 'date' && field.type === 'range') {
    filterValues[fieldKey + '_start'] = ''
    filterValues[fieldKey + '_end'] = ''
  } else {
    filterValues[fieldKey] = field.multiple || field.type === 'in' ? [] : ''
  }
}

const displayColumns = computed(() => {
  const columns = listConfig.value.columns || []
  return columns.filter(col => col.showInList !== false)
})

// 判断是否应该显示头像（第一列是用户选择器且配置了 showAsAvatar）
const shouldShowAvatar = computed(() => {
  const firstCol = displayColumns.value[0]
  if (!firstCol) return false
  
  // 检查是否是用户选择器组件
  const isUserSelector = ['user-selector', 'user-select', 'UserSelector'].includes(firstCol.component || firstCol.originalComponent)
  
  // 检查是否配置了显示头像（默认用户选择器显示头像）
  const showAsAvatar = firstCol.showAsAvatar !== false
  
  return isUserSelector && showAsAvatar
})

// 获取头像用户 ID
function getAvatarUserId(item) {
  const firstCol = displayColumns.value[0]
  if (!firstCol) return ''
  
  const userId = item[firstCol.field]
  // 如果是数组（多选），取第一个
  if (Array.isArray(userId)) {
    return userId[0] || ''
  }
  return userId || ''
}

// 获取字段显示值（优先使用后端翻译的显示字段）
function getFieldDisplayValue(item, field, col = null) {
  if (!item || !field) return ''
  
  // 优先使用 displayField 配置的字段
  if (col?.displayField && item[col.displayField] !== undefined && item[col.displayField] !== null && item[col.displayField] !== '') {
    const displayValue = item[col.displayField]
    if (Array.isArray(displayValue)) {
      return displayValue.filter(v => v !== null && v !== '').join(', ')
    }
    return displayValue
  }
  
  // 查找 _label 后缀的字段（字典、静态选项等）
  const labelField = `${field}_label`
  if (item[labelField] !== undefined && item[labelField] !== null && item[labelField] !== '') {
    const labelValue = item[labelField]
    if (Array.isArray(labelValue)) {
      return labelValue.filter(v => v !== null && v !== '').join(', ')
    }
    return labelValue
  }
  
  // 查找 _name 后缀的字段（关联字段的显示名称）
  const nameField = `${field}_name`
  if (item[nameField] !== undefined && item[nameField] !== null && item[nameField] !== '') {
    const nameValue = item[nameField]
    if (Array.isArray(nameValue)) {
      return nameValue.filter(v => v !== null && v !== '').join(', ')
    }
    return nameValue
  }
  
  // 处理选项类型字段（单选/多选）
  if (col?.options && col.options.length > 0 && item[field] !== undefined && item[field] !== null && item[field] !== '') {
    const value = item[field]
    if (Array.isArray(value)) {
      const labels = value
        .map(v => col.options.find(opt => String(opt.value) === String(v))?.label)
        .filter(Boolean)
      return labels.length > 0 ? labels.join(', ') : value.join(', ')
    }
    const option = col.options.find(opt => String(opt.value) === String(value))
    if (option) return option.label
  }
  
  // 返回原始值
  const value = item[field]
  if (value === null || value === undefined || value === '') return ''
  
  if (Array.isArray(value)) {
    const filtered = value.filter(v => v !== null && v !== undefined && v !== '')
    return filtered.length > 0 ? filtered.join(', ') : ''
  }
  
  return String(value)
}

// 获取显示标题
function hasRowActions(item) {
  return (
    effectiveButtons.value.showView ||
    effectiveButtons.value.showEdit ||
    effectiveButtons.value.showDelete ||
    getVisibleRowCustomButtons(item).length > 0 ||
    getVisibleSubTableButtons(item).length > 0
  )
}

function getDisplayTitle(item) {
  const titleField = resolveCardFieldKey(listConfig.value.cardFields?.title)
  if (titleField) {
    const titleCol = displayColumns.value.find((c) => c.field === titleField)
    const value = getFieldDisplayValue(item, titleField, titleCol)
    if (value) return value
  }
  
  // 使用第一个列（通过 getFieldDisplayValue 处理，确保关联字段显示名称）
  const firstCol = displayColumns.value[0]
  if (firstCol) {
    const value = getFieldDisplayValue(item, firstCol.field, firstCol)
    return value || item.id
  }
  
  // 尝试常见字段（通过 getFieldDisplayValue 处理 _name 后缀）
  if (item.name_name) return item.name_name
  if (item.name) return item.name
  if (item.title) return item.title
  
  return item.id
}

// 获取描述信息
function getDisplayDesc(item) {
  const descField = resolveCardFieldKey(listConfig.value.cardFields?.description)
  if (descField) {
    const descCol = displayColumns.value.find((c) => c.field === descField)
    const value = getFieldDisplayValue(item, descField, descCol)
    if (value) return value
  }
  
  if (item.description) return item.description
  
  // 显示前几个字段（跳过第一个，因为已用作标题）
  const fields = displayColumns.value.slice(1, 4)
  const parts = []
  for (const col of fields) {
    const value = getFieldDisplayValue(item, col.field, col)
    if (value !== '' && value !== null && value !== undefined) {
      parts.push(`${col.label}: ${value}`)
    }
  }
  return parts.join(' | ')
}

// 获取状态标签
function getStatusTag(item) {
  const statusField = resolveCardFieldKey(listConfig.value.cardFields?.status)
  if (!statusField || !item[statusField]) return null
  const statusMap = {
    'draft': { type: 'info', label: t('form.statusDraft') },
    'pending': { type: 'warning', label: t('form.statusPending') },
    'approved': { type: 'success', label: t('form.statusApproved') },
    'rejected': { type: 'danger', label: t('form.statusRejected') },
    'completed': { type: 'success', label: t('form.statusCompleted') }
  }
  return statusMap[item[statusField]] || null
}

// 格式化时间
function formatTime(datetime) {
  if (!datetime) return ''
  
  // iOS 兼容：将 "yyyy-MM-dd HH:mm:ss" 转换为 "yyyy/MM/dd HH:mm:ss"
  let dateStr = datetime
  if (typeof datetime === 'string' && datetime.includes('-')) {
    dateStr = datetime.replace(/-/g, '/')
  }
  
  const date = new Date(dateStr)
  if (isNaN(date.getTime())) return datetime
  
  const now = new Date()
  const diff = now - date
  if (diff < 24 * 60 * 60 * 1000 && date.getDate() === now.getDate()) {
    return `${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  }
  const yesterday = new Date(now)
  yesterday.setDate(yesterday.getDate() - 1)
  if (date.getDate() === yesterday.getDate() && date.getMonth() === yesterday.getMonth()) {
    return `${t('common.yesterday')} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
  }
  return `${date.getMonth() + 1}-${date.getDate()} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

// 加载表单元数据
async function loadFormMeta() {
  if (!formCode.value) return
  try {
    const res = await getFormByCodeApi(formCode.value)
    formMeta.value = res
    if (res.name) formName.value = res.name
  } catch (e) {
    console.error('加载表单配置失败:', e)
  }
}

// 加载权限
async function loadPermissions() {
  try {
    const res = await getFormPermissionsApi(formCode.value)
    permissions.value = res
  } catch (e) {
    console.error('加载权限失败:', e)
    permissions.value = { view: true, add: false, edit: false, delete: false }
  }
}

// 加载数据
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
      pageSize: pageSize
    }

    // 子表关联过滤（从主表行打开子表列表时）
    if (subTableFilterField.value && subTableFilterValue.value) {
      params[`${subTableFilterField.value}__eq`] = subTableFilterValue.value
    }

    // 应用默认过滤条件
    Object.assign(
      params,
      buildDefaultFiltersQueryParam(listConfig.value.table, getDefaultFilterContext(userStore)),
    )

    // 添加搜索条件（全局搜索，搜索第一个列字段）
    if (searchKeyword.value) {
      const firstCol = displayColumns.value[0]
      if (firstCol) {
        params[`${firstCol.field}__like`] = searchKeyword.value
      }
    }
    
    // 添加筛选条件（根据字段配置使用不同查询类型）
    queryFields.value.forEach(field => {
      const componentType = getFilterComponentType(field)
      const queryType = field.type || 'like' // 默认模糊匹配
      
      // 日期范围特殊处理
      if (componentType === 'date' && queryType === 'range') {
        const startVal = filterValues[field.field + '_start']
        const endVal = filterValues[field.field + '_end']
        if (startVal) {
          params[`${field.field}__gte`] = startVal
        }
        if (endVal) {
          params[`${field.field}__lte`] = endVal
        }
        return
      }
      
      const value = filterValues[field.field]
      if (value === '' || value === null || value === undefined) return
      if (Array.isArray(value) && value.length === 0) return
      
      // 根据查询类型构建参数
      if (queryType === 'range' && Array.isArray(value) && value.length === 2) {
        // 范围查询
        if (value[0]) params[`${field.field}__gte`] = value[0]
        if (value[1]) params[`${field.field}__lte`] = value[1]
      } else if (queryType === 'in' || Array.isArray(value)) {
        // IN 查询（多选）
        params[`filter_${field.field}`] = Array.isArray(value) ? value.join(',') : value
      } else if (queryType === 'eq') {
        // 精确匹配
        params[`${field.field}__eq`] = value
      } else {
        // 默认模糊匹配
        params[`${field.field}__like`] = value
      }
    })

    const res = await getFormDataListApi(formCode.value, params)
    if (isRefresh || page.value === 1) {
      dataList.value = res.items || []
    } else {
      dataList.value = [...dataList.value, ...(res.items || [])]
    }
    total.value = res.total || 0
  } catch (e) {
    console.error('加载数据失败:', e)
    uni.showToast({ title: t('form.loadFailed'), icon: 'none' })
  } finally {
    loading.value = false
    loadingMore.value = false
    refreshing.value = false
  }
}

// 搜索
function handleSearch() {
  page.value = 1
  loadData()
}

// 下拉刷新
function handleRefresh() {
  loadData(true)
}

// 加载更多
function handleLoadMore() {
  if (loadingMore.value || !hasMore.value) return
  page.value++
  loadData()
}

// 重置筛选
function handleResetFilter() {
  queryFields.value.forEach(field => {
    const componentType = getFilterComponentType(field)
    
    // 日期范围需要清空 _start 和 _end
    if (componentType === 'date' && field.type === 'range') {
      filterValues[field.field + '_start'] = ''
      filterValues[field.field + '_end'] = ''
    } else if (field.multiple || field.type === 'in' || componentType === 'user' || componentType === 'dept') {
      // 多选类型清空为空数组
      filterValues[field.field] = []
    } else {
      // 其他类型清空为空字符串
      filterValues[field.field] = ''
    }
  })
}

// 应用筛选
function handleApplyFilter() {
  showFilter.value = false
  page.value = 1
  loadData()
}

// 查看
function handleView(item) {
  uni.navigateTo({
    url: `/pages-form/detail?code=${formCode.value}&id=${item.id}&mode=view`,
  })
}

// 点击项目
function handleItemClick(item) {
  if (effectiveButtons.value.showView) {
    handleView(item)
  } else if (effectiveButtons.value.showEdit) {
    handleEdit(item)
  }
}

function handleCustomButton(btn, row = null) {
  executeListCustomButton(btn, row, {
    t,
    formCode: formCode.value,
    onReload: () => loadData(true),
  })
}

function handleSubTableButton(btn, row) {
  openSubTableList(btn, row, { t })
}

// 新增
function handleAdd() {
  uni.navigateTo({
    url: `/pages-form/detail?code=${formCode.value}&mode=add`
  })
}

// 编辑
function handleEdit(item) {
  uni.navigateTo({
    url: `/pages-form/detail?code=${formCode.value}&id=${item.id}&mode=edit`
  })
}

// 删除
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
        fail: reject
      })
    })

    uni.showLoading({ title: '' })
    await deleteFormDataApi(formCode.value, item.id)
    uni.hideLoading()
    uni.showToast({ title: t('form.deleteSuccess'), icon: 'success' })
    loadData(true)
  } catch (e) {
    uni.hideLoading()
    if (e.message !== 'cancel') {
      uni.showToast({ title: t('form.deleteFailed'), icon: 'none' })
    }
  }
}

// 使用 UniApp 的 onLoad 生命周期接收页面参数
onLoad((options) => {
  formCode.value = options.code || ''
  if (options.name) {
    formName.value = decodeURIComponent(options.name)
  }
  if (options.filterTitle) {
    formName.value = decodeURIComponent(options.filterTitle)
  }
  if (options.filterField && options.filterValue) {
    subTableFilterField.value = options.filterField
    subTableFilterValue.value = options.filterValue
  }

  if (formCode.value) {
    loadFormMeta()
    loadPermissions()
    loadData()
  }
})

onShow(() => {
  // 返回时刷新数据
  if (formCode.value && dataList.value.length > 0) {
    loadData(true)
  }
})
</script>

<style lang="scss" scoped>
.page {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background-color: var(--color-bg-page);
}

.list-toolbar {
  flex-shrink: 0;
  padding: 12rpx 24rpx 0;
  background-color: var(--color-bg-card);
}

.list-toolbar__scroll {
  white-space: nowrap;
}

.list-toolbar__inner {
  display: inline-flex;
  gap: 16rpx;
  padding-bottom: 8rpx;
}

.toolbar {
  flex-shrink: 0;
  display: flex;
  align-items: center;
  padding: 0 24rpx 0 0;
  background-color: var(--color-bg-card);
}

.toolbar__search {
  flex: 1;
}

.toolbar__filter {
  width: 80rpx;
  height: 80rpx;
  display: flex;
  justify-content: center;
  align-items: center;
  // background-color: var(--color-bg-page);
  // border-radius: 40rpx;
}

.loading-state,
.empty-state {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
}

.data-scroll {
  flex: 1;
  min-height: 0;
}

.data-list {
  padding: 16rpx 24rpx;
}

.data-card {
  padding: 24rpx;
  margin-bottom: 16rpx;
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  box-shadow: 0 2rpx 8rpx rgba(0, 0, 0, 0.04);
}

.data-card__content {
  display: flex;
  gap: 24rpx;
}

.data-card__avatar {
  flex-shrink: 0;
}

.data-card__main {
  flex: 1;
  min-width: 0;
}

.data-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12rpx;
}

.data-card__title {
  font-size: 30rpx;
  font-weight: 500;
  color: var(--color-text-primary);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 16rpx;
}

.data-card__desc {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  margin-bottom: 12rpx;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.data-card__footer {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.data-card__time {
  flex: 1;
  min-width: 0;
  font-size: 24rpx;
  color: var(--color-text-placeholder);
}

.load-more,
.no-more {
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 24rpx;
}

.load-more__text,
.no-more__text {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
}

.fab {
  position: fixed;
  right: 32rpx;
  bottom: calc(env(safe-area-inset-bottom) + 32rpx);
  width: 100rpx;
  height: 100rpx;
  border-radius: 50%;
  background-color: var(--color-primary);
  display: flex;
  justify-content: center;
  align-items: center;
  box-shadow: 0 4rpx 16rpx rgba(0, 0, 0, 0.2);
}

.filter-panel {
  height: 100%;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-page);
}

.filter-panel__header {
  flex-shrink: 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 32rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.filter-panel__title {
  font-size: 34rpx;
  font-weight: 600;
  color: var(--color-text-primary);
}

.filter-panel__actions {
  display: flex;
  align-items: center;
  gap: 24rpx;
}

.filter-panel__reset {
  font-size: 28rpx;
  color: var(--color-primary);
}

.filter-panel__close {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 48rpx;
  height: 48rpx;
}

/* 已选筛选条件标签 */
.filter-tags {
  flex-shrink: 0;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.filter-tags__scroll {
  padding: 16rpx 0;
  white-space: nowrap;
}

.filter-tags__list {
  display: inline-flex;
  gap: 12rpx;
  padding: 0 24rpx;
}

.filter-panel__body {
  flex: 1;
  min-height: 0;
}

.filter-item {
  margin-bottom: 24rpx;
  background-color: var(--color-bg-card);
}

.filter-item__label {
  font-size: 26rpx;
  color: var(--color-text-secondary);
  padding: 16rpx 32rpx 8rpx;
  display: block;
}

/* 日期范围选择 */
.filter-date-range {
  display: flex;
  align-items: center;
  padding: 0 32rpx 16rpx;
  gap: 16rpx;
}

.filter-date-range__separator {
  font-size: 26rpx;
  color: var(--color-text-placeholder);
  flex-shrink: 0;
}

.filter-date-range :deep(.zq-date-picker) {
  flex: 1;
  padding: 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 8rpx;
}

.filter-date-range :deep(.zq-date-picker__body) {
  justify-content: center;
}

.filter-date-range :deep(.zq-date-picker__value),
.filter-date-range :deep(.zq-date-picker__placeholder) {
  text-align: center;
}

.filter-panel__footer {
  flex-shrink: 0;
  display: flex;
  gap: 24rpx;
  padding: 24rpx 32rpx;
  padding-bottom: calc(24rpx + env(safe-area-inset-bottom));
  background-color: var(--color-bg-card);
  border-top: 1rpx solid var(--color-divider);
}

.filter-panel__footer .zq-button {
  flex: 1;
}
</style>
