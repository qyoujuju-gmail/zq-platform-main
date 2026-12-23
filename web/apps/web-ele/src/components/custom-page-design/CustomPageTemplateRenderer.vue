<script setup lang="ts">
import type { DashboardWidget } from '#/components/dashboard-design/store/dashboardDesignStore';
import type { ScriptTemplateNode } from '#/components/form-design/utils/parseScriptTemplate';

import { computed, provide } from 'vue';

import { ElAlert } from 'element-plus';

import { collectSchemasFromTemplateNodes } from '#/components/form-design/utils/parseScriptTemplate';

import CustomPageTemplateNodeList from './CustomPageTemplateNodeList.vue';

defineOptions({ name: 'CustomPageTemplateRenderer' });

const props = withDefaults(
  defineProps<{
    nodes: ScriptTemplateNode[];
    parseErrors?: string[];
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
    nested?: boolean;
  }>(),
  {
    nested: false,
    widgets: () => [],
    isDesignMode: false,
  },
);

const allSchemas = computed(() => collectSchemasFromTemplateNodes(props.nodes));

provide(
  'codeGeneratorFormItems',
  computed(() => allSchemas.value),
);

const sharedItemProps = computed(() => ({
  modelValue: props.modelValue,
  rootModel: props.rootModel || props.modelValue,
  formCode: props.formCode,
  editId: props.editId,
  formReadonly: props.formReadonly,
  previewMode: props.previewMode,
  fieldPermissions: props.fieldPermissions,
  isEdit: props.isEdit,
  widgets: props.widgets,
  isDesignMode: props.isDesignMode,
  widgetRefreshKeys: props.widgetRefreshKeys,
  globalParams: props.globalParams,
  globalParamsVersion: props.globalParamsVersion,
}));
</script>

<template>
  <component :is="nested ? 'template' : 'div'" class="custom-page-template-renderer">
    <ElAlert
      v-for="(err, idx) in parseErrors || []"
      :key="`err-${idx}`"
      type="error"
      :closable="false"
      show-icon
      class="mb-2"
      :title="err"
    />
    <CustomPageTemplateNodeList :nodes="nodes" v-bind="sharedItemProps" />
  </component>
</template>
