<script setup lang="ts">
import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import type {
  ButtonScriptMode,
  JsScriptFieldInfo,
} from '../utils/jsScriptScenario';
import JsScriptAIPanel from './JsScriptAIPanel.vue';
import JsScriptEditorShell from './JsScriptEditorShell.vue';
import JsScriptHelpPanel from './JsScriptHelpPanel.vue';

const props = withDefaults(
  defineProps<{
    currentField?: string;
    fields: JsScriptFieldInfo[];
    modelValue: string;
    scriptMode?: ButtonScriptMode;
  }>(),
  {
    scriptMode: 'action',
  },
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
  (e: 'confirm', value: string): void;
}>();

const shellRef = ref<InstanceType<typeof JsScriptEditorShell> | null>(null);
const aiPanelRef = ref<InstanceType<typeof JsScriptAIPanel> | null>(null);
const localCode = ref('');

const dialogTitle = computed(() =>
  props.scriptMode === 'callback'
    ? $t('form-design.jsScriptEditor.titles.buttonActionCallback')
    : $t('form-design.jsScriptEditor.titles.buttonAction'),
);

const placeholder = computed(() =>
  props.scriptMode === 'callback'
    ? $t('form-design.attribute.buttonDataSourceScriptPlaceholder')
    : $t('form-design.attribute.buttonScriptPlaceholder'),
);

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
    :title="dialogTitle"
    language="javascript"
    :placeholder="placeholder"
    @confirm="handleConfirm"
    @closed="handleClosed"
  >
    <template #left>
      <JsScriptHelpPanel
        scenario="button_action"
        :fields="fields"
        :current-field="currentField"
        :button-script-mode="scriptMode"
        @insert-field="handleInsertField"
      />
    </template>

    <template #right>
      <JsScriptAIPanel
        ref="aiPanelRef"
        scenario="button_action"
        :current-script="localCode"
        :fields="fields"
        :button-script-mode="scriptMode"
        @apply-script="handleApplyScript"
      />
    </template>
  </JsScriptEditorShell>
</template>
