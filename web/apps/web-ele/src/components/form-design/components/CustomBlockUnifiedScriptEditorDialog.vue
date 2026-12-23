<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref } from 'vue';

import { $t } from '@vben/locales';

import { v4 as uuidv4 } from 'uuid';
import { ElMessage } from 'element-plus';
import { useAppContextStore } from '#/store/app-context';
import { storeToRefs } from 'pinia';

import type { AIFormTableConfig } from '#/api/online-dev/form-manager';
import { useFormDesignStore } from '../store/formDesignStore';
import { parseCustomBlockScriptDocument } from '../utils/customBlockScriptDocument';
import {
  clearFormDesignPreviewPayload,
  patchCustomBlockInFormConf,
  publishFormDesignPreview,
} from '../utils/formDesignPreviewSync';
import type { JsScriptFieldInfo } from '../utils/jsScriptScenario';
import CustomBlockScriptHelpPanel from './CustomBlockScriptHelpPanel.vue';
import FdFieldComponentDocsDrawer from './FdFieldComponentDocsDrawer.vue';
import JsScriptAIPanel from './JsScriptAIPanel.vue';
import JsScriptEditorShell from './JsScriptEditorShell.vue';

const props = defineProps<{
  fields: JsScriptFieldInfo[];
  tableConfigs?: AIFormTableConfig[];
  formName?: string;
  formCode?: string;
  blockLabel?: string;
  formConf?: Record<string, unknown> | null;
  customBlockItemId?: string;
}>();

const emit = defineEmits<{
  (
    e: 'confirm',
    parts: ReturnType<typeof parseCustomBlockScriptDocument>,
  ): void;
}>();

const shellRef = ref<InstanceType<typeof JsScriptEditorShell> | null>(null);
const aiPanelRef = ref<InstanceType<typeof JsScriptAIPanel> | null>(null);
const fdFieldDocsVisible = ref(false);
const localCode = ref('');
const appContextStore = useAppContextStore();
const formDesignStore = useFormDesignStore();
const { formConf: storeFormConf, activeId } = storeToRefs(formDesignStore);
const previewWindow = ref<Window | null>(null);
const previewSessionId = ref('');

const previewBlockItemId = computed(
  () => props.customBlockItemId || activeId.value || '',
);

const canOpenFormPreview = computed(
  () =>
    (storeFormConf.value?.items?.length ?? 0) > 0 &&
    !!previewBlockItemId.value,
);

const open = (doc?: string) => {
  const nextDoc = doc?.trim() ?? '';
  localCode.value = nextDoc;
  shellRef.value?.open(nextDoc);
};

const handleConfirm = () => {
  emit('confirm', parseCustomBlockScriptDocument(localCode.value));
};

function handleClosed() {
  if (previewSessionId.value) {
    clearFormDesignPreviewPayload(previewSessionId.value);
  }
  aiPanelRef.value?.resetChat();
  previewWindow.value = null;
  previewSessionId.value = '';
}

function insertSnippet(snippet: string) {
  localCode.value += snippet;
  shellRef.value?.setCode(localCode.value);
}

function applyDemo(document: string, mode: 'append' | 'replace') {
  if (mode === 'replace') {
    localCode.value = document;
  } else {
    localCode.value = `${localCode.value.trimEnd()}\n\n${document}`;
  }
  shellRef.value?.setCode(localCode.value);
}

function handleApplyScript(document: string) {
  localCode.value = document;
  shellRef.value?.setCode(document);
}

function buildPreviewPayload() {
  const formConf = JSON.parse(
    JSON.stringify(storeFormConf.value || props.formConf || {}),
  );
  const blockItemId = previewBlockItemId.value;
  if (blockItemId) {
    patchCustomBlockInFormConf(
      formConf,
      blockItemId,
      parseCustomBlockScriptDocument(localCode.value),
    );
  }
  return {
    formConf,
    formCode: props.formCode,
    formName: props.formName,
  };
}

function pushPreviewPayload() {
  if (!previewSessionId.value) {
    previewSessionId.value = uuidv4();
  }
  publishFormDesignPreview(previewSessionId.value, buildPreviewPayload());
}

function handleOpenFormPreview() {
  if (!canOpenFormPreview.value) {
    ElMessage.warning($t('form-design.customBlock.unifiedEditor.previewEmptyForm'));
    return;
  }

  pushPreviewPayload();

  const url = appContextStore.getContextPath(
    `/form-design/preview?sid=${previewSessionId.value}`,
  );
  const windowName = `form-design-preview-${previewSessionId.value}`;

  if (previewWindow.value && !previewWindow.value.closed) {
    previewWindow.value.focus();
    return;
  }

  previewWindow.value = window.open(url, windowName, 'width=1080,height=760');
}

function handleRefreshPreview() {
  if (!canOpenFormPreview.value) {
    ElMessage.warning($t('form-design.customBlock.unifiedEditor.previewEmptyForm'));
    return;
  }

  pushPreviewPayload();

  const url = appContextStore.getContextPath(
    `/form-design/preview?sid=${previewSessionId.value}`,
  );
  const windowName = `form-design-preview-${previewSessionId.value}`;

  if (previewWindow.value && !previewWindow.value.closed) {
    previewWindow.value.focus();
  } else {
    previewWindow.value = window.open(url, windowName, 'width=1080,height=760');
  }

  ElMessage.success($t('form-design.customBlock.unifiedEditor.refreshPreviewSuccess'));
}

function handleOpened() {
  nextTick(() => {
    shellRef.value?.codeEditorRef?.refreshLayout();
  });
}

onBeforeUnmount(() => {
  previewWindow.value = null;
});

defineExpose({ open });
</script>

<template>
  <JsScriptEditorShell
    ref="shellRef"
    v-model="localCode"
    :title="$t('form-design.jsScriptEditor.titles.customBlock')"
    language="html"
    :toolbar-features="{
      fdFieldDocs: true,
      formPreview: true,
      refreshPreview: true,
    }"
    :can-open-form-preview="canOpenFormPreview"
    :copy-empty-key="'form-design.customBlock.unifiedEditor.copyEmpty'"
    :copy-success-key="'form-design.customBlock.unifiedEditor.copySuccess'"
    :copy-failed-key="'form-design.customBlock.unifiedEditor.copyFailed'"
    :clear-confirm-key="'form-design.customBlock.unifiedEditor.clearConfirm'"
    @confirm="handleConfirm"
    @closed="handleClosed"
    @opened="handleOpened"
    @fd-field-docs="fdFieldDocsVisible = true"
    @form-preview="handleOpenFormPreview"
    @refresh-preview="handleRefreshPreview"
  >
    <template #left>
      <CustomBlockScriptHelpPanel
        :fields="fields"
        @insert="insertSnippet"
        @apply-demo="applyDemo"
      />
    </template>

    <template #right>
      <JsScriptAIPanel
        ref="aiPanelRef"
        scenario="custom_block"
        :current-script="localCode"
        :fields="fields"
        :table-configs="tableConfigs"
        :form-name="formName"
        :form-code="formCode"
        :block-label="blockLabel"
        @apply-script="handleApplyScript"
      />
    </template>
  </JsScriptEditorShell>

  <FdFieldComponentDocsDrawer
    v-model="fdFieldDocsVisible"
    @insert="insertSnippet"
  />
</template>
