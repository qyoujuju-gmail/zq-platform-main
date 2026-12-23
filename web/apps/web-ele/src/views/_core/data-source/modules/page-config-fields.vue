<script setup lang="ts">
import type { PageConfig } from '#/api/core/data-source';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import {
  ElCol,
  ElDivider,
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElRow,
  ElSwitch,
  ElTooltip,
} from 'element-plus';

const model = defineModel<PageConfig>({ required: true });

const pageParam = computed({
  get: () => model.value.page_param ?? 'page',
  set: (v: string) => {
    model.value = { ...model.value, page_param: v };
  },
});

const pageSizeParam = computed({
  get: () => model.value.page_size_param ?? 'pageSize',
  set: (v: string) => {
    model.value = { ...model.value, page_size_param: v };
  },
});

const defaultPageSize = computed({
  get: () => model.value.default_page_size ?? 20,
  set: (v: number | undefined) => {
    model.value = { ...model.value, default_page_size: v ?? 20 };
  },
});

const listPath = computed({
  get: () => model.value.list_path ?? '',
  set: (v: string) => {
    model.value = { ...model.value, list_path: v };
  },
});

const totalPath = computed({
  get: () => model.value.total_path ?? '',
  set: (v: string) => {
    model.value = { ...model.value, total_path: v };
  },
});

const countSql = computed({
  get: () => model.value.count_sql ?? '',
  set: (v: string) => {
    model.value = { ...model.value, count_sql: v };
  },
});

const autoCount = computed({
  get: () => model.value.auto_count !== false,
  set: (v: boolean) => {
    model.value = { ...model.value, auto_count: v };
  },
});
</script>

<template>
  <ElDivider content-position="left">
    {{ $t('data-source.pageConfig') }}
    <ElTooltip :content="$t('data-source.pageConfigTip')">
      <span class="text-muted-foreground ml-1 cursor-help">(?)</span>
    </ElTooltip>
  </ElDivider>
  <ElRow :gutter="16">
    <ElCol :span="8">
      <ElFormItem :label="$t('data-source.pageParam')">
        <ElInput v-model="pageParam" placeholder="page" />
      </ElFormItem>
    </ElCol>
    <ElCol :span="8">
      <ElFormItem :label="$t('data-source.pageSizeParam')">
        <ElInput v-model="pageSizeParam" placeholder="pageSize" />
      </ElFormItem>
    </ElCol>
    <ElCol :span="8">
      <ElFormItem :label="$t('data-source.defaultPageSize')">
        <ElInputNumber
          v-model="defaultPageSize"
          :min="1"
          :max="1000"
          class="w-full"
        />
      </ElFormItem>
    </ElCol>
  </ElRow>
  <ElRow :gutter="16">
    <ElCol :span="12">
      <ElFormItem :label="$t('data-source.listPath')">
        <ElInput
          v-model="listPath"
          :placeholder="$t('data-source.listPathPlaceholder')"
        />
      </ElFormItem>
    </ElCol>
    <ElCol :span="12">
      <ElFormItem :label="$t('data-source.totalPath')">
        <ElInput
          v-model="totalPath"
          :placeholder="$t('data-source.totalPathPlaceholder')"
        />
      </ElFormItem>
    </ElCol>
  </ElRow>
  <ElFormItem :label="$t('data-source.autoCount')">
    <ElSwitch v-model="autoCount" />
    <span class="text-muted-foreground ml-2 text-xs">
      {{ $t('data-source.autoCountTip') }}
    </span>
  </ElFormItem>
  <ElFormItem :label="$t('data-source.countSql')">
    <ElInput
      v-model="countSql"
      type="textarea"
      :rows="3"
      :placeholder="$t('data-source.countSqlPlaceholder')"
    />
  </ElFormItem>
</template>
