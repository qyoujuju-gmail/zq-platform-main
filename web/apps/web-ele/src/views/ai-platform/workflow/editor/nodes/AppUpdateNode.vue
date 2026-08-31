<script setup lang="ts">
import { Save } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.app_update.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="app_update"
  >
    <template #icon><Save class="size-5" /></template>
    <template #desc>
      {{ $t('ai-platform.workflow.nodes.app_update.desc') }}
    </template>

    <div class="space-y-2">
      <div class="text-muted-foreground space-y-1 text-xs">
        <div v-if="data.settings" class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.app_update.settingsSource')
          }}</span>
          <span class="max-w-[120px] truncate font-mono">{{
            data.settings
          }}</span>
        </div>
        <div v-if="data.application_id" class="flex justify-between">
          <span>{{ $t('ai-platform.workflow.nodes.app_update.app') }}</span>
          <span class="max-w-[120px] truncate">{{ data.application_id }}</span>
        </div>
        <div v-else class="flex justify-between">
          <span>{{ $t('ai-platform.workflow.nodes.app_update.target') }}</span>
          <span>{{ $t('ai-platform.workflow.nodes.app_update.mainApp') }}</span>
        </div>
      </div>

      <!-- 输出变量 -->
      <div class="rounded bg-green-50 px-2 py-1 text-xs dark:bg-green-950">
        <div
          class="flex items-center justify-between text-green-700 dark:text-green-300"
        >
          <span>{{ $t('ai-platform.workflow.nodes.common.output') }}</span>
          <span class="font-mono">update_success, config_id</span>
        </div>
      </div>
    </div>
  </BaseNode>
</template>
