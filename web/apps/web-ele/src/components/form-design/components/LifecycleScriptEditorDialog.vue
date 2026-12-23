<script setup lang="ts">
import type { FormLifecycleEvent } from '../store/formDesignStore';

import { computed, ref, watch } from 'vue';

import { $t } from '@vben/locales';

import type {
  JsScriptFieldInfo,
  JsScriptFieldRole,
} from '../utils/jsScriptScenario';
import JsScriptAIPanel from './JsScriptAIPanel.vue';
import JsScriptEditorShell from './JsScriptEditorShell.vue';
import JsScriptHelpPanel from './JsScriptHelpPanel.vue';

const props = withDefaults(
  defineProps<{
    currentField?: string;
    fields: JsScriptFieldInfo[];
    lifecycleEvent?: FormLifecycleEvent;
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
    ? $t('form-design.jsScriptEditor.titles.formLifecycleCallback')
    : $t('form-design.jsScriptEditor.titles.formLifecycle'),
);

const placeholder = computed(() =>
  props.scriptField === 'callbackScript'
    ? $t('form-design.formLifecycle.scriptEditor.placeholderCallback')
    : $t('form-design.formLifecycle.scriptEditor.placeholder'),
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
        scenario="form_lifecycle"
        :fields="fields"
        :current-field="currentField"
        :lifecycle-event="lifecycleEvent"
        :script-field="scriptField"
        @insert-field="handleInsertField"
      />
    </template>

    <template #right>
      <JsScriptAIPanel
        ref="aiPanelRef"
        scenario="form_lifecycle"
        :current-script="localCode"
        :fields="fields"
        :lifecycle-event="lifecycleEvent"
        :script-field="scriptField"
        @apply-script="handleApplyScript"
      />
    </template>
  </JsScriptEditorShell>
</template>
