<script setup lang="ts">

import type { CustomPageConfig } from './types';



import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue';



import { BookOpen, PanelLeft, PanelRight } from '@vben/icons';

import { $t } from '@vben/locales';



import { ReadingLamp, RefreshRight } from '@element-plus/icons-vue';

import { v4 as uuidv4 } from 'uuid';

import { ElButton, ElIcon, ElMessage, ElTooltip } from 'element-plus';



import CustomPageScriptHelpPanel from '#/components/custom-page-design/CustomPageScriptHelpPanel.vue';

import FdFieldComponentDocsDrawer from '#/components/form-design/components/FdFieldComponentDocsDrawer.vue';

import JsScriptAIPanel from '#/components/form-design/components/JsScriptAIPanel.vue';

import ScriptEditorThreeColumnLayout from '#/components/form-design/components/ScriptEditorThreeColumnLayout.vue';

import { CodeEditor, CodeEditorToolbar } from '#/components/zq-form/code-editor';

import type { CodeEditorExpose } from '#/components/zq-form/code-editor/types';

import { useAppContextStore } from '#/store/app-context';



import {

  composeCustomPageScriptDocument,

  mergeScriptPartsIntoCustomPageConfig,

  parseCustomPageScriptDocument,

} from './customPageConfig';

import {
  clearCustomPagePreviewPayload,
  openPagePreviewWindow,
  publishCustomPagePreview,
} from './customPagePreviewSync';

import CustomPageWidgetManagerDrawer from './CustomPageWidgetManagerDrawer.vue';
import {
  getMissingPgWidgetIds,
  provisionMissingPageWidgets,
  toCustomPageWidgetAiInfo,
} from './customPageWidgetUtils';



const props = defineProps<{

  pageConfig: CustomPageConfig;

  pageName?: string;

  pageCode?: string;

}>();



const emit = defineEmits<{

  'update:pageConfig': [config: CustomPageConfig];

}>();



const appContextStore = useAppContextStore();

const localCode = ref('');

const localWidgets = ref([...(props.pageConfig.widgets || [])]);

const leftCollapsed = ref(false);

const rightCollapsed = ref(false);

const leftWidth = ref(320);

const rightWidth = ref(360);

const codeEditorRef = ref<CodeEditorExpose | null>(null);

const codeEditorToolbarRef = ref<InstanceType<typeof CodeEditorToolbar> | null>(null);

const aiPanelRef = ref<InstanceType<typeof JsScriptAIPanel> | null>(null);

const fdFieldDocsVisible = ref(false);

const widgetDrawerVisible = ref(false);

const previewWindow = ref<Window | null>(null);

const previewSessionId = ref('');

const pageWidgetAiList = computed(() => toCustomPageWidgetAiInfo(localWidgets.value));

const missingWidgetIds = computed(() => {
  const parts = parseCustomPageScriptDocument(localCode.value);
  return getMissingPgWidgetIds(parts.templateHtml, localWidgets.value);
});

function syncMissingWidgetsFromTemplate(showMessage = true): string[] {
  const parts = parseCustomPageScriptDocument(localCode.value);
  const { widgets, createdIds } = provisionMissingPageWidgets(
    parts.templateHtml,
    localWidgets.value,
  );
  if (createdIds.length) {
    localWidgets.value = widgets;
    if (showMessage) {
      ElMessage.success(
        $t('page-manager.customPage.widgetsAutoCreated', {
          ids: createdIds.join(', '),
        }),
      );
    }
  }
  return createdIds;
}



function syncLocalFromProps(config: CustomPageConfig) {

  localCode.value = composeCustomPageScriptDocument(config);

  localWidgets.value = [...(config.widgets || [])];

}



function emitMergedConfig() {

  const parts = parseCustomPageScriptDocument(localCode.value);

  emit(

    'update:pageConfig',

    mergeScriptPartsIntoCustomPageConfig(

      { ...props.pageConfig, widgets: localWidgets.value },

      parts,

    ),

  );

}



onMounted(() => {

  syncLocalFromProps(props.pageConfig);

});



watch(localCode, () => {

  emitMergedConfig();

});



watch(localWidgets, () => {

  emitMergedConfig();

}, { deep: true });



function buildPreviewPayload() {

  const parts = parseCustomPageScriptDocument(localCode.value);

  return mergeScriptPartsIntoCustomPageConfig(

    { ...props.pageConfig, widgets: localWidgets.value },

    parts,

  );

}



function openPreview() {

  syncMissingWidgetsFromTemplate();

  if (!previewSessionId.value) {

    previewSessionId.value = uuidv4();

  }

  publishCustomPagePreview(previewSessionId.value, {

    pageType: 'custom',

    pageConfig: buildPreviewPayload(),

    pageCode: props.pageCode,

    pageName: props.pageName,

  });

  previewWindow.value = openPagePreviewWindow(

    appContextStore.getContextPath.bind(appContextStore),

    previewSessionId.value,

    previewWindow.value,

  );

}



function refreshPreview() {

  syncMissingWidgetsFromTemplate(false);

  if (!previewSessionId.value) {

    openPreview();

    return;

  }

  publishCustomPagePreview(previewSessionId.value, {

    pageType: 'custom',

    pageConfig: buildPreviewPayload(),

    pageCode: props.pageCode,

    pageName: props.pageName,

  });

  if (previewWindow.value && !previewWindow.value.closed) {

    previewWindow.value.focus();

  } else {

    previewWindow.value = openPagePreviewWindow(

      appContextStore.getContextPath.bind(appContextStore),

      previewSessionId.value,

    );

  }

  ElMessage.success($t('page-manager.customPage.refreshPreviewSuccess'));

}



function handleApplyAiDocument(doc: string) {

  localCode.value = doc;

  nextTick(() => syncMissingWidgetsFromTemplate());

}



function insertSnippet(snippet: string) {

  localCode.value += snippet;

}



function applyDemo(document: string, mode: 'append' | 'replace') {

  localCode.value =

    mode === 'replace' ? document : `${localCode.value}\n${document}\n`;

}

function handleInsertTemplate(document: string) {
  applyDemo(document, 'append');
}



function handleEditorResize() {

  nextTick(() => codeEditorRef.value?.refreshLayout());

}



onBeforeUnmount(() => {

  if (previewSessionId.value) {

    clearCustomPagePreviewPayload(previewSessionId.value);

  }

});

</script>



<template>

  <div class="custom-page-editor-workspace flex h-full min-h-0 flex-col overflow-hidden bg-[var(--el-bg-color-page)] p-3">

    <ScriptEditorThreeColumnLayout

      v-model:left-collapsed="leftCollapsed"

      v-model:right-collapsed="rightCollapsed"

      v-model:left-width="leftWidth"

      v-model:right-width="rightWidth"

      class="h-full min-h-0 w-full"

      @resize="handleEditorResize"

    >

      <template #left>

        <CustomPageScriptHelpPanel
          :page-widgets="pageWidgetAiList"
          @insert="insertSnippet"
          @apply-demo="applyDemo"
        />

      </template>



      <template #center>

        <div class="flex h-full min-h-0 flex-col overflow-hidden">

          <div class="bg-background mx-2 flex flex-shrink-0 items-center gap-1 rounded-lg px-2 py-1">

            <ElTooltip

              :content="

                leftCollapsed

                  ? $t('form-design.jsScriptEditor.expandHelpPanel')

                  : $t('form-design.jsScriptEditor.collapseHelpPanel')

              "

              placement="bottom"

            >

              <ElButton size="small" link @click="leftCollapsed = !leftCollapsed">

                <PanelLeft

                  class="h-4 w-4 transition-transform duration-300"

                  :class="leftCollapsed ? 'rotate-180' : ''"

                />

              </ElButton>

            </ElTooltip>



            <ElTooltip

              :content="$t('page-manager.customPage.componentDocsOpen')"

              placement="bottom"

            >

              <ElButton size="small" link @click="fdFieldDocsVisible = true">

                <BookOpen class="h-4 w-4" />

              </ElButton>

            </ElTooltip>



            <ElButton size="small" link @click="widgetDrawerVisible = true">

              {{ $t('page-manager.customPage.widgetManager') }}

            </ElButton>



            <CodeEditorToolbar

              ref="codeEditorToolbarRef"

              :editor-ref="codeEditorRef"

              :code="localCode"

              @clear="localCode = ''"

            />



            <div class="min-w-0 flex-1" />



            <ElTooltip :content="$t('page-manager.customPage.openPreview')" placement="bottom">

              <ElButton size="small" link @click="openPreview">

                <ElIcon :size="16"><ReadingLamp /></ElIcon>

              </ElButton>

            </ElTooltip>



            <ElTooltip :content="$t('page-manager.customPage.refreshPreview')" placement="bottom">

              <ElButton size="small" link @click="refreshPreview">

                <ElIcon :size="16"><RefreshRight /></ElIcon>

              </ElButton>

            </ElTooltip>



            <ElTooltip

              :content="

                rightCollapsed

                  ? $t('form-design.jsScriptEditor.expandAiPanel')

                  : $t('form-design.jsScriptEditor.collapseAiPanel')

              "

              placement="bottom"

            >

              <ElButton size="small" link @click="rightCollapsed = !rightCollapsed">

                <PanelRight

                  class="h-4 w-4 transition-transform duration-300"

                  :class="rightCollapsed ? '' : 'rotate-180'"

                />

              </ElButton>

            </ElTooltip>

          </div>



          <div class="min-h-0 flex-1 overflow-hidden px-2 pt-2">

            <CodeEditor

              ref="codeEditorRef"

              v-model="localCode"

              language="html"

              height="100%"

              class="h-full min-h-0"

              :placeholder="$t('page-manager.customPage.editorPlaceholder')"

            />

          </div>

        </div>

      </template>



      <template #right>

        <JsScriptAIPanel

          ref="aiPanelRef"

          scenario="custom_page"

          :fields="[]"

          :current-script="localCode"

          :form-name="pageName"

          :form-code="pageCode"

          block-label="custom-page"

          :page-widgets="pageWidgetAiList"

          @apply-script="handleApplyAiDocument"

        />

      </template>

    </ScriptEditorThreeColumnLayout>



    <FdFieldComponentDocsDrawer v-model="fdFieldDocsVisible" page-mode @insert="insertSnippet" />

    <CustomPageWidgetManagerDrawer
      v-model="widgetDrawerVisible"
      :widgets="localWidgets"
      :missing-widget-ids="missingWidgetIds"
      @update:widgets="localWidgets = $event"
      @insert-template="handleInsertTemplate"
      @sync-missing="syncMissingWidgetsFromTemplate()"
    />

  </div>

</template>

