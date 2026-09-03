<script setup lang="ts">
import { DatabaseZap } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.form_db_create.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="form_database_create"
  >
    <template #icon><DatabaseZap class="size-5" /></template>
    <template #desc>
      {{ $t('ai-platform.workflow.nodes.form_db_create.desc') }}
    </template>

    <div class="space-y-2">
      <div
        class="flex items-center justify-between rounded bg-green-50 px-2 py-1 text-green-700 dark:bg-green-950 dark:text-green-300"
      >
        <span class="font-medium">{{
          $t('ai-platform.workflow.nodes.form_db_create.operation')
        }}</span>
        <span>{{
          $t('ai-platform.workflow.nodes.form_db_create.createTable')
        }}</span>
      </div>

      <div class="text-muted-foreground space-y-1 text-xs">
        <div class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.form_db_create.tableExists')
          }}</span>
          <span>{{
            data.if_exists === 'replace'
              ? $t('ai-platform.workflow.nodes.form_db_create.dropRecreate')
              : data.if_exists === 'error'
                ? $t('ai-platform.workflow.nodes.form_db_create.error')
                : $t('ai-platform.workflow.nodes.form_db_create.skip')
          }}</span>
        </div>
        <div class="flex justify-between">
          <span>{{
            $t('ai-platform.workflow.nodes.form_db_create.autoCreateSchema')
          }}</span>
          <span>{{
            data.create_schema_if_not_exists !== false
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
          <span class="font-mono">creation_result</span>
        </div>
      </div>
    </div>
  </BaseNode>
</template>
