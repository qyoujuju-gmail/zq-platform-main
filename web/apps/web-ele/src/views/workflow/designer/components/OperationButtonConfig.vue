<template>
  <div class="space-y-3">
    <div
      v-for="btn in buttons"
      :key="btn.key"
      class="flex items-center justify-between p-2 border rounded"
    >
      <div class="flex items-center gap-2">
        <el-switch
          :model-value="btn.enabled"
          @change="(v) => updateBtn(btn.key, { enabled: v })"
        />
        <span class="text-sm">{{ btn.name }}</span>
      </div>
      <el-select
        :model-value="btn.opinionRequired"
        @change="(v) => updateBtn(btn.key, { opinionRequired: v })"
        style="width: 120px"
        size="small"
      >
        <el-option label="不需要" value="none" />
        <el-option label="可选" value="optional" />
        <el-option label="必填" value="required" />
      </el-select>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { FlowNode, OperationButton } from '../types';

const props = defineProps<{ node: FlowNode }>();
const emit = defineEmits<{ (e: 'update', u: Partial<FlowNode>): void }>();

const buttons = computed<OperationButton[]>(
  () => props.node.config?.operationButtons || [],
);

function updateBtn(key: string, updates: Partial<OperationButton>) {
  const btns = (props.node.config?.operationButtons || []).map((b) =>
    b.key === key ? { ...b, ...updates } : b,
  );
  emit('update', { config: { ...props.node.config, operationButtons: btns } });
}
</script>
