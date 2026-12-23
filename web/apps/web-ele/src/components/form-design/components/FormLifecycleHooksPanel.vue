<script setup lang="ts">
import type {
  FormLifecycleActionType,
  FormLifecycleEvent,
  FormLifecycleHook,
  FormLifecycleMode,
} from '../store/formDesignStore';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { Delete, Plus, Rank } from '@element-plus/icons-vue';
import {
  ElButton,
  ElCheckbox,
  ElCheckboxGroup,
  ElCollapse,
  ElCollapseItem,
  ElFormItem,
  ElIcon,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
  ElTag,
} from 'element-plus';
import { storeToRefs } from 'pinia';
import draggable from 'vuedraggable';
import { v4 as uuidv4 } from 'uuid';

import {
  getWorkflowDetailApi,
  getWorkflowListApi,
  type WorkflowListItem,
} from '#/api/ai-platform/ai-platform';
import {
  getAllDataSourceApi,
  getDataSourceByCodeApi,
  type DataSourceSimple,
} from '#/api/core/data-source';
import { useAppContextStore } from '#/store/app-context';

import { CodeEditor } from '../../zq-form/code-editor';
import { useFormDesignStore } from '../store/formDesignStore';
import {
  collectScriptDialogFormFields,
  collectSimpleFormScriptFields,
} from '../utils/collectFormScriptFields';
import LifecycleScriptEditorDialog from './LifecycleScriptEditorDialog.vue';

const store = useFormDesignStore();
const { formConf } = storeToRefs(store);
const appContextStore = useAppContextStore();

const lifecycleHooks = computed({
  get: () => formConf.value.lifecycleHooks || [],
  set: (val: FormLifecycleHook[]) => {
    formConf.value.lifecycleHooks = val;
  },
});

const EVENT_OPTIONS: { label: string; value: FormLifecycleEvent }[] = [
  { label: $t('form-design.formLifecycle.event.beforeLoad'), value: 'beforeLoad' },
  {
    label: $t('form-design.formLifecycle.event.afterLoadSuccess'),
    value: 'afterLoadSuccess',
  },
  {
    label: $t('form-design.formLifecycle.event.afterLoadFail'),
    value: 'afterLoadFail',
  },
  { label: $t('form-design.formLifecycle.event.beforeSubmit'), value: 'beforeSubmit' },
  {
    label: $t('form-design.formLifecycle.event.afterSubmitSuccess'),
    value: 'afterSubmitSuccess',
  },
  {
    label: $t('form-design.formLifecycle.event.afterSubmitFail'),
    value: 'afterSubmitFail',
  },
];

const ACTION_OPTIONS: { label: string; value: FormLifecycleActionType }[] = [
  { label: $t('form-design.formLifecycle.action.script'), value: 'script' },
  { label: $t('form-design.formLifecycle.action.dataSource'), value: 'dataSource' },
  { label: $t('form-design.formLifecycle.action.redirect'), value: 'redirect' },
  { label: $t('form-design.formLifecycle.action.message'), value: 'message' },
  { label: $t('form-design.formLifecycle.action.workflow'), value: 'workflow' },
];

const MODE_OPTIONS: { label: string; value: FormLifecycleMode }[] = [
  { label: $t('form-design.formLifecycle.mode.add'), value: 'add' },
  { label: $t('form-design.formLifecycle.mode.edit'), value: 'edit' },
  { label: $t('form-design.formLifecycle.mode.view'), value: 'view' },
];

const MESSAGE_TYPE_OPTIONS = [
  { label: $t('form-design.formLifecycle.messageType.success'), value: 'success' },
  { label: $t('form-design.formLifecycle.messageType.warning'), value: 'warning' },
  { label: $t('form-design.formLifecycle.messageType.info'), value: 'info' },
  { label: $t('form-design.formLifecycle.messageType.error'), value: 'error' },
];

const WORKFLOW_TYPES = ['data_process', 'automation'] as const;

const dataSourceList = ref<DataSourceSimple[]>([]);
const loadingDataSource = ref(false);
const workflowList = ref<WorkflowListItem[]>([]);
const loadingWorkflowList = ref(false);

const scriptEditorRef = ref<InstanceType<typeof LifecycleScriptEditorDialog>>();
const editingHook = ref<FormLifecycleHook | null>(null);
const editingScriptField = ref<'callbackScript' | 'script'>('script');

const allFormFields = computed(() =>
  collectSimpleFormScriptFields(formConf.value?.items || []),
);

const scriptDialogFields = computed(() =>
  collectScriptDialogFormFields(formConf.value?.items || [], {
    mainFormGroupLabel: $t('form-design.attribute.mainForm'),
    currentRowGroupSuffix: $t('form-design.scriptEditor.currentRow'),
    rootGroupSuffix: $t('form-design.attribute.mainForm'),
  }),
);

function createDefaultHook(sort: number): FormLifecycleHook {
  return {
    id: uuidv4(),
    enabled: true,
    event: 'afterSubmitSuccess',
    modes: ['add', 'edit'],
    actionType: 'message',
    actionConfig: {
      message: '',
      messageType: 'success',
    },
    blockOnError: false,
    sort,
  };
}

function addHook() {
  const hooks = [...lifecycleHooks.value];
  hooks.push(createDefaultHook(hooks.length));
  lifecycleHooks.value = hooks;
}

function removeHook(id: string) {
  lifecycleHooks.value = lifecycleHooks.value.filter((h) => h.id !== id);
  updateSort();
}

function updateSort() {
  lifecycleHooks.value.forEach((hook, index) => {
    hook.sort = index;
  });
}

function onDragEnd() {
  updateSort();
}

function ensureActionConfig(hook: FormLifecycleHook) {
  if (!hook.actionConfig) {
    hook.actionConfig = {};
  }
}

async function loadDataSourceList() {
  if (dataSourceList.value.length > 0) return;
  loadingDataSource.value = true;
  try {
    dataSourceList.value =
      (await getAllDataSourceApi(appContextStore.currentApp?.id)) || [];
  } catch (error) {
    console.error('Load data source list error:', error);
    dataSourceList.value = [];
  } finally {
    loadingDataSource.value = false;
  }
}

async function handleDataSourceChange(hook: FormLifecycleHook, code: string) {
  ensureActionConfig(hook);
  if (!code) {
    hook.actionConfig.dataSourceParams = [];
    return;
  }
  try {
    const data = await getDataSourceByCodeApi(code);
    const paramDefs = data.params || [];
    const existingParams = hook.actionConfig.dataSourceParams || [];
    const newParams: any[] = [];
    for (const paramDef of paramDefs) {
      const existing = existingParams.find((p) => p.name === paramDef.name);
      if (existing) {
        newParams.push({
          ...existing,
          label: paramDef.label || paramDef.name,
          type: paramDef.type || 'string',
          required: paramDef.required || false,
          default: paramDef.default,
        });
      } else {
        newParams.push({
          name: paramDef.name,
          label: paramDef.label || paramDef.name,
          type: paramDef.type || 'string',
          required: paramDef.required || false,
          default: paramDef.default,
          valueSource: 'fixed',
          fixedValue: undefined,
        });
      }
    }
    hook.actionConfig.dataSourceParams = newParams;
  } catch (error) {
    console.error('Load data source detail error:', error);
    hook.actionConfig.dataSourceParams = [];
  }
}

function isWorkflowAllowed(workflow: {
  status?: string;
  workflow_type?: string;
}) {
  return (
    workflow.status === 'published' &&
    WORKFLOW_TYPES.includes(
      workflow.workflow_type as (typeof WORKFLOW_TYPES)[number],
    )
  );
}

function getWorkflowStartVariables(workflow: {
  definition?: any;
  input_variables?: any[];
  published_definition?: any;
}) {
  const definition =
    workflow.published_definition?.nodes?.length
      ? workflow.published_definition
      : workflow.definition;
  const startNode = definition?.nodes?.find(
    (node: any) => node.type === 'start',
  );
  return startNode?.data?.variables || workflow.input_variables || [];
}

async function loadWorkflowList() {
  if (workflowList.value.length > 0) return;
  loadingWorkflowList.value = true;
  try {
    const res = await getWorkflowListApi({
      page: 1,
      pageSize: 200,
      status: 'published',
      applicationId: appContextStore.currentApp?.id,
    });
    workflowList.value = (res.items || []).filter((wf) =>
      isWorkflowAllowed(wf),
    );
  } catch (error) {
    console.error('Load workflow list error:', error);
    workflowList.value = [];
  } finally {
    loadingWorkflowList.value = false;
  }
}

// 二次进入时：若钩子已配置数据源/流程，自动预加载选项（避免仅 focus 才有 options）
watch(
  () =>
    (lifecycleHooks.value || []).map((h) => ({
      actionType: h.actionType,
      dataSourceCode: h.actionConfig?.dataSourceCode,
      workflowId: h.actionConfig?.workflowId,
    })),
  (hooks) => {
    const needDataSource = hooks.some(
      (h) => h.actionType === 'dataSource' || !!h.dataSourceCode,
    );
    const needWorkflow = hooks.some(
      (h) => h.actionType === 'workflow' || !!h.workflowId,
    );
    if (needDataSource) void loadDataSourceList();
    if (needWorkflow) void loadWorkflowList();
  },
  { immediate: true, deep: true },
);

async function handleWorkflowChange(hook: FormLifecycleHook, workflowId: string) {
  ensureActionConfig(hook);
  if (!workflowId) {
    hook.actionConfig.workflowInputs = [];
    return;
  }
  try {
    const workflow = await getWorkflowDetailApi(workflowId);
    if (!isWorkflowAllowed(workflow)) {
      ElMessage.warning($t('form-design.attribute.buttonWorkflowTypeNotAllowed'));
      hook.actionConfig.workflowId = '';
      hook.actionConfig.workflowInputs = [];
      return;
    }
    const variables = getWorkflowStartVariables(workflow);
    const existingParams = hook.actionConfig.workflowInputs || [];
    const newParams: any[] = [];
    for (const variableDef of variables) {
      const varName = variableDef.variable || variableDef.name;
      if (!varName) continue;
      const existing = existingParams.find((p) => p.name === varName);
      if (existing) {
        newParams.push({
          ...existing,
          label: variableDef.label || varName,
          type: variableDef.type || 'string',
          required: variableDef.required || false,
          default: variableDef.default_value,
        });
      } else {
        newParams.push({
          name: varName,
          label: variableDef.label || varName,
          type: variableDef.type || 'string',
          required: variableDef.required || false,
          default: variableDef.default_value,
          valueSource: 'fixed',
          fixedValue: undefined,
          sourceField: undefined,
        });
      }
    }
    hook.actionConfig.workflowInputs = newParams;
  } catch (error) {
    console.error('Load workflow detail error:', error);
    hook.actionConfig.workflowInputs = [];
  }
}

function openScriptEditor(hook: FormLifecycleHook, field: 'callbackScript' | 'script') {
  editingHook.value = hook;
  editingScriptField.value = field;
  scriptEditorRef.value?.open();
}

function onScriptUpdate(val: string) {
  if (!editingHook.value) return;
  ensureActionConfig(editingHook.value);
  if (editingScriptField.value === 'callbackScript') {
    editingHook.value.actionConfig.callbackScript = val;
  } else {
    editingHook.value.actionConfig.script = val;
  }
}

const editingScriptValue = computed(() => {
  if (!editingHook.value) return '';
  return editingScriptField.value === 'callbackScript'
    ? editingHook.value.actionConfig.callbackScript || ''
    : editingHook.value.actionConfig.script || '';
});

function getHookSummary(hook: FormLifecycleHook) {
  const eventLabel =
    EVENT_OPTIONS.find((o) => o.value === hook.event)?.label || hook.event;
  const actionLabel =
    ACTION_OPTIONS.find((o) => o.value === hook.actionType)?.label ||
    hook.actionType;
  return `${eventLabel} · ${actionLabel}`;
}

function isBlockingEvent(event: FormLifecycleEvent) {
  return event === 'beforeLoad' || event === 'beforeSubmit';
}

function onActionTypeChange(hook: FormLifecycleHook, type: FormLifecycleActionType) {
  ensureActionConfig(hook);
  if (type === 'workflow' && hook.actionConfig.async === undefined) {
    hook.actionConfig.async = true;
  }
}
</script>

<template>
  <div class="form-lifecycle-hooks">
    <div class="mb-2 flex justify-end">
      <ElButton type="primary" link size="small" :icon="Plus" @click="addHook">
        {{ $t('form-design.formLifecycle.addHook') }}
      </ElButton>
    </div>

    <div
      v-if="lifecycleHooks.length === 0"
      class="rounded border border-dashed border-[var(--el-border-color)] p-4 text-center text-xs text-[var(--el-text-color-secondary)]"
    >
      {{ $t('form-design.formLifecycle.empty') }}
    </div>

    <draggable
      v-else
      v-model="lifecycleHooks"
      item-key="id"
      handle=".hook-drag-handle"
      @end="onDragEnd"
    >
      <template #item="{ element: hook }">
        <ElCollapse class="lifecycle-collapse mb-2">
          <ElCollapseItem :name="hook.id">
            <template #title>
              <div class="flex w-full items-center gap-2 pr-2">
                <ElIcon
                  class="hook-drag-handle cursor-move text-[var(--el-text-color-secondary)]"
                >
                  <Rank />
                </ElIcon>
                <ElSwitch v-model="hook.enabled" size="small" @click.stop />
                <span
                  class="flex-1 truncate text-xs text-[var(--el-text-color-regular)]"
                >
                  {{ getHookSummary(hook) }}
                </span>
                <ElButton
                  type="danger"
                  link
                  size="small"
                  :icon="Delete"
                  @click.stop="removeHook(hook.id)"
                />
              </div>
            </template>

            <ElFormItem :label="$t('form-design.formLifecycle.eventLabel')">
              <ElSelect v-model="hook.event" class="w-full">
                <ElOption
                  v-for="opt in EVENT_OPTIONS"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>

            <ElFormItem :label="$t('form-design.formLifecycle.modeLabel')">
              <ElCheckboxGroup v-model="hook.modes">
                <ElCheckbox
                  v-for="opt in MODE_OPTIONS"
                  :key="opt.value"
                  :label="opt.value"
                  size="small"
                >
                  {{ opt.label }}
                </ElCheckbox>
              </ElCheckboxGroup>
            </ElFormItem>

            <ElFormItem :label="$t('form-design.formLifecycle.actionTypeLabel')">
              <ElSelect
                v-model="hook.actionType"
                class="w-full"
                @change="(type: FormLifecycleActionType) => onActionTypeChange(hook, type)"
              >
                <ElOption
                  v-for="opt in ACTION_OPTIONS"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </ElSelect>
            </ElFormItem>

            <ElFormItem
              v-if="isBlockingEvent(hook.event)"
              :label="$t('form-design.formLifecycle.blockOnError')"
            >
              <ElSwitch v-model="hook.blockOnError" />
              <div class="mt-1 text-xs text-[var(--el-text-color-secondary)]">
                {{ $t('form-design.formLifecycle.blockOnErrorTip') }}
              </div>
            </ElFormItem>

            <!-- script -->
            <template v-if="hook.actionType === 'script'">
              <ElFormItem :label="$t('form-design.formLifecycle.script')">
                <div
                  class="w-full cursor-pointer"
                  @dblclick="openScriptEditor(hook, 'script')"
                >
                  <CodeEditor
                    :model-value="hook.actionConfig.script || ''"
                    language="javascript"
                    :line-numbers="false"
                    readonly
                    min-height="60px"
                    max-height="120px"
                    :placeholder="$t('form-design.formLifecycle.scriptPlaceholder')"
                  />
                </div>
                <ElButton
                  type="primary"
                  link
                  size="small"
                  class="mt-1"
                  @click="openScriptEditor(hook, 'script')"
                >
                  {{ $t('form-design.formLifecycle.scriptEditor.openEditor') }}
                </ElButton>
                <div class="mt-1 text-xs text-[var(--el-text-color-secondary)]">
                  {{ $t('form-design.formLifecycle.scriptTip') }}
                </div>
              </ElFormItem>
            </template>

            <!-- dataSource -->
            <template v-if="hook.actionType === 'dataSource'">
              <ElFormItem :label="$t('form-design.attribute.dataSource')">
                <ElSelect
                  v-model="hook.actionConfig.dataSourceCode"
                  filterable
                  clearable
                  class="w-full"
                  :loading="loadingDataSource"
                  @focus="() => loadDataSourceList()"
                  @change="(code: string) => handleDataSourceChange(hook, code)"
                >
                  <ElOption
                    v-for="ds in dataSourceList"
                    :key="ds.code"
                    :label="`${ds.name} (${ds.code})`"
                    :value="ds.code"
                  />
                </ElSelect>
              </ElFormItem>
              <template v-if="hook.actionConfig.dataSourceParams?.length">
                <div
                  class="mb-2 mt-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                >
                  {{ $t('form-design.attribute.paramConfig') }}
                </div>
                <div
                  v-for="param in hook.actionConfig.dataSourceParams"
                  :key="param.name"
                  class="mb-3 rounded p-2"
                >
                  <div class="mb-2 flex items-center justify-between">
                    <span class="text-xs font-medium text-[var(--el-text-color-regular)]">
                      {{ param.name }}
                      <span
                        v-if="param.label && param.label !== param.name"
                        class="text-xs text-[var(--el-text-color-secondary)]"
                      >
                        ({{ param.label }})
                      </span>
                    </span>
                    <ElTag size="small" type="info">{{ param.type || 'string' }}</ElTag>
                  </div>
                  <ElFormItem
                    :label="$t('form-design.attribute.paramValueSource')"
                    class="mb-2"
                  >
                    <ElSelect v-model="param.valueSource" size="small" class="w-full">
                      <ElOption
                        :label="$t('form-design.attribute.paramSource.fixed')"
                        value="fixed"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.paramSource.field')"
                        value="field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-show="param.valueSource === 'fixed'"
                    :label="$t('form-design.attribute.paramFixedValue')"
                  >
                    <ElInput v-model="param.fixedValue" size="small" />
                  </ElFormItem>
                  <ElFormItem
                    v-show="param.valueSource === 'field'"
                    :label="$t('form-design.attribute.paramSourceField')"
                  >
                    <ElSelect
                      v-model="param.sourceField"
                      size="small"
                      filterable
                      clearable
                      class="w-full"
                    >
                      <ElOption
                        v-for="field in allFormFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                </div>
              </template>
              <ElFormItem :label="$t('form-design.formLifecycle.callbackScript')">
                <div
                  class="w-full cursor-pointer rounded border border-[var(--el-border-color)]"
                  @dblclick="openScriptEditor(hook, 'callbackScript')"
                >
                  <CodeEditor
                    :model-value="hook.actionConfig.callbackScript || ''"
                    language="javascript"
                    :line-numbers="false"
                    readonly
                    min-height="60px"
                    max-height="120px"
                    :placeholder="$t('form-design.formLifecycle.callbackScriptPlaceholder')"
                  />
                </div>
                <ElButton
                  type="primary"
                  link
                  size="small"
                  class="mt-1"
                  @click="openScriptEditor(hook, 'callbackScript')"
                >
                  {{ $t('form-design.formLifecycle.scriptEditor.openEditor') }}
                </ElButton>
              </ElFormItem>
            </template>

            <!-- redirect -->
            <template v-if="hook.actionType === 'redirect'">
              <ElFormItem :label="$t('form-design.formLifecycle.redirectUrl')">
                <ElInput
                  v-model="hook.actionConfig.url"
                  :placeholder="$t('form-design.formLifecycle.redirectUrlPlaceholder')"
                />
              </ElFormItem>
              <ElFormItem :label="$t('form-design.formLifecycle.openInNewTab')">
                <ElSwitch v-model="hook.actionConfig.openInNewTab" />
              </ElFormItem>
            </template>

            <!-- message -->
            <template v-if="hook.actionType === 'message'">
              <ElFormItem :label="$t('form-design.formLifecycle.message')">
                <ElInput
                  v-model="hook.actionConfig.message"
                  type="textarea"
                  :rows="2"
                  :placeholder="$t('form-design.formLifecycle.messagePlaceholder')"
                />
              </ElFormItem>
              <ElFormItem :label="$t('form-design.formLifecycle.messageTypeLabel')">
                <ElSelect v-model="hook.actionConfig.messageType" class="w-full">
                  <ElOption
                    v-for="opt in MESSAGE_TYPE_OPTIONS"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </ElSelect>
              </ElFormItem>
            </template>

            <!-- workflow -->
            <template v-if="hook.actionType === 'workflow'">
              <ElFormItem :label="$t('form-design.attribute.buttonWorkflow')">
                <ElSelect
                  v-model="hook.actionConfig.workflowId"
                  filterable
                  clearable
                  class="w-full"
                  :loading="loadingWorkflowList"
                  @focus="() => loadWorkflowList()"
                  @change="(id: string) => handleWorkflowChange(hook, id)"
                >
                  <ElOption
                    v-for="wf in workflowList"
                    :key="wf.id"
                    :label="`${wf.name} (${wf.code})`"
                    :value="wf.id"
                  />
                </ElSelect>
              </ElFormItem>
              <ElFormItem :label="$t('form-design.formLifecycle.workflowAsync')">
                <ElSwitch v-model="hook.actionConfig.async" />
                <div class="mt-1 text-xs text-[var(--el-text-color-secondary)]">
                  {{ $t('form-design.formLifecycle.workflowAsyncTip') }}
                </div>
              </ElFormItem>
              <template v-if="hook.actionConfig.workflowInputs?.length">
                <div
                  class="mb-2 mt-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
                >
                  {{ $t('form-design.attribute.buttonWorkflowInputMapping') }}
                </div>
                <div
                  v-for="param in hook.actionConfig.workflowInputs"
                  :key="param.name"
                  class="mb-3 rounded border border-[var(--el-border-color)] p-2"
                >
                  <div class="mb-2 flex items-center justify-between">
                    <span class="text-xs font-medium text-[var(--el-text-color-regular)]">
                      {{ param.name }}
                      <span
                        v-if="param.label && param.label !== param.name"
                        class="text-xs text-[var(--el-text-color-secondary)]"
                      >
                        ({{ param.label }})
                      </span>
                    </span>
                    <ElTag size="small" type="info">{{ param.type || 'string' }}</ElTag>
                  </div>
                  <ElFormItem
                    :label="$t('form-design.attribute.paramValueSource')"
                    class="mb-2"
                  >
                    <ElSelect v-model="param.valueSource" size="small" class="w-full">
                      <ElOption
                        :label="$t('form-design.attribute.paramSource.fixed')"
                        value="fixed"
                      />
                      <ElOption
                        :label="$t('form-design.attribute.paramSource.field')"
                        value="field"
                      />
                    </ElSelect>
                  </ElFormItem>
                  <ElFormItem
                    v-show="param.valueSource === 'fixed'"
                    :label="$t('form-design.attribute.paramFixedValue')"
                  >
                    <ElInput v-model="param.fixedValue" size="small" />
                  </ElFormItem>
                  <ElFormItem
                    v-show="param.valueSource === 'field'"
                    :label="$t('form-design.attribute.paramSourceField')"
                  >
                    <ElSelect
                      v-model="param.sourceField"
                      size="small"
                      filterable
                      clearable
                      class="w-full"
                    >
                      <ElOption
                        v-for="field in allFormFields"
                        :key="field.field"
                        :label="`${field.label} (${field.field})`"
                        :value="field.field"
                      />
                    </ElSelect>
                  </ElFormItem>
                </div>
              </template>
            </template>
          </ElCollapseItem>
        </ElCollapse>
      </template>
    </draggable>

    <LifecycleScriptEditorDialog
      ref="scriptEditorRef"
      :model-value="editingScriptValue"
      :fields="scriptDialogFields"
      :script-field="editingScriptField"
      :lifecycle-event="editingHook?.event"
      @update:model-value="onScriptUpdate"
    />
  </div>
</template>

<style scoped>
.lifecycle-collapse {
  border: none;
}

.lifecycle-collapse :deep(.el-collapse-item__header) {
  min-height: 36px;
  height: auto;
  padding-top: 4px;
  padding-bottom: 4px;
  font-size: 12px;
  line-height: 1.5;
  color: var(--el-text-color-regular);
  background-color: transparent;
  border-bottom: none;
}

.lifecycle-collapse :deep(.el-collapse-item__wrap) {
  border-bottom: none;
}

.lifecycle-collapse :deep(.el-collapse-item__content) {
  padding-bottom: 8px;
  font-size: 12px;
}

.lifecycle-collapse :deep(.el-form-item__label) {
  font-size: 12px;
  color: var(--el-text-color-regular);
}
</style>
