import type { WorkflowCodeAIResult } from '#/api/ai-platform/ai-platform';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  workflowCodeAIStreamApi,
  type WorkflowCodeAIRequest,
  type WorkflowCodeAIStreamEvent,
} from '#/api/ai-platform/ai-platform';

export function isWorkflowCodeAIAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}

function createAbortError() {
  return Object.assign(new Error('Aborted'), { name: 'AbortError' });
}

export function useWorkflowCodeAI() {
  const generating = ref(false);
  let cancelStream: (() => void) | null = null;

  function stopGeneration() {
    cancelStream?.();
    cancelStream = null;
    generating.value = false;
  }

  async function generateCodeChat(params: {
    userDescription: string;
    modelId: string;
    currentCode?: string;
    inputs?: Array<{ variable: string; default_value?: string }>;
    outputVariable?: string;
    upstreamVariables?: Array<{ key: string; label?: string; node_label?: string }>;
    conversationHistory?: Array<{ role: 'assistant' | 'user'; content: string }>;
    enableThinking?: boolean;
    onThought?: (content: string) => void;
    onContent?: (content: string) => void;
    showErrorToast?: boolean;
  }): Promise<WorkflowCodeAIResult> {
    stopGeneration();
    generating.value = true;
    let aborted = false;

    const requestBody: WorkflowCodeAIRequest = {
      user_description: params.userDescription,
      model_id: params.modelId,
      current_code: params.currentCode || '',
      inputs: params.inputs || [],
      output_variable: params.outputVariable || 'result',
      upstream_variables: params.upstreamVariables || [],
      conversation_history: params.conversationHistory || [],
      enable_thinking: params.enableThinking === true,
    };

    try {
      const result = await new Promise<WorkflowCodeAIResult>((resolve, reject) => {
        let settled = false;
        const settleResolve = (value: WorkflowCodeAIResult) => {
          if (settled || aborted) return;
          settled = true;
          resolve(value);
        };
        const settleReject = (error: Error) => {
          if (settled || aborted) return;
          settled = true;
          reject(error);
        };

        const cancel = workflowCodeAIStreamApi(requestBody, {
          onData: (event: WorkflowCodeAIStreamEvent) => {
            if (aborted) return;
            if (event.type === 'thought' && event.content) {
              params.onThought?.(event.content);
            }
            if (event.type === 'content' && event.content) {
              params.onContent?.(event.content);
            }
            if (event.type === 'complete') {
              settleResolve({
                intent:
                  event.intent === 'chat'
                    ? 'chat'
                    : event.intent === 'code' || !!event.code?.trim()
                      ? 'code'
                      : 'chat',
                thought: event.thought || '',
                reasoning: event.reasoning || '',
                code: event.code || '',
                edit_mode: event.edit_mode ?? null,
                replacements: event.replacements || [],
              });
            }
            if (event.type === 'error') {
              settleReject(new Error(event.message || '生成失败'));
            }
          },
          onComplete: () => {
            if (aborted || settled) return;
            settleReject(
              new Error($t('ai-platform.workflow.panels.code.codeScriptAI.generateFailed')),
            );
          },
          onError: (error) => {
            if (aborted) return;
            settleReject(error);
          },
        });
        cancelStream = () => {
          aborted = true;
          settled = true;
          cancel();
          cancelStream = null;
          reject(createAbortError());
        };
      });
      return result;
    } catch (error: unknown) {
      if (isWorkflowCodeAIAbortError(error)) {
        throw error;
      }
      if (params.showErrorToast !== false) {
        ElMessage.error(
          error instanceof Error
            ? error.message
            : $t('ai-platform.workflow.panels.code.codeScriptAI.generateFailed'),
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
    generateCodeChat,
    stopGeneration,
  };
}
