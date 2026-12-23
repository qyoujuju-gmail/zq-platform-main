<script lang="ts" setup>
import type { McpSettings, McpToolItem } from '#/api/ai-platform/ai-platform';

import { computed, onMounted, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElForm,
  ElFormItem,
  ElInputNumber,
  ElMessage,
  ElSwitch,
  ElTag,
} from 'element-plus';

import {
  getMcpSettingsApi,
  getMcpToolsApi,
  updateMcpSettingsApi,
} from '#/api/ai-platform/ai-platform';

import McpToolGrid from './mcp-tool-grid.vue';

defineOptions({ name: 'McpSettingsForm' });

const loading = ref(false);
const tools = ref<McpToolItem[]>([]);
const form = ref<McpSettings>({
  enabled: false,
  allow_write: false,
  allow_design: false,
  allow_schema_write: false,
  enabled_tool_names: null,
  rate_limit_per_minute: 60,
});
const selectedTools = ref<string[]>([]);

const readTools = computed(() =>
  tools.value.filter((t) => t.risk === 'read'),
);
const writeTools = computed(() =>
  tools.value.filter((t) => t.risk === 'write'),
);
const designTools = computed(() =>
  tools.value.filter((t) => t.risk === 'design'),
);
const schemaTools = computed(() =>
  tools.value.filter((t) => t.risk === 'schema'),
);

function allToolNames() {
  return tools.value.map((t) => t.name);
}

function selectedInGroup(group: McpToolItem[]) {
  return group.filter((t) => selectedTools.value.includes(t.name)).length;
}

function exposedToolCount() {
  if (!form.value.enabled) return 0;
  let count = selectedInGroup(readTools.value);
  if (form.value.allow_write) count += selectedInGroup(writeTools.value);
  if (form.value.allow_design) count += selectedInGroup(designTools.value);
  if (form.value.allow_schema_write) count += selectedInGroup(schemaTools.value);
  return count;
}

async function loadSettings() {
  loading.value = true;
  try {
    const [settings, toolList] = await Promise.all([
      getMcpSettingsApi(),
      getMcpToolsApi(),
    ]);
    tools.value = toolList || [];
    form.value = {
      enabled: Boolean(settings?.enabled),
      allow_write: Boolean(settings?.allow_write),
      allow_design: Boolean(settings?.allow_design),
      allow_schema_write: Boolean(settings?.allow_schema_write),
      enabled_tool_names: settings?.enabled_tool_names ?? null,
      rate_limit_per_minute: settings?.rate_limit_per_minute || 60,
    };
    selectedTools.value =
      form.value.enabled_tool_names == null
        ? allToolNames()
        : [...form.value.enabled_tool_names];
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.mcp.loadError'));
  } finally {
    loading.value = false;
  }
}

async function save() {
  if (loading.value) {
    return;
  }
  try {
    const names = selectedTools.value;
    const all = allToolNames();
    if (all.length === 0) {
      ElMessage.warning($t('system-config.mcp.loadError'));
      return;
    }
    await updateMcpSettingsApi({
      enabled: form.value.enabled,
      allow_write: form.value.allow_write,
      allow_design: form.value.allow_design,
      allow_schema_write: form.value.allow_schema_write,
      enabled_tool_names:
        names.length === all.length ? null : names,
      rate_limit_per_minute: form.value.rate_limit_per_minute,
    });
    ElMessage.success($t('system-config.saveSuccess'));
    await loadSettings();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.saveError'));
  }
}

async function reset() {
  try {
    await updateMcpSettingsApi({
      enabled: false,
      allow_write: false,
      allow_design: false,
      allow_schema_write: false,
      enabled_tool_names: null,
      rate_limit_per_minute: 60,
    });
    ElMessage.success($t('system-config.resetSuccess'));
    await loadSettings();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.resetError'));
  }
}

onMounted(loadSettings);

defineExpose({ save, reset, loadSettings });
</script>

<template>
  <div v-loading="loading" class="mcp-config p-6">
    <p class="mb-4 text-sm" style="color: var(--el-text-color-secondary)">
      {{ $t('system-config.mcp.description') }}
    </p>

    <div
      v-if="form.enabled"
      class="mb-4 inline-flex items-center gap-2 rounded-md px-3 py-1.5 text-sm"
      style="
        color: var(--el-color-primary);
        background: var(--el-color-primary-light-9);
      "
    >
      {{ $t('system-config.mcp.summaryExposed', { count: exposedToolCount() }) }}
    </div>

    <!-- 基础 -->
    <section class="mcp-module">
      <h3 class="mcp-module__title">
        {{ $t('system-config.mcp.sectionBasic') }}
      </h3>
      <ElForm label-width="160px" class="max-w-3xl">
        <ElFormItem :label="$t('system-config.mcp.enabled')">
          <ElSwitch v-model="form.enabled" />
        </ElFormItem>
        <ElFormItem v-if="form.enabled" :label="$t('system-config.mcp.rateLimit')">
          <ElInputNumber
            v-model="form.rate_limit_per_minute"
            :min="1"
            :max="600"
          />
        </ElFormItem>
      </ElForm>
    </section>

    <template v-if="form.enabled">
      <!-- 运行态 · 只读（随 MCP 启用，无单独开关） -->
      <section class="mcp-module">
        <div class="mcp-module__head">
          <div>
            <h3 class="mcp-module__title">
              {{ $t('system-config.mcp.sectionRead') }}
              <ElTag size="small" type="info" class="ml-2">read</ElTag>
            </h3>
            <p class="mcp-module__tip">
              {{ $t('system-config.mcp.sectionReadTip') }}
            </p>
          </div>
          <span class="mcp-module__count">
            {{
              $t('system-config.mcp.sectionToolCount', {
                selected: selectedInGroup(readTools),
                total: readTools.length,
              })
            }}
          </span>
        </div>
        <McpToolGrid v-model:selected-tools="selectedTools" :tools="readTools" risk="read" />
      </section>

      <!-- 运行态 · 写入 -->
      <section class="mcp-module">
        <div class="mcp-module__head">
          <div class="flex-1">
            <div class="flex items-center gap-3">
              <h3 class="mcp-module__title m-0">
                {{ $t('system-config.mcp.sectionWrite') }}
                <ElTag size="small" type="warning" class="ml-2">write</ElTag>
              </h3>
              <ElSwitch v-model="form.allow_write" />
            </div>
            <p class="mcp-module__tip">
              {{ $t('system-config.mcp.allowWriteTip') }}
            </p>
          </div>
          <span v-if="form.allow_write" class="mcp-module__count">
            {{
              $t('system-config.mcp.sectionToolCount', {
                selected: selectedInGroup(writeTools),
                total: writeTools.length,
              })
            }}
          </span>
        </div>
        <McpToolGrid
          v-if="form.allow_write"
          v-model:selected-tools="selectedTools"
          :tools="writeTools"
          risk="write"
        />
      </section>

      <!-- 设计预览 -->
      <section class="mcp-module">
        <div class="mcp-module__head">
          <div class="flex-1">
            <div class="flex items-center gap-3">
              <h3 class="mcp-module__title m-0">
                {{ $t('system-config.mcp.sectionDesign') }}
                <ElTag size="small" type="success" class="ml-2">design</ElTag>
              </h3>
              <ElSwitch v-model="form.allow_design" />
            </div>
            <p class="mcp-module__tip">
              {{ $t('system-config.mcp.allowDesignTip') }}
            </p>
          </div>
          <span v-if="form.allow_design" class="mcp-module__count">
            {{
              $t('system-config.mcp.sectionToolCount', {
                selected: selectedInGroup(designTools),
                total: designTools.length,
              })
            }}
          </span>
        </div>
        <McpToolGrid
          v-if="form.allow_design"
          v-model:selected-tools="selectedTools"
          :tools="designTools"
          risk="design"
        />
      </section>

      <!-- 设计落库 -->
      <section class="mcp-module">
        <div class="mcp-module__head">
          <div class="flex-1">
            <div class="flex items-center gap-3">
              <h3 class="mcp-module__title m-0">
                {{ $t('system-config.mcp.sectionSchema') }}
                <ElTag size="small" type="danger" class="ml-2">schema</ElTag>
              </h3>
              <ElSwitch v-model="form.allow_schema_write" />
            </div>
            <p class="mcp-module__tip">
              {{ $t('system-config.mcp.allowSchemaWriteTip') }}
            </p>
          </div>
          <span v-if="form.allow_schema_write" class="mcp-module__count">
            {{
              $t('system-config.mcp.sectionToolCount', {
                selected: selectedInGroup(schemaTools),
                total: schemaTools.length,
              })
            }}
          </span>
        </div>
        <McpToolGrid
          v-if="form.allow_schema_write"
          v-model:selected-tools="selectedTools"
          :tools="schemaTools"
          risk="schema"
        />
      </section>
    </template>

    <p
      v-else
      class="mt-2 text-sm"
      style="color: var(--el-text-color-secondary)"
    >
      {{ $t('system-config.mcp.disabledHint') }}
    </p>
  </div>
</template>

<style scoped>
.mcp-module {
  margin-bottom: 16px;
  padding: 16px 20px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 8px;
  background: var(--el-bg-color);
}

.mcp-module__head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
}

.mcp-module__title {
  margin: 0 0 6px;
  font-size: 15px;
  font-weight: 600;
  line-height: 1.4;
}

.mcp-module__tip {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-secondary);
}

.mcp-module__count {
  flex-shrink: 0;
  font-size: 12px;
  color: var(--el-text-color-secondary);
  white-space: nowrap;
}
</style>
