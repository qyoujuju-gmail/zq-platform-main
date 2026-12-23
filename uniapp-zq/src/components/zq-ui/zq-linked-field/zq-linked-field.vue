<template>
  <view class="zq-linked-field">
    <view class="zq-linked-field__content">
      <text v-if="displayValue" class="zq-linked-field__value">{{ displayValue }}</text>
      <text v-else class="zq-linked-field__placeholder">{{ placeholder || t('linkedField.placeholder') }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'

const { t } = useI18n()

const props = defineProps({
  modelValue: {
    type: [String, Number],
    default: ''
  },
  // 源字段（选择组件的字段名）
  sourceField: {
    type: String,
    default: ''
  },
  // 要显示的字段名（从选中项中取哪个字段的值）
  displayField: {
    type: String,
    default: ''
  },
  // 表单数据
  formData: {
    type: Object,
    default: () => ({})
  },
  // 占位符
  placeholder: {
    type: String,
    default: ''
  },
  // 是否禁用
  disabled: {
    type: Boolean,
    default: true
  },
  // 是否只读
  readonly: {
    type: Boolean,
    default: true
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

// 显示值
const displayValue = ref('')

// 计算显示值的函数
function computeDisplayValue() {
  if (!props.sourceField || !props.displayField || !props.formData) {
    return ''
  }

  // 获取源字段的值（可能是选中项的完整对象或者ID）
  const sourceValue = props.formData[props.sourceField]
  
  // 如果源字段值是对象，直接从中取 displayField
  if (sourceValue && typeof sourceValue === 'object' && !Array.isArray(sourceValue)) {
    return sourceValue[props.displayField] ?? ''
  }

  // 如果源字段值是数组（多选），取第一个的 displayField
  if (Array.isArray(sourceValue) && sourceValue.length > 0) {
    const firstItem = sourceValue[0]
    if (typeof firstItem === 'object' && firstItem !== null) {
      return firstItem[props.displayField] ?? ''
    }
  }

  // 如果有 _selectedItem 存储的完整对象
  const selectedItemKey = `${props.sourceField}_selectedItem`
  const selectedItem = props.formData[selectedItemKey]
  if (selectedItem && typeof selectedItem === 'object') {
    return selectedItem[props.displayField] ?? ''
  }

  // 如果有 _selectedItems 存储的完整对象数组
  const selectedItemsKey = `${props.sourceField}_selectedItems`
  const selectedItems = props.formData[selectedItemsKey]
  if (Array.isArray(selectedItems) && selectedItems.length > 0) {
    const firstItem = selectedItems[0]
    if (typeof firstItem === 'object' && firstItem !== null) {
      return firstItem[props.displayField] ?? ''
    }
  }

  return ''
}

// 监听 formData 中相关字段的变化
watch(
  () => {
    if (!props.sourceField || !props.formData) return undefined
    // 返回需要监听的值
    return {
      sourceValue: props.formData[props.sourceField],
      selectedItem: props.formData[`${props.sourceField}_selectedItem`],
      selectedItems: props.formData[`${props.sourceField}_selectedItems`]
    }
  },
  () => {
    const newVal = computeDisplayValue()
    displayValue.value = newVal
    if (newVal !== props.modelValue) {
      emit('update:modelValue', newVal || undefined)
      emit('change', newVal || undefined)
    }
  },
  { immediate: true, deep: true }
)
</script>

<style lang="scss" scoped>
.zq-linked-field {
  width: 100%;
}

.zq-linked-field__content {
  padding: 20rpx 0;
  min-height: 48rpx;
  display: flex;
  align-items: center;
}

.zq-linked-field__value {
  font-size: 28rpx;
  color: var(--color-text-primary);
}

.zq-linked-field__placeholder {
  font-size: 28rpx;
  color: var(--color-text-placeholder);
}
</style>
