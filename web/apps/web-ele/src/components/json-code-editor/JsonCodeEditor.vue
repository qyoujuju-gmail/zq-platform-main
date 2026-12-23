<script lang="ts" setup>
import type { JsonCodeEditorEmits, JsonCodeEditorProps } from './types';

import { computed, ref, watch } from 'vue';

import { CodeEditor } from '#/components/zq-form/code-editor';

defineOptions({
  name: 'JsonCodeEditor',
});

const props = withDefaults(defineProps<JsonCodeEditorProps>(), {
  modelValue: '',
  mode: 'json',
  height: '200px',
  minHeight: '160px',
  placeholder: '{}',
  readonly: false,
  disabled: false,
  showValidation: true,
  lineWrapping: true,
  foldGutter: undefined,
  bracketMatching: undefined,
});

const emit = defineEmits<JsonCodeEditorEmits>();

const errorMessage = ref('');

const isJsonMode = computed(() => props.mode === 'json');

const editorLanguage = computed(() => {
  if (props.language !== undefined) {
    return props.language;
  }
  return isJsonMode.value ? 'json' : '';
});

const enableValidation = computed(
  () => isJsonMode.value && props.showValidation !== false,
);

const enableFoldGutter = computed(() =>
  props.foldGutter === undefined ? isJsonMode.value : props.foldGutter,
);

const enableBracketMatching = computed(() =>
  props.bracketMatching === undefined ? isJsonMode.value : props.bracketMatching,
);

function validateJson(value: string) {
  if (!enableValidation.value) {
    errorMessage.value = '';
    return;
  }

  try {
    if (!value.trim()) {
      errorMessage.value = '';
      emit('valid');
      return;
    }
    JSON.parse(value);
    errorMessage.value = '';
    emit('valid');
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Invalid JSON';
    emit('invalid', errorMessage.value);
  }
}

watch(
  () => props.modelValue,
  (value) => validateJson(value || ''),
  { immediate: true },
);

watch(enableValidation, () => validateJson(props.modelValue || ''));

function handleUpdate(value: string) {
  emit('update:modelValue', value);
  emit('change', value);
  validateJson(value);
}
</script>

<template>
  <div class="json-code-editor">
    <CodeEditor
      :model-value="modelValue"
      :language="editorLanguage"
      :height="height"
      :min-height="minHeight"
      :max-height="maxHeight"
      :placeholder="placeholder"
      :readonly="readonly"
      :disabled="disabled"
      :line-wrapping="lineWrapping"
      :fold-gutter="enableFoldGutter"
      :bracket-matching="enableBracketMatching"
      @update:model-value="handleUpdate"
    />
    <div
      v-if="enableValidation && errorMessage"
      class="text-destructive mt-2 text-xs"
    >
      {{ errorMessage }}
    </div>
  </div>
</template>

<style scoped>
.json-code-editor {
  width: 100%;
}
</style>
