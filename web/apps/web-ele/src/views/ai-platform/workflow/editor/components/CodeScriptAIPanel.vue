<script setup lang="ts">
import type { ChatMessage } from '#/components/ChatBox/index';
import type { ReasoningStep } from '#/components/ChatBox/types';

import { computed, onBeforeUnmount, onMounted, ref } from 'vue';

import { ChevronDown } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElCollapseTransition, ElMessage, ElTag } from 'element-plus';
import { v4 as uuidv4 } from 'uuid';

import { ChatBox } from '#/components/ChatBox';
import { useChatModelOptions } from '#/composables/useChatModelOptions';
import { createScriptAiStreamHandlers } from '#/composables/useScriptAiChatStream';
import {
  buildAssistantModelContent,
  buildScriptAiConversationHistory,
} from '#/utils/buildScriptAiConversationHistory';
import { buildScriptAiEditAssistantContent } from '#/utils/scriptAiDiffDisplay';

import {
  isWorkflowCodeAIAbortError,
  useWorkflowCodeAI,
} from '../composables/useWorkflowCodeAI';
import { useWorkflowUpstreamVariables } from '../composables/useWorkflowUpstreamVariables';
import {
  extractPythonCodeFromText,
  isValidWorkflowPythonCode,
} from '../utils/workflowPythonCodeValidation';

import type { CodeInputItem } from '../types/codeEditor';

const props = defineProps<{
  currentCode: string;
  inputs: CodeInputItem[];
  outputVariable: string;
  timeout: number;
  nodeId: string;
}>();

const emit = defineEmits<{
  applyCode: [code: string];
}>();

const { generating, generateCodeChat, stopGeneration } = useWorkflowCodeAI();
const { flatUpstreamVariables } = useWorkflowUpstreamVariables(() => props.nodeId);

const contextCollapsed = ref(false);
const chatMessages = ref<ChatMessage[]>([]);
const pendingAssistantId = ref<string | null>(null);
const { modelId, modelOptions, loadingModels, loadModels } = useChatModelOptions();
const thinkingMode = ref(false);

const configuredInputCount = computed(
  () => props.inputs?.filter((item) => item.variable?.trim()).length ?? 0,
);

const upstreamVarCount = computed(() => flatUpstreamVariables.value.length);

const suggestionKeys = computed(() => [
  'ai-platform.workflow.panels.code.codeScriptAI.suggestions.s1',
  'ai-platform.workflow.panels.code.codeScriptAI.suggestions.s2',
  'ai-platform.workflow.panels.code.codeScriptAI.suggestions.s3',
]);

const chatWelcomeConfig = computed(() => ({
  title: $t('ai-platform.workflow.panels.code.codeScriptAI.assistantName'),
  description: $t('ai-platform.workflow.panels.code.codeScriptAI.welcome'),
  suggestions: suggestionKeys.value.map((key) => $t(key)),
}));

function resetChat() {
  chatMessages.value = [];
  pendingAssistantId.value = null;
  stopGeneration();
}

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

function tryAutoApplyCode(code: string): boolean {
  const trimmed = extractPythonCodeFromText(code);
  if (!trimmed || !isValidWorkflowPythonCode(trimmed)) return false;
  emit('applyCode', trimmed);
  return true;
}

function buildUpstreamPayload() {
  return flatUpstreamVariables.value.slice(0, 80).map((item) => ({
    key: item.key,
    label: item.label,
    node_id: item.nodeId,
    node_label: item.nodeLabel,
  }));
}

async function handleChatSend(content: string) {
  const text = content?.trim();
  if (!text) return;
  if (!modelId.value) {
    ElMessage.warning(
      $t('ai-platform.workflow.panels.code.codeScriptAI.selectModelWarning'),
    );
    return;
  }

  const history = buildConversationHistory();
  const previousCode = props.currentCode;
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

    const result = await generateCodeChat({
      userDescription: text,
      modelId: modelId.value,
      currentCode: props.currentCode,
      inputs: props.inputs.map((item) => ({ ...item })),
      outputVariable: props.outputVariable,
      upstreamVariables: buildUpstreamPayload(),
      conversationHistory: history,
      enableThinking: thinkingMode.value,
      showErrorToast: false,
      onThought: streamHandlers.onThought,
      onContent: streamHandlers.onContent,
    });

    const thought =
      result.thought ||
      $t('ai-platform.workflow.panels.code.codeScriptAI.codeUpdated');
    const rawCode =
      result.intent === 'code' ? extractPythonCodeFromText(result.code || '') : '';
    const validCode = !!rawCode && isValidWorkflowPythonCode(rawCode);
    let suffix = '';
    let scriptApplied = false;

    if (validCode) {
      scriptApplied = tryAutoApplyCode(rawCode);
      suffix = scriptApplied
        ? $t('ai-platform.workflow.panels.code.codeScriptAI.autoApplied')
        : $t('ai-platform.workflow.panels.code.codeScriptAI.invalidCode');
    }

    const assistantContent =
      result.intent === 'chat' || !validCode
        ? [thought, suffix].filter(Boolean).join('\n\n')
        : buildScriptAiEditAssistantContent({
            thought,
            editMode: result.edit_mode ?? undefined,
            replacements: result.replacements || [],
            previousScript: previousCode,
            newScript: rawCode,
            suffix,
            language: 'python',
            isValidCode: (code) => isValidWorkflowPythonCode(code),
          });

    const appliedNote =
      result.edit_mode === 'replace'
        ? $t('ai-platform.workflow.panels.code.codeScriptAI.historyCodePatched', {
            count: (result.replacements || []).length,
          })
        : $t('ai-platform.workflow.panels.code.codeScriptAI.historyCodeApplied');

    const modelContent = buildAssistantModelContent({
      thought,
      intent: result.intent,
      hadScriptOutput: result.intent === 'code' && validCode,
      scriptApplied,
      appliedNote,
      failedNote: $t('ai-platform.workflow.panels.code.codeScriptAI.historyCodeInvalid'),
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
    if (isWorkflowCodeAIAbortError(error)) {
      updateAssistantMessage(assistantId, {
        content: $t('ai-platform.workflow.panels.code.codeScriptAI.generationStopped'),
        status: 'completed',
        reasoning_steps: undefined,
      });
    } else {
      const message =
        error instanceof Error
          ? error.message
          : $t('ai-platform.workflow.panels.code.codeScriptAI.generateFailed');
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
    content: $t('ai-platform.workflow.panels.code.codeScriptAI.generationStopped'),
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
    ElMessage.error($t('ai-platform.workflow.panels.code.codeScriptAI.loadModelsFailed'));
  }
}

onMounted(() => {
  loadModelsWithToast();
});

onBeforeUnmount(() => {
  stopGeneration();
});

defineExpose({ resetChat });
</script>

<template>
  <div
    class="bg-background flex h-full min-h-0 flex-col overflow-hidden rounded-lg"
  >
    <div class="border-border border-b">
      <button
        type="button"
        class="hover:bg-muted/50 flex w-full items-center justify-between px-3 py-2 text-left"
        @click="contextCollapsed = !contextCollapsed"
      >
        <span class="text-sm font-medium">
          {{ $t('ai-platform.workflow.panels.code.codeScriptAI.contextTitle') }}
        </span>
        <ChevronDown
          class="h-4 w-4 transition-transform"
          :class="contextCollapsed ? '' : 'rotate-180'"
        />
      </button>

      <ElCollapseTransition>
        <div v-show="!contextCollapsed" class="px-3 pb-3">
          <div class="flex flex-wrap gap-2 py-1">
            <ElTag size="small" type="info">
              {{
                $t('ai-platform.workflow.panels.code.codeScriptAI.inputCount', {
                  count: configuredInputCount,
                })
              }}
            </ElTag>
            <ElTag size="small">
              {{
                $t('ai-platform.workflow.panels.code.codeScriptAI.outputVar', {
                  name: outputVariable || 'result',
                })
              }}
            </ElTag>
            <ElTag size="small">
              {{
                $t('ai-platform.workflow.panels.code.codeScriptAI.upstreamCount', {
                  count: upstreamVarCount,
                })
              }}
            </ElTag>
            <ElTag size="small">
              {{
                $t('ai-platform.workflow.panels.code.codeScriptAI.timeoutTag', {
                  seconds: timeout,
                })
              }}
            </ElTag>
          </div>
          <div class="text-muted-foreground text-xs">
            {{ $t('ai-platform.workflow.panels.code.codeScriptAI.contextHint') }}
          </div>
        </div>
      </ElCollapseTransition>
    </div>

    <ChatBox
      class="code-script-ai-chat min-h-0 flex-1"
      v-model:thinking-mode="thinkingMode"
      v-model:model-id="modelId"
      :messages="chatMessages"
      :loading="generating"
      :assistant-name="$t('ai-platform.workflow.panels.code.codeScriptAI.assistantName')"
      :placeholder="$t('ai-platform.workflow.panels.code.codeScriptAI.inputPlaceholder')"
      :welcome-config="chatWelcomeConfig"
      :show-clear-button="false"
      :show-reasoning-steps="thinkingMode"
      :enable-thinking-toggle="true"
      :thinking-mode-tip="$t('ai-platform.workflow.panels.code.codeScriptAI.thinkingModeTip')"
      :enable-model-select="true"
      :model-options="modelOptions"
      :loading-models="loadingModels"
      :model-select-placeholder="$t('ai-platform.workflow.panels.code.codeScriptAI.selectModel')"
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
.code-script-ai-chat :deep(.chat-box) {
  height: 100%;
}
</style>
