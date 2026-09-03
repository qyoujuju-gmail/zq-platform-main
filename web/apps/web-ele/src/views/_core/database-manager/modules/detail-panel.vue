<script setup lang="ts">
import type { TreeNode } from '../types';

import type { ZqTabItem } from '#/components/zq-tabs';

import { computed, ref } from 'vue';

import { Edit, FilePlus, Layers, Pencil, Play, RotateCw, Search, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElButton, ElEmpty, ElMessage } from 'element-plus';

import { ZqTabs } from '#/components/zq-tabs';
import { testDatabaseConnectionApi } from '#/api/core/database-manager';

import { useDatabaseManagerActions } from '../composables/use-database-manager-actions';
import {
  hasSchemaLayer as checkSchemaLayer,
  supportsDatabaseDrop,
  supportsDatabaseRename,
  supportsSchemaDrop,
  supportsSchemaOps,
  supportsSchemaRename,
} from '../utils/db-type-capabilities';
import ConnectionInfo from './connection-info.vue';
import DatabaseInfo from './database-info.vue';
import FolderObjectsPanel from './folder-objects-panel.vue';
import ObjectDetailHeader from './object-detail-header.vue';
import SchemaInfo from './schema-info.vue';
import SqlExecutor from './sql-executor.vue';
import TableData from './table-data.vue';
import TableStructure from './table-structure.vue';
import ViewStructure from './view-structure.vue';

interface Props {
  activeTab?: string;
  selectedNode: null | TreeNode;
}

const props = withDefaults(defineProps<Props>(), {
  activeTab: 'structure',
});

const emit = defineEmits<{
  'update:activeTab': [value: string];
}>();

const actions = useDatabaseManagerActions();
const testingConnection = ref(false);
const panelRefreshKey = ref(0);

const node = computed(() => props.selectedNode);

const dbType = computed(() => node.value?.meta?.dbType);

const hasSchemaLayer = computed(() => checkSchemaLayer(dbType.value));

const canCreateSchema = computed(() => supportsSchemaOps(dbType.value));

const canRenameDatabase = computed(() => supportsDatabaseRename(dbType.value));

const canDropDatabase = computed(() => supportsDatabaseDrop(dbType.value));

const canRenameSchema = computed(() => supportsSchemaRename(dbType.value));

const canDropSchema = computed(() => supportsSchemaDrop(dbType.value));

const canCreateTableOnDatabase = computed(() => !hasSchemaLayer.value);

const canWriteCurrent = computed(() =>
  node.value ? actions.canWrite(node.value) : false,
);

const tableTabItems = computed<ZqTabItem[]>(() => [
  { key: 'structure', label: $t('database-manager.tableStructure') },
  { key: 'data', label: $t('database-manager.dataQuery') },
]);

const viewTabItems = computed<ZqTabItem[]>(() => [
  { key: 'structure', label: $t('database-manager.viewStructure') },
  { key: 'data', label: $t('database-manager.dataQuery') },
  { key: 'sql', label: $t('database-manager.sqlExecution') },
]);

const currentTab = computed({
  get: () => props.activeTab,
  set: (value: string) => emit('update:activeTab', value),
});

function handleTabChange(value: string) {
  emit('update:activeTab', value);
}

async function handleTestConnection() {
  if (!node.value?.meta?.dbName) {
    return;
  }
  testingConnection.value = true;
  try {
    const result = await testDatabaseConnectionApi(node.value.meta.dbName);
    if (result.success) {
      ElMessage.success(
        result.message || $t('database-manager.testConnectionSuccess'),
      );
    } else {
      ElMessage.error({
        message:
          result.message || $t('database-manager.testConnectionFailed'),
        duration: 8000,
        showClose: true,
      });
    }
  } catch (error: any) {
    ElMessage.error({
      message:
        error?.response?.data?.detail ||
        error?.message ||
        $t('database-manager.connectionError'),
      duration: 8000,
      showClose: true,
    });
  } finally {
    testingConnection.value = false;
  }
}

function handleDesignTable() {
  if (node.value) {
    actions.openDesignTable(node.value);
  }
}

function handleQueryData() {
  if (node.value) {
    actions.switchTab('data');
  }
}

function handleCreateTable() {
  if (node.value) {
    actions.openCreateTable(node.value);
  }
}

function handleCreateSchema() {
  if (node.value) {
    actions.openCreateSchema(node.value);
  }
}

function handleRenameDatabase() {
  if (node.value) {
    actions.openDangerousAction(node.value, 'renameDatabase');
  }
}

function handleDropDatabase() {
  if (node.value) {
    actions.openDangerousAction(node.value, 'dropDatabase');
  }
}

function handleRenameSchema() {
  if (node.value) {
    actions.openDangerousAction(node.value, 'renameSchema');
  }
}

function handleDropSchema() {
  if (node.value) {
    actions.openDangerousAction(node.value, 'dropSchema');
  }
}

function handleDropTable() {
  if (node.value) {
    actions.openDangerousAction(node.value, 'dropTable');
  }
}

async function handlePanelRefresh() {
  if (node.value) {
    await actions.refreshNode(node.value);
    panelRefreshKey.value++;
  }
}
</script>

<template>
  <div class="flex h-full flex-col px-1">
    <ElEmpty
      v-if="!node"
      :description="$t('database-manager.selectItemFromLeft')"
      :image-size="120"
      class="mt-20"
    />

    <template v-else>
      <ObjectDetailHeader
        :node="node"
        :loading="testingConnection"
        @refresh="handlePanelRefresh"
      >
        <template #actions>
          <!-- Connection -->
          <template v-if="node.type === 'connection'">
            <ElButton
              size="small"
              type="primary"
              :loading="testingConnection"
              @click="handleTestConnection"
            >
              <RotateCw :size="14" />
              <span class="ml-1">{{ $t('database-manager.testConnection') }}</span>
            </ElButton>
          </template>

          <!-- Database -->
          <template v-else-if="node.type === 'database'">
            <ElButton
              v-if="canCreateSchema"
              size="small"
              type="primary"
              :disabled="!canWriteCurrent"
              @click="handleCreateSchema"
            >
              <Layers :size="14" />
              <span class="ml-1">{{ $t('database-manager.createSchema') }}</span>
            </ElButton>
            <ElButton
              v-if="canCreateTableOnDatabase"
              size="small"
              :disabled="!canWriteCurrent"
              @click="handleCreateTable"
            >
              <FilePlus :size="14" />
              <span class="ml-1">{{ $t('database-manager.createTable') }}</span>
            </ElButton>
            <ElButton
              v-if="canRenameDatabase"
              size="small"
              :disabled="!canWriteCurrent"
              @click="handleRenameDatabase"
            >
              <Pencil :size="14" />
              <span class="ml-1">{{ $t('database-manager.renameDatabase') }}</span>
            </ElButton>
            <ElButton
              v-if="canDropDatabase"
              size="small"
              type="danger"
              :disabled="!canWriteCurrent"
              @click="handleDropDatabase"
            >
              <Trash :size="14" />
              <span class="ml-1">{{ $t('database-manager.dropDatabase') }}</span>
            </ElButton>
          </template>

          <!-- Schema -->
          <template v-else-if="node.type === 'schema'">
            <ElButton
              size="small"
              type="primary"
              :disabled="!canWriteCurrent"
              @click="handleCreateTable"
            >
              <FilePlus :size="14" />
              <span class="ml-1">{{ $t('database-manager.createTable') }}</span>
            </ElButton>
            <ElButton
              v-if="canRenameSchema"
              size="small"
              :disabled="!canWriteCurrent"
              @click="handleRenameSchema"
            >
              <Pencil :size="14" />
              <span class="ml-1">{{ $t('database-manager.renameSchema') }}</span>
            </ElButton>
            <ElButton
              v-if="canDropSchema"
              size="small"
              type="danger"
              :disabled="!canWriteCurrent"
              @click="handleDropSchema"
            >
              <Trash :size="14" />
              <span class="ml-1">{{ $t('database-manager.dropSchema') }}</span>
            </ElButton>
          </template>

          <!-- Tables folder -->
          <template v-else-if="node.type === 'tables-folder'">
            <ElButton
              size="small"
              type="primary"
              :disabled="!canWriteCurrent"
              @click="handleCreateTable"
            >
              <FilePlus :size="14" />
              <span class="ml-1">{{ $t('database-manager.createTable') }}</span>
            </ElButton>
          </template>

          <!-- Table -->
          <template v-else-if="node.type === 'table'">
            <ElButton
              size="small"
              type="primary"
              :disabled="!canWriteCurrent"
              @click="handleDesignTable"
            >
              <Edit :size="14" />
              <span class="ml-1">{{ $t('database-manager.designTableAction') }}</span>
            </ElButton>
            <ElButton size="small" @click="handleQueryData">
              <Search :size="14" />
              <span class="ml-1">{{ $t('database-manager.queryData') }}</span>
            </ElButton>
            <ElButton
              size="small"
              type="danger"
              :disabled="!canWriteCurrent"
              @click="handleDropTable"
            >
              <Trash :size="14" />
              <span class="ml-1">{{ $t('database-manager.deleteTable') }}</span>
            </ElButton>
          </template>

          <!-- View -->
          <template v-else-if="node.type === 'view'">
            <ElButton size="small" @click="handleQueryData">
              <Search :size="14" />
              <span class="ml-1">{{ $t('database-manager.queryData') }}</span>
            </ElButton>
            <ElButton size="small" @click="actions.switchTab('sql')">
              <Play :size="14" />
              <span class="ml-1">{{ $t('database-manager.executeSql') }}</span>
            </ElButton>
          </template>
        </template>
      </ObjectDetailHeader>

      <div :key="panelRefreshKey" class="flex-1 overflow-auto pt-4">
        <ConnectionInfo v-if="node.type === 'connection'" :node="node" />

        <DatabaseInfo v-else-if="node.type === 'database'" :node="node" />

        <SchemaInfo v-else-if="node.type === 'schema'" :node="node" />

        <FolderObjectsPanel
          v-else-if="node.type === 'tables-folder'"
          :node="node"
          object-type="table"
        />

        <FolderObjectsPanel
          v-else-if="node.type === 'views-folder'"
          :node="node"
          object-type="view"
        />

        <div v-else-if="node.type === 'table'" class="flex h-full flex-col">
          <ZqTabs
            v-model="currentTab"
            :items="tableTabItems"
            class="mb-3 flex-shrink-0"
            @change="handleTabChange"
          />
          <div class="min-h-0 flex-1 overflow-auto">
            <TableStructure v-show="currentTab === 'structure'" :node="node" />
            <TableData v-show="currentTab === 'data'" :node="node" />
          </div>
        </div>

        <div v-else-if="node.type === 'view'" class="flex h-full flex-col">
          <ZqTabs
            v-model="currentTab"
            :items="viewTabItems"
            class="mb-3 flex-shrink-0"
            @change="handleTabChange"
          />
          <div class="min-h-0 flex-1 overflow-auto">
            <ViewStructure v-show="currentTab === 'structure'" :node="node" />
            <TableData v-show="currentTab === 'data'" :node="node" />
            <SqlExecutor v-show="currentTab === 'sql'" :node="node" />
          </div>
        </div>
      </div>
    </template>
  </div>
</template>
