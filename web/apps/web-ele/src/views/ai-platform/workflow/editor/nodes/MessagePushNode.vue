<script setup lang="ts">
import { computed } from 'vue';

import { Bell } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

const props = defineProps(['selected', 'data', 'id']);

const recipientTypeLabel = computed(() => {
  const type = props.data?.recipientType || 'user';
  if (type === 'variable' || type === 'form_field') {
    return $t('ai-platform.workflow.panels.message_push.recipientTypeVariable');
  }
  const key = `workflow-designer.property.assignee.types.${type}`;
  const translated = $t(key);
  return translated === key ? type : translated;
});

const channelCount = computed(() => (props.data?.channels || ['site']).length);

const titlePreview = computed(() => {
  const title = props.data?.title || '';
  if (!title) {
    return $t('ai-platform.workflow.nodes.message_push.noTitle');
  }
  return title.length > 20 ? `${title.slice(0, 20)}...` : title;
});
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.message_push.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="message_push"
  >
    <template #icon><Bell class="size-5" /></template>
    <template #desc>{{ $t('ai-platform.workflow.nodes.message_push.desc') }}</template>

    <div class="space-y-1.5 text-xs">
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.message_push.recipient') }}</span>
        <span class="text-foreground font-medium">{{ recipientTypeLabel }}</span>
      </div>
      <div class="text-muted-foreground flex items-center justify-between gap-2">
        <span>{{ $t('ai-platform.workflow.nodes.message_push.channels') }}</span>
        <span class="text-foreground font-medium">{{ channelCount }}</span>
      </div>
      <div class="text-foreground truncate font-medium" :title="data.title">
        {{ titlePreview }}
      </div>
    </div>
  </BaseNode>
</template>
