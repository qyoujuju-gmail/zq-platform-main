<script setup lang="ts">
import { provide, ref } from 'vue';

import AttributePanel from '#/components/form-design/components/AttributePanel.vue';
import DesignCanvas from '#/components/form-design/components/DesignCanvas.vue';
import MaterialPanel from '#/components/form-design/components/MaterialPanel.vue';
import {
  FORM_DESIGN_ACTIVE_ID_KEY,
  FORM_DESIGN_CONF_KEY,
  FORM_DESIGN_HISTORY_KEY,
  FORM_DESIGN_PANEL_STATE_KEY,
  type FormAIPreviewContext,
} from '#/components/form-design/composables/formDesignContext';

const LEFT_PANEL_WIDTH = 288;
const RIGHT_PANEL_WIDTH = 336;

const props = defineProps<{
  previewContext: FormAIPreviewContext;
  formCode?: string;
  formName?: string;
  formDbConfig?: string;
}>();

provide(FORM_DESIGN_CONF_KEY, props.previewContext.formConf);
provide(FORM_DESIGN_ACTIVE_ID_KEY, props.previewContext.activeId);
provide(FORM_DESIGN_HISTORY_KEY, props.previewContext.history);

const leftPanelCollapsed = ref(false);
const rightPanelCollapsed = ref(false);
const previewMode = ref<'mobile' | 'pc'>('pc');

const panelState = {
  leftPanelCollapsed,
  rightPanelCollapsed,
  previewMode,
  toggleLeftPanel: () => {
    leftPanelCollapsed.value = !leftPanelCollapsed.value;
  },
  toggleRightPanel: () => {
    rightPanelCollapsed.value = !rightPanelCollapsed.value;
  },
  togglePreviewMode: () => {
    previewMode.value = previewMode.value === 'pc' ? 'mobile' : 'pc';
  },
};

provide(FORM_DESIGN_PANEL_STATE_KEY, panelState);
</script>

<template>
  <div
    class="form-ai-designer-preview bg-background-deep flex h-full w-full overflow-hidden rounded-lg"
    :class="leftPanelCollapsed && rightPanelCollapsed ? 'gap-0' : 'gap-3'"
  >
    <div
      class="h-full flex-shrink-0 overflow-hidden transition-[width] duration-300 ease-in-out"
      :style="{
        width: leftPanelCollapsed ? '0px' : `${LEFT_PANEL_WIDTH}px`,
      }"
    >
      <div class="h-full" :style="{ width: `${LEFT_PANEL_WIDTH}px` }">
        <MaterialPanel />
      </div>
    </div>

    <div class="relative h-full min-w-0 flex-1 overflow-hidden">
      <DesignCanvas
        embedded
        :form-code="formCode"
        :form-name="formName"
        :enable-ai-generate="false"
      />
    </div>

    <div
      class="h-full flex-shrink-0 overflow-hidden transition-[width] duration-300 ease-in-out"
      :style="{
        width: rightPanelCollapsed ? '0px' : `${RIGHT_PANEL_WIDTH}px`,
      }"
    >
      <div class="h-full" :style="{ width: `${RIGHT_PANEL_WIDTH}px` }">
        <AttributePanel
          :form-code="formCode"
          :form-name="formName"
          :form-db-config="formDbConfig"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.form-ai-designer-preview {
  height: 100%;
}
</style>
