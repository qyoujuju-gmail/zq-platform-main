<script setup lang="ts">
import type { FormItemSchema } from '../store/formDesignStore';
import type { ScriptTemplateNode } from '../utils/parseScriptTemplate';

import PreviewItem from './PreviewItem.vue';
import ScriptTemplateIcon from './ScriptTemplateIcon.vue';
import ScriptTemplateNodeList from './ScriptTemplateNodeList.vue';

defineOptions({ name: 'ScriptTemplateNodeList' });

defineProps<{
  nodes: ScriptTemplateNode[];
  modelValue: Record<string, any>;
  rootModel?: Record<string, any>;
  formCode?: string;
  editId?: string;
  formReadonly?: boolean;
  previewMode?: boolean | 'mobile' | 'pc';
  fieldPermissions?: Record<string, any>;
  isEdit?: boolean;
}>();
</script>

<template>
  <template v-for="node in nodes" :key="node.key">
    <div
      v-if="node.kind === 'html'"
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
      <ScriptTemplateNodeList
        :nodes="node.children"
        :model-value="modelValue"
        :root-model="rootModel || modelValue"
        :form-code="formCode"
        :edit-id="editId"
        :form-readonly="formReadonly"
        :preview-mode="previewMode"
        :field-permissions="fieldPermissions"
        :is-edit="isEdit"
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
