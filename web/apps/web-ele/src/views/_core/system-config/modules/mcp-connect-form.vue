<script lang="ts" setup>
import { computed } from 'vue';
import { RouterLink } from 'vue-router';

import { $t } from '@vben/locales';

import { ElButton, ElMessage } from 'element-plus';

import { CodeEditor } from '#/components/zq-form/code-editor';
import { buildAccountSettingPath } from '#/views/_core/account-settings/account-settings-nav';

defineOptions({ name: 'McpConnectForm' });

const apiTokenPath = buildAccountSettingPath('apiToken');

const mcpSnippet = computed(() => {
  const origin =
    typeof window === 'undefined' ? 'https://your-host' : window.location.origin;
  return JSON.stringify(
    {
      mcpServers: {
        'zq-platform': {
          type: 'http',
          url: `${origin}/api/ai/mcp`,
          headers: {
            Authorization: 'Bearer zqpat_YOUR_TOKEN',
          },
        },
      },
    },
    null,
    2,
  );
});

async function copySnippet() {
  try {
    await navigator.clipboard.writeText(mcpSnippet.value);
    ElMessage.success($t('system-config.mcp.copied'));
  } catch {
    ElMessage.error($t('system-config.mcp.copyFailed'));
  }
}
</script>

<template>
  <div class="mcp-config p-6">
    <p class="mb-4 text-sm leading-relaxed" style="color: var(--el-text-color-secondary)">
      <i18n-t keypath="system-config.mcp.connectTip" tag="span" scope="global">
        <template #tokenLink>
          <RouterLink
            :to="apiTokenPath"
            class="text-primary hover:underline"
          >
            {{ $t('system-config.mcp.connectTipTokenLink') }}
          </RouterLink>
        </template>
      </i18n-t>
    </p>
    <div class="mcp-connect-editor mb-3 overflow-hidden rounded-md">
      <CodeEditor
        :model-value="mcpSnippet"
        language="json"
        :readonly="true"
        theme="auto"
        height="360px"
        :autocompletion="false"
      />
    </div>
    <ElButton @click="copySnippet">
      {{ $t('system-config.mcp.copy') }}
    </ElButton>
  </div>
</template>

<style scoped>
.mcp-connect-editor {
  /* border: 1px solid var(--el-border-color); */
}
</style>
