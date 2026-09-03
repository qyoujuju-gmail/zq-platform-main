<script setup lang="ts">
import { Bot } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.llm.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="llm"
  >
    <template #icon><Bot class="size-5" /></template>
    <template #desc>{{ $t('ai-platform.workflow.nodes.llm.desc') }}</template>

    <div class="space-y-2">
      <div
        class="flex items-center justify-between rounded bg-blue-50 px-2 py-1 text-blue-700 dark:bg-blue-950 dark:text-blue-300"
      >
        <span class="font-medium">Model</span>
        <span>{{
          data.model_name ||
          data.model ||
          $t('ai-platform.workflow.nodes.common.selectModel')
        }}</span>
      </div>

      <div class="text-muted-foreground space-y-1 text-xs">
        <div class="flex justify-between">
          <span>{{ $t('ai-platform.workflow.nodes.llm.systemPrompt') }}</span>
          <span>{{
            data.system_prompt
              ? $t('ai-platform.workflow.nodes.common.configured')
              : '-'
          }}</span>
        </div>
        <div class="flex justify-between">
          <span>{{ $t('ai-platform.workflow.nodes.llm.userPrompt') }}</span>
          <span>{{
            data.user_prompt
              ? $t('ai-platform.workflow.nodes.common.configured')
              : '-'
          }}</span>
        </div>
      </div>

      <!-- 输出变量 -->
      <div class="rounded bg-green-50 px-2 py-1 text-xs dark:bg-green-950">
        <div
          class="flex items-center justify-between text-green-700 dark:text-green-300"
        >
          <span>{{
            $t('ai-platform.workflow.nodes.common.outputVariable')
          }}</span>
          <span class="font-mono">{{
            data.output_variable || 'llm_response'
          }}</span>
        </div>
      </div>
    </div>
  </BaseNode>
</template>
