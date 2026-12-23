<script setup lang="ts">
import type { ListButtonEvent } from '../types/list-button-hook';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import type {
  JsScriptFieldInfo,
  JsScriptFieldRole,
} from '#/components/form-design/utils/jsScriptScenario';
import JsScriptAIPanel from '#/components/form-design/components/JsScriptAIPanel.vue';
import JsScriptEditorShell from '#/components/form-design/components/JsScriptEditorShell.vue';
import JsScriptHelpPanel from '#/components/form-design/components/JsScriptHelpPanel.vue';

const props = withDefaults(
  defineProps<{
    buttonEvent?: ListButtonEvent;
    fields: JsScriptFieldInfo[];
    modelValue: string;
    scriptField?: JsScriptFieldRole;
  }>(),
  {
    scriptField: 'script',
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
  props.scriptField === 'callbackScript'
    ? $t('form-design.jsScriptEditor.titles.listButtonHookCallback')
    : $t('form-design.jsScriptEditor.titles.listButtonHook'),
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
    @confirm="handleConfirm"
    @closed="handleClosed"
  >
    <template #left>
      <JsScriptHelpPanel
        scenario="list_button_hook"
        :fields="fields"
        :button-event="buttonEvent"
        :script-field="scriptField"
        @insert-field="handleInsertField"
      />
    </template>

    <template #right>
      <JsScriptAIPanel
        ref="aiPanelRef"
        scenario="list_button_hook"
        :current-script="localCode"
        :fields="fields"
        :button-event="buttonEvent"
        :script-field="scriptField"
        @apply-script="handleApplyScript"
      />
    </template>
  </JsScriptEditorShell>
</template>
