<template>
  <div
    class="wf-node-card flex items-center gap-3"
    :class="{ 'ring-2 ring-blue-400': selected }"
    @click="$emit('click')"
  >
    <div
      class="w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-bold flex-shrink-0"
      :style="{ background: styleInfo.color }"
    >
      {{ styleInfo.icon[0] }}
    </div>
    <div class="flex-1 min-w-0">
      <div class="text-sm font-medium truncate">{{ node.name }}</div>
      <div class="text-xs text-gray-400">{{ styleInfo.label }}</div>
    </div>
    <el-button
      v-if="node.type !== 'start' && node.type !== 'end'"
      type="danger"
      link
      size="small"
      @click.stop="$emit('delete')"
    >
      删除
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue';
import type { FlowNode } from '../types';
import { NODE_STYLE_MAP } from '../types';

const props = defineProps<{
  node: FlowNode;
  selected: boolean;
}>();

defineEmits<{
  (e: 'click'): void;
  (e: 'delete'): void;
}>();

const styleInfo = computed(() => NODE_STYLE_MAP[props.node.type] || { icon: '?', color: '#999', label: props.node.type });
</script>
