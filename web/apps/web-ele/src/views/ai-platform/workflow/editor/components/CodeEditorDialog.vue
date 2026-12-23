<script setup lang="ts">
import type { CodeNodeTestResult } from '#/api/ai-platform/ai-platform';

import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue';

import { CirclePlus, Play, Settings, Trash } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElButton,
  ElEmpty,
  ElInput,
  ElMessage,
  ElScrollbar,
  ElTag,
} from 'element-plus';

import { codeNodeTestApi } from '#/api/ai-platform/ai-platform';
import { ZqDialog } from '#/components/zq-dialog';
import { ZqTabs, type ZqTabItem } from '@zq/ui';

import {
  buildCodeNodeMockVariables,
  validateWorkflowPythonCode,
} from '../utils/workflowPythonCodeValidation';
import CodeEditorWorkspace from './CodeEditorWorkspace.vue';
import SmartInput from './SmartInput.vue';

import type { CodeEditorData, CodeInputItem } from '../types/codeEditor';

export type { CodeInputItem };

const props = defineProps<{
  modelValue: boolean;
  data: CodeEditorData;
  nodeId: string;
}>();

const emit = defineEmits<{
  'update:modelValue': [value: boolean];
  update: [value: Partial<CodeEditorData>];
}>();

const visible = computed({
  get: () => props.modelValue,
  set: (value: boolean) => emit('update:modelValue', value),
});

const workspaceRef = ref<InstanceType<typeof CodeEditorWorkspace> | null>(null);
const isSyncing = ref(false);
let testSequence = 0;

const localCode = ref('');
const localInputs = ref<CodeInputItem[]>([]);
const localOutputVariable = ref('result');
const localTimeout = ref(30);
const configActiveTab = ref<'inputs' | 'test'>('inputs');
const testLoading = ref(false);
const testResult = ref<CodeNodeTestResult | null>(null);

const configTabs = computed<ZqTabItem[]>(() => [
  {
    key: 'inputs',
    label: $t('ai-platform.workflow.panels.common.inputVars'),
    icon: Settings,
  },
  {
    key: 'test',
    label: $t('ai-platform.workflow.panels.code.testResult'),
    icon: Play,
  },
]);

function normalizeInput(raw: Partial<CodeInputItem>): CodeInputItem {
  return {
    variable: raw.variable ?? '',
    default_value: raw.default_value ?? '',
  };
}

function syncFromProps() {
  isSyncing.value = true;
  localCode.value = props.data.code || '';
  localInputs.value = (props.data.inputs || []).map(normalizeInput);
  localOutputVariable.value =
    String(props.data.output_variable || '').trim() || 'result';
  localTimeout.value =
    props.data.timeout === undefined ||
    props.data.timeout === null ||
    props.data.timeout === ''
      ? 30
      : Number(props.data.timeout) || 30;
  testResult.value = null;
  configActiveTab.value = 'inputs';
  nextTick(() => {
    isSyncing.value = false;
  });
}

function emitUpdate(patch: Partial<CodeEditorData>) {
  if (isSyncing.value) return;
  emit('update', patch);
}

watch(
  () => localCode.value,
  (value) => emitUpdate({ code: value }),
);

watch(
  localInputs,
  (value) => emitUpdate({ inputs: value.map((item) => ({ ...item })) }),
  { deep: true },
);

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      syncFromProps();
      nextTick(() => workspaceRef.value?.refreshEditorLayout());
      return;
    }
    testSequence += 1;
    testLoading.value = false;
    workspaceRef.value?.resetAiChat();
  },
);

watch(
  () => [props.data.timeout, props.data.output_variable] as const,
  ([timeout, outputVariable]) => {
    if (!props.modelValue || isSyncing.value) return;
    localTimeout.value =
      timeout === undefined || timeout === null || timeout === ''
        ? 30
        : Number(timeout) || 30;
    localOutputVariable.value = String(outputVariable || '').trim() || 'result';
  },
);

watch(configActiveTab, (tab, prev) => {
  if (!props.modelValue || tab !== 'test' || prev === 'test') return;
  void handleTest();
});

function handleClose() {
  visible.value = false;
}

function handleDialogOpened() {
  nextTick(() => {
    workspaceRef.value?.refreshEditorLayout();
  });
}

function handleWorkspaceResize() {
  nextTick(() => {
    workspaceRef.value?.refreshEditorLayout();
  });
}

function addInput() {
  localInputs.value.push({ variable: '', default_value: '' });
}

function removeInput(index: number) {
  localInputs.value.splice(index, 1);
}

function buildMockVariables(): Record<string, unknown> {
  return buildCodeNodeMockVariables(localInputs.value);
}

function buildTestConfig() {
  return {
    code: localCode.value,
    inputs: localInputs.value.map((item) => ({ ...item })),
    output_variable: localOutputVariable.value || 'result',
    timeout: localTimeout.value,
  };
}

async function handleTest() {
  if (!localCode.value.trim()) {
    ElMessage.warning($t('ai-platform.workflow.editor.validation.codeNoCode'));
    return;
  }

  const validationError = validateWorkflowPythonCode(localCode.value);
  if (validationError) {
    ElMessage.error(validationError);
    testResult.value = { success: false, error: validationError };
    configActiveTab.value = 'test';
    return;
  }

  const currentSequence = ++testSequence;
  testLoading.value = true;
  testResult.value = null;

  try {
    const result = await codeNodeTestApi({
      config: buildTestConfig(),
      mock_variables: buildMockVariables(),
    });
    if (currentSequence !== testSequence) return;
    testResult.value = result;
    if (result.success) {
      ElMessage.success($t('ai-platform.workflow.panels.code.testSuccess'));
    } else {
      ElMessage.error(
        result.error || $t('ai-platform.workflow.panels.code.testFailed'),
      );
    }
  } catch (error: unknown) {
    if (currentSequence !== testSequence) return;
    const message =
      error instanceof Error
        ? error.message
        : $t('ai-platform.workflow.panels.code.testFailed');
    testResult.value = { success: false, error: message };
    ElMessage.error(message);
  } finally {
    if (currentSequence === testSequence) {
      testLoading.value = false;
    }
  }
}

async function handleQuickTest() {
  if (configActiveTab.value === 'test') {
    await handleTest();
    return;
  }
  configActiveTab.value = 'test';
}

function formatTestOutput(output: unknown): string {
  if (output === undefined || output === null) return 'null';
  if (typeof output === 'string') return output;
  try {
    return JSON.stringify(output, null, 2);
  } catch {
    return String(output);
  }
}

function formatTestLogs(logs?: string[]): string {
  if (!logs?.length) return '';
  return logs.join('\n');
}

onBeforeUnmount(() => {
  testSequence += 1;
});
</script>

<template>
  <ZqDialog
    v-model="visible"
    default-fullscreen
    :show-footer="false"
    :show-fullscreen-button="false"
    :draggable="false"
    :close-on-click-modal="false"
    :close-on-press-escape="false"
    content-height="100%"
    class="code-editor-workflow-dialog"
    :destroy-on-close="true"
    @opened="handleDialogOpened"
  >
    <template #title>
      <div class="flex items-center gap-2">
        <div
          class="bg-primary flex h-8 w-8 items-center justify-center rounded"
        >
          <span class="text-sm font-bold text-white">C</span>
        </div>
        <span class="text-foreground/70 text-base font-medium">
          {{ $t('ai-platform.workflow.panels.code.editorTitle') }}
        </span>
      </div>
    </template>

    <div class="h-full overflow-hidden">
      <CodeEditorWorkspace
        ref="workspaceRef"
        class="h-full rounded-[8px]"
        v-model:code-content="localCode"
        :inputs="localInputs"
        :output-variable="localOutputVariable"
        :timeout="localTimeout"
        :node-id="nodeId"
        :test-loading="testLoading"
        @quick-test="handleQuickTest"
        @resize-config="handleWorkspaceResize"
      >
        <template #config-panel>
          <div class="flex h-full min-h-0 overflow-hidden">
            <div class="h-full flex-shrink-0 p-2">
              <ZqTabs
                v-model="configActiveTab"
                :items="configTabs"
                vertical
              />
            </div>

            <div class="flex min-h-0 flex-1 flex-col overflow-hidden">
              <div v-show="configActiveTab === 'inputs'" class="h-full min-h-0">
                <ElScrollbar class="h-full">
                  <div class="space-y-3 p-4">
                    <div class="flex items-center justify-between">
                      <span class="text-muted-foreground text-sm">
                        {{ $t('ai-platform.workflow.panels.common.inputVars') }}
                      </span>
                      <ElButton
                        type="primary"
                        :icon="CirclePlus"
                        size="small"
                        @click="addInput"
                      >
                        {{ $t('ai-platform.workflow.panels.common.add') }}
                      </ElButton>
                    </div>

                    <div
                      v-if="localInputs.length === 0"
                      class="text-muted-foreground py-6 text-center text-xs"
                    >
                      {{ $t('ai-platform.workflow.panels.code.noInputVars') }}
                    </div>

                    <div v-else class="space-y-3">
                      <div
                        v-for="(item, index) in localInputs"
                        :key="index"
                        class="border-border bg-muted rounded border p-3"
                      >
                        <div class="flex flex-wrap items-center gap-2">
                          <ElInput
                            v-model="item.variable"
                            :placeholder="
                              $t('ai-platform.workflow.panels.common.variableName')
                            "
                            size="small"
                            class="!w-32"
                          />
                          <div class="min-w-0 flex-1">
                            <SmartInput
                              v-model="item.default_value"
                              :current-node-id="nodeId"
                              :placeholder="
                                $t('ai-platform.workflow.panels.common.defaultValue')
                              "
                              size="small"
                            />
                          </div>
                          <ElButton
                            link
                            type="danger"
                            :icon="Trash"
                            @click="removeInput(index)"
                          />
                        </div>
                      </div>
                    </div>

                    <div class="text-muted-foreground text-xs">
                      {{ $t('ai-platform.workflow.panels.code.inputsHint') }}
                    </div>
                  </div>
                </ElScrollbar>
              </div>

              <div v-show="configActiveTab === 'test'" class="h-full min-h-0">
                <ElScrollbar class="h-full">
                  <div class="space-y-3 p-4">
                    <div class="flex items-center justify-between">
                      <div class="flex items-center gap-2">
                        <span class="text-sm font-medium">
                          {{ $t('ai-platform.workflow.panels.code.testResult') }}
                        </span>
                        <ElTag
                          v-if="testResult"
                          :type="testResult.success ? 'success' : 'danger'"
                          size="small"
                        >
                          {{
                            testResult.success
                              ? $t('data-source.success')
                              : $t('data-source.failed')
                          }}
                        </ElTag>
                        <span
                          v-if="testResult?.success && testResult.elapsed_time !== undefined"
                          class="text-muted-foreground text-xs"
                        >
                          {{ testResult.elapsed_time }}ms
                        </span>
                      </div>
                      <ElButton
                        type="primary"
                        plain
                        size="small"
                        :loading="testLoading"
                        @click="handleTest"
                      >
                        <Play class="mr-1 h-4 w-4" />
                        {{ $t('ai-platform.workflow.panels.code.testRun') }}
                      </ElButton>
                    </div>

                    <div
                      v-if="testLoading"
                      class="text-muted-foreground py-10 text-center text-sm"
                    >
                      {{ $t('data-source.testing') }}
                    </div>

                    <template v-else-if="testResult">
                      <div
                        v-if="testResult.logs?.length"
                        class="space-y-1"
                      >
                        <span class="text-muted-foreground text-xs font-medium">
                          {{ $t('ai-platform.workflow.panels.code.testLogs') }}
                        </span>
                        <pre
                          class="bg-muted max-h-48 overflow-auto rounded p-3 font-mono text-xs whitespace-pre-wrap"
                        >{{ formatTestLogs(testResult.logs) }}</pre>
                      </div>

                      <div
                        v-if="testResult.success"
                        class="space-y-1"
                      >
                        <span class="text-muted-foreground text-xs font-medium">
                          {{ $t('ai-platform.workflow.panels.code.testOutput') }}
                        </span>
                        <pre
                          class="bg-muted max-h-72 overflow-auto rounded p-3 text-xs"
                        >{{ formatTestOutput(testResult.output) }}</pre>
                      </div>

                      <div v-else class="text-destructive text-sm">
                        {{ testResult.error || $t('data-source.failed') }}
                      </div>
                    </template>

                    <ElEmpty
                      v-else
                      :description="$t('ai-platform.workflow.panels.code.testEmptyHint')"
                      :image-size="72"
                    />
                  </div>
                </ElScrollbar>
              </div>
            </div>
          </div>
        </template>
      </CodeEditorWorkspace>
    </div>
  </ZqDialog>
</template>
