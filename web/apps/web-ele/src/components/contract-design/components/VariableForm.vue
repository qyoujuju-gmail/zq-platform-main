<script setup lang="ts">
import type { VariableConfig } from '../store/contractDesignStore';

import { computed, ref, watch } from 'vue';

import { AlertCircle, Check, Edit3 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElCard,
  ElDatePicker,
  ElForm,
  ElFormItem,
  ElIcon,
  ElInput,
  ElInputNumber,
  ElOption,
  ElSelect,
  ElTag,
} from 'element-plus';

const props = defineProps<{
  disabled?: boolean;
  modelValue: Record<string, string>;
  variables: VariableConfig[];
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: Record<string, string>): void;
  (e: 'change', code: string, value: string): void;
}>();

// 本地表单数据
const formData = ref<Record<string, any>>({});

// 初始化表单数据
watch(
  () => props.modelValue,
  (val) => {
    formData.value = { ...val };
  },
  { immediate: true, deep: true },
);

// 更新值
const updateValue = (code: string, value: any) => {
  let strValue = '';

  if (value === null || value === undefined) {
    strValue = '';
  } else if (value instanceof Date) {
    strValue = formatDate(value);
  } else {
    strValue = String(value);
  }

  formData.value[code] = strValue;

  const newData = { ...formData.value };
  emit('update:modelValue', newData);
  emit('change', code, strValue);
};

// 格式化日期
const formatDate = (date: Date, format?: string) => {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');

  if (format === 'YYYY-MM-DD') {
    return `${year}-${month}-${day}`;
  } else if (format === 'YYYY/MM/DD') {
    return `${year}/${month}/${day}`;
  }
  return `${year}年${month}月${day}日`;
};

// 格式化金额
const formatMoney = (value: number) => {
  return new Intl.NumberFormat('zh-CN', {
    style: 'currency',
    currency: 'CNY',
  }).format(value);
};

// 按分类分组变量
const groupedVariables = computed(() => {
  const groups: Record<string, VariableConfig[]> = {
    party_a: [],
    party_b: [],
    contract: [],
    other: [],
  };

  props.variables.forEach((v) => {
    if (v.code.startsWith('party_a_')) {
      groups.party_a.push(v);
    } else if (v.code.startsWith('party_b_')) {
      groups.party_b.push(v);
    } else if (
      v.code.startsWith('contract_') ||
      v.code.includes('date') ||
      v.code.includes('location')
    ) {
      groups.contract.push(v);
    } else {
      groups.other.push(v);
    }
  });

  return groups;
});

// 分组标签
const getGroupLabel = (group: string) => {
  const labels: Record<string, string> = {
    party_a: $t('contract-design.partyAInfo'),
    party_b: $t('contract-design.partyBInfo'),
    contract: $t('contract-design.contractInfo'),
    other: $t('contract-design.otherInfo'),
  };
  return labels[group] || group;
};

// 变量类型标签
const typeLabels: Record<string, string> = {
  text: '文本',
  number: '数字',
  date: '日期',
  money: '金额',
  select: '选择',
};

// 检查变量是否已填写
const isFilled = (code: string) => {
  const value = formData.value[code];
  return value !== undefined && value !== null && value !== '';
};

// 获取填写进度
const fillProgress = computed(() => {
  const required = props.variables.filter((v) => v.required);
  if (required.length === 0) return 100;

  const filled = required.filter((v) => isFilled(v.code));
  return Math.round((filled.length / required.length) * 100);
});

// 未填写的必填变量
const unfilledRequired = computed(() => {
  return props.variables.filter((v) => v.required && !isFilled(v.code));
});
</script>

<template>
  <div class="variable-form">
    <!-- 填写进度 -->
    <div
      class="mb-4 flex items-center justify-between rounded bg-[var(--el-fill-color-light)] p-3"
    >
      <div class="flex items-center gap-2">
        <ElIcon :size="16" class="text-[var(--el-color-primary)]">
          <Edit3 />
        </ElIcon>
        <span class="text-sm">变量填写进度</span>
      </div>
      <div class="flex items-center gap-2">
        <span
          class="text-sm font-medium"
          :class="{
            'text-[var(--el-color-success)]': fillProgress === 100,
            'text-[var(--el-color-warning)]': fillProgress < 100,
          }"
        >
          {{ fillProgress }}%
        </span>
        <ElIcon
          v-if="fillProgress === 100"
          :size="16"
          class="text-[var(--el-color-success)]"
        >
          <Check />
        </ElIcon>
      </div>
    </div>

    <!-- 未填写提示 -->
    <div
      v-if="unfilledRequired.length > 0"
      class="mb-4 flex items-start gap-2 rounded border border-[var(--el-color-warning-light-5)] bg-[var(--el-color-warning-light-9)] p-3"
    >
      <ElIcon :size="16" class="mt-0.5 text-[var(--el-color-warning)]">
        <AlertCircle />
      </ElIcon>
      <div class="flex-1">
        <div class="mb-1 text-sm font-medium text-[var(--el-color-warning)]">
          以下必填项尚未填写：
        </div>
        <div class="flex flex-wrap gap-1">
          <ElTag
            v-for="v in unfilledRequired"
            :key="v.code"
            size="small"
            type="warning"
          >
            {{ v.name }}
          </ElTag>
        </div>
      </div>
    </div>

    <!-- 分组表单 -->
    <template v-for="(groupVars, groupKey) in groupedVariables" :key="groupKey">
      <ElCard v-if="groupVars.length > 0" shadow="never" class="mb-4">
        <template #header>
          <span class="text-sm font-medium">{{ groupLabels[groupKey] }}</span>
        </template>

        <ElForm label-position="top" size="default">
          <div class="grid grid-cols-2 gap-x-4">
            <ElFormItem
              v-for="variable in groupVars"
              :key="variable.code"
              :label="variable.name"
              :required="variable.required"
            >
              <!-- 文本输入 -->
              <ElInput
                v-if="variable.type === 'text'"
                v-model="formData[variable.code]"
                :placeholder="`请输入${variable.name}`"
                :disabled="disabled"
                clearable
                @change="updateValue(variable.code, formData[variable.code])"
              />

              <!-- 数字输入 -->
              <ElInputNumber
                v-else-if="variable.type === 'number'"
                v-model="formData[variable.code]"
                :placeholder="`请输入${variable.name}`"
                :disabled="disabled"
                :controls="false"
                class="w-full"
                @change="updateValue(variable.code, formData[variable.code])"
              />

              <!-- 金额输入 -->
              <ElInputNumber
                v-else-if="variable.type === 'money'"
                v-model="formData[variable.code]"
                :placeholder="`请输入${variable.name}`"
                :disabled="disabled"
                :precision="2"
                :controls="false"
                class="w-full"
                @change="updateValue(variable.code, formData[variable.code])"
              >
                <template #prefix>¥</template>
              </ElInputNumber>

              <!-- 日期选择 -->
              <ElDatePicker
                v-else-if="variable.type === 'date'"
                v-model="formData[variable.code]"
                type="date"
                :placeholder="`请选择${variable.name}`"
                :disabled="disabled"
                :value-format="
                  variable.format === 'YYYY-MM-DD'
                    ? 'YYYY-MM-DD'
                    : variable.format === 'YYYY/MM/DD'
                      ? 'YYYY/MM/DD'
                      : 'YYYY年MM月DD日'
                "
                class="w-full"
                @change="updateValue(variable.code, formData[variable.code])"
              />

              <!-- 选择框 -->
              <ElSelect
                v-else-if="variable.type === 'select'"
                v-model="formData[variable.code]"
                :placeholder="`请选择${variable.name}`"
                :disabled="disabled"
                clearable
                class="w-full"
                @change="updateValue(variable.code, formData[variable.code])"
              >
                <ElOption
                  v-for="opt in variable.options"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>

              <!-- 类型标签 -->
              <template #label>
                <div class="flex items-center gap-2">
                  <span>{{ variable.name }}</span>
                  <ElTag size="small" type="info">
                    {{ typeLabels[variable.type] }}
                  </ElTag>
                  <ElIcon
                    v-if="isFilled(variable.code)"
                    :size="14"
                    class="text-[var(--el-color-success)]"
                  >
                    <Check />
                  </ElIcon>
                </div>
              </template>
            </ElFormItem>
          </div>
        </ElForm>
      </ElCard>
    </template>

    <!-- 空状态 -->
    <div
      v-if="variables.length === 0"
      class="flex h-32 items-center justify-center text-[var(--el-text-color-placeholder)]"
    >
      暂无需要填写的变量
    </div>
  </div>
</template>

<style scoped>
:deep(.el-form-item__label) {
  font-weight: normal;
}

:deep(.el-input-number) {
  width: 100%;
}

:deep(.el-input-number .el-input__wrapper) {
  padding-right: 11px;
  padding-left: 11px;
}
</style>
