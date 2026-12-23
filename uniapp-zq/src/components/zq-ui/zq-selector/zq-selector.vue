<template>
  <view class="zq-selector">
    <zq-cell
      :title="label"
      :value="displayValue"
      :placeholder="placeholder || t('form.pleaseSelect')"
      :required="required"
      :border="border && !errorMessage"
      :is-link="!disabled && !readonly"
      :class="{ 'zq-selector--error': error }"
      @click="handleClick"
    />
    <view v-if="errorMessage" class="zq-selector__error-msg">
      <text class="zq-selector__error-text">{{ errorMessage }}</text>
    </view>
    
    <!-- 选择弹窗 -->
    <zq-popup
      v-model:show="showPopup"
      position="bottom"
      :round="true"
      :safe-area-inset-bottom="true"
    >
      <view class="zq-selector__popup">
        <view class="zq-selector__popup-header">
          <text class="zq-selector__popup-cancel" @click="handleCancel">{{ t('common.cancel') }}</text>
          <text class="zq-selector__popup-title">{{ label || t('form.pleaseSelect') }}</text>
          <text class="zq-selector__popup-confirm" @click="handleConfirm">{{ t('common.confirm') }}</text>
        </view>
        
        <!-- 搜索框 -->
        <view v-if="filterable" class="zq-selector__search">
          <zq-search-bar
            v-model="searchKeyword"
            :placeholder="t('common.search')"
          />
        </view>
        
        <!-- 选项列表 -->
        <scroll-view class="zq-selector__list" scroll-y>
          <view v-if="!filteredOptions.length" class="zq-selector__empty">
            <zq-empty :description="t('common.noData')" size="small" />
          </view>
          <template v-else>
            <view
              v-for="option in filteredOptions"
              :key="getOptionValue(option)"
              class="zq-selector__item"
              :class="{ 
                'zq-selector__item--selected': isSelected(option),
                'zq-selector__item--disabled': option.disabled
              }"
              @click="handleSelect(option)"
            >
              <text>{{ getOptionLabel(option) }}</text>
              <zq-icon
                v-if="isSelected(option)"
                name="check"
                :size="18"
                color="var(--color-primary)"
              />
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
  labelKey: {
    type: String,
    default: 'label'
  },
  valueKey: {
    type: String,
    default: 'value'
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
  filterable: {
    type: Boolean,
    default: false
  },
  separator: {
    type: String,
    default: ', '
  },
  error: {
    type: Boolean,
    default: false
  },
  errorMessage: {
    type: String,
    default: ''
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const showPopup = ref(false)
const searchKeyword = ref('')
const tempSelected = ref([]) // 临时选中值（多选时使用）

// 获取选项的值
function getOptionValue(option) {
  if (typeof option === 'object') {
    return option[props.valueKey]
  }
  return option
}

// 获取选项的标签
function getOptionLabel(option) {
  if (typeof option === 'object') {
    return option[props.labelKey]
  }
  return option
}

// 过滤后的选项
const filteredOptions = computed(() => {
  if (!searchKeyword.value) return props.options
  const keyword = searchKeyword.value.toLowerCase()
  return props.options.filter(option => {
    const label = getOptionLabel(option)
    return String(label).toLowerCase().includes(keyword)
  })
})

// 显示值
const displayValue = computed(() => {
  if (!props.modelValue || (Array.isArray(props.modelValue) && !props.modelValue.length)) {
    return ''
  }
  
  const values = Array.isArray(props.modelValue) ? props.modelValue : [props.modelValue]
  const labels = values.map(val => {
    const option = props.options.find(o => getOptionValue(o) === val)
    return option ? getOptionLabel(option) : val
  })
  
  return labels.join(props.separator)
})

// 是否已选中（弹窗内用 tempSelected 判断，保证单选也能实时高亮）
function isSelected(option) {
  const value = getOptionValue(option)
  return tempSelected.value.includes(value)
}

// 点击打开选择器
function handleClick() {
  if (props.disabled || props.readonly) return
  showPopup.value = true
  searchKeyword.value = ''
  // 初始化临时选中值（单选/多选都需要）
  if (props.multiple) {
    tempSelected.value = Array.isArray(props.modelValue) ? [...props.modelValue] : []
  } else {
    tempSelected.value = props.modelValue !== '' && props.modelValue !== null && props.modelValue !== undefined
      ? [props.modelValue]
      : []
  }
}

// 选择选项
function handleSelect(option) {
  if (option.disabled) return
  
  const value = getOptionValue(option)
  
  if (props.multiple) {
    // 多选模式：切换选中状态
    const index = tempSelected.value.indexOf(value)
    if (index > -1) {
      tempSelected.value.splice(index, 1)
    } else {
      tempSelected.value.push(value)
    }
  } else {
    // 单选模式：更新临时选中值，等待确认
    tempSelected.value = [value]
  }
}

// 取消
function handleCancel() {
  showPopup.value = false
}

// 确认
function handleConfirm() {
  if (props.multiple) {
    emit('update:modelValue', [...tempSelected.value])
    emit('change', [...tempSelected.value])
  } else {
    const value = tempSelected.value[0] ?? ''
    emit('update:modelValue', value)
    emit('change', value)
  }
  showPopup.value = false
}
</script>

<style lang="scss" scoped>
.zq-selector__popup {
  height: 60vh;
  display: flex;
  flex-direction: column;
  background-color: var(--color-bg-card);
}

.zq-selector__popup-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-selector__popup-title {
  font-size: 32rpx;
  font-weight: 500;
  color: var(--color-text-primary);
}

.zq-selector__popup-cancel {
  font-size: 28rpx;
  color: var(--color-text-secondary);
  padding: 8rpx 16rpx;
}

.zq-selector__popup-confirm {
  font-size: 28rpx;
  color: var(--color-primary);
  font-weight: 500;
  padding: 8rpx 16rpx;
}

.zq-selector__search {
  padding: 16rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-selector__list {
  flex: 1;
  height: 0;
}

.zq-selector__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 200rpx;
}

.zq-selector__item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 24rpx 32rpx;
  border-bottom: 1rpx solid var(--color-divider);
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-selector__item--selected {
  color: var(--color-primary);
  font-weight: 500;
}

.zq-selector__item--disabled {
  color: var(--color-text-placeholder);
  background-color: var(--color-bg-page);
}

.zq-selector--error {
  :deep(.zq-cell__value) {
    color: var(--color-error);
  }
}

.zq-selector__error-msg {
  padding: 8rpx 32rpx;
  background-color: var(--color-bg-card);
  border-bottom: 1rpx solid var(--color-divider);
}

.zq-selector__error-text {
  font-size: 24rpx;
  color: var(--color-error);
}
</style>
