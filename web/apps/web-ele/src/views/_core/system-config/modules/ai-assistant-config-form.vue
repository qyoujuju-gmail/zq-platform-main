<script lang="ts" setup>
import type { KnowledgeBaseSimpleItem, ModelListItem } from '#/api/ai-platform/ai-platform';

import { computed, onMounted, ref } from 'vue';

import { $t } from '@vben/locales';

import {
  ElForm,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';

import {
  getKnowledgeBaseSimpleListApi,
  getModelListApi,
} from '#/api/ai-platform/ai-platform';
import {
  deleteGroupConfigApi,
  getGroupConfigApi,
  updateGroupConfigApi,
} from '#/api/core/system-config';
import { useGlobalAssistant } from '#/components/global-ai-assistant';

defineOptions({ name: 'AiAssistantConfigForm' });

const GROUP = 'ai_assistant';
const { loadBootstrap } = useGlobalAssistant();

const loading = ref(false);
const saving = ref(false);
const models = ref<ModelListItem[]>([]);
const knowledgeBases = ref<KnowledgeBaseSimpleItem[]>([]);

const form = ref({
  enabled: false,
  model_id: '',
  agent_id: 'builtin.platform',
  knowledge_base_ids: [] as string[],
  system_prompt: '',
});

const chatModels = computed(() =>
  models.value
    .filter((m) => m.model_type === 'chat' && m.is_active)
    .slice()
    .sort(
      (a, b) =>
        Number(Boolean(b.supports_function_call)) -
        Number(Boolean(a.supports_function_call)),
    ),
);

function parseEnabled(raw: unknown): boolean {
  const v = String(raw ?? 'false').trim().toLowerCase();
  return v === '1' || v === 'true' || v === 'yes' || v === 'on';
}

function parseKbIds(raw: unknown): string[] {
  const text = String(raw ?? '').trim();
  if (!text) return [];
  return text
    .split(',')
    .map((x) => x.trim())
    .filter(Boolean);
}

async function loadConfig() {
  loading.value = true;
  try {
    const [cfg, modelRes, kbRes] = await Promise.all([
      getGroupConfigApi(GROUP),
      getModelListApi({ pageSize: 100 }),
      getKnowledgeBaseSimpleListApi(),
    ]);
    models.value = modelRes.items || [];
    knowledgeBases.value = kbRes || [];
    form.value = {
      enabled: parseEnabled(cfg?.enabled),
      model_id: (cfg?.model_id || '').trim(),
      agent_id: (cfg?.agent_id || 'builtin.platform').trim() || 'builtin.platform',
      knowledge_base_ids: parseKbIds(cfg?.knowledge_base_ids),
      system_prompt: (cfg?.system_prompt || '').trim(),
    };
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.aiAssistant.loadError'));
  } finally {
    loading.value = false;
  }
}

async function save() {
  saving.value = true;
  try {
    await updateGroupConfigApi(GROUP, {
      configs: {
        enabled: form.value.enabled ? 'true' : 'false',
        model_id: form.value.model_id || '',
        agent_id: form.value.agent_id || 'builtin.platform',
        knowledge_base_ids: form.value.knowledge_base_ids.join(','),
        system_prompt: form.value.system_prompt || '',
      },
    });
    ElMessage.success($t('system-config.saveSuccess'));
    // 热刷新全局助手 FAB / 启用态，无需整页刷新
    const boot = await loadBootstrap();
    if (form.value.enabled && boot && !boot.enabled) {
      const reasonKey = boot.reason || 'disabled';
      ElMessage.warning(
        $t(`system-config.aiAssistant.reason.${reasonKey}`),
      );
    }
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.saveError'));
  } finally {
    saving.value = false;
  }
}

async function reset() {
  try {
    await deleteGroupConfigApi(GROUP);
    ElMessage.success($t('system-config.resetSuccess'));
    await loadConfig();
    await loadBootstrap();
  } catch (error) {
    console.error(error);
    ElMessage.error($t('system-config.resetError'));
  }
}

onMounted(() => {
  loadConfig();
});

defineExpose({ save, reset, loadConfig, saving });
</script>

<template>
  <div v-loading="loading" class="ai-assistant-config p-6">
    <p class="ai-assistant-config__desc mb-6 text-sm">
      {{ $t('system-config.aiAssistant.description') }}
    </p>
    <ElForm label-width="140px" class="max-w-2xl">
      <ElFormItem :label="$t('system-config.aiAssistant.enabled')">
        <ElSwitch v-model="form.enabled" />
      </ElFormItem>
      <ElFormItem :label="$t('system-config.aiAssistant.modelId')">
        <ElSelect
          v-model="form.model_id"
          clearable
          filterable
          class="w-full"
          :placeholder="$t('system-config.aiAssistant.modelPlaceholder')"
        >
          <ElOption
            v-for="m in chatModels"
            :key="m.id"
            :label="
              m.supports_function_call
                ? m.display_name || m.model_name
                : `${m.display_name || m.model_name} (${$t('system-config.aiAssistant.noToolSupport')})`
            "
            :value="m.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem :label="$t('system-config.aiAssistant.agentId')">
        <ElSelect v-model="form.agent_id" class="w-full" filterable allow-create>
          <ElOption
            label="builtin.platform"
            value="builtin.platform"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem :label="$t('system-config.aiAssistant.knowledgeBases')">
        <ElSelect
          v-model="form.knowledge_base_ids"
          multiple
          filterable
          clearable
          class="w-full"
          :placeholder="$t('system-config.aiAssistant.knowledgePlaceholder')"
        >
          <ElOption
            v-for="kb in knowledgeBases"
            :key="kb.id"
            :label="kb.name"
            :value="kb.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem :label="$t('system-config.aiAssistant.systemPrompt')">
        <ElInput
          v-model="form.system_prompt"
          type="textarea"
          :rows="5"
          :placeholder="$t('system-config.aiAssistant.systemPromptPlaceholder')"
        />
      </ElFormItem>
    </ElForm>
  </div>
</template>

<style scoped>
.ai-assistant-config__desc {
  color: var(--el-text-color-secondary);
  line-height: 1.6;
}
</style>
