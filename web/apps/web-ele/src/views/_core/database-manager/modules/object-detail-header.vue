<script setup lang="ts">
import type { TreeNode } from '../types';

import { computed } from 'vue';

import {
  Copy,
  Database,
  Eye,
  Layers,
  RefreshCw,
  Table,
  TableProperties,
} from '@vben/icons';
import { $t } from '@vben/locales';

import { ElBreadcrumb, ElBreadcrumbItem, ElButton, ElTag } from 'element-plus';

import { DatabaseTypeIcon } from '#/components/database-type-icon';

import { useDatabaseManagerActions } from '../composables/use-database-manager-actions';
import { hasSchemaLayer } from '../utils/db-type-capabilities';

interface Props {
  loading?: boolean;
  node: TreeNode;
  subtitle?: string;
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  subtitle: '',
});

const emit = defineEmits<{
  refresh: [];
}>();

const actions = useDatabaseManagerActions();

const isConnectionNode = computed(() => props.node.type === 'connection');

const typeIcon = computed(() => {
  const iconMap: Record<string, typeof Database> = {
    database: Database,
    schema: Layers,
    'tables-folder': TableProperties,
    'views-folder': Eye,
    table: Table,
    view: Eye,
  };
  return iconMap[props.node.type] || Database;
});

const typeLabel = computed(() => {
  const labelMap: Record<string, string> = {
    connection: $t('database-manager.objectTypeConnection'),
    database: $t('database-manager.objectTypeDatabase'),
    schema: $t('database-manager.objectTypeSchema'),
    'tables-folder': $t('database-manager.tablesFolder'),
    'views-folder': $t('database-manager.viewsFolder'),
    table: $t('database-manager.objectTypeTable'),
    view: $t('database-manager.objectTypeView'),
  };
  return labelMap[props.node.type] || props.node.type;
});

const dbTypeTag = computed(() => props.node.meta?.dbType?.toUpperCase() || '');

const breadcrumbItems = computed(() => {
  const items: Array<{ label: string; type?: string }> = [];
  const meta = props.node.meta;

  if (props.node.type === 'connection') {
    return items;
  }

  if (meta?.dbName) {
    items.push({
      label: meta.dbName,
      type: 'connection',
    });
  }

  if (
    meta?.database &&
    props.node.type !== 'connection'
  ) {
    items.push({
      label: meta.database,
      type: 'database',
    });
  }

  const dbType = meta?.dbType?.toLowerCase();
  const showSchema =
    meta?.schema &&
    hasSchemaLayer(dbType) &&
    !['connection', 'database'].includes(props.node.type);

  if (showSchema && meta?.schema) {
    items.push({
      label: meta.schema,
      type: 'schema',
    });
  }

  return items;
});

function handleCopyName() {
  actions.copyName(props.node.label);
}

function handleRefresh() {
  emit('refresh');
}
</script>

<template>
  <div
    class="bg-background-deep rounded-[8px] p-3 "
    v-loading="loading"
  >
    <ElBreadcrumb v-if="breadcrumbItems.length > 0" separator="›" class="mb-2">
      <ElBreadcrumbItem v-for="(item, index) in breadcrumbItems" :key="index">
        <span class="text-xs text-[var(--el-text-color-secondary)]">
          {{ item.label }}
        </span>
      </ElBreadcrumbItem>
    </ElBreadcrumb>

    <div class="flex items-start justify-between gap-3">
      <div class="flex min-w-0 flex-1 items-start gap-3">
        <DatabaseTypeIcon
          v-if="isConnectionNode"
          :db-type="node.meta?.dbType"
          :size="22"
          class="mt-0.5 shrink-0"
        />
        <component
          v-else
          :is="typeIcon"
          :size="22"
          class="mt-0.5 shrink-0 text-[var(--el-color-primary)]"
        />
        <div class="min-w-0 flex-1">
          <div class="flex flex-wrap items-center gap-2">
            <h2
              class="truncate text-lg font-semibold text-[var(--el-text-color-primary)]"
            >
              {{ node.label }}
            </h2>
            <ElTag size="small" type="info">{{ typeLabel }}</ElTag>
            <ElTag
              v-if="dbTypeTag && node.type !== 'table' && node.type !== 'view'"
              size="small"
              :type="
                node.meta?.dbType === 'postgresql'
                  ? 'primary'
                  : node.meta?.dbType === 'mysql'
                    ? 'warning'
                    : node.meta?.dbType === 'sqlserver' ||
                        node.meta?.dbType === 'azure_sql'
                      ? 'danger'
                      : node.meta?.dbType === 'oracle' ||
                          node.meta?.dbType === 'dameng'
                        ? 'success'
                        : 'info'
              "
            >
              {{ dbTypeTag }}
            </ElTag>
          </div>
          <p
            v-if="subtitle"
            class="text-muted-foreground mt-1 truncate text-sm"
          >
            {{ subtitle }}
          </p>
        </div>
      </div>

      <div class="flex shrink-0 flex-wrap items-center gap-2">
        <ElButton size="small" @click="handleCopyName">
          <Copy :size="14" />
          <span class="ml-1">{{ $t('database-manager.copyName') }}</span>
        </ElButton>
        <ElButton size="small" :loading="loading" @click="handleRefresh">
          <RefreshCw :size="14" />
          <span class="ml-1">{{ $t('database-manager.refresh') }}</span>
        </ElButton>
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>
