<script setup lang="ts">
import type { TreeNode } from '../types';

import { ref, watch } from 'vue';

import { Database } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElCard,
  ElSkeleton,
  ElTag,
} from 'element-plus';

import { DatabaseTypeIcon } from '#/components/database-type-icon';

import { ZqDesc, ZqDescItem } from '#/components/zq-desc';
import { getDatabasesApi } from '#/api/core/database-manager';

interface Props {
  node: TreeNode;
}

const props = defineProps<Props>();

const loading = ref(false);
const databaseCount = ref(0);

async function loadOverview() {
  if (!props.node.meta?.dbName) {
    return;
  }

  loading.value = true;
  try {
    const databases = await getDatabasesApi(props.node.meta.dbName);
    databaseCount.value = databases.length;
  } catch {
    databaseCount.value = 0;
  } finally {
    loading.value = false;
  }
}

function getDbTypeColor(dbType?: string) {
  const type = dbType?.toLowerCase();
  switch (type) {
    case 'mysql': {
      return 'warning';
    }
    case 'postgresql': {
      return 'primary';
    }
    case 'sqlserver':
    case 'mssql':
    case 'azure_sql':
    case 'azuresql':
    case 'azure sql': {
      return 'danger';
    }
    case 'oracle':
    case 'dameng': {
      return 'success';
    }
    default: {
      return 'info';
    }
  }
}

watch(
  () => props.node,
  () => {
    loadOverview();
  },
  { immediate: true },
);
</script>

<template>
  <div class="space-y-4">
    <ElSkeleton v-if="loading" :rows="4" animated />

    <template v-else>
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <ElCard shadow="hover">
          <div class="flex items-center justify-between">
            <div>
              <div class="text-muted-foreground mb-2 text-sm">
                {{ $t('database-manager.objectOverview') }}
              </div>
              <div class="text-2xl font-bold text-[var(--el-text-color-primary)]">
                {{ node.meta?.dbType?.toUpperCase() || '-' }}
              </div>
              <div class="text-muted-foreground mt-1 text-xs">
                {{ $t('database-manager.databaseType') }}
              </div>
            </div>
            <div
              class="rounded-lg bg-[var(--el-color-primary-light-9)] p-3 dark:bg-[var(--el-color-primary-light-5)]"
            >
              <DatabaseTypeIcon :db-type="node.meta?.dbType" :size="28" />
            </div>
          </div>
        </ElCard>

        <ElCard shadow="hover">
          <div class="flex items-center justify-between">
            <div>
              <div class="text-muted-foreground mb-2 text-sm">
                {{ $t('database-manager.databaseCount') }}
              </div>
              <div class="text-2xl font-bold text-[var(--el-text-color-primary)]">
                {{ databaseCount.toLocaleString() }}
              </div>
              <div class="text-muted-foreground mt-1 text-xs">
                {{ $t('database-manager.databasesUnderConnection') }}
              </div>
            </div>
            <div
              class="rounded-lg bg-[var(--el-color-success-light-9)] p-3 dark:bg-[var(--el-color-success-light-5)]"
            >
              <Database
                :size="28"
                class="text-[var(--el-color-success)]"
              />
            </div>
          </div>
        </ElCard>
      </div>

      <div>
        <h3 class="mb-3 text-base font-semibold">
          {{ $t('database-manager.connectionInfo') }}
        </h3>
        <ZqDesc>
          <ZqDescItem :label="$t('database-manager.connectionName')">
            {{ node.label }}
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.databaseType')">
            <ElTag :type="getDbTypeColor(node.meta?.dbType)">
              {{ node.meta?.dbType?.toUpperCase() }}
            </ElTag>
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.connectionIdentifier')">
            {{ node.meta?.dbName }}
          </ZqDescItem>
          <ZqDescItem
            v-if="node.meta?.host"
            :label="$t('database-connection.host')"
          >
            {{ node.meta.host }}
          </ZqDescItem>
          <ZqDescItem
            v-if="node.meta?.port"
            :label="$t('database-connection.port')"
          >
            {{ node.meta.port }}
          </ZqDescItem>
          <ZqDescItem
            v-if="node.meta?.user"
            :label="$t('database-connection.user')"
          >
            {{ node.meta.user }}
          </ZqDescItem>
          <ZqDescItem
            v-if="node.meta?.defaultDatabase"
            :label="$t('database-connection.defaultDatabase')"
          >
            {{ node.meta.defaultDatabase }}
          </ZqDescItem>
          <ZqDescItem :label="$t('database-manager.connectionHint')">
            <span class="text-muted-foreground text-sm">
              {{ $t('database-manager.connectionBrowseHint') }}
            </span>
          </ZqDescItem>
        </ZqDesc>
      </div>
    </template>
  </div>
</template>
