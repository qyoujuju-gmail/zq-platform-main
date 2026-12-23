<script lang="ts" setup>
import type { AIFormTableConfig } from '#/api/online-dev/form-manager';
import type {
  FormItemSchema,
} from '#/components/form-design/store/formDesignStore';
import type { ChatMessage } from '#/components/ChatBox/index';
import type { ReasoningStep } from '#/components/ChatBox/types';

import { computed, nextTick, provide, ref, watch } from 'vue';

import { Sparkles } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElMessage,
  ElMessageBox,
} from 'element-plus';
import { storeToRefs } from 'pinia';

import { ChatBox } from '#/components/ChatBox';
import { ZqDrawer } from '#/components/zq-drawer';
import { useChatModelOptions } from '#/composables/useChatModelOptions';
import {
  FORM_DESIGN_ACTIVE_ID_KEY,
  FORM_DESIGN_CONF_KEY,
  FORM_DESIGN_HISTORY_KEY,
} from '#/components/form-design/composables/formDesignContext';
import { useFormConfHistory } from '#/components/form-design/composables/useFormConfHistory';
import { normalizeCustomBlocksInItems } from '#/components/form-design/custom-blocks/normalize';
import type { FormAIPreviewContext } from '#/components/form-design/composables/formDesignContext';
import { useFormDesignStore } from '#/components/form-design/store/formDesignStore';

import { isFormAIAbortError, useFormAI } from './composables/useFormAI';
import {
  getStreamedThoughtContent,
  resolveReasoningStepsContent,
  resolveSummaryThought,
} from './utils/reasoningHelpers';
import FormAIFormDesignerPreview from './FormAIFormDesignerPreview.vue';

const props = defineProps<{
  modelValue: boolean;
  /** 打开时是否重置画布并重新 AI 生成 */
  resetOnOpen?: boolean;
  tableConfigs: AIFormTableConfig[];
  formName?: string;
  formCode?: string;
  formDbConfig?: string;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  apply: [payload: { items: FormItemSchema[]; layout: Record<string, any> }];
}>();

const store = useFormDesignStore();
const { formConf: designerFormConf } = storeToRefs(store);
const {
  generatingFormUIChat,
  generateFormUIChat,
  stopFormUIChatGeneration,
} = useFormAI();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const chatMessages = ref<ChatMessage[]>([]);
const pendingAssistantId = ref<string | null>(null);
const { modelId, modelOptions, loadingModels, loadModels } = useChatModelOptions();
const thinkingMode = ref(false);
const initialGenerated = ref(false);
const autoInitRunning = ref(false);

const previewFormConf = ref(JSON.parse(JSON.stringify(designerFormConf.value)));
const previewActiveId = ref<string | null>(null);
const originalDesignerHadItems = ref(false);

provide(FORM_DESIGN_CONF_KEY, previewFormConf);
provide(FORM_DESIGN_ACTIVE_ID_KEY, previewActiveId);

const previewHistory = useFormConfHistory(previewFormConf);
provide(FORM_DESIGN_HISTORY_KEY, previewHistory);

const previewContext: FormAIPreviewContext = {
  formConf: previewFormConf,
  activeId: previewActiveId,
  history: previewHistory,
};

const chatWelcomeConfig = computed(() => ({
  title: $t('form-manager.ai.assistantName'),
  description: $t('form-manager.ai.formChatWelcome'),
}));

function resetPanelState() {
  chatMessages.value = [];
  initialGenerated.value = false;
  autoInitRunning.value = false;
}

function hasSessionContent() {
  return (
    previewFormConf.value.items.length > 0 ||
    chatMessages.value.some((message) => message.role === 'user')
  );
}

function initPreviewFormConf(reset: boolean) {
  previewFormConf.value = JSON.parse(JSON.stringify(designerFormConf.value));
  if (reset) {
    previewFormConf.value.items = [];
  }
  previewActiveId.value = null;
  previewHistory.resetHistory();
}

function syncAiResultToPreview(result: {
  items?: Record<string, any>[];
  layout?: Record<string, any>;
  form_ui_design?: Record<string, any>;
}) {
  const layout =
    result.layout && Object.keys(result.layout).length > 0
      ? result.layout
      : result.form_ui_design?.layout || {};
  const rawItems =
    result.items && result.items.length > 0
      ? result.items
      : result.form_ui_design?.items || [];
  const items = JSON.parse(JSON.stringify(rawItems)) as FormItemSchema[];
  normalizeCustomBlocksInItems(items);
  previewFormConf.value.items = items;
  if (layout.labelWidth !== undefined) {
    previewFormConf.value.labelWidth = layout.labelWidth;
  }
  if (layout.labelPosition) {
    previewFormConf.value.labelPosition = layout.labelPosition;
  }
  if (layout.size) {
    previewFormConf.value.size = layout.size;
  }
  previewActiveId.value = null;
}

function buildLayoutSnapshot() {
  return {
    labelWidth: previewFormConf.value.labelWidth,
    labelPosition: previewFormConf.value.labelPosition,
    size: previewFormConf.value.size,
  };
}

async function confirmClosePanel() {
  if (!hasSessionContent()) {
    resetPanelState();
    return true;
  }

  try {
    await ElMessageBox.confirm(
      $t('form-manager.ai.formChatCloseConfirmMessage'),
      $t('form-manager.ai.closeConfirmTitle'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        type: 'warning',
      },
    );
    resetPanelState();
    return true;
  } catch {
    return false;
  }
}

async function handleDrawerBeforeClose(done: () => void) {
  const confirmed = await confirmClosePanel();
  if (confirmed) {
    emit('update:modelValue', false);
    done();
  }
}

function closePanelWithoutConfirm() {
  resetPanelState();
  emit('update:modelValue', false);
}

function buildConversationHistory() {
  return chatMessages.value
    .filter((message) => message.role === 'user' || message.role === 'assistant')
    .map((message) => ({
      role: message.role as 'assistant' | 'user',
      content: message.content,
    }));
}

function buildCurrentFormUiSnapshot() {
  if (!previewFormConf.value.items.length) {
    return null;
  }
  return {
    layout: buildLayoutSnapshot(),
    items: previewFormConf.value.items,
  };
}

function buildThoughtSteps(
  content: string,
  status: 'completed' | 'running',
): ReasoningStep[] {
  if (!content) {
    return [];
  }
  return [
    {
      type: 'thought',
      content,
      status,
      timestamp: new Date().toISOString(),
    },
  ];
}

function updateAssistantMessage(
  messageId: string,
  patch: Partial<ChatMessage>,
) {
  const assistantIndex = chatMessages.value.findIndex(
    (item) => item.id === messageId,
  );
  const currentAssistant = chatMessages.value[assistantIndex];
  if (!currentAssistant) {
    return;
  }
  chatMessages.value[assistantIndex] = {
    ...currentAssistant,
    ...patch,
  };
}

function buildAssistantContent(thought: string) {
  return thought || $t('form-manager.ai.formUIUpdated');
}

function handleStopGeneration() {
  if (!pendingAssistantId.value) {
    stopFormUIChatGeneration();
    autoInitRunning.value = false;
    return;
  }
  stopFormUIChatGeneration();
  autoInitRunning.value = false;
  updateAssistantMessage(pendingAssistantId.value, {
    content: $t('form-manager.ai.generationStopped'),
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
    ElMessage.error($t('form-manager.ai.loadModelsFailed'));
  }
}

async function runFormUiChat(options: {
  userDescription: string;
  initial?: boolean;
  showUserBubble?: boolean;
}) {
  const mainTable = props.tableConfigs.find((t) => t.type === 'main');
  if (!mainTable) {
    ElMessage.warning($t('form-manager.ai.noTableConfigs'));
    return;
  }
  if (!modelId.value) {
    ElMessage.warning($t('form-manager.ai.selectModel'));
    return;
  }

  const text = options.userDescription.trim();
  if (!options.initial && !text) {
    ElMessage.warning($t('form-manager.ai.formChatInputRequired'));
    return;
  }

  const history = buildConversationHistory();

  if (options.showUserBubble !== false && text) {
    chatMessages.value.push({
      id: `user-${Date.now()}`,
      role: 'user',
      content: text,
      status: 'completed',
    });
  }

  const assistantMessageId = `assistant-${Date.now()}`;
  pendingAssistantId.value = assistantMessageId;
  chatMessages.value.push({
    id: assistantMessageId,
    role: 'assistant',
    content: '',
    status: 'pending',
  });

  await nextTick();

  try {
    const result = await generateFormUIChat({
      userDescription: text,
      modelId: modelId.value,
      tableConfigs: props.tableConfigs,
      formName: props.formName,
      formCode: props.formCode,
      conversationHistory: history,
      currentFormUi: buildCurrentFormUiSnapshot(),
      initial: options.initial,
      showSuccess: false,
      enableThinking: thinkingMode.value,
      onThought: thinkingMode.value
        ? (content) => {
            updateAssistantMessage(assistantMessageId, {
              reasoning_steps: buildThoughtSteps(content, 'running'),
              status: 'pending',
            });
          }
        : undefined,
    });

    if (result.intent !== 'chat') {
      syncAiResultToPreview(result);
    }

    const thoughtContent = resolveSummaryThought(
      result.thought,
      result.reasoning,
    );
    const reasoningContent = thinkingMode.value
      ? resolveReasoningStepsContent(
          getStreamedThoughtContent(chatMessages.value, assistantMessageId),
          result.reasoning,
        )
      : '';
    updateAssistantMessage(assistantMessageId, {
      content:
        result.intent === 'chat'
          ? thoughtContent || result.thought
          : buildAssistantContent(thoughtContent),
      reasoning_steps: reasoningContent
        ? buildThoughtSteps(reasoningContent, 'completed')
        : undefined,
      status: 'completed',
    });
  } catch (error: unknown) {
    if (isFormAIAbortError(error)) {
      return;
    }
    chatMessages.value.pop();
    if (options.showUserBubble !== false && text) {
      chatMessages.value.pop();
    }
  } finally {
    pendingAssistantId.value = null;
    if (options.initial) {
      autoInitRunning.value = false;
    }
  }
}

async function handleAutoInit() {
  if (autoInitRunning.value || initialGenerated.value) {
    return;
  }
  autoInitRunning.value = true;
  try {
    await runFormUiChat({
      userDescription: '',
      initial: true,
      showUserBubble: false,
    });
    initialGenerated.value = true;
  } finally {
    autoInitRunning.value = false;
  }
}

async function handleChatSend(content: string) {
  await runFormUiChat({
    userDescription: content,
    initial: false,
    showUserBubble: true,
  });
}

async function handleApplyToDesigner() {
  if (!previewFormConf.value.items.length) {
    ElMessage.warning($t('form-manager.ai.formChatEmptyApply'));
    return;
  }

  if (originalDesignerHadItems.value) {
    try {
      await ElMessageBox.confirm(
        $t('form-manager.ai.overwriteFormUIConfirm'),
        $t('common.tips'),
        { type: 'warning' },
      );
    } catch {
      return;
    }
  }

  emit('apply', {
    items: JSON.parse(JSON.stringify(previewFormConf.value.items)),
    layout: buildLayoutSnapshot(),
  });
  closePanelWithoutConfirm();
}

watch(visible, (val) => {
  if (!val) {
    return;
  }

  originalDesignerHadItems.value = designerFormConf.value.items.length > 0;

  const shouldReset = props.resetOnOpen !== false;
  if (shouldReset) {
    resetPanelState();
  }
  initPreviewFormConf(shouldReset);

  void (async () => {
    await nextTick();
    await loadModelsWithToast();

    if (shouldReset) {
      if (!initialGenerated.value) {
        await handleAutoInit();
      }
    } else {
      initialGenerated.value = true;
    }
  })();
});
</script>

<template>
  <ZqDrawer
    v-model="visible"
    class="ai-form-drawer"
    default-fullscreen
    :show-footer="false"
    :show-fullscreen-button="false"
    :body-padding="false"
    :destroy-on-close="false"
    :before-close="handleDrawerBeforeClose"
  >
    <template #title>
      <span class="text-base font-medium">
        {{ $t('form-manager.ai.formChatPanelTitle') }}
      </span>
    </template>

    <template #header-extra>
      <div class="ml-auto flex min-w-0 items-center gap-2">
        <ElButton
          type="primary"
          size="small"
          :icon="Sparkles"
          :disabled="!previewFormConf.items.length"
          @click="handleApplyToDesigner"
        >
          {{ $t('form-manager.ai.applyToDesigner') }}
        </ElButton>
      </div>
    </template>

    <div class="ai-form-layout bg-background-deep flex h-full min-h-0 overflow-hidden">
      <div
        class="bg-background m-3 flex min-h-0 w-[480px] shrink-0 flex-col overflow-hidden rounded-lg"
      >
        <ChatBox
          class="ai-form-chat h-full min-h-0"
          v-model:thinking-mode="thinkingMode"
          v-model:model-id="modelId"
          :messages="chatMessages"
          :loading="generatingFormUIChat || autoInitRunning"
          :assistant-name="$t('form-manager.ai.assistantName')"
          :placeholder="$t('form-manager.ai.formChatInputPlaceholder')"
          :welcome-config="chatWelcomeConfig"
          :show-clear-button="false"
          :show-reasoning-steps="thinkingMode"
          :enable-thinking-toggle="true"
          :thinking-mode-tip="$t('form-manager.ai.thinkingModeTip')"
          :enable-model-select="true"
          :model-options="modelOptions"
          :loading-models="loadingModels"
          :model-select-placeholder="$t('form-manager.ai.selectModel')"
          :enable-voice="false"
          :enable-attachment="false"
          :enable-image="false"
          :enable-feedback="false"
          :enable-regenerate="false"
          @send="handleChatSend"
          @stop="handleStopGeneration"
        />
      </div>

      <div class="my-3 mr-3 min-h-0 min-w-0 flex-1 overflow-hidden">
        <FormAIFormDesignerPreview
          v-if="visible"
          :preview-context="previewContext"
          :form-code="formCode"
          :form-name="formName"
          :form-db-config="formDbConfig"
        />
      </div>
    </div>
  </ZqDrawer>
</template>

<style scoped>
.ai-form-drawer :deep(.el-drawer),
.ai-form-drawer :deep(.el-drawer__header),
.ai-form-drawer :deep(.el-drawer__body),
.ai-form-drawer :deep(.zq-drawer-body),
.ai-form-drawer :deep(.el-scrollbar),
.ai-form-drawer :deep(.el-scrollbar__wrap),
.ai-form-drawer :deep(.el-scrollbar__view) {
  background-color: var(--el-bg-color-page);
}

.ai-form-drawer :deep(.el-drawer__header) {
  padding: 12px 16px;
  border-bottom: none;
  margin-bottom: 0;
}

.ai-form-drawer :deep(.el-drawer__body) {
  padding: 0;
  overflow: hidden;
}

.ai-form-chat :deep(.chatbox) {
  border-radius: 0;
  background: transparent;
}

.ai-form-chat :deep(.chat-message:not(.is-user)) {
  max-width: 100%;
}

.ai-form-chat :deep(.chat-message:not(.is-user) .chat-content) {
  max-width: 100%;
}

.ai-form-chat :deep(.chat-message:not(.is-user) .chat-bubble) {
  width: 100%;
  max-width: 100%;
}
</style>
