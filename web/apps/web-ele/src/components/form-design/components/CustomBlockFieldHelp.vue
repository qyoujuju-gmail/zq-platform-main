<script setup lang="ts">
import { computed } from 'vue';

import { CircleHelp } from '@vben/icons';
import { $t } from '@vben/locales';

import { ElTooltip } from 'element-plus';

const props = defineProps<{
  content?: string;
  tipKey?: string;
}>();

const tipContent = computed(() => {
  if (props.content) return props.content;
  if (props.tipKey) return $t(props.tipKey);
  return '';
});
</script>

<template>
  <ElTooltip
    v-if="tipContent"
    :content="tipContent"
    placement="top"
    :show-after="200"
  >
    <CircleHelp
      class="ml-1 inline cursor-help align-middle text-[var(--el-text-color-placeholder)]"
      :size="14"
    />
  </ElTooltip>
</template>
