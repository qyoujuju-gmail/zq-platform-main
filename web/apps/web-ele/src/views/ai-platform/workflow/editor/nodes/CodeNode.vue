<script setup lang="ts">
import { Code } from '@vben/icons';
import { $t } from '@vben/locales';

import BaseNode from './BaseNode.vue';

defineProps(['selected', 'data', 'id']);
</script>

<template>
  <BaseNode
    :selected="selected"
    :execution-status="data.executionStatus"
    :execution-result="data.executionResult"
    :label="data.label || $t('ai-platform.workflow.nodes.code.label')"
    :inputs="[{ id: 'target' }]"
    :outputs="[{ id: 'source' }]"
    :node-id="id"
    node-type="code"
  >
    <template #icon><Code class="size-5" /></template>
    <template #desc>{{ $t('ai-platform.workflow.nodes.code.desc') }}</template>

    <div class="flex min-w-0 items-center justify-between gap-2">
      <div class="flex min-w-0 items-center gap-2">
        <span
          class="text-primary bg-primary/10 shrink-0 rounded px-1.5 py-0.5 text-[10px] font-bold"
        >
          PYTHON
        </span>
        <span
          v-if="data.timeout"
          class="text-muted-foreground shrink-0 text-[10px]"
        >
          {{ data.timeout }}s
        </span>
      </div>

      <span
        class="truncate text-[10px] font-medium"
        :class="data.code?.trim() ? 'text-foreground' : 'text-muted-foreground'"
      >
        {{
          data.code?.trim()
            ? data.output_variable || 'result'
            : $t('ai-platform.workflow.nodes.code.notConfigured')
        }}
      </span>
    </div>

    <div
      v-if="data.inputs && data.inputs.length > 0"
      class="text-muted-foreground mt-1 truncate text-[10px]"
    >
      {{ $t('ai-platform.workflow.nodes.code.input') }}
      {{ data.inputs.map((i: any) => i.variable).filter(Boolean).join(', ') }}
    </div>
  </BaseNode>
</template>
