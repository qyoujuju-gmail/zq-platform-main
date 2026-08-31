<script setup lang="ts">
import { computed, ref } from 'vue';

import { Eye, Search, Table } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElInput, ElTable, ElTableColumn, ElTag } from 'element-plus';

export interface ObjectListItem {
  description?: string;
  row_count?: number;
  table_name?: string;
  total_size?: string;
  view_name?: string;
  view_type?: string;
  is_updatable?: boolean;
}

interface Props {
  items: ObjectListItem[];
  loading?: boolean;
  objectType: 'table' | 'view';
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
});

const emit = defineEmits<{
  select: [name: string];
}>();

const keyword = ref('');

const nameField = computed(() =>
  props.objectType === 'table' ? 'table_name' : 'view_name',
);

const filteredItems = computed(() => {
  const kw = keyword.value.trim().toLowerCase();
  if (!kw) {
    return props.items;
  }
  return props.items.filter((item) => {
    const name = (item[nameField.value] || '').toLowerCase();
    const desc = (item.description || '').toLowerCase();
    return name.includes(kw) || desc.includes(kw);
  });
});

function getObjectName(row: ObjectListItem) {
  return row[nameField.value] || '';
}

function handleRowClick(row: ObjectListItem) {
  const name = getObjectName(row);
  if (name) {
    emit('select', name);
  }
}
</script>

<template>
  <div class="flex h-full flex-col gap-3">
    <ElInput
      v-model="keyword"
      clearable
      :placeholder="$t('database-manager.searchObjectPlaceholder')"
    >
      <template #prefix>
        <Search :size="16" />
      </template>
    </ElInput>

    <ElTable
      :data="filteredItems"
      v-loading="loading"
      stripe
      border
      highlight-current-row
      class="flex-1"
      height="100%"
      @row-click="handleRowClick"
    >
      <ElTableColumn
        :label="$t('database-manager.objectName')"
        min-width="180"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          <div class="flex cursor-pointer items-center gap-2">
            <Table
              v-if="objectType === 'table'"
              :size="14"
              class="text-[var(--el-text-color-secondary)]"
            />
            <Eye
              v-else
              :size="14"
              class="text-[var(--el-text-color-secondary)]"
            />
            <span class="font-medium">{{ getObjectName(row) }}</span>
          </div>
        </template>
      </ElTableColumn>
      <ElTableColumn
        v-if="objectType === 'table'"
        :label="$t('database-manager.rowCount')"
        width="120"
        align="right"
      >
        <template #default="{ row }">
          {{
            row.row_count !== undefined && row.row_count !== null
              ? row.row_count.toLocaleString()
              : '-'
          }}
        </template>
      </ElTableColumn>
      <ElTableColumn
        :label="$t('database-manager.size')"
        width="120"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          {{ row.total_size || '-' }}
        </template>
      </ElTableColumn>
      <ElTableColumn
        v-if="objectType === 'view'"
        :label="$t('database-manager.viewType')"
        width="140"
      >
        <template #default="{ row }">
          <ElTag
            v-if="row.view_type === 'MATERIALIZED VIEW'"
            type="warning"
            size="small"
          >
            {{ $t('database-manager.materializedView') }}
          </ElTag>
          <ElTag v-else-if="row.is_updatable" type="success" size="small">
            {{ $t('database-manager.updatable') }}
          </ElTag>
          <ElTag v-else type="info" size="small">
            {{ $t('database-manager.readOnly') }}
          </ElTag>
        </template>
      </ElTableColumn>
      <ElTableColumn
        :label="$t('database-manager.description')"
        min-width="160"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          {{ row.description || '-' }}
        </template>
      </ElTableColumn>
    </ElTable>
  </div>
</template>
