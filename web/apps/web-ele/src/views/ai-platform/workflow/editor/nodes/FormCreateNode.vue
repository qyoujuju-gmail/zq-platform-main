<script setup lang="ts">
import { FilePlus } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.form_create.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="form_create"
  >
    <template #icon><FilePlus class="size-5" /></template>
    <template #desc>
      {{ $t('ai-platform.workflow.nodes.form_create.desc') }}
    </template>

    <div class="space-y-2">
      <div class="text-muted-foreground space-y-1 text-xs">
        <div class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.form_create.updateIfExists')
          }}</span>
          <span>{{
            data.update_if_exists !== false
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
          <span class="font-mono">form_id, form_code</span>
        </div>
      </div>
    </div>
  </BaseNode>
</template>
