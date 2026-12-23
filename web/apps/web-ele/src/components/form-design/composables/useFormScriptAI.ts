import type {
  AIChatMessage,
  AIFormTableConfig,
  FormAIFormFieldInfo,
  FormAIGenerateFormScriptResult,
  FormAIFormScriptStreamEvent,
} from '#/api/online-dev/form-manager';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { aiGenerateFormScriptStreamApi } from '#/api/online-dev/form-manager';
import type { JsScriptAIContext, JsScriptScenario } from '../utils/jsScriptScenario';

export function isFormScriptAIAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}

function createAbortError() {
  return Object.assign(new Error('Aborted'), { name: 'AbortError' });
}

export function useFormScriptAI() {
  const generating = ref(false);
  let cancelStream: (() => void) | null = null;

  function stopGeneration() {
    cancelStream?.();
    cancelStream = null;
    generating.value = false;
  }

  async function generateScriptChat(params: {
    scriptScenario: JsScriptScenario;
    userDescription: string;
    modelId: string;
    conversationHistory?: AIChatMessage[];
    currentScript?: string;
    formFields?: FormAIFormFieldInfo[];
    tableConfigs?: AIFormTableConfig[];
    context?: JsScriptAIContext;
    enableThinking?: boolean;
    onThought?: (content: string) => void;
    onContent?: (content: string) => void;
    showErrorToast?: boolean;
  }): Promise<FormAIGenerateFormScriptResult> {
    stopGeneration();
    generating.value = true;
    let aborted = false;

    const ctx = params.context || {};

    try {
      const result = await new Promise<FormAIGenerateFormScriptResult>(
        (resolve, reject) => {
          const cancel = aiGenerateFormScriptStreamApi(
            {
              script_scenario: params.scriptScenario,
              user_description: params.userDescription,
              model_id: params.modelId,
              conversation_history: params.conversationHistory || [],
              current_script: params.currentScript || '',
              form_fields: params.formFields || [],
              table_configs: params.tableConfigs || [],
              context: {
                current_field: ctx.currentField,
                lifecycle_event: ctx.lifecycleEvent,
                script_field: ctx.scriptField,
                button_script_mode: ctx.buttonScriptMode,
                button_event: ctx.buttonEvent,
                form_name: ctx.formName,
                form_code: ctx.formCode,
                block_label: ctx.blockLabel,
                button_label: ctx.buttonLabel,
                page_widgets: ctx.pageWidgets,
              },
              enable_thinking: params.enableThinking === true,
            },
            {
              onData: (event: FormAIFormScriptStreamEvent) => {
                if (aborted) return;
                if (event.type === 'thought' && event.content) {
                  params.onThought?.(event.content);
                }
                if (event.type === 'content' && event.content) {
                  params.onContent?.(event.content);
                }
                if (event.type === 'complete') {
                  const hasCodePayload = !!(
                    event.script_code?.trim() ||
                    event.script_document?.trim()
                  );
                  resolve({
                    intent:
                      event.intent === 'chat'
                        ? 'chat'
                        : event.intent === 'code' || hasCodePayload
                          ? 'code'
                          : 'chat',
                    thought: event.thought || '',
                    reasoning: event.reasoning || '',
                    script_code: event.script_code || '',
                    script_document: event.script_document || '',
                    edit_mode: event.edit_mode ?? null,
                    replacements: event.replacements || [],
                  });
                }
                if (event.type === 'error') {
                  reject(new Error(event.message || '生成失败'));
                }
              },
              onError: (error) => {
                if (aborted) return;
                reject(error);
              },
            },
          );
          cancelStream = () => {
            aborted = true;
            cancel();
            cancelStream = null;
            reject(createAbortError());
          };
        },
      );
      return result;
    } catch (error: unknown) {
      if (isFormScriptAIAbortError(error)) {
        throw error;
      }
      if (params.showErrorToast !== false) {
        ElMessage.error(
          error instanceof Error
            ? error.message
            : $t('form-design.jsScriptAI.generateFailed'),
        );
      }
      throw error;
    } finally {
      cancelStream = null;
      generating.value = false;
    }
  }

  return {
    generating,
    generateScriptChat,
    stopGeneration,
  };
}
