<script lang="ts" setup>
import type { DatabaseConnection } from '#/api/core/database-connection';

import { onMounted, reactive, ref } from 'vue';

import { Page } from '@vben/common-ui';
import { Database, Edit, Play, Plus, Trash2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElCard,
  ElEmpty,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElPagination,
  ElSelect,
  ElTag,
  ElTooltip,
} from 'element-plus';

import {
  deleteDatabaseConnectionApi,
  getDatabaseConnectionListApi,
  testSavedDatabaseConnectionApi,
} from '#/api/core/database-connection';
import { DatabaseTypeIcon } from '#/components/database-type-icon';
import ManagerWorkspace from '#/views/_core/database-manager/modules/manager-workspace.vue';

import ConnectionEditorModal from './modules/connection-editor-modal.vue';
import {
  resolveConnectionTestError,
  showConnectionTestError,
  showConnectionTestSuccess,
} from './utils';

defineOptions({ name: 'DatabaseConnectionManagement' });

const searchKeyword = ref('');
const statusFilter = ref<'all' | 'disabled' | 'enabled'>('all');
const loading = ref(false);
const connectionList = ref<DatabaseConnection[]>([]);
const showEditor = ref(false);
const editingId = ref<null | string>(null);
const browsingConnection = ref<DatabaseConnection | null>(null);

const pagination = reactive({
  current: 1,
  pageSize: 36,
  total: 0,
});

async function fetchList() {
  loading.value = true;
  try {
    const res = await getDatabaseConnectionListApi({
      page: pagination.current,
      pageSize: pagination.pageSize,
      name: searchKeyword.value || undefined,
      status:
        statusFilter.value === 'enabled'
          ? true
          : statusFilter.value === 'disabled'
            ? false
            : undefined,
    });
    connectionList.value = res.items;
    pagination.total = res.total;
  } finally {
    loading.value = false;
  }
}

function handleSearch() {
  pagination.current = 1;
  fetchList();
}

function handlePageChange(page: number) {
  pagination.current = page;
  fetchList();
}

function handleSizeChange(size: number) {
  pagination.pageSize = size;
  pagination.current = 1;
  fetchList();
}

function handleCreate() {
  editingId.value = null;
  showEditor.value = true;
}

function handleEdit(item: DatabaseConnection) {
  if (item.is_system) return;
  editingId.value = item.id;
  showEditor.value = true;
}

function handleCardClick(item: DatabaseConnection) {
  handleBrowse(item);
}

function handleBrowse(item: DatabaseConnection) {
  browsingConnection.value = item;
}

function handleBackToList() {
  browsingConnection.value = null;
}

async function handleTest(item: DatabaseConnection) {
  try {
    const res = await testSavedDatabaseConnectionApi(item.id);
    if (res.success) {
      showConnectionTestSuccess(res.message);
    } else {
      showConnectionTestError(res.message);
    }
  } catch (error: unknown) {
    showConnectionTestError(resolveConnectionTestError(error));
  }
}

async function handleDelete(item: DatabaseConnection) {
  if (item.is_system) return;
  try {
    await ElMessageBox.confirm(
      $t('database-connection.deleteConfirmMessage', { name: item.name }),
      $t('database-connection.deleteConfirmTitle'),
      { type: 'warning' },
    );
    await deleteDatabaseConnectionApi(item.id);
    ElMessage.success(
      $t('database-connection.deleteSuccess', { name: item.name }),
    );
    fetchList();
  } catch {
    // cancelled
  }
}

function dbTypeLabel(type: string) {
  const labels: Record<string, string> = {
    mysql: $t('database-connection.dbTypeMysql'),
    postgresql: $t('database-connection.dbTypePostgresql'),
    sqlserver: $t('database-connection.dbTypeSqlserver'),
    oracle: $t('database-connection.dbTypeOracle'),
  };
  return labels[type] ?? type;
}

function getStatusType(status: boolean) {
  return status ? 'success' : 'info';
}

function getStatusText(status: boolean) {
  return status
    ? $t('database-connection.enabled')
    : $t('database-connection.disabled');
}

onMounted(fetchList);
</script>

<template>
  <div class="database-connection-page">
    <ManagerWorkspace
      v-if="browsingConnection"
      :root-connection-code="browsingConnection.code"
      :connection-title="browsingConnection.name"
      show-back
      @back="handleBackToList"
    />

    <Page v-else auto-content-height v-loading="loading">
      <template #title>
        <div class="flex items-center justify-between">
          <div class="flex items-center gap-4">
            <ElInput
              v-model="searchKeyword"
              :placeholder="$t('database-connection.searchPlaceholder')"
              clearable
              class="w-64"
              @keyup.enter="handleSearch"
              @clear="handleSearch"
            />
            <ElSelect
              v-model="statusFilter"
              :placeholder="$t('database-connection.status')"
              class="w-32"
              @change="handleSearch"
            >
              <ElOption
                :label="$t('database-connection.filterAll')"
                value="all"
              />
              <ElOption
                :label="$t('database-connection.enabled')"
                value="enabled"
              />
              <ElOption
                :label="$t('database-connection.disabled')"
                value="disabled"
              />
            </ElSelect>
            <ElButton @click="handleSearch">
              {{ $t('common.search') }}
            </ElButton>
          </div>
          <ElButton type="primary" @click="handleCreate">
            <Plus class="mr-1 h-4 w-4" />
            {{ $t('database-connection.createConnection') }}
          </ElButton>
        </div>
      </template>

      <div
        v-if="connectionList.length > 0"
        class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5"
      >
        <ElCard
          v-for="item in connectionList"
          :key="item.id"
          class="group connection-card cursor-pointer transition-shadow"
          shadow="hover"
          :body-style="{ padding: '0' }"
          style="border: none"
          @click="handleCardClick(item)"
        >
          <div class="p-4">
            <div class="mb-4 flex gap-3">
              <div
                class="bg-primary/10 flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-lg"
              >
                <DatabaseTypeIcon :db-type="item.db_type" :size="20" />
              </div>
              <div class="min-w-0 flex-1">
                <div class="flex items-center justify-between">
                  <div
                    class="min-w-0 flex-1 whitespace-nowrap text-sm font-medium group-hover:truncate"
                  >
                    {{ item.name }}
                    <ElTag
                      v-if="item.is_system"
                      size="small"
                      type="warning"
                      class="ml-1"
                    >
                      {{ $t('database-connection.systemConnection') }}
                    </ElTag>
                  </div>
                  <div
                    class="flex flex-shrink-0 items-center -space-x-1 opacity-0 transition-opacity group-hover:opacity-100"
                    @click.stop
                  >
                    <ElTooltip
                      :content="$t('database-connection.testConnection')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleTest(item)">
                        <Play class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip
                      :content="$t('database-connection.browseDatabase')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleBrowse(item)">
                        <Database class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip
                      v-if="!item.is_system"
                      :content="$t('database-connection.editConnection')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleEdit(item)">
                        <Edit class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                    <ElTooltip
                      v-if="!item.is_system"
                      :content="$t('common.delete')"
                      placement="top"
                    >
                      <ElButton text size="small" @click="handleDelete(item)">
                        <Trash2 class="h-3.5 w-3.5" />
                      </ElButton>
                    </ElTooltip>
                  </div>
                </div>
                <div class="text-muted-foreground font-mono text-xs">
                  {{ item.code }}
                </div>
              </div>
            </div>

            <div
              class="text-muted-foreground mb-4 line-clamp-1 min-h-[18px] text-xs"
            >
              {{ item.description || $t('database-connection.noDescription') }}
            </div>

            <div class="mb-4 flex items-center justify-between">
              <div class="flex flex-wrap gap-1">
                <ElTag size="small" :type="getStatusType(item.status)">
                  {{ getStatusText(item.status) }}
                </ElTag>
                <ElTag size="small" type="info">
                  {{ dbTypeLabel(item.db_type) }}
                </ElTag>
              </div>
            </div>

            <div class="flex items-center justify-between">
              <div class="text-muted-foreground truncate text-xs">
                {{ item.host }}:{{ item.port }}
                <span v-if="item.default_database">
                  · {{ item.default_database }}
                </span>
              </div>
              <span
                v-if="item.sys_create_datetime"
                class="text-muted-foreground flex-shrink-0 text-xs"
              >
                {{ item.sys_create_datetime }}
              </span>
            </div>
          </div>
        </ElCard>
      </div>

      <ElEmpty v-else :description="$t('common.noData')" />

      <template #footer>
        <div class="flex w-full items-center justify-end">
          <ElPagination
            v-model:current-page="pagination.current"
            v-model:page-size="pagination.pageSize"
            :total="pagination.total"
            :page-sizes="[12, 24, 36, 48, 60]"
            :pager-count="7"
            layout="total, sizes, prev, pager, next, jumper"
            background
            size="small"
            @current-change="handlePageChange"
            @size-change="handleSizeChange"
          />
        </div>
      </template>
    </Page>

    <ConnectionEditorModal
      v-model="showEditor"
      :connection-id="editingId"
      @success="fetchList"
    />
  </div>
</template>
