<script setup lang="ts">
import type {
  FormLifecycleActionConfig,
  FormLifecycleActionType,
} from '#/components/form-design/store/formDesignStore';
import type { ListButtonEvent } from '../types/list-button-hook';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import {
  ElButton,
  ElFormItem,
  ElInput,
  ElMessage,
  ElOption,
  ElSelect,
  ElSwitch,
} from 'element-plus';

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

import { CodeEditor } from '#/components/zq-form/code-editor';
import {
  collectListParamFields,
  collectListScriptFields,
} from '../utils/collectListScriptFields';
import ListButtonScriptEditorDialog from './ListButtonScriptEditorDialog.vue';

const props = withDefaults(
  defineProps<{
    actionType: FormLifecycleActionType;
    actionConfig: FormLifecycleActionConfig;
    buttonEvent?: ListButtonEvent;
    columns?: any[];
    compact?: boolean;
    queryFields?: any[];
    /** 主表业务主键字段名 */
    pkField?: string;
    redirectPlaceholder?: string;
    scriptPlaceholder?: string;
  }>(),
  {
    compact: false,
    pkField: 'id',
    redirectPlaceholder: '',
    scriptPlaceholder: '',
  },
);

const appContextStore = useAppContextStore();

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

const scriptEditorRef = ref<InstanceType<typeof ListButtonScriptEditorDialog>>();
const editingScriptField = ref<'callbackScript' | 'script'>('script');

const paramFields = computed(() =>
  collectListParamFields({
    columns: props.columns,
    queryFields: props.queryFields,
    pkField: props.pkField,
  }),
);

const scriptDialogFields = computed(() =>
  collectListScriptFields({
    columns: props.columns,
    queryFields: props.queryFields,
    pkField: props.pkField,
    listGroupLabel: $t('form-manager.listDesign.buttonHooks.listFields'),
    queryGroupLabel: $t('form-manager.listDesign.buttonHooks.queryFields'),
  }),
);

const inputSize = computed(() => (props.compact ? 'small' : undefined));

const redirectPlaceholderText = computed(
  () =>
    props.redirectPlaceholder ||
    $t('form-manager.listDesign.buttonHooks.redirectPlaceholder'),
);

const scriptPlaceholderText = computed(
  () =>
    props.scriptPlaceholder ||
    $t('form-manager.listDesign.buttonHooks.scriptPlaceholder'),
);

function ensureActionConfig() {
  if (!props.actionConfig) return;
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

async function handleDataSourceChange(code: string) {
  ensureActionConfig();
  if (!code) {
    props.actionConfig.dataSourceParams = [];
    return;
  }
  try {
    const data = await getDataSourceByCodeApi(code);
    const paramDefs = data.params || [];
    const existingParams = props.actionConfig.dataSourceParams || [];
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
    props.actionConfig.dataSourceParams = newParams;
  } catch (error) {
    console.error('Load data source detail error:', error);
    props.actionConfig.dataSourceParams = [];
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

// 二次进入时：已配置数据源/流程则自动预加载选项
watch(
  () =>
    [
      props.actionType,
      props.actionConfig?.dataSourceCode,
      props.actionConfig?.workflowId,
    ] as const,
  ([actionType, dataSourceCode, workflowId]) => {
    if (actionType === 'dataSource' || !!dataSourceCode) {
      void loadDataSourceList();
    }
    if (actionType === 'workflow' || !!workflowId) {
      void loadWorkflowList();
    }
  },
  { immediate: true },
);

async function handleWorkflowChange(workflowId: string) {
  ensureActionConfig();
  if (!workflowId) {
    props.actionConfig.workflowInputs = [];
    return;
  }
  try {
    const workflow = await getWorkflowDetailApi(workflowId);
    if (!isWorkflowAllowed(workflow)) {
      ElMessage.warning($t('form-design.attribute.buttonWorkflowTypeNotAllowed'));
      props.actionConfig.workflowId = '';
      props.actionConfig.workflowInputs = [];
      return;
    }
    const variables = getWorkflowStartVariables(workflow);
    const existingParams = props.actionConfig.workflowInputs || [];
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
    props.actionConfig.workflowInputs = newParams;
  } catch (error) {
    console.error('Load workflow detail error:', error);
    props.actionConfig.workflowInputs = [];
  }
}

function openScriptEditor(field: 'callbackScript' | 'script') {
  editingScriptField.value = field;
  scriptEditorRef.value?.open();
}

function onScriptUpdate(val: string) {
  if (editingScriptField.value === 'callbackScript') {
    props.actionConfig.callbackScript = val;
  } else {
    props.actionConfig.script = val;
  }
}

const editingScriptValue = computed(() =>
  editingScriptField.value === 'callbackScript'
    ? props.actionConfig.callbackScript || ''
    : props.actionConfig.script || '',
);
</script>

<template>
  <div class="action-hook-config-fields">
    <template v-if="actionType === 'script'">
      <ElFormItem
        :label="$t('form-design.formLifecycle.script')"
        :class="{ '!mb-0': compact }"
      >
        <div
          class="w-full cursor-pointer"
          @dblclick="openScriptEditor('script')"
        >
          <CodeEditor
            :model-value="actionConfig.script || ''"
            language="javascript"
            :line-numbers="false"
            readonly
            min-height="60px"
            max-height="120px"
            :placeholder="scriptPlaceholderText"
          />
        </div>
        <ElButton
          type="primary"
          link
          :size="inputSize || 'small'"
          class="mt-1"
          @click="openScriptEditor('script')"
        >
          {{ $t('form-design.formLifecycle.scriptEditor.openEditor') }}
        </ElButton>
      </ElFormItem>
    </template>

    <template v-if="actionType === 'dataSource'">
      <ElFormItem
        :label="$t('form-design.attribute.dataSource')"
        :class="{ '!mb-0': compact }"
      >
        <ElSelect
          v-model="actionConfig.dataSourceCode"
          filterable
          clearable
          class="w-full"
          :size="inputSize"
          :loading="loadingDataSource"
          @focus="() => loadDataSourceList()"
          @change="(code: string) => handleDataSourceChange(code)"
        >
          <ElOption
            v-for="ds in dataSourceList"
            :key="ds.code"
            :label="`${ds.name} (${ds.code})`"
            :value="ds.code"
          />
        </ElSelect>
      </ElFormItem>
      <template v-if="actionConfig.dataSourceParams?.length">
        <div
          class="mb-2 mt-2 pt-2 text-xs font-bold text-[var(--el-text-color-primary)]"
        >
          {{ $t('form-design.attribute.paramConfig') }}
        </div>
        <div
          v-for="param in actionConfig.dataSourceParams"
          :key="param.name"
          class="mb-3 rounded p-2"
        >
          <ElFormItem
            :label="$t('form-design.attribute.paramValueSource')"
            class="mb-2"
          >
            <ElSelect
              v-model="param.valueSource"
              :size="inputSize || 'small'"
              class="w-full"
            >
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
            <ElInput v-model="param.fixedValue" :size="inputSize" />
          </ElFormItem>
          <ElFormItem
            v-show="param.valueSource === 'field'"
            :label="$t('form-design.attribute.paramSourceField')"
          >
            <ElSelect
              v-model="param.sourceField"
              :size="inputSize"
              filterable
              clearable
              class="w-full"
            >
              <ElOption
                v-for="field in paramFields"
                :key="field.field"
                :label="`${field.label} (${field.field})`"
                :value="field.field"
              />
            </ElSelect>
          </ElFormItem>
        </div>
      </template>
      <ElFormItem
        :label="$t('form-design.formLifecycle.callbackScript')"
        :class="{ '!mb-0': compact }"
      >
        <div
          class="w-full cursor-pointer"
          @dblclick="openScriptEditor('callbackScript')"
        >
          <CodeEditor
            :model-value="actionConfig.callbackScript || ''"
            language="javascript"
            :line-numbers="false"
            readonly
            min-height="60px"
            max-height="120px"
          />
        </div>
        <ElButton
          type="primary"
          link
          :size="inputSize || 'small'"
          class="mt-1"
          @click="openScriptEditor('callbackScript')"
        >
          {{ $t('form-design.formLifecycle.scriptEditor.openEditor') }}
        </ElButton>
      </ElFormItem>
    </template>

    <template v-if="actionType === 'redirect'">
      <ElFormItem
        :label="$t('form-design.formLifecycle.redirectUrl')"
        :class="{ '!mb-0': compact }"
      >
        <ElInput
          v-model="actionConfig.url"
          :size="inputSize"
          :placeholder="redirectPlaceholderText"
        />
      </ElFormItem>
      <ElFormItem
        :label="$t('form-design.formLifecycle.openInNewTab')"
        :class="{ '!mb-0': compact }"
      >
        <ElSwitch v-model="actionConfig.openInNewTab" :size="inputSize" />
      </ElFormItem>
    </template>

    <template v-if="actionType === 'message'">
      <ElFormItem
        :label="$t('form-design.formLifecycle.message')"
        :class="{ '!mb-0': compact }"
      >
        <ElInput
          v-model="actionConfig.message"
          :size="inputSize"
          type="textarea"
          :rows="2"
        />
      </ElFormItem>
      <ElFormItem
        :label="$t('form-design.formLifecycle.messageTypeLabel')"
        :class="{ '!mb-0': compact }"
      >
        <ElSelect
          v-model="actionConfig.messageType"
          :size="inputSize"
          class="w-full"
        >
          <ElOption
            v-for="opt in MESSAGE_TYPE_OPTIONS"
            :key="opt.value"
            :label="opt.label"
            :value="opt.value"
          />
        </ElSelect>
      </ElFormItem>
    </template>

    <template v-if="actionType === 'workflow'">
      <ElFormItem
        :label="$t('form-design.attribute.buttonWorkflow')"
        :class="{ '!mb-0': compact }"
      >
        <ElSelect
          v-model="actionConfig.workflowId"
          filterable
          clearable
          class="w-full"
          :size="inputSize"
          :loading="loadingWorkflowList"
          @focus="() => loadWorkflowList()"
          @change="(id: string) => handleWorkflowChange(id)"
        >
          <ElOption
            v-for="wf in workflowList"
            :key="wf.id"
            :label="`${wf.name} (${wf.code})`"
            :value="wf.id"
          />
        </ElSelect>
      </ElFormItem>
      <ElFormItem
        :label="$t('form-design.formLifecycle.workflowAsync')"
        :class="{ '!mb-0': compact }"
      >
        <ElSwitch v-model="actionConfig.async" :size="inputSize" />
      </ElFormItem>
      <template v-if="actionConfig.workflowInputs?.length">
        <div
          v-for="param in actionConfig.workflowInputs"
          :key="param.name"
          class="mb-3 rounded border border-[var(--el-border-color)] p-2"
        >
          <ElFormItem
            :label="$t('form-design.attribute.paramValueSource')"
            class="mb-2"
          >
            <ElSelect
              v-model="param.valueSource"
              :size="inputSize || 'small'"
              class="w-full"
            >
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
            <ElInput v-model="param.fixedValue" :size="inputSize" />
          </ElFormItem>
          <ElFormItem
            v-show="param.valueSource === 'field'"
            :label="$t('form-design.attribute.paramSourceField')"
          >
            <ElSelect
              v-model="param.sourceField"
              :size="inputSize"
              filterable
              clearable
              class="w-full"
            >
              <ElOption
                v-for="field in paramFields"
                :key="field.field"
                :label="`${field.label} (${field.field})`"
                :value="field.field"
              />
            </ElSelect>
          </ElFormItem>
        </div>
      </template>
    </template>

    <ListButtonScriptEditorDialog
      ref="scriptEditorRef"
      :model-value="editingScriptValue"
      :fields="scriptDialogFields"
      :script-field="editingScriptField"
      :button-event="buttonEvent"
      @update:model-value="onScriptUpdate"
    />
  </div>
</template>
