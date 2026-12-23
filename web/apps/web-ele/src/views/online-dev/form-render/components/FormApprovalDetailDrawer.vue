<script setup lang="ts">
defineProps<{
  modelValue?: boolean;
  formCode?: string;
  formDataId?: string;
}>();
defineEmits<{ 'update:modelValue': [boolean] }>();
</script>

<template>
  <span class="hidden" />
</template>
