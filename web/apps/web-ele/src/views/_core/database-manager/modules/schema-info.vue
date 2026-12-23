<script setup lang="ts">
import type { TreeNode } from '../types';


import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage, ElTag } from 'element-plus';

import { ZqDesc, ZqDescItem } from '#/components/zq-desc';
import { ZqTabs, type ZqTabItem } from '@zq/ui';
import { getTablesApi, getViewsApi } from '#/api/core/database-manager';

import { useDatabaseManagerActions } from '../composables/use-database-manager-actions';
import { normalizeDbType } from '../utils/db-type-capabilities';
import ObjectListTable from './object-list-table.vue';

interface Props {
  node: TreeNode;
}

const props = defineProps<Props>();

const actions = useDatabaseManagerActions();
const loading = ref(false);
const activeTab = ref('tables');
const tableCount = ref(0);
const viewCount = ref(0);
const tableList = ref<any[]>([]);
const viewList = ref<any[]>([]);

const dbTypeTagType = computed(() => {
  const db = normalizeDbType(props.node.meta?.dbType);
  if (db === 'postgresql') return 'primary';
  if (db === 'mysql') return 'warning';
  if (db === 'sqlserver') return 'danger';
  if (db === 'oracle' || db === 'dameng') return 'success';
  return 'info';
});

const tabItems = computed<ZqTabItem[]>(() => [
  {
    key: 'tables',
    label: `${$t('database-manager.tables')} (${tableCount.value})`,
  },
  {
    key: 'views',
    label: `${$t('database-manager.views')} (${viewCount.value})`,
  },
]);

async function loadSchemaInfo() {
  if (!props.node.meta?.dbName || !props.node.meta?.schema) {
    return;
  }

  loading.value = true;
  try {
    const [tables, views] = await Promise.all([
      getTablesApi(
        props.node.meta.dbName,
        props.node.meta.database,
        props.node.meta.schema,
      ),
      getViewsApi(
        props.node.meta.dbName,
        props.node.meta.database,
        props.node.meta.schema,
      ),
    ]);
    tableList.value = tables;
    tableCount.value = tables.length;
    viewList.value = views;
    viewCount.value = views.length;
  } catch (error) {
    console.error('Failed to load schema info:', error);
    ElMessage.error($t('database-manager.loadSchemaInfoFailed'));
  } finally {
    loading.value = false;
  }
}

async function handleTableSelect(name: string) {
  if (!props.node.meta) {
    return;
  }
  await actions.navigateToObject(props.node.meta, 'table', name);
}

async function handleViewSelect(name: string) {
  if (!props.node.meta) {
    return;
  }
  await actions.navigateToObject(props.node.meta, 'view', name);
}

watch(
  () => props.node,
  () => {
    loadSchemaInfo();
  },
  { immediate: true },
);
</script>

<template>
  <div class="flex h-full flex-col gap-4" v-loading="loading">
    <ZqDesc>
      <ZqDescItem :label="$t('database-manager.schemaName')">
        <span class="font-medium">{{ node.meta?.schema }}</span>
      </ZqDescItem>
      <ZqDescItem :label="$t('database-manager.database')">
        {{ node.meta?.database }}
      </ZqDescItem>
      <ZqDescItem :label="$t('database-manager.databaseType')">
        <ElTag :type="dbTypeTagType">
          {{ node.meta?.dbType?.toUpperCase() }}
        </ElTag>
      </ZqDescItem>
      <ZqDescItem :label="$t('database-manager.objectStatistics')">
        <span class="mr-4">
          {{ tableCount }} {{ $t('database-manager.tables') }}
        </span>
        <span>{{ viewCount }} {{ $t('database-manager.views') }}</span>
      </ZqDescItem>
    </ZqDesc>

    <div class="flex min-h-0 flex-1 flex-col">
      <ZqTabs
        v-model="activeTab"
        :items="tabItems"
        width="fit-content"
        :item-width="120"
        class="mb-3 flex-shrink-0"
      />
      <div class="min-h-0 flex-1">
        <ObjectListTable
          v-show="activeTab === 'tables'"
          :items="tableList"
          :loading="loading"
          object-type="table"
          @select="handleTableSelect"
        />
        <ObjectListTable
          v-show="activeTab === 'views'"
          :items="viewList"
          :loading="loading"
          object-type="view"
          @select="handleViewSelect"
        />
      </div>
    </div>

    <p class="text-muted-foreground text-sm">
      {{ $t('database-manager.schemaDescriptionHint') }}
    </p>
  </div>
</template>
