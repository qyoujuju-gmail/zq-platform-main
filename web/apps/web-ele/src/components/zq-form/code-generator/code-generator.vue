<script lang="ts" setup>
import type { CodeGeneratorEmits, CodeGeneratorProps } from './types';

import { computed, inject, onMounted, ref, watch, type ComputedRef } from 'vue';

import { $t } from '@vben/locales';

import { ElButton, ElInput, ElMessage } from 'element-plus';

import { generateCodeApi, previewCodeApi } from '#/api/core/code-generator';
import { buildFieldLabelsMap } from '#/components/form-design/utils/codeCompositionHelpers';
import type { FormItemSchema } from '#/components/form-design/store/formDesignStore';

import {
  getSegmentDependencyFields,
  isV2Rule,
  resolveGenerateTrigger,
} from './types';

defineOptions({
  name: 'CodeGenerator',
});

const props = withDefaults(defineProps<CodeGeneratorProps>(), {
  prefix: '',
  separator: '',
  generateMode: 'date_seq',
  dateFormat: 'YYYYMMDD',
  seqLength: 4,
  seqResetRule: 'daily',
  randomLength: 6,
  customTemplate: '',
  businessType: 'default',
  disabled: true,
  readonly: true,
  placeholder: '',
  generateOnMount: true,
  isEdit: false,
  ruleVersion: 1,
  segments: () => [],
  formData: () => ({}),
  generateTrigger: undefined,
  reservedEnabled: true,
  designMode: false,
  previewMode: false,
  fieldLabels: () => ({}),
});

const emit = defineEmits<CodeGeneratorEmits>();

const injectedFormItems = inject<ComputedRef<FormItemSchema[]>>(
  'codeGeneratorFormItems',
  computed(() => []),
);

const codeValue = ref('');
const loading = ref(false);
const hasGenerated = ref(false);
const lastDepsSignature = ref('');

const effectivePlaceholder = computed(
  () => props.placeholder || $t('form-design.codeGenerator.autoPlaceholder'),
);

const effectiveTrigger = computed(() =>
  resolveGenerateTrigger(props as Record<string, any>),
);

const dependencyFields = computed(() =>
  getSegmentDependencyFields(props.segments || []),
);

const depsSignature = computed(() =>
  dependencyFields.value
    .map((field) => {
      const val = props.formData?.[field];
      return `${field}:${JSON.stringify(val ?? '')}`;
    })
    .join('|'),
);

const depsReady = computed(() => {
  if (dependencyFields.value.length === 0) return true;
  const data = props.formData || {};
  return dependencyFields.value.every((field) => {
    const val = data[field];
    if (val === null || val === undefined || val === '') return false;
    if (Array.isArray(val) && val.length === 0) return false;
    return true;
  });
});

/** 打开表单/提交时自动生成，不展示「系统自动生成」类占位提示 */
const inputPlaceholder = computed(() => {
  if (effectiveTrigger.value === 'on_mount') return '';
  if (effectiveTrigger.value === 'on_submit') return '';
  if (effectiveTrigger.value === 'deps_ready' && depsReady.value) return '';
  return effectivePlaceholder.value;
});

/** 手动生成：只读时仍展示生成按钮；其他模式仅在非只读时展示（可选重新生成） */
const showGenerateButton = computed(() => {
  if (props.designMode) return false;
  if (effectiveTrigger.value === 'manual') {
    return !props.disabled;
  }
  return !props.readonly;
});

const resolvedFieldLabels = computed(() => {
  const fromProps = props.fieldLabels || {};
  if (Object.keys(fromProps).length > 0) return fromProps;
  const items = injectedFormItems.value || [];
  if (!items.length) return {};
  return buildFieldLabelsMap(items, props.formData || {});
});

const canAutoGenerate = computed(() => {
  if (props.designMode || props.isEdit) return false;
  if (effectiveTrigger.value === 'manual') return false;
  if (effectiveTrigger.value === 'on_submit') return false;
  if (effectiveTrigger.value === 'on_mount') return true;
  return depsReady.value;
});

async function generateLegacyCode() {
  const response = await generateCodeApi({
    rule_version: 1,
    prefix: props.prefix,
    separator: props.separator,
    generate_mode: props.generateMode,
    date_format: props.dateFormat,
    seq_length: props.seqLength,
    seq_reset_rule: props.seqResetRule,
    random_length: props.randomLength,
    custom_template: props.customTemplate,
    business_type: props.businessType,
  });
  return response?.code || '';
}

async function generateV2Code() {
  if (props.previewMode) {
    const response = await previewCodeApi({
      segments: props.segments || [],
      separator: props.separator || '',
      form_context: props.formData || {},
      field_labels: resolvedFieldLabels.value,
    });
    if (response.incomplete) {
      return '';
    }
    return response?.code || '';
  }

  if (!props.formCode || !props.fieldCode) {
    throw new Error('formCode/fieldCode required');
  }
  const response = await generateCodeApi({
    rule_version: 2,
    segments: props.segments || [],
    form_code: props.formCode,
    field_code: props.fieldCode,
    separator: props.separator || '',
    form_context: props.formData || {},
    field_labels: resolvedFieldLabels.value,
    reserved_enabled: props.reservedEnabled !== false,
  });
  if (response.incomplete) {
    return '';
  }
  return response?.code || '';
}

const generateCode = async () => {
  if (loading.value || props.designMode) return;

  if (isV2Rule(props as Record<string, any>)) {
    if (!depsReady.value && effectiveTrigger.value === 'deps_ready') {
      return;
    }
  }

  loading.value = true;

  try {
    const code = isV2Rule(props as Record<string, any>)
      ? await generateV2Code()
      : await generateLegacyCode();

    if (code) {
      codeValue.value = code;
      hasGenerated.value = true;
      lastDepsSignature.value = depsSignature.value;
      emit('update:modelValue', code);
      emit('change', code);
    }
  } catch (error) {
    console.error('生成编码失败:', error);
    ElMessage.error($t('form-design.codeGenerator.generateFailed'));
  } finally {
    loading.value = false;
  }
};

function resetGeneratedState() {
  hasGenerated.value = false;
  codeValue.value = '';
  emit('update:modelValue', '');
}

function tryAutoGenerate() {
  if (!canAutoGenerate.value) return;
  if (loading.value) return;
  if (props.modelValue && hasGenerated.value && lastDepsSignature.value === depsSignature.value) {
    return;
  }
  if (
    hasGenerated.value &&
    effectiveTrigger.value === 'deps_ready' &&
    lastDepsSignature.value !== depsSignature.value
  ) {
    resetGeneratedState();
  }
  if (!props.modelValue || !hasGenerated.value) {
    generateCode();
  }
}

watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal !== undefined && newVal !== codeValue.value) {
      codeValue.value = newVal || '';
      if (newVal) {
        hasGenerated.value = true;
        lastDepsSignature.value = depsSignature.value;
      }
    }
  },
  { immediate: true },
);

watch(
  () => [depsSignature.value, depsReady.value, effectiveTrigger.value, props.isEdit],
  () => {
    if (
      effectiveTrigger.value === 'deps_ready' ||
      effectiveTrigger.value === 'on_mount'
    ) {
      tryAutoGenerate();
    }
  },
);

onMounted(() => {
  if (props.designMode) {
    if (
      effectiveTrigger.value === 'on_mount' ||
      effectiveTrigger.value === 'on_submit'
    ) {
      codeValue.value = '';
    } else {
      codeValue.value = effectivePlaceholder.value;
    }
    return;
  }

  if (props.modelValue) {
    codeValue.value = props.modelValue;
    hasGenerated.value = true;
    lastDepsSignature.value = depsSignature.value;
    return;
  }

  if (props.generateOnMount !== false) {
    tryAutoGenerate();
  }
});

defineExpose({
  generateCode,
});
</script>

<template>
  <div class="code-generator-wrapper flex items-center gap-2">
    <ElInput
      v-model="codeValue"
      :placeholder="inputPlaceholder"
      :disabled="disabled"
      :readonly="readonly || designMode"
      class="flex-1"
    />
    <ElButton
      v-if="showGenerateButton"
      type="primary"
      :loading="loading"
      :disabled="disabled"
      @click="generateCode"
    >
      {{ $t('form-design.codeGenerator.generate') }}
    </ElButton>
  </div>
</template>

<style scoped>
.code-generator-wrapper {
  width: 100%;
}
</style>
