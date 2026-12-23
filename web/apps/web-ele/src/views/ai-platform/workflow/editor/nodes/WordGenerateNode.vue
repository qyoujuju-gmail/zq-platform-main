<script setup lang="ts">
import { computed } from 'vue';

import { FileText } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

const props = defineProps(['selected', 'data', 'id']);

const modeLabel = computed(() => {
  const mode = props.data?.generate_mode || 'markdown';
  const key = `ai-platform.workflow.panels.word_generate.generateModes.${mode}`;
  const translated = $t(key);
  return translated === key ? mode : translated;
});

const filenameLabel = computed(() => {
  return props.data?.filename || 'document.docx';
});
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.word_generate.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="word_generate"
  >
    <template #icon><FileText class="size-5" /></template>
    <template #desc>{{ $t('ai-platform.workflow.nodes.word_generate.desc') }}</template>

    <div class="space-y-1.5 text-xs">
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.word_generate.generateMode') }}</span>
        <span class="text-foreground font-medium">{{ modeLabel }}</span>
      </div>
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.word_generate.filename') }}</span>
        <span class="text-foreground max-w-[140px] truncate font-medium">{{
          filenameLabel
        }}</span>
      </div>
    </div>
  </BaseNode>
</template>
