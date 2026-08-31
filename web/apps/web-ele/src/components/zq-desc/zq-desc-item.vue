<script lang="ts" setup>
defineOptions({ name: 'ZqDescItem' });

withDefaults(
  defineProps<{
    label: string;
    span?: number;
  }>(),
  {
    span: 1,
  },
);
</script>

<template></template>
