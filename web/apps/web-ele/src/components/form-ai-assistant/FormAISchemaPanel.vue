<script lang="ts" setup>
import type {
  AIChatAttachment,
  AIChatMessage,
  AIFormTableConfig,
  AISchemaSnapshot,
} from '#/api/online-dev/form-manager';
import type { ChatMessage } from '#/components/ChatBox/index';
import type { Attachment, ReasoningStep } from '#/components/ChatBox/types';

import { computed, nextTick, ref, watch } from 'vue';

import { Plus, Sparkles } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElInput,
  ElMessage,
  ElMessageBox,
  ElOption,
  ElSelect,
} from 'element-plus';

import {
  createSchemaApi,
  executeDDLApi,
  getSchemasApi,
} from '#/api/core/database-manager';
import { ChatBox } from '#/components/ChatBox';
import { ZqDrawer } from '#/components/zq-drawer';
import { useChatModelOptions } from '#/composables/useChatModelOptions';
import DbConnectionSelect from '#/views/ai-platform/workflow/editor/components/DbConnectionSelect.vue';
import { hasSchemaLayer } from '#/views/_core/database-manager/utils/db-type-capabilities';

import { useFormAI } from './composables/useFormAI';
import {
  getStreamedThoughtContent,
  resolveReasoningStepsContent,
  resolveSummaryThought,
} from './utils/reasoningHelpers';
import SchemaPreviewTable from './SchemaPreviewTable.vue';

const props = defineProps<{
  modelValue: boolean;
  formType?: 'normal' | 'workflow';
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  created: [tableConfigs: AIFormTableConfig[]];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

function resetPanelState() {
  chatMessages.value = [];
  previewTables.value = [];
  schemaSnapshot.value = null;
}

function hasSessionContent() {
  return (
    previewTables.value.length > 0 ||
    chatMessages.value.some((message) => message.role === 'user')
  );
}

async function confirmClosePanel() {
  if (!hasSessionContent()) {
    resetPanelState();
    return true;
  }

  try {
    await ElMessageBox.confirm(
      $t('form-manager.ai.closeConfirmMessage'),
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

const { generating, creating, generateSchema, createTables, stopSchemaGeneration, isFormAIAbortError } =
  useFormAI();

const chatMessages = ref<ChatMessage[]>([]);
const pendingAssistantId = ref<string | null>(null);

const chatWelcomeConfig = computed(() => ({
  title: $t('form-manager.ai.assistantName'),
  description: $t('form-manager.ai.chatWelcome'),
}));

const dbConnection = ref('');
const dbType = ref('postgresql');
const database = ref('');
const schemaName = ref('');
const { modelId, modelOptions, loadingModels, loadModels } = useChatModelOptions();
const thinkingMode = ref(false);
const previewTables = ref<AIFormTableConfig[]>([]);
const schemaSnapshot = ref<AISchemaSnapshot | null>(null);

const schemaOptions = ref<string[]>([]);
const loadingSchemas = ref(false);

const hasPreview = computed(() => previewTables.value.length > 0);

const showDatabaseField = computed(() => {
  if (!dbConnection.value) {
    return false;
  }
  const normalized = (dbType.value || '').toLowerCase();
  return normalized === 'mysql' || normalized === 'mariadb';
});

const showSchemaField = computed(
  () => !!dbConnection.value && hasSchemaLayer(dbType.value),
);

function isBusinessField(name: string, foreignKey?: string) {
  return (
    name !== 'id' &&
    name !== foreignKey &&
    !name.startsWith('sys_') &&
    name !== 'is_deleted' &&
    name !== 'sort'
  );
}

function buildSnapshotFromPreview(
  tables: AIFormTableConfig[],
): AISchemaSnapshot | null {
  if (!tables.length) {
    return null;
  }

  const main = tables.find((table) => table.type === 'main') || tables[0]!;
  const subs = tables.filter((table) => table.type === 'sub');

  return {
    main_table: {
      table_name: main.tableName,
      alias: main.alias,
      fields: main.fields
        .filter((field) => isBusinessField(field.name))
        .map((field) => ({ ...field })),
    },
    sub_tables: subs.map((sub) => ({
      table_name: sub.tableName,
      alias: sub.alias,
      foreign_key: sub.foreignKey,
      relation_type: sub.relationType,
      fields: sub.fields
        .filter((field) => isBusinessField(field.name, sub.foreignKey))
        .map((field) => ({ ...field })),
    })),
  };
}

function mergeConnectionMeta(tables: AIFormTableConfig[]): AIFormTableConfig[] {
  return tables.map((table) => ({
    ...table,
    meta: {
      ...table.meta,
      dbName: dbConnection.value,
      dbType: dbType.value,
      database: database.value || table.meta?.database || '',
      schema: schemaName.value || table.meta?.schema || '',
    },
  }));
}

function buildConversationHistory(): AIChatMessage[] {
  return chatMessages.value
    .filter((message) => message.role === 'user' || message.role === 'assistant')
    .map((message) => ({
      role: message.role as 'assistant' | 'user',
      content: message.content,
    }));
}

async function loadModelsWithToast() {
  try {
    await loadModels();
  } catch (error) {
    console.error('Failed to load models:', error);
    ElMessage.error($t('form-manager.ai.loadModelsFailed'));
  }
}

async function loadSchemaOptions(preferred?: string) {
  if (!showSchemaField.value || !dbConnection.value) {
    schemaOptions.value = [];
    return;
  }

  loadingSchemas.value = true;
  try {
    const schemas = await getSchemasApi(
      dbConnection.value,
      database.value || undefined,
    );
    schemaOptions.value = schemas.map((item) => item.name);

    if (preferred && schemaOptions.value.includes(preferred)) {
      schemaName.value = preferred;
    }
  } catch (error) {
    console.error('Failed to load schemas:', error);
    schemaOptions.value = [];
  } finally {
    loadingSchemas.value = false;
  }
}

function handleConnectionChange(payload: {
  database?: string;
  dbName: string;
  dbType: string;
}) {
  dbConnection.value = payload.dbName;
  dbType.value = payload.dbType;
  database.value = payload.database || '';
  schemaName.value = '';
  if (payload.dbName) {
    loadSchemaOptions();
  } else {
    schemaOptions.value = [];
  }
}

async function handleCreateSchema() {
  try {
    const { value } = await ElMessageBox.prompt(
      $t('form-manager.dataSource.inputSchemaName'),
      $t('form-manager.dataSource.createSchema'),
      {
        confirmButtonText: $t('common.confirm'),
        cancelButtonText: $t('common.cancel'),
        inputPattern: /^[a-z_]\w*$/i,
        inputErrorMessage: $t('form-manager.dataSource.schemaNameRule'),
      },
    );

    const name = value.trim();
    if (!name) {
      return;
    }

    const normalizedDbType = (() => {
      const raw = (dbType.value || '').toLowerCase().trim();
      if (
        raw === 'mssql' ||
        raw === 'sql server' ||
        raw === 'azure_sql' ||
        raw === 'azuresql' ||
        raw === 'azure sql'
      ) {
        return 'sqlserver';
      }
      if (raw === 'postgres' || raw === 'psql') {
        return 'postgresql';
      }
      return raw;
    })();

    if (normalizedDbType === 'dameng') {
      const result = await createSchemaApi(dbConnection.value, {
        name,
        database: database.value || undefined,
      });
      if (!result.success) {
        ElMessage.error(
          result.message || $t('form-manager.dataSource.schemaCreateFailed'),
        );
        return;
      }
    } else {
      let sql = '';
      if (normalizedDbType === 'postgresql') {
        sql = `CREATE SCHEMA "${name}";`;
      } else if (normalizedDbType === 'sqlserver') {
        sql = `CREATE SCHEMA [${name}];`;
      } else {
        ElMessage.warning($t('form-manager.dataSource.schemaCreateFailed'));
        return;
      }

      const result = await executeDDLApi(dbConnection.value, {
        sql,
        database: database.value || undefined,
        schema_name: undefined,
      });
      if (!result.success) {
        ElMessage.error(
          result.message || $t('form-manager.dataSource.schemaCreateFailed'),
        );
        return;
      }
    }

    ElMessage.success(
      $t('form-manager.dataSource.schemaCreateSuccess', { name }),
    );
    await loadSchemaOptions(name);
    schemaName.value = name;
  } catch {
    // 用户取消
  }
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

function buildAssistantContent(
  thought: string,
  tables: AIFormTableConfig[],
  intent: 'chat' | 'design' = 'design',
) {
  if (intent === 'chat') {
    return thought;
  }
  const tableNames = tables
    .map((table) => table.alias || table.tableName)
    .filter(Boolean)
    .join('、');
  if (thought) {
    return tableNames ? `${thought}\n\n${tableNames}` : thought;
  }
  return tableNames || $t('form-manager.ai.schemaUpdated');
}

function normalizeAttachments(attachments?: Attachment[]): Attachment[] {
  if (!attachments?.length) {
    return [];
  }
  return attachments.filter(
    (att) =>
      att.status === 'success' ||
      (!att.status && att.file_id && !String(att.file_id).startsWith('temp-')),
  );
}

function toApiAttachments(attachments: Attachment[]): AIChatAttachment[] {
  return attachments
    .map((att) => ({
      file_id: String(att.file_id || att.id || ''),
      type: att.type,
    }))
    .filter((att) => att.file_id);
}

function toMessageAttachments(attachments: Attachment[]) {
  return attachments.map((att) => ({
    id: String(att.file_id || att.id || ''),
    file_id: String(att.file_id || att.id || ''),
    type: att.type,
    name: att.name,
    url: att.url,
    thumbnail: att.thumbnail,
    size: att.size,
    status: 'success' as const,
  }));
}

function buildUserMessageContent(text: string, attachments: Attachment[]) {
  if (text) {
    return text;
  }
  if (attachments.length === 1) {
    return attachments[0]?.name || $t('form-manager.ai.attachmentOnlyMessage');
  }
  if (attachments.length > 1) {
    return $t('form-manager.ai.multipleAttachmentsMessage', {
      count: attachments.length,
    });
  }
  return '';
}

function handleStopGeneration() {
  if (!pendingAssistantId.value) {
    stopSchemaGeneration();
    return;
  }
  stopSchemaGeneration();
  updateAssistantMessage(pendingAssistantId.value, {
    content: $t('form-manager.ai.generationStopped'),
    status: 'completed',
    reasoning_steps: undefined,
  });
  pendingAssistantId.value = null;
}

async function handleChatSend(content: string, attachments?: Attachment[]) {
  const text = content.trim();
  const readyAttachments = normalizeAttachments(attachments);
  if (!text && !readyAttachments.length) {
    ElMessage.warning($t('form-manager.ai.userDescriptionRequired'));
    return;
  }
  if (!modelId.value) {
    ElMessage.warning($t('form-manager.ai.selectModel'));
    return;
  }
  if (!dbConnection.value) {
    ElMessage.warning($t('form-manager.ai.selectDbConnection'));
    return;
  }
  if (showSchemaField.value && !schemaName.value) {
    ElMessage.warning($t('form-manager.ai.selectSchema'));
    return;
  }

  const currentSchema =
    buildSnapshotFromPreview(previewTables.value) || schemaSnapshot.value;

  const history = buildConversationHistory();

  chatMessages.value.push({
    id: `user-${Date.now()}`,
    role: 'user',
    content: buildUserMessageContent(text, readyAttachments),
    attachments: readyAttachments.length
      ? toMessageAttachments(readyAttachments)
      : undefined,
    status: 'completed',
  });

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
    const result = await generateSchema({
      userDescription: text,
      dbConnection: dbConnection.value,
      database: database.value,
      schemaName: schemaName.value,
      modelId: modelId.value,
      formType: props.formType,
      conversationHistory: history,
      currentSchema,
      attachments: toApiAttachments(readyAttachments),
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
      previewTables.value = mergeConnectionMeta(result.table_configs || []);
      schemaSnapshot.value = result.schema_snapshot || null;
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
      content: buildAssistantContent(
        thoughtContent || result.thought,
        previewTables.value,
        result.intent || 'design',
      ),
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
    chatMessages.value.pop();
  } finally {
    pendingAssistantId.value = null;
  }
}

async function handleCreateTables() {
  if (!previewTables.value.length) {
    return;
  }
  if (!dbConnection.value) {
    ElMessage.warning($t('form-manager.ai.selectDbConnection'));
    return;
  }
  if (showSchemaField.value && !schemaName.value) {
    ElMessage.warning($t('form-manager.ai.selectSchema'));
    return;
  }

  const tablesToCreate = mergeConnectionMeta(previewTables.value);

  await createTables({
    tableConfigs: tablesToCreate,
    dbConnection: dbConnection.value,
    database: database.value,
    schemaName: schemaName.value,
    ifExists: 'error',
    showSuccess: true,
  });

  emit('created', tablesToCreate);
  closePanelWithoutConfirm();
}

watch(visible, (val) => {
  if (val) {
    loadModelsWithToast();
    if (dbConnection.value) {
      loadSchemaOptions();
    }
  }
});
</script>

<template>
  <ZqDrawer
    v-model="visible"
    class="ai-schema-drawer"
    default-fullscreen
    :show-footer="false"
    :show-fullscreen-button="false"
    :body-padding="false"
    :before-close="handleDrawerBeforeClose"
  >
    <template #title>
      <span class="text-base font-medium">
        {{ $t('form-manager.ai.schemaPanelTitle') }}
      </span>
    </template>

    <template #header-extra>
      <div class="ml-auto flex min-w-0 items-end gap-2">
        <div class="w-[148px] shrink-0">
          <!-- <label class="text-muted-foreground mb-1 block text-xs">
            {{ $t('ai-platform.workflow.editor.dbConnection.connectionLabel') }}
          </label> -->
          <DbConnectionSelect
            inline
            allow-empty
            size="small"
            :model-value="dbConnection"
            :placeholder="$t('form-manager.ai.selectDbConnection')"
            @update:model-value="(v) => (dbConnection = v)"
            @change="handleConnectionChange"
          />
        </div>

        <div v-if="showSchemaField" class="w-[132px] shrink-0">
          <!-- <label class="text-muted-foreground mb-1 block text-xs">
            {{ $t('form-manager.dataSource.schemaName') }}
          </label> -->
          <div class="flex gap-1">
            <ElSelect
              v-model="schemaName"
              class="min-w-0 flex-1"
              size="small"
              filterable
              :loading="loadingSchemas"
              :placeholder="$t('form-manager.dataSource.schemaNamePlaceholder')"
            >
              <ElOption
                v-for="item in schemaOptions"
                :key="item"
                :label="item"
                :value="item"
              />
            </ElSelect>
            <ElButton size="small" :icon="Plus" @click="handleCreateSchema" />
          </div>
        </div>

        <div v-else-if="showDatabaseField" class="w-[132px] shrink-0">
          <!-- <label class="text-muted-foreground mb-1 block text-xs">
            {{ $t('form-manager.dataSource.databaseName') }}
          </label> -->
          <ElInput
            v-model="database"
            size="small"
            :placeholder="$t('form-manager.dataSource.databaseNamePlaceholder')"
          />
        </div>
      </div>
    </template>

    <div class="ai-schema-layout bg-background-deep flex h-full min-h-0 overflow-hidden">
      <!-- 左侧：对话 -->
      <div
        class="bg-background m-3 flex min-h-0 w-[480px] shrink-0 flex-col overflow-hidden rounded-lg"
      >
        <ChatBox
          class="ai-schema-chat h-full min-h-0"
          v-model:thinking-mode="thinkingMode"
          v-model:model-id="modelId"
          :messages="chatMessages"
          :loading="generating"
          :assistant-name="$t('form-manager.ai.assistantName')"
          :placeholder="$t('form-manager.ai.chatInputPlaceholder')"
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
          :enable-attachment="true"
          :enable-image="true"
          :allow-attachment-only="true"
          :enable-feedback="false"
          :enable-regenerate="false"
          @send="handleChatSend"
          @stop="handleStopGeneration"
        />
      </div>

      <!-- 右侧：表结构预览 -->
      <div class="bg-background my-3 mr-3 rounded-lg flex min-w-0 flex-1 flex-col">
        <div class="border-border flex items-center justify-between border-b px-4 py-3">
          <div>
            <div class="text-sm font-medium">
              {{ $t('form-manager.ai.schemaPreview') }}
            </div>
            <div class="text-muted-foreground mt-0.5 text-xs">
              {{ $t('form-manager.ai.schemaPreviewTip') }}
            </div>
          </div>
          <ElButton
            type="primary"
            :icon="Sparkles"
            :loading="creating"
            :disabled="!hasPreview"
            @click="handleCreateTables"
          >
            {{ $t('form-manager.ai.createTables') }}
          </ElButton>
        </div>

        <div class="flex-1 overflow-y-auto p-4">
          <SchemaPreviewTable
            v-if="hasPreview"
            v-model="previewTables"
            :db-type="dbType"
          />
          <ElEmpty
            v-else
            :description="$t('form-manager.ai.chatEmptyPreview')"
            class="mt-16"
          />
        </div>
      </div>
    </div>
  </ZqDrawer>
</template>

<style scoped>
.ai-schema-drawer :deep(.el-drawer),
.ai-schema-drawer :deep(.el-drawer__header),
.ai-schema-drawer :deep(.el-drawer__body),
.ai-schema-drawer :deep(.zq-drawer-body),
.ai-schema-drawer :deep(.el-scrollbar),
.ai-schema-drawer :deep(.el-scrollbar__wrap),
.ai-schema-drawer :deep(.el-scrollbar__view) {
  @apply bg-background-deep;
}

.ai-schema-drawer :deep(.el-drawer__header) {
  padding: 12px 16px;
  border-bottom: none;
  margin-bottom: 0;
}

.ai-schema-drawer :deep(.el-drawer__body) {
  padding: 0;
  overflow: hidden;
}

.ai-schema-chat :deep(.chatbox) {
  border-radius: 0;
  background: transparent;
}

.ai-schema-chat :deep(.chat-message:not(.is-user)) {
  max-width: 100%;
}

.ai-schema-chat :deep(.chat-message:not(.is-user) .chat-content) {
  max-width: 100%;
}

.ai-schema-chat :deep(.chat-message:not(.is-user) .chat-bubble) {
  width: 100%;
  max-width: 100%;
}
</style>
