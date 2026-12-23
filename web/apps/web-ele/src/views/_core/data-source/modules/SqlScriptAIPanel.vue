<script setup lang="ts">
import type { ParamDefinition, SqlAiConfig } from '#/api/core/data-source';
import type { ChatMessage } from '#/components/ChatBox/index';
import type { ReasoningStep } from '#/components/ChatBox/types';

import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';
import { v4 as uuidv4 } from 'uuid';

import { ChatBox } from '#/components/ChatBox';
import { useChatModelOptions } from '#/composables/useChatModelOptions';
import { createScriptAiStreamHandlers } from '#/composables/useScriptAiChatStream';
import {
  buildAssistantModelContent,
  buildScriptAiConversationHistory,
} from '#/utils/buildScriptAiConversationHistory';
import { buildScriptAiEditAssistantContent } from '#/utils/scriptAiDiffDisplay';

import SqlAiContextPanel, {
  type SqlAiContextConfig,
} from './SqlAiContextPanel.vue';
import {
  isDataSourceSqlAIAbortError,
  useDataSourceSqlAI,
} from './useDataSourceSqlAI';

const props = defineProps<{
  currentSql: string;
  dbConnection?: string;
  dbDatabase?: string;
  dbSchema?: string;
  sqlAiConfig?: SqlAiConfig | null;
  /** query=只读；execute=允许 DML（流程 SQL 执行节点） */
  sqlType?: 'execute' | 'query';
}>();

const emit = defineEmits<{
  applySql: [sql: string];
  applyParams: [params: ParamDefinition[]];
  'config-change': [config: SqlAiConfig];
  'context-change': [
    context: { database?: string; dbName: string; schema?: string },
  ];
}>();

const { generating, generateSqlChat, stopGeneration } = useDataSourceSqlAI();

const contextPanelRef = ref<InstanceType<typeof SqlAiContextPanel> | null>(
  null,
);
const contextCollapsed = ref(false);
const chatMessages = ref<ChatMessage[]>([]);
const pendingAssistantId = ref<string | null>(null);
const { modelId, modelOptions, loadingModels, loadModels } = useChatModelOptions();
const thinkingMode = ref(false);

const suggestionKeys = computed(() => {
  if (props.sqlType === 'execute') {
    return [
      'ai-platform.workflow.panels.dbSql.aiPanel.suggestions.s1',
      'ai-platform.workflow.panels.dbSql.aiPanel.suggestions.s2',
      'ai-platform.workflow.panels.dbSql.aiPanel.suggestions.s3',
    ];
  }
  return [
    'data-source.sqlScriptAI.suggestions.s1',
    'data-source.sqlScriptAI.suggestions.s2',
    'data-source.sqlScriptAI.suggestions.s3',
  ];
});

const chatWelcomeConfig = computed(() => ({
  title: $t('data-source.sqlScriptAI.assistantName'),
  description:
    props.sqlType === 'execute'
      ? $t('ai-platform.workflow.panels.dbSql.aiPanel.welcome')
      : $t('data-source.sqlScriptAI.welcome'),
  suggestions: suggestionKeys.value.map((key) => $t(key)),
}));

function resetChatHistory() {
  chatMessages.value = [];
  pendingAssistantId.value = null;
  stopGeneration();
}

function resetChat() {
  resetChatHistory();
}

function resetAll() {
  resetChatHistory();
  contextPanelRef.value?.resetContext();
}

function handleConfigChange(config: SqlAiConfig) {
  emit('config-change', config);
}

watch(
  () => props.sqlType,
  (next, prev) => {
    if (prev !== undefined && next !== prev) {
      resetChatHistory();
    }
  },
);

function buildConversationHistory() {
  return buildScriptAiConversationHistory(chatMessages.value);
}

function buildThoughtSteps(
  content: string,
  status: 'completed' | 'running',
): ReasoningStep[] {
  if (!content) return [];
  return [
    {
      type: 'thought',
      content,
      status,
      timestamp: new Date().toISOString(),
    },
  ];
}

function updateAssistantMessage(messageId: string, patch: Partial<ChatMessage>) {
  const index = chatMessages.value.findIndex((item) => item.id === messageId);
  const current = chatMessages.value[index];
  if (!current) return;
  chatMessages.value[index] = { ...current, ...patch };
}

function tryAutoApplySql(sql: string, params: ParamDefinition[]): boolean {
  const trimmed = sql?.trim();
  if (!trimmed) {
    return false;
  }
  emit('applySql', trimmed);
  if (params.length > 0) {
    emit('applyParams', params);
  }
  return true;
}

async function handleChatSend(content: string) {
  const text = content?.trim();
  if (!text) return;

  const context = contextPanelRef.value?.getConfig() as
    | SqlAiContextConfig
    | undefined;
  if (!context || context.selectedTables.length === 0) {
    ElMessage.warning($t('data-source.sqlScriptAI.selectTable'));
    return;
  }
  if (!modelId.value) {
    ElMessage.warning($t('data-source.sqlScriptAI.selectModelWarning'));
    return;
  }

  emit('context-change', {
    dbName: context.dbConnection,
    database: context.database || undefined,
    schema: context.schemaName || undefined,
  });

  const history = buildConversationHistory();
  const previousSql = props.currentSql;
  const userMessage: ChatMessage = {
    id: uuidv4(),
    role: 'user',
    content: text,
    status: 'completed',
    timestamp: new Date().toISOString(),
  };
  chatMessages.value.push(userMessage);

  const assistantId = uuidv4();
  pendingAssistantId.value = assistantId;
  chatMessages.value.push({
    id: assistantId,
    role: 'assistant',
    content: '',
    status: 'streaming',
    timestamp: new Date().toISOString(),
    reasoning_steps: [],
  });

  try {
    const streamHandlers = createScriptAiStreamHandlers({
      assistantId,
      thinkingMode,
      buildThoughtSteps,
      updateAssistantMessage,
    });

    const result = await generateSqlChat({
      userDescription: text,
      modelId: modelId.value,
      dbConnection: context.dbConnection,
      database: context.database,
      schemaName: context.schemaName,
      selectedTables: context.selectedTables,
      tableFields: context.tableFields,
      tableRelations: context.tableRelations,
      includeTableRelations: context.includeRelations,
      conversationHistory: history,
      currentSql: props.currentSql,
      sqlType: props.sqlType || 'query',
      enableThinking: thinkingMode.value,
      showErrorToast: false,
      onThought: streamHandlers.onThought,
      onContent: streamHandlers.onContent,
    });

    const thought = result.thought || $t('data-source.sqlScriptAI.sqlUpdated');
    const rawSql = result.intent === 'chat' ? '' : (result.sql || '').trim();
    const validSql = !!rawSql;
    let suffix = '';
    let scriptApplied = false;

    if (validSql) {
      scriptApplied = tryAutoApplySql(
        rawSql,
        result.params as ParamDefinition[],
      );
      suffix = scriptApplied
        ? $t('data-source.sqlScriptAI.autoApplied')
        : $t('data-source.sqlScriptAI.invalidSql');
    }

    const assistantContent =
      result.intent === 'chat' || !validSql
        ? [thought, suffix].filter(Boolean).join('\n\n')
        : buildScriptAiEditAssistantContent({
            thought,
            editMode: result.edit_mode ?? undefined,
            replacements: result.replacements || [],
            previousScript: previousSql,
            newScript: rawSql,
            suffix,
            language: 'sql',
          });

    const appliedNote =
      result.edit_mode === 'replace'
        ? $t('data-source.sqlScriptAI.historySqlPatched', {
            count: (result.replacements || []).length,
          })
        : $t('data-source.sqlScriptAI.historySqlApplied');

    const modelContent = buildAssistantModelContent({
      thought,
      intent: result.intent === 'code' ? 'code' : 'chat',
      hadScriptOutput: result.intent === 'code' && validSql,
      scriptApplied,
      appliedNote,
      failedNote: $t('data-source.sqlScriptAI.historySqlInvalid'),
    });

    updateAssistantMessage(assistantId, {
      content: assistantContent,
      modelContent,
      status: 'completed',
      reasoning_steps: result.reasoning
        ? buildThoughtSteps(result.reasoning, 'completed')
        : undefined,
    });
  } catch (error) {
    if (isDataSourceSqlAIAbortError(error)) {
      updateAssistantMessage(assistantId, {
        content: $t('data-source.sqlScriptAI.generationStopped'),
        status: 'completed',
        reasoning_steps: undefined,
      });
    } else {
      const message =
        error instanceof Error
          ? error.message
          : $t('data-source.sqlScriptAI.generateFailed');
      updateAssistantMessage(assistantId, {
        content: message,
        status: 'failed',
        reasoning_steps: undefined,
      });
    }
  } finally {
    pendingAssistantId.value = null;
  }
}

function handleStopGeneration() {
  if (!pendingAssistantId.value) {
    stopGeneration();
    return;
  }
  stopGeneration();
  updateAssistantMessage(pendingAssistantId.value, {
    content: $t('data-source.sqlScriptAI.generationStopped'),
    status: 'completed',
    reasoning_steps: undefined,
  });
  pendingAssistantId.value = null;
}

async function loadModelsWithToast() {
  try {
    await loadModels();
  } catch (error) {
    console.error('Failed to load models:', error);
    ElMessage.error($t('data-source.sqlScriptAI.loadModelsFailed'));
  }
}

onMounted(() => {
  loadModelsWithToast();
});

onBeforeUnmount(() => {
  stopGeneration();
});

defineExpose({ resetChat, resetAll, resetChatHistory, applySqlAiConfig: (config?: SqlAiConfig | null) => contextPanelRef.value?.applyPersistedConfig(config) });
</script>

<template>
  <div
    class="bg-background flex h-full min-h-0 flex-col overflow-hidden rounded-lg"
  >
    <SqlAiContextPanel
      ref="contextPanelRef"
      :db-connection="dbConnection"
      :db-database="dbDatabase"
      :db-schema="dbSchema"
      :initial-config="sqlAiConfig"
      v-model:collapsed="contextCollapsed"
      @config-change="handleConfigChange"
      @context-change="emit('context-change', $event)"
    />

    <ChatBox
      class="sql-script-ai-chat min-h-0 flex-1"
      v-model:thinking-mode="thinkingMode"
      v-model:model-id="modelId"
      :messages="chatMessages"
      :loading="generating"
      :assistant-name="$t('data-source.sqlScriptAI.assistantName')"
      :placeholder="$t('data-source.sqlScriptAI.inputPlaceholder')"
      :welcome-config="chatWelcomeConfig"
      :show-clear-button="false"
      :show-reasoning-steps="thinkingMode"
      :enable-thinking-toggle="true"
      :thinking-mode-tip="$t('data-source.sqlScriptAI.thinkingModeTip')"
      :enable-model-select="true"
      :model-options="modelOptions"
      :loading-models="loadingModels"
      :model-select-placeholder="$t('data-source.sqlScriptAI.selectModel')"
      :enable-voice="false"
      :enable-attachment="false"
      :enable-image="false"
      :enable-feedback="false"
      :enable-regenerate="false"
      @send="handleChatSend"
      @stop="handleStopGeneration"
    />
  </div>
</template>

<style scoped>
.sql-script-ai-chat :deep(.chat-box) {
  height: 100%;
}
</style>
