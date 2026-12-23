<script setup lang="ts">
/** 社区版桩：OnlyOffice 已移除，由父组件 vue-office 预览 */
defineProps<{
  fileId?: string;
  fileName?: string;
  mode?: 'edit' | 'view';
}>();
const emit = defineEmits<{ error: [message: string]; fallback: [] }>();
emit('fallback');
</script>

<template>
  <div class="hidden" />
</template>
