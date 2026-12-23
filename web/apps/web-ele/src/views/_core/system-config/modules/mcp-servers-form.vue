<script lang="ts" setup>
import type {
  McpRemoteServer,
  McpRemoteToolPreview,
} from '#/api/ai-platform/ai-platform';

import { nextTick, onMounted, reactive, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTable,
  ElTableColumn,
  ElTag,
} from 'element-plus';
import type { TableInstance } from 'element-plus';

import {
  createMcpServerApi,
  deleteMcpServerApi,
  getMcpServersApi,
  getMcpServerToolsApi,
  testMcpServerApi,
  updateMcpServerApi,
} from '#/api/ai-platform/ai-platform';

defineOptions({ name: 'McpServersForm' });

const serverLoading = ref(false);
const testingId = ref('');
const servers = ref<McpRemoteServer[]>([]);
const serverDialogVisible = ref(false);
const toolsDialogVisible = ref(false);
const editingServerId = ref('');
const viewingServerId = ref('');
const toolsLoading = ref(false);
const savingWhitelist = ref(false);
const remoteTools = ref<McpRemoteToolPreview[]>([]);
const selectedToolNames = ref<string[]>([]);
const viewingServerName = ref('');
const toolsTableRef = ref<TableInstance>();

const serverForm = reactive({
  name: '',
  code: '',
  endpoint_url: '',
  auth_type: 'bearer',
  token: '',
  description: '',
  status: 'disabled',
  allow_write: false,
  enabled_tool_names: null as null | string[],
});

async function loadServers() {
  serverLoading.value = true;
  try {
    const res = await getMcpServersApi({ page: 1, pageSize: 50 });
    servers.value = res?.items || [];
  } catch (error) {
    console.error(error);
  } finally {
    serverLoading.value = false;
  }
}

function resetForm() {
  serverForm.name = '';
  serverForm.code = '';
  serverForm.endpoint_url = '';
  serverForm.auth_type = 'bearer';
  serverForm.token = '';
  serverForm.description = '';
  serverForm.status = 'disabled';
  serverForm.allow_write = false;
  serverForm.enabled_tool_names = null;
}

function openCreateServer() {
  editingServerId.value = '';
  resetForm();
  serverDialogVisible.value = true;
}

function openEditServer(row: McpRemoteServer) {
  editingServerId.value = row.id;
  serverForm.name = row.name;
  serverForm.code = row.code;
  serverForm.endpoint_url = row.endpoint_url;
  serverForm.auth_type = row.auth_type || 'bearer';
  serverForm.token = '';
  serverForm.description = row.description || '';
  serverForm.status = row.status || 'disabled';
  serverForm.allow_write = Boolean(row.allow_write);
  serverForm.enabled_tool_names =
    row.enabled_tool_names == null ? null : [...row.enabled_tool_names];
  serverDialogVisible.value = true;
}

async function saveServer() {
  if (!serverForm.name.trim() || !serverForm.code.trim()) {
    ElMessage.warning($t('system-config.mcp.serverRequired'));
    return;
  }
  try {
    const payload: Record<string, any> = {
      name: serverForm.name.trim(),
      code: serverForm.code.trim(),
      endpoint_url: serverForm.endpoint_url.trim(),
      auth_type: serverForm.auth_type,
      description: serverForm.description,
      status: serverForm.status,
      allow_write: serverForm.allow_write,
      auth_config: serverForm.token ? { token: serverForm.token } : {},
    };
    // 白名单仅在「查看工具」弹窗维护，避免编辑表单保存时覆盖
    if (!editingServerId.value) {
      payload.enabled_tool_names = null;
    }
    if (editingServerId.value) {
      await updateMcpServerApi(editingServerId.value, payload);
    } else {
      await createMcpServerApi(payload);
    }
    ElMessage.success($t('system-config.saveSuccess'));
    serverDialogVisible.value = false;
    await loadServers();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.saveError'));
  }
}

async function removeServer(row: McpRemoteServer) {
  try {
    await ElMessageBox.confirm(
      $t('system-config.mcp.deleteConfirm'),
      $t('system-config.mcp.remoteTitle'),
      { type: 'warning' },
    );
  } catch {
    return;
  }
  try {
    await deleteMcpServerApi(row.id);
    ElMessage.success($t('system-config.mcp.deleted'));
    await loadServers();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.saveError'));
  }
}

async function testServer(row: McpRemoteServer) {
  testingId.value = row.id;
  try {
    const res = await testMcpServerApi(row.id);
    if (res?.ok) {
      ElMessage.success(
        $t('system-config.mcp.testOk', {
          count: res.tool_count ?? 0,
        }),
      );
    } else {
      ElMessage.error(
        res?.message || $t('system-config.mcp.testFailed'),
      );
    }
    await loadServers();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.mcp.testFailed'));
  } finally {
    testingId.value = '';
  }
}

async function viewTools(row: McpRemoteServer) {
  viewingServerId.value = row.id;
  viewingServerName.value = row.name;
  toolsDialogVisible.value = true;
  toolsLoading.value = true;
  remoteTools.value = [];
  selectedToolNames.value = [];
  try {
    remoteTools.value = (await getMcpServerToolsApi(row.id)) || [];
    const hasDisabled = remoteTools.value.some((t) => t.enabled === false);
    if (
      hasDisabled ||
      (row.enabled_tool_names && row.enabled_tool_names.length)
    ) {
      selectedToolNames.value = remoteTools.value
        .filter((t) => t.enabled !== false)
        .map((t) => t.name);
    } else {
      selectedToolNames.value = [];
    }
    await nextTick();
    syncToolSelection();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.mcp.toolsLoadError'));
  } finally {
    toolsLoading.value = false;
  }
}

function syncToolSelection() {
  const table = toolsTableRef.value;
  if (!table) return;
  table.clearSelection();
  const selected = new Set(selectedToolNames.value);
  for (const row of remoteTools.value) {
    if (selected.has(row.name)) {
      table.toggleRowSelection(row, true);
    }
  }
}

function onToolSelectionChange(rows: McpRemoteToolPreview[]) {
  selectedToolNames.value = rows.map((r) => r.name);
}

function selectAllRemoteTools() {
  selectedToolNames.value = remoteTools.value.map((t) => t.name);
  nextTick(() => syncToolSelection());
}

function clearRemoteToolSelection() {
  selectedToolNames.value = [];
  toolsTableRef.value?.clearSelection();
}

async function saveToolWhitelist() {
  if (!viewingServerId.value) return;
  savingWhitelist.value = true;
  try {
    const enabled_tool_names =
      selectedToolNames.value.length === 0 ||
      selectedToolNames.value.length === remoteTools.value.length
        ? null
        : [...selectedToolNames.value];
    await updateMcpServerApi(viewingServerId.value, { enabled_tool_names });
    ElMessage.success($t('system-config.mcp.toolWhitelistSaved'));
    await loadServers();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.saveError'));
  } finally {
    savingWhitelist.value = false;
  }
}

function statusTagType(row: McpRemoteServer) {
  if (row.last_test_ok === true) return 'success';
  if (row.last_test_ok === false) return 'danger';
  return 'info';
}

function statusLabel(row: McpRemoteServer) {
  if (row.last_test_ok === true) return $t('system-config.mcp.testStatusOk');
  if (row.last_test_ok === false) return $t('system-config.mcp.testStatusFail');
  return $t('system-config.mcp.testStatusUnknown');
}

onMounted(loadServers);
</script>

<template>
  <div class="mcp-config p-6">
    <p class="mb-4 text-xs" style="color: var(--el-text-color-secondary)">
      {{ $t('system-config.mcp.remoteTip') }}
    </p>
    <ElButton class="mb-3" @click="openCreateServer">
      {{ $t('system-config.mcp.addServer') }}
    </ElButton>
    <ElTable :data="servers" v-loading="serverLoading" stripe size="small">
      <ElTableColumn
        prop="name"
        :label="$t('system-config.mcp.colName')"
        min-width="120"
      />
      <ElTableColumn
        prop="code"
        :label="$t('system-config.mcp.colCode')"
        min-width="100"
      />
      <ElTableColumn
        prop="endpoint_url"
        :label="$t('system-config.mcp.colUrl')"
        min-width="180"
        show-overflow-tooltip
      />
      <ElTableColumn
        prop="status"
        :label="$t('system-config.mcp.colStatus')"
        width="90"
      />
      <ElTableColumn
        :label="$t('system-config.mcp.colConn')"
        width="100"
      >
        <template #default="{ row }">
          <ElTag size="small" :type="statusTagType(row)">
            {{ statusLabel(row) }}
          </ElTag>
        </template>
      </ElTableColumn>
      <ElTableColumn
        prop="tool_count"
        :label="$t('system-config.mcp.colToolCount')"
        width="80"
      />
      <ElTableColumn
        prop="last_test_at"
        :label="$t('system-config.mcp.colLastTest')"
        min-width="150"
        show-overflow-tooltip
      />
      <ElTableColumn :label="$t('system-config.mcp.colActions')" width="260">
        <template #default="{ row }">
          <ElButton text type="primary" @click="openEditServer(row)">
            {{ $t('system-config.mcp.edit') }}
          </ElButton>
          <ElButton
            text
            type="primary"
            :loading="testingId === row.id"
            @click="testServer(row)"
          >
            {{ $t('system-config.mcp.testConn') }}
          </ElButton>
          <ElButton text @click="viewTools(row)">
            {{ $t('system-config.mcp.viewTools') }}
          </ElButton>
          <ElButton text type="danger" @click="removeServer(row)">
            {{ $t('system-config.mcp.delete') }}
          </ElButton>
        </template>
      </ElTableColumn>
    </ElTable>

    <ElDialog
      v-model="serverDialogVisible"
      :title="
        editingServerId
          ? $t('system-config.mcp.editServer')
          : $t('system-config.mcp.addServer')
      "
      width="560px"
    >
      <ElForm label-width="120px">
        <ElFormItem :label="$t('system-config.mcp.colName')">
          <ElInput v-model="serverForm.name" />
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.colCode')">
          <ElInput
            v-model="serverForm.code"
            :disabled="Boolean(editingServerId)"
          />
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.colUrl')">
          <ElInput v-model="serverForm.endpoint_url" />
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.authType')">
          <ElSelect v-model="serverForm.auth_type" class="w-full">
            <ElOption label="none" value="none" />
            <ElOption label="bearer" value="bearer" />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.token')">
          <ElInput
            v-model="serverForm.token"
            type="password"
            show-password
            :placeholder="$t('system-config.mcp.tokenPlaceholder')"
          />
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.colStatus')">
          <ElSelect v-model="serverForm.status" class="w-full">
            <ElOption
              :label="$t('system-config.mcp.statusDisabled')"
              value="disabled"
            />
            <ElOption
              :label="$t('system-config.mcp.statusEnabled')"
              value="enabled"
            />
          </ElSelect>
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.allowRemoteWrite')">
          <ElSwitch v-model="serverForm.allow_write" />
          <span
            class="ml-2 text-xs"
            style="color: var(--el-text-color-secondary)"
          >
            {{ $t('system-config.mcp.allowRemoteWriteTip') }}
          </span>
        </ElFormItem>
        <ElFormItem :label="$t('system-config.mcp.colDesc')">
          <ElInput v-model="serverForm.description" type="textarea" :rows="2" />
        </ElFormItem>
      </ElForm>
      <template #footer>
        <ElButton @click="serverDialogVisible = false">
          {{ $t('system-config.mcp.cancel') }}
        </ElButton>
        <ElButton type="primary" @click="saveServer">
          {{ $t('system-config.save') }}
        </ElButton>
      </template>
    </ElDialog>

    <ElDialog
      v-model="toolsDialogVisible"
      :title="
        $t('system-config.mcp.toolsDialogTitle', { name: viewingServerName })
      "
      width="720px"
    >
      <p class="mb-2 text-xs" style="color: var(--el-text-color-secondary)">
        {{ $t('system-config.mcp.toolWhitelistTip') }}
      </p>
      <div class="mb-2 flex gap-2">
        <ElButton size="small" @click="selectAllRemoteTools">
          {{ $t('system-config.mcp.selectAllTools') }}
        </ElButton>
        <ElButton size="small" @click="clearRemoteToolSelection">
          {{ $t('system-config.mcp.clearToolSelection') }}
        </ElButton>
      </div>
      <ElTable
        ref="toolsTableRef"
        :data="remoteTools"
        v-loading="toolsLoading"
        stripe
        size="small"
        max-height="420"
        @selection-change="onToolSelectionChange"
      >
        <ElTableColumn type="selection" width="42" />
        <ElTableColumn
          prop="name"
          :label="$t('system-config.mcp.colTool')"
          min-width="140"
        />
        <ElTableColumn
          prop="full_name"
          :label="$t('system-config.mcp.colFullName')"
          min-width="180"
          show-overflow-tooltip
        />
        <ElTableColumn :label="$t('system-config.mcp.colRisk')" width="80">
          <template #default="{ row }">
            <ElTag
              size="small"
              :type="row.risk === 'write' ? 'warning' : 'info'"
            >
              {{ row.risk || 'read' }}
            </ElTag>
          </template>
        </ElTableColumn>
        <ElTableColumn
          prop="description"
          :label="$t('system-config.mcp.colDesc')"
          min-width="200"
          show-overflow-tooltip
        />
      </ElTable>
      <template #footer>
        <ElButton @click="toolsDialogVisible = false">
          {{ $t('system-config.mcp.cancel') }}
        </ElButton>
        <ElButton
          type="primary"
          :loading="savingWhitelist"
          @click="saveToolWhitelist"
        >
          {{ $t('system-config.mcp.saveToolWhitelist') }}
        </ElButton>
      </template>
    </ElDialog>
  </div>
</template>
