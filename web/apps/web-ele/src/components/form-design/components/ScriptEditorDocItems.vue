<script setup lang="ts">
defineProps<{
  items: Array<{
    desc: string;
    isCode?: boolean;
    name: string;
  }>;
}>();
</script>

<template>
  <div class="space-y-2">
    <div
      v-for="item in items"
      :key="item.name"
      class="rounded bg-[var(--el-fill-color-light)] px-2 py-1.5"
    >
      <div class="text-xs font-medium text-[var(--el-text-color-primary)]">
        {{ item.name }}
      </div>
      <div
        v-if="item.isCode"
        class="mt-0.5 whitespace-pre-wrap font-mono text-xs text-[var(--el-text-color-secondary)]"
      >
        {{ item.desc }}
      </div>
      <div v-else class="mt-0.5 text-xs text-[var(--el-text-color-secondary)]">
        {{ item.desc }}
      </div>
    </div>
  </div>
</template>
