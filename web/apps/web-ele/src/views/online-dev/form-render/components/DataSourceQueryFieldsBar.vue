<script lang="ts" setup>
/**
 * 数据源视图顶部查询栏（表格 / 卡片共用）
 */
import { Search } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElDatePicker,
  ElInput,
  ElOption,
  ElSelect,
  ElTimePicker,
} from 'element-plus';

import { DeptSelector } from '#/components/zq-form/dept-selector';
import { FormSelector } from '#/components/zq-form/form-selector';
import { PostSelector } from '#/components/zq-form/post-selector';
import { RoleSelector } from '#/components/zq-form/role-selector';
import { TableSelector } from '#/components/zq-form/table-selector';
import { UserSelector } from '#/components/zq-form/user-selector';

defineOptions({ name: 'DataSourceQueryFieldsBar' });

defineProps<{
  fields: Array<Record<string, any>>;
}>();

const model = defineModel<Record<string, any>>({ required: true });

const emit = defineEmits<{
  search: [];
  reset: [];
}>();

function queryFieldStyle(field: { width?: number }) {
  const w = Number(field.width);
  if ([3, 4, 6, 8, 12, 24].includes(w)) {
    const px = Math.max(120, Math.round((w / 24) * 480));
    return { width: `${px}px` };
  }
  return { width: `${w > 0 ? w : 160}px` };
}

function datePickerType(field: {
  type?: string;
  showTime?: boolean;
}) {
  const isRange = field.type === 'range';
  if (isRange) {
    return field.showTime ? 'datetimerange' : 'daterange';
  }
  return field.showTime ? 'datetime' : 'date';
}

function dateValueFormat(field: { showTime?: boolean }) {
  return field.showTime ? 'YYYY-MM-DD HH:mm:ss' : 'YYYY-MM-DD';
}

function componentKey(field: Record<string, any>) {
  return field.originalComponent || field.component || '';
}

function isTimeField(field: Record<string, any>) {
  return (
    field.originalComponent === 'time' ||
    field.originalComponent === 'time-picker'
  );
}

function isDateField(field: Record<string, any>) {
  if (isTimeField(field)) return false;
  return (
    field.type === 'range' ||
    field.component === 'date' ||
    field.component === 'date-picker' ||
    field.originalComponent === 'date' ||
    field.originalComponent === 'date-picker'
  );
}
</script>

<template>
  <div class="flex flex-wrap items-end gap-3">
    <div
      v-for="field in fields"
      :key="field.field"
      class="flex flex-col gap-1"
      :style="queryFieldStyle(field)"
    >
      <span class="text-muted-foreground text-xs">{{ field.label }}</span>

      <UserSelector
        v-if="
          field.component === 'user-selector' ||
          field.originalComponent === 'user-selector'
        "
        v-model="model[field.field]"
        :multiple="field.multiple"
        clearable
      />
      <DeptSelector
        v-else-if="
          ['department-selector', 'dept-selector', 'dept-select'].includes(
            componentKey(field),
          )
        "
        v-model="model[field.field]"
        :multiple="field.multiple"
        clearable
      />
      <PostSelector
        v-else-if="
          ['post-selector', 'position-selector'].includes(componentKey(field))
        "
        v-model="model[field.field]"
        :multiple="field.multiple"
        clearable
      />
      <RoleSelector
        v-else-if="
          field.component === 'role-selector' ||
          field.originalComponent === 'role-selector'
        "
        v-model="model[field.field]"
        :multiple="field.multiple"
        clearable
      />
      <FormSelector
        v-else-if="
          field.component === 'form-selector' ||
          field.originalComponent === 'form-selector'
        "
        v-model="model[field.field]"
        :form-code="field.formCode"
        :multiple="field.multiple"
        clearable
      />
      <TableSelector
        v-else-if="
          field.component === 'table-selector' ||
          field.originalComponent === 'table-selector'
        "
        v-model="model[field.field]"
        :multiple="field.multiple"
        clearable
      />
      <ElTimePicker
        v-else-if="isTimeField(field)"
        v-model="model[field.field]"
        value-format="HH:mm:ss"
        size="default"
        class="!w-full"
        clearable
      />
      <ElDatePicker
        v-else-if="isDateField(field)"
        v-model="model[field.field]"
        :type="datePickerType(field)"
        :value-format="dateValueFormat(field)"
        size="default"
        class="!w-full"
        clearable
      />
      <ElSelect
        v-else-if="field.component === 'select' || field.type === 'in'"
        v-model="model[field.field]"
        :multiple="field.multiple || field.type === 'in'"
        filterable
        clearable
        collapse-tags
        allow-create
        class="w-full"
      >
        <ElOption
          v-for="opt in field.options || []"
          :key="String(opt.value)"
          :label="opt.label"
          :value="opt.value"
        />
      </ElSelect>
      <ElInput
        v-else
        v-model="model[field.field]"
        clearable
        :placeholder="field.label"
        @keyup.enter="emit('search')"
      />
    </div>
    <div class="flex items-center gap-2 pb-0.5">
      <ElButton type="primary" :icon="Search" @click="emit('search')">
        {{ $t('common.search') }}
      </ElButton>
      <ElButton @click="emit('reset')">
        {{ $t('common.reset') }}
      </ElButton>
    </div>
  </div>
</template>
