<template>
  <view class="zq-dept-selector" :class="{ 'zq-dept-selector--border': border }">
    <!-- 标签 -->
    <view v-if="label" class="zq-dept-selector__label">
      <text v-if="required" class="zq-dept-selector__required">*</text>
      <text class="zq-dept-selector__label-text">{{ label }}</text>
    </view>
    <!-- 已选部门标签列表 -->
    <view class="zq-dept-selector__content" @click="handleOpen">
      <!-- 已选部门标签 -->
      <view v-if="selectedDepts.length" class="zq-dept-selector__tags">
        <view
          v-for="dept in selectedDepts"
          :key="dept.id"
          class="zq-dept-selector__tag"
        >
          <zq-icon name="building-2" :size="16" color="var(--color-primary)" />
          <text class="zq-dept-selector__tag-text">{{ dept.name }}</text>
          <view
            v-if="!disabled && !readonly"
            class="zq-dept-selector__tag-close"
            @click.stop="handleRemove(dept.id)"
          >
            <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
          </view>
        </view>
      </view>
      <!-- 添加按钮 -->
      <view 
        v-if="!disabled && !readonly && (multiple || !selectedDepts.length)" 
        class="zq-dept-selector__tag zq-dept-selector__add"
      >
        <zq-icon name="plus" :size="20" color="var(--color-text-placeholder)" />
      </view>
      <!-- 占位符 -->
      <text v-if="!selectedDepts.length && (disabled || readonly)" class="zq-dept-selector__placeholder">
        {{ placeholder || t('form.selectDept') }}
      </text>
    </view>

    <!-- Popup 弹出层 -->
    <zq-popup
      v-model:show="popupVisible"
      position="bottom"
      round
      :custom-style="{ height: '90%' }"
    >
      <view class="zq-dept-selector__popup">
        <!-- 头部 -->
        <view class="popup-header">
          <text class="popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="popup-title">{{ t('form.selectDept') }}</text>
          <view class="popup-header-right">
            <zq-loading v-if="loading" type="zq" />
            <text v-else class="popup-confirm" @click="handleConfirm">{{ t('common.ok') }}</text>
          </view>
        </view>

        <!-- 已选部门（多选模式） -->
        <view v-if="multiple && tempSelected.length > 0" class="popup-selected">
          <view class="popup-selected-header">
            <text class="popup-selected-title">{{ t('form.selected') }} ({{ tempSelected.length }})</text>
            <text class="popup-selected-clear" @click="handleClearAll">{{ t('common.clear') }}</text>
          </view>
          <scroll-view scroll-x class="popup-selected-scroll">
            <view class="popup-selected-list">
              <view 
                v-for="dept in tempSelected" 
                :key="dept.id" 
                class="popup-selected-tag"
              >
                <zq-icon name="building-2" :size="16" color="var(--color-primary)" />
                <text class="popup-selected-name">{{ dept.name }}</text>
                <view class="popup-selected-remove" @click="handleRemoveTemp(dept.id)">
                  <zq-icon name="x" :size="14" color="var(--color-text-secondary)" />
                </view>
              </view>
            </view>
          </scroll-view>
        </view>

        <!-- 部门路径导航 -->
        <view class="popup-dept-nav">
          <scroll-view scroll-x class="popup-dept-scroll">
            <view class="popup-dept-path">
              <view 
                class="popup-dept-path-item"
                :class="{ active: deptPath.length === 0 }"
                @click="handlePathClick(-1)"
              >
                <zq-icon name="home" :size="16" color="var(--color-text-secondary)" />
              </view>
              <template v-for="(dept, index) in deptPath" :key="dept.id">
                <zq-icon name="chevron-right" :size="14" color="var(--color-text-placeholder)" />
                <view 
                  class="popup-dept-path-item"
                  :class="{ active: index === deptPath.length - 1 }"
                  @click="handlePathClick(index)"
                >
                  <text>{{ dept.name }}</text>
                </view>
              </template>
            </view>
          </scroll-view>
        </view>

        <!-- 部门列表 -->
        <scroll-view scroll-y class="popup-dept-list">
          <template v-if="loading">
            <zq-skeleton v-for="i in 8" :key="i" :row="1" title title-width="60%" />
          </template>
          <zq-empty v-else-if="currentDepts.length === 0" :description="t('common.noData')" />
          <template v-else>
            <view 
              v-for="dept in currentDepts" 
              :key="dept.id" 
              class="popup-dept-item"
            >
              <view class="popup-dept-item-content" @click="handleSelectDept(dept)">
                <view class="popup-dept-item-left">
                  <zq-icon name="building-2" :size="20" color="var(--color-primary)" />
                  <text class="popup-dept-item-name">{{ dept.name }}</text>
                </view>
                <view class="popup-dept-item-right">
                  <zq-checkbox v-if="multiple" :model-value="isSelected(dept.id)" />
                  <zq-icon v-else-if="isSelected(dept.id)" name="check" :size="18" color="var(--color-primary)" />
                </view>
              </view>
              <view 
                v-if="dept.children && dept.children.length > 0" 
                class="popup-dept-item-expand"
                @click="handleExpandDept(dept)"
              >
                <text class="popup-dept-item-count">{{ dept.children.length }}</text>
                <zq-icon name="chevron-right" :size="16" color="var(--color-text-placeholder)" />
              </view>
            </view>
          </template>
        </scroll-view>
      </view>
    </zq-popup>
  </view>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { useI18n } from 'vue-i18n'
import { getDeptTreeApi, getDeptDetailApi } from '@/api/dept'
import { useUserStore } from '@/stores/user'
import {
  filterDeptTree,
  isDeptInScope,
  resolveSelectionScope,
} from '@/utils/selection-scope'

const { t } = useI18n()
const userStore = useUserStore()

const props = defineProps({
  modelValue: {
    type: [String, Array],
    default: ''
  },
  label: {
    type: String,
    default: ''
  },
  placeholder: {
    type: String,
    default: ''
  },
  multiple: {
    type: Boolean,
    default: false
  },
  disabled: {
    type: Boolean,
    default: false
  },
  readonly: {
    type: Boolean,
    default: false
  },
  required: {
    type: Boolean,
    default: false
  },
  border: {
    type: Boolean,
    default: true
  },
  autoCurrentDept: {
    type: Boolean,
    default: false
  },
  selectionScope: {
    type: Object,
    default: () => ({ type: 'all' })
  },
  formData: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:modelValue', 'change', 'select-item'])

// 状态
const popupVisible = ref(false)
const loading = ref(false)
const selectedDepts = ref([])
const tempSelected = ref([])
const deptTree = ref([])
const deptPath = ref([])

const resolvedScope = computed(() =>
  resolveSelectionScope(props.selectionScope, {
    currentUserDeptId: userStore.userInfo?.dept_id || userStore.userInfo?.deptId,
    formData: props.formData,
  }),
)

const isScopeLimited = computed(() => resolvedScope.value.mode === 'limited')

const scopedDeptTree = computed(() =>
  filterDeptTree(deptTree.value, resolvedScope.value),
)

// 当前层级的部门列表
const currentDepts = computed(() => {
  const sourceTree = isScopeLimited.value ? scopedDeptTree.value : deptTree.value
  if (deptPath.value.length === 0) {
    return sourceTree
  }
  const lastDept = deptPath.value[deptPath.value.length - 1]
  return lastDept.children || []
})

// 是否已选中
function isSelected(deptId) {
  return tempSelected.value.some(d => d.id === deptId)
}

// 打开弹窗
function handleOpen() {
  if (props.disabled || props.readonly) return
  tempSelected.value = [...selectedDepts.value]
  deptPath.value = []
  popupVisible.value = true
  loadDeptTree()
}

// 加载部门树
async function loadDeptTree() {
  if (deptTree.value.length > 0) return
  
  loading.value = true
  try {
    const res = await getDeptTreeApi()
    if (Array.isArray(res)) {
      deptTree.value = res
    }
  } catch (e) {
    console.error('加载部门树失败:', e)
  } finally {
    loading.value = false
  }
}

// 点击路径导航
function handlePathClick(index) {
  if (index < 0) {
    deptPath.value = []
  } else {
    deptPath.value = deptPath.value.slice(0, index + 1)
  }
}

// 展开子部门
function handleExpandDept(dept) {
  if (dept.children && dept.children.length > 0) {
    deptPath.value.push(dept)
  }
}

// 选择部门
function handleSelectDept(dept) {
  if (
    isScopeLimited.value &&
    !isDeptInScope(dept.id, resolvedScope.value, deptTree.value)
  ) {
    uni.showToast({ title: t('form.selectionScopeOutOfRange'), icon: 'none' })
    return
  }
  if (props.multiple) {
    const index = tempSelected.value.findIndex(d => d.id === dept.id)
    if (index > -1) {
      tempSelected.value.splice(index, 1)
    } else {
      tempSelected.value.push(dept)
    }
  } else {
    // 单选直接确认
    selectedDepts.value = [dept]
    emit('update:modelValue', dept.id)
    emit('change', dept.id)
    popupVisible.value = false
  }
}

// 移除临时选中
function handleRemoveTemp(deptId) {
  const index = tempSelected.value.findIndex(d => d.id === deptId)
  if (index > -1) {
    tempSelected.value.splice(index, 1)
  }
}

// 清空临时选中
function handleClearAll() {
  tempSelected.value = []
}

// 移除已选部门
function handleRemove(deptId) {
  const index = selectedDepts.value.findIndex(d => d.id === deptId)
  if (index > -1) {
    selectedDepts.value.splice(index, 1)
    const newValue = props.multiple
      ? selectedDepts.value.map(d => d.id)
      : ''
    emit('update:modelValue', newValue)
    emit('change', newValue)
  }
}

// 取消
function handleCancel() {
  popupVisible.value = false
}

// 确认
function handleConfirm() {
  if (isScopeLimited.value) {
    if (resolvedScope.value.deptIds.length === 0) {
      uni.showToast({ title: t('form.selectionScopeNoDept'), icon: 'none' })
      return
    }
    for (const dept of tempSelected.value) {
      if (!isDeptInScope(dept.id, resolvedScope.value, deptTree.value)) {
        uni.showToast({ title: t('form.selectionScopeOutOfRange'), icon: 'none' })
        return
      }
    }
  }

  selectedDepts.value = [...tempSelected.value]
  const newValue = props.multiple
    ? selectedDepts.value.map(d => d.id)
    : (selectedDepts.value[0]?.id || '')
  emit('update:modelValue', newValue)
  emit('change', newValue)
  // 触发 select-item 事件，传递完整部门对象
  if (props.multiple) {
    emit('select-item', tempSelected.value.length > 0 ? tempSelected.value : undefined)
  } else {
    emit('select-item', tempSelected.value[0] || undefined)
  }
  popupVisible.value = false
}

// 从树中查找部门
function findDeptInTree(tree, id) {
  for (const dept of tree) {
    if (dept.id === id) return dept
    if (dept.children) {
      const found = findDeptInTree(dept.children, id)
      if (found) return found
    }
  }
  return null
}

// 监听值变化，加载部门信息
watch(() => props.modelValue, async (val) => {
  if (!val || (Array.isArray(val) && !val.length)) {
    selectedDepts.value = []
    return
  }
  
  const ids = Array.isArray(val) ? val : [val]
  const existingIds = selectedDepts.value.map(d => d.id)
  const newIds = ids.filter(id => !existingIds.includes(id))
  
  if (newIds.length === 0 && ids.length === selectedDepts.value.length) return
  
  // 加载部门树并查找
  try {
    if (!deptTree.value.length) {
      const res = await getDeptTreeApi()
      if (Array.isArray(res)) {
        deptTree.value = res
      }
    }
    
    const depts = []
    for (const id of ids) {
      const existing = selectedDepts.value.find(d => d.id === id)
      if (existing) {
        depts.push(existing)
      } else {
        const found = findDeptInTree(deptTree.value, id)
        if (found) {
          depts.push(found)
        }
      }
    }
    selectedDepts.value = depts
  } catch (e) {
    console.error('加载部门信息失败:', e)
  }
}, { immediate: true })

// 自动填充当前部门
async function applyAutoCurrentDept() {
  if (!props.autoCurrentDept) return

  // 已有值时不覆盖
  const mv = props.modelValue
  const hasValue = Array.isArray(mv) ? mv.length > 0 : (mv !== null && mv !== undefined && mv !== '')
  if (hasValue) return

  const info = userStore.userInfo
  const deptId = info?.dept_id
  if (!deptId) return

  // 先用 store 中的信息立即设置
  const currentDept = {
    id: deptId,
    name: info?.dept_name || deptId,
  }
  selectedDepts.value = [currentDept]
  const value = props.multiple ? [deptId] : deptId
  emit('update:modelValue', value)
  emit('change', value)

  // 异步加载完整部门信息（更新显示名称）
  try {
    const dept = await getDeptDetailApi(deptId)
    if (dept) {
      selectedDepts.value = [{
        id: dept.id,
        name: dept.name,
      }]
    }
  } catch (e) {
    console.warn('加载当前部门详细信息失败:', e)
  }
}

// 监听 autoCurrentDept 变化（设计器中开关切换时也能生效）
watch(
  () => props.autoCurrentDept,
  (newVal) => {
    if (newVal) {
      applyAutoCurrentDept()
    }
  }
)

function pruneSelectionOutOfScope() {
  if (!isScopeLimited.value || deptTree.value.length === 0) {
    return
  }
  const validSelected = selectedDepts.value.filter((dept) =>
    isDeptInScope(dept.id, resolvedScope.value, deptTree.value),
  )
  if (validSelected.length !== selectedDepts.value.length) {
    selectedDepts.value = validSelected
    const newValue = props.multiple
      ? validSelected.map((d) => d.id)
      : (validSelected[0]?.id || '')
    emit('update:modelValue', newValue)
    emit('change', newValue)
  }
}

watch(
  () => [props.selectionScope, props.formData],
  () => {
    pruneSelectionOutOfScope()
    if (popupVisible.value) {
      deptPath.value = []
    }
  },
  { deep: true },
)

// 组件挂载时：用 nextTick 确保在 modelValue watch immediate 执行完毕后再执行
onMounted(() => {
  nextTick(() => {
    applyAutoCurrentDept()
  })
})
</script>

<style lang="scss" scoped>
.zq-dept-selector {
  padding: 24rpx 32rpx;
  background-color: var(--color-bg-card);
  position: relative;
}

.zq-dept-selector--border::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 32rpx;
  right: 32rpx;
  height: 1rpx;
  background-color: var(--color-divider);
}

.zq-dept-selector__label {
  display: flex;
  align-items: center;
  margin-bottom: 16rpx;
}

.zq-dept-selector__required {
  color: var(--color-error);
  font-size: 28rpx;
  margin-right: 4rpx;
}

.zq-dept-selector__label-text {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-dept-selector__content {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12rpx;
  min-height: 64rpx;
}

.zq-dept-selector__tags {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}

.zq-dept-selector__tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 28rpx;
  border: 1rpx solid var(--color-border);
}

.zq-dept-selector__tag-text {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
}

.zq-dept-selector__tag-close {
  margin-left: 8rpx;
  padding: 4rpx;
  display: flex;
  align-items: center;
}

.zq-dept-selector__add {
  border-style: dashed;
  width: 60rpx;
  justify-content: center;
}

.zq-dept-selector__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}

// Popup 样式
.zq-dept-selector__popup {
  display: flex;
  flex-direction: column;
  height: 100%;
  background-color: var(--color-bg-page);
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
  flex-shrink: 0;
}

.popup-selected-name {
  margin-left: 8rpx;
  font-size: 26rpx;
  color: var(--color-text-primary);
  white-space: nowrap;
}

.popup-selected-remove {
  margin-left: 8rpx;
  padding: 4rpx;
}

.popup-dept-nav {
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-dept-scroll {
  white-space: nowrap;
}

.popup-dept-path {
  display: inline-flex;
  align-items: center;
  padding: 16rpx 24rpx;
}

.popup-dept-path-item {
  padding: 8rpx 16rpx;
  font-size: 28rpx;
  color: var(--color-text-secondary);
  
  &.active {
    color: var(--color-primary);
    font-weight: 500;
  }
}

.popup-dept-list {
  flex: 1;
  height: 0;
  background-color: var(--color-bg-card);
}

.popup-list-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 300rpx;
}

.popup-dept-item {
  display: flex;
  align-items: center;
  border-bottom: 1rpx solid var(--color-divider);
}

.popup-dept-item-content {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx;
  
  &:active {
    background-color: var(--color-bg-page);
  }
}

.popup-dept-item-left {
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.popup-dept-item-name {
  margin-left: 16rpx;
  font-size: 28rpx;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popup-dept-item-right {
  margin-left: 16rpx;
}

.popup-dept-item-expand {
  display: flex;
  align-items: center;
  padding: 24rpx;
  border-left: 1rpx solid var(--color-divider);
  
  &:active {
    background-color: var(--color-bg-page);
  }
}

.popup-dept-item-count {
  font-size: 24rpx;
  color: var(--color-text-secondary);
  margin-right: 8rpx;
}
</style>
