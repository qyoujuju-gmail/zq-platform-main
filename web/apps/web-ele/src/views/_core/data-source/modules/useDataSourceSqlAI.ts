import type {
  AIChatMessage,
  DataSourceSqlStreamEvent,
  TableFieldInfo,
  TableRelation,
} from '#/api/core/data-source';

import { ref } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { aiGenerateSqlStreamApi } from '#/api/core/data-source';

export interface DataSourceSqlAIResult {
  intent?: 'chat' | 'code';
  thought: string;
  reasoning?: string;
  sql: string;
  params: Array<Record<string, unknown>>;
  edit_mode?: 'replace' | 'write' | null;
  replacements?: Array<{ old_string: string; new_string: string }>;
}

export function isDataSourceSqlAIAbortError(error: unknown): boolean {
  return error instanceof Error && error.name === 'AbortError';
}

function createAbortError() {
  return Object.assign(new Error('Aborted'), { name: 'AbortError' });
}

export function useDataSourceSqlAI() {
  const generating = ref(false);
  let cancelStream: (() => void) | null = null;

  function stopGeneration() {
    cancelStream?.();
    cancelStream = null;
    generating.value = false;
  }

  async function generateSqlChat(params: {
    userDescription: string;
    modelId: string;
    dbConnection: string;
    database?: string;
    schemaName?: string;
    selectedTables?: string[];
    tableFields?: Record<string, TableFieldInfo[]>;
    tableRelations?: TableRelation[];
    includeTableRelations?: boolean;
    conversationHistory?: AIChatMessage[];
    currentSql?: string;
    sqlType?: 'execute' | 'query';
    enableThinking?: boolean;
    onThought?: (content: string) => void;
    onContent?: (content: string) => void;
    showErrorToast?: boolean;
  }): Promise<DataSourceSqlAIResult> {
    stopGeneration();
    generating.value = true;
    let aborted = false;

    try {
      const result = await new Promise<DataSourceSqlAIResult>((resolve, reject) => {
        let settled = false;
        const settleResolve = (value: DataSourceSqlAIResult) => {
          if (settled || aborted) return;
          settled = true;
          resolve(value);
        };
        const settleReject = (error: Error) => {
          if (settled || aborted) return;
          settled = true;
          reject(error);
        };

        const cancel = aiGenerateSqlStreamApi(
          {
            user_question: params.userDescription,
            model_id: params.modelId,
            db_connection: params.dbConnection,
            database: params.database || '',
            schema_name: params.schemaName || '',
            selected_tables: params.selectedTables || [],
            table_fields: params.tableFields || {},
            table_relations: params.tableRelations || [],
            include_table_relations: params.includeTableRelations !== false,
            conversation_history: params.conversationHistory || [],
            current_sql: params.currentSql || '',
            enable_thinking: params.enableThinking === true,
            sql_type: params.sqlType || 'query',
          },
          {
            onData: (event: DataSourceSqlStreamEvent) => {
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
                      : event.intent === 'code' || !!event.sql?.trim()
                        ? 'code'
                        : 'chat',
                  thought: event.thought || '',
                  reasoning: event.reasoning || '',
                  sql: event.sql || '',
                  params: (event.params || []) as Array<Record<string, unknown>>,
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
                new Error($t('data-source.sqlScriptAI.generateFailed')),
              );
            },
            onError: (error) => {
              if (aborted) return;
              settleReject(error);
            },
          },
        );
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
      if (isDataSourceSqlAIAbortError(error)) {
        throw error;
      }
      if (params.showErrorToast !== false) {
        ElMessage.error(
          error instanceof Error
            ? error.message
            : $t('data-source.sqlScriptAI.generateFailed'),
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
    generateSqlChat,
    stopGeneration,
  };
}
