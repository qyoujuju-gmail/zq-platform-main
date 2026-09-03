<template>
  <!--
    FormRenderer — 表单渲染抽象组件（占位，待 Agent F 实现完整渲染逻辑）
    接收三个 props：
      formConfig: 表单字段定义（组件列表 + 布局）
      formData:   表单数据（字段 key → value）
      fieldAuth:  字段权限（{fieldKey: "editable"|"readonly"|"hidden"}）
    渲染规则：
      editable → 白底 + 边框，可输入
      readonly → 灰底，禁用态
      hidden   → 不渲染
  -->
  <div class="form-renderer space-y-4">
    <template v-for="field in fields" :key="field.key">
      <div v-if="getAccess(field.key) !== 'hidden'" class="form-field">
        <label class="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
          {{ field.label }}
          <span v-if="field.required" class="text-red-500">*</span>
        </label>

        <!-- 文本输入 -->
        <el-input
          v-if="field.type === 'text' || field.type === 'textarea'"
          :type="field.type === 'textarea' ? 'textarea' : 'text'"
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
          :class="fieldClass(field.key)"
          :placeholder="field.placeholder || ''"
          @update:model-value="(val: any) => emit('update:field', field.key, val)"
        />

        <!-- 数字输入 -->
        <el-input-number
          v-else-if="field.type === 'number'"
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
          controls-position="right"
        />

        <!-- 日期选择 -->
        <el-date-picker
          v-else-if="field.type === 'date'"
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
          type="date"
          placeholder="选择日期"
        />

        <!-- 下拉选择 -->
        <el-select
          v-else-if="field.type === 'select'"
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
          placeholder="请选择"
        >
          <el-option
            v-for="opt in field.options || []"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </el-select>

        <!-- 人员选择 -->
        <el-input
          v-else-if="field.type === 'user'"
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
          placeholder="选择人员"
        />

        <!-- 文件上传 -->
        <el-upload
          v-else-if="field.type === 'file'"
          :disabled="getAccess(field.key) === 'readonly'"
          action="#"
          :auto-upload="false"
        >
          <el-button size="small" :disabled="getAccess(field.key) === 'readonly'">上传文件</el-button>
        </el-upload>

        <!-- 兜底：文本输入 -->
        <el-input
          v-else
          :model-value="formData[field.key]"
          :disabled="getAccess(field.key) === 'readonly'"
        />
      </div>
    </template>

    <!-- 空状态 -->
    <div v-if="!fields.length" class="text-center text-gray-400 py-8">
      暂无表单字段
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

export interface FormField {
  key: string
  label: string
  type: 'text' | 'textarea' | 'number' | 'date' | 'select' | 'user' | 'file'
  required?: boolean
  placeholder?: string
  options?: Array<{ label: string; value: any }>
}

const props = defineProps<{
  formConfig: { fields?: FormField[] } | any
  formData: Record<string, any>
  fieldAuth: Record<string, string>  // {fieldKey: "editable"|"readonly"|"hidden"}
}>()

const emit = defineEmits<{
  'update:field': [key: string, value: any]
}>()

const fields = computed<FormField[]>(() => props.formConfig?.fields || [])

function getAccess(key: string): string {
  return props.fieldAuth?.[key] || 'editable'  // 默认可编辑
}

function fieldClass(key: string) {
  const access = getAccess(key)
  if (access === 'readonly') return 'bg-gray-50 border-gray-200'
  if (access === 'hidden') return 'hidden'
  return ''
}
</script>
