<script lang="ts" setup>
import type { McpCallLogItem } from '#/api/ai-platform/ai-platform';

import { onMounted, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElOption,
  ElSelect,
  ElTable,
  ElTableColumn,
  ElTag,
} from 'element-plus';

import { getMcpLogsApi } from '#/api/ai-platform/ai-platform';

defineOptions({ name: 'McpLogsForm' });

const logLoading = ref(false);
const logs = ref<McpCallLogItem[]>([]);
const logTotal = ref(0);
const logPage = ref(1);
const logPageSize = 10;
const sourceFilter = ref('');

async function loadLogs() {
  logLoading.value = true;
  try {
    const res = await getMcpLogsApi({
      page: logPage.value,
      pageSize: logPageSize,
      source: sourceFilter.value || undefined,
    });
    logs.value = res?.items || [];
    logTotal.value = res?.total || 0;
  } catch (error) {
    console.error(error);
  } finally {
    logLoading.value = false;
  }
}

function onSourceChange() {
  logPage.value = 1;
  loadLogs();
}

onMounted(loadLogs);
</script>

<template>
  <div class="mcp-config p-6">
    <p class="mb-4 text-sm" style="color: var(--el-text-color-secondary)">
      {{ $t('system-config.mcp.logsTip') }}
    </p>
    <div class="mb-3 flex items-center gap-3">
      <div class="text-sm font-semibold">
        {{ $t('system-config.mcp.logsTitle') }}
      </div>
      <ElSelect
        v-model="sourceFilter"
        clearable
        class="w-40"
        :placeholder="$t('system-config.mcp.filterSource')"
        @change="onSourceChange"
      >
        <ElOption :label="$t('system-config.mcp.sourceAll')" value="" />
        <ElOption
          :label="$t('system-config.mcp.sourcePlatform')"
          value="platform"
        />
        <ElOption
          :label="$t('system-config.mcp.sourceRemote')"
          value="remote"
        />
        <ElOption :label="$t('system-config.mcp.sourceAgent')" value="agent" />
      </ElSelect>
      <ElButton class="ml-auto" @click="loadLogs">
        {{ $t('system-config.mcp.refresh') }}
      </ElButton>
    </div>
    <ElTable :data="logs" v-loading="logLoading" stripe size="small">
      <ElTableColumn
        prop="sys_create_datetime"
        :label="$t('system-config.mcp.colTime')"
        min-width="160"
      />
      <ElTableColumn
        prop="username"
        :label="$t('system-config.mcp.colUser')"
        min-width="100"
      />
      <ElTableColumn
        prop="tool_name"
        :label="$t('system-config.mcp.colTool')"
        min-width="160"
      />
      <ElTableColumn
        :label="$t('system-config.mcp.colSource')"
        width="100"
      >
        <template #default="{ row }">
          {{ row.source || 'platform' }}
        </template>
      </ElTableColumn>
      <ElTableColumn
        prop="server_code"
        :label="$t('system-config.mcp.colServerCode')"
        min-width="120"
        show-overflow-tooltip
      />
      <ElTableColumn
        prop="agent_id"
        :label="$t('system-config.mcp.colAgentId')"
        min-width="120"
        show-overflow-tooltip
      />
      <ElTableColumn :label="$t('system-config.mcp.colRisk')" width="80">
        <template #default="{ row }">
          <ElTag
            size="small"
            :type="
              row.risk === 'write'
                ? 'warning'
                : row.risk === 'schema'
                  ? 'danger'
                  : 'info'
            "
          >
            {{ row.risk }}
          </ElTag>
        </template>
      </ElTableColumn>
      <ElTableColumn :label="$t('system-config.mcp.colOk')" width="80">
        <template #default="{ row }">
          <ElTag size="small" :type="row.ok ? 'success' : 'danger'">
            {{ row.ok ? 'OK' : row.error_code || 'ERR' }}
          </ElTag>
        </template>
      </ElTableColumn>
      <ElTableColumn
        prop="latency_ms"
        :label="$t('system-config.mcp.colLatency')"
        width="90"
      />
      <ElTableColumn
        :label="$t('system-config.mcp.colArgs')"
        min-width="180"
        show-overflow-tooltip
      >
        <template #default="{ row }">
          {{ JSON.stringify(row.argument_summary || {}) }}
        </template>
      </ElTableColumn>
    </ElTable>
    <div
      v-if="logTotal > logPageSize"
      class="mt-3 flex justify-end text-xs"
      style="color: var(--el-text-color-secondary)"
    >
      <ElButton
        text
        :disabled="logPage <= 1"
        @click="
          logPage -= 1;
          loadLogs();
        "
      >
        {{ $t('system-config.mcp.prevPage') }}
      </ElButton>
      <span class="mx-2 leading-8">{{ logPage }}</span>
      <ElButton
        text
        :disabled="logPage * logPageSize >= logTotal"
        @click="
          logPage += 1;
          loadLogs();
        "
      >
        {{ $t('system-config.mcp.nextPage') }}
      </ElButton>
    </div>
  </div>
</template>
