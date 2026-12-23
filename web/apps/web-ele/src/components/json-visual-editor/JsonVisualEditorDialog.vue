<script lang="ts" setup>
import type {
  JsonVisualEditorDialogEmits,
  JsonVisualEditorDialogProps,
} from './types';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import { ElMessage } from 'element-plus';

import { ZqDialog } from '#/components/zq-dialog';

import JsonVisualEditor from './JsonVisualEditor.vue';
import { deepCloneJson } from './utils';

defineOptions({
  name: 'JsonVisualEditorDialog',
});

const props = withDefaults(defineProps<JsonVisualEditorDialogProps>(), {
  value: undefined,
  title: '',
  width: '900px',
  height: '360px',
  minHeight: '240px',
  readonly: false,
  rootAsObject: false,
  defaultMode: 'visual',
});

const emit = defineEmits<JsonVisualEditorDialogEmits>();

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
});

const dialogTitle = computed(
  () => props.title || $t('common.jsonVisualEditor.dialogTitle'),
);

function resolveInitialValue(value: unknown): unknown {
  if (value === undefined) {
    return props.rootAsObject ? {} : null;
  }
  return deepCloneJson(value);
}

const localValue = ref<unknown>(resolveInitialValue(props.value));
const editorRef = ref<InstanceType<typeof JsonVisualEditor> | null>(null);

watch(
  () => props.modelValue,
  (open) => {
    if (open) {
      localValue.value = resolveInitialValue(props.value);
    }
  },
);

function handleConfirm() {
  const result = editorRef.value?.tryGetValue();
  if (!result) {
    ElMessage.warning($t('common.jsonVisualEditor.confirmInvalid'));
    return;
  }
  if (!result.ok) {
    ElMessage.warning(
      result.error || $t('common.jsonVisualEditor.confirmInvalid'),
    );
    return;
  }
  emit('update:value', result.value);
  emit('confirm', result.value);
  visible.value = false;
}

function handleCancel() {
  emit('cancel');
  visible.value = false;
}
</script>

<template>
  <ZqDialog
    v-model="visible"
    :title="dialogTitle"
    :width="width"
    :show-footer="true"
    :show-confirm-button="!readonly"
    :confirm-text="$t('common.jsonVisualEditor.confirm')"
    :cancel-text="$t('common.jsonVisualEditor.cancel')"
    @confirm="handleConfirm"
    @cancel="handleCancel"
  >
    <div class="json-visual-editor-dialog__body">
      <JsonVisualEditor
        ref="editorRef"
        v-model="localValue"
        :height="height"
        :min-height="minHeight"
        :default-mode="defaultMode"
        :readonly="readonly"
        :root-as-object="rootAsObject"
        visual-max-height="520px"
      />
    </div>
  </ZqDialog>
</template>

<style scoped>
.json-visual-editor-dialog__body {
  min-height: 360px;
}
</style>
