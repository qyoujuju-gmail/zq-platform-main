<script setup lang="ts">
/** 社区版桩：打印参数预设表单 */
defineProps<{
  modelValue?: Record<string, unknown>;
  fields?: unknown[];
}>();
defineEmits<{ 'update:modelValue': [Record<string, unknown>] }>();
</script>

<template>
  <div class="text-muted-foreground text-sm">社区版不支持打印参数配置</div>
</template>
