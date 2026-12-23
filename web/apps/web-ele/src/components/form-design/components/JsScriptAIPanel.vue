<script setup lang="ts">
import type {
  AIFormTableConfig,
  FormAIFormFieldInfo,
} from '#/api/online-dev/form-manager';
import type { ChatMessage } from '#/components/ChatBox/index';
import type { ReasoningStep } from '#/components/ChatBox/types';
import type { FormLifecycleEvent } from '../store/formDesignStore';

import { computed, onMounted, ref } from 'vue';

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
import {
  extractScriptDocumentFromAiOutput,
  isValidCustomBlockScriptDocument,
} from '../utils/customBlockScriptDocument';
import {
  isFormScriptAIAbortError,
  useFormScriptAI,
} from '../composables/useFormScriptAI';
import type {
  ButtonScriptMode,
  JsScriptFieldRole,
  JsScriptScenario,
} from '../utils/jsScriptScenario';
import { shouldAutoApplyFormScript } from '../utils/jsScriptAIIntent';

const props = defineProps<{
  scenario: JsScriptScenario;
  currentScript: string;
  fields: FormAIFormFieldInfo[];
  tableConfigs?: AIFormTableConfig[];
  currentField?: string;
  lifecycleEvent?: FormLifecycleEvent;
  scriptField?: JsScriptFieldRole;
  buttonEvent?: string;
  buttonScriptMode?: ButtonScriptMode;
  formName?: string;
  formCode?: string;
  blockLabel?: string;
  buttonLabel?: string;
  pageWidgets?: Array<{ id: string; type: string; title?: string }>;
}>();

const emit = defineEmits<{
  applyScript: [code: string];
  applyFailed: [message: string];
}>();

const { generating, generateScriptChat, stopGeneration } = useFormScriptAI();

const chatMessages = ref<ChatMessage[]>([]);
const pendingAssistantId = ref<string | null>(null);
const { modelId, modelOptions, loadingModels, loadModels } = useChatModelOptions();
const thinkingMode = ref(false);

const suggestionKeys = computed(() => {
  const prefix = `form-design.jsScriptAI.suggestions.${props.scenario}`;
  const keys: string[] = [];
  for (let index = 1; index <= 3; index += 1) {
    const key = `${prefix}.s${index}`;
    keys.push(key);
  }
  return keys;
});

const chatWelcomeConfig = computed(() => ({
  title: $t(`form-design.jsScriptAI.assistantName.${props.scenario}`),
  description: $t(`form-design.jsScriptAI.welcome.${props.scenario}`),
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

function isDocumentScenario(scenario: JsScriptScenario) {
  return scenario === 'custom_block' || scenario === 'custom_page';
}

function extractScriptFromResult(result: {
  script_code?: string;
  script_document?: string;
}): string {
  if (isDocumentScenario(props.scenario)) {
    return extractScriptDocumentFromAiOutput(result.script_document || '') || '';
  }
  const raw = result.script_code || '';
  if (!raw.trim()) return '';
  const fence = raw.match(/```(?:javascript|js)?\s*([\s\S]*?)```/i);
  return fence ? fence[1].trim() : raw.trim();
}

function resolveRawOutputFromResult(result: {
  script_code?: string;
  script_document?: string;
}): string {
  const fromResult = extractScriptFromResult(result);
  if (!fromResult) return '';

  if (isDocumentScenario(props.scenario)) {
    return isValidCustomBlockScriptDocument(fromResult) ? fromResult : '';
  }
  return fromResult;
}

function tryAutoApplyScript(rawOutput: string): boolean {
  const script = extractScriptFromResult(
    isDocumentScenario(props.scenario)
      ? { script_document: rawOutput }
      : { script_code: rawOutput },
  );
  if (!script) {
    return false;
  }

  if (isDocumentScenario(props.scenario)) {
    if (!isValidCustomBlockScriptDocument(script)) {
      emit('applyFailed', $t('form-design.jsScriptAI.invalidDocument'));
      return false;
    }
  } else if (
    /<template>/i.test(script) ||
    /<script\s+(?:mounted|updated|unmounted)/i.test(script)
  ) {
    emit('applyFailed', $t('form-design.jsScriptAI.invalidJsScript'));
    return false;
  }

  emit('applyScript', script);
  return true;
}

async function handleChatSend(content: string) {
  const text = content?.trim();
  if (!text) return;
  if (!modelId.value) {
    ElMessage.warning($t('form-design.jsScriptAI.selectModel'));
    return;
  }

  const history = buildConversationHistory();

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
    const previousScript = props.currentScript;
    const streamHandlers = createScriptAiStreamHandlers({
      assistantId,
      thinkingMode,
      buildThoughtSteps,
      updateAssistantMessage,
    });

    const result = await generateScriptChat({
      scriptScenario: props.scenario,
      userDescription: text,
      modelId: modelId.value,
      conversationHistory: history,
      currentScript: props.currentScript,
      formFields: props.fields,
      tableConfigs: props.tableConfigs,
      context: {
        currentField: props.currentField,
        lifecycleEvent: props.lifecycleEvent,
        scriptField: props.scriptField,
        buttonScriptMode: props.buttonScriptMode,
        buttonEvent: props.buttonEvent,
        formName: props.formName,
        formCode: props.formCode,
        blockLabel: props.blockLabel,
        buttonLabel: props.buttonLabel,
        pageWidgets: props.pageWidgets,
      },
      enableThinking: thinkingMode.value,
      showErrorToast: false,
      onThought: streamHandlers.onThought,
      onContent: streamHandlers.onContent,
    });

    const thought = result.thought || $t('form-design.jsScriptAI.scriptUpdated');
    const rawOutput = resolveRawOutputFromResult(result);
    const documentMode = isDocumentScenario(props.scenario);
    const validCode = documentMode
      ? !!rawOutput && isValidCustomBlockScriptDocument(rawOutput)
      : !!rawOutput;
    let suffix = '';
    let scriptApplied = false;

    if (
      shouldAutoApplyFormScript(text, result.intent) &&
      rawOutput &&
      validCode
    ) {
      scriptApplied = tryAutoApplyScript(rawOutput);
      if (scriptApplied) {
        suffix = $t('form-design.jsScriptAI.autoApplied');
      } else if (documentMode) {
        suffix = $t('form-design.jsScriptAI.invalidDocument');
      } else {
        suffix = $t('form-design.jsScriptAI.invalidJsScript');
      }
    }

    const assistantContent =
      result.intent === 'chat' || !validCode
        ? [thought, suffix].filter(Boolean).join('\n\n')
        : buildScriptAiEditAssistantContent({
            thought,
            editMode: result.edit_mode ?? undefined,
            replacements: result.replacements || [],
            previousScript,
            newScript: rawOutput,
            suffix,
            language: documentMode ? 'html' : 'javascript',
            isValidCode: documentMode
              ? isValidCustomBlockScriptDocument
              : (code) => !!code.trim(),
          });

    const appliedNote =
      result.edit_mode === 'replace'
        ? $t('form-design.jsScriptAI.historyScriptPatched', {
            count: (result.replacements || []).length,
          })
        : $t('form-design.jsScriptAI.historyScriptApplied');

    const modelContent = buildAssistantModelContent({
      thought,
      intent: result.intent,
      hadScriptOutput: result.intent === 'code' && validCode,
      scriptApplied,
      appliedNote,
      failedNote: $t('form-design.jsScriptAI.historyScriptInvalid'),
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
    if (isFormScriptAIAbortError(error)) {
      updateAssistantMessage(assistantId, {
        content: $t('form-design.jsScriptAI.generationStopped'),
        status: 'completed',
        reasoning_steps: undefined,
      });
    } else {
      const message =
        error instanceof Error
          ? error.message
          : $t('form-design.jsScriptAI.generateFailed');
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
    content: $t('form-design.jsScriptAI.generationStopped'),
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
    ElMessage.error($t('form-design.jsScriptAI.loadModelsFailed'));
  }
}

onMounted(() => {
  loadModelsWithToast();
});

defineExpose({ resetChat });
</script>

<template>
  <div
    class="bg-background flex h-full min-h-0 flex-col overflow-hidden rounded-lg"
  >
    <ChatBox
      class="js-script-ai-chat min-h-0 flex-1"
      v-model:thinking-mode="thinkingMode"
      v-model:model-id="modelId"
      :messages="chatMessages"
      :loading="generating"
      :assistant-name="$t(`form-design.jsScriptAI.assistantName.${scenario}`)"
      :placeholder="$t(`form-design.jsScriptAI.inputPlaceholder.${scenario}`)"
      :welcome-config="chatWelcomeConfig"
      :show-clear-button="false"
      :show-reasoning-steps="thinkingMode"
      :enable-thinking-toggle="true"
      :thinking-mode-tip="$t('form-design.jsScriptAI.thinkingModeTip')"
      :enable-model-select="true"
      :model-options="modelOptions"
      :loading-models="loadingModels"
      :model-select-placeholder="$t('form-design.jsScriptAI.selectModel')"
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
.js-script-ai-chat :deep(.chat-box) {
  height: 100%;
}
</style>
