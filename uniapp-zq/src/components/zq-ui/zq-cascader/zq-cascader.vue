<template>
  <view class="zq-cascader">
    <zq-cell
      :title="label"
      :value="displayValue"
      :placeholder="placeholder || t('form.pleaseSelect')"
      :required="required"
      :border="border"
      :is-link="!disabled && !readonly"
      @click="handleClick"
    />
    
    <!-- 选择弹窗 -->
    <zq-popup
      v-model:show="showPopup"
      position="bottom"
      :round="true"
      :safe-area-inset-bottom="true"
    >
      <view class="zq-cascader__popup">
        <view class="zq-cascader__popup-header">
          <text v-if="multiple" class="zq-cascader__popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="zq-cascader__popup-title">{{ label || t('form.pleaseSelect') }}</text>
          <text v-if="multiple" class="zq-cascader__popup-confirm" @click="handleConfirm">{{ t('common.confirm') }}</text>
          <view v-else class="zq-cascader__popup-close" @click="showPopup = false">
            <zq-icon name="x" :size="20" color="var(--color-text-secondary)" />
          </view>
        </view>
        
        <!-- 多选模式：已选标签 -->
        <view v-if="multiple && tempSelectedItems.length" class="zq-cascader__selected">
          <scroll-view scroll-x class="zq-cascader__selected-scroll">
            <view class="zq-cascader__selected-list">
              <view
                v-for="(item, index) in tempSelectedItems"
                :key="index"
                class="zq-cascader__selected-tag"
              >
                <text class="zq-cascader__selected-text">{{ item.labels.join(separator) }}</text>
                <view class="zq-cascader__selected-close" @click.stop="handleRemoveSelected(index)">
                  <zq-icon name="x" :size="12" color="var(--color-text-secondary)" />
                </view>
              </view>
            </view>
          </scroll-view>
        </view>
        
        <!-- 已选路径 -->
        <view class="zq-cascader__path">
          <view
            v-for="(item, index) in selectedPath"
            :key="index"
            class="zq-cascader__path-item"
            :class="{ 'zq-cascader__path-item--active': index === currentLevel }"
            @click="handlePathClick(index)"
          >
            <text>{{ item.label }}</text>
          </view>
          <view
            v-if="currentOptions.length && selectedPath.length <= maxLevel"
            class="zq-cascader__path-item zq-cascader__path-item--active"
          >
            <text>{{ t('form.pleaseSelect') }}</text>
          </view>
        </view>
        
        <!-- 选项列表 -->
        <scroll-view class="zq-cascader__list" scroll-y>
          <view v-if="!currentOptions.length" class="zq-cascader__empty">
            <zq-empty :description="t('common.noData')" size="small" />
          </view>
          <template v-else>
            <view
              v-for="option in currentOptions"
              :key="option.value"
              class="zq-cascader__item"
              :class="{ 
                'zq-cascader__item--selected': isSelected(option),
                'zq-cascader__item--checked': multiple && isChecked(option)
              }"
              @click="handleSelect(option)"
            >
              <!-- 多选模式显示复选框 -->
              <view v-if="multiple && !option.children?.length" class="zq-cascader__item-checkbox">
                <zq-checkbox :model-value="isChecked(option)" />
              </view>
              <text class="zq-cascader__item-label">{{ option.label }}</text>
              <view class="zq-cascader__item-icons">
                <zq-icon
                  v-if="!multiple && isSelected(option)"
                  name="check"
                  :size="18"
                  color="var(--color-primary)"
                />
                <zq-icon
                  v-if="option.children?.length"
                  name="chevron-right"
                  :size="16"
                  color="var(--color-text-placeholder)"
                />
              </view>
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

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [String, Number, Array],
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
  options: {
    type: Array,
    default: () => []
  },
  separator: {
    type: String,
    default: '/'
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
  checkStrictly: {
    type: Boolean,
    default: false // 是否可以选择任意一级
  },
  multiple: {
    type: Boolean,
    default: false // 是否多选
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const showPopup = ref(false)
const currentLevel = ref(0)
const selectedPath = ref([])
const tempSelectedItems = ref([]) // 多选模式临时选中项 [{values: [], labels: []}]

// 计算最大层级
const maxLevel = computed(() => {
  const getMaxDepth = (options, depth = 0) => {
    let max = depth
    for (const opt of options) {
      if (opt.children?.length) {
        max = Math.max(max, getMaxDepth(opt.children, depth + 1))
      }
    }
    return max
  }
  return getMaxDepth(props.options)
})

// 当前级别的选项
const currentOptions = computed(() => {
  if (currentLevel.value === 0) {
    return props.options
  }
  
  let options = props.options
  for (let i = 0; i < currentLevel.value; i++) {
    const selected = selectedPath.value[i]
    if (!selected) return []
    const found = options.find(o => o.value === selected.value)
    if (!found?.children) return []
    options = found.children
  }
  return options
})

// 显示值
const displayValue = computed(() => {
  if (props.multiple) {
    // 多选模式
    const val = props.modelValue
    if (!val || !Array.isArray(val) || !val.length) return ''
    // val 是二维数组 [[v1, v2], [v3, v4]]
    return val.map(path => {
      const labels = getLabelsFromPath(path)
      return labels.join(props.separator)
    }).join('; ')
  } else {
    // 单选模式
    if (!selectedPath.value.length) return ''
    return selectedPath.value.map(p => p.label).join(props.separator)
  }
})

// 根据值路径获取标签
function getLabelsFromPath(valuePath) {
  const labels = []
  let options = props.options
  for (const value of valuePath) {
    const option = options.find(o => o.value === value)
    if (option) {
      labels.push(option.label)
      options = option.children || []
    }
  }
  return labels
}

// 是否已选中（单选模式用于路径高亮）
function isSelected(option) {
  return selectedPath.value[currentLevel.value]?.value === option.value
}

// 是否已勾选（多选模式用于叶子节点）
function isChecked(option) {
  if (!props.multiple) return false
  // 构建当前完整路径
  const currentPath = [...selectedPath.value.map(p => p.value), option.value]
  // 检查是否在已选列表中
  return tempSelectedItems.value.some(item => 
    item.values.length === currentPath.length &&
    item.values.every((v, i) => v === currentPath[i])
  )
}

// 点击打开选择器
function handleClick() {
  if (props.disabled || props.readonly) return
  showPopup.value = true
  
  // 多选模式初始化临时选中项
  if (props.multiple) {
    const val = props.modelValue
    if (val && Array.isArray(val) && val.length) {
      tempSelectedItems.value = val.map(path => ({
        values: [...path],
        labels: getLabelsFromPath(path)
      }))
    } else {
      tempSelectedItems.value = []
    }
    selectedPath.value = []
    currentLevel.value = 0
  }
}

// 点击路径项
function handlePathClick(index) {
  currentLevel.value = index
}

// 选择选项
function handleSelect(option) {
  // 更新选中路径
  const newPath = selectedPath.value.slice(0, currentLevel.value)
  newPath.push({ value: option.value, label: option.label })
  selectedPath.value = newPath
  
  // 判断是否有子级
  if (option.children?.length) {
    // 进入下一级
    currentLevel.value++
  } else {
    // 叶子节点
    if (props.multiple) {
      // 多选模式：切换选中状态
      toggleMultipleSelect(option)
    } else {
      // 单选模式：完成选择
      finishSelect()
    }
  }
  
  // 如果允许选择任意一级且是单选模式
  if (props.checkStrictly && !option.children?.length && !props.multiple) {
    finishSelect()
  }
}

// 多选模式切换选中
function toggleMultipleSelect(option) {
  const currentPath = selectedPath.value.map(p => p.value)
  const currentLabels = selectedPath.value.map(p => p.label)
  
  // 检查是否已选中
  const existIndex = tempSelectedItems.value.findIndex(item =>
    item.values.length === currentPath.length &&
    item.values.every((v, i) => v === currentPath[i])
  )
  
  if (existIndex > -1) {
    // 已选中，移除
    tempSelectedItems.value.splice(existIndex, 1)
  } else {
    // 未选中，添加
    tempSelectedItems.value.push({
      values: [...currentPath],
      labels: [...currentLabels]
    })
  }
  
  // 重置路径，方便继续选择
  selectedPath.value = []
  currentLevel.value = 0
}

// 移除已选项
function handleRemoveSelected(index) {
  tempSelectedItems.value.splice(index, 1)
}

// 取消
function handleCancel() {
  showPopup.value = false
}

// 确认（多选模式）
function handleConfirm() {
  const values = tempSelectedItems.value.map(item => item.values)
  emit('update:modelValue', values)
  emit('change', values)
  showPopup.value = false
}

// 完成选择（单选模式）
function finishSelect() {
  const values = selectedPath.value.map(p => p.value)
  emit('update:modelValue', values)
  emit('change', values)
  showPopup.value = false
}

// 监听值变化，回显数据（单选模式）
watch(() => props.modelValue, (val) => {
  if (props.multiple) return // 多选模式在打开时处理
  
  if (!val || (Array.isArray(val) && !val.length)) {
    selectedPath.value = []
    currentLevel.value = 0
    return
  }
  
  const values = Array.isArray(val) ? val : [val]
  
  // 从 options 中找到对应的路径
  const path = []
  let options = props.options
  
  for (const value of values) {
    const option = options.find(o => o.value === value)
    if (option) {
      path.push({ value: option.value, label: option.label })
      options = option.children || []
    } else {
      break
    }
  }
  
  selectedPath.value = path
  currentLevel.value = path.length > 0 ? path.length - 1 : 0
}, { immediate: true })

// 监听 options 变化，重新回显
watch(() => props.options, () => {
  if (props.multiple) return
  
  if (props.modelValue) {
    const values = Array.isArray(props.modelValue) ? props.modelValue : [props.modelValue]
    const path = []
    let options = props.options
    
    for (const value of values) {
      const option = options.find(o => o.value === value)
      if (option) {
        path.push({ value: option.value, label: option.label })
        options = option.children || []
      } else {
        break
      }
    }
    
    selectedPath.value = path
  }
}, { deep: true })
</script>

<style lang="scss" scoped>
.zq-cascader__popup {
  height: 70vh;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-card);
}

.zq-cascader__popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-cascader__popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.zq-cascader__popup-close {
  padding: 8rpx;
}

.zq-cascader__popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  padding: 8rpx 16rpx;
}

.zq-cascader__popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
  font-weight: 500;
  padding: 8rpx 16rpx;
}

.zq-cascader__selected {
  padding: 16rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-cascader__selected-scroll {
  white-space: nowrap;
}

.zq-cascader__selected-list {
  display: inline-flex;
  gap: 12rpx;
}

.zq-cascader__selected-tag {
  display: inline-flex;
  align-items: center;
  padding: 8rpx 16rpx;
  background-color: var(--color-bg-page);
  border-radius: 28rpx;
  border: 1rpx solid var(--color-border);
}

.zq-cascader__selected-text {
  font-size: 24rpx;
  color: var(--color-text-primary);
  max-width: 300rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.zq-cascader__selected-close {
  margin-left: 8rpx;
  padding: 4rpx;
  display: flex;
  align-items: center;
}

.zq-cascader__path {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  padding: 20rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-cascader__path-item {
  font-size: 28rpx;
  color: var(--color-text-secondary);
}

.zq-cascader__path-item--active {
  color: var(--color-primary);
  font-weight: 500;
}

.zq-cascader__list {
  flex: 1;
  height: 0;
}

.zq-cascader__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200rpx;
}

.zq-cascader__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-cascader__item--selected {
  color: var(--color-primary);
  background-color: var(--color-primary-light);
}

.zq-cascader__item--checked {
  background-color: var(--color-primary-light);
}

.zq-cascader__item-checkbox {
  margin-right: 16rpx;
  flex-shrink: 0;
}

.zq-cascader__item-label {
  flex: 1;
}

.zq-cascader__item-icons {
  display: flex;
  align-items: center;
  gap: 8rpx;
  flex-shrink: 0;
}
</style>
