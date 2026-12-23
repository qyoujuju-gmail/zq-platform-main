<script setup lang="ts">
import type { CodeInputItem } from '../components/CodeEditorDialog.vue';

import { computed, onMounted, ref, watch } from 'vue';

import { Maximize2 } from '@vben/icons';
import { $t } from '@vben/locales';

import {
  ElAlert,
  ElButton,
  ElForm,
  ElFormItem,
  ElInput,
  ElInputNumber,
} from 'element-plus';

import CodeEditorDialog from '../components/CodeEditorDialog.vue';

const DEFAULT_CODE = `def main(inputs):
    # Available: inputs, user_input, variables
    return {"result": inputs.get("user_input")}`;

const props = defineProps<{ data: any; nodeId: string; nodeType?: string }>();
const emit = defineEmits(['update']);

function normalizeInput(raw: Partial<CodeInputItem>): CodeInputItem {
  return {
    variable: raw.variable ?? '',
    default_value: raw.default_value ?? '',
  };
}

function migrateOutputVariable(data: Record<string, any>): string {
  const direct = String(data.output_variable || '').trim();
  if (direct) return direct;
  const legacy = String(data.outputs?.[0]?.variable || '').trim();
  return legacy || 'result';
}

const form = ref({
  label: $t('ai-platform.workflow.panels.code.label'),
  language: 'python3',
  code: '',
  timeout: 30,
  inputs: [] as CodeInputItem[],
  output_variable: 'result',
  ...props.data,
});

form.value.output_variable = migrateOutputVariable(props.data || {});
form.value.inputs = (form.value.inputs || []).map(normalizeInput);
delete (form.value as Record<string, unknown>).outputs;

if (!form.value.code?.trim()) {
  form.value.code = DEFAULT_CODE;
}

if (
  form.value.timeout === undefined ||
  form.value.timeout === null ||
  !Number.isFinite(Number(form.value.timeout))
) {
  form.value.timeout = 30;
}

watch(
  form,
  () => {
    emitFormUpdate();
  },
  { deep: true },
);

const codeEditorVisible = ref(false);

const codePreview = computed(() => {
  const code = form.value.code?.trim();
  if (!code) return '';
  const lines = code.split('\n');
  if (lines.length <= 4) return code;
  return `${lines.slice(0, 4).join('\n')}\n...`;
});

const hasCode = computed(() => !!form.value.code?.trim());

const inputCount = computed(
  () => form.value.inputs?.filter((item) => item.variable?.trim()).length ?? 0,
);

function handleEditorUpdate(patch: {
  code?: string;
  inputs?: CodeInputItem[];
}) {
  if (patch.code !== undefined) {
    form.value.code = patch.code;
  }
  if (patch.inputs) {
    form.value.inputs = patch.inputs.map(normalizeInput);
  }
}

function emitFormUpdate() {
  emit('update', {
    ...form.value,
    outputs: null,
  });
}

onMounted(() => {
  if (
    props.data?.outputs != null ||
    !String(props.data?.output_variable || '').trim()
  ) {
    emitFormUpdate();
  }
});
</script>

<template>
  <div>
    <ElForm label-position="top" size="small" class="space-y-4">
      <ElAlert type="info" :closable="false" show-icon>
        <template #title>
          <span class="text-xs font-medium">{{
            $t('ai-platform.workflow.panels.code.cautionWarning')
          }}</span>
        </template>
      </ElAlert>

      <ElFormItem :label="$t('ai-platform.workflow.panels.common.nodeName')">
        <ElInput
          v-model="form.label"
          :placeholder="$t('ai-platform.workflow.panels.code.placeholder')"
        />
      </ElFormItem>

      <ElFormItem :label="$t('ai-platform.workflow.panels.code.timeout')">
        <ElInputNumber
          v-model="form.timeout"
          :min="1"
          :max="300"
          class="w-full"
        />
      </ElFormItem>

      <div>
        <div class="mb-2 flex items-center justify-between">
          <span class="text-foreground text-xs">{{
            $t('ai-platform.workflow.panels.code.codePython')
          }}</span>
          <ElButton link type="primary" @click="codeEditorVisible = true">
            <Maximize2 class="mr-1 size-4" />
            {{ $t('ai-platform.workflow.panels.code.openCodeEditor') }}
          </ElButton>
        </div>

        <button
          type="button"
          class="border-border bg-muted hover:border-primary/40 w-full rounded-lg border px-3 py-3 text-left transition-colors"
          @click="codeEditorVisible = true"
        >
          <pre
            v-if="hasCode"
            class="text-foreground max-h-28 overflow-hidden whitespace-pre-wrap font-mono text-xs leading-5"
          >{{ codePreview }}</pre>
          <span v-else class="text-muted-foreground text-xs">
            {{ $t('ai-platform.workflow.panels.code.codePreviewEmpty') }}
          </span>
        </button>

        <div
          class="text-muted-foreground mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs"
        >
          <span>{{ $t('ai-platform.workflow.panels.code.inputsHint') }}</span>
          <span v-if="inputCount > 0">
            {{
              $t('ai-platform.workflow.panels.code.inputCountHint', {
                count: inputCount,
              })
            }}
          </span>
        </div>
      </div>

      <ElFormItem :label="$t('ai-platform.workflow.panels.common.outputVarName')">
        <ElInput v-model="form.output_variable" placeholder="result" />
        <div class="text-muted-foreground mt-1 text-xs">
          {{ $t('ai-platform.workflow.panels.code.outputResultHint') }}
        </div>
      </ElFormItem>
    </ElForm>

    <CodeEditorDialog
      v-model="codeEditorVisible"
      :data="{
        code: form.code,
        inputs: form.inputs,
        output_variable: form.output_variable,
        timeout: form.timeout,
      }"
      :node-id="nodeId"
      @update="handleEditorUpdate"
    />
  </div>
</template>
