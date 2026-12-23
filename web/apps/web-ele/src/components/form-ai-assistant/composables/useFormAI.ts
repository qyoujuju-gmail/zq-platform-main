import type {
  AIChatAttachment,
  AIChatMessage,
  AIFormTableConfig,
  AIFormUISnapshot,
  AISchemaSnapshot,
  FormAIGenerateFormUIChatResult,
  FormAIGenerateSchemaResult,
  FormAIFormUIChatStreamEvent,
  FormAISchemaStreamEvent,
} from '#/api/online-dev/form-manager';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import {
  aiCreateTablesApi,
  aiGenerateFormUIApi,
  aiGenerateFormUIChatStreamApi,
  aiGenerateSchemaStreamApi,
} from '#/api/online-dev/form-manager';

export function isFormAIAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}

function createAbortError() {
  return Object.assign(new Error('Aborted'), { name: 'AbortError' });
}

export function useFormAI() {
  const generating = ref(false);
  const creating = ref(false);
  const generatingFormUI = ref(false);
  const generatingFormUIChat = ref(false);

  let cancelSchemaStream: (() => void) | null = null;
  let cancelFormUIChatStream: (() => void) | null = null;

  function stopSchemaGeneration() {
    cancelSchemaStream?.();
    cancelSchemaStream = null;
    generating.value = false;
  }

  function stopFormUIChatGeneration() {
    cancelFormUIChatStream?.();
    cancelFormUIChatStream = null;
    generatingFormUIChat.value = false;
  }

  function stopGeneration() {
    stopSchemaGeneration();
    stopFormUIChatGeneration();
  }

  async function generateSchema(params: {
    userDescription: string;
    dbConnection: string;
    database?: string;
    schemaName?: string;
    modelId: string;
    formType?: 'normal' | 'workflow';
    conversationHistory?: AIChatMessage[];
    currentSchema?: AISchemaSnapshot | null;
    attachments?: AIChatAttachment[];
    showSuccess?: boolean;
    onThought?: (content: string) => void;
    enableThinking?: boolean;
  }): Promise<FormAIGenerateSchemaResult> {
    stopSchemaGeneration();
    generating.value = true;
    let aborted = false;
    try {
      const result = await new Promise<FormAIGenerateSchemaResult>(
        (resolve, reject) => {
          const cancel = aiGenerateSchemaStreamApi(
            {
              user_description: params.userDescription,
              db_connection: params.dbConnection,
              database: params.database || '',
              schema_name: params.schemaName || '',
              model_id: params.modelId,
              form_type: params.formType || 'normal',
              conversation_history: params.conversationHistory || [],
              current_schema: params.currentSchema || null,
              attachments: params.attachments || [],
              enable_thinking: params.enableThinking === true,
            },
            {
              onData: (event: FormAISchemaStreamEvent) => {
                if (aborted) {
                  return;
                }
                if (event.type === 'thought' && event.content) {
                  params.onThought?.(event.content);
                }
                if (event.type === 'complete') {
                  resolve({
                    intent: event.intent || 'design',
                    thought: event.thought || '',
                    reasoning: event.reasoning || '',
                    table_configs: event.table_configs || [],
                    form_type: event.form_type || 'normal',
                    schema_snapshot: event.schema_snapshot || null,
                  });
                }
                if (event.type === 'error') {
                  reject(new Error(event.message || '生成失败'));
                }
              },
              onError: (error) => {
                if (aborted) {
                  return;
                }
                reject(error);
              },
            },
          );
          cancelSchemaStream = () => {
            aborted = true;
            cancel();
            cancelSchemaStream = null;
            reject(createAbortError());
          };
        },
      );
      if (params.showSuccess !== false && result.intent !== 'chat') {
        ElMessage.success($t('form-manager.ai.schemaGenerateSuccess'));
      }
      return result;
    } catch (error: unknown) {
      if (isFormAIAbortError(error)) {
        throw error;
      }
      ElMessage.error(
        error instanceof Error
          ? error.message
          : $t('form-manager.ai.schemaGenerateFailed'),
      );
      throw error;
    } finally {
      cancelSchemaStream = null;
      generating.value = false;
    }
  }

  async function createTables(params: {
    tableConfigs: AIFormTableConfig[];
    dbConnection?: string;
    database?: string;
    schemaName?: string;
    ifExists?: 'skip' | 'error' | 'replace';
    showSuccess?: boolean;
  }) {
    creating.value = true;
    try {
      const result = await aiCreateTablesApi({
        table_configs: params.tableConfigs,
        db_connection: params.dbConnection,
        database: params.database || '',
        schema_name: params.schemaName || '',
        if_exists: params.ifExists || 'error',
        create_schema_if_not_exists: true,
      });
      if (params.showSuccess !== false) {
        ElMessage.success($t('form-manager.ai.createTablesSuccess'));
      }
      return result;
    } catch (error: any) {
      ElMessage.error(error?.message || $t('form-manager.ai.createTablesFailed'));
      throw error;
    } finally {
      creating.value = false;
    }
  }

  async function generateFormUI(params: {
    tableConfigs: AIFormTableConfig[];
    formName?: string;
    formCode?: string;
  }) {
    generatingFormUI.value = true;
    try {
      const result = await aiGenerateFormUIApi({
        table_configs: params.tableConfigs,
        form_name: params.formName,
        form_code: params.formCode,
      });
      ElMessage.success($t('form-manager.ai.formUIGenerateSuccess'));
      return result;
    } catch (error: any) {
      ElMessage.error(
        error?.message || $t('form-manager.ai.formUIGenerateFailed'),
      );
      throw error;
    } finally {
      generatingFormUI.value = false;
    }
  }

  async function generateFormUIChat(params: {
    userDescription: string;
    modelId: string;
    tableConfigs: AIFormTableConfig[];
    formName?: string;
    formCode?: string;
    conversationHistory?: AIChatMessage[];
    currentFormUi?: AIFormUISnapshot | null;
    initial?: boolean;
    showSuccess?: boolean;
    onThought?: (content: string) => void;
    enableThinking?: boolean;
  }): Promise<FormAIGenerateFormUIChatResult> {
    stopFormUIChatGeneration();
    generatingFormUIChat.value = true;
    let aborted = false;
    try {
      const result = await new Promise<FormAIGenerateFormUIChatResult>(
        (resolve, reject) => {
          const cancel = aiGenerateFormUIChatStreamApi(
            {
              user_description: params.userDescription,
              model_id: params.modelId,
              table_configs: params.tableConfigs,
              form_name: params.formName,
              form_code: params.formCode,
              conversation_history: params.conversationHistory || [],
              current_form_ui: params.currentFormUi || null,
              initial: params.initial || false,
              enable_thinking: params.enableThinking === true,
            },
            {
              onData: (event: FormAIFormUIChatStreamEvent) => {
                if (aborted) {
                  return;
                }
                if (event.type === 'thought' && event.content) {
                  params.onThought?.(event.content);
                }
                if (event.type === 'complete') {
                  resolve({
                    intent: event.intent || 'design',
                    thought: event.thought || '',
                    reasoning: event.reasoning || '',
                    layout: event.layout || {},
                    items: event.items || [],
                    form_ui_design: event.form_ui_design || {},
                  });
                }
                if (event.type === 'error') {
                  reject(new Error(event.message || '生成失败'));
                }
              },
              onError: (error) => {
                if (aborted) {
                  return;
                }
                reject(error);
              },
            },
          );
          cancelFormUIChatStream = () => {
            aborted = true;
            cancel();
            cancelFormUIChatStream = null;
            reject(createAbortError());
          };
        },
      );
      if (params.showSuccess !== false && result.intent !== 'chat') {
        ElMessage.success($t('form-manager.ai.formUIGenerateSuccess'));
      }
      return result;
    } catch (error: unknown) {
      if (isFormAIAbortError(error)) {
        throw error;
      }
      ElMessage.error(
        error instanceof Error
          ? error.message
          : $t('form-manager.ai.formUIGenerateFailed'),
      );
      throw error;
    } finally {
      cancelFormUIChatStream = null;
      generatingFormUIChat.value = false;
    }
  }

  return {
    generating,
    creating,
    generatingFormUI,
    generatingFormUIChat,
    generateSchema,
    createTables,
    generateFormUI,
    generateFormUIChat,
    stopGeneration,
    stopSchemaGeneration,
    stopFormUIChatGeneration,
    isFormAIAbortError,
  };
}
