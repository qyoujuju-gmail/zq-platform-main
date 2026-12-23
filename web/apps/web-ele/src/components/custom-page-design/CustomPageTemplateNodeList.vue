<script setup lang="ts">
import type { FormItemSchema } from '#/components/form-design/store/formDesignStore';
import type { DashboardWidget } from '#/components/dashboard-design/store/dashboardDesignStore';
import type { ScriptTemplateNode } from '#/components/form-design/utils/parseScriptTemplate';

import { computed } from 'vue';

import { $t } from '@vben/locales';

import WidgetRenderer from '#/components/dashboard-design/components/WidgetRenderer.vue';
import PreviewItem from '#/components/form-design/components/PreviewItem.vue';
import ScriptTemplateIcon from '#/components/form-design/components/ScriptTemplateIcon.vue';
import CustomPageTemplateNodeList from '#/components/custom-page-design/CustomPageTemplateNodeList.vue';

defineOptions({ name: 'CustomPageTemplateNodeList' });

const props = defineProps<{
  nodes: ScriptTemplateNode[];
  modelValue: Record<string, any>;
  rootModel?: Record<string, any>;
  formCode?: string;
  editId?: string;
  formReadonly?: boolean;
  previewMode?: boolean | 'mobile' | 'pc';
  fieldPermissions?: Record<string, any>;
  isEdit?: boolean;
  widgets?: DashboardWidget[];
  isDesignMode?: boolean;
  widgetRefreshKeys?: Record<string, number>;
  globalParams?: Record<string, any>;
  globalParamsVersion?: number;
}>();

const widgetMap = computed(() => {
  const map = new Map<string, DashboardWidget>();
  for (const widget of props.widgets || []) {
    map.set(widget.i, widget);
  }
  return map;
});

function widgetHostStyle(widgetId: string) {
  const widget = widgetMap.value.get(widgetId);
  const minH = widget?.minH ? Math.max(widget.minH * 8, 240) : 280;
  return { minHeight: `${minH}px` };
}
</script>

<template>
  <template v-for="node in nodes" :key="node.key">
    <div
      v-if="node.kind === 'widget'"
      class="custom-page-widget-host mb-3 w-full"
      :style="widgetHostStyle(node.widgetId)"
    >
      <WidgetRenderer
        v-if="widgetMap.get(node.widgetId)"
        :key="`${node.widgetId}-${widgetRefreshKeys?.[node.widgetId] || 0}`"
        :widget="widgetMap.get(node.widgetId)!"
        :is-design-mode="isDesignMode ?? false"
        :global-params="globalParams"
        :global-params-version="globalParamsVersion"
      />
      <div
        v-else
        class="rounded border border-dashed border-[var(--el-border-color)] p-4 text-sm text-[var(--el-text-color-secondary)]"
      >
        {{ $t('page-manager.customPage.widgetNotFound', { id: node.widgetId }) }}
      </div>
    </div>
    <div
      v-else-if="node.kind === 'html'"
      class="script-template-renderer__html mb-2"
      v-html="node.html ?? node.rawHtml"
    />
    <ScriptTemplateIcon
      v-else-if="node.kind === 'icon'"
      :icon="node.icon"
      :class-name="node.className"
      :size="node.size"
      :color="node.color"
      class="script-template-renderer__icon inline-flex align-middle"
    />
    <component
      :is="node.tag"
      v-else-if="node.kind === 'wrapper'"
      v-bind="node.attrs"
    >
      <CustomPageTemplateNodeList
        :nodes="node.children"
        :model-value="modelValue"
        :root-model="rootModel || modelValue"
        :form-code="formCode"
        :edit-id="editId"
        :form-readonly="formReadonly"
        :preview-mode="previewMode"
        :field-permissions="fieldPermissions"
        :is-edit="isEdit"
        :widgets="widgets"
        :is-design-mode="isDesignMode"
        :widget-refresh-keys="widgetRefreshKeys"
        :global-params="globalParams"
        :global-params-version="globalParamsVersion"
      />
    </component>
    <PreviewItem
      v-else
      :item="node.schema as FormItemSchema"
      :model-value="modelValue"
      :root-model="rootModel || modelValue"
      :form-code="formCode"
      :edit-id="editId"
      :form-readonly="formReadonly"
      :preview-mode="previewMode"
      :field-permissions="fieldPermissions"
      :is-edit="isEdit"
    />
  </template>
</template>

<style scoped>
.script-template-renderer__html :deep(p) {
  margin: 0.25em 0;
}
</style>
