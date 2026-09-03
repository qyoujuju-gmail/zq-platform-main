<script setup lang="ts">
import { ref } from 'vue';

import { ArrowRight } from '@element-plus/icons-vue';
import { ElIcon } from 'element-plus';

const props = withDefaults(
  defineProps<{
    defaultExpanded?: boolean;
    title: string;
  }>(),
  {
    defaultExpanded: false,
  },
);

const expanded = ref(props.defaultExpanded);

function toggle() {
  expanded.value = !expanded.value;
}
</script>

<template>
  <div class="script-doc-section mb-1 pb-1 last:mb-0">
    <button
      type="button"
      class="flex w-full cursor-pointer select-none items-center gap-1 rounded px-0.5 py-1.5 text-left text-xs font-bold text-[var(--el-text-color-regular)] transition-colors hover:bg-[var(--el-fill-color-light)] hover:text-[var(--el-color-primary)]"
      @click="toggle"
    >
      <ElIcon
        class="shrink-0 text-xs transition-transform duration-200"
        :class="{ 'rotate-90': expanded }"
      >
        <ArrowRight />
      </ElIcon>
      <span class="min-w-0 flex-1 leading-snug">{{ title }}</span>
    </button>
    <div v-show="expanded" class="pb-2 pt-0.5">
      <slot />
    </div>
  </div>
</template>
