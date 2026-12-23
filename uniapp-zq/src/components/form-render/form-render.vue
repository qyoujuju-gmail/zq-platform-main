<template>
  <view class="form-render" :style="formStyle">
    <view v-if="loading" class="form-render__loading">
      <zq-loading />
    </view>
    <view v-else-if="!formItems.length" class="form-render__empty">
      <zq-empty :description="t('form.noFields')" />
    </view>
    <view v-else class="form-render__content">
      <template v-for="(group, groupIndex) in groupedItems" :key="groupIndex">
        <!-- 独立渲染的组件（alert/title/tabs/steps/sub-table） -->
        <template v-if="group.type === 'separator'">
          <form-render-item
            :item="group.item"
            :model-value="formData[group.item.field]"
            :form-data="formData"
            :readonly="readonly"
            :is-edit="isEdit"
            :field-permissions="fieldPermissions"
            :errors="errors"
            :script-disabled="isItemScriptDisabled(group.item)"
            @update:model-value="handleFieldChange(group.item.field, $event)"
            @fill-fields="handleFillFields"
            @select-item="handleSelectItem"
          />
        </template>
        <!-- 表单项组 -->
        <view v-else-if="group.items && group.items.length" class="form-render__group">
          <template v-for="(item, itemIndex) in group.items" :key="item.id">
            <form-render-item
              :item="item"
              :model-value="formData[item.field]"
              :form-data="formData"
              :readonly="readonly"
              :is-edit="isEdit"
              :field-permissions="fieldPermissions"
              :errors="errors"
              :script-disabled="isItemScriptDisabled(item)"
              :is-last="itemIndex === group.items.length - 1"
              @update:model-value="handleFieldChange(item.field, $event)"
              @fill-fields="handleFillFields"
              @select-item="handleSelectItem"
            />
          </template>
        </view>
      </template>
    </view>
  </view>
</template>

<script setup>
import { computed, provide, toRef } from 'vue'
import { useI18n } from 'vue-i18n'
import FormRenderItem from './form-render-item.vue'
import { evaluateItemVisibility } from '../../composables/useFormulaCalculation.js'
import { useFormFormula } from '../../composables/useFormFormula.js'
import { setupReverseAutoFill } from '../../composables/useReverseAutoFill.js'
import { isFieldScriptDisabled, supportsFullFormScript } from '../../utils/platform-script.js'

const { t } = useI18n()

const props = defineProps({
  // 表单配置
  formConfig: {
    type: Object,
    default: () => ({})
  },
  // 表单数据
  formData: {
    type: Object,
    default: () => ({})
  },
  // 是否只读
  readonly: {
    type: Boolean,
    default: false
  },
  // 是否为编辑已有记录
  isEdit: {
    type: Boolean,
    default: false
  },
  // 字段权限
  fieldPermissions: {
    type: Object,
    default: () => ({})
  },
  // 加载状态
  loading: {
    type: Boolean,
    default: false
  },
  // 校验错误
  errors: {
    type: Object,
    default: () => ({})
  },
  formCode: {
    type: String,
    default: ''
  },
  editId: {
    type: [String, Number],
    default: ''
  },
  mode: {
    type: String,
    default: 'view'
  },
  routeQuery: {
    type: Object,
    default: () => ({})
  }
})

const emit = defineEmits(['update:formData', 'field-change', 'select-item'])

// 表单项列表
const formItems = computed(() => {
  return props.formConfig?.items || []
})

// 表单样式
const formStyle = computed(() => {
  const conf = props.formConfig || {}
  return {
    padding: `${conf.formPaddingTop || conf.formPadding || 0}rpx ${conf.formPaddingRight || conf.formPadding || 0}rpx ${conf.formPaddingBottom || conf.formPadding || 0}rpx ${conf.formPaddingLeft || conf.formPadding || 0}rpx`,
    backgroundColor: conf.formBackground || 'transparent'
  }
})

// 独立渲染的组件类型（不能被包进 form-render__group，否则会互相影响布局）
// tabs/steps 是独立容器，必须单独成组；alert/title 是分隔符
// grid/collapse/sub-table 在 form-render-item 内部自己处理，可以和普通字段同组
const SEPARATOR_TYPES = ['alert', 'title', 'tabs', 'steps', 'collapse', 'sub-table', 'signature-pad', 'qrcode-generator', 'barcode-generator']

// 公式自动计算
useFormFormula(toRef(props, 'formData'), computed(() => props.formConfig))

// 过滤可见的表单项（排除隐藏字段和移动端隐藏字段）
const visibleItems = computed(() => {
  return formItems.value.filter((item) => {
    if (
      (item.type === 'button' || item.type === 'button-dropdown') &&
      !supportsFullFormScript()
    ) {
      return false
    }
    if (item.mobileOptions?.hidden) return false
    const perm = props.fieldPermissions[item.field]
    if (perm?.permission_type === 'hidden') return false
    return evaluateItemVisibility(item, props.formData, props.formData)
  })
})

function isItemScriptDisabled(item) {
  if (!item?.field) return false
  return isFieldScriptDisabled(props.formData, item.field)
}

// 将表单项按 alert/title 分组
const groupedItems = computed(() => {
  const groups = []
  let currentGroup = { type: 'items', items: [] }
  
  for (const item of visibleItems.value) {
    if (SEPARATOR_TYPES.includes(item.type)) {
      // 如果当前组有内容，先保存
      if (currentGroup.items.length > 0) {
        groups.push(currentGroup)
      }
      // 添加分隔组件
      groups.push({ type: 'separator', item })
      // 开始新组
      currentGroup = { type: 'items', items: [] }
    } else {
      currentGroup.items.push(item)
    }
  }
  
  // 保存最后一组
  if (currentGroup.items.length > 0) {
    groups.push(currentGroup)
  }
  
  return groups
})

// 处理字段值变化
function handleFieldChange(field, value) {
  // 处理嵌套容器传递的 { field, value } 格式
  let actualField = field
  let actualValue = value
  if (value && typeof value === 'object' && 'field' in value && 'value' in value) {
    actualField = value.field
    actualValue = value.value
  }
  const newData = { [actualField]: actualValue }
  emit('update:formData', newData)
  emit('field-change', { field: actualField, value: actualValue })
}

// 处理 OCR 批量填充
function handleFillFields(data) {
  if (!data || typeof data !== 'object') return
  emit('update:formData', data)
  emit('field-change', { field: '__fill_fields__', value: data })
}

// 处理选中项变化（用于值关联）
function handleSelectItem(data) {
  emit('select-item', data)
}

// 关联自动填充：源字段变化 → 反查关联表单 → 写入目标字段
setupReverseAutoFill({
  formConfig: computed(() => props.formConfig),
  formData: () => props.formData,
  t,
  onApply: (updates, filledTargetFields) => {
    emit('update:formData', updates)
    for (const field of filledTargetFields) {
      emit('select-item', {
        field,
        selectedItem: updates[`${field}_selectedItem`],
        selectedItems: updates[`${field}_selectedItems`],
      })
    }
  },
})

// 提供给子组件的上下文
provide('formRenderContext', {
  formData: computed(() => props.formData),
  readonly: computed(() => props.readonly),
  fieldPermissions: computed(() => props.fieldPermissions),
})

provide('formScriptContext', computed(() => ({
  formCode: props.formCode,
  editId: props.editId,
  mode: props.mode,
  routeQuery: props.routeQuery,
  formData: props.formData,
})))
</script>

<style lang="scss" scoped>
.form-render {
  width: 100%;
  background-color: var(--color-bg-page);
  box-sizing: border-box;
}

.form-render__loading {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 300rpx;
}

.form-render__empty {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 300rpx;
}

.form-render__content {
  width: 100%;
}

.form-render__group {
  background-color: var(--color-bg-card);
  border-radius: 40rpx;
  overflow: hidden;
  margin-bottom: 0;
}
</style>
