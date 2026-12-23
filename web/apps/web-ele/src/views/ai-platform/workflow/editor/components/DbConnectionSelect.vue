<script setup lang="ts">
import { onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElAlert, ElFormItem, ElOption, ElSelect } from 'element-plus';

import { getDatabaseConfigsApi } from '#/api/core/database-manager';

import type { DbConfigInfo } from './DbConfigSummary.vue';

const props = withDefaults(
  defineProps<{
    modelValue?: string;
    writeMode?: boolean;
    /** 内联模式：不包裹 ElFormItem，由父级布局 */
    inline?: boolean;
    size?: 'default' | 'large' | 'small';
    /** 允许空值，不自动回退到 default */
    allowEmpty?: boolean;
    placeholder?: string;
  }>(),
  {
    modelValue: 'default',
    writeMode: false,
    inline: false,
    size: 'default',
    allowEmpty: false,
    placeholder: '',
  },
);

const emit = defineEmits<{
  'update:modelValue': [value: string];
  change: [payload: Pick<DbConfigInfo, 'database' | 'dbName' | 'dbType'>];
}>();

const loading = ref(false);
const options = ref<
  Array<{
    db_name: string;
    db_type: string;
    display_name?: string;
    name: string;
  }>
>([]);

async function loadOptions() {
  loading.value = true;
  try {
    options.value = await getDatabaseConfigsApi();
  } catch (error) {
    console.error('Failed to load database configs:', error);
  } finally {
    loading.value = false;
  }
}

function handleChange(value: string) {
  const nextValue = value || '';
  emit('update:modelValue', nextValue);
  if (!nextValue) {
    emit('change', {
      dbName: '',
      dbType: 'postgresql',
      database: '',
    });
    return;
  }
  const selected = options.value.find((item) => item.db_name === nextValue);
  emit('change', {
    dbName: nextValue,
    dbType: selected?.db_type || 'postgresql',
    database: selected?.database || '',
  });
}

watch(
  () => props.modelValue,
  (value) => {
    if (!value && !props.allowEmpty) {
      emit('update:modelValue', 'default');
    }
  },
  { immediate: true },
);

onMounted(loadOptions);
</script>

<template>
  <ElFormItem
    v-if="!inline"
    :label="$t('ai-platform.workflow.editor.dbConnection.connectionLabel')"
  >
    <ElSelect
      :model-value="modelValue"
      :loading="loading"
      :size="size"
      class="w-full"
      filterable
      :clearable="allowEmpty"
      :placeholder="
        placeholder ||
        $t('ai-platform.workflow.editor.dbConnection.connectionLabel')
      "
      @change="handleChange"
    >
      <ElOption
        v-for="item in options"
        :key="item.db_name"
        :label="item.display_name || item.name"
        :value="item.db_name"
      >
        <span>{{ item.display_name || item.name }}</span>
        <span class="text-muted-foreground ml-2 text-xs">({{ item.db_type }})</span>
      </ElOption>
    </ElSelect>
    <ElAlert
      v-if="writeMode && modelValue === 'default'"
      class="mt-2"
      type="warning"
      :closable="false"
      show-icon
    >
      <template #title>
        <span class="text-xs">{{
          $t('ai-platform.workflow.editor.dbConnection.defaultWriteWarning')
        }}</span>
      </template>
    </ElAlert>
  </ElFormItem>
  <div v-else class="w-full min-w-0">
    <ElSelect
      :model-value="modelValue"
      :loading="loading"
      :size="size"
      class="w-full"
      filterable
      :clearable="allowEmpty"
      :placeholder="
        placeholder ||
        $t('ai-platform.workflow.editor.dbConnection.connectionLabel')
      "
      @change="handleChange"
    >
      <ElOption
        v-for="item in options"
        :key="item.db_name"
        :label="item.display_name || item.name"
        :value="item.db_name"
      >
        <span>{{ item.display_name || item.name }}</span>
        <span class="text-muted-foreground ml-2 text-xs">({{ item.db_type }})</span>
      </ElOption>
    </ElSelect>
    <ElAlert
      v-if="writeMode && modelValue === 'default'"
      class="mt-2"
      type="warning"
      :closable="false"
      show-icon
    >
      <template #title>
        <span class="text-xs">{{
          $t('ai-platform.workflow.editor.dbConnection.defaultWriteWarning')
        }}</span>
      </template>
    </ElAlert>
  </div>
</template>
