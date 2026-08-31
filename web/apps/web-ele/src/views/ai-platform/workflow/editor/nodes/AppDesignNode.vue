<script setup lang="ts">
import { LayoutDashboard } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.app_design.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="app_design"
  >
    <template #icon><LayoutDashboard class="size-5" /></template>
    <template #desc>
      {{ $t('ai-platform.workflow.nodes.app_design.desc') }}
    </template>

    <div class="space-y-2">
      <div class="text-muted-foreground space-y-1 text-xs">
        <div v-if="data.design_title" class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.app_design.designTitle')
          }}</span>
          <span class="max-w-[120px] truncate">{{ data.design_title }}</span>
        </div>
        <div class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.app_design.needConfirm')
          }}</span>
          <span>{{
            data.require_confirmation !== false
              ? $t('ai-platform.workflow.nodes.common.yes')
              : $t('ai-platform.workflow.nodes.common.no')
          }}</span>
        </div>
      </div>

      <!-- 输出变量 -->
      <div class="rounded bg-green-50 px-2 py-1 text-xs dark:bg-green-950">
        <div
          class="flex items-center justify-between text-green-700 dark:text-green-300"
        >
          <span>{{ $t('ai-platform.workflow.nodes.common.output') }}</span>
          <span class="font-mono">design_content</span>
        </div>
      </div>
    </div>
  </BaseNode>
</template>
