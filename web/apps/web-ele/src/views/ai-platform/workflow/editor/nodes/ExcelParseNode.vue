<script setup lang="ts">
import { computed } from 'vue';

import { FileSpreadsheet } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

const props = defineProps(['selected', 'data', 'id']);

const parseModeLabel = computed(() => {
  const mode = props.data?.parse_mode || 'table';
  const key = `ai-platform.workflow.panels.excel_parse.parseModes.${mode}`;
  const translated = $t(key);
  return translated === key ? mode : translated;
});

const fileSourceLabel = computed(() => {
  const source = props.data?.file_source || 'file_id';
  const key = `ai-platform.workflow.panels.excel_parse.fileSource${source === 'file_id' ? 'FileId' : source === 'file_url' ? 'Url' : 'Bytes'}`;
  const translated = $t(key);
  return translated === key ? source : translated;
});

const outputModeLabel = computed(() => {
  const mode = props.data?.output_mode || 'rows';
  const key = `ai-platform.workflow.panels.excel_parse.outputModes.${mode}`;
  const translated = $t(key);
  return translated === key ? mode : translated;
});
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.excel_parse.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="excel_parse"
  >
    <template #icon><FileSpreadsheet class="size-5" /></template>
    <template #desc>{{ $t('ai-platform.workflow.nodes.excel_parse.desc') }}</template>

    <div class="space-y-1.5 text-xs">
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.excel_parse.parseMode') }}</span>
        <span class="text-foreground font-medium">{{ parseModeLabel }}</span>
      </div>
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.excel_parse.outputMode') }}</span>
        <span class="text-foreground font-medium">{{ outputModeLabel }}</span>
      </div>
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.panels.excel_parse.fileSource') }}</span>
        <span class="text-foreground font-medium">{{ fileSourceLabel }}</span>
      </div>
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.excel_parse.sheet') }}</span>
        <span class="text-foreground font-medium">{{ data.sheet || 'first' }}</span>
      </div>
    </div>
  </BaseNode>
</template>
