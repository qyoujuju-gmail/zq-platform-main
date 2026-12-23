<script setup lang="ts">
import { ref, watch } from 'vue';

import { $t } from '@vben/locales';

import type { JsScriptFieldInfo } from '../utils/jsScriptScenario';
import JsScriptAIPanel from './JsScriptAIPanel.vue';
import JsScriptEditorShell from './JsScriptEditorShell.vue';
import JsScriptHelpPanel from './JsScriptHelpPanel.vue';

const props = defineProps<{
  modelValue: string;
  fields: JsScriptFieldInfo[];
  currentField?: string;
}>();

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'confirm', value: string): void;
}>();

const shellRef = ref<InstanceType<typeof JsScriptEditorShell> | null>(null);
const aiPanelRef = ref<InstanceType<typeof JsScriptAIPanel> | null>(null);
const localCode = ref('');

const open = () => {
  localCode.value = props.modelValue || '';
  shellRef.value?.open(localCode.value);
};

const handleConfirm = () => {
  emit('update:modelValue', localCode.value);
  emit('confirm', localCode.value);
};

watch(
  () => props.modelValue,
  (val) => {
    if (val !== localCode.value) {
      localCode.value = val || '';
    }
  },
);

function handleInsertField(code: string) {
  localCode.value += code;
  shellRef.value?.setCode(localCode.value);
}

function handleApplyScript(code: string) {
  localCode.value = code;
  shellRef.value?.setCode(code);
}

function handleClosed() {
  aiPanelRef.value?.resetChat();
}

defineExpose({ open });
</script>

<template>
  <JsScriptEditorShell
    ref="shellRef"
    v-model="localCode"
    :title="$t('form-design.jsScriptEditor.titles.fieldCustom')"
    language="javascript"
    :placeholder="$t('form-design.attribute.customScriptPlaceholder')"
    @confirm="handleConfirm"
    @closed="handleClosed"
  >
    <template #left>
      <JsScriptHelpPanel
        scenario="field_custom"
        :fields="fields"
        :current-field="currentField"
        @insert-field="handleInsertField"
      />
    </template>

    <template #right>
      <JsScriptAIPanel
        ref="aiPanelRef"
        scenario="field_custom"
        :current-script="localCode"
        :fields="fields"
        :current-field="currentField"
        @apply-script="handleApplyScript"
      />
    </template>
  </JsScriptEditorShell>
</template>
