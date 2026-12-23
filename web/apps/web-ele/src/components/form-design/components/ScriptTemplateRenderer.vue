<script setup lang="ts">
import type { ScriptTemplateNode } from '../utils/parseScriptTemplate';

import { computed, inject, provide } from 'vue';

import { ElAlert } from 'element-plus';

import ScriptTemplateNodeList from './ScriptTemplateNodeList.vue';
import { collectSchemasFromTemplateNodes } from '../utils/parseScriptTemplate';

defineOptions({ name: 'ScriptTemplateRenderer' });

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
    /** 嵌套调用时不重复包裹外层容器 */
    nested?: boolean;
  }>(),
  {
    nested: false,
  },
);

const allSchemas = computed(() => collectSchemasFromTemplateNodes(props.nodes));

const parentFormItems = inject<any>('codeGeneratorFormItems', null);

provide(
  'codeGeneratorFormItems',
  computed(() => {
    const parent = parentFormItems
      ? ((parentFormItems as any).value ?? parentFormItems)
      : null;
    if (Array.isArray(parent) && parent.length) return parent;
    return allSchemas.value;
  }),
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
}));
</script>

<template>
  <component :is="nested ? 'template' : 'div'" class="script-template-renderer">
    <ElAlert
      v-for="(err, idx) in parseErrors || []"
      :key="`err-${idx}`"
      type="error"
      :closable="false"
      show-icon
      class="mb-2"
      :title="err"
    />
    <ScriptTemplateNodeList :nodes="nodes" v-bind="sharedItemProps" />
  </component>
</template>
