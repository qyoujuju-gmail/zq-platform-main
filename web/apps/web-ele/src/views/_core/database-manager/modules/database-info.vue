<script setup lang="ts">
import type { TreeNode } from '../types';

import type { DatabaseInfo, SchemaInfo } from '#/api/core/database-manager';

import { computed, ref, watch } from 'vue';

import { Database, Table } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElMessage,
  ElSkeleton,
  ElTable,
  ElTableColumn,
} from 'element-plus';

import { ZqDesc, ZqDescItem } from '#/components/zq-desc';
import { getDatabasesApi, getSchemasApi } from '#/api/core/database-manager';

import { useDatabaseManagerActions } from '../composables/use-database-manager-actions';
import { hasSchemaLayer as checkHasSchemaLayer } from '../utils/db-type-capabilities';

interface Props {
  node: TreeNode;
}

const props = defineProps<Props>();

const actions = useDatabaseManagerActions();
const loading = ref(false);
const schemaLoading = ref(false);
const databaseInfo = ref<DatabaseInfo | null>(null);
const schemaList = ref<SchemaInfo[]>([]);

const hasSchemaLayer = computed(() => checkHasSchemaLayer(props.node.meta?.dbType));

async function loadDatabaseInfo() {
  if (!props.node.meta?.dbName) {
    return;
  }

  loading.value = true;
  try {
    const databases = await getDatabasesApi(props.node.meta.dbName);
    databaseInfo.value =
      databases.find((db) => db.name === props.node.meta?.database) || null;
  } catch (error) {
    console.error('Failed to load database info:', error);
    ElMessage.error($t('database-manager.loadDatabaseInfoFailed'));
  } finally {
    loading.value = false;
  }
}

async function loadSchemaList() {
  if (
    !props.node.meta?.dbName ||
    !props.node.meta?.database ||
    !hasSchemaLayer.value
  ) {
    schemaList.value = [];
    return;
  }

  schemaLoading.value = true;
  try {
    schemaList.value = await getSchemasApi(
      props.node.meta.dbName,
      props.node.meta.database,
    );
  } catch (error) {
    console.error('Failed to load schema list:', error);
    ElMessage.error($t('database-manager.loadSchemaListFailed'));
  } finally {
    schemaLoading.value = false;
  }
}

function formatSize(bytes?: number) {
  if (!bytes) return '-';
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let size = bytes;
  let unitIndex = 0;
  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }
  return `${size.toFixed(2)} ${units[unitIndex]}`;
}

async function handleSchemaClick(row: SchemaInfo) {
  if (!props.node.meta) {
    return;
  }
  await actions.navigateToObject(
    { ...props.node.meta, schema: row.name },
    'schema',
    row.name,
  );
}

watch(
  () => props.node,
  () => {
    loadDatabaseInfo();
    loadSchemaList();
  },
  { immediate: true },
);
</script>

<template>
  <div class="space-y-6">
    <ElSkeleton v-if="loading" :rows="5" animated />

    <template v-else-if="databaseInfo">
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div
          class="flex min-h-[96px] items-center justify-between rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-bg-color)] p-4"
        >
          <div class="min-w-0">
            <div class="text-muted-foreground mb-1 text-sm">
              {{ $t('database-manager.tableCount') }}
            </div>
            <div
              class="text-2xl font-bold leading-tight text-[var(--el-color-primary)]"
            >
              {{ databaseInfo.tables_count?.toLocaleString() || 0 }}
            </div>
          </div>
          <div
            class="ml-4 shrink-0 rounded-lg bg-[var(--el-color-primary-light-9)] p-3 dark:bg-[var(--el-color-primary-light-5)]"
          >
            <Table :size="24" class="text-[var(--el-color-primary)]" />
          </div>
        </div>

        <div
          class="flex min-h-[96px] items-center justify-between rounded-lg border border-[var(--el-border-color-lighter)] bg-[var(--el-bg-color)] p-4"
        >
          <div class="min-w-0 flex-1">
            <div class="text-muted-foreground mb-1 text-sm">
              {{ $t('database-manager.databaseSize') }}
            </div>
            <div
              class="truncate text-2xl font-bold leading-tight text-[var(--el-text-color-primary)]"
              :title="databaseInfo.size || '-'"
            >
              {{ databaseInfo.size || '-' }}
            </div>
            <div
              v-if="databaseInfo.size_bytes"
              class="text-muted-foreground mt-1 truncate text-xs"
              :title="formatSize(databaseInfo.size_bytes)"
            >
              ({{ formatSize(databaseInfo.size_bytes) }})
            </div>
          </div>
          <div
            class="ml-4 shrink-0 rounded-lg bg-[var(--el-color-success-light-9)] p-3 dark:bg-[var(--el-color-success-light-5)]"
          >
            <Database :size="24" class="text-[var(--el-color-success)]" />
          </div>
        </div>
      </div>

      <div>
        <h3 class="mb-3 text-base font-semibold">
          {{ $t('database-manager.databaseInfo') }}
        </h3>
        <ZqDesc>
          <ZqDescItem
            :label="$t('database-manager.databaseName')"
            :span="2"
          >
            <span class="text-lg font-medium">{{ databaseInfo.name }}</span>
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.owner')">
            {{ databaseInfo.owner || '-' }}
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.encoding')">
            {{ databaseInfo.encoding || '-' }}
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.collation')" :span="2">
            {{ databaseInfo.collation || '-' }}
          </ZqDescItem>
          <ZqDescItem
            v-if="databaseInfo.description"
            :label="$t('database-manager.description')"
            :span="2"
          >
            {{ databaseInfo.description }}
          </ZqDescItem>
        </ZqDesc>
      </div>

      <div v-if="hasSchemaLayer">
        <h3 class="mb-3 text-base font-semibold">
          {{ $t('database-manager.schemaList') }}
        </h3>
        <ElTable
          :data="schemaList"
          v-loading="schemaLoading"
          stripe
          border
          highlight-current-row
          @row-click="handleSchemaClick"
        >
          <ElTableColumn
            prop="name"
            :label="$t('database-manager.schemaName')"
            min-width="160"
          />
          <ElTableColumn
            prop="owner"
            :label="$t('database-manager.owner')"
            min-width="120"
          />
          <ElTableColumn
            :label="$t('database-manager.tableCount')"
            width="120"
            align="right"
          >
            <template #default="{ row }">
              {{ row.tables_count?.toLocaleString() ?? '-' }}
            </template>
          </ElTableColumn>
        </ElTable>
      </div>

      <div
        v-else
        class="rounded-lg border border-[var(--el-border-color-lighter)] p-4 text-sm text-[var(--el-text-color-secondary)]"
      >
        {{ $t('database-manager.mysqlSchemaHint') }}
      </div>
    </template>

    <div v-else class="py-8 text-center text-[var(--el-text-color-placeholder)]">
      {{ $t('database-manager.noDatabaseInfo') }}
    </div>
  </div>
</template>
